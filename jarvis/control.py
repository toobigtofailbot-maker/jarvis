"""Local reference controls, not a Hermes replacement or production security boundary."""
import sqlite3, hashlib, json, time
from contextlib import contextmanager
from dataclasses import dataclass

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

@dataclass(frozen=True)
class Scope:
    # Constructed by a trusted gateway, NOT accepted from model/client JSON.
    project: str
    actor: str

class Control:
    def __init__(self, db):
        self.db=str(db)
        with self.tx() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS inbox(project TEXT, source TEXT, event TEXT, hash TEXT, payload TEXT,
                state TEXT NOT NULL DEFAULT 'pending', receipt TEXT, PRIMARY KEY(project,source,event));
            CREATE TABLE IF NOT EXISTS capabilities(project TEXT, id TEXT, revision TEXT, source TEXT, evidence TEXT,
                status TEXT, PRIMARY KEY(project,id,revision));
            CREATE TABLE IF NOT EXISTS adoption(seq INTEGER PRIMARY KEY, project TEXT, id TEXT, revision TEXT,
                action TEXT, detail TEXT, at REAL);
            CREATE TABLE IF NOT EXISTS budgets(project TEXT, period TEXT, cap INTEGER NOT NULL,
                PRIMARY KEY(project,period));
            CREATE TABLE IF NOT EXISTS reservations(project TEXT, period TEXT, job TEXT, units INTEGER,
                state TEXT, PRIMARY KEY(project,period,job));
            CREATE TABLE IF NOT EXISTS handoffs(project TEXT, task TEXT, run INTEGER, head TEXT, evidence TEXT,
                maker TEXT, at REAL, PRIMARY KEY(project,task,run));
            CREATE TABLE IF NOT EXISTS verdicts(project TEXT, task TEXT, run INTEGER, head TEXT, verdict TEXT,
                receipt TEXT, checker TEXT, at REAL, PRIMARY KEY(project,task,run));
            CREATE TABLE IF NOT EXISTS knowledge(seq INTEGER PRIMARY KEY, project TEXT, task TEXT, head TEXT,
                lesson TEXT, at REAL, UNIQUE(project,task,head));
            CREATE TABLE IF NOT EXISTS unlearned(project TEXT, task TEXT, run INTEGER, head TEXT, checker TEXT, body TEXT,
                PRIMARY KEY(project,task,run));
            CREATE TABLE IF NOT EXISTS manifests(project TEXT, id TEXT, revision TEXT, body TEXT,
                PRIMARY KEY(project,id,revision));
            CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, project TEXT, actor TEXT, action TEXT,
                detail TEXT, at REAL);
            """)
            if "epoch" not in [r[1] for r in c.execute("PRAGMA table_info(inbox)")]:
                c.execute("ALTER TABLE inbox ADD COLUMN epoch TEXT")
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.db,timeout=20,isolation_level=None)
        try:
            c.execute("PRAGMA secure_delete=ON")       # SQLite otherwise leaves deleted text in the file
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    def ingress(self,scope,source,event,payload):
        if not all(isinstance(x,str) and x.strip() for x in (scope.project,scope.actor,source,event)):
            raise ValueError("missing scoped identity")
        h=digest(payload)
        with self.tx() as c:
            row=c.execute("SELECT hash,state,receipt FROM inbox WHERE project=? AND source=? AND event=?",(scope.project,source,event)).fetchone()
            if row:
                if row[0]!=h: raise ValueError("event key collision")
                return {"created":False,"state":row[1],"receipt":row[2]}
            c.execute("INSERT INTO inbox(project,source,event,hash,payload) VALUES(?,?,?,?,?)",
                (scope.project,source,event,h,json.dumps(payload,sort_keys=True)))
            return {"created":True,"state":"pending","receipt":None}
    def claim(self,scope,source,event,epoch=None):
        # Durable intent before external effect. Ambiguous crash is never blindly retried.
        # epoch names the gateway process that owns the in-flight effect.
        with self.tx() as c:
            return c.execute("UPDATE inbox SET state='unknown',epoch=? WHERE project=? AND source=? AND event=? AND state='pending'",
                (epoch,scope.project,source,event)).rowcount==1
    def unsettled(self,scope):
        with self.tx() as c:
            return [dict(zip(("source","event","state"),r,strict=True)) for r in c.execute(
                "SELECT source,event,state FROM inbox WHERE project=? AND state!='done' LIMIT 200",(scope.project,))]
    def orphans(self,epoch):
        """Unknown effects whose owning gateway process is gone."""
        with self.tx() as c:
            return c.execute("SELECT project,source,event FROM inbox WHERE state='unknown' AND epoch IS NOT ?",(epoch,)).fetchall()
    def release_absent(self,scope,source,event):
        """Unknown back to pending. Caller must hold proof that the effect never happened."""
        with self.tx() as c:
            return c.execute("UPDATE inbox SET state='pending',epoch=NULL WHERE project=? AND source=? AND event=? AND state='unknown'",
                (scope.project,source,event)).rowcount==1
    def reconcile(self,scope,source,event,receipt):
        if not isinstance(receipt,str) or not receipt.strip(): raise ValueError("verified remote receipt required")
        # Caller must independently query Hermes by stable idempotency key.
        with self.tx() as c:
            return c.execute("UPDATE inbox SET state='done',receipt=? WHERE project=? AND source=? AND event=? AND state='unknown'",
                (receipt,scope.project,source,event)).rowcount==1
    def register(self,scope,cid,revision,source,evidence):
        if not all(isinstance(x,str) and x.strip() for x in (cid,revision,source,evidence)): raise ValueError("missing provenance")
        with self.tx() as c:
            c.execute("INSERT INTO capabilities VALUES(?,?,?,?,?,'cataloged')",(scope.project,cid,revision,source,evidence))
            self._log(c,scope,cid,revision,"cataloged",evidence)
    def transition(self,scope,cid,revision,target,proof):
        # Internal workflow proof, NOT cryptographic admission or worker authorization.
        allowed={"cataloged":{"screened","revoked"},"screened":{"tested","revoked"},
                 "tested":{"active","revoked"},"active":{"disabled","revoked"},
                 "disabled":{"screened","revoked"},"revoked":set()}
        if not isinstance(proof,str) or not proof.strip(): raise ValueError("missing evidence")
        with self.tx() as c:
            row=c.execute("SELECT status FROM capabilities WHERE project=? AND id=? AND revision=?",(scope.project,cid,revision)).fetchone()
            if not row or target not in allowed[row[0]]: raise ValueError("invalid scoped transition")
            c.execute("UPDATE capabilities SET status=? WHERE project=? AND id=? AND revision=?",(target,scope.project,cid,revision))
            self._log(c,scope,cid,revision,target,proof)
    def _log(self,c,scope,cid,revision,action,detail):
        c.execute("INSERT INTO adoption(project,id,revision,action,detail,at) VALUES(?,?,?,?,?,?)",
                  (scope.project,cid,revision,action,detail,time.time()))
    def save_manifest(self,scope,cid,revision,body):
        with self.tx() as c:
            c.execute("INSERT OR REPLACE INTO manifests VALUES(?,?,?,?)",(scope.project,cid,revision,json.dumps(body,sort_keys=True)))
    def manifest(self,scope,cid,revision):
        with self.tx() as c:
            r=c.execute("SELECT body FROM manifests WHERE project=? AND id=? AND revision=?",(scope.project,cid,revision)).fetchone()
            return r and json.loads(r[0])
    def active(self,scope,limit=5):
        if not isinstance(limit,int) or not 1<=limit<=20: raise ValueError("limit 1..20")
        with self.tx() as c:
            return c.execute("SELECT id,revision,source FROM capabilities WHERE project=? AND status='active' ORDER BY id,revision LIMIT ?",(scope.project,limit)).fetchall()
    def report(self,scope,since=0):
        with self.tx() as c:
            return c.execute("SELECT id,revision,action,detail,at FROM adoption WHERE project=? AND at>=? ORDER BY seq",(scope.project,since)).fetchall()
    def set_budget(self,scope,period,cap):
        if type(cap) is not int or cap<0: raise ValueError("non-negative integral units")
        with self.tx() as c:
            c.execute("INSERT INTO budgets VALUES(?,?,?) ON CONFLICT(project,period) DO UPDATE SET cap=excluded.cap",(scope.project,period,cap))
    def reserve(self,scope,period,job,units,default=0):
        if type(units) is not int or units<1: raise ValueError("positive integral units")
        with self.tx() as c:
            old=c.execute("SELECT units FROM reservations WHERE project=? AND period=? AND job=?",(scope.project,period,job)).fetchone()
            if old:
                if old[0]!=units: raise ValueError("reservation mismatch")
                return False
            cap=c.execute("SELECT cap FROM budgets WHERE project=? AND period=?",(scope.project,period)).fetchone()
            used=c.execute("SELECT COALESCE(SUM(units),0) FROM reservations WHERE project=? AND period=?",(scope.project,period)).fetchone()[0]
            if used+units>(cap[0] if cap else default): return False
            c.execute("INSERT INTO reservations VALUES(?,?,?,?,'held')",(scope.project,period,job,units))
            return True
    def audit(self,scope,action,detail):
        with self.tx() as c:
            c.execute("INSERT INTO audit(project,actor,action,detail,at) VALUES(?,?,?,?,?)",
                      (scope.project,scope.actor,action,json.dumps(detail,sort_keys=True),time.time()))
    def handoff(self,scope,task,run,head,evidence):
        with self.tx() as c:
            c.execute("INSERT OR REPLACE INTO handoffs VALUES(?,?,?,?,?,?,?)",
                      (scope.project,task,run,head,json.dumps(evidence,sort_keys=True),scope.actor,time.time()))
    def latest_handoff(self,scope,task):
        with self.tx() as c:
            r=c.execute("SELECT run,head,evidence,maker FROM handoffs WHERE project=? AND task=? ORDER BY run DESC LIMIT 1",(scope.project,task)).fetchone()
            return r and {"run":r[0],"head":r[1],"evidence":json.loads(r[2]),"maker":r[3]}
    def verdict(self,scope,task,run,head,verdict,receipt,learned=None):
        """`learned` is kept until memory has it, so that a crash in between loses nothing."""
        with self.tx() as c:
            if learned:
                c.execute("INSERT OR REPLACE INTO unlearned VALUES(?,?,?,?,?,?)",(scope.project,task,run,head,scope.actor,json.dumps(learned)))
            c.execute("INSERT OR IGNORE INTO verdicts VALUES(?,?,?,?,?,?,?,?)",
                      (scope.project,task,run,head,verdict,json.dumps(receipt,sort_keys=True),scope.actor,time.time()))
    def unlearned(self):
        with self.tx() as c:
            return [(*r[:5],json.loads(r[5])) for r in c.execute("SELECT project,task,run,head,checker,body FROM unlearned ORDER BY rowid").fetchall()]
    def learned(self,project,task,run):
        with self.tx() as c:
            c.execute("DELETE FROM unlearned WHERE project=? AND task=? AND run=?",(project,task,run))
    def verdict_for(self,scope,task,run):
        with self.tx() as c:
            r=c.execute("SELECT head,verdict,checker FROM verdicts WHERE project=? AND task=? AND run=?",(scope.project,task,run)).fetchone()
            return r and {"head":r[0],"verdict":r[1],"checker":r[2]}
    def accepted_head(self,scope,task):
        with self.tx() as c:
            r=c.execute("SELECT head FROM verdicts WHERE project=? AND task=? AND verdict='accept' ORDER BY run DESC LIMIT 1",(scope.project,task)).fetchone()
            return r and r[0]
    def records(self,scope,task):
        """Everything handed off and judged for one task, in order. For the operator's evidence export."""
        with self.tx() as c:
            def rows(table,keys,body):
                for r in c.execute(f"SELECT run,head,{keys},{body},at FROM {table} WHERE project=? AND task=? ORDER BY run",(scope.project,task)):
                    d=dict(zip(("run","head",*keys.split(","),body,"at"),r,strict=True))
                    yield {**d,body:json.loads(d[body])}
            return {"handoffs":list(rows("handoffs","maker","evidence")),"verdicts":list(rows("verdicts","verdict,checker","receipt"))}
    def holds(self,scope,period,job,units):
        with self.tx() as c:
            return c.execute("SELECT 1 FROM reservations WHERE project=? AND period=? AND job=? AND units=?",(scope.project,period,job,units)).fetchone() is not None
    def old_lessons(self):
        """Lessons from before jarvis/memory.py held them. Nothing writes this table any more."""
        with self.tx() as c:
            return c.execute("SELECT project,task,head,lesson FROM knowledge ORDER BY seq").fetchall()
    def forget(self,gone):
        """Erase the old copy of deleted records, found by the work they came from."""
        with self.tx() as c:
            for project,evidence in gone:
                for e in evidence:
                    task,_,head=e["ref"].partition("@")
                    c.execute("DELETE FROM knowledge WHERE project=? AND task=? AND head=?",(project,task,head))
