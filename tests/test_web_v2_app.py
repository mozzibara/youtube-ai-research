"""Web contract for MP4 upload, continuation and hold release. No provider call."""
from collections import namedtuple
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
try:
    from fastapi.testclient import TestClient
    from ytresearch.web.app import create_app
    WEB_AVAILABLE = True
except ImportError:
    WEB_AVAILABLE = False
from ytresearch.web.config import Config
from ytresearch.web.db import Store

MP4 = b"\x00\x00\x00\x18ftypmp42" + b"synthetic media" * 1000
DIGEST = hashlib.sha256(MP4).hexdigest()
Usage = namedtuple("Usage", "total used free")
PLAN = {"job_id": "a" * 64, "indices": [1, 2, 3], "duration_ms": 900000}


@unittest.skipUnless(WEB_AVAILABLE, "optional Web test dependencies not installed")
class Base(unittest.TestCase):
    settings = {}

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        p = Path(temp.name).resolve()
        values = dict(runtime_profile="low_memory_v2", media_retention="export_only", max_attempts=6,
                      max_duration_s=1800, queue_limit=2, gate0_accepted=True, live_enabled=True)
        self.cfg = Config(p, p, p, p, "owner@example.com", "https://ytr.example.ts.net",
                          **{**values, **self.settings})
        for folder in (self.cfg.root, self.cfg.source, self.cfg.archives):
            folder.mkdir()
        self.uploads = self.cfg.source / "uploads"
        self.store = Store(self.cfg.db)
        self.query = Mock()
        live = patch.object(Config, "require_live")
        self.live = live.start()
        self.addCleanup(live.stop)
        disk = patch("shutil.disk_usage", return_value=Usage(100 * 1024**3, 0, 90 * 1024**3))
        self.disk = disk.start()
        self.addCleanup(disk.stop)
        client = TestClient(create_app(self.cfg, self.store, self.query), base_url=self.cfg.origin,
                            client=("127.0.0.1", 50000))
        client.headers.update({"tailscale-user-login": self.cfg.owner, "origin": self.cfg.origin,
                               "x-ytr-action": "1"})
        self.client = client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)

    def upload(self, data=MP4, title="강의 1.mp4", **kw):
        return self.client.post("/api/v1/uploads", params={"title": title}, content=data, **kw)

    def files(self):
        return sorted(p.name for p in self.uploads.iterdir()) if self.uploads.exists() else []

    def refused(self, response, status, code):
        self.assertEqual((response.status_code, response.json()["detail"]["code"]), (status, code))


class UploadTests(Base):
    def test_upload_is_stored_by_digest_and_queued_without_a_video_id(self):
        r = self.upload()
        self.assertEqual(r.status_code, 202)
        self.assertEqual((r.json()["state"], r.json()["reused"], r.json()["agy_execution_authorized"]),
                         ("QUEUED_PREPARE", False, False))
        self.assertEqual(self.files(), [DIGEST + ".mp4"])
        self.assertEqual((self.uploads / (DIGEST + ".mp4")).read_bytes(), MP4)
        row = self.store.get(r.json()["id"])
        self.assertEqual((row["source_kind"], row["source_key"], row["video_id"], row["url"], row["title"]),
                         ("LOCAL_MP4", "sha256:" + DIGEST, None, None, "강의 1.mp4"))
        self.query.assert_not_called()

    def test_same_bytes_reuse_the_same_job(self):
        first = self.upload().json()
        again = self.upload(title="다른 이름.mp4")
        self.assertEqual((again.status_code, again.json()["id"], again.json()["reused"]), (200, first["id"], True))
        self.assertEqual(self.files(), [DIGEST + ".mp4"])

    def test_finished_job_does_not_keep_a_second_copy(self):
        key = self.upload().json()["id"]
        self.store.claim()
        export = {"export_id": "e", "manifest_sha256": "m", "zip_sha256": "z", "size_bytes": 1}
        self.store.update(key, "PREPARING", "REVIEW_REQUIRED", result={"export": export})
        (self.uploads / (DIGEST + ".mp4")).unlink()
        self.assertEqual(self.upload().json()["id"], key)
        self.assertEqual(self.files(), [])

    def test_damaged_stored_file_is_replaced_by_the_verified_upload(self):
        self.uploads.mkdir()
        (self.uploads / (DIGEST + ".mp4")).write_bytes(b"damaged")
        self.assertEqual(self.upload().status_code, 202)
        self.assertEqual((self.uploads / (DIGEST + ".mp4")).read_bytes(), MP4)

    def test_not_an_mp4_leaves_nothing(self):
        for data in (b"", b"\x00\x00", b"RIFF0000WEBPVP8 " * 10):
            with self.subTest(size=len(data)):
                self.refused(self.upload(data), 415, "MP4_REQUIRED")
        self.assertEqual((self.files(), self.store.list()), ([], []))

    def test_limit_is_enforced_on_declared_and_on_streamed_size(self):
        with patch.object(Config, "source_max_bytes", 1000):
            self.refused(self.upload(), 413, "UPLOAD_TOO_LARGE")
            self.refused(self.upload(iter([MP4[:900], MP4[900:]])), 413, "UPLOAD_TOO_LARGE")
        self.assertEqual((self.files(), self.store.list()), ([], []))

    def test_low_disk_and_full_queue_refuse_before_storing(self):
        self.disk.return_value = Usage(100 * 1024**3, 0, 20 * 1024**3)
        self.refused(self.upload(), 507, "DISK_SPACE_BLOCKED")
        self.disk.return_value = Usage(100 * 1024**3, 0, 90 * 1024**3)
        self.store.submit("Tst00000001", "u1", 2)
        self.store.submit("Tst00000002", "u2", 2)
        self.refused(self.upload(), 429, "QUEUE_FULL")
        self.assertEqual(self.files(), [])

    def test_queue_filled_during_upload_removes_the_new_file(self):
        with patch.object(Store, "room"):
            self.store.submit("Tst00000001", "u1", 2)
            self.store.submit("Tst00000002", "u2", 2)
            self.refused(self.upload(), 429, "QUEUE_FULL")
        self.assertEqual(self.files(), [])

    def test_mutation_headers_are_required(self):
        self.refused(self.upload(headers={"x-ytr-action": "0"}), 403, "CSRF_REJECTED")
        self.assertEqual(self.files(), [])

    def test_title_is_bounded_plain_text(self):
        key = self.upload(title="a\x00\n" + "b" * 500).json()["id"]
        title = self.store.get(key)["title"]
        self.assertTrue(title.isprintable())
        self.assertLessEqual(len(title), 300)


