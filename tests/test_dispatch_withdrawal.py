"""A record is withdrawn while Runner.job is dispatching. A hook makes the change at an exact point; nothing sleeps.

Real Runner.job, real worker.run, real Memory and gateway task resolution. The provider is a small script that saves
what it was handed, and the sessions it resumes are their transcripts. Hermes is a stand-in.
"""
import collections, json, pathlib, sys, tempfile, threading, unittest
from unittest import mock

from jarvis import improve, runner, worker
from jarvis.client import GatewayError
from jarvis.memory import Memory, Missing, Reader

if sys.platform == "win32":
    with mock.patch.dict(sys.modules, fcntl=mock.Mock()):
        from jarvis import gateway
else:
    from jarvis import gateway

OP, CK = Reader("op", "alpha", "operator"), Reader("ck", "alpha", "checker")
SECRET_WORD = "qzsecret"


class Hermes:
    def __init__(self):
        self.t = {}

    def tasks(self, project):
        return list(self.t.values())

    def task(self, project, i):
        return self.t.get(i)

    def archive(self, project, i):
        self.t[i]["status"] = "archived"


class Provider:
    name = "fake"

    def __init__(self, world):
        self.w = world

    def quota(self):
        return None

    def check_auth(self):
        self.w.at("sign-in check")
        return "subscription"

    def version(self):
        self.w.at("version check")
        return "1"

    def plain(self, prompt):
        return prompt

    def env(self, extra=None):
        return worker.worker_env(extra)

    def argv(self, job, d):
        return [sys.executable, "-c", "import sys,pathlib; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())",
                str(d / "handed.txt")]

    def parse(self, events):
        self.w.at("handed over")
        state = self.w.ends.pop(0) if self.w.ends else "ok"
        if state == "kill":         # the runner dies before it stores a result; the next one classifies the attempt
            raise KeyboardInterrupt
        return {"session_id": "session-0001", "final": "{}", "usage": None, "ok": True, "terminal": state == "ok", "error": None}


class World:
    def __init__(self, root, improvement):
        self.root = pathlib.Path(root)
        self.hooks, self.ends, self.said = {}, [], []
        g = self.g = gateway.Gateway.__new__(gateway.Gateway)
        g.memory, g.hermes = Memory(self.root / "memory"), Hermes()
        g.control = mock.Mock()
        tags = ["improvement"] if improvement else []
        self.r = g.memory.add(OP, "operational", f"fact {SECRET_WORD}", tags=tags, tier="open", status="verified",
                              evidence={"ref": "x"})
        body = f"{improve.OPENING}{self.r['id']}) revision 1.\n\nDo it." if improvement else "Do the fact work."
        g.hermes.t["t_1"] = {"id": "t_1", "title": "fact task", "body": body, "status": "running", "parents": []}
        run = runner.Runner.__new__(runner.Runner)
        run.state = run.jobs = self.root / "jobs"
        run.project, run.name, run.config = "jarvis", "runner", {"timeout_s": 60, "pause_at_percent": 90}
        run.effort, run.model, run.heartbeat_s, run._admitted, run.log = "medium", None, 60, set(), lambda *a, **k: None
        self.run = run

    def at(self, point):
        change = self.hooks.pop(point, None)
        if change:
            change()

    def withdraw(self, how):
        m, rid = self.g.memory, self.r["id"]

        def change():
            if how == "delete":
                m.delete(OP, rid, "x")
            elif how == "correct":
                m.correct(OP, rid, 1, "fact replaced", "", "x")
            else:                       # an improvement found false is resolved, any other record disputed
                m.judge(CK, rid, 1, False, {"ref": "y", "objective": "u"})
            if how != "dispute":        # what Gateway._memory does after these
                self.g._withdraw("alpha")
        return change

    def call(self, path, body=None):
        if path == "memory/search":
            rows = self.g.memory.search(CK, body["query"], kinds=body["kinds"], limit=body["limit"], budget=body["budget"])
            self.at("context read")
            return {"records": rows}
        if path.startswith("memory/"):
            try:
                got = self.g.memory.get(CK, path[7:])
            except Missing:
                raise GatewayError(404, "not-found", "gone") from None
            self.at("resume check")
            return got
        if path.startswith("tasks/"):
            return dict(self.g._task("alpha", "t_1"))
        self.at("budget")
        return {"reserved": True}

    def job(self, task, jid="c1", session=None):
        """`task` is what the claim handed out, so its words are from before any later change."""
        text = f"{task['title']}\n{task['body']}"
        before = set(self.run.jobs.glob("*/a*/handed.txt"))
        try:
            return self.run.job(self, Provider(self), "obj", jid, lambda told: text + "\n" + told, self.root, "read",
                                claim="t_1", session=session, role="checker", query=text)[0]
        finally:
            for f in sorted(set(self.run.jobs.glob("*/a*/handed.txt")) - before, key=lambda f: f.parent.name):
                resumed = json.loads((f.parent / "job.json").read_text(encoding="utf-8"))["session_id"]
                self.said.append(((self.said[-1][0] if resumed and self.said else "") + f.read_text(encoding="utf-8"),))

    def cut_off_then_retry(self, task):
        """The first runner is killed after the prompt left; the next finds the attempt unknown and goes on."""
        self.ends = ["kill", "cut"]
        try:
            self.job(task)
        except KeyboardInterrupt:
            pass
        self.job(task)

    def claim(self):
        return self.call("tasks/t_1")


