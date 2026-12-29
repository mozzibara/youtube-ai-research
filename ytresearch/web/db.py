"""Durable queue. Never replay a claim whose execution is uncertain."""
from contextlib import contextmanager
import json
import sqlite3
import uuid
from .usage import now

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, video_id TEXT NOT NULL UNIQUE, url TEXT NOT NULL,
 state TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 ytr_job_id TEXT, plan TEXT, plan_sha256 TEXT, result TEXT, error TEXT,
 current_chunk INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
 frames INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS approvals(
 job_id TEXT PRIMARY KEY REFERENCES jobs(id), plan_sha256 TEXT NOT NULL,
 indices TEXT NOT NULL, attempt_limit INTEGER NOT NULL, approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usage_snapshots(
 id INTEGER PRIMARY KEY, job_id TEXT REFERENCES jobs(id), phase TEXT NOT NULL,
 captured_at TEXT NOT NULL, normalized_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS job_events(
 id INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id),
 stage TEXT NOT NULL, event_code TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS artifacts(
 job_id TEXT PRIMARY KEY REFERENCES jobs(id), export_id TEXT NOT NULL,
 manifest_sha256 TEXT NOT NULL, zip_sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL);
"""
ACTIVE = ("PREPARING", "RUNNING_AGY", "EXPORTING", "PACKAGING")
PENDING = ("QUEUED_PREPARE", "WAITING_APPROVAL", "QUEUED_RUN")

class Conflict(ValueError):
    pass

class Store:
    def __init__(self, path):
        self.path = path
        with self.tx() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def tx(self):
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def row(row):
        if row is None:
            return None
        d = dict(row)
        for k in ("plan", "result"):
            if d[k] is not None:
                d[k] = json.loads(d[k])
        return d

    def get(self, key):
        with self.tx() as c:
            return self.row(c.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone())

    def list(self, limit=50, offset=0):
        with self.tx() as c:
            return [self.row(r) for r in c.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC,id DESC LIMIT ? OFFSET ?",
                (limit, offset))]

    def search(self, limit=50, offset=0, q="", state="", sort="created_desc"):
        """Read-only filtered history; never change queue or approval state."""
        allowed = {"created_desc":"created_at DESC,id DESC",
                   "created_asc":"created_at ASC,id ASC",
                   "updated_desc":"updated_at DESC,id DESC",
                   "updated_asc":"updated_at ASC,id ASC"}
        states = set(ACTIVE + PENDING + ("REVIEW_REQUIRED","BLOCKED","CANCELLED"))
        if (not 1 <= limit <= 100 or not 0 <= offset <= 100000
                or len(q)>200 or state not in states | {"","OPEN"} or sort not in allowed):
            raise ValueError("INVALID_HISTORY_FILTER")
        clauses, args = [], []
        if q:
            clauses.append("(instr(lower(video_id),lower(?))>0 OR instr(lower(url),lower(?))>0 OR instr(lower(id),lower(?))>0)")
            args.extend([q]*3)
        if state=="OPEN":
            clauses.append("state IN ("+",".join("?" for _ in ACTIVE+PENDING)+")")
            args.extend(ACTIVE+PENDING)
        elif state:
            clauses.append("state=?")
            args.append(state)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        from contextlib import closing
        with closing(sqlite3.connect(self.path,timeout=10)) as c:
            c.row_factory=sqlite3.Row
            c.execute("PRAGMA query_only=ON")
            return [self.row(r) for r in c.execute(
                "SELECT * FROM jobs"+where+" ORDER BY "+allowed[sort]+" LIMIT ? OFFSET ?",
                (*args,limit,offset))]

    def events(self, key, limit=100, offset=0):
        from contextlib import closing
        if not 1 <= limit <= 100 or not 0 <= offset <= 100000:
            raise ValueError("INVALID_PAGE")
        with closing(sqlite3.connect(self.path,timeout=10)) as c:
            c.row_factory=sqlite3.Row
            c.execute("PRAGMA query_only=ON")
            return [dict(r) for r in c.execute(
                "SELECT id,stage,event_code,created_at FROM job_events WHERE job_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                (key,limit,offset))]

    def event(self, c, key, state, code):
        c.execute("INSERT INTO job_events(job_id,stage,event_code,created_at) VALUES(?,?,?,?)",
                  (key, state, code, now()))

    def submit(self, video, url, limit):
        with self.tx() as c:
            old = c.execute("SELECT * FROM jobs WHERE video_id=?", (video,)).fetchone()
            if old:
                return self.row(old), True
            count = c.execute("SELECT count(*) FROM jobs WHERE state IN (?,?,?)", PENDING).fetchone()[0]
            if count >= limit:
                raise Conflict("QUEUE_FULL")
            key, t = str(uuid.uuid4()), now()
            c.execute("INSERT INTO jobs(id,video_id,url,state,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                      (key, video, url, "QUEUED_PREPARE", t, t))
            self.event(c, key, "QUEUED_PREPARE", "SUBMITTED")
            return self.row(c.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone()), False

    def approve(self, key, digest, indices, limit):
        with self.tx() as c:
            job = self.row(c.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone())
            if not job:
                raise Conflict("JOB_NOT_FOUND")
            existing = c.execute("SELECT * FROM approvals WHERE job_id=?", (key,)).fetchone()
            if existing:
                if (existing["plan_sha256"], json.loads(existing["indices"]), existing["attempt_limit"]) == (digest, indices, limit):
                    return
                raise Conflict("APPROVAL_ALREADY_CONSUMED")
            if (job["state"] != "WAITING_APPROVAL" or job["plan_sha256"] != digest
                    or job["plan"]["indices"] != indices or len(indices) != limit):
                raise Conflict("PLAN_CHANGED")
            c.execute("INSERT INTO approvals VALUES(?,?,?,?,?)",
                      (key, digest, json.dumps(indices), limit, now()))
            c.execute("UPDATE jobs SET state='QUEUED_RUN',updated_at=? WHERE id=?", (now(), key))
            self.event(c, key, "QUEUED_RUN", "APPROVED")

    def claim(self):
        with self.tx() as c:
            if c.execute("SELECT 1 FROM jobs WHERE state IN (?,?,?,?)", ACTIVE).fetchone():
                return None
            # Unknown prior child/session state blocks all further claims.
            # Owner recovery is separate; no web reset or auto-reclaim.
            if c.execute("SELECT 1 FROM jobs WHERE state='REVIEW_REQUIRED' AND "
                         "(error='INTERRUPTED_NO_REPLAY' OR (error='OPERATION_STOPPED_NO_RETRY' AND attempts>0))").fetchone():
                return None
            row = c.execute("SELECT * FROM jobs WHERE state IN ('QUEUED_PREPARE','QUEUED_RUN') ORDER BY created_at,id LIMIT 1").fetchone()
            if row is None:
                return None
            state = "PREPARING" if row["state"] == "QUEUED_PREPARE" else "RUNNING_AGY"
            c.execute("UPDATE jobs SET state=?,updated_at=? WHERE id=?", (state, now(), row["id"]))
            self.event(c, row["id"], state, "CLAIMED")
            return self.row(c.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone())

    def reconcile(self):
        with self.tx() as c:
            for row in c.execute("SELECT id FROM jobs WHERE state IN (?,?,?,?)", ACTIVE).fetchall():
                c.execute("UPDATE jobs SET state='REVIEW_REQUIRED',error='INTERRUPTED_NO_REPLAY',updated_at=? WHERE id=?",
                          (now(), row["id"]))
                self.event(c, row["id"], "REVIEW_REQUIRED", "INTERRUPTED_NO_REPLAY")

    def cancel(self, key):
        with self.tx() as c:
            changed = c.execute("UPDATE jobs SET state='CANCELLED',updated_at=? WHERE id=? AND state IN (?,?,?)",
                                (now(), key, *PENDING)).rowcount
            if not changed:
                raise Conflict("CANNOT_CANCEL")
            self.event(c, key, "CANCELLED", "OWNER_CANCELLED")

    def update(self, key, expected, state, **fields):
        allowed = {"ytr_job_id", "plan", "plan_sha256", "result", "error",
                   "current_chunk", "attempts", "frames"}
        if not set(fields) <= allowed:
            raise ValueError("UNKNOWN_FIELD")
        data = {k: json.dumps(v, ensure_ascii=False) if k in ("plan", "result") else v
                for k, v in fields.items()}
        data.update(state=state, updated_at=now())
        with self.tx() as c:
            changed = c.execute("UPDATE jobs SET " + ",".join(k+"=?" for k in data)
                                + " WHERE id=? AND state=?", (*data.values(), key, expected)).rowcount
            if changed != 1:
                raise Conflict("STATE_CHANGED")
            self.event(c, key, state, "STATE_UPDATED")
            if "result" in fields and fields["result"]:
                a = fields["result"]["export"]
                c.execute("INSERT INTO artifacts VALUES(?,?,?,?,?)",
                          (key, a["export_id"], a["manifest_sha256"], a["zip_sha256"], a["size_bytes"]))

    def snapshot(self, job, phase, value):
        with self.tx() as c:
            c.execute("INSERT INTO usage_snapshots(job_id,phase,captured_at,normalized_json) VALUES(?,?,?,?)",
                      (job, phase, value["captured_at"], json.dumps(value)))

    def latest_usage(self):
        with self.tx() as c:
            row = c.execute("SELECT normalized_json FROM usage_snapshots ORDER BY id DESC LIMIT 1").fetchone()
            return json.loads(row[0]) if row else None