class AcceptanceUploadTests(Base):
    settings = {"acceptance_video_id": "Tst00000001"}

    def test_acceptance_accepts_only_its_video(self):
        self.refused(self.upload(), 409, "ACCEPTANCE_VIDEO_ONLY")

    def test_acceptance_runs_only_its_video(self):
        for number, code in ((1, 200), (2, 409)):
            key = self.store.submit("Tst0000000%d" % number, "u", 9)[0]["id"]
            self.store.claim()
            self.store.update(key, "PREPARING", "WAITING_APPROVAL", plan=PLAN, plan_sha256="b" * 64)
            body = {"plan_sha256": "b" * 64, "chunk_indices": [1, 2, 3], "max_new_attempts": 3,
                    "confirm_agy_execution": True}
            for step in ("approve", "continue"):
                r = self.client.post("/api/v1/jobs/" + key + "/" + step, json=body)
                if code == 409:
                    self.refused(r, 409, "ACCEPTANCE_VIDEO_ONLY")
                elif step == "approve":
                    self.assertEqual(r.status_code, 200)
            self.store.cancel(key)


class OldProfileUploadTests(Base):
    settings = {"runtime_profile": "low_memory_v1", "max_attempts": 1, "max_duration_s": 300, "queue_limit": 1}

    def test_old_profile_has_no_upload(self):
        self.refused(self.upload(), 409, "UPLOAD_NOT_SUPPORTED")
        self.assertIsNone(self.client.get("/api/v1/health").json()["limits"]["upload_limit_bytes"])


class ContinueTests(Base):
    def stopped(self, error="QUOTA_STOPPED_NO_RETRY", **fields):
        key = self.store.submit("Tst00000001", "u", 2)[0]["id"]
        self.store.claim()
        self.store.update(key, "PREPARING", "WAITING_APPROVAL", plan=PLAN, plan_sha256="b" * 64)
        self.store.approve(key, "b" * 64, [1, 2, 3], 3)
        self.store.claim()
        self.store.reserve(key, 1)
        self.store.captured(key, 1)
        self.store.update(key, "RUNNING_AGY", "REVIEW_REQUIRED", error=error, attempts=1, frames=1, **fields)
        return key

    def resume(self, key, indices=(2, 3), **kw):
        body = {"plan_sha256": "b" * 64, "chunk_indices": list(indices), "max_new_attempts": len(indices),
                "confirm_agy_execution": True, **kw}
        return self.client.post("/api/v1/jobs/" + key + "/continue", json=body)

    def test_status_offers_only_unsent_chunks(self):
        key = self.stopped()
        body = self.client.get("/api/v1/jobs/" + key).json()
        self.assertEqual((body["can_continue"], body["remaining_chunks"], body["chunks"]),
                         (True, [2, 3], {"1": "CAPTURED"}))

    def test_continue_needs_consent_live_and_exact_remaining_chunks(self):
        key = self.stopped()
        self.refused(self.resume(key, confirm_agy_execution=False), 400, "AGY_CONSENT_REQUIRED")
        self.refused(self.resume(key, (1, 2, 3)), 409, "PLAN_CHANGED")
        self.live.side_effect = ValueError("off")
        self.refused(self.resume(key), 503, "GATE0_OR_OPERATION_DISABLED")
        self.live.side_effect = None
        self.assertEqual(self.resume(key).json(), {"id": key, "state": "QUEUED_RUN"})
        self.assertEqual(self.store.claim()["approved"], [2, 3])

    def test_export_only_continuation(self):
        key = self.stopped("EXPORT_FAILED")
        for i in (2, 3):
            with self.store.tx() as c:
                c.execute("INSERT INTO job_chunks(job_id,idx,state) VALUES(?,?,'CAPTURED')", (key, i))
        self.assertEqual(self.client.get("/api/v1/jobs/" + key).json()["remaining_chunks"], [])
        self.assertEqual(self.resume(key, ()).status_code, 200)

    def test_finished_job_offers_no_continuation(self):
        key = self.stopped("CHUNK_FAILED_NO_RETRY")
        for i in (2, 3):
            with self.store.tx() as c:
                c.execute("INSERT INTO job_chunks(job_id,idx,state) VALUES(?,?,'RESERVED')", (key, i))
        self.assertFalse(self.client.get("/api/v1/jobs/" + key).json()["can_continue"])
        self.refused(self.resume(key, ()), 409, "NOTHING_TO_CONTINUE")

    def test_hold_blocks_continuation_until_the_owner_releases_it(self):
        key = self.stopped("CHUNK_RESULT_UNCERTAIN", hold=1)
        url = "/api/v1/jobs/" + key + "/release-hold"
        self.assertFalse(self.client.get("/api/v1/jobs/" + key).json()["can_continue"])
        self.refused(self.resume(key), 409, "HOLD_ACTIVE")
        self.refused(self.client.post(url, json={"confirm_no_running_process": False}), 400,
                     "HOLD_CONFIRMATION_REQUIRED")
        self.assertEqual(self.client.post(url, json={"confirm_no_running_process": True}).status_code, 200)
        self.refused(self.client.post(url, json={"confirm_no_running_process": True}), 409, "HOLD_NOT_ACTIVE")
        self.assertTrue(self.client.get("/api/v1/jobs/" + key).json()["can_continue"])

    def test_unknown_job(self):
        self.refused(self.resume("missing"), 404, "JOB_NOT_FOUND")
        self.refused(self.client.post("/api/v1/jobs/missing/release-hold",
                                      json={"confirm_no_running_process": True}), 404, "JOB_NOT_FOUND")


