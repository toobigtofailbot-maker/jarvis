"""Randomized search for deletion and visibility faults in memory, with the shortest sequence that shows each one.

One rule for the store: what was deleted in a project is never searchable there again. One rule for workers: a prompt,
together with the session it resumes, never carries text that the step may not see when it is sent.

A provider session is modelled as its transcript: resuming it sends everything said in it again.

    python -m unittest tests.test_memory_random          fails while a fault is left
    python -m tests.test_memory_random [seeds]           prints every fault found, shortest sequence first
"""
import collections, json, pathlib, random, sys, tempfile, threading, unittest
from unittest import mock

from jarvis import context, improve, memory, runner, worker
from jarvis.client import GatewayError
from jarvis.control import Control
from jarvis.memory import KINDS, Memory, Missing, Reader, Refused, Stale, line, safe

if sys.platform == "win32":
    with mock.patch.dict(sys.modules, fcntl=mock.Mock()):
        from jarvis import gateway
else:
    from jarvis import gateway

OWNER = Reader("owner", "owner", "owner")
OP = {p: Reader(f"op-{p}", p, "operator") for p in ("alpha", "beta")}
MAKER, CHECKER = Reader("mk", "alpha", "maker"), Reader("ck", "alpha", "checker")
# Every wording holds "fact", so one query finds them all, and one word of its own, so a prompt can be searched for it.
WORDS = [f"fact qz{c}" for c in "abcde"]
EVIDENCE = {"ref": "t@1", "objective": "t"}


def token(text):
    return next(w for w in text.split() if w.startswith("qz"))


