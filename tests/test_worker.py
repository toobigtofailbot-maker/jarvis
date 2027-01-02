import json, os, pathlib, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock
from jarvis import capability, runner, worker as w

FAKE = str(pathlib.Path(__file__).parent / "fixtures/fake_cli.py")
SCHEMA = {"type": "object"}
os.environ.setdefault("JARVIS_CODEX_HOME", tempfile.mkdtemp())     # never this computer's own
os.environ.setdefault("JARVIS_CLAUDE_CONFIG_DIR", tempfile.mkdtemp())


def alive(pid):
    if os.name == "nt":
        return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
    try:
        return pathlib.Path(f"/proc/{pid}/stat").read_text().split()[2] != "Z"
    except OSError:
        return False


class Shared:
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.cwd = self.root / "wt"
        self.cwd.mkdir()
        self.p = self.cls([sys.executable, FAKE, self.cls.name])

    def tearDown(self):
        self.tmp.cleanup()

    def run_(self, prompt, provider=None, **k):
        hooks = {x: k.pop(x) for x in ("heartbeat", "heartbeat_s", "cancelled") if x in k}
        return w.run(provider or self.p, w.Job(k.pop("job", "j"), prompt, str(self.cwd), **k), self.root / "runs", **hooks)

    def test_success_is_structured_and_durable(self):
        r = self.run_("WRITE", mode="write", schema=SCHEMA)
        self.assertEqual((r["state"], r["final"], r["usage"]["input_tokens"]), ("succeeded", {"ok": True}, 5))
        self.assertTrue((self.cwd / "made.txt").exists())
        (self.cwd / "made.txt").unlink()
        self.assertEqual(self.run_("WRITE", mode="write", schema=SCHEMA), r)
        self.assertFalse((self.cwd / "made.txt").exists(), "a finished attempt must not run again")
        with self.assertRaises(ValueError):
            self.run_("something else")

    def test_outcomes(self):
        for prompt, state in (("FAIL", "failed"), ("LIMIT", "limited"), ("DIE", "failed"), ("PROSE", "failed")):
            r = self.run_(prompt, job=prompt, schema=SCHEMA)
            self.assertEqual(r["state"], state, prompt)
            self.assertTrue(r["session_id"])

    def test_timeout_kills_the_whole_tree(self):
        t = time.time()
        r = self.run_("HANG", timeout_s=5)        # time for the child to start on a busy machine
        self.assertEqual(r["state"], "timed_out")
        self.assertLess(time.time() - t, 20)
        self.assertFalse(alive(int((self.cwd / "child.pid").read_text())))

    def test_cancel_and_lost_claim(self):
        stop = threading.Event()
        threading.Timer(1, stop.set).start()
        self.assertEqual(self.run_("HANG", job="c", cancelled=stop.is_set)["state"], "cancelled")
        beats = []
        r = self.run_("HANG", job="h", heartbeat=lambda: beats.append(1) or len(beats) < 3, heartbeat_s=0.2)
        self.assertEqual((r["state"], len(beats)), ("cancelled", 3))

    def test_crashed_caller_is_unknown_then_resumable(self):
        self.run_("ok")
        d = w.attempt_dir(self.root / "runs", "j", 1)
        (d / "result.json").unlink()
        lines = (d / "events.jsonl").read_text().splitlines()
        (d / "events.jsonl").write_text(lines[0] + "\n" + lines[-1][:15])
        r = self.run_("ok")
        self.assertEqual(r["state"], "unknown")
        self.assertFalse((d / "result.json").exists())
        again = self.run_("ENV", attempt=2, session_id=r["session_id"], schema=SCHEMA)
        self.assertEqual((again["state"], again["session_id"]), ("succeeded", r["session_id"]))
        self.assertIn(r["session_id"], again["final"]["argv"])

    def test_background_children_die_with_a_successful_job(self):
        self.assertEqual(self.run_("SPAWN")["state"], "succeeded")
        self.assertFalse(alive(int((self.cwd / "child.pid").read_text())))

    def test_no_worker_survives_a_killed_caller(self):
        code = ("import sys; from jarvis import worker as w; "
                f"w.run(w.{self.cls.__name__}([sys.executable, {FAKE!r}, {self.cls.name!r}]), "
                f"w.Job('o', 'HANG', {str(self.cwd)!r}), {str(self.root / 'runs')!r})")
        caller = subprocess.Popen([sys.executable, "-c", code], cwd=pathlib.Path(__file__).parents[1])
        while not (self.cwd / "child.pid").exists():
            time.sleep(0.05)
        time.sleep(0.2)
        caller.kill()
        caller.wait()
        self.assertEqual(w.recover(self.p, self.root / "runs", "o", 1)["state"], "unknown")
        for _ in range(50):
            if not alive(int((self.cwd / "child.pid").read_text())):
                return
            time.sleep(0.1)
        self.fail("the worker's child outlived its caller")

    def test_recovery_stops_what_a_finished_worker_left_running(self):
        code = ("import sys; from jarvis import worker as w; "
                f"w.run(w.{self.cls.__name__}([sys.executable, {FAKE!r}, {self.cls.name!r}]), "
                f"w.Job('o', 'SPAWN LATER', {str(self.cwd)!r}), {str(self.root / 'runs')!r})")
        caller = subprocess.Popen([sys.executable, "-c", code], cwd=pathlib.Path(__file__).parents[1])
        while not (self.cwd / "child.pid").exists():
            time.sleep(0.05)
        caller.kill()
        caller.wait()
        time.sleep(3)           # on POSIX the worker outlives its caller and finishes
        identity = w.attempt_dir(self.root / "runs", "o", 1) / "pid.json"
        if os.name != "nt":     # it may have ended before its start time was read
            identity.write_text(json.dumps({**json.loads(identity.read_text()), "born": None}))
        r = w.recover(self.p, self.root / "runs", "o", 1)
        self.assertEqual(r["state"], "unknown" if os.name == "nt" else "succeeded")
        self.assertFalse(alive(int((self.cwd / "child.pid").read_text() or 0)))
        self.assertFalse(identity.exists(), "a later recovery must not look for this number again")

    def test_recovery_leaves_a_reused_pid_alone(self):
        self.run_("ok")
        d = w.attempt_dir(self.root / "runs", "j", 1)
        self.assertFalse((d / "pid.json").exists())
        (d / "result.json").unlink()
        (d / "events.jsonl").write_text("")      # died before saying anything
        group = {} if os.name == "nt" else {"start_new_session": True}
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], **group)
        self.addCleanup(other.kill)
        born = w._born(other.pid)
        (d / "pid.json").write_text(json.dumps({"pid": other.pid, "born": born - 1}))
        w.recover(self.p, self.root / "runs", "j", 1)
        self.assertIsNone(other.poll(), "a different process with this pid must be left alone")
        (d / "pid.json").write_text(json.dumps({"pid": other.pid, "born": born}))
        w.recover(self.p, self.root / "runs", "j", 1)
        self.assertIsNotNone(other.wait(10))

    def test_no_api_keys_reach_the_worker(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "x", "ANTHROPIC_API_KEY": "x", "ANTHROPIC_AUTH_TOKEN": "x", "GH_TOKEN": "x"}):
            self.assertEqual(self.run_("ENV", schema=SCHEMA)["final"]["leaked"], [])

    def test_bad_jobs(self):
        for k in ({"job": "../x"}, {"mode": "root"}, {"timeout_s": 0}, {"session_id": "--last"}):
            with self.assertRaises(ValueError):
                self.run_("x", **k)


