"""Runs against real pinned Hermes inside the runtime image. See scripts/verify.py."""
import collections, concurrent.futures as cf, hashlib, json, multiprocessing as mp, pathlib, random, signal
import sqlite3, subprocess, sys, tempfile, time, unittest, urllib.request

from jarvis import improve
from jarvis.client import Client, GatewayError
from jarvis.hermes_bridge import Hermes, remote_key

HERE = pathlib.Path(__file__).parent
PEOPLE = [("in-a", "alpha", "ingress"), ("mk-a", "alpha", "maker"), ("ck-a", "alpha", "checker"),
          ("op-a", "alpha", "operator"), ("in-b", "beta", "ingress"), ("mk-b", "beta", "maker"),
          ("op-b", "beta", "operator"), ("owner", "owner", "owner")]
H1, H2 = "1" * 40, "2" * 40
OK = {"tests_passed": True, "tested_head": H1}


def free_port():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = pathlib.Path(self.tmp.name)
        self.principals = self.state / "principals.json"
        self.principals.write_text(json.dumps([
            {"name": n, "project": p, "role": r, "token_sha256": hashlib.sha256(f"tok-{n}".encode()).hexdigest()}
            for n, p, r in PEOPLE]))
        self.proc = None

    def tearDown(self):
        self.kill()
        self.tmp.cleanup()

    def start(self, crash=None):
        self.port = free_port()
        cmd = [sys.executable, "-m", "jarvis.gateway", "--state", str(self.state), "--principals",
               str(self.principals), "--port", str(self.port)] if not crash else \
              [sys.executable, str(HERE / "crash_gateway.py"), crash, str(self.state), str(self.principals), str(self.port)]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL)
        for _ in range(1200):       # a busy host took more than 10 s once; a gateway that died is noticed at once
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/healthz", timeout=1) as r:
                    return json.load(r)
            except OSError:
                self.assertIsNone(self.proc.poll(), "gateway exited")
                time.sleep(0.05)
        self.fail("gateway did not start")

    def kill(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGKILL)
        if self.proc:
            self.proc.wait(10)

    def c(self, name, **k):
        return Client(f"http://127.0.0.1:{self.port}", f"tok-{name}", **k)

    def native(self, project="alpha"):
        """Native truth, read straight from the Hermes board file."""
        db = sqlite3.connect(f"file:{self.state}/hermes/kanban/boards/{project}/kanban.db?mode=ro", uri=True)
        try:
            return db.execute("SELECT id,idempotency_key,status FROM tasks").fetchall()
        finally:
            db.close()

    def event(self, n, title="work", **k):
        return {"source": "test", "event": str(n), "payload": {"title": title, **k}}

    def refused(self, status, fn, *a):
        with self.assertRaises(GatewayError) as e:
            fn(*a)
        self.assertEqual(e.exception.status, status, e.exception)
        return e.exception.code


def _contend(home, keys, ready, go, out):
    h = Hermes(home, [])
    with h.board("race") as c:      # an initialised connection, like any long-lived process
        for key in keys:
            ready.wait(30)
            go.wait(30)
            out.put(h.kb.create_task(c, title="one event", idempotency_key=key, board="race"))


class DefectReproduction(unittest.TestCase):
    def test_unguarded_native_create_duplicates(self):
        """Known upstream defect: the key lookup happens before the write transaction."""
        ctx, dup, keys = mp.get_context("spawn"), 0, [f"k{i}" for i in range(10)]
        with tempfile.TemporaryDirectory() as home:
            h = Hermes(home, ["race"])
            ready, go, out = ctx.Barrier(4), ctx.Barrier(4), ctx.Queue()
            ps = [ctx.Process(target=_contend, args=(home, keys, ready, go, out), daemon=True) for _ in range(3)]
            [p.start() for p in ps]
            lock = sqlite3.connect(str(h.kb.kanban_db_path("race")), isolation_level=None)
            for key in keys:
                ready.wait(30)
                lock.execute("BEGIN IMMEDIATE")     # hold the writer so every lookup finishes first
                go.wait(30)
                time.sleep(0.2)
                lock.execute("ROLLBACK")
                [out.get(timeout=30) for _ in ps]
                dup += len(h.find("race", key)) > 1
            lock.close()
            [p.join(10) for p in ps]
        print(f"\n[evidence] unguarded native duplication: {dup}/{len(keys)} rounds")
        self.assertEqual(dup, len(keys), "upstream may have fixed the race; revisit the gateway rationale")