class World:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.m = Memory(self.root / "memory")
        self.made = []          # (id, project) in order of creation, so that an operation can name "the third record"
        self.gone = []          # (project, words that were deleted, ids allowed to keep saying them)
        self.runner = None
        self.sessions = {}      # session id -> every prompt said in it
        self.leak = None
        self.jobs = 0

    # --- the store ---
    def pick(self, n):
        return self.made[n % len(self.made)] if self.made else ("", "alpha")

    def note(self, r, project):
        if (r["id"], project) not in self.made:
            self.made.append((r["id"], project))

    def add(self, project, kind, word):
        self.note(self.m.add(OP[project], kind, WORDS[word], tier="open", evidence=EVIDENCE), project)

    def correct(self, n, word):
        rid, p = self.pick(n)
        self.m.correct(OP[p], rid, self.m.get(OP[p], rid)["revision"], WORDS[word], "", "x")

    def verify(self, n):
        rid, p = self.pick(n)
        self.m.verify(OP[p], rid, "x")

    def merge(self, n, into):
        (a, p), (b, _) = self.pick(n), self.pick(into)
        self.m.merge(OP[p], a, b, "same")

    def share(self, n, word, to):
        rid, p = self.pick(n)
        # Released to alpha, or to beta only, which takes it away from alpha again.
        r = self.m.share(OWNER, rid, [to], "x", title=None if word is None else WORDS[word])
        self.note(r, p)

    def dispute(self, n):
        rid, p = self.pick(n)
        self.m.judge(CHECKER, rid, self.m.get(CHECKER, rid)["revision"], False, {"ref": "t@2", "objective": "t2"})

    def delete(self, n):
        rid, p = self.pick(n)
        r = self.m._find(OP[p] if self.m._find(OWNER, rid)["kind"] != "shared" else OWNER, rid)
        if r["status"] == "deleted" or r["kind"] == "shared":
            return
        spared, keeper = set(), r.get("into")
        while keeper and keeper not in spared:      # by design the record that a duplicate was folded into is kept
            spared.add(keeper)
            keeper = self.m._find(OP[p], keeper).get("into")
        words = {token(x["title"]) for x in self.m._wordings(r)}
        self.m.delete(OP[p], rid, "x")
        self.gone.append((p, words, spared))

    def restart(self):
        self.m = Memory(self.root / "memory")
        self.runner = None

    # --- what must hold for the store ---
    def source(self, r):        # only the owner is told where a shared copy came from
        return self.m._find(OWNER, r["id"])["source"]["path"]

    def origin(self, r):
        return self.source(r).split("/")[1] if r["kind"] == "shared" else r["project"]

    def searchable(self):
        for who in (OWNER, MAKER):
            for r in self.m.visible(who):
                for project, words, spared in self.gone:
                    # A copy released from a spared record is that record's own text.
                    rid = self.source(r).rsplit("/", 1)[1][:-3] if r["kind"] == "shared" else r["id"]
                    if self.origin(r) == project and rid not in spared and token(r["title"]) in words:
                        return f"deleted text is searchable by {who.role} ({r['kind']})"

    # --- workers ---
    def allowed(self, who):
        return {token(r["title"]) for r in self.m.visible(who)}

    def client(self, who):
        world = self

        class C:
            def call(self, path, body=None):
                if path == "memory/search":
                    return {"records": world.m.search(who, body["query"], kinds=body["kinds"], limit=body["limit"], budget=body["budget"])}
                if path.startswith("memory/"):
                    try:
                        return world.m.get(who, path.removeprefix("memory/"))
                    except Missing:
                        raise GatewayError(404, "not-found", "no such record") from None
                return {"reserved": True, "owned": True}
        return C()

    def start_runner(self):
        r = runner.Runner.__new__(runner.Runner)
        r.state, r.jobs, r.project, r.name = self.root, self.root / "jobs", "jarvis", "runner"
        r.config, r.effort, r.model, r.heartbeat_s = {"timeout_s": 5, "pause_at_percent": 90}, "medium", None, 5
        r._admitted, r.log = set(), lambda *a, **k: None
        return r

    def send(self, job, state):
        """Stands in for worker.run: what leaves for the provider is the whole session."""
        who = CHECKER if job.job_id.startswith("c") else MAKER
        sid = job.session_id or f"session-{len(self.sessions):04}"
        said = self.sessions.setdefault(sid, [])
        said.append(job.prompt)
        may = self.allowed(who)
        stale = {token(w) for w in WORDS if token(w) in "".join(said)} - may
        if stale and not self.leak:
            deleted = stale & {w for _, words, _ in self.gone for w in words}
            how = "resumed session" if job.session_id and token_free(job.prompt, stale) else "prompt"
            self.leak = f"{'deleted' if deleted else 'withdrawn'} text is sent to a {who.role} again ({how})"
        result = {"state": state, "session_id": sid, "final": {}, "usage": None, "duration_s": 0, "error": None}
        d = worker.attempt_dir(self.root / "jobs", job.job_id, job.attempt)
        d.mkdir(parents=True, exist_ok=True)
        (d / "result.json").write_text(json.dumps(result), encoding="utf-8")
        return result

    def job(self, role, jid, session, first, between):
        """One Runner.job. With `first` == "unknown" the first attempt is cut off, `between` happens, and it is resumed."""
        self.runner = self.runner or self.start_runner()
        who = CHECKER if role == "checker" else MAKER
        states = [first]

        def run(provider, job, root, **k):
            state = states.pop() if states else "succeeded"
            result = self.send(job, state)
            if state == "unknown":
                between()
            return result

        def recover(provider, root, job_id, attempt):
            return json.loads((worker.attempt_dir(root, job_id, attempt) / "result.json").read_text(encoding="utf-8"))

        provider = mock.Mock(quota=lambda: None)
        provider.name = "fake"
        with mock.patch.object(worker, "run", run), mock.patch.object(worker, "recover", recover):
            r, _ = self.runner.job(self.client(who), provider, "obj", jid, lambda told: "TASK\n" + told, self.root, "read",
                                   session=session, role=role, query="fact")
        return r["session_id"]

    def work(self, role, cut, change):
        """A step, perhaps cut off and resumed with a change to memory in between."""
        self.jobs += 1
        jid = f"{role[0]}{self.jobs}"
        self.last = role, jid, self.job(role, jid, None, "unknown" if cut else "succeeded", lambda: self.apply(change))

    def follow_up(self):
        """The checker's second turn, after its probes: the same session."""
        role, jid, session = self.last
        if role == "checker":
            self.job(role, jid + "p", session, "succeeded", None)

    def apply(self, op):
        try:
            if op:
                getattr(self, op[0])(*op[1:])
        except (Refused, Missing, Stale, AttributeError):     # not possible in this state, so nothing happens
            pass


