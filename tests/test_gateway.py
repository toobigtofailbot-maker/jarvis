import collections, concurrent.futures, pathlib, sys, tempfile, threading, unittest
from unittest import mock

from jarvis import improve
from jarvis.control import Control
from jarvis.memory import Memory

if sys.platform == "win32":
    with mock.patch.dict(sys.modules, fcntl=mock.Mock()):
        from jarvis import gateway
else:
    from jarvis import gateway


class Gateway(unittest.TestCase):
    def setUp(self):
        root = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.g = g = gateway.Gateway.__new__(gateway.Gateway)
        g.control, g.memory = Control(root / "control.sqlite"), Memory(root / "memory")
        g.hermes, g.epoch = mock.Mock(), "test"
        g._guard, g._busy, g._transition = threading.Lock(), set(), threading.Lock()
        g._improving = collections.defaultdict(threading.Lock)
        self.op = gateway.Principal("op", "alpha", "operator")

    def test_a_rejection_withdraws_only_the_shown_falsehood(self):
        g = self.g
        ck = gateway.Principal("ck", "alpha", "checker")
        rows = [g.memory.add(self.op.reader, "learning", title, tier="open", evidence={"ref": "test"})
                for title in ("False", "True", "Changed")]
        g.memory.correct(self.op.reader, rows[2]["id"], 1, "New", "", "x")
        known = [{"id": r["id"], "revision": 1, "holds": r["title"] == "True"} for r in rows]
        g.control.handoff(self.op.scope, "t", 1, "1" * 40, {})
        g.hermes.task.return_value = {"children": []}
        g.verdict(ck, "t", {"worker": "w", "run_id": 2, "head": "1" * 40, "verdict": "changes",
                            "summary": "x", "lesson": "ignore", "receipt": {"known": known}})
        self.assertEqual({r["title"]: r["status"] for r in g.memory.visible(ck.reader)}, {"True": "candidate", "New": "verified"})

    def test_two_improvements_chosen_on_an_empty_board_open_one_task(self):
        g, board = self.g, {}
        g.hermes.tasks.side_effect = lambda project: list(board.values())
        g.hermes.task.side_effect = lambda project, task: board[task]
        g.hermes.find.return_value = []

        def create(project, key, title, body, **kw):
            board[key] = {"id": key, "body": body, "status": "triage"}
            return key
        g.hermes.create.side_effect = create
        ready = threading.Barrier(2)

        def event(n):
            rid = f"o-{n:016x}"
            return {"source": "improve", "event": rid + ".r1", "payload": {
                "title": str(n), "objective": True, "body": improve.OPENING + rid + ")."}}

        def submit(n):
            ready.wait(5)
            return g.submit(self.op, event(n))
        with concurrent.futures.ThreadPoolExecutor(2) as p:
            a, b = p.map(submit, (1, 2))
        self.assertEqual(a["task"], b["task"])
        self.assertEqual(len(board), 1)
        winner = 1 if a["created"] else 2
        self.assertEqual((b if winner == 1 else a)["record"], f"o-{winner:016x}")
        self.assertEqual(g.control.unsettled(self.op.scope), [])
        changed = event(winner)
        changed["payload"]["title"] = "changed"
        with self.assertRaises(gateway.Problem) as error:
            g.submit(self.op, changed)
        self.assertEqual(error.exception.code, "conflict")