class CodexTest(Shared, unittest.TestCase):
    cls = w.Codex

    def test_flags_and_metered_login_refused(self):
        argv = self.run_("ENV", schema=SCHEMA)["final"]["argv"]
        self.assertIn('sandbox_mode="read-only"', argv)
        self.assertIn('forced_login_method="chatgpt"', argv)
        with self.assertRaises(w.AuthUnavailable):
            self.run_("x", w.Codex([sys.executable, FAKE, "codex-apikey"]), job="k")
        self.assertFalse((self.root / "runs/k").exists())


    def test_isolation_is_proven_or_refused(self):
        secret, control = self.root / "the-secret", self.root / "control"
        secret.write_text("x")
        control.mkdir()

        def check(style, secret=secret):
            w.Codex([sys.executable, FAKE, style]).check_isolation([secret], [control])
        check("codex")
        for style, why in (("codex-open", "can read"), ("codex-leaky", "can write"), ("codex-broken", "does not work")):
            with self.assertRaisesRegex(w.IsolationUnavailable, why):
                check(style)
        for path in ("missing-secret", "a&b-secret"):
            with self.assertRaisesRegex(w.IsolationUnavailable, "cannot be used"):
                check("codex", self.root / path)
        with mock.patch.object(w.subprocess, "run", side_effect=subprocess.TimeoutExpired("codex", 60)):
            with self.assertRaisesRegex(w.AuthUnavailable, "in time"):       # the runner pauses on it
                check("codex")

    def test_quota_is_the_fullest_window_and_unknown_is_not_zero(self):
        def quota(style):
            return w.Codex([sys.executable, FAKE, style]).quota(5)
        self.assertEqual(quota("codex"), {"percent": 96, "resets_at": 1798790000, "included": True})
        self.assertIs(quota("codex-spent")["included"], False)
        self.assertIsNone(quota("codex-silent"))
        self.assertIsNone(quota("codex-odd")["percent"])
        self.assertEqual(quota("codex-far"), {"percent": 96, "resets_at": None, "included": True})
        self.assertEqual(quota("codex-part")["percent"], 95.5)
        self.assertIs(quota("codex-bare")["included"], False)       # no windows, but a clear no
        self.assertIsNone(quota("codex-gone"))
        self.assertIsNone(w.Codex([str(self.root / "no-such-cli")]).quota(5))

    def test_quota_never_outlives_its_limit_or_leaves_a_process(self):
        pid = self.root / "pid"
        for style, limit in (("codex-child", 20), ("codex-stuck", 5), ("codex-flood", 20), ("codex-lines", 5)):
            t = time.time()
            got = w.Codex([sys.executable, FAKE, f"{style}@{pid}"]).quota(limit)
            self.assertEqual(got is None, style != "codex-child", style)
            self.assertLess(time.time() - t, 12, style)
            self.assertFalse(alive(int(pid.read_text())), style)


