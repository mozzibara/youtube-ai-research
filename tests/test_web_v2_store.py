"""Schema 2 queue: migration, external stages, re-registration, continuation."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from ytresearch.web import config as c
from ytresearch.web import db
from ytresearch.web.db import Conflict, Store

V1 = """
CREATE TABLE jobs(
 id TEXT PRIMARY KEY, video_id TEXT NOT NULL UNIQUE, url TEXT NOT NULL,
 state TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 ytr_job_id TEXT, plan TEXT, plan_sha256 TEXT, result TEXT, error TEXT,
 current_chunk INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
 frames INTEGER NOT NULL DEFAULT 0);
CREATE TABLE approvals(
 job_id TEXT PRIMARY KEY REFERENCES jobs(id), plan_sha256 TEXT NOT NULL,
 indices TEXT NOT NULL, attempt_limit INTEGER NOT NULL, approved_at TEXT NOT NULL);
CREATE TABLE usage_snapshots(
 id INTEGER PRIMARY KEY, job_id TEXT REFERENCES jobs(id), phase TEXT NOT NULL,
 captured_at TEXT NOT NULL, normalized_json TEXT NOT NULL);
CREATE TABLE job_events(
 id INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id),
 stage TEXT NOT NULL, event_code TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE artifacts(
 job_id TEXT PRIMARY KEY REFERENCES jobs(id), export_id TEXT NOT NULL,
 manifest_sha256 TEXT NOT NULL, zip_sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL);