class PageTests(Base):
    settings = {"source_limit_mib": 1500}

    def test_dashboard_shows_the_configured_limit_and_the_upload_form(self):
        page = self.client.get("/").text
        self.assertIn("원본 최대 1500MiB", page)
        self.assertIn('id="upload"', page)

    def test_detail_page_has_continue_and_hold_controls(self):
        key = self.upload().json()["id"]
        page = self.client.get("/jobs/" + key).text
        for name in ("continue", "continue-consent", "resume", "hold", "hold-consent", "release-hold"):
            self.assertIn('id="%s"' % name, page)

    def test_status_says_when_the_same_video_may_be_registered_again(self):
        key = self.upload().json()["id"]
        status = lambda: self.client.get("/api/v1/jobs/" + key).json()["can_register_again"]
        self.assertFalse(status())
        self.store.claim()
        self.store.update(key, "PREPARING", "BLOCKED", error="DISK_SPACE_BLOCKED")
        self.assertTrue(status())
        self.assertEqual(self.upload().json(), {"id": key, "state": "QUEUED_PREPARE", "reused": False,
                                               "agy_execution_authorized": False})


class OldProfilePageTests(OldProfileUploadTests):
    def test_old_profile_page_has_no_upload_form(self):
        page = self.client.get("/").text
        self.assertIn("원본 최대 512MiB", page)
        self.assertNotIn('id="upload"', page)


class ErrorTextTests(unittest.TestCase):
    def test_every_owner_visible_code_has_a_korean_message(self):
        web = Path(__file__).resolve().parents[1] / "ytresearch/web"
        script = (web / "static/app.js").read_text(encoding="utf-8")
        labels = next(x for x in script.splitlines() if x.startswith("const errorNames="))
        codes = {"INTERRUPTED_BEFORE_EXTERNAL", "INTERRUPTED_NO_REPLAY", "CHUNK_RESULT_UNCERTAIN",
                 "CHUNK_FAILED_NO_RETRY", "RUN_INCOMPLETE_CAN_CONTINUE", "EXPORT_FAILED",
                 "QUOTA_STOPPED_NO_RETRY", "OPERATION_STOPPED_NO_RETRY", "HOLD_ACTIVE", "HOLD_NOT_ACTIVE",
                 "HOLD_CONFIRMATION_REQUIRED", "CANNOT_CONTINUE", "NOTHING_TO_CONTINUE", "MP4_REQUIRED",
                 "UPLOAD_TOO_LARGE", "UPLOAD_IN_PROGRESS", "UPLOAD_NOT_SUPPORTED", "JOB_NOT_FOUND",
                 "STATE_CHANGED"}
        self.assertEqual([c for c in sorted(codes) if c + ':"' not in labels], [])


class LimitTests(Base):
    settings = {"source_limit_mib": 1500}

    def test_limits_report_the_configured_source_size(self):
        limits = self.client.get("/api/v1/health").json()["limits"]
        self.assertEqual((limits["source_limit_bytes"], limits["upload_limit_bytes"]), (1500 * 1024**2,) * 2)


if __name__ == "__main__":
    unittest.main()