class Affordable(unittest.TestCase):
    def test_a_fresh_retry_reads_memory_again_but_a_resumed_session_keeps_its_prompt(self):
        for state, expected in (("failed", "new"), ("unknown", "old")):
            r = runner.Runner.__new__(runner.Runner)
            r.jobs = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
            r.project, r.log, r.admit = "jarvis", mock.Mock(), mock.Mock()
            r.config, r.heartbeat_s, r.effort, r.model = {"timeout_s": 5}, 1, "low", None
            prompts = []

            def run(provider, job, root, state=state, prompts=prompts, **kw):
                prompts.append(job.prompt)
                w.attempt_dir(root, job.job_id, job.attempt).mkdir()
                return {"state": state if job.attempt == 1 else "succeeded", "session_id": "session-1", "duration_s": 1, "usage": {}}
            snapshots = [(word, {"tokens": 1, "records": [], "contract": word}) for word in ("old", "new")]
            with mock.patch.object(runner.context, "load", side_effect=snapshots), mock.patch.object(w, "run", side_effect=run):
                _, used = r.job(mock.Mock(), mock.Mock(), "t", "plan", str, r.jobs, "read", role="planner", query="q")
            self.assertEqual((prompts, used["contract"]), (["old", expected], expected))

    def test_a_record_deleted_or_changed_since_is_never_sent_again(self):
        told = {"id": "p-1", "revision": 1, "status": "verified"}
        cases = {"unchanged": (dict(told), "old", "session-1"),
                 "deleted": (runner.GatewayError(404, "not_found", "gone"), "new", None),
                 "corrected": ({**told, "revision": 2}, "new", None),
                 "retired": ({**told, "status": "merged"}, "new", None)}
        for name, (now, prompt, session) in cases.items():
            for case in ("retry", "follow-up"):
                with self.subTest(name=name, case=case):
                    r = runner.Runner.__new__(runner.Runner)
                    r.jobs = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
                    r.project, r.log, r.admit = "jarvis", mock.Mock(), mock.Mock()
                    r.config, r.heartbeat_s, r.effort, r.model = {"timeout_s": 5}, 1, "low", None
                    client, sent = mock.Mock(), []
                    client.call.side_effect = [now] if isinstance(now, Exception) else None
                    client.call.return_value = now

                    def run(provider, job, root, sent=sent, case=case, **kw):
                        sent.append((job.prompt, job.session_id))
                        w.attempt_dir(root, job.job_id, job.attempt).mkdir(parents=True)
                        state = "unknown" if case == "retry" and len(sent) == 1 else "succeeded"
                        return {"state": state, "session_id": "session-1", "duration_s": 1, "usage": {}}
                    snapshots = [(word, {"tokens": 1, "records": [told]}) for word in ("old", "new")]
                    with mock.patch.object(runner.context, "load", side_effect=snapshots), mock.patch.object(w, "run", side_effect=run):
                        r.job(client, mock.Mock(), "t", "check", str, r.jobs, "read", role="checker", query="q")
                        if case == "follow-up":
                            r.job(client, mock.Mock(), "t", "checkp", str, r.jobs, "read", None, None, "session-1",
                                  role="checker", query="q")
                    self.assertEqual(sent[-1], (prompt, session))

    def test_a_paused_plan_reloads_context_but_an_existing_attempt_keeps_it(self):
        jobs = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        client = mock.Mock()
        client.call.return_value = {"reserved": True}
        provider = mock.Mock(**{"quota.return_value": {"included": True, "percent": 95, "resets_at": None}})

        def plan():
            r = runner.Runner.__new__(runner.Runner)
            r.jobs, r.project, r.log = jobs, "jarvis", mock.Mock()
            r.config, r._admitted = {"pause_at_percent": 95, "timeout_s": 5}, set()
            r.heartbeat_s, r.effort, r.model = 1, "low", None
            return r.job(client, provider, "t", "plan", str, jobs, "read", role="planner", query="query")

        (jobs / "plan").mkdir()
        w._write_atomic(jobs / "plan/context.json", ("old", {"tokens": 1, "records": []}))
        with mock.patch.object(runner.context, "load", return_value=("old", {"tokens": 1, "records": []})) as load, \
                mock.patch.object(w, "run") as run:
            with self.assertRaises(runner.Paused):
                plan()
            load.assert_not_called()
            self.assertFalse(w.attempt_dir(jobs, "plan", 1).exists())
            provider.quota.return_value = None
            load.side_effect = runner.context.NoContract("missing")
            with self.assertRaisesRegex(runner.context.NoContract, "missing"):
                plan()
            run.assert_not_called()
            load.side_effect = None
            load.return_value = ("new", {"tokens": 1, "records": []})
            run.return_value = {"state": "succeeded", "duration_s": 1, "usage": {}}
            plan()
            self.assertEqual(run.call_args.args[1].prompt, "new")
            w.attempt_dir(jobs, "plan", 1).mkdir()
            with mock.patch.object(w, "recover", return_value=run.return_value):
                plan()
            self.assertEqual(load.call_count, 2)

    def test_a_job_starts_only_with_subscription_room_and_a_reservation(self):
        r = runner.Runner.__new__(runner.Runner)
        r.config, r.log = {"pause_at_percent": 95}, lambda *a, **k: None
        for quota, reserved, error, why in (
                (None, True, None, ""), ({"percent": 94, "resets_at": 1, "included": None}, True, None, ""),
                ({"percent": 95, "resets_at": 1798790000, "included": True}, True, runner.Paused, "95%.*2027-01-01"),
                ({"percent": 40, "resets_at": None, "included": False}, True, runner.Paused, "included .* used up"),
                (None, False, runner.Spent, "job budget of t_1")):
            r._admitted, client, provider = set(), mock.Mock(), mock.Mock(**{"quota.return_value": quota})
            client.call.return_value = {"reserved": reserved}
            if not error:
                r.admit(client, provider, "t_1", "t_2-r1.1")
                r.admit(client, provider, "t_1", "t_2-r1.1")
                self.assertEqual((provider.quota.call_count, client.call.call_count), (1, 1))   # cleared once, not asked again
                continue
            with self.assertRaisesRegex(error, why):
                r.admit(client, provider, "t_1", "t_2-r1.1")
            self.assertEqual(client.call.called, not reserved)      # nothing is reserved for a job that waits