class Base(unittest.TestCase):
    def world(self, improvement=False):
        return World(self.enterContext(tempfile.TemporaryDirectory()), improvement)

    def assert_not_sent(self, w, task):
        try:
            w.job(task)
        except runner.ClaimLost:
            pass
        self.assertEqual(w.hooks, {}, "the hook did not fire")
        self.assertNotIn(SECRET_WORD, "".join(s for s, in w.said))


class FinishedBeforeHandOver(Base):
    """The withdrawal is complete before the worker process gets the prompt, so the text must not be in it."""
    def memory_context(self, point):
        for how in ("delete", "correct", "dispute"):
            with self.subTest(how=how):
                w = self.world()
                task = w.claim()
                w.hooks[point] = w.withdraw(how)
                self.assert_not_sent(w, task)

    def test_after_the_context_was_read(self):
        self.memory_context("context read")

    def test_during_the_sign_in_check(self):
        self.memory_context("sign-in check")

    def test_during_the_version_check(self):
        self.memory_context("version check")

    def test_after_the_resume_check(self):
        for how in ("delete", "correct", "dispute"):
            with self.subTest(how=how):
                w = self.world()
                task = w.claim()
                # The record is asked for twice, once for each list that names it. Change it after the last reply.
                last = lambda how=how, w=w: w.hooks.update({"resume check": w.withdraw(how)})
                w.hooks["handed over"] = lambda w=w, last=last: w.hooks.update({"resume check": last})
                w.cut_off_then_retry(task)
                self.assertEqual((w.hooks, len(w.said)), ({}, 2))
                self.assertNotIn(SECRET_WORD, w.said[-1][0])

    def test_the_task_text_after_the_archived_check(self):
        for how in ("delete", "correct"):
            for point in ("budget", "sign-in check", "version check"):
                with self.subTest(how=how, point=point):
                    w = self.world(improvement=True)
                    task = w.claim()
                    w.hooks[point] = w.withdraw(how)
                    self.assert_not_sent(w, task)

    def test_between_the_claim_and_the_dispatch(self):
        for how in ("delete", "correct"):
            with self.subTest(how=how):
                w = self.world(improvement=True)
                task = w.claim()
                w.withdraw(how)()
                with self.assertRaises(runner.ClaimLost):
                    w.job(task)
                self.assertEqual(w.said, [])

    def test_memory_that_keeps_changing_ends_with_an_error_and_sends_nothing(self):
        w = self.world()
        task = w.claim()
        w.run.holds = lambda *a: False
        with self.assertRaisesRegex(RuntimeError, "did not finish"):
            w.job(task)
        self.assertEqual(w.said, [])

    def test_while_the_gateway_resolves_the_reference(self):
        w = self.world(improvement=True)
        real = w.g.memory.get

        def get(who, rid):
            got = real(who, rid)
            w.g.memory.get = real
            w.withdraw("delete")()
            return got
        w.g.memory.get = get
        task = w.claim()        # read just before the deletion, so the reply still carries the words
        self.assertIn(SECRET_WORD, task["body"])
        with self.assertRaises(runner.ClaimLost):
            w.job(task)
        self.assertEqual(w.said, [])


class FinishedAfterHandOver(Base):
    """Nothing can take the text back. It must not be resumed or sent again."""
    def test_a_cut_off_session_is_not_resumed(self):
        for how in ("delete", "correct", "dispute"):
            with self.subTest(how=how):
                w = self.world()
                task = w.claim()
                w.hooks["handed over"] = w.withdraw(how)
                w.cut_off_then_retry(task)
                self.assertIn(SECRET_WORD, w.said[0][0])            # it had left
                self.assertNotIn(SECRET_WORD, w.said[-1][0])        # a new session, not the old one

    def test_a_session_that_still_holds_is_resumed(self):
        w = self.world()
        w.cut_off_then_retry(w.claim())
        job = json.loads((w.run.jobs / "c1/a2/job.json").read_text(encoding="utf-8"))
        self.assertEqual(job["session_id"], "session-0001")

    def test_a_follow_up_starts_afresh(self):
        w = self.world()
        task = w.claim()
        r = w.job(task)
        w.withdraw("delete")()
        w.job(task, "c1p", r["session_id"])
        self.assertNotIn(SECRET_WORD, w.said[-1][0])

    def test_a_follow_up_of_withdrawn_work_does_not_start(self):
        w = self.world(improvement=True)
        task = w.claim()
        r = w.job(task)
        w.withdraw("delete")()
        with self.assertRaises(runner.ClaimLost):
            w.job(task, "c1p", r["session_id"])
        self.assertEqual(len(w.said), 1)


if __name__ == "__main__":
    unittest.main()
