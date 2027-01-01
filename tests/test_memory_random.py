"""Randomized search for deletion and visibility faults in memory, with the shortest sequence that shows each one.

One rule for the store: what was deleted in a project is never searchable there again. One rule for workers: a prompt,
together with the session it resumes, never carries text that the step may not see when it is sent.

A provider session is modelled as its transcript: resuming it sends everything said in it again.

    python -m unittest tests.test_memory_random          fails while a fault is left
    python -m tests.test_memory_random [seeds]           prints every fault found, shortest sequence first
"""
import json, pathlib, random, sys, tempfile, unittest
from unittest import mock

from jarvis import runner, worker
from jarvis.client import GatewayError
from jarvis.memory import KINDS, Memory, Missing, Reader, Refused, Stale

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
    def origin(self, r):
        return r["source"]["path"].split("/")[1] if r["kind"] == "shared" else r["project"]

    def searchable(self):
        for who in (OWNER, OP["alpha"], OP["beta"], MAKER):
            for r in self.m.visible(who):
                for project, words, spared in self.gone:
                    if self.origin(r) == project and r["id"] not in spared and token(r["title"]) in words:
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
                if path.startswith("memory/"):      # as the gateway answers, so the runner can ask what still holds
                    try:
                        return world.m.get(who, path[7:])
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


SEEDS = 100     # a few seconds each in the suite; `python -m tests.test_memory_random 4000` searches much wider


class Random(unittest.TestCase):
    def report(self, found):
        self.assertFalse(found, "\n" + "\n".join(f"{f}\n    {o}" for f, o in found))

    def test_deleted_text_is_never_searchable(self):
        self.report(search(SEEDS, workers=False))

    def test_no_worker_is_sent_what_it_may_no_longer_see(self):
        self.report(search(SEEDS // 2, workers=True))


if __name__ == "__main__":
    for workers, seeds in ((False, int(sys.argv[1]) if sys.argv[1:] else 4000), (True, int(sys.argv[1]) if sys.argv[1:] else 2000)):
        for fault, ops in search(seeds, workers):
            print(fault, *(f"    {o}" for o in ops), sep="\n", flush=True)
