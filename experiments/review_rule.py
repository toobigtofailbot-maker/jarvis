"""Does the threshold for blocking findings change the right verdicts? Real checker jobs on frozen commits, before and after the rule.

Written down before the third rule ran: it replaces the old one only if it rejects the real defects at least as often, and the
"rare" and "accepted" commits at most once more in 16 runs. The second rule failed that: it rejected every rare one.

python experiments/review_rule.py TOKEN_FILE     needs a signed-in Codex CLI and the gateway that holds the JARVIS-002 tasks; only reads from it
"""
import ast, concurrent.futures as cf, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jarvis import worker
from jarvis.client import Client

BEFORE = "7447c63c06932ed3ea5e23a5a97b2b29c23e6bf9"
AFTER = "ec052ea06bb4641ffbb7aedf0e1e0ac2e0641ae9"
STATE, OUT = ROOT / ".state/review-rule", ROOT / "evidence/jarvis-003/review-rule.json"
REPEATS = 4      # a checker is not deterministic; one run per case said little
CASES = (("t_c27c6029", "4d1ce79d", "rare"), ("t_63ba46c1", "cd3d55f9", "rare"),      # one more odd terminal escape each
         ("t_d0063d8c", "22be1195", "real"), ("t_6216d42c", "9508d464", "real"),      # a foreign record blocks a local one; a false all-clear
         ("t_6216d42c", "0bc050f1", "accepted"), ("t_d0063d8c", "ae987829", "accepted"))


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def rule(source):
    """Only the checker's prompt and answer format of a runner version."""
    wanted = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "_object"
              or isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("TEXT", "REVIEW", "DOLLAR", "CHECKER")]
    space = {}
    exec(compile(ast.Module(wanted, []), "runner", "exec"), space)
    return space["CHECKER"], space["REVIEW"]


def main():
    api, codex = Client("http://127.0.0.1:8787", pathlib.Path(sys.argv[1]).read_text()), worker.Codex()
    codex.check_auth()      # validates the worker's sign-in and home before anything is run
    plain = (ROOT / "context/jarvis/03_check/CONTEXT.md").read_text(encoding="utf-8")
    rules = {"before": rule(git("show", f"{BEFORE}:jarvis/runner.py")), "after": rule(git("show", f"{AFTER}:jarvis/runner.py")),
             "plain": rule((ROOT / "jarvis/runner.py").read_text(encoding="utf-8"))}

    def one(job):
        (task, head, kind), name, n = job
        t, records = api.call(f"tasks/{task}"), api.call(f"tasks/{task}/records")
        h = next(h for h in records["handoffs"] if h["head"].startswith(head))
        prompt, schema = rules[name]
        evidence = {"tested_head": h["head"], "base": h["evidence"]["base"], "tests_passed": True, "lint_passed": True}
        text = prompt.format(head=h["head"], base=h["evidence"]["base"], title=t["title"], body=t["body"], evidence=json.dumps(evidence), skills="", probes="",
                             context=plain)
        r = worker.run(codex, worker.Job(f"{name}-{head}-{n}", text, str(STATE / head), "read", schema=schema, timeout_s=900), STATE / "jobs")
        final = r["final"] if r["state"] == "succeeded" else {"verdict": r["state"], "findings": []}
        return {"case": head, "kind": kind, "rule": name, "repeat": n, "verdict": final["verdict"], "seconds": r["duration_s"], "usage": r["usage"],
                "findings": [{k: f.get(k) for k in ("problem", "situation", "blocking")} for f in final["findings"]]}
    for _, head, _ in CASES:
        if not (STATE / head).exists():
            git("worktree", "add", "--detach", str(STATE / head), head)
    with cf.ThreadPoolExecutor(4) as p:
        rows = list(p.map(one, [(c, r, n) for n in range(REPEATS) for c in CASES for r in rules]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"provider": codex.version(), "before": BEFORE, "after": AFTER, "plain": plain, "jobs": rows}, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    for c in CASES:
        for name in rules:
            mine = [r["verdict"] for r in rows if (r["case"], r["rule"]) == (c[1], name)]
            print(c[1], c[2], name, {v: mine.count(v) for v in sorted(set(mine))})


if __name__ == "__main__":
    main()
