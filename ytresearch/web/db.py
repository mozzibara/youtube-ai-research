"""Durable queue. Never replay a claim whose execution is uncertain."""
from contextlib import closing, contextmanager
import json
from pathlib import Path
import re
import sqlite3
import uuid
from .usage import now

VERSION = 2
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, video_id TEXT UNIQUE, url TEXT,
 state TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 ytr_job_id TEXT, plan TEXT, plan_sha256 TEXT, result TEXT, error TEXT,
 current_chunk INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
 frames INTEGER NOT NULL DEFAULT 0,
 source_kind TEXT NOT NULL CHECK(source_kind IN ('YOUTUBE','LOCAL_MP4')),
 source_key TEXT NOT NULL UNIQUE, title TEXT,
 external_stage TEXT NOT NULL, hold INTEGER NOT NULL DEFAULT 0 CHECK(hold IN (0,1)))""",
    """CREATE TABLE IF NOT EXISTS approvals(
 id INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id), plan_sha256 TEXT NOT NULL,
 indices TEXT NOT NULL, attempt_limit INTEGER NOT NULL, approved_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS usage_snapshots(
 id INTEGER PRIMARY KEY, job_id TEXT REFERENCES jobs(id), phase TEXT NOT NULL,
 captured_at TEXT NOT NULL, normalized_json TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS job_events(
 id INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id),
 stage TEXT NOT NULL, event_code TEXT NOT NULL, created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS artifacts(
 job_id TEXT NOT NULL REFERENCES jobs(id), export_id TEXT NOT NULL,
 manifest_sha256 TEXT NOT NULL, zip_sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL,
 PRIMARY KEY(job_id,export_id))""",
    """CREATE TABLE IF NOT EXISTS job_chunks(
 job_id TEXT NOT NULL REFERENCES jobs(id), idx INTEGER NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('RESERVED','CAPTURED')), PRIMARY KEY(job_id,idx))""",
)
ACTIVE = ("PREPARING", "RUNNING_AGY", "EXPORTING", "PACKAGING")
PENDING = ("QUEUED_PREPARE", "WAITING_APPROVAL", "QUEUED_RUN")

# Written immediately before the external action, so NONE proves that no
# request left this machine. UNKNOWN marks rows older than this contract.
STAGES = ("UNKNOWN", "NONE", "METADATA_REQUESTED", "DOWNLOAD_REQUESTED",
          "AGY_SUBMITTED", "RESULT_CAPTURED")

class Conflict(ValueError):
    pass

def _open(path):
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn

def _backup(path):
    target = Path(path).with_name(Path(path).name + ".v1-" + uuid.uuid4().hex[:12] + ".bak")
    with closing(sqlite3.connect(path, timeout=10)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("DB_BACKUP_INVALID")
    return target

def _from_v1(c):
    """Rebuild v1 tables in place; every old column value is kept as it was."""
    old = ("jobs", "approvals", "artifacts")
    rows = {t: [dict(r) for r in c.execute("SELECT * FROM " + t)] for t in old}
    for table in old:
        c.execute("DROP TABLE " + table)
    for sql in SCHEMA:
        c.execute(sql)
    def insert(table, row):
        c.execute("INSERT INTO %s(%s) VALUES(%s)" % (table, ",".join(row), ",".join("?" * len(row))),
                  tuple(row.values()))
    for r in rows["jobs"]:
        held = r["state"] == "REVIEW_REQUIRED" and (
            r["error"] == "INTERRUPTED_NO_REPLAY"
            or r["error"] == "OPERATION_STOPPED_NO_RETRY" and r["attempts"] > 0)
        insert("jobs", {**r, "source_kind": "YOUTUBE", "source_key": "youtube:" + r["video_id"],
                        "external_stage": "UNKNOWN", "hold": int(held)})
    jobs = {r["id"]: r for r in rows["jobs"]}
    for r in rows["approvals"]:
        insert("approvals", r)
        job = jobs[r["job_id"]]
        if job["state"] not in PENDING + ("CANCELLED",):
            # v1 kept no per-chunk record. It ran in order and packaged only
            # captured chunks; without a result every approved chunk is used.
            used = json.loads(r["indices"])
            if job["result"]:
                used = used[:job["attempts"]]
            for n, i in enumerate(used):
                insert("job_chunks", {"job_id": r["job_id"], "idx": i,
                                      "state": "CAPTURED" if job["result"] and n < job["frames"] else "RESERVED"})
    for r in rows["artifacts"]:
        insert("artifacts", r)

def migrate(path):
    """Create or upgrade in one transaction; an old file is backed up first."""
    with closing(_open(path)) as c:
        c.execute("PRAGMA foreign_keys=OFF")
        version = c.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, VERSION):
            raise ValueError("UNKNOWN_DB_VERSION")
        backup = None
        if version != VERSION:
            c.execute("BEGIN IMMEDIATE")
            try:
                # A second process may have finished while this one waited.
                version = c.execute("PRAGMA user_version").fetchone()[0]
                old = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
                if version == 0 and old:
                    backup = _backup(path)
                    _from_v1(c)
                    if c.execute("PRAGMA foreign_key_check").fetchall():
                        raise ValueError("DB_MIGRATION_INVALID")
                elif version == 0:
                    for sql in SCHEMA:
                        c.execute(sql)
                c.execute("PRAGMA user_version=%d" % VERSION)
                c.execute("COMMIT")
            except BaseException:
                c.execute("ROLLBACK")
                raise
        return {"from": 1 if backup else VERSION, "to": VERSION, "backup": str(backup) if backup else None,
                "jobs": c.execute("SELECT count(*) FROM jobs").fetchone()[0]}

class Store:
    def __init__(self, path):
        self.path = path
        migrate(path)

    @contextmanager
    def tx(self):
        conn = _open(self.path)
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    @contextmanager
    def reading(self):
        with closing(_open(self.path)) as c:
            c.execute("PRAGMA query_only=ON")
            yield c

    @staticmethod
    def row(row):
        if row is None:
            return None
        d = dict(row)
        for k in ("plan", "result"):
            if d[k] is not None:
                d[k] = json.loads(d[k])
        return d

    @staticmethod
    def _job(c, key):
        return Store.row(c.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone())

    @staticmethod
    def _approved(c, key):
        row = c.execute("SELECT indices FROM approvals WHERE job_id=? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    @staticmethod
    def _chunks(c, key):
        return {r["idx"]: r["state"] for r in c.execute(
            "SELECT idx,state FROM job_chunks WHERE job_id=? ORDER BY idx", (key,))}

    def get(self, key):
        with self.reading() as c:
            return self._job(c, key)

    def chunks(self, key):
        with self.reading() as c:
            return self._chunks(c, key)

    def remaining(self, job):
        """Planned chunks that were never handed to AGY."""
        used = self.chunks(job["id"])
        return [i for i in (job["plan"] or {}).get("indices", []) if i not in used]

    @staticmethod
    def _refusal(job, left):
        """Why this job cannot continue, or None."""
        if job["hold"]:
            return "HOLD_ACTIVE"
        if job["state"] not in ("REVIEW_REQUIRED", "BLOCKED", "CANCELLED") or not job["plan"]:
            return "CANNOT_CONTINUE"
        # Without unsent chunks only an unfinished export is left to repeat.
        if not left and (job["error"] == "CHUNK_FAILED_NO_RETRY" or job["result"] and not job["error"]):
            return "NOTHING_TO_CONTINUE"

    def progress(self, job):
        left = self.remaining(job)
        with self.reading() as c:
            again = self._never_left(c, job)
        return {"chunks": self.chunks(job["id"]), "remaining_chunks": left, "can_register_again": bool(again),
                "can_continue": self._refusal(job, left) is None}

    def room(self, limit):
        with self.reading() as c:
            self._room(c, limit)

    def list(self, limit=50, offset=0):
        with self.reading() as c:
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
            fields = ("video_id", "url", "id", "title")
            clauses.append("(" + " OR ".join("instr(lower(ifnull(%s,'')),lower(?))>0" % f for f in fields) + ")")
            args.extend([q]*len(fields))
        if state=="OPEN":
            clauses.append("state IN ("+",".join("?" for _ in ACTIVE+PENDING)+")")
            args.extend(ACTIVE+PENDING)
        elif state:
            clauses.append("state=?")
            args.append(state)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self.reading() as c:
            return [self.row(r) for r in c.execute(
                "SELECT * FROM jobs"+where+" ORDER BY "+allowed[sort]+" LIMIT ? OFFSET ?",
                (*args,limit,offset))]

    def events(self, key, limit=100, offset=0):
        if not 1 <= limit <= 100 or not 0 <= offset <= 100000:
            raise ValueError("INVALID_PAGE")
        with self.reading() as c:
            return [dict(r) for r in c.execute(
                "SELECT id,stage,event_code,created_at FROM job_events WHERE job_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                (key,limit,offset))]

    def event(self, c, key, state, code):
        c.execute("INSERT INTO job_events(job_id,stage,event_code,created_at) VALUES(?,?,?,?)",
                  (key, state, code, now()))

    def _room(self, c, limit):
        count = c.execute("SELECT count(*) FROM jobs WHERE state IN (?,?,?)", PENDING).fetchone()[0]
        if count >= limit:
            raise Conflict("QUEUE_FULL")

    @staticmethod
    def _never_left(c, job):
        """Proof, not an error code: nothing external ran and nothing was made."""
        return (job["state"] in ("BLOCKED", "CANCELLED") and job["external_stage"] == "NONE"
                and job["attempts"] == job["frames"] == 0
                and job["plan"] is job["result"] is job["ytr_job_id"] is None
                and not c.execute("SELECT 1 FROM approvals WHERE job_id=?", (job["id"],)).fetchone()
                and not c.execute("SELECT 1 FROM job_chunks WHERE job_id=?", (job["id"],)).fetchone())

    def _submit(self, kind, source, video, url, title, limit):
        with self.tx() as c:
            old = self.row(c.execute("SELECT * FROM jobs WHERE source_key=?", (source,)).fetchone())
            if old and not self._never_left(c, old):
                return old, True
            self._room(c, limit)
            t = now()
            if old:
                key = old["id"]
                c.execute("UPDATE jobs SET state='QUEUED_PREPARE',error=NULL,updated_at=? WHERE id=?", (t, key))
                self.event(c, key, "QUEUED_PREPARE", "REREGISTERED")
            else:
                key = str(uuid.uuid4())
                c.execute("INSERT INTO jobs(id,video_id,url,state,created_at,updated_at,source_kind,source_key,"
                          "title,external_stage) VALUES(?,?,?,?,?,?,?,?,?,'NONE')",
                          (key, video, url, "QUEUED_PREPARE", t, t, kind, source, title))
                self.event(c, key, "QUEUED_PREPARE", "SUBMITTED")
            return self._job(c, key), False

    def submit(self, video, url, limit):
        return self._submit("YOUTUBE", "youtube:" + video, video, url, None, limit)

    def submit_local(self, digest, title, limit):
        """An uploaded MP4 is identified by its bytes, never by a video ID."""
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("INVALID_DIGEST")
        return self._submit("LOCAL_MP4", "sha256:" + digest, None, None, title, limit)

    def approve(self, key, digest, indices, limit):
        with self.tx() as c:
            job = self._job(c, key)
            if not job:
                raise Conflict("JOB_NOT_FOUND")
            existing = c.execute("SELECT * FROM approvals WHERE job_id=? ORDER BY id LIMIT 1", (key,)).fetchone()
            if existing:
                if (existing["plan_sha256"], json.loads(existing["indices"]), existing["attempt_limit"]) == (digest, indices, limit):
                    return
                raise Conflict("APPROVAL_ALREADY_CONSUMED")
            if (job["state"] != "WAITING_APPROVAL" or job["plan_sha256"] != digest
                    or job["plan"]["indices"] != indices or len(indices) != limit):
                raise Conflict("PLAN_CHANGED")
            self._grant(c, key, digest, indices, limit, "APPROVED")

    def _grant(self, c, key, digest, indices, limit, code):
        c.execute("INSERT INTO approvals(job_id,plan_sha256,indices,attempt_limit,approved_at) VALUES(?,?,?,?,?)",
                  (key, digest, json.dumps(indices), limit, now()))
        c.execute("UPDATE jobs SET state='QUEUED_RUN',error=NULL,updated_at=? WHERE id=?", (now(), key))
        self.event(c, key, "QUEUED_RUN", code)

    def resume(self, key, digest, indices, limit, queue_limit):
        """New owner approval for never-submitted chunks; [] only exports again."""
        with self.tx() as c:
            job = self._job(c, key)
            if not job:
                raise Conflict("JOB_NOT_FOUND")
            used = self._chunks(c, key)
            left = [i for i in (job["plan"] or {}).get("indices", []) if i not in used]
            refusal = self._refusal(job, left)
            if refusal:
                raise Conflict(refusal)
            if job["plan_sha256"] != digest or indices != left or len(indices) != limit:
                raise Conflict("PLAN_CHANGED")
            self._room(c, queue_limit)
            self._grant(c, key, digest, indices, limit, "CONTINUED")

    def release_hold(self, key):
        """The owner checked the interrupted run; the queue may move again."""
        with self.tx() as c:
            if not c.execute("UPDATE jobs SET hold=0,updated_at=? WHERE id=? AND hold=1", (now(), key)).rowcount:
                raise Conflict("HOLD_NOT_ACTIVE")
            self.event(c, key, self._job(c, key)["state"], "OWNER_RELEASED_HOLD")

    def claim(self):
        with self.tx() as c:
            # Unknown prior child/session state blocks all further claims.
            # Only the owner releases it; there is no automatic reclaim.
            if c.execute("SELECT 1 FROM jobs WHERE hold=1 OR state IN (?,?,?,?)", ACTIVE).fetchone():
                return None
            row = c.execute("SELECT * FROM jobs WHERE state IN ('QUEUED_PREPARE','QUEUED_RUN') ORDER BY created_at,id LIMIT 1").fetchone()
            if row is None:
                return None
            state = "PREPARING" if row["state"] == "QUEUED_PREPARE" else "RUNNING_AGY"
            c.execute("UPDATE jobs SET state=?,updated_at=? WHERE id=?", (state, now(), row["id"]))
            self.event(c, row["id"], state, "CLAIMED")
            return {**self._job(c, row["id"]), "approved": self._approved(c, row["id"])}

    def _advance(self, c, key, stage):
        job = self._job(c, key)
        if not job or job["state"] not in ACTIVE:
            raise Conflict("STATE_CHANGED")
        if STAGES.index(stage) > STAGES.index(job["external_stage"]):
            c.execute("UPDATE jobs SET external_stage=?,updated_at=? WHERE id=?", (stage, now(), key))
            self.event(c, key, job["state"], stage)
        return job

    def stage(self, key, stage):
        if stage not in STAGES[2:]:
            raise ValueError("UNKNOWN_STAGE")
        with self.tx() as c:
            self._advance(c, key, stage)

    def reserve(self, key, index):
        """Commit the one allowed submission of a chunk before AGY can start."""
        with self.tx() as c:
            job = self._advance(c, key, "AGY_SUBMITTED")
            if job["state"] != "RUNNING_AGY" or index not in (self._approved(c, key) or ()):
                raise Conflict("CHUNK_NOT_APPROVED")
            if index in self._chunks(c, key):
                raise Conflict("CHUNK_ALREADY_SUBMITTED")
            c.execute("INSERT INTO job_chunks VALUES(?,?,'RESERVED')", (key, index))
            c.execute("UPDATE jobs SET current_chunk=?,updated_at=? WHERE id=?", (index, now(), key))

    def unreserve(self, key, index):
        """Only after the caller proved that no AGY process was started."""
        with self.tx() as c:
            if not c.execute("DELETE FROM job_chunks WHERE job_id=? AND idx=? AND state='RESERVED'",
                             (key, index)).rowcount:
                raise Conflict("CHUNK_NOT_RESERVED")
            self.event(c, key, "RUNNING_AGY", "CHUNK_NOT_STARTED")

    def captured(self, key, index):
        with self.tx() as c:
            self._advance(c, key, "RESULT_CAPTURED")
            if not c.execute("UPDATE job_chunks SET state='CAPTURED' WHERE job_id=? AND idx=? AND state='RESERVED'",
                             (key, index)).rowcount:
                raise Conflict("CHUNK_NOT_RESERVED")

    def reconcile(self):
        with self.tx() as c:
            for row in c.execute("SELECT * FROM jobs WHERE state IN (?,?,?,?)", ACTIVE).fetchall():
                # Packaging without a plan only reuses an earlier export.
                local = row["external_stage"] == "NONE" and (
                    row["state"] == "PREPARING" or row["state"] == "PACKAGING" and not row["plan"])
                state, code = (("BLOCKED", "INTERRUPTED_BEFORE_EXTERNAL") if local
                               else ("REVIEW_REQUIRED", "INTERRUPTED_NO_REPLAY"))
                # Export and packaging start no external child.
                hold = int(not local and row["state"] in ("PREPARING", "RUNNING_AGY"))
                c.execute("UPDATE jobs SET state=?,error=?,hold=?,updated_at=? WHERE id=?",
                          (state, code, hold, now(), row["id"]))
                if local:
                    c.execute("UPDATE jobs SET ytr_job_id=NULL WHERE id=?", (row["id"],))
                self.event(c, row["id"], state, code)

    def cancel(self, key):
        with self.tx() as c:
            changed = c.execute("UPDATE jobs SET state='CANCELLED',updated_at=? WHERE id=? AND state IN (?,?,?)",
                                (now(), key, *PENDING)).rowcount
            if not changed:
                raise Conflict("CANNOT_CANCEL")
            # A cancelled continuation leaves its captured chunks to be packaged.
            if self._chunks(c, key):
                c.execute("UPDATE jobs SET error='RUN_INCOMPLETE_CAN_CONTINUE' WHERE id=?", (key,))
            self.event(c, key, "CANCELLED", "OWNER_CANCELLED")

    def update(self, key, expected, state, **fields):
        allowed = {"ytr_job_id", "plan", "plan_sha256", "result", "error",
                   "current_chunk", "attempts", "frames", "title", "hold"}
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
                c.execute("INSERT OR REPLACE INTO artifacts VALUES(?,?,?,?,?)",
                          (key, a["export_id"], a["manifest_sha256"], a["zip_sha256"], a["size_bytes"]))

    def snapshot(self, job, phase, value):
        with self.tx() as c:
            c.execute("INSERT INTO usage_snapshots(job_id,phase,captured_at,normalized_json) VALUES(?,?,?,?)",
                      (job, phase, value["captured_at"], json.dumps(value)))

    def latest_usage(self):
        with self.reading() as c:
            row = c.execute("SELECT normalized_json FROM usage_snapshots ORDER BY id DESC LIMIT 1").fetchone()
            return json.loads(row[0]) if row else None

def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Upgrade the private Web database in place")
    parser.add_argument("database", type=Path)
    path = parser.parse_args(argv).database
    if not path.is_absolute() or not path.is_file():
        parser.error("existing absolute database path required")
    print(json.dumps(migrate(path)))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
