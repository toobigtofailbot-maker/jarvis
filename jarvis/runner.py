"""Drives native Hermes tasks through official engineering workers.

Hermes decides what exists and what is ready. The runner holds no backlog: it claims one
task, runs a worker in a worktree, commits, hands the exact head to a separate checker
identity, and records the verdict. Killing it at any point is safe; run it again.
"""
import argparse, json, os, pathlib, shutil, subprocess, sys, tempfile, time

from . import worker
from .capability import Capabilities, sandbox
from .client import Client, GatewayError

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXT = {"type": "string"}


def _object(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


PLAN = _object(children={"type": "array", "minItems": 1, "maxItems": 6, "items": _object(
    title=TEXT, body=TEXT, acceptance={"type": "array", "items": TEXT}, parents={"type": "array", "items": {"type": "integer"}})})
REVIEW = _object(verdict={"type": "string", "enum": ["accept", "changes"]}, summary=TEXT, lesson=TEXT,
                 findings={"type": "array", "items": _object(path=TEXT, line={"type": "integer"}, severity=TEXT, problem=TEXT)})

PLANNER = """ROLE: planner. Read this repository, starting with AGENTS.md, then split the objective into the
fewest independently verifiable tasks (one is fine). Each body must stand alone: files, behaviour, constraints.
`parents` lists indices of earlier tasks that must finish first. Do not edit anything.
{knowledge}
OBJECTIVE: {title}
{body}"""
MAKER = """ROLE: maker. Read AGENTS.md. Complete this task in the current worktree with the smallest correct change,
including tests. Do not commit; the runner commits. Paths you may not change: {protected}.
Tests run with: {test}
{feedback}
TASK: {title}
{body}"""
CHECKER = """ROLE: checker. You did not write this change. Review commit {head} against its base {base} for the task
below: run `git diff {base} {head}` and read the surrounding code. Judge correctness, missing negative tests and scope.
Ask for changes only for a defect you can state concretely. `lesson` is one reusable fact about this codebase.
Deterministic results already collected: {evidence}
TASK: {title}
{body}"""


class Paused(RuntimeError):
    """Nothing is wrong with the task; the provider or the budget is exhausted for now."""


class ClaimLost(RuntimeError):
    """Hermes gave the task to someone else or closed it. Drop our copy quietly."""


class Runner:
    def __init__(self, url, tokens, repo, state, maker, checker, *, project="a", capabilities=None, config=None,
                 period=None, base="HEAD", effort="medium", model=None, heartbeat_s=20, name="runner"):
        def client(role):
            return Client(url, (pathlib.Path(tokens) / f"{role}-{project}").read_text(encoding="ascii"))
        self.mk, self.ck = client("maker"), client("checker")
        self.repo, self.state = pathlib.Path(repo).resolve(), pathlib.Path(state).resolve()
        self.maker, self.checker, self.capabilities = maker, checker, capabilities
        self.config = config or json.loads((ROOT / "config/runner.json").read_text(encoding="utf-8"))
        self.period = period or time.strftime("%Y-%m-%d", time.gmtime())
        self.base, self.effort, self.model = self.git("rev-parse", base), effort, model
        self.heartbeat_s, self.name = heartbeat_s, name
        self.jobs = self.state / "jobs"

    def git(self, *args, cwd=None):
        r = subprocess.run(["git", *args], cwd=cwd or self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError(f"git {args[0]} failed: {r.stderr.strip()[-500:]}")
        return r.stdout.strip()

    def log(self, event, **k):
        print(json.dumps({"event": event, **k}), flush=True)

    # --- worker jobs ---
    def job(self, client, provider, job_id, prompt, cwd, mode, schema=None, claim=None):
        """Run a job to a usable result. Resumes an interrupted session, retries once, pauses on quota."""
        beat = None
        if claim:
            def beat():
                return client.call(f"tasks/{claim}/heartbeat", {"worker": self.name})["owned"]
        session, failures, attempt = None, 0, 0
        while failures < 3:
            attempt += 1
            stored = worker.attempt_dir(self.jobs, job_id, attempt).exists()
            if stored:              # from an earlier process: learn from it, never repeat it
                r = worker.recover(provider, self.jobs, job_id, attempt)
            else:
                if not client.call("reservations", {"period": self.period, "job": f"{job_id}.{attempt}", "units": 1})["reserved"]:
                    raise Paused("worker budget for this period is used up")
                r = worker.run(provider, worker.Job(job_id, prompt, str(cwd), mode, attempt, self.config["timeout_s"],
                                                    self.effort, self.model, schema, session),
                               self.jobs, heartbeat=beat, heartbeat_s=self.heartbeat_s)
                self.log("job", id=job_id, attempt=attempt, state=r["state"], seconds=r["duration_s"], usage=r["usage"])
            if r["state"] == "succeeded":
                return r
            if not stored and r["state"] == "limited":
                raise Paused(r["error"])
            if not stored and r["state"] == "cancelled":
                raise ClaimLost("the claim was lost")
            failures += r["state"] not in ("limited", "cancelled")
            session = r["session_id"] if r["state"] == "unknown" else None
        raise RuntimeError(f"worker did not finish: {r['state']} {r['error'] or ''}")

    def worktree(self, name, commit):
        path = self.state / "worktrees" / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            self.git("worktree", "prune")
            self.git("worktree", "add", "--detach", str(path), commit)
        return path

    def drop(self, path):
        subprocess.run(["git", "worktree", "remove", "--force", str(path)], cwd=self.repo, capture_output=True)

    # --- objective branch: every accepted head fast-forwards it ---
    def objective_of(self, task):
        """The decomposed root a task belongs to, or the task itself."""
        for t in [task, *(self.mk.call(f"tasks/{c}") for c in task["children"])]:   # Hermes links every step to its root
            if t["objective"]:
                return t["id"]
        return task["id"]

    def tip(self, objective):
        ref = f"refs/heads/jarvis/{objective}"
        r = subprocess.run(["git", "rev-parse", "-q", "--verify", ref], cwd=self.repo, capture_output=True, text=True)
        tip = r.stdout.strip()
        if r.returncode:
            self.git("update-ref", ref, self.base, "")
            tip = self.base
        # Advance over heads Hermes records as accepted. Derived every time, so a crash loses nothing.
        root = self.mk.call(f"tasks/{objective}")
        for t in [*(self.mk.call(f"tasks/{p}") for p in root["parents"]), root]:
            head = t["accepted_head"]
            if head and head != tip and self.descends(head, tip):
                self.git("update-ref", ref, head, tip)
                tip = head
        return tip

    def descends(self, head, base):
        return subprocess.run(["git", "merge-base", "--is-ancestor", base, head], cwd=self.repo, capture_output=True).returncode == 0

    # --- steps ---
    def plan(self):
        for t in self.mk.call("tasks")["tasks"]:
            if t["status"] != "triage":
                continue
            t = self.mk.call(f"tasks/{t['id']}")
            known = self.mk.call("knowledge")["knowledge"]
            prompt = PLANNER.format(title=t["title"], body=t["body"],
                                    knowledge="KNOWN: " + json.dumps(known) if known else "")
            wt = self.worktree(f"{t['id']}-plan", self.tip(t["id"]))
            try:
                plan = self.job(self.mk, self.maker, f"{t['id']}-plan", prompt, wt, "read", PLAN)["final"]
            except (Paused, GatewayError):
                raise
            except RuntimeError as e:       # stays in triage for the owner; other work continues
                self.log("unplanned", objective=t["id"], reason=str(e))
                continue
            finally:
                self.drop(wt)
            kids = [{"title": c["title"], "parents": c["parents"],
                     "body": c["body"] + "\n\nAcceptance:\n" + "\n".join("- " + a for a in c["acceptance"])}
                    for c in plan["children"]]
            ids = self.mk.call(f"tasks/{t['id']}/decompose", {"children": kids})["children"]
            self.log("planned", objective=t["id"], children=ids)
            return True
        return False

    def make(self):
        got = self.mk.call("claims", {"worker": self.name})
        if not got["task"]:
            return False
        t, run = got["task"], got["run_id"]
        me = {"worker": self.name, "run_id": run}
        try:
            rounds = [r["summary"] for r in t["runs"] if r["outcome"] == "changes_requested"]
            if len(rounds) >= self.config["max_rounds"]:
                raise RuntimeError(f"still not accepted after {len(rounds)} reviews: {rounds[-1]}")
            base = self.tip(self.objective_of(t))
            prior = got["handoff"]
            start = prior["head"] if prior and rounds else base
            wt = self.worktree(f"{t['id']}-r{run}", start)
            usage = None
            if not t["objective"] or rounds:
                prompt = MAKER.format(title=t["title"], body=t["body"], test=" ".join(self.config["test"]),
                                      protected=", ".join(self.config["protected"]),
                                      feedback="FEEDBACK to resolve:\n" + rounds[-1] if rounds else "")
                usage = self.job(self.mk, self.maker, f"{t['id']}-r{run}", prompt, wt, "write", claim=t["id"])["usage"]
            head = self.commit(wt, t, start)
            changed = self.git("diff", "--name-only", "--no-renames", base, head).splitlines()
            banned = [p for p in changed if any(p == x or x.endswith("/") and p.startswith(x) for x in self.config["protected"])]
            # Keep the commit reachable for the checker and for later repair rounds.
            self.git("update-ref", f"refs/jarvis/{t['id']}/r{run}", head)
            evidence = {"base": base, "changed": changed, "protected": banned, "usage": usage, "job": f"{t['id']}-r{run}"}
            self.mk.call(f"tasks/{t['id']}/handoff", {**me, "head": head, "evidence": evidence})
            self.drop(wt)
            self.log("handoff", task=t["id"], head=head, changed=changed)
        except Paused as e:
            self.mk.call(f"tasks/{t['id']}/release", {**me, "reason": str(e)[:400]})
            raise
        except (ClaimLost, GatewayError):
            raise
        except RuntimeError as e:
            self.mk.call(f"tasks/{t['id']}/block", {**me, "reason": str(e)[:1500]})
            self.log("blocked", task=t["id"], reason=str(e))
        return True

    def commit(self, wt, t, start):
        self.git("add", "-A", cwd=wt)
        if self.git("status", "--porcelain", cwd=wt):
            self.git("-c", "user.name=JARVIS maker", "-c", "user.email=maker@jarvis.invalid", "commit", "-q",
                     "-m", f"{t['title']}\n\nHermes-Task: {t['id']}", cwd=wt)
        head = self.git("rev-parse", "HEAD", cwd=wt)
        if head == start and not t["objective"]:
            raise RuntimeError("the worker changed nothing")
        return head

    def check(self):
        got = self.ck.call("reviews", {"worker": self.name})
        if not got["task"]:
            return False
        t, run, offer = got["task"], got["run_id"], got["handoff"]
        me, head = {"worker": self.name, "run_id": run}, offer["head"]
        objective = self.objective_of(t)
        tip = self.tip(objective)
        base = self.base if t["objective"] else tip
        try:
            problems, receipt = self.verify(head, base, tip)
            verdict = {"verdict": "changes", "summary": "", "lesson": "", "findings": []}
            if not problems:        # inference only after the deterministic gates pass
                wt = self.worktree(f"{t['id']}-c{run}", head)
                r = self.job(self.ck, self.checker, f"{t['id']}-c{run}", CHECKER.format(
                    head=head, base=base, title=t["title"], body=t["body"], evidence=json.dumps(receipt)), wt, "read", REVIEW, t["id"])
                self.drop(wt)
                verdict = r["final"]
                receipt.update(reviewer=r["provider"], session=r["session_id"], findings=verdict["findings"], usage=r["usage"])
        except Paused as e:
            self.ck.call(f"tasks/{t['id']}/release", {**me, "reason": str(e)[:400]})
            raise
        except (ClaimLost, GatewayError):
            raise
        except RuntimeError as e:
            self.ck.call(f"tasks/{t['id']}/block", {**me, "reason": str(e)[:1500]})
            self.log("blocked", task=t["id"], reason=str(e))
            return True
        accept = verdict["verdict"] == "accept" and not problems
        summary = "\n".join(problems + [verdict["summary"]] + [json.dumps(f) for f in verdict["findings"]]).strip()
        self.ck.call(f"tasks/{t['id']}/verdict", {**me, "head": head, "verdict": "accept" if accept else "changes",
                     "summary": summary[:3900] or "no reason given", "receipt": receipt, "lesson": verdict["lesson"][:1900] or None})
        self.tip(objective)
        self.log("accepted" if accept else "changes", task=t["id"], head=head, summary=summary[:600])
        return True

    def verify(self, head, base, tip):
        """Deterministic gates on an export of the exact commit, run without network or credentials."""
        problems = []
        receipt = {"tested_head": head, "base": base, "tests_passed": False}
        if not self.descends(head, tip):
            problems.append(f"The change is not based on the current objective head {tip}.")
        changed = self.git("diff", "--name-only", "--no-renames", base, head).splitlines()
        banned = [p for p in changed if any(p == x or x.endswith("/") and p.startswith(x) for x in self.config["protected"])]
        if banned:
            problems.append(f"Protected paths were changed: {banned}")
        with tempfile.TemporaryDirectory(dir=self.state) as tmp:
            tar, src = pathlib.Path(tmp) / "src.tar", pathlib.Path(tmp) / "src"
            self.git("archive", "-o", str(tar), head)
            shutil.unpack_archive(tar, src, filter="data")
            os.chmod(tmp, 0o755)
            r = sandbox(self.config["test"], src=src, timeout=600)
            receipt.update(tests_passed=r.returncode == 0, test_log=(r.stdout + r.stderr)[-1500:])
            if r.returncode:
                problems.append("Tests fail on this commit:\n" + receipt["test_log"])
            if self.capabilities:
                py = [p for p in changed if p.endswith(".py") and (src / p).exists()]
                r = self.capabilities.run("ruff", src, [*py, "--output-format", "concise"]) if py else None
                receipt["lint"] = "no python changed" if r is None else (r.stdout + r.stderr)[-1500:]
                if r and r.returncode:
                    problems.append("Lint findings:\n" + receipt["lint"])
        return problems, receipt

    def run(self, steps=100):
        """Advance until Hermes has nothing for us. Reviews first, so work never piles up."""
        for _ in range(steps):
            try:
                if not (self.check() or self.make() or self.plan()):
                    return "idle"
            except ClaimLost as e:
                self.log("lost", reason=str(e))
        return "step limit"


def main():
    a = argparse.ArgumentParser(description="Run ready Hermes work with real subscription-backed workers")
    a.add_argument("--url", default="http://127.0.0.1:8787")
    a.add_argument("--state", type=pathlib.Path, default=ROOT / ".state")
    a.add_argument("--repo", type=pathlib.Path, default=ROOT)
    a.add_argument("--base", default="HEAD")
    a.add_argument("--maker", choices=worker.PROVIDERS, default="codex")
    a.add_argument("--checker", choices=worker.PROVIDERS, default="codex")
    a.add_argument("--effort", default="medium")
    a.add_argument("--model")
    a = a.parse_args()
    r = Runner(a.url, a.state / "tokens", a.repo, a.state, worker.PROVIDERS[a.maker](), worker.PROVIDERS[a.checker](),
               capabilities=Capabilities(a.state, "jarvis"), base=a.base, effort=a.effort, model=a.model)
    try:
        r.log("finished", result=r.run())
    except Paused as e:
        r.log("paused", reason=str(e))
        sys.exit(75)        # EX_TEMPFAIL: run the same command later


if __name__ == "__main__":
    main()