class RepairHistory(unittest.TestCase):
    def test_a_spent_budget_keeps_the_feedback_and_other_blocks_clear_it(self):
        runs = [{"outcome": "review_requested", "summary": "x"}, {"outcome": "changes_requested", "summary": "fix it"}]
        spent = {"outcome": "blocked", "summary": f"{runner.Spent.__name__}: the job budget of t_1 is used up"}
        self.assertEqual(runner.rounds_since_unblock([*runs, spent]), ["fix it"])
        self.assertEqual(runner.rounds_since_unblock([*runs, {"outcome": "blocked", "summary": "still not accepted"}]), [])
        self.assertEqual(runner.rounds_since_unblock([*runs, {"outcome": "blocked", "summary": None}, *runs]), ["fix it"])


class ClaudeTest(Shared, unittest.TestCase):
    cls = w.Claude

    def test_same_user_execution_is_refused(self):
        with self.assertRaisesRegex(w.IsolationUnavailable, "current user"):
            self.p.check_isolation(["control-secret"], [])

    def test_read_mode_has_no_write_tools(self):
        argv = self.run_("ENV", schema=SCHEMA)["final"]["argv"]
        self.assertEqual(argv[argv.index("--tools") + 1], "Read,Grep,Glob")
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "dontAsk")


class ProtectedPaths(unittest.TestCase):
    def test_workers_cannot_switch_off_the_checks_on_their_own_change(self):
        r = runner.Runner.__new__(runner.Runner)
        r.config = json.loads((runner.ROOT / "config/runner.json").read_text())
        for path in (".gitleaksignore", "sub/.gitleaksignore", ".GITLEAKS.toml", ".gitattributes", ".github/workflows/ci.yml",
                     "x/.codex/config.toml", "jarvis/runner.py", "jarvis/runner/__init__.py", "jarvis/report.py", "scripts/verify.py",
                     "LICENSE", "THIRD_PARTY_NOTICES.md", "licenses/ponytail-MIT.txt"):
            self.assertTrue(r.banned(path), path)
        for path in ("jarvis/new.py", "tests/test_report.py", "docs/STATE.md"):
            self.assertFalse(r.banned(path), path)