def token_free(text, tokens):
    return not any(t in text for t in tokens)


def run(ops):
    """The first rule broken by this sequence, or None."""
    with tempfile.TemporaryDirectory() as root:
        w = World(root)
        for op in ops:
            w.apply(op)
            fault = w.searchable() or w.leak
            if fault:
                return fault


def random_change(rng):
    n, word = rng.randrange(8), rng.randrange(len(WORDS))
    return rng.choice([
        ("add", rng.choice(("alpha", "alpha", "alpha", "beta")), rng.choice(KINDS), word),
        ("correct", n, word), ("correct", n, word), ("verify", n), ("merge", n, rng.randrange(8)),
        ("share", n, rng.choice((None, None, word)), rng.choice(("alpha", "beta"))),
        ("dispute", n), ("delete", n), ("delete", n), ("restart",)])


def random_ops(seed, workers):
    rng = random.Random(seed)
    ops = []
    for _ in range(rng.randrange(4, 22)):
        if workers and rng.random() < 0.3:
            ops.append(("work", rng.choice(("maker", "checker")), rng.random() < 0.3, random_change(rng)) if rng.random() < 0.7
                       else ("follow_up",))
        else:
            ops.append(random_change(rng))
    return ops


def shrink(ops, fault):
    """Drop what is not needed for the same fault."""
    i = 0
    while i < len(ops):
        less = ops[:i] + ops[i + 1:]
        if run(less) == fault:
            ops, i = less, 0
        else:
            i += 1
    return ops


def search(seeds, workers):
    """{fault: shortest sequence found}."""
    found = {}
    for seed in range(seeds):
        ops = random_ops(seed, workers)
        fault = run(ops)
        if fault:
            short = shrink(ops, fault)
            # The same rule broken by another set of operations is another fault.
            key = fault, frozenset(o[0] for o in short)
            if key not in found or len(short) < len(found[key]):
                found[key] = short
    # Only the smallest sets: a sequence that holds another one's operations adds nothing.
    return [(f, o) for (f, s), o in sorted(found.items(), key=lambda x: (x[0][0], len(x[1])))
            if not any(g == f and t < s for g, t in found)]


OP_A = OP["alpha"]