def _burst(args):
    url, n, body = args
    c = Client(url, "tok-in-a")
    with cf.ThreadPoolExecutor(20) as p:
        return [r["task"] for r in p.map(lambda _: c.call("events", body), range(n))]


class Ingress(Base):
    def test_identical_concurrent_events_make_one_task(self):
        self.start()
        url = f"http://127.0.0.1:{self.port}"
        with cf.ProcessPoolExecutor(5, mp_context=mp.get_context("spawn")) as p:
            ids = sum(p.map(_burst, [(url, 60, self.event(1))] * 5), [])
        rows = self.native()
        print(f"\n[evidence] {len(ids)} concurrent submissions from 5 processes -> {len(rows)} native task(s)")
        self.assertEqual((len(ids), len(set(ids)), len(rows)), (300, 1, 1))
        self.assertEqual(rows[0][:2], (ids[0], remote_key("alpha", "test", "1")))

    def test_conflicting_payloads(self):
        self.start()
        c = self.c("in-a")

        def send(i):
            try:
                return c.call("events", self.event(1, f"variant-{i % 2}"))["task"]
            except GatewayError as e:
                return e.code
        with cf.ThreadPoolExecutor(24) as p:
            got = collections.Counter(p.map(send, range(100)))
        self.assertEqual(sorted(got.values()), [50, 50])
        self.assertEqual(got["conflict"], 50)
        self.assertEqual(len(self.native()), 1)

    def test_archived_event_is_not_recreated(self):
        self.start()
        t = self.c("in-a").call("events", self.event(1))["task"]
        self.c("op-a").call(f"tasks/{t}/archive", {})
        self.assertEqual(self.c("in-a").call("events", self.event(1)), {"task": t, "created": False})
        self.assertEqual(self.native(), [(t, remote_key("alpha", "test", "1"), "archived")])

    def test_lost_ledger_does_not_duplicate(self):
        self.start()
        t = self.c("in-a").call("events", self.event(1))["task"]
        self.kill()
        [f.unlink() for f in self.state.glob("control.sqlite*")]
        self.start()
        self.assertEqual(self.c("in-a").call("events", self.event(1)), {"task": t, "created": False})

    def test_transient_native_fault_heals_without_restart(self):
        self.start(crash="flaky")       # first native lookup, and first create, raise
        c = self.c("in-a", retries=0)
        self.refused(500, c.call, "events", self.event(1))
        self.refused(500, c.call, "events", self.event(1))
        self.assertEqual(len(self.c("op-a").call("unsettled")["unsettled"]), 1)
        t = c.call("events", self.event(1))
        self.assertEqual([r[0] for r in self.native()], [t["task"]])
        self.assertEqual(self.c("op-a").call("unsettled")["unsettled"], [])

    def test_one_source_cannot_exhaust_the_gateway(self):
        import socket
        self.start()
        idle = [socket.create_connection(("127.0.0.1", self.port)) for _ in range(400)]
        time.sleep(0.5)
        threads = int(next(x for x in pathlib.Path(f"/proc/{self.proc.pid}/status").read_text().splitlines()
                           if x.startswith("Threads")).split()[1])
        self.assertLess(threads, 120)
        other = socket.create_connection(("127.0.0.1", self.port), source_address=("127.0.0.2", 0))
        other.sendall(b"GET /healthz HTTP/1.0\r\n\r\n")
        self.assertIn(b"200", other.recv(100))
        [s.close() for s in [*idle, other]]

    def test_invalid_input(self):
        self.start()
        c = self.c("in-a")
        for bad in ({}, {"source": "s", "event": "e", "payload": []}, self.event(1, " "), self.event(1, "x", priority=True),
                    self.event(1, "nul\0")):
            self.refused(400, c.call, "events", bad)
        self.refused(413, c.call, "events", self.event(1, "x", body="y" * 300_000))
        self.assertEqual(self.native(), [])