class TrustedCode(unittest.TestCase):
    def test_everything_the_runner_imports_is_protected(self):
        code = "import sys, jarvis.runner, jarvis.report; print(*[m for m in sys.modules if m.startswith('jarvis')])"
        r = runner.Runner.__new__(runner.Runner)
        r.config = json.loads((runner.ROOT / "config/runner.json").read_text(encoding="utf-8"))
        for m in subprocess.run([sys.executable, "-c", code], cwd=runner.ROOT, capture_output=True, text=True, check=True).stdout.split():
            path = m.replace(".", "/") + (".py" if "." in m else "/__init__.py")
            self.assertTrue(r.banned(path), path)
        self.assertTrue(r.banned(".ignore"))        # it could hide files from the checker's search


class SkillsOfTheHost(unittest.TestCase):
    """Codex would otherwise list every skill of the owner, and paste in any that a task names with a dollar sign."""
    def test_codex_is_told_not_to_list_them(self):
        argv = w.Codex(["codex"]).argv(w.Job("j", "p", "."), pathlib.Path("."))
        self.assertIn("skills.include_instructions=false", argv)

    def test_a_mention_in_untrusted_text_is_not_a_mention_any_more(self):
        got = w.Codex.plain("$skill-installer [$X](/a/SKILL.md) $UP-CASE $1 US$ 3")
        self.assertEqual(got, "$ skill-installer [$ X](/a/SKILL.md) $ UP-CASE $ 1 US$ 3")
        for role in (runner.PLANNER, runner.MAKER, runner.CHECKER):
            self.assertIn("stand for the two joined", role)

    def test_the_cli_receives_the_plain_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            w.run(w.Codex([sys.executable, FAKE, "codex"]), w.Job("j", "go $imagegen", tmp), pathlib.Path(tmp) / "runs")
            self.assertEqual((pathlib.Path(tmp) / "runs/j/a1/prompt.txt").read_text(encoding="utf-8"), "go $ imagegen")


