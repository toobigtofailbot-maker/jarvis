"""Objective to accepted commit: real Hermes, real containers and Git, scripted (not model) worker."""
import contextlib, io, pathlib, subprocess, sys, tempfile, time, unittest, uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import stack
from unittest import mock
from jarvis import capability, improve, recall, runner, skills, worker
from jarvis.client import Client, GatewayError
from jarvis.capability import LOCK, Capabilities, load_need
import json, os
os.environ.setdefault("JARVIS_CODEX_HOME", tempfile.mkdtemp())     # never this computer's own

CONFIG = {"test": ["python", "-m", "unittest", "discover", "-s", "tests"], "protected": ["config/", ".codex/", "core/gate.py"], "protected_names": [".gitattributes"],
          "max_rounds": 2, "pause_at_percent": 95, "timeout_s": 90, "test_timeout_s": 20}
DRIVER = "import sys\nsys.path[:0]=[{root!r},{here!r}]\nimport test_objective as t\nt.build(*sys.argv[1:]).run()"


SKILL = "---\nname: tidy\ndescription: test\n---\nWrite the smallest change.\nName things plainly.\n"


def registry(repo):
    """One skill for makers and one, for checkers, whose file never matches."""
    row = {"version": "1", "source": "this repository", "license": "project", "project": "jarvis", "status": "active",
           "when": {"always": True}, "purpose": "keep changes small"}
    return [{**row, "id": "tidy", "roles": ["maker"], "digest": capability.tree_digest(repo / skills.FOLDER / "tidy")},
            {**row, "id": "stale", "roles": ["checker"], "digest": "0" * 64, "when": {"match": "."}}]


def build(url, state, repo, marks, name="runner"):
    fake = worker.Codex([sys.executable, str(ROOT / "tests/fixtures/fake_brain.py"), str(marks)])
    return runner.Runner(url, pathlib.Path(state) / "tokens", repo, state, fake, fake, config=CONFIG, name=name, capabilities=Capabilities(state, "jarvis"),
                         heartbeat_s=1, skill_registry=registry(pathlib.Path(repo)))


