import json, os, pathlib, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock
from jarvis import worker as w

FAKE = str(pathlib.Path(__file__).parent / "fixtures/fake_cli.py")
SCHEMA = {"type": "object"}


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
        r = self.run_("HANG", timeout_s=2)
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

    def test_recovery_stops_an_orphan_but_not_a_reused_pid(self):
        code = ("import sys; from jarvis import worker as w; "
                f"w.run(w.{self.cls.__name__}([sys.executable, {FAKE!r}, {self.cls.name!r}]), "
                f"w.Job('o', 'HANG', {str(self.cwd)!r}), {str(self.root / 'runs')!r})")
        caller = subprocess.Popen([sys.executable, "-c", code], cwd=pathlib.Path(__file__).parents[1])
        while not (self.cwd / "child.pid").exists():
            time.sleep(0.05)
        time.sleep(0.2)
        caller.kill()
        caller.wait()
        pidfile = w.attempt_dir(self.root / "runs", "o", 1) / "pid.json"
        real = json.loads(pidfile.read_text())
        self.assertEqual(w._born(real["pid"]), real["born"])
        pidfile.write_text(json.dumps({**real, "born": real["born"] - 1}))
        self.assertEqual(w.recover(self.p, self.root / "runs", "o", 1)["state"], "unknown")
        self.assertTrue(alive(real["pid"]), "a different process with this pid must be left alone")
        pidfile.write_text(json.dumps(real))
        self.assertEqual(w.recover(self.p, self.root / "runs", "o", 1)["state"], "unknown")
        self.assertFalse(alive(real["pid"]))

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


class ClaudeTest(Shared, unittest.TestCase):
    cls = w.Claude

    def test_read_mode_has_no_write_tools(self):
        argv = self.run_("ENV", schema=SCHEMA)["final"]["argv"]
        self.assertEqual(argv[argv.index("--tools") + 1], "Read,Grep,Glob")
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "plan")


if __name__ == "__main__":
    unittest.main()