class ReceiptsNeverDecide(unittest.TestCase):
    def test_a_failing_receipt_is_recorded_and_the_work_goes_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = runner.Runner.__new__(runner.Runner)
            r.jobs, r.skills, r.project, r.log = pathlib.Path(tmp), [], "jarvis", lambda *a, **k: None
            r.maker = r.checker = w.Codex(["codex"])
            (r.jobs / "j").mkdir()
            with mock.patch.object(runner.skills, "receipt", side_effect=AttributeError("odd output")):
                got = r.equip("maker", "", pathlib.Path(tmp))[1]("s", "j")
            self.assertIn("AttributeError", got["error"])

    def test_only_the_session_that_succeeded_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = runner.Runner.__new__(runner.Runner)
            r.jobs, r.skills, r.project, r.log = pathlib.Path(tmp), [], "jarvis", lambda *a, **k: None
            r.maker = r.checker = w.Codex(["codex"])
            for job, attempt, session in (("j", "a1", "dead"), ("j", "a2", "live"), ("jp", "a1", "live")):
                (r.jobs / job / attempt).mkdir(parents=True)
                (r.jobs / job / attempt / "events.jsonl").write_text("\n".join(json.dumps(e) for e in (
                    {"type": "thread.started", "thread_id": session},
                    {"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0, "aggregated_output": job + attempt}})))
            with mock.patch.object(runner.skills, "receipt", return_value={"selected": [], "skipped": []}) as seen:
                r.equip("checker", "", pathlib.Path(tmp))[1]("live", "j", "jp")
            self.assertEqual(seen.call_args.args[-1], ["ja2", "jpa1"])


class HostProblems(unittest.TestCase):
    def test_cpu_limit_is_never_unlimited(self):
        self.addCleanup(capability.cpus.cache_clear)
        def answer(code, out):
            capability.cpus.cache_clear()
            return mock.patch.object(capability.subprocess, "run", return_value=subprocess.CompletedProcess([], code, out, "no daemon"))
        for code, out in ((1, "0"), (0, "0"), (1, "8"), (0, "")):
            with answer(code, out), self.assertRaises(capability.SandboxUnavailable):
                capability.cpus()
        for out, limit in (("2", "2"), ("22", "4")):
            with answer(0, out):
                self.assertEqual(capability.cpus(), limit)
        capability.cpus.cache_clear()
        for problem in (FileNotFoundError("docker"), subprocess.TimeoutExpired("docker", 60)):
            with mock.patch.object(capability.subprocess, "run", side_effect=problem), self.assertRaises(capability.SandboxUnavailable):
                capability.cpus()

    def test_missing_cli_pauses_the_runner(self):
        absent = mock.Mock(side_effect=w.AuthUnavailable("not installed"))
        with mock.patch.dict(w.PROVIDERS, codex=absent), mock.patch.object(sys, "argv", ["runner"]), self.assertRaises(SystemExit) as e:
            runner.main()
        self.assertEqual(e.exception.code, 75)


if __name__ == "__main__":
    unittest.main()