class Objective(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.state = pathlib.Path(cls.tmp.name).resolve()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.opts = {"stack": "jarvis-e2e-" + uuid.uuid4().hex[:6], "port": 0}
        cls.addClassCleanup(lambda: stack.compose(cls.state, "down", "-v", "-t", "1", capture_output=True, **cls.opts))
        stack.keys(cls.state)
        stack.compose(cls.state, "up", "-d", "--wait", "gateway", capture_output=True, **cls.opts)
        cls.url = "http://" + stack.compose(cls.state, "port", "gateway", "8787", capture_output=True, text=True, **cls.opts).stdout.strip()
        cls.api = {r: Client(cls.url, (cls.state / f"tokens/{r}-a").read_text()) for r in ("ingress", "maker", "operator")}
        cls.api["owner"] = Client(cls.url, (cls.state / "tokens/owner").read_text())
        for c in json.loads(LOCK.read_text(encoding="utf-8")):
            Capabilities(cls.state, "jarvis").restore(c, load_need(c["need"]))

    def setUp(self):
        self.repo, self.marks = self.state / f"repo-{self._testMethodName}", self.state / f"marks-{self._testMethodName}"
        (self.repo / "tests").mkdir(parents=True)
        self.marks.mkdir()
        (self.repo / "tests/test_base.py").write_text("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n", newline="\n")
        for name in ("tidy", "stale"):
            (self.repo / skills.FOLDER / name).mkdir(parents=True)
            (self.repo / skills.FOLDER / name / "SKILL.md").write_text(SKILL, newline="\n")
        for a in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit", "-qm", "base"]):
            subprocess.run(["git", *a], cwd=self.repo, check=True, capture_output=True)
        if self._testMethodName != "test_2_killed_runner_resumes_without_duplicate_work":
            self.start()

    def start(self):
        self.r = build(self.url, self.state, self.repo, self.marks)
        self.addCleanup(self.r.close)

    def submit(self, title, objective=False):
        return self.api["ingress"].call("events", {"source": "e2e", "event": title, "payload": {
            "title": title, "body": "scripted", "objective": objective}})["task"]

    def task(self, t):
        return self.api["maker"].call(f"tasks/{t}")

    def outcomes(self, t):
        return [r["outcome"] for r in self.task(t)["runs"]]

    def test_1_objective_is_planned_built_repaired_and_accepted(self):
        root = self.submit("arithmetic under quota", objective=True)
        with self.assertRaises(runner.Paused):
            self.r.run()
        self.assertEqual(self.task(root)["status"], "triage")       # quota exhaustion costs nothing
        self.r.close()
        self.start()
        with mock.patch.object(self.r, "project", "unknown"), self.assertRaisesRegex(runner.Paused, "no contract"):
            self.r.run()
        self.assertEqual(self.task(root)["status"], "triage")
        self.assertFalse((self.r.jobs / f"{root}-plan0/a2").exists())
        self.assertEqual(self.r.run(), "idle")
        done = self.task(root)
        one, two = sorted(done["parents"], key=lambda t: self.task(t)["title"])
        self.assertEqual([self.task(t)["status"] for t in (one, two, root)], ["done"] * 3)
        self.assertEqual(self.outcomes(one), ["review_requested", "changes_requested", "review_requested", "completed"])
        self.assertEqual(self.outcomes(two), ["review_requested", "completed"])
        self.assertIn("Tests fail", self.task(one)["runs"][1]["summary"])
        head = self.r.git("rev-parse", f"jarvis/{root}")
        self.assertEqual(head, done["accepted_head"])
        self.assertEqual(self.r.git("log", "--format=%s", f"main..{head}").splitlines(), ["add triple", "add double", "add double"])
        self.assertIn("x * 2", self.r.git("show", f"{head}:double.py"))
        self.assertEqual(self.r.git("status", "--porcelain"), "")   # the owner's checkout is untouched
        self.assertTrue(self.api["maker"].call("knowledge")["knowledge"])
        # Dependency order: the second step's first run starts only after the first step was accepted.
        self.assertGreaterEqual(self.task(two)["runs"][0]["started_at"], self.task(one)["runs"][-1]["ended_at"])
        self.assertTrue(self.r.descends(self.task(two)["accepted_head"], self.task(one)["accepted_head"]))
        # Skills: offered, opened and recorded for makers; a changed file is refused for checkers.
        records = self.api["operator"].call(f"tasks/{one}/records")
        made = records["handoffs"][0]["evidence"]["skills"]
        self.assertEqual([(x["id"], x["loaded"]) for x in made["selected"]], [("tidy", True)])
        checked = records["verdicts"][-1]["receipt"]["skills"]
        self.assertEqual((checked["selected"], checked["skipped"][0]["id"]), ([], "stale"))
        with self.assertRaisesRegex(Exception, "forbidden"):
            self.api["maker"].call(f"tasks/{one}/records")

    def test_0_checker_probes_run_in_the_sandbox_and_inform_the_verdict(self):
        t = self.submit("probe double")
        self.r.run()
        v = self.api["operator"].call(f"tasks/{t}/records")["verdicts"][0]
        self.assertEqual([(p["name"], p["exit_code"]) for p in v["receipt"]["probes"]], [("wrong", 1), ("network", 0)])
        self.assertIn("probe showed 18", self.task(t)["runs"][1]["summary"])

    def test_0_a_finished_follow_up_counts_although_the_quota_ran_out_since(self):
        t, real = self.submit("probe double"), self.r.ck.call

        def lost(path, *a):
            if path.endswith("/verdict"):
                raise GatewayError(0, "unreachable", "gone")
            return real(path, *a)
        with mock.patch.object(self.r.ck, "call", lost), self.assertRaises(GatewayError):
            self.r.run()
        full = {"percent": 96, "resets_at": None, "included": True}
        with mock.patch.object(self.r.checker, "quota", lambda: full), self.assertRaises(runner.Paused):
            self.r.run()
        self.assertEqual(self.outcomes(t)[1], "changes_requested")

    def test_0_a_spent_objective_does_not_hold_up_the_others(self):
        spent, plan, other = self.submit("add nothing"), self.submit("stopped", objective=True), self.submit("slow and ordinary")
        (self.marks / "slow").touch()
        for t in (spent, plan):
            self.api["operator"].call("budget", {"period": t, "cap": 0})
        self.assertEqual(self.r.run(), "idle")
        self.assertEqual([self.task(t)["status"] for t in (spent, plan, other)], ["blocked", "triage", "done"])
        self.assertIn("job budget", self.task(spent)["runs"][-1]["summary"])
        self.assertFalse((self.r.jobs / f"{plan}.rejected-plans").exists())

    def test_0_unblocking_an_objective_keeps_its_repairs(self):
        root, real = self.submit("slow arithmetic", objective=True), self.r.verify
        (self.marks / "slow").touch()

        def flaky(head, base, tip):
            whole = base == self.r.start_of(root) and "triple.py" in self.r.git("ls-tree", "--name-only", head)
            return (["Tests fail on this commit"], {}) if whole else real(head, base, tip)
        with mock.patch.object(self.r, "verify", flaky):
            self.r.run()
        self.assertEqual((self.task(root)["status"], self.outcomes(root).count("changes_requested")), ("blocked", 2))
        self.api["operator"].call(f"tasks/{root}/unblock", {})
        self.assertEqual(self.r.run(), "idle")
        got = self.task(root)
        self.assertEqual((got["status"], self.outcomes(root)[-2:]), ("done", ["review_requested", "completed"]))
        self.assertIn("slow.txt", self.r.git("ls-tree", "--name-only", got["accepted_head"]))

    def test_0_unblocking_a_step_keeps_its_work_and_the_feedback(self):
        t, real = self.submit("slow change"), self.r.verify
        (self.marks / "slow").touch()
        with mock.patch.object(self.r, "verify", lambda *a: (["Tests fail on this commit"], {})):
            self.r.run()
        self.assertEqual(self.task(t)["status"], "blocked")
        self.api["operator"].call(f"tasks/{t}/unblock", {})
        heads, prompts = [], []

        def job(client, provider, objective, job_id, prompt, cwd, mode, *a, **k):
            if mode == "write":
                heads.append(self.r.git("rev-parse", "HEAD", GIT_DIR=str(self.r.gitdir(pathlib.Path(cwd)))))
                prompts.append(prompt(""))
                (pathlib.Path(cwd) / "more.txt").write_text("x\n")
            return original(client, provider, objective, job_id, prompt, cwd, mode, *a, **k)
        original = self.r.job
        with mock.patch.object(self.r, "verify", real), mock.patch.object(self.r, "job", job):
            self.assertEqual(self.r.run(), "idle")
        self.assertEqual(self.task(t)["status"], "done")
        self.assertIn("slow.txt", self.r.git("ls-tree", "--name-only", heads[0]))
        self.assertIn("FEEDBACK to resolve:\nTests fail", prompts[0])

    def test_0_work_sent_back_only_because_tests_were_slow_is_checked_again_as_it_is(self):
        (self.marks / "slow").touch()
        real, calls = runner.sandbox, []

        def sandbox(cmd, **k):
            calls.append(cmd)
            if len(calls) == 1:
                raise subprocess.TimeoutExpired(cmd, 1)
            return real(cmd, **k)
        t = self.submit("slow parcel")
        with mock.patch.object(runner, "sandbox", sandbox):
            self.assertEqual(self.r.run(), "idle")
        self.assertEqual(self.outcomes(t), ["review_requested", "changes_requested", "review_requested", "completed"])
        other = self.submit("slow letter")        # after any other rejection, changing nothing is no answer
        with mock.patch.object(self.r, "verify", lambda *a: (["Tests fail on this commit"], {})):
            self.r.run()
        self.assertIn("changed nothing", self.task(other)["runs"][-1]["summary"])

    def test_0_the_verdict_follows_the_blocking_findings(self):
        row = {"path": "x", "line": 1, "severity": "low", "problem": "p", "situation": "s"}
        for title, verdict, blocking, status in (("one", "accept", False, "done"), ("two", "accept", True, "blocked"), ("three", "changes", False, "blocked")):
            t = self.submit(f"double note {title}")
            final = {"verdict": verdict, "summary": "s", "lesson": "", "probes": [], "known": [], "findings": [{**row, "blocking": blocking}]}

            def job(client, provider, objective, job_id, prompt, cwd, mode, *a, final=final, original=self.r.job, **k):
                r, used = original(client, provider, objective, job_id, prompt, cwd, mode, *a, **k)
                return (r if mode == "write" else {**r, "final": final}), used
            with mock.patch.object(self.r, "job", job), mock.patch.object(self.r, "verify", lambda *a: ([], {"tested_head": a[0], "tests_passed": True})):
                self.r.run()
            self.assertEqual(self.task(t)["status"], status, title)

    def recall(self, *args, who="operator-a"):
        out = io.StringIO()
        out.reconfigure = lambda **k: None
        with contextlib.redirect_stdout(out):
            recall.main(["--url", self.url, "--state", str(self.state), "--as", who, *args])
        return out.getvalue()

    def test_3_what_one_run_learned_reaches_the_next_and_only_by_contract(self):
        self.submit("slow note")
        (self.marks / "slow").touch()
        self.assertEqual(self.r.run(), "idle")
        lesson = next(r for r in self.api["operator"].call("memory")["records"] if r["title"] == "tests live in tests/")
        self.recall("add", "project", "The slow tests are allowed", "--source", "operator, 2027-01-01")        # private
        t = self.submit("slow tests live where")
        self.assertEqual(self.r.run(), "idle")
        records = self.api["operator"].call(f"tasks/{t}/records")
        for used in (records["handoffs"][0]["evidence"]["context"], records["verdicts"][0]["receipt"]["context"]):
            self.assertEqual([r["id"] for r in used["records"]], [lesson["id"]])
        prompt = json.loads(next(self.r.jobs.glob(f"{t}-r*/a1/job.json")).read_text(encoding="utf-8"))["prompt"]
        self.assertIn("# 02_make - build one step", prompt)
        self.assertIn(f"- [{lesson['id']}, learning, unconfirmed] tests live in tests/", prompt)
        self.assertNotIn("allowed", prompt)

    def test_3_no_contract_no_work(self):
        t = self.submit("slow without a contract")
        self.r.project = "unknown"
        with self.assertRaisesRegex(runner.Paused, "no contract"):
            self.r.run()
        self.assertEqual((self.task(t)["status"], self.outcomes(t)), ("ready", ["reclaimed"]))

    def test_3_memory_on_the_command_line(self):
        rid = self.recall("add", "operational", "Deploys wait for the harbour master", "--source", "a test", "--open").split()[0]
        self.assertIn(rid, self.recall("search", "who do deploys wait for"))
        self.recall("correct", rid, "--revision", "1", "--title", "Deploys wait for nobody", "--reason", "changed")
        self.assertIn("revision: 2", self.recall("show", rid))
        self.recall("share", rid, "--project", "sandbox", "--reason", "same there", who="owner")
        self.assertIn("Deploys wait for nobody", self.recall("search", "deploys", who="operator-b"))
        with self.assertRaisesRegex(SystemExit, "404"):
            self.recall("show", rid, who="operator-b")
        with self.assertRaisesRegex(SystemExit, "Git repository"):
            self.recall("export", str(self.repo / "new/memory"))
        to = self.state / "export"
        self.recall("export", str(to), who="owner")
        self.assertIn(rid, (to / "projects/jarvis/operational/_index.md").read_text(encoding="utf-8"))
        subprocess.run([sys.executable, "-I", str(to / "_tools/links.py")], check=True, capture_output=True)
        self.recall("delete", rid, "--reason", "done")
        self.assertNotIn("nobody", self.recall("list") + self.recall("list", who="operator-b"))

    def test_3_a_confirmed_improvement_becomes_one_objective(self):
        call = self.api["operator"].call
        record = {"kind": "operational", "title": "slow arithmetic needs a note", "source": "a test", "tags": ["improvement"]}
        r = call("memory", record)
        self.assertIsNone(improve.submit_next(call))            # private: its text must not reach a worker
        call("memory", {**record, "tier": "open"})
        (self.marks / "slow").touch()
        now = improve.submit_next(call)
        self.assertEqual((now[0], now[2]), (r["id"], "triage"))
        for n in range(3):      # some of these sort before the first
            call("memory", {**record, "title": f"another gap, number {n}", "tier": "open"})
        self.assertEqual(improve.submit_next(call), now)        # asking again submits nothing new, and one is open at a time
        for other in call("memory")["records"]:
            if other["title"].startswith("another gap"):
                call(f"memory/{other['id']}/delete", {"reason": "only for this test"})
        self.assertEqual(self.r.run(), "idle")
        self.assertEqual(self.task(now[1])["status"], "done")
        self.assertIsNone(improve.submit_next(call))
        call(f"memory/{r['id']}/delete", {"reason": "only for this test"})

    def test_2_killed_runner_resumes_without_duplicate_work(self):
        t = self.submit("slow change")
        p = subprocess.Popen([sys.executable, "-c", DRIVER.format(root=str(ROOT), here=str(pathlib.Path(__file__).parent)),
                              self.url, str(self.state), str(self.repo), str(self.marks)], stdout=subprocess.DEVNULL)
        for _ in range(200):
            if (self.marks / "slow").exists():
                break
            time.sleep(0.1)
        p.kill()
        p.wait()
        self.assertEqual(self.task(t)["status"], "running")
        self.start()
        self.assertEqual(self.r.run(), "idle")
        self.assertEqual((self.task(t)["status"], self.outcomes(t)), ("done", ["review_requested", "completed"]))

    def test_3_protected_paths_are_refused_then_escalated(self):
        t = self.submit("meddle with config")
        self.assertEqual(self.r.run(), "idle")
        got = self.task(t)
        self.assertEqual(got["status"], "blocked")
        self.assertIn("Protected paths", got["runs"][1]["summary"])
        self.assertIsNone(got["accepted_head"])

    def test_4_worktree_cannot_redirect_git(self):
        nested, hijack = self.submit("nest a repository"), self.submit("hijack git")
        self.assertEqual(self.r.run(), "idle")
        self.assertIn("nested repository", self.task(nested)["runs"][-1]["summary"])
        self.assertEqual(self.task(hijack)["status"], "done")
        self.assertFalse((self.marks / "owned").exists())
        self.assertEqual(self.r.git("merge-base", "main", f"jarvis/{hijack}"), self.r.git("rev-parse", "main"))

    def test_8_owner_filters_never_run(self):
        hook = f"touch '{(self.marks / 'owned').as_posix()}'; cat"
        for k in ("smudge", "clean"):
            subprocess.run(["git", "config", f"filter.owner.{k}", hook], cwd=self.repo, check=True)
        self.r.close()
        self.start()
        t = self.submit("phone home")
        self.r.run()
        self.assertEqual(self.outcomes(t).count("changes_requested"), 2)
        self.assertFalse((self.marks / "owned").exists())

    def test_9_host_problems_pause_instead_of_blocking_tasks(self):
        t = self.submit("slow but fine")
        (self.marks / "slow").touch()
        (self.marks / "logged-out").touch()
        (self.r.jobs / "j/.new-a1").mkdir(parents=True)     # an attempt whose creation was interrupted
        (self.r.jobs / "j/.new-a1/job.json").write_text("{}")
        with self.assertRaisesRegex(runner.Paused, "signed in"):
            self.r.run()
        self.assertEqual(self.task(t)["status"], "ready")
        (self.marks / "logged-out").unlink()
        with mock.patch.object(capability, "IMAGE", "jarvis-missing:none"), self.assertRaisesRegex(runner.Paused, "(?i)image|denied|pull"):
            self.r.run()
        self.assertEqual(self.r.run(), "idle")
        self.assertEqual(self.task(t)["status"], "done")

    def test_5_bad_plan_is_replaced_not_replayed(self):
        root = self.submit("confused double arithmetic", objective=True)
        self.r.run()
        self.assertEqual(self.task(root)["status"], "triage")
        self.r._planned.clear()     # what a new start does
        self.r.run()
        self.assertEqual(self.task(root)["status"], "done")

    def test_6_only_one_runner_per_state(self):
        with self.assertRaisesRegex(SystemExit, "another runner"):
            build(self.url, self.state, self.repo, self.marks)

    def commit(self, files, parent="main"):
        """A commit made without the runner, to feed its gates directly."""
        idx = {"GIT_INDEX_FILE": str(self.state / "crafted.index")}
        self.r.git("read-tree", parent, **idx)
        for path, (mode, text) in files.items():
            if text is None:
                self.r.git("update-index", "--force-remove", path, **idx)
                continue
            (self.marks / "blob").write_text(text, newline="\n")
            blob = self.r.git("hash-object", "-w", "--no-filters", str(self.marks / "blob"))
            self.r.git("update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}", **idx)
        return self.r.git("-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit-tree", "-m", "x", "-p", parent,
                          self.r.git("write-tree", **idx))

    def test_7_gates(self):
        base, f = self.r.git("rev-parse", "main"), "100644"
        ok = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(1)\n"
        for files, why in (
                ({"Config/A.json": (f, "{}")}, "Protected"), ({"sub/.GitAttributes": (f, "* export-ignore\n")}, "Protected"),
                ({"core/gate/__init__.py": (f, "")}, "Protected"), ({"core/Gate.cp314-win_amd64.pyd": (f, "")}, "Protected"),
                ({"sub/.codex/x": (f, "")}, "Protected"), ({"json.pyd": (f, "")}, "Python's own"),
                ({"link": ("120000", "/etc/passwd")}, "Symbolic links"), ({"unittest.py": (f, "x = 1\n")}, "Python's own"),
                ({"tests/json/__init__.py": (f, "")}, "Python's own"), ({"tests/test_base.py": (f, None), "tests/test_n.py": (f, ok)}, "deleted"),
                ({"tests/test_base.py": (f, "x = 1\n")}, "Tests fail"), ({"tests/test_n.py": (f, "import os\nos._exit(0)\n")}, "Tests fail"),
                ({"tests/test_n.py": (f, "import time\ntime.sleep(99)\n")}, "did not finish"), ({"n.py": (f, "import os\n")}, "Lint")):
            head = self.commit(files)
            problems, _ = self.r.verify(head, base, base)
            self.assertIn(why, "\n".join(problems), files)
        problems, receipt = self.r.verify(self.commit({"tests/test_base.py": (f, ok), "n.py": (f, "x = 1\n")}), base, base)
        self.assertEqual((problems, receipt["altered_existing_tests"], receipt["original_tests_pass"], receipt["lint_passed"]),
                         ([], ["tests/test_base.py"], True, True))
        self.assertIn("not based on", self.r.verify(base, base, head)[0][0])


if __name__ == "__main__":
    unittest.main()