class Faults(unittest.TestCase):
    """The shortest sequence for each fault. Each test fails while its fault is there."""
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.w = World(root)
        self.m = self.w.m

    def add(self, title, kind="learning", who=OP_A):
        return self.m.add(who, kind, title, tier="open", evidence=EVIDENCE)

    def titles(self, who=OP_A):
        return [r["title"] for r in self.m.visible(who)]

    def test_reviewer_2_a_record_saying_an_earlier_wording_goes_too(self):
        a = self.add("fact qza")
        self.m.correct(OP_A, a["id"], 1, "fact qzb", "", "x")
        self.m.correct(OP_A, a["id"], 2, "fact qzc", "", "x")
        self.add("fact qzb")
        self.m.delete(OP_A, a["id"], "x")
        self.assertEqual(self.titles(), [])

    def test_the_same_words_on_another_shelf_go_too(self):
        a = self.add("fact qza")
        self.add("fact qza", "operational")
        self.m.delete(OP_A, a["id"], "x")
        self.assertEqual(self.titles(), [])

    def test_the_words_of_a_folded_duplicate_go_everywhere(self):
        a, b = self.add("fact qza"), self.add("fact qzb")
        self.m.merge(OP_A, b["id"], a["id"], "same")
        c = self.add("fact qzc")
        self.m.correct(OP_A, c["id"], 1, "fact qzb", "", "x")
        self.m.delete(OP_A, a["id"], "x")
        self.assertEqual(self.titles(), [])

    def test_a_released_copy_of_the_same_words_goes_too(self):
        a, b = self.add("fact qza"), self.add("fact qzb")
        self.m.verify(OP_A, b["id"], "x")
        self.m.share(OWNER, b["id"], ["beta"], "x", title="fact qza")
        self.m.delete(OP_A, a["id"], "x")
        self.assertEqual(self.titles(OWNER), ["fact qzb"])

    def test_new_wording_of_a_share_cannot_bring_deleted_words_back(self):
        a, b = self.add("fact qza"), self.add("fact qzb")
        self.m.verify(OP_A, b["id"], "x")
        self.m.delete(OP_A, a["id"], "x")
        with self.assertRaises(Refused):
            self.m.share(OWNER, b["id"], ["alpha"], "x", title="fact qza")

    def test_deleted_words_in_another_unicode_form_are_still_refused(self):
        self.m.delete(OP_A, self.add("caf\u00e9 ouvert")["id"], "x")
        with self.assertRaises(Refused):
            self.add("cafe\u0301 ouvert")

    def steps(self, *ops):
        for op in (("add", "alpha", "learning", 0), *ops):
            self.w.apply(op)
        self.assertIsNone(self.w.leak)

    def test_reviewer_1_a_resumed_step_is_not_sent_deleted_text(self):
        self.steps(("work", "maker", True, ("delete", 0)))

    def test_reviewer_1_a_resumed_step_is_not_sent_disputed_text(self):
        self.steps(("work", "maker", True, ("dispute", 0)))

    def test_reviewer_1_a_probe_follow_up_is_not_sent_deleted_text(self):
        self.steps(("work", "checker", False, None), ("delete", 0), ("follow_up",))

    def test_a_session_that_already_heard_deleted_text_is_not_resumed(self):
        """Loading the context afresh is not enough: the provider still holds the first prompt."""
        with mock.patch.object(runner.Runner, "recall", lambda s, client, role, name, query, *, fresh=False: (
                context.load(client, s.project, role, query))):
            self.steps(("work", "maker", True, ("delete", 0)))

    def test_a_kill_before_the_fresh_attempt_does_not_resume_the_old_session(self):
        """The runner stored the new context, then died before the new attempt began."""
        self.w.apply(("add", "alpha", "learning", 0))
        send, died = self.w.send, []

        def killed_once(job, state):
            if job.attempt == 2 and not died:
                died.append(1)
                raise KeyboardInterrupt
            return send(job, state)
        self.w.send = killed_once
        with self.assertRaises(KeyboardInterrupt):
            self.w.job("maker", "m1", None, "unknown", lambda: self.w.apply(("delete", 0)))
        self.w.restart()
        self.w.job("maker", "m1", None, "succeeded", None)
        self.assertIsNone(self.w.leak)

    def test_wording_too_unsafe_to_keep_goes_from_other_shelves_too(self):
        r = self.add("fact qzq")
        self.add("fact qzq", "operational")
        with mock.patch.object(memory, "SECRET", memory.re.compile("first recorded")):
            self.m.correct(OP_A, r["id"], 1, "fact clean", "", "x")
        self.m.delete(OP_A, r["id"], "x")
        self.assertEqual(self.titles(), [])

    def test_deleting_a_record_takes_it_out_of_the_improvement_task_made_from_it(self):
        g = gateway.Gateway.__new__(gateway.Gateway)
        g.control, g.memory, g.hermes, g.epoch = Control(self.w.root / "control.sqlite"), self.m, mock.Mock(), "test"
        g._guard, g._busy, g._transition = threading.Lock(), set(), threading.Lock()
        g._improving = collections.defaultdict(threading.Lock)
        g.hermes.tasks.return_value, g.hermes.find.return_value = [], []
        g.hermes.create.return_value = "t_1"
        op = gateway.Principal("op", "alpha", "operator")
        r = self.m.add(OP_A, "operational", "fact qza", tags=["improvement"], tier="open", status="verified", evidence=EVIDENCE)
        call = lambda path, body=None: (
            {"tasks": []} if path == "tasks" else {"records": [line(r)]} if path == "memory" else r if path.startswith("memory/")
            else g.submit(op, body) if path == "events" else {"status": "ready"})
        improve.submit_next(call)
        g._memory(op, "POST", [r["id"], "delete"], {"reason": "x"})
        told = str(g.hermes.mock_calls)
        with g.control.tx() as c:
            told += str(c.execute("SELECT payload FROM inbox").fetchall())
        # The mock keeps the calls that created the task; a repair has to rewrite or archive it afterwards.
        self.assertNotIn("qza", told)