class Crash(Base):
    def crash(self, point, expected):
        self.start(crash=point)
        self.refused(0, self.c("in-a", retries=0).call, "events", self.event(1))
        self.assertEqual(self.proc.wait(10), -signal.SIGKILL)
        self.assertEqual(self.start()["recovered"], expected)
        r = self.c("in-a").call("events", self.event(1))
        self.assertEqual([x[0] for x in self.native()], [r["task"]])
        return r["created"]

    def test_killed_before_native_create(self):
        self.assertTrue(self.crash("before", {"found": 0, "absent": 1}))

    def test_killed_after_native_create_before_receipt(self):
        self.assertFalse(self.crash("after", {"found": 1, "absent": 0}))

    def test_repeated_kills_under_load(self):
        random.seed(7)
        for round_ in range(5):
            self.start()
            c = self.c("in-a", retries=0, timeout=5)

            def send(i, c=c):
                try:
                    return bool(c.call("events", self.event(i)))
                except GatewayError:
                    return False
            with cf.ThreadPoolExecutor(16) as p:
                jobs = [p.submit(send, i % 40) for i in range(round_ * 40, round_ * 40 + 160)]
                time.sleep(random.uniform(0.02, 0.3))
                self.kill()
                cf.wait(jobs)
        self.start()
        c = self.c("in-a")
        ids = [c.call("events", self.event(i))["task"] for i in range(40)]
        keys = collections.Counter(r[1] for r in self.native())
        print(f"\n[evidence] 5 SIGKILLs under load: {len(keys)} events, max copies {max(keys.values())}")
        self.assertEqual((len(set(ids)), len(keys), max(keys.values())), (40, 40, 1))

    def test_second_gateway_is_refused(self):
        self.start()
        r = subprocess.run([sys.executable, "-m", "jarvis.gateway", "--state", str(self.state), "--principals",
                            str(self.principals), "--port", "0"], capture_output=True, text=True, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("already owns", r.stderr)


class Authority(Base):
    def setUp(self):
        super().setUp()
        self.start()

    def test_credentials_and_roles(self):
        anon = Client(f"http://127.0.0.1:{self.port}", "wrong")
        self.refused(401, anon.call, "events", self.event(1))
        self.refused(401, anon.call, "tasks")
        for who, path, body in (("mk-a", "events", self.event(1)), ("ck-a", "events", self.event(1)),
                                ("in-a", "claims", {"worker": "w"}), ("ck-a", "claims", {"worker": "w"}),
                                ("mk-a", "reviews", {"worker": "w"}), ("mk-a", "tasks/t/verdict", {}),
                                ("ck-a", "tasks/t/handoff", {}), ("mk-a", "budget", {"period": "d", "cap": 9})):
            self.assertEqual(self.refused(403, self.c(who).call, path, body), "forbidden")
        self.assertEqual(self.native(), [])

    def test_projects_do_not_see_each_other(self):
        a = self.c("in-a").call("events", {**self.event(1), "project": "beta"})["task"]
        b = self.c("in-b").call("events", self.event(1))["task"]
        self.assertNotEqual(a, b)
        self.assertEqual([r[0] for r in self.native("alpha")], [a])
        self.assertEqual([r[0] for r in self.native("beta")], [b])
        self.refused(404, self.c("in-b").call, f"tasks/{a}")
        self.assertEqual(self.c("mk-b").call("claims", {"worker": "w"})["task"]["id"], b)
        self.assertIsNone(self.c("mk-b").call("claims", {"worker": "w2"})["task"])

    def test_budget_is_capped_under_concurrency(self):
        self.c("op-a").call("budget", {"period": "d", "cap": 5})
        with cf.ThreadPoolExecutor(20) as p:
            got = list(p.map(lambda i: self.c("mk-a").call(
                "reservations", {"period": "d", "job": f"j{i}", "units": 1})["reserved"], range(40)))
        self.assertEqual(sum(got), 5)

    def test_an_objective_brings_a_job_budget_that_grows_with_its_steps(self):
        def spend(t, n, who="mk-a"):
            with cf.ThreadPoolExecutor(20) as p:
                return sum(p.map(lambda i: self.c(who).call(
                    "reservations", {"period": t, "job": f"j{i}", "units": 1})["reserved"], range(n)))
        root = self.c("in-a").call("events", self.event(1, objective=True))["task"]
        self.assertEqual(spend(root, 40), 24)
        self.c("mk-a").call(f"tasks/{root}/decompose", {"children": [{"title": x, "body": x} for x in ("one", "two")]})
        self.assertEqual(spend(root, 90), 66)       # repeats of the first 24 count as granted, not as new
        self.assertEqual(spend(root, 5, "mk-b"), 0)         # another project's objective
        self.assertEqual(spend("2026-12-31", 5), 0)         # neither an objective nor a budget someone set
        self.c("op-a").call("budget", {"period": root, "cap": 68})
        self.assertEqual(spend(root, 90), 68)


class Lifecycle(Base):
    def setUp(self):
        super().setUp()
        self.start()
        self.mk, self.ck = self.c("mk-a"), self.c("ck-a")

    def status(self, t):
        return self.mk.call(f"tasks/{t}")["status"]

    def give(self, head, worker="w"):
        got = self.mk.call("claims", {"worker": worker})
        t, run = got["task"]["id"], got["run_id"]
        self.mk.call(f"tasks/{t}/handoff", {"worker": worker, "run_id": run, "head": head, "evidence": {"log": "x"}})
        return t, run

    def judge(self, t, head, verdict, **receipt):
        got = self.ck.call("reviews", {"worker": "r"})
        body = {"worker": "r", "run_id": got["run_id"], "head": head, "verdict": verdict, "summary": verdict,
                "receipt": receipt, "lesson": "learned"}
        return body, self.ck.call(f"tasks/{t}/verdict", body)

    def test_rejection_withdraws_only_the_false_record_at_the_shown_revision(self):
        op = self.c("op-a")
        rows = [op.call("memory", {"kind": "project", "title": title, "tier": "open", "source": "test"})
                for title in ("False", "True", "Changed")]
        op.call(f"memory/{rows[2]['id']}/correct", {"revision": 1, "title": "New", "reason": "x"})
        self.c("in-a").call("events", self.event(1))
        t, _ = self.give(H1)
        known = [{"id": r["id"], "revision": 1, "holds": r["title"] == "True"} for r in rows]
        self.judge(t, H1, "changes", known=known)
        self.assertEqual({r["title"] for r in self.mk.call("memory")["records"]}, {"True", "New"})
        self.assertEqual(self.mk.call("knowledge")["knowledge"], [])

    def test_objective_to_acceptance_with_repair(self):
        root = self.c("in-a").call("events", self.event(1, "objective", objective=True))["task"]
        self.assertEqual(self.status(root), "triage")
        self.assertIsNone(self.mk.call("claims", {"worker": "w"})["task"])
        plan = {"children": [{"title": "one", "body": "b"}, {"title": "two", "body": "b", "parents": [0]}]}
        one, two = self.mk.call(f"tasks/{root}/decompose", plan)["children"]
        self.assertEqual(self.mk.call(f"tasks/{root}/decompose", plan)["children"], [one, two])   # replay
        self.assertEqual([self.status(x) for x in (root, one, two)], ["todo", "ready", "todo"])
        t, _ = self.give(H1)
        self.assertEqual((t, self.status(one)), (one, "review"))
        body, _ = self.judge(one, H1, "changes")
        self.assertTrue(self.ck.call(f"tasks/{one}/verdict", body)["replayed"])
        self.refused(409, self.ck.call, f"tasks/{one}/verdict", {**body, "verdict": "accept"})
        self.assertEqual(self.status(one), "ready")
        self.give(H2)
        got = self.ck.call("reviews", {"worker": "r"})
        v = {"worker": "r", "run_id": got["run_id"], "verdict": "accept", "summary": "ok"}
        path = f"tasks/{one}/verdict"
        self.assertEqual(self.refused(409, self.ck.call, path, {**v, "head": H1, "receipt": OK}), "stale")
        self.assertEqual(self.refused(409, self.ck.call, path, {**v, "head": H2, "receipt": OK}), "unverified")
        good = {**v, "head": H2, "receipt": {"tests_passed": True, "tested_head": H2}, "lesson": "learned"}
        self.ck.call(path, good)
        self.assertTrue(self.ck.call(path, good)["replayed"])
        self.assertEqual([self.status(x) for x in (one, two, root)], ["done", "ready", "todo"])
        self.assertEqual(self.mk.call("knowledge")["knowledge"], [{"task": one, "head": H2, "lesson": "learned"}])
        self.assertEqual(self.c("mk-b").call("knowledge")["knowledge"], [])
        self.give(H1)
        self.judge(two, H1, "accept", **OK)
        self.assertEqual(self.status(root), "ready")
        outcomes = [r["outcome"] for r in self.mk.call(f"tasks/{one}")["runs"]]
        self.assertEqual(outcomes, ["review_requested", "changes_requested", "review_requested", "completed"])

    def test_rejected_requests_leave_no_trace(self):
        t = self.c("in-a").call("events", self.event(1))["task"]
        self.give(H1)
        run = self.ck.call("reviews", {"worker": "r"})["run_id"]
        v = {"worker": "r", "run_id": run, "head": H1, "receipt": OK}
        self.refused(400, self.ck.call, f"tasks/{t}/verdict", {**v, "verdict": "accept"})
        self.ck.call(f"tasks/{t}/verdict", {**v, "verdict": "changes", "summary": "real reason"})
        self.assertEqual(self.status(t), "ready")

    def test_blocked_work_can_be_resumed_but_not_skipped(self):
        root = self.c("in-a").call("events", self.event(1, "objective", objective=True))["task"]
        kid = self.mk.call(f"tasks/{root}/decompose", {"children": [{"title": "one", "body": "b"}]})["children"][0]
        for _ in range(2):
            run = self.mk.call("claims", {"worker": "w"})["run_id"]
            self.mk.call(f"tasks/{kid}/block", {"worker": "w", "run_id": run, "reason": "stuck"})
            self.refused(403, self.mk.call, f"tasks/{kid}/unblock", {})
            self.c("op-a").call(f"tasks/{kid}/unblock", {})
            self.assertEqual(self.status(kid), "ready")
        self.c("op-a").call(f"tasks/{kid}/archive", {})
        self.assertEqual(self.give(H1)[0], root)
        with self.assertRaises(GatewayError) as e:
            self.judge(root, H1, "accept", **OK)
        self.assertEqual(e.exception.code, "incomplete")

    def test_claims_are_exclusive_idempotent_and_fenced(self):
        t = self.c("in-a").call("events", self.event(1))["task"]
        with cf.ThreadPoolExecutor(12) as p:
            got = [g for g in p.map(lambda i: self.mk.call("claims", {"worker": f"w{i}"}), range(24)) if g["task"]]
        self.assertEqual(len(got), 1)
        run = got[0]["run_id"]
        owner = next(f"w{i}" for i in range(24) if self.mk.call(f"tasks/{t}/heartbeat", {"worker": f"w{i}"})["owned"])
        again = self.mk.call("claims", {"worker": owner})
        self.assertEqual((again["run_id"], again["resumed"]), (run, True))
        thief = {"worker": "other", "run_id": run, "head": H1, "evidence": {"a": 1}}
        self.refused(409, self.mk.call, f"tasks/{t}/handoff", thief)
        self.mk.call(f"tasks/{t}/release", {"worker": owner, "run_id": run, "reason": "quota"})
        new = self.mk.call("claims", {"worker": "fresh"})
        self.assertGreater(new["run_id"], run)
        self.refused(409, self.mk.call, f"tasks/{t}/handoff", {**thief, "worker": owner})

    def test_dead_worker_claim_expires(self):
        t = self.c("in-a").call("events", self.event(1))["task"]
        old = self.mk.call("claims", {"worker": "dead"})["run_id"]
        db = sqlite3.connect(self.state / "hermes/kanban/boards/alpha/kanban.db")
        db.execute("UPDATE tasks SET claim_expires=1 WHERE id=?", (t,))
        db.commit()
        db.close()
        got = self.mk.call("claims", {"worker": "alive"})
        self.assertEqual((got["task"]["id"], got["run_id"] > old), (t, True))
        self.assertFalse(self.mk.call(f"tasks/{t}/heartbeat", {"worker": "dead"})["owned"])

    def test_priority_order(self):
        for i, pr in enumerate((0, 5, 1)):
            self.c("in-a").call("events", self.event(i, f"p{pr}", priority=pr))
        order = [self.mk.call("claims", {"worker": f"w{i}"})["task"]["title"] for i in range(3)]
        self.assertEqual(order, ["p5", "p1", "p0"])


class Memory(Base):
    """What was learned outlives the process, stays in its project, and can be corrected, released and erased."""
    def setUp(self):
        super().setUp()
        self.start()

    def accept(self, n, lesson, head=H1, **receipt):
        t = self.c("in-a").call("events", self.event(n))["task"]
        run = self.c("mk-a").call("claims", {"worker": "w"})["run_id"]
        self.c("mk-a").call(f"tasks/{t}/handoff", {"worker": "w", "run_id": run, "head": head, "evidence": {"log": "x"}})
        run = self.c("ck-a").call("reviews", {"worker": "r"})["run_id"]
        body = {"worker": "r", "run_id": run, "head": head, "verdict": "accept", "summary": "ok", "lesson": lesson or None,
                "receipt": {"tests_passed": True, "tested_head": head, **receipt}}
        self.c("ck-a").call(f"tasks/{t}/verdict", body)
        return t, body

    def find(self, who, query, **k):
        return [r["title"] for r in self.c(who).call("memory/search", {"query": query, **k})["records"]]

    def fact(self, who="op-a", kind="project", title="The release branch is called harbour", **k):
        return self.c(who).call("memory", {"kind": kind, "title": title, "source": "decision of 2027-01-01", **k})

    def test_a_lesson_is_confirmed_only_by_another_objective_and_survives_a_restart(self):
        self.accept(1, "The parser rejects tabs")
        r = self.c("op-a").call("memory")["records"][0]
        self.assertEqual((r["kind"], r["status"], r["tier"]), ("learning", "candidate", "open"))
        t, body = self.accept(2, "", H2, known=[{"id": r["id"], "revision": 1, "holds": True}, {"id": "l-" + "0" * 16, "revision": 1, "holds": True}, {"id": None}, "junk"])
        self.accept(4, "", "4" * 40, known=[{"id": r["id"], "revision": 1, "holds": "no"}, {"id": r["id"], "holds": False}])      # not judgements
        self.kill()
        self.start()
        self.assertTrue(self.c("ck-a").call(f"tasks/{t}/verdict", body)["replayed"])
        full = self.c("mk-a").call(f"memory/{r['id']}")
        self.assertEqual((full["status"], len(full["evidence"])), ("verified", 2))
        self.refused(400, self.c("owner").call, f"memory/{r['id']}/share", {"reason": "r", "projects": ["betta"]})
        self.refused(400, self.c("owner").call, f"memory/{r['id']}/share", {"reason": "r", "projects": ["owner"]})
        self.assertEqual(self.find("mk-a", "does the parser take tabs"), ["The parser rejects tabs"])
        self.accept(3, "", "3" * 40, known=[{"id": r["id"], "revision": 1, "holds": False}])
        self.assertEqual(self.find("mk-a", "does the parser take tabs"), [])
        self.assertEqual(self.c("op-a").call("memory")["records"][0]["status"], "disputed")

    def test_a_crash_between_acceptance_and_learning_loses_nothing(self):
        t, body = self.accept(1, "")
        bad, other = self.accept(2, "", H2)
        self.kill()
        db = sqlite3.connect(self.state / "control.sqlite")
        db.execute("INSERT INTO unlearned VALUES('alpha',?,?,?,'ck-b',?)", (bad, other["run_id"], H2, json.dumps({"lesson": 5})))      # holds up nothing
        db.execute("INSERT INTO unlearned VALUES('alpha',?,?,?,'ck-a',?)", (t, body["run_id"], H1, json.dumps({"lesson": "Tides matter", "known": None, "findings": None})))
        db.execute("INSERT INTO unlearned VALUES('alpha',?,999,?,'ck-a',?)", (t, H1, json.dumps({"lesson": "Never accepted", "known": None, "findings": None})))
        db.commit(), db.close()
        self.start()        # nobody repeats the verdict
        self.assertEqual([r["title"] for r in self.c("op-a").call("memory")["records"]], ["Tides matter"])

    def test_findings_that_did_not_block_are_kept_as_improvements(self):
        self.accept(1, "", findings=[{"path": "a.py", "line": 3, "severity": "low", "problem": "Empty names print a blank row",
                                      "situation": "a board without tasks", "blocking": False}, {"blocking": False}, 7])
        rows = self.c("op-a").call("memory")["records"]
        self.assertEqual([(r["kind"], r["tags"], r["status"]) for r in rows], [("operational", ["improvement"], "candidate")])

    def test_deleting_or_rewording_a_record_stops_the_work_made_from_it(self):
        self.accept(1, "", findings=[{"path": "a.py", "line": 3, "severity": "low", "problem": f"Harbour fault {n}",
                                      "situation": "x", "blocking": False} for n in ("one", "two")])
        call, made = self.c("op-a").call, {}
        for row in call("memory")["records"]:
            call(f"memory/{row['id']}/verify", {"reason": "seen"})
        while len(made) < 2:
            rid, task, _ = improve.submit_next(call)
            made[rid] = task
            self.assertIn("Harbour fault", self.c("mk-a").call(f"tasks/{task}")["body"])      # read from memory when handed out
            stored = Hermes(self.state / "hermes", ["alpha"]).task("alpha", task)
            self.assertNotIn("Harbour fault", stored["title"] + stored["body"])
            kids = self.c("mk-a").call(f"tasks/{task}/decompose", {"children": [{"title": "step", "body": "do it", "parents": []}]})["children"]
            call(f"memory/{rid}/delete" if len(made) == 1 else f"memory/{rid}/correct",
                 {"reason": "r"} if len(made) == 1 else {"reason": "r", "revision": 1, "title": "Reworded"})
            for t in (task, *kids):
                self.assertEqual(self.c("mk-a").call(f"tasks/{t}")["status"], "archived")

    def test_projects_and_roles_are_kept_apart(self):
        a = self.fact(body="Only alpha knows", tier="open")["id"]
        private = self.fact(title="The harbour budget is small")["id"]
        mine = self.fact("owner", "personal", "The owner prefers harbour views")["id"]
        for who in ("op-b", "mk-b"):
            self.assertEqual(self.c(who).call("memory")["records"], [])
            self.assertEqual(self.find(who, "harbour release branch budget owner"), [])
            for rid in (a, private, mine):
                self.refused(404, self.c(who).call, f"memory/{rid}")
        for action, extra in (("correct", {"revision": 1, "title": "x"}), ("verify", {}), ("delete", {}), ("merge", {"into": private}),
                              ("share", {"projects": ["beta"]})):
            self.refused(404, self.c("op-b").call, f"memory/{a}/{action}", {"reason": "r", **extra})
            self.refused(403, self.c("mk-a").call, f"memory/{a}/{action}", {"reason": "r", **extra})
        self.refused(404, self.c("op-a").call, f"memory/{a}/share", {"reason": "r", "projects": ["beta"]})
        self.refused(404, self.c("op-a").call, f"memory/{mine}")
        self.assertEqual([r["id"] for r in self.c("mk-a").call("memory")["records"]], [a])       # private stays with the operator
        self.refused(403, self.c("in-a").call, "memory")
        self.refused(403, self.c("mk-a").call, "memory", {"kind": "learning", "title": "x", "source": "y"})
        for who, body in (("op-a", {"kind": "personal"}), ("op-a", {"kind": "project", "project": "beta"}), ("owner", {"kind": "project"})):
            self.refused(403, self.c(who).call, "memory", {"title": "x", "source": "y", **body})
        for path, body in (("tasks", None), ("events", self.event(1)), ("claims", {"worker": "w"}), ("budget", {"period": "d", "cap": 1})):
            self.refused(403, self.c("owner").call, path, *([body] if body else []))

    def test_a_shared_copy_lives_as_long_as_its_source_says_the_same(self):
        a = self.fact(body="Ships on Fridays", tier="open")
        s = self.c("owner").call(f"memory/{a['id']}/share", {"reason": "beta ships too", "projects": ["beta"]})
        self.assertEqual(self.find("mk-b", "which release branch"), [a["title"]])
        self.refused(404, self.c("op-b").call, f"memory/{s['id']}/delete", {"reason": "r"})
        self.c("op-a").call(f"memory/{a['id']}/correct", {"revision": 1, "title": "The release branch is called quay", "reason": "renamed"})
        self.assertEqual(self.refused(409, self.c("op-a").call, f"memory/{a['id']}/correct",
                                      {"revision": 1, "title": "The release branch is called pier", "reason": "late"}), "stale")
        self.assertEqual(self.find("mk-b", "which release branch"), [])
        self.assertEqual(self.find("mk-a", "which release branch"), ["The release branch is called quay"])

    def test_deleting_leaves_the_text_nowhere_in_the_state(self):
        word = "zanzibar"
        db = sqlite3.connect(self.state / "control.sqlite")        # a lesson from before this store existed
        for task in ("t_old", "t_older"):       # the same lesson twice
            db.execute("INSERT INTO knowledge(project,task,head,lesson,at) VALUES('alpha',?,?,?,1)", (task, H1, f"Old {word} fact"))
        db.commit(), db.close()
        self.kill()
        self.start()
        old = self.c("op-a").call("memory")["records"][0]
        self.c("op-a").call(f"memory/{old['id']}/correct", {"revision": 1, "title": f"New {word} fact", "reason": "better"})
        self.c("owner").call(f"memory/{old['id']}/share", {"reason": "r", "projects": ["beta"]})
        self.assertEqual(self.find("mk-b", word), [f"New {word} fact"])
        self.c("op-a").call(f"memory/{old['id']}/delete", {"reason": "asked to"})
        self.kill()
        self.assertEqual([f.name for f in self.state.rglob("*") if f.is_file() and word.encode() in f.read_bytes()], [])
        self.start()
        self.assertEqual(self.c("op-a").call("memory")["records"], [])


if __name__ == "__main__":
    unittest.main()
