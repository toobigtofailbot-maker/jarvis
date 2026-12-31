"""The only module that touches native Hermes. It runs inside the control identity.

One Hermes board per JARVIS project; Hermes stays the sole owner of task state. This
is a thin mapping onto native lifecycle calls, with no scheduling or state of its own.
"""
import hashlib, json, os
from contextlib import contextmanager


class Refused(Exception):
    """Hermes declined the transition (stale run, lost claim, wrong state)."""


def remote_key(project, source, event):
    raw = "\0".join((project, source, event)).encode()
    return "jarvis:" + hashlib.sha256(raw).hexdigest()


class Hermes:
    def __init__(self, home, projects):
        os.environ["HERMES_HOME"] = str(home)
        # A stray override would send every project to one database.
        for name in ("HERMES_KANBAN_DB", "HERMES_KANBAN_BOARD", "HERMES_KANBAN_HOME"):
            os.environ.pop(name, None)
        from hermes_cli import kanban_db, kanban_db_boards, kanban_db_connect, kanban_db_graph
        self.kb, self.kbc, self.graph = kanban_db, kanban_db_connect, kanban_db_graph
        for p in projects:
            kanban_db_boards.create_board(p, name=p)

    @contextmanager
    def board(self, project):
        with self.kbc.connect_closing(board=project) as c:
            yield c

    # --- ingress ---
    def create(self, project, key, title, body, *, triage, priority, created_by):
        with self.board(project) as c:
            return self.kb.create_task(c, title=title, body=body, triage=triage, priority=priority,
                                       created_by=created_by, idempotency_key=key, assignee="maker",
                                       board=project)

    def find(self, project, key):
        """All tasks for a key, archived included: native lookup skips archived ones."""
        with self.board(project) as c:
            return [r["id"] for r in c.execute(
                "SELECT id FROM tasks WHERE idempotency_key=? ORDER BY created_at,id", (key,))]

    # --- reads ---
    def task(self, project, task_id):
        with self.board(project) as c:
            t = self.kb.get_task(c, task_id)
            if not t:
                return None
            runs = c.execute("SELECT id,profile,status,outcome,summary,started_at,ended_at FROM task_runs WHERE task_id=? ORDER BY id",
                             (task_id,)).fetchall()
            return {"id": t.id, "title": t.title, "body": t.body, "status": t.status, "assignee": t.assignee,
                    "priority": t.priority, "run_id": t.current_run_id, "result": t.result,
                    "objective": c.execute("SELECT 1 FROM task_events WHERE task_id=? AND kind='decomposed'",
                                           (task_id,)).fetchone() is not None,
                    "parents": self.kb.parent_ids(c, task_id), "children": self.kb.child_ids(c, task_id),
                    "runs": [dict(r) for r in runs]}

    def tasks(self, project, status=None):
        with self.board(project) as c:
            return [{"id": t.id, "title": t.title, "status": t.status, "priority": t.priority}
                    for t in self.kb.list_tasks(c, status=status, include_archived=True)]

    # --- lifecycle ---
    def claim(self, project, claimer, *, review=False, ttl=300, task_id=None):
        """Claim the highest-priority task, or return the run this claimer already holds."""
        with self.board(project) as c:
            self.kb.release_stale_claims(c)
            self.kb.recompute_ready(c)
            held = c.execute("SELECT id FROM tasks WHERE status='running' AND claim_lock=?", (claimer,)).fetchone()
            if held:
                t = self.kb.get_task(c, held["id"])
                return {"id": t.id, "run_id": t.current_run_id, "resumed": True}
            take = self.kb.claim_review_task if review else self.kb.claim_task
            status = "review" if review else "ready"
            sql, args = "SELECT id FROM tasks WHERE status=?", [status]
            if task_id:
                sql, args = sql + " AND id=?", [status, task_id]
            for row in c.execute(sql + " ORDER BY priority DESC, created_at, id", args).fetchall():
                t = take(c, row["id"], ttl_seconds=ttl, claimer=claimer)
                if t:
                    return {"id": t.id, "run_id": t.current_run_id, "resumed": False}
            return None

    def heartbeat(self, project, task_id, claimer, ttl=300):
        with self.board(project) as c:
            return self.kb.heartbeat_claim(c, task_id, ttl_seconds=ttl, claimer=claimer)

    def owns(self, project, task_id, run_id, claimer):
        with self.board(project) as c:
            return c.execute("SELECT 1 FROM tasks WHERE id=? AND status='running' AND current_run_id=? AND claim_lock=?",
                             (task_id, run_id, claimer)).fetchone() is not None

    def outcome(self, project, task_id, run_id):
        """How a run ended natively; None while open or unknown. This decides replays."""
        with self.board(project) as c:
            r = c.execute("SELECT outcome FROM task_runs WHERE id=? AND task_id=?", (run_id, task_id)).fetchone()
            return r and r["outcome"]

    def handoff(self, project, task_id, run_id, summary, metadata):
        with self.board(project) as c:
            ok, why = self.kb.request_review(c, task_id, summary=summary, metadata=metadata, reviewer="checker",
                                             expected_run_id=run_id, with_reason=True)
        if not ok:
            raise Refused(why)

    def accept(self, project, task_id, run_id, summary, metadata):
        with self.board(project) as c:
            if not self.kb.complete_task(c, task_id, summary=summary, result=summary, metadata=metadata,
                                         expected_run_id=run_id):
                raise Refused("run is no longer current")

    def changes(self, project, task_id, run_id, reason):
        with self.board(project) as c:
            ok, why = self.kb.request_changes(c, task_id, reason=reason, expected_run_id=run_id)
        if not ok:
            raise Refused(why)

    def block(self, project, task_id, run_id, reason, kind):
        with self.board(project) as c:
            if not self.kb.block_task(c, task_id, reason=reason, kind=kind, expected_run_id=run_id):
                raise Refused("run is no longer current")

    def release(self, project, task_id, run_id, claimer, reason):
        """Give a claim back untouched, e.g. when the provider quota is exhausted."""
        if not self.owns(project, task_id, run_id, claimer):
            raise Refused("run is no longer current")
        with self.board(project) as c:
            if not self.kb.reclaim_task(c, task_id, reason=reason):
                raise Refused("claim changed")

    def decompose(self, project, task_id, children, author):
        with self.board(project) as c:
            if self.worked(c, task_id):
                raise Refused("task already has work; it needs the operator, not a new plan")
            ids = self.graph.decompose_triage_task(c, task_id, root_assignee="maker", children=children, author=author)
            if ids is None:     # already decomposed: return the recorded graph
                e = c.execute("SELECT payload FROM task_events WHERE task_id=? AND kind='decomposed'",
                              (task_id,)).fetchone()
                if not e:
                    raise Refused("task is not awaiting decomposition")
                ids = json.loads(e["payload"])["child_ids"]
            return ids

    def unblock(self, project, task_id):
        with self.board(project) as c:
            # Hermes sends a repeated block to triage; `specify` is its way back out of there.
            if not (self.kb.unblock_task(c, task_id) or self.worked(c, task_id) and self.kb.specify_triage_task(c, task_id)):
                raise Refused("task is not blocked")

    @staticmethod
    def worked(c, task_id):
        return c.execute("SELECT 1 FROM task_runs WHERE task_id=?", (task_id,)).fetchone() is not None

    def archive(self, project, task_id):
        with self.board(project) as c:
            return self.kb.archive_task(c, task_id)