class TaskReferences(unittest.TestCase):
    def setUp(self):
        self.w = World(self.enterContext(tempfile.TemporaryDirectory()))

    def test_a_reference_in_a_submitted_task_does_not_show_a_private_record(self):
        """The ingress credential may not read memory, and no worker may read a private record."""
        g = gateway.Gateway.__new__(gateway.Gateway)
        g.memory, g.hermes = self.w.m, mock.Mock()
        r = self.w.m.add(OP_A, "project", "fact qzp", tier="private", evidence=EVIDENCE)
        g.hermes.task.return_value = {"title": "t", "body": f"{improve.OPENING}{r['id']}) revision 1."}
        self.assertNotIn("qzp", str(g._task("alpha", "t_1")))

    def test_a_follow_up_is_not_sent_a_task_that_was_withdrawn(self):
        query = f"{improve.OPENING}o-x) revision 1.\n\nfact qzd"
        status, client = ["running"], self.w.client(CHECKER)
        real = client.call
        client.call = lambda path, body=None: {"status": status[0]} if path.startswith("tasks/") else real(path, body)
        self.w.runner = self.w.start_runner()
        sent = []

        def run(provider, job, root, **k):
            sent.append(job.prompt)
            return self.w.send(job, "succeeded")
        provider = mock.Mock(quota=lambda: None)
        provider.name = "fake"
        with mock.patch.object(worker, "run", run):
            def job(jid, session):
                return self.w.runner.job(client, provider, "obj", jid, lambda told: query, self.w.root, "read",
                                         claim="t_1", session=session, role="checker", query=query)
            r, _ = job("c1", None)
            status[0] = "archived"
            with self.assertRaises(runner.ClaimLost):
                job("c1p", r["session_id"])
        self.assertEqual(len(sent), 1)


class Screening(unittest.TestCase):
    """Credentials that the screen lets into memory. Invented values, assembled so that no scanner takes them for real."""
    def test_more_credential_shapes_are_refused(self):
        x = "Zq7" + "x" * 30
        for text in ("AS" + "IA" + "A1" * 8, "ya" + "29." + x, "Account" + "Key=" + x, "DB_P" + "WD=" + x,
                     "pass" + "word: correct horse battery staple"):
            with self.subTest(text=text[:12]), self.assertRaises(Refused):
                safe(text)

    def test_a_source_cut_to_length_keeps_no_part_of_a_password(self):
        m = Memory(self.enterContext(tempfile.TemporaryDirectory()))
        ref = "x" * 270 + " postgres://admin:" + "S3cretPassw0rd" * 2 + "@db/x"
        try:
            r = m.add(OP_A, "learning", "t", evidence={"ref": ref})
        except Refused:
            return
        self.assertNotIn("S3cret", r["evidence"][0]["ref"])


class Random(unittest.TestCase):
    def report(self, found):
        self.assertFalse(found, "\n" + "\n".join(f"{f}\n    {o}" for f, o in found))

    def test_deleted_text_is_never_searchable(self):
        self.report(search(1500, workers=False))

    def test_no_worker_is_sent_what_it_may_no_longer_see(self):
        self.report(search(600, workers=True))


if __name__ == "__main__":
    for workers, seeds in ((False, int(sys.argv[1]) if sys.argv[1:] else 4000), (True, int(sys.argv[1]) if sys.argv[1:] else 2000)):
        for fault, ops in search(seeds, workers):
            print(fault, *(f"    {o}" for o in ops), sep="\n", flush=True)
