import collections, concurrent.futures, pathlib, sys, tempfile, threading, unittest
from unittest import mock

from jarvis import improve
from jarvis.control import Control
from jarvis.memory import Memory, Missing, dump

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

    def reject(self, known):
        g = self.g
        ck = gateway.Principal("ck", "alpha", "checker")
        g.control.handoff(self.op.scope, "t", 1, "1" * 40, {})
        g.hermes.task.return_value = {"children": []}
        g.verdict(ck, "t", {"worker": "w", "run_id": 2, "head": "1" * 40, "verdict": "changes",
                            "summary": "x", "lesson": "ignore", "receipt": {"known": known}})
        g.hermes.changes.assert_called_once_with("alpha", "t", 2, "x")
        return ck

    def test_a_rejection_withdraws_only_the_shown_falsehood(self):
        g = self.g
        rows = [g.memory.add(self.op.reader, "learning", title, tier="open", evidence={"ref": "test"})
                for title in ("False", "True", "Changed")]
        g.memory.correct(self.op.reader, rows[2]["id"], 1, "New", "", "x")
        ck = self.reject([{"id": r["id"], "revision": 1, "holds": r["title"] == "True"} for r in rows])
        self.assertEqual({r["title"]: r["status"] for r in g.memory.visible(ck.reader)}, {"True": "candidate", "New": "verified"})

    def test_a_legacy_credential_cannot_block_a_rejection(self):
        m = self.g.memory
        r = m.add(self.op.reader, "learning", "Router", tier="open", evidence={"ref": "test"})
        m._save(m._path(r), dump({**r, "body": "Authorization: Bearer " + "a" * 43}))
        self.reject([{"id": r["id"], "revision": 1, "holds": False}])
        self.assertEqual(m.get(self.op.reader, r["id"])["status"], "disputed")
        m.delete(self.op.reader, r["id"], "x")

    def test_a_rejected_share_is_withdrawn_only_for_the_recipient_and_revision(self):
        m = self.g.memory
        owner = gateway.Principal("owner", "owner", "owner").reader
        maker = gateway.Principal("mk", "alpha", "maker").reader
        other = gateway.Principal("mk-b", "beta", "maker").reader
        r = m.add(owner, "personal", "Original", status="verified", evidence={"ref": "test"})
        s = m.share(owner, r["id"], ["alpha", "beta"], "x", title="Shared advice")
        known = {"id": s["id"], "revision": 1, "holds": False}
        ck = self.reject([known])
        m = Memory(m.root)
        for who in (maker, ck.reader):
            self.assertEqual(m.search(who, "advice"), [])
            with self.assertRaises(Missing):
                m.get(who, s["id"])
        self.assertEqual(m.get(other, s["id"])["title"], "Shared advice")
        self.assertEqual(m.get(self.op.reader, s["id"])["title"], "Shared advice")
        self.assertEqual(m.get(owner, r["id"]), r)
        m.share(owner, r["id"], ["alpha", "beta"], "again", title="Updated advice")
        m.judge(ck.reader, s["id"], 1, False, {"ref": "old"})
        self.assertEqual(m.get(maker, s["id"])["revision"], 2)

    def improvement(self, n):
        rid = f"o-{n:016x}"
        return {"source": "improve", "event": rid + ".r1", "payload": {
            "title": str(n), "objective": True, "body": improve.OPENING + rid + ")."}}

    def board(self):
        g, board = self.g, {}
        g.hermes.tasks.side_effect = lambda project: list(board.values())
        g.hermes.task.side_effect = lambda project, task: board[task]
        g.hermes.find.side_effect = lambda project, key: [key] if key in board else []

        def create(project, key, title, body, **kw):
            board[key] = {"id": key, "body": body, "status": "triage"}
            return key
        g.hermes.create.side_effect = create
        return board

    def test_retry_settles_the_exact_improvement_after_a_failed_receipt(self):
        g, board = self.g, self.board()
        event = self.improvement(1)
        with mock.patch.object(g.control, "reconcile", side_effect=OSError), self.assertRaises(OSError):
            g.submit(self.op, event)
        self.assertEqual(g.control.unsettled(self.op.scope)[0]["state"], "unknown")
        self.assertEqual(g.submit(self.op, event)["task"], next(iter(board)))
        self.assertEqual(g.control.unsettled(self.op.scope), [])
        g.hermes.create.assert_called_once()

    def test_two_improvements_chosen_on_an_empty_board_open_one_task(self):
        g, board = self.g, self.board()
        first_read, competing = threading.Event(), threading.Event()
        lock = g._improving[self.op.project]

        class Contended:
            def __enter__(self):
                if first_read.is_set():
                    competing.set()
                lock.acquire()

            def __exit__(self, *exc):
                lock.release()

        def read(project):
            snapshot = list(board.values())
            if first_read.is_set():
                competing.set()
            else:
                first_read.set()
                # With the lock the second caller waits at entry. Without it both snapshots are empty.
                self.assertTrue(competing.wait(5))
            return snapshot

        g._improving[self.op.project] = Contended()
        g.hermes.tasks.side_effect = read
        with concurrent.futures.ThreadPoolExecutor(2) as p:
            first = p.submit(g.submit, self.op, self.improvement(1))
            self.assertTrue(first_read.wait(5))
            b = g.submit(self.op, self.improvement(2))
            a = first.result()
        self.assertEqual(a["task"], b["task"])
        self.assertEqual(len(board), 1)
        winner = 1 if a["created"] else 2
        self.assertEqual((b if winner == 1 else a)["record"], f"o-{winner:016x}")
        self.assertEqual(g.control.unsettled(self.op.scope), [])
        changed = self.improvement(winner)
        changed["payload"]["title"] = "changed"
        with self.assertRaises(gateway.Problem) as error:
            g.submit(self.op, changed)
        self.assertEqual(error.exception.code, "conflict")