"""
T = "2026-01-01T00:00:00+00:00"
PLAN = {"indices": [1, 2, 3], "duration_ms": 900000}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        self.path = self.dir / "web.sqlite3"

    def v1(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executescript(V1)
            rows = [("a", "Tst00000001", "REVIEW_REQUIRED", None, 1, 1, "K1"),
                    ("b", "Tst00000002", "REVIEW_REQUIRED", "INTERRUPTED_NO_REPLAY", 0, 0, None),
                    ("c", "Tst00000003", "REVIEW_REQUIRED", "OPERATION_STOPPED_NO_RETRY", 0, 0, "K3"),
                    ("d", "Tst00000004", "REVIEW_REQUIRED", "OPERATION_STOPPED_NO_RETRY", 1, 1, "K4"),
                    ("e", "Tst00000005", "BLOCKED", "DISK_SPACE_BLOCKED", 0, 0, None)]
            for i, v, s, e, a, f, y in rows:
                conn.execute("INSERT INTO jobs(id,video_id,url,state,created_at,updated_at,ytr_job_id,error,"
                             "attempts,frames) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (i, v, "https://youtu.be/"+v, s, T, T, y, e, a, f))
            conn.execute("UPDATE jobs SET result=? WHERE id='a'", (json.dumps({"export": {"export_id": "x"}}),))
            conn.execute("INSERT INTO approvals VALUES('a','p','[1]',1,?)", (T,))
            conn.execute("INSERT INTO artifacts VALUES('a','x','m','z',7)")
            conn.execute("INSERT INTO job_events VALUES(9,'a','REVIEW_REQUIRED','STATE_UPDATED',?)", (T,))
            conn.execute("INSERT INTO usage_snapshots VALUES(4,'a','BEFORE',?,'{}')", (T,))
            conn.commit()

    def dump(self, path, sql):
        with closing(sqlite3.connect(path)) as conn:
            return conn.execute(sql).fetchall()


class MigrationTests(Base):
    def test_v1_rows_survive_and_backup_is_the_untouched_original(self):
        self.v1()
        before = self.dump(self.path, "SELECT * FROM jobs ORDER BY id")
        report = db.migrate(self.path)
        self.assertEqual((report["from"], report["to"], report["jobs"]), (1, 2, 5))
        backup = Path(report["backup"])
        self.assertEqual(backup.parent, self.dir)
        self.assertEqual(self.dump(backup, "SELECT * FROM jobs ORDER BY id"), before)
        self.assertEqual(self.dump(backup, "PRAGMA user_version"), [(0,)])
        cols = ("id,video_id,url,state,created_at,updated_at,ytr_job_id,plan,plan_sha256,result,"
                "error,current_chunk,attempts,frames")
        self.assertEqual(self.dump(self.path, "SELECT "+cols+" FROM jobs ORDER BY id"), before)
        self.assertEqual(self.dump(self.path, "PRAGMA user_version"), [(2,)])
        self.assertEqual(self.dump(self.path, "PRAGMA foreign_key_check"), [])
        self.assertEqual(self.dump(self.path, "PRAGMA integrity_check"), [("ok",)])
        self.assertEqual(self.dump(self.path, "SELECT id,job_id FROM job_events"), [(9, "a")])
        self.assertEqual(self.dump(self.path, "SELECT id,job_id FROM usage_snapshots"), [(4, "a")])
        self.assertEqual(self.dump(self.path, "SELECT job_id,export_id,size_bytes FROM artifacts"), [("a", "x", 7)])
        self.assertEqual(self.dump(self.path, "SELECT job_id,indices FROM approvals"), [("a", "[1]")])
        # v1 had no per-chunk record, so an approved chunk is never submitted again.
        self.assertEqual(self.dump(self.path, "SELECT job_id,idx,state FROM job_chunks"), [("a", 1, "CAPTURED")])

    def test_v1_partial_result_keeps_its_unsent_chunks(self):
        # v1 counted an attempt before dispatch, so later chunks never left.
        self.v1()
        with closing(sqlite3.connect(self.path)) as conn:
            result = {"export": {"export_id": "x"}, "usage": {"program_prompt_frames_written": 1}}
            conn.execute("UPDATE jobs SET plan=?,plan_sha256='p',result=?,error='QUOTA_STOPPED_NO_RETRY' WHERE id='a'",
                         (json.dumps(PLAN), json.dumps(result)))
            conn.execute("UPDATE approvals SET indices='[1, 2, 3]',attempt_limit=3")
            # Without a result every approved chunk stays used.
            conn.execute("INSERT INTO approvals VALUES('d','p','[1, 2]',2,?)", (T,))
            conn.commit()
        store = Store(self.path)
        self.assertEqual(store.chunks("a"), {1: "CAPTURED"})
        self.assertEqual(store.chunks("d"), {1: "RESERVED", 2: "RESERVED"})
        self.assertEqual(store.remaining(store.get("a")), [2, 3])
        with self.assertRaisesRegex(Conflict, "PLAN_CHANGED"):
            store.resume("a", "p", [], 0, 10)

    def test_old_rows_keep_unknown_stage_and_the_same_queue_hold(self):
        self.v1()
        store = Store(self.path)
        self.assertEqual({r["id"]: r["hold"] for r in store.list()}, {"a": 0, "b": 1, "c": 0, "d": 1, "e": 0})
        self.assertEqual({r["external_stage"] for r in store.list()}, {"UNKNOWN"})
        self.assertEqual({r["source_kind"] for r in store.list()}, {"YOUTUBE"})
        # An old local-looking failure has no proof about its metadata request.
        row, reused = store.submit("Tst00000005", "https://youtu.be/Tst00000005", 10)
        self.assertEqual((row["state"], reused), ("BLOCKED", True))

    def test_second_migration_changes_nothing(self):
        self.v1()
        db.migrate(self.path)
        raw = self.path.read_bytes()
        self.assertEqual(db.migrate(self.path), {"from": 2, "to": 2, "backup": None, "jobs": 5})
        self.assertEqual(self.path.read_bytes(), raw)
        self.assertEqual(len(list(self.dir.glob("*.bak"))), 1)

    def test_failure_rolls_back_to_v1(self):
        self.v1()
        before = self.dump(self.path, "SELECT * FROM jobs ORDER BY id")
        with patch.object(db, "SCHEMA", db.SCHEMA + ("CREATE TABLE broken(",)):
            with self.assertRaises(sqlite3.Error):
                db.migrate(self.path)
        self.assertEqual(self.dump(self.path, "PRAGMA user_version"), [(0,)])
        self.assertEqual(self.dump(self.path, "SELECT * FROM jobs ORDER BY id"), before)

    def test_unknown_newer_schema_is_refused(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("PRAGMA user_version=3")
        with self.assertRaisesRegex(ValueError, "UNKNOWN_DB_VERSION"):
            Store(self.path)

    def test_command_line_prints_one_json_line(self):
        self.v1()
        cp = subprocess.run([sys.executable, "-B", "-m", "ytresearch.web.db", str(self.path)],
                            capture_output=True, text=True, check=True,
                            cwd=Path(__file__).resolve().parents[1])
        lines = cp.stdout.splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual({k: json.loads(lines[0])[k] for k in ("from", "to", "jobs")},
                         {"from": 1, "to": 2, "jobs": 5})

    def test_command_line_never_creates_a_missing_database(self):
        cp = subprocess.run([sys.executable, "-B", "-m", "ytresearch.web.db", str(self.path)],
                            capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
        self.assertNotEqual(cp.returncode, 0)
        self.assertFalse(self.path.exists())


class QueueTests(Base):
    def setUp(self):
        super().setUp()
        self.store = Store(self.path)

    def submit(self, n=1, limit=10):
        v = "Tst%08d" % n
        return self.store.submit(v, "https://youtu.be/"+v, limit)

    def planned(self, n=1):
        key = self.submit(n)[0]["id"]
        self.store.claim()
        self.store.stage(key, "DOWNLOAD_REQUESTED")
        self.store.update(key, "PREPARING", "WAITING_APPROVAL", plan=PLAN, plan_sha256="p", ytr_job_id="K")
        return key

    def running(self):
        key = self.planned()
        self.store.approve(key, "p", [1, 2, 3], 3)
        self.assertEqual(self.store.claim()["approved"], [1, 2, 3])
        return key

    def test_new_job_has_no_external_stage(self):
        row, reused = self.submit()
        self.assertEqual((row["external_stage"], row["hold"], row["source_kind"], row["source_key"], reused),
                         ("NONE", 0, "YOUTUBE", "youtube:Tst00000001", False))

    def test_stage_never_moves_backwards(self):
        key = self.submit()[0]["id"]
        self.store.claim()
        self.store.stage(key, "DOWNLOAD_REQUESTED")
        self.store.stage(key, "METADATA_REQUESTED")
        self.assertEqual(self.store.get(key)["external_stage"], "DOWNLOAD_REQUESTED")
        with self.assertRaises(ValueError):
            self.store.stage(key, "NONSENSE")

    def test_stage_requires_an_active_claim(self):
        key = self.submit()[0]["id"]
        with self.assertRaises(Conflict):
            self.store.stage(key, "METADATA_REQUESTED")

    def test_purely_local_failure_is_registered_again_in_place(self):
        key = self.submit()[0]["id"]
        self.store.claim()
        self.store.update(key, "PREPARING", "BLOCKED", error="DISK_SPACE_BLOCKED")
        row, reused = self.submit()
        self.assertEqual((row["id"], row["state"], row["error"], reused), (key, "QUEUED_PREPARE", None, False))
        self.assertIn("REREGISTERED", [e["event_code"] for e in self.store.events(key)])

    def test_same_code_after_metadata_request_is_not_registered_again(self):
        key = self.submit()[0]["id"]
        self.store.claim()
        self.store.stage(key, "METADATA_REQUESTED")
        self.store.update(key, "PREPARING", "BLOCKED", error="DISK_SPACE_BLOCKED")
        row, reused = self.submit()
        self.assertEqual((row["state"], reused), ("BLOCKED", True))

    def test_any_execution_evidence_prevents_registration(self):
        for n, field in enumerate(({"attempts": 1}, {"frames": 1}, {"plan": PLAN}, {"ytr_job_id": "K"}), 1):
            with self.subTest(field=field):
                key = self.submit(n)[0]["id"]
                self.store.claim()
                self.store.update(key, "PREPARING", "BLOCKED", error="PRECHECK_FAILED", **field)
                self.assertEqual(self.submit(n)[0]["state"], "BLOCKED")

    def test_registration_respects_queue_limit(self):
        key = self.submit(1)[0]["id"]
        self.store.claim()
        self.store.update(key, "PREPARING", "BLOCKED", error="DISK_SPACE_BLOCKED")
        self.submit(2)
        with self.assertRaisesRegex(Conflict, "QUEUE_FULL"):
            self.submit(1, limit=1)
        self.assertEqual(self.store.get(key)["state"], "BLOCKED")

    def test_cancel_before_any_claim_can_be_registered_again(self):
        key = self.submit()[0]["id"]
        self.store.cancel(key)
        self.assertEqual(self.submit()[0]["state"], "QUEUED_PREPARE")
        self.store.cancel(key)
        planned = self.planned(2)
        self.store.cancel(planned)
        self.assertEqual(self.submit(2)[0]["state"], "CANCELLED")

    def test_local_file_identity_is_its_digest(self):
        row, reused = self.store.submit_local("a"*64, "강의.mp4", 10)
        self.assertEqual((row["source_kind"], row["source_key"], row["video_id"], row["url"], row["title"], reused),
                         ("LOCAL_MP4", "sha256:"+"a"*64, None, None, "강의.mp4", False))
        again, reused = self.store.submit_local("a"*64, "다른 이름.mp4", 10)
        self.assertEqual((again["id"], again["title"], reused), (row["id"], "강의.mp4", True))
        self.assertEqual([r["id"] for r in self.store.search(q="강의")], [row["id"]])
        with self.assertRaises(ValueError):
            self.store.submit_local("A"*64, "x.mp4", 10)

    def test_chunk_is_reserved_once(self):
        key = self.running()
        self.store.reserve(key, 1)
        row = self.store.get(key)
        self.assertEqual((row["external_stage"], row["current_chunk"]), ("AGY_SUBMITTED", 1))
        with self.assertRaisesRegex(Conflict, "CHUNK_ALREADY_SUBMITTED"):
            self.store.reserve(key, 1)
        with self.assertRaisesRegex(Conflict, "CHUNK_NOT_APPROVED"):
            self.store.reserve(key, 4)
        self.store.captured(key, 1)
        self.assertEqual(self.store.chunks(key), {1: "CAPTURED"})
        self.assertEqual(self.store.get(key)["external_stage"], "RESULT_CAPTURED")

    def test_reservation_without_child_can_be_returned(self):
        key = self.running()
        self.store.reserve(key, 1)
        self.store.unreserve(key, 1)
        self.assertEqual(self.store.chunks(key), {})
        self.store.reserve(key, 2)
        self.store.captured(key, 2)
        with self.assertRaises(Conflict):
            self.store.unreserve(key, 2)

    def stopped(self):
        key = self.running()
        self.store.reserve(key, 1)
        self.store.captured(key, 1)
        self.store.reserve(key, 2)
        self.store.update(key, "RUNNING_AGY", "REVIEW_REQUIRED", error="CHUNK_FAILED_NO_RETRY")
        return key

    def test_continuation_covers_only_never_submitted_chunks(self):
        key = self.stopped()
        self.assertEqual(self.store.remaining(self.store.get(key)), [3])
        with self.assertRaisesRegex(Conflict, "PLAN_CHANGED"):
            self.store.resume(key, "p", [2, 3], 2, 10)
        with self.assertRaisesRegex(Conflict, "PLAN_CHANGED"):
            self.store.resume(key, "other", [3], 1, 10)
        self.store.resume(key, "p", [3], 1, 10)
        row = self.store.claim()
        self.assertEqual((row["state"], row["approved"], row["error"]), ("RUNNING_AGY", [3], None))
        with self.assertRaisesRegex(Conflict, "CHUNK_NOT_APPROVED"):
            self.store.reserve(key, 1)
        self.store.reserve(key, 3)

    def test_continuation_waits_for_hold_release(self):
        key = self.stopped()
        self.store.update(key, "REVIEW_REQUIRED", "REVIEW_REQUIRED", hold=1)
        other = self.submit(2)[0]["id"]
        self.assertIsNone(self.store.claim())
        with self.assertRaisesRegex(Conflict, "HOLD_ACTIVE"):
            self.store.resume(key, "p", [3], 1, 10)
        self.store.release_hold(key)
        with self.assertRaisesRegex(Conflict, "HOLD_NOT_ACTIVE"):
            self.store.release_hold(key)
        self.store.cancel(other)
        self.store.resume(key, "p", [3], 1, 10)
        self.assertEqual(self.store.claim()["id"], key)

    def test_export_only_continuation_needs_captured_chunks(self):
        key = self.running()
        for i in (1, 2, 3):
            self.store.reserve(key, i)
        self.store.captured(key, 1)
        self.store.update(key, "RUNNING_AGY", "REVIEW_REQUIRED", error="EXPORT_FAILED")
        self.store.resume(key, "p", [], 0, 10)
        self.assertEqual(self.store.claim()["approved"], [])
        self.store = Store(self.dir/"other.sqlite3")
        key = self.running()
        for i in (1, 2, 3):
            self.store.reserve(key, i)
        self.store.update(key, "RUNNING_AGY", "REVIEW_REQUIRED", error="CHUNK_FAILED_NO_RETRY")
        with self.assertRaisesRegex(Conflict, "NOTHING_TO_CONTINUE"):
            self.store.resume(key, "p", [], 0, 10)

    def test_interrupt_before_external_work_is_local_and_free(self):
        key = self.submit(1)[0]["id"]
        self.store.claim()
        Store(self.path).reconcile()
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["hold"]), ("BLOCKED", "INTERRUPTED_BEFORE_EXTERNAL", 0))
        self.assertEqual(self.submit(1)[0]["state"], "QUEUED_PREPARE")

    def test_interrupt_while_packaging_a_reused_export_is_local(self):
        key = self.submit(1)[0]["id"]
        self.store.claim()
        self.store.update(key, "PREPARING", "PACKAGING", ytr_job_id="K")
        self.store.reconcile()
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["hold"]), ("BLOCKED", "INTERRUPTED_BEFORE_EXTERNAL", 0))
        self.assertEqual(self.submit(1)[0]["state"], "QUEUED_PREPARE")

    def test_interrupt_after_external_work_holds_the_queue(self):
        key = self.running()
        self.store.reserve(key, 1)
        self.store.reconcile()
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["hold"]), ("REVIEW_REQUIRED", "INTERRUPTED_NO_REPLAY", 1))
        self.submit(2)
        self.assertIsNone(self.store.claim())

    def test_two_exports_of_one_job_are_both_kept(self):
        key = self.stopped()

        def result(name):
            return {"export": {"export_id": name, "manifest_sha256": "m", "zip_sha256": "z", "size_bytes": 1}}
        self.store.update(key, "REVIEW_REQUIRED", "REVIEW_REQUIRED", result=result("one"))
        self.store.update(key, "REVIEW_REQUIRED", "REVIEW_REQUIRED", result=result("two"))
        self.assertEqual(self.dump(self.path, "SELECT export_id FROM artifacts ORDER BY export_id"),
                         [("one",), ("two",)])


class ConfigV2Tests(Base):
    def load(self, **over):
        for n in ("data", "data/local", "data/source", "data/archives", "engine"):
            (self.dir/n).mkdir(exist_ok=True)
        agy = self.dir/("agy.exe" if sys.platform == "win32" else "agy")
        agy.write_bytes(b"")
        raw = dict(data=str(self.dir/"data"), engine=str(self.dir/"engine"), python=sys.executable, agy=str(agy),
                   owner="owner", origin="https://ytr.example.com", access_mode="public_domain",
                   runtime_profile="low_memory_v2", media_retention="export_only",
                   engine_pin="1"*40, engine_tree="2"*40)
        raw.update(over)
        path = self.dir/"web.toml"
        path.write_text("".join("%s = %s\n" % (k, json.dumps(v)) for k, v in raw.items()), encoding="utf-8")
        with patch.object(c.sys, "platform", "linux"):
            return c.load(path)

    def test_v2_allows_long_multi_chunk_bounds(self):
        cfg = self.load(max_duration_s=1800, max_attempts=6, queue_limit=10)
        self.assertTrue(cfg.low_memory)
        self.assertEqual((cfg.execution_pin, cfg.source_max_bytes), ("1"*40, 1024*1024**2))
        self.assertEqual(self.load(source_limit_mib=2048).source_max_bytes, 2*1024**3)

    def test_v1_bounds_are_unchanged(self):
        v1 = dict(runtime_profile="low_memory_v1", max_duration_s=300, max_attempts=1, queue_limit=1)
        self.assertEqual(self.load(**v1).source_max_bytes, 512*1024**2)
        for over in ({"max_duration_s": 301}, {"max_attempts": 2}, {"queue_limit": 2}, {"source_limit_mib": 1024}):
            with self.subTest(over=over), self.assertRaises(ValueError):
                self.load(**{**v1, **over})

    def test_v2_rejects_unbounded_values(self):
        for over in ({"max_duration_s": 1801}, {"max_attempts": 7}, {"queue_limit": 11}, {"source_limit_mib": 2049},
                     {"source_limit_mib": 0}, {"source_limit_mib": True}, {"media_retention": "retain"},
                     {"engine_pin": ""}, {"engine_pin": c.PIN}, {"access_mode": "tailscale"}):
            with self.subTest(over=over), self.assertRaises(ValueError):
                self.load(**over)

    def test_v2_acceptance_bound_follows_chunk_count(self):
        cfg = self.load(acceptance_video_id="Tst00000001", max_attempts=2, max_duration_s=600)
        self.assertEqual(cfg.max_attempts, 2)
        with self.assertRaisesRegex(ValueError, "INVALID_ACCEPTANCE_BOUND"):
            self.load(acceptance_video_id="Tst00000001", max_attempts=2, max_duration_s=601)


if __name__ == "__main__":
    unittest.main()
