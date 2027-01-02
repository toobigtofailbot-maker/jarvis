"""Exclusive authenticated ingress to native Hermes.

Project and role come from the bearer credential, never from the request. One process
holds an exclusive lock on the state directory, so an effect left `unknown` by another
epoch belongs to a dead process. Hermes commits creation atomically, which makes a
missing task after that death proof of absence, the only case where a create is retried.
"""
import argparse, collections, fcntl, hashlib, hmac, json, os, re, secrets, threading, time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import improve
from .control import Control, Scope
from .hermes_bridge import Hermes, Refused, remote_key
from .memory import KINDS, OWNER, Memory, Missing, Reader, Refused as Unfit, Stale, line, safe, _quarantined as quarantined

MAX_BODY = 256 * 1024
JOBS_TO_PLAN, JOBS_PER_TASK = 3, 21    # six rounds of maker, checker and probe follow-up, and three failed attempts
# Below the container's pids limit, so no single project network can exhaust the threads.
MAX_CONNECTIONS, MAX_PER_SOURCE = 320, 100
SHA = re.compile(r"[0-9a-f]{40}")
ROLES = {"ingress", "maker", "checker", "operator", "owner"}


class Problem(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code = status, code


@dataclass(frozen=True)
class Principal:
    name: str
    project: str
    role: str

    @property
    def scope(self):
        return Scope(self.project, self.name)

    @property
    def reader(self):
        return Reader(self.name, self.project, self.role)


def load_principals(path):
    """[{name, project, role, token_sha256}] - only digests are stored."""
    out = {}
    for p in json.loads(Path(path).read_text(encoding="utf-8")):
        if p["role"] not in ROLES or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", p["project"]):
            raise ValueError("invalid principal")
        if (p["role"] == "owner") != (p["project"] == OWNER):       # the owner belongs to no project, and no project may pose as the owner
            raise ValueError("invalid owner principal")
        if not re.fullmatch(r"[0-9a-f]{64}", p["token_sha256"]) or p["token_sha256"] in out:
            raise ValueError("invalid or shared token digest")
        if p["name"] in {q.name for q in out.values()}:
            raise ValueError("principal names must be unique")      # self-review is judged by name
        out[p["token_sha256"]] = Principal(p["name"], p["project"], p["role"])
    return out


def text(body, key, limit=20000, required=True):
    v = body.get(key)
    if v is None and not required:
        return None
    if not isinstance(v, str) or not v.strip() or len(v) > limit:
        raise Problem(400, "invalid", f"{key} must be non-empty text up to {limit} characters")
    if "\0" in v:
        raise Problem(400, "invalid", f"{key} must not contain NUL")
    return v


def number(body, key):
    v = body.get(key)
    if type(v) is not int:
        raise Problem(400, "invalid", f"{key} must be an integer")
    return v


def sha(body, key="head"):
    v = body.get(key)
    if not isinstance(v, str) or not SHA.fullmatch(v):
        raise Problem(400, "invalid", f"{key} must be a full commit id")
    return v


def _rows(value):
    """Up to 50 objects of a list that a model filled in."""
    return [x for x in value if isinstance(x, dict)][:50] if isinstance(value, list) else []


class Gateway:
    def __init__(self, state, principals, hermes=None):
        state = Path(state)
        self.principals = principals
        self._lock = open(state / "gateway.lock", "a")
        try:
            fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("another gateway already owns this state directory")
        self.epoch = secrets.token_hex(8)
        self._guard, self._busy = threading.Lock(), set()       # event keys being settled right now
        self._improving = collections.defaultdict(threading.Lock)
        self._transition = threading.Lock()     # keeps the ledger and Hermes in step per handoff or verdict
        self.control = Control(state / "control.sqlite")
        self.hermes = hermes or Hermes(state / "hermes", sorted({p.project for p in principals.values()} - {OWNER}))
        self.memory = Memory(state / "memory")
        for project, task, head, lesson in self.control.old_lessons():      # moved, so that deleting a record leaves no second copy
            if self._learn(Scope(project, "gateway"), task, head, lesson):
                self.control.drop_old_lesson(project, task, head)
        self._catch_up()
        self.recovered = self.reconcile_orphans()
        for project in sorted({p.project for p in principals.values()} - {OWNER}):
            self._withdraw(project)

    # --- authentication ---
    def authenticate(self, header):
        scheme, _, token = (header or "").partition(" ")
        digest = hashlib.sha256(token.encode()).hexdigest()
        found = None
        for known, principal in self.principals.items():
            if hmac.compare_digest(known, digest):
                found = principal
        if scheme != "Bearer" or not found:
            raise Problem(401, "unauthenticated", "valid bearer credential required")
        return found

    # --- ingress ---
    def reconcile_orphans(self):
        found = absent = 0
        for project, source, event in self.control.orphans(self.epoch):
            scope = Scope(project, "gateway")
            outcome = self.settle(scope, source, event)
            found, absent = found + (outcome == "found"), absent + (outcome == "absent")
        return {"found": found, "absent": absent}

    def settle(self, scope, source, event):
        """Resolve one unknown effect from native truth. Only call when no create can be in flight."""
        ids = self.hermes.find(scope.project, remote_key(scope.project, source, event))
        if len(ids) == 1 and self.control.reconcile(scope, source, event, ids[0]):
            return "found"
        if not ids and self.control.release_absent(scope, source, event):
            return "absent"
        return "unknown"    # several tasks for one key: someone bypassed the gateway

    def submit(self, who, body):
        source, event = text(body, "source", 100), text(body, "event", 200)
        payload = body.get("payload")
        if not isinstance(payload, dict):
            raise Problem(400, "invalid", "payload must be an object")
        text(payload, "title", 300)
        if payload.get("body"):
            text(payload, "body")
        priority = payload.get("priority", 0)
        if type(priority) is not int or type(payload.get("objective", False)) is not bool:
            raise Problem(400, "invalid", "priority must be an integer and objective a boolean")
        if source == "improve" and payload.get("objective") and str(payload.get("body")).startswith(improve.OPENING):
            with self._improving[who.project]:
                current = improve.active(self.hermes.tasks(who.project), lambda tid: self.hermes.task(who.project, tid))
                return self._submit(who, source, event, payload, current)
        return self._submit(who, source, event, payload)

    def _submit(self, who, source, event, payload, current=None):
        try:
            row = self.control.ingress(who.scope, source, event, payload, create=current is None)
        except ValueError:
            self.control.audit(who.scope, "conflict", {"source": source, "event": event})
            raise Problem(409, "conflict", "this event was already submitted with a different payload")
        active = None
        if current:
            record, task, _ = current
            active = {"task": task, "record": record, "created": False}
        key, deadline = remote_key(who.project, source, event), time.monotonic() + 15
        while row and row["state"] != "done":
            if active and row["state"] != "unknown":
                return active
            with self._guard:
                mine = key not in self._busy
                self._busy.add(key)
            if mine:
                try:
                    return self._settle_or_create(who, source, event, payload, key, active)
                finally:
                    with self._guard:
                        self._busy.discard(key)
            if time.monotonic() > deadline:
                raise Problem(503, "unknown", "outcome unknown; repeat the same event to reconcile")
            time.sleep(0.02)
            row = self.control.ingress(who.scope, source, event, payload)
        return {"task": row["receipt"], "created": False} if row else active

    def _settle_or_create(self, who, source, event, payload, key, active):
        """Sole holder of this key in the only gateway process, so no create can be in flight."""
        row = self.control.ingress(who.scope, source, event, payload)
        if row["state"] == "unknown" and self.settle(who.scope, source, event) == "unknown":
            raise Problem(409, "ambiguous", "several native tasks carry this key")
        if active:
            return active
        if row["state"] == "done":
            return {"task": row["receipt"], "created": False}
        ids = self.hermes.find(who.project, key)    # a lost ledger must not duplicate either
        if len(ids) > 1:
            raise Problem(409, "ambiguous", "several native tasks carry this key")
        if self.control.ingress(who.scope, source, event, payload)["state"] == "pending":
            self.control.claim(who.scope, source, event, self.epoch)
        task = ids[0] if ids else self.hermes.create(
            who.project, key, payload["title"], payload.get("body") or "", triage=payload.get("objective", False),
            priority=payload.get("priority", 0), created_by=who.name)
        self.control.reconcile(who.scope, source, event, task)
        return {"task": task, "created": not ids}

    # --- maker ---
    def claimer(self, who, body):
        worker = text(body, "worker", 60)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", worker):
            raise Problem(400, "invalid", "worker must be a plain name")
        return f"{who.name}:{worker}"

    def claim(self, who, body, review=False):
        claimer = self.claimer(who, body)
        got = self.hermes.claim(who.project, claimer, review=review, task_id=text(body, "task", 60, False))
        if not got:
            return {"task": None}
        return {"task": self._task(who.project, got["id"]), "run_id": got["run_id"], "resumed": got["resumed"],
                "handoff": self.control.latest_handoff(who.scope, got["id"])}

    def heartbeat(self, who, task, body):
        return {"owned": self.hermes.heartbeat(who.project, task, self.claimer(who, body))}

    def _own(self, who, task, body):
        run = number(body, "run_id")
        if not self.hermes.owns(who.project, task, run, self.claimer(who, body)):
            raise Refused("this worker does not hold that run")
        return run

    def handoff(self, who, task, body):
        head, evidence = sha(body), body.get("evidence")
        if not isinstance(evidence, dict) or not evidence:
            raise Problem(400, "invalid", "evidence must be a non-empty object")
        run = number(body, "run_id")
        with self._transition:
            return self._handoff(who, task, body, run, head, evidence)

    def _handoff(self, who, task, body, run, head, evidence):
        prior = self.control.latest_handoff(who.scope, task)
        if prior and (prior["run"], prior["head"], prior["maker"]) == (run, head, who.name) \
                and self.hermes.outcome(who.project, task, run) == "review_requested":
            return {"status": "review", "replayed": True}
        self._own(who, task, body)
        self.control.handoff(who.scope, task, run, head, evidence)
        self.hermes.handoff(who.project, task, run, f"head {head}", {"head": head, "evidence": evidence})
        return {"status": "review"}

    def release(self, who, task, body):
        run = number(body, "run_id")
        self.hermes.release(who.project, task, run, self.claimer(who, body), text(body, "reason", 500))
        return {"status": "released"}

    def block(self, who, task, body):
        self.hermes.block(who.project, task, self._own(who, task, body), text(body, "reason", 2000), "needs_input")
        return {"status": "blocked"}

    def decompose(self, who, task, body):
        children = body.get("children")
        if not isinstance(children, list) or not 1 <= len(children) <= 12:
            raise Problem(400, "invalid", "children must be a list of 1 to 12 items")
        clean = [{"title": text(c, "title", 300), "body": text(c, "body"), "assignee": "maker",
                  "parents": c.get("parents", [])} for c in children if isinstance(c, dict)]
        if len(clean) != len(children):
            raise Problem(400, "invalid", "each child must be an object")
        return {"children": self.hermes.decompose(who.project, task, clean, who.name)}

    # --- checker ---
    def verdict(self, who, task, body):
        head, verdict, receipt = sha(body), body.get("verdict"), body.get("receipt")
        run = number(body, "run_id")
        if verdict not in ("accept", "changes") or not isinstance(receipt, dict):
            raise Problem(400, "invalid", "verdict and receipt are required")
        summary, lesson = text(body, "summary", 4000), text(body, "lesson", 2000, False)
        with self._transition:
            return self._verdict(who, task, body, run, head, verdict, receipt, summary, lesson)

    def _verdict(self, who, task, body, run, head, verdict, receipt, summary, lesson):
        old = self.control.verdict_for(who.scope, task, run)
        if old:
            if old != {"head": head, "verdict": verdict, "checker": who.name}:
                raise Refused("this run already has a different verdict")
            done = {"accept": "completed", "changes": "changes_requested"}[verdict]
            if self.hermes.outcome(who.project, task, run) == done:
                self._catch_up()
                return {"status": verdict, "replayed": True}
        self._own(who, task, body)
        offered = self.control.latest_handoff(who.scope, task)
        if not offered or offered["head"] != head:
            raise Problem(409, "stale", "the verdict is not for the head that was handed off")
        if offered["maker"] == who.name:
            raise Problem(403, "self-review", "maker and checker must be different identities")
        if verdict == "accept" and (receipt.get("tests_passed") is not True or receipt.get("tested_head") != head):
            raise Problem(409, "unverified", "acceptance needs passing tests on this exact head")
        if verdict == "accept":
            parents = self.hermes.task(who.project, task)["parents"]
            if any(self.hermes.task(who.project, p)["status"] != "done" for p in parents):
                raise Problem(409, "incomplete", "a step this task depends on was archived, not accepted")
        self.control.verdict(who.scope, task, run, head, verdict, receipt, verdict == "accept" and {
            "lesson": lesson, "known": receipt.get("known"), "findings": receipt.get("findings")})
        if verdict == "accept":
            self.hermes.accept(who.project, task, run, summary, {"head": head, "receipt": receipt})
            self._catch_up()
        else:
            # Withdraw falsehoods before Hermes can hand the repair to a maker.
            self._judge(who.scope, task, head, receipt.get("known"), accepted=False)
            self.hermes.changes(who.project, task, run, summary)
        return {"status": verdict}

    # --- memory ---
    def _source(self, project, body):
        """The record an improvement task points at, while it still says what it said when the task was made."""
        head = body.partition("\n\n")[0]
        try:
            r = self.memory.get(Reader("gateway", project, "operator"), head[len(improve.OPENING):].partition(")")[0])
        except Missing:
            return None
        return r if r["kind"] == "operational" and "improvement" in r["tags"] and r["status"] not in ("deleted", "merged") \
            and head.endswith(f"revision {r['revision']}.") else None

    def _task(self, project, task_id):
        """A task as it is handed out: an improvement's words are read from memory now, never kept in Hermes."""
        t = self.hermes.task(project, task_id)
        body = (t and t["body"]) or ""
        r = self._source(project, body) if isinstance(body, str) and body.startswith(improve.OPENING) else None
        # A body can be written by someone who may not read memory, so only what a worker may be told is put in.
        if not r or r["tier"] != "open" or r["status"] == "disputed" or quarantined(r):
            return t
        head, _, rest = body.partition("\n\n")
        return {**t, "title": r["title"], "body": f"{head}\n\n{r['title']}\n{r['body']}\n\n{rest}"}

    def _withdraw(self, project):
        """Work made from a record stops when the record is deleted, merged or reworded, so workers never get the old text."""
        for row in self.hermes.tasks(project):
            if row["status"] in improve.SETTLED:
                continue
            task = self.hermes.task(project, row["id"])
            body = task["body"] or ""
            if not body.startswith(improve.OPENING) or self._source(project, body):
                continue
            for t in (*task["parents"], task["id"]):     # its planned steps were written from the same text
                self.hermes.archive(project, t)
            self.control.audit(Scope(project, "gateway"), "withdrawn", {"task": task["id"]})

    def _learn(self, scope, task, head, title, body="", kind="learning", tags=()):
        """What workers find out comes from code they may publish, so it is open. It stays a candidate until someone else confirms it."""
        try:
            safe(title, body)       # before anything is cut: half a credential no longer looks like one
            title, _, rest = title.strip().partition("\n")
            if len(title) > 200:
                cut = title.rfind(" ", 0, 190)
                title, rest = title[:cut if cut > 0 else 190] + " …", f"{title}\n{rest}"
            self.memory.add(Reader(scope.actor, scope.project, "checker"), kind, title, f"{rest}\n{body}"[:3900], tags=tags, tier="open",
                            evidence={"ref": f"{task}@{head}", "objective": self._objective(scope.project, task)})
            return True
        except Unfit as e:
            self.control.audit(scope, "not-remembered", {"task": task, "reason": str(e)[:200]})

    def _objective(self, project, task):
        t = self.hermes.task(project, task)
        for c in t["children"] if t else ():
            if self.hermes.task(project, c)["objective"]:
                return c
        return task

    def _catch_up(self):
        """Keep what accepted work taught. Also runs at start and after a repeated verdict, because a crash may have come before it."""
        for project, task, run, head, checker, got in self.control.unlearned():
            try:
                end = self.hermes.outcome(project, task, run)
                if end == "completed":
                    self._remember(Scope(project, checker), task, head, got)
                if end:
                    self.control.learned(project, task, run)
            except Exception as e:      # the work is accepted either way; this entry is tried again next time and holds up no other
                self.control.audit(Scope(project, checker), "not-remembered", {"task": task, "reason": type(e).__name__})

    def _remember(self, scope, task, head, got):
        """After an acceptance: the lesson, what the checker saw of known records, and the findings that did not block."""
        if got["lesson"]:
            self._learn(scope, task, head, got["lesson"])
        self._judge(scope, task, head, got["known"], accepted=True)
        for f in _rows(got["findings"]):
            if f.get("blocking") is False and isinstance(f.get("problem"), str) and f["problem"].strip():
                where = f"{f.get('path')}: {f.get('situation')}"
                self._learn(scope, task, head, f["problem"], where, "operational", ["improvement"])

    def _judge(self, scope, task, head, known, *, accepted):
        rows = _rows(known)
        if not rows:
            return
        evidence = {"ref": f"{task}@{head}", "objective": self._objective(scope.project, task)}
        for k in rows:
            if type(k.get("holds")) is not bool or type(k.get("revision")) is not int or k["holds"] and not accepted:
                continue
            try:
                self.memory.judge(Reader(scope.actor, scope.project, "checker"), str(k.get("id")), k["revision"], k["holds"], evidence)
            except Missing:
                self.control.audit(scope, "unknown-record", {"task": task, "id": str(k.get("id"))[:40]})

    def _memory(self, who, method, rest, body):
        if who.role == "ingress":
            raise Problem(403, "forbidden", "this credential only submits work")
        me = who.reader
        if method == "GET":
            if not rest:
                return {"records": [line(r) for r in self.memory.visible(me)], "damaged": self.memory.damaged(me),
                        "resolved": [line(r) for r in self.memory.resolved(me)]}
            if rest == ["similar"]:
                return {"pairs": self.memory.similar(me)}
            if len(rest) == 1:
                return self.memory.get(me, rest[0])
        elif rest == ["search"]:
            kinds, limit, budget = body.get("kinds"), body.get("limit", 5), body.get("budget", 1200)
            if kinds is not None and not (isinstance(kinds, list) and all(isinstance(k, str) for k in kinds)) \
                    or type(limit) is not int or not 1 <= limit <= 20 or type(budget) is not int or not 1 <= budget <= 8000:
                raise Problem(400, "invalid", "kinds is a list, limit 1 to 20 and budget 1 to 8000")
            return {"records": self.memory.search(me, text(body, "query"), kinds=kinds, limit=limit, budget=budget)}
        elif who.role in ("operator", "owner"):
            done, r = ("add" if not rest else rest[-1]), None
            if not rest:
                kind, project = text(body, "kind", 20), body.get("project", who.project)
                if me.owner != (kind == "personal") or not me.owner and (kind not in KINDS or project != who.project):
                    raise Problem(403, "forbidden", "the owner keeps personal records, an operator those of its own project")
                tags = body.get("tags", [])
                if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
                    raise Problem(400, "invalid", "tags must be a list of texts")
                r = self.memory.add(me, kind, text(body, "title", 300), body.get("body") and text(body, "body") or "", tags=tags,
                                    tier=body.get("tier", "private"), evidence={"ref": text(body, "source", 300), "objective": None}, status="verified")
            elif len(rest) == 2:
                rid, reason = rest[0], text(body, "reason", 300)
                safe(reason)
                if done == "correct":
                    r = self.memory.correct(me, rid, number(body, "revision"), text(body, "title", 300),
                                            None if "body" not in body else body["body"] and text(body, "body") or "", reason)
                elif done == "verify":
                    r = self.memory.verify(me, rid, reason)
                elif done == "merge":
                    r = self.memory.merge(me, rid, text(body, "into", 40), reason)
                elif done == "share":
                    unknown = set(map(str, body.get("projects") or [])) - ({p.project for p in self.principals.values()} - {OWNER})
                    if unknown:
                        raise Problem(400, "invalid", f"no such project: {', '.join(sorted(unknown))[:200]}")
                    wording = "" if body.get("body") == "" else text(body, "body", required=False)
                    r = self.memory.share(me, rid, body.get("projects"), reason, text(body, "title", 300, False), wording)
                elif done == "delete":
                    r = {"id": rid, "status": "deleted", "erased": [x["id"] for x in self.memory.delete(me, rid, reason)]}
            if r:
                self.control.audit(who.scope, f"memory-{done}", {"id": r["id"]})        # never the text
                if done in ("correct", "merge", "delete"):      # also when a deletion is asked again after a failure
                    with self._transition:     # the owner may change any project's record, an operator only its own
                        for project in sorted({p.project for p in self.principals.values()} - {OWNER}) if me.owner else [who.project]:
                            self._withdraw(project)
                return r
        else:
            raise Problem(403, "forbidden", "workers learn through accepted work only")
        raise Problem(404, "not-found", "unknown route")

    # --- budget (worker invocations, not money) ---
    def reserve(self, who, body):
        """A period is an objective. Its cap follows from its steps in Hermes, unless the operator set another one."""
        want = who.scope, text(body, "period", 40), text(body, "job", 120), number(body, "units")
        t = self.hermes.task(who.project, want[1])
        cap = JOBS_TO_PLAN + JOBS_PER_TASK * (1 + len(t["parents"])) if t else 0
        return {"reserved": self.control.reserve(*want, default=cap) or self.control.holds(*want)}     # repeating is safe

    def budget(self, who, body):
        self.control.set_budget(who.scope, text(body, "period", 40), number(body, "cap"))
        return {"cap": body["cap"]}

    # --- routing ---
    def handle(self, method, path, header, body):
        who = self.authenticate(header)
        parts = path.strip("/").split("/")
        if parts[0] != "v1":
            raise Problem(404, "not-found", "unknown route")
        parts = parts[1:]

        def role(*allowed):
            if who.role not in allowed:
                self.control.audit(who.scope, "denied", {"path": path, "role": who.role})
                raise Problem(403, "forbidden", f"role {who.role} may not do this")

        if parts[:1] == ["memory"]:
            return self._memory(who, method, parts[1:], body)
        if who.role == "owner":
            role()          # the owner's credential opens memory only; work goes through a project
        if method == "GET":
            if parts == ["tasks"]:
                return {"tasks": self.hermes.tasks(who.project)}
            if parts == ["unsettled"]:
                role("operator")
                return {"unsettled": self.control.unsettled(who.scope)}
            if parts == ["knowledge"]:
                found = [r for r in self.memory.visible(who.reader) if r["kind"] == "learning"] if who.role != "ingress" else []
                return {"knowledge": [{"task": (r["evidence"][0]["ref"]).partition("@")[0], "head": r["evidence"][0]["ref"].partition("@")[2],
                                       "lesson": f"{r['title']}\n{r['body']}".strip()} for r in sorted(found, key=lambda r: -r["at"])[:10]]}
            if len(parts) == 3 and parts[0] == "tasks" and parts[2] == "records":
                role("operator")
                return self.control.records(who.scope, parts[1])
            if len(parts) == 2 and parts[0] == "tasks":
                t = (self.hermes.task if who.role == "ingress" else self._task)(who.project, parts[1])     # ingress reads no memory
                if t:
                    head = self.control.accepted_head(who.scope, t["id"]) if t["status"] == "done" else None
                    return {**t, "accepted_head": head}
        elif parts == ["events"]:
            role("ingress", "operator")
            return self.submit(who, body)
        elif parts == ["claims"]:
            role("maker")
            return self.claim(who, body)
        elif parts == ["reviews"]:
            role("checker")
            return self.claim(who, body, review=True)
        elif parts == ["budget"]:
            role("operator")
            return self.budget(who, body)
        elif parts == ["reservations"]:
            role("maker", "checker")
            return self.reserve(who, body)
        elif len(parts) == 3 and parts[0] == "tasks":
            _, task, action = parts
            table = {"heartbeat": (("maker", "checker"), self.heartbeat), "handoff": (("maker",), self.handoff),
                     "release": (("maker", "checker"), self.release), "block": (("maker", "checker"), self.block),
                     "decompose": (("maker",), self.decompose), "verdict": (("checker",), self.verdict)}
            if action == "archive":
                role("operator")
                return {"archived": self.hermes.archive(who.project, task)}
            if action == "unblock":
                role("operator")
                self.control.audit(who.scope, "unblock", {"task": task})
                self.hermes.unblock(who.project, task)
                return {"status": "unblocked"}
            if action in table:
                allowed, fn = table[action]
                role(*allowed)
                return fn(who, task, body)
        raise Problem(404, "not-found", "unknown route or task")


def serve(gateway, host, port):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 30

        def reply(self, status, data):
            raw = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            if status >= 400:       # the request body may be unread
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            self.wfile.write(raw)

        def go(self, method):
            try:
                if method == "GET" and self.path == "/healthz":
                    return self.reply(200, {"ok": True, "epoch": gateway.epoch, "recovered": gateway.recovered})
                body = {}
                if method == "POST":
                    size = self.headers.get("Content-Length", "")
                    if not size.isdigit() or int(size) > MAX_BODY:
                        raise Problem(413, "too-large", f"body must be at most {MAX_BODY} bytes")
                    try:
                        body = json.loads(self.rfile.read(int(size)))
                    except ValueError:
                        raise Problem(400, "invalid", "body must be JSON")
                    if not isinstance(body, dict):
                        raise Problem(400, "invalid", "body must be a JSON object")
                self.reply(200, gateway.handle(method, self.path, self.headers.get("Authorization"), body))
            except Problem as e:
                self.reply(e.status, {"error": e.code, "message": str(e)})
            except Refused as e:
                self.reply(409, {"error": "refused", "message": str(e)})
            except Missing:
                self.reply(404, {"error": "not-found", "message": "no such record"})
            except Stale as e:
                self.reply(409, {"error": "stale", "message": str(e)})
            except ValueError as e:
                self.reply(400, {"error": "invalid", "message": str(e)})
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:
                print(json.dumps({"level": "error", "type": type(e).__name__, "detail": str(e)}), flush=True)
                self.reply(500, {"error": "internal", "message": "outcome unknown; repeat to reconcile"})

        def do_GET(self):
            self.go("GET")

        def do_POST(self):
            self.go("POST")

        def log_message(self, *args):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        request_queue_size = 512
        guard, sources = threading.Lock(), collections.Counter()

        def verify_request(self, request, address):
            with self.guard:
                if sum(self.sources.values()) >= MAX_CONNECTIONS or self.sources[address[0]] >= MAX_PER_SOURCE:
                    return False        # closed; clients retry with backoff
                self.sources[address[0]] += 1
                return True

        def process_request_thread(self, request, address):
            try:
                super().process_request_thread(request, address)
            finally:
                with self.guard:
                    self.sources[address[0]] -= 1

    server = Server((host, port), Handler)
    print(json.dumps({"level": "info", "listening": server.server_address[1], "epoch": gateway.epoch,
                      "recovered": gateway.recovered}), flush=True)
    return server


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--state", required=True)
    a.add_argument("--principals", required=True)
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--port", type=int, default=8787)
    a = a.parse_args()
    os.umask(0o077)
    serve(Gateway(a.state, load_principals(a.principals)), a.host, a.port).serve_forever()


if __name__ == "__main__":
    main()
