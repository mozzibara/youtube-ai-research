"""Multi-chunk execution, local MP4 preparation and external-stage records."""
from dataclasses import replace
import json
from pathlib import Path
import re
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from ytresearch import av_acquire as a, av_product, research_batch as b
from ytresearch.web import engine as engine_module, usage
from ytresearch.web.config import Config
from ytresearch.web.db import Store
from ytresearch.web.engine import Engine
from ytresearch.web.worker import Worker

VID = "Tst00000001"
URL = "https://www.youtube.com/watch?v=" + VID
KEY = "a" * 64
DIGEST = "d" * 64
EXPORT = {"export_id": "b" * 20, "manifest_sha256": "c" * 64, "zip_sha256": "d" * 64, "size_bytes": 123}
FREE = 100 * 1024**3
# A host may pass ytr-vps-admin.py --measure in this many seconds. The product
# must not stop the same work earlier, least of all after a download.
MEASURED = int(re.search(r"RuntimeMaxSec=(\d+)", (Path(__file__).parents[1] / "scripts/ytr-vps-admin.py")
                         .read_text(encoding="utf-8"))[1])


class Base(unittest.TestCase):
    profile = "standard"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.cfg = Config(self.root, self.root, self.root, self.root, "owner", "https://ytr.example.com",
                          live_enabled=True, gate0_accepted=True, paid_credits_off_verified=True,
                          exclusive_account_verified=True, quota_group="Gemini Models",
                          runtime_profile=self.profile,
                          media_retention="retain" if self.profile == "standard" else "export_only")
        for path in (self.cfg.root, self.cfg.source, self.cfg.archives):
            path.mkdir()
        self.store = Store(self.cfg.db)


class WorkerRunTests(Base):
    def setUp(self):
        super().setUp()
        self.engine = Mock()
        self.engine.export.return_value = self.root
        self.remaining = .5
        self.queries = 0
        self.worker = Worker(self.cfg, self.store, self.engine, query=self.query)
        package = patch("ytresearch.web.worker.archive.package", return_value=EXPORT)
        package.start()
        self.addCleanup(package.stop)

    def query(self, cfg):
        self.queries += 1
        return {"captured_at": usage.now(), "buckets": [
            {"group": "Gemini Models", "window": w, "remaining_fraction": self.remaining,
             "reset_time": "2099-01-01T00:00:00Z"} for w in ("5h", "weekly")]}

    def approved(self, count, video=VID):
        self.plan = {"job_id": KEY, "indices": list(range(1, count + 1))}
        self.digest = b.digest(b.json_bytes(self.plan))
        key = self.store.submit(video, "synthetic", 10)[0]["id"]
        self.store.claim()
        self.store.update(key, "PREPARING", "WAITING_APPROVAL", plan=self.plan,
                          plan_sha256=self.digest, ytr_job_id=KEY)
        self.store.approve(key, self.digest, self.plan["indices"], count)
        return key

    def ran(self):
        return [call.args[1] for call in self.engine.run.call_args_list]

    def test_failed_chunk_stops_but_captured_chunks_are_exported(self):
        key = self.approved(3)
        self.engine.run.side_effect = [1, ValueError("synthetic provider text")]
        self.engine.outcome.return_value = "FAILED"
        self.assertTrue(self.worker.once())
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["hold"], row["attempts"], row["frames"]),
                         ("REVIEW_REQUIRED", "CHUNK_FAILED_NO_RETRY", 0, 2, 1))
        self.assertEqual(self.store.chunks(key), {1: "CAPTURED", 2: "RESERVED"})
        self.assertEqual(self.ran(), [1, 2])
        self.engine.export.assert_called_once_with(KEY, [1], [2])
        self.assertEqual(self.store.remaining(row), [3])
        self.assertEqual(row["result"]["export"], EXPORT)

    def test_continuation_never_resubmits_failed_or_captured_chunks(self):
        key = self.approved(3)
        self.engine.run.side_effect = [1, ValueError("synthetic")]
        self.engine.outcome.return_value = "FAILED"
        self.worker.once()
        self.store.resume(key, self.digest, [3], 1, 10)
        self.engine.run.side_effect = [1]
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual(self.ran(), [1, 2, 3])
        # The result stays marked: chunk 2 is missing from it for good.
        self.assertEqual((row["attempts"], row["frames"], row["error"]), (3, 2, "CHUNK_FAILED_NO_RETRY"))
        self.assertEqual(self.engine.export.call_args.args, (KEY, [1, 3], [2]))

    def test_uncertain_child_holds_the_queue_and_does_not_export(self):
        key = self.approved(2)
        self.engine.run.side_effect = ValueError("synthetic")
        self.engine.outcome.return_value = "UNCERTAIN"
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["hold"]),
                         ("REVIEW_REQUIRED", "CHUNK_RESULT_UNCERTAIN", 1))
        self.engine.export.assert_not_called()
        self.store.submit("Tst00000002", "synthetic", 10)
        self.assertFalse(self.worker.once())

    def test_guard_before_dispatch_does_not_consume_the_chunk(self):
        key = self.approved(2)
        self.engine.run.side_effect = ValueError("LOW_MEMORY_HEADROOM_BLOCKED")
        self.engine.outcome.return_value = "NOT_STARTED"
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["attempts"], row["hold"], row["current_chunk"]),
                         ("REVIEW_REQUIRED", "LOW_MEMORY_HEADROOM_BLOCKED", 0, 0, None))
        self.assertEqual(self.store.remaining(row), [1, 2])

    def test_precheck_failure_spends_no_quota_query(self):
        key = self.approved(1)
        self.engine.check_next.side_effect = ValueError("DISK_SPACE_BLOCKED")
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((row["error"], row["attempts"], self.queries), ("DISK_SPACE_BLOCKED", 0, 0))
        self.engine.run.assert_not_called()

    def test_quota_stop_before_first_chunk_can_continue_later(self):
        key = self.approved(2)
        self.remaining = 0
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((row["state"], row["error"], row["hold"], row["attempts"]),
                         ("REVIEW_REQUIRED", "QUOTA_STOPPED_NO_RETRY", 0, 0))
        self.engine.run.assert_not_called()
        self.remaining = .5
        self.engine.run.return_value = 1
        self.store.resume(key, self.digest, [1, 2], 2, 10)
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((self.ran(), row["error"], row["frames"]), ([1, 2], None, 2))

    def test_capture_sealed_before_a_crash_is_recovered_without_submission(self):
        key = self.approved(1)
        self.store.claim()
        self.store.reserve(key, 1)
        self.store.reconcile()
        self.assertEqual(self.store.get(key)["hold"], 1)
        self.store.release_hold(key)
        self.store.resume(key, self.digest, [], 0, 10)
        self.engine.outcome.return_value = "CAPTURED"
        self.worker.once()
        row = self.store.get(key)
        self.engine.run.assert_not_called()
        self.assertEqual((row["attempts"], row["frames"], row["error"], self.queries), (1, 1, None, 0))
        self.engine.export.assert_called_once_with(KEY, [1], [])

    def test_run_that_left_a_chunk_unsent_is_not_shown_as_complete(self):
        key = self.approved(3)
        self.store.claim()
        self.store.reserve(key, 1)
        self.store.reconcile()
        self.store.release_hold(key)
        self.store.resume(key, self.digest, [2, 3], 2, 10)
        self.engine.outcome.return_value = "NOT_STARTED"
        self.engine.run.return_value = 1
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((self.ran(), self.store.remaining(row)), ([2, 3], [1]))
        self.assertEqual((row["error"], row["frames"]), ("RUN_INCOMPLETE_CAN_CONTINUE", 2))

    def test_uncertain_chunk_stays_uncertain_until_evidence_appears(self):
        key = self.approved(1)
        self.engine.run.side_effect = ValueError("synthetic")
        self.engine.outcome.return_value = "UNCERTAIN"
        self.worker.once()
        self.store.release_hold(key)
        self.store.resume(key, self.digest, [], 0, 10)
        self.worker.once()
        row = self.store.get(key)
        # Unreadable evidence is not proof of failure, and nothing is unsent.
        self.assertEqual((row["error"], row["hold"], row["result"]), ("CHUNK_RESULT_UNCERTAIN", 0, None))
        self.engine.export.assert_not_called()
        self.engine.outcome.return_value = "CAPTURED"
        self.store.resume(key, self.digest, [], 0, 10)
        self.worker.once()
        row = self.store.get(key)
        self.assertEqual((self.ran(), row["error"], row["frames"]), ([1], None, 1))
        self.engine.export.assert_called_once_with(KEY, [1], [])

    def test_proven_failure_of_every_chunk_ends_the_job(self):
        key = self.approved(1)
        self.store.claim()
        self.store.reserve(key, 1)
        self.store.reconcile()
        self.store.release_hold(key)
        self.store.resume(key, self.digest, [], 0, 10)
        self.engine.outcome.return_value = "FAILED"
        self.worker.once()
        self.assertEqual(self.store.get(key)["error"], "CHUNK_FAILED_NO_RETRY")
        with self.assertRaisesRegex(ValueError, "NOTHING_TO_CONTINUE"):
            self.store.resume(key, self.digest, [], 0, 10)

    def export_lost_after_second_chunk(self, count):
        """Chunk 1 is packaged; chunk 2 is captured but its export failed."""
        key = self.approved(count)
        self.engine.run.side_effect = [1, ValueError("QUOTA_STOPPED_NO_RETRY")]
        self.engine.outcome.return_value = "NOT_STARTED"
        self.worker.once()
        self.assertEqual(self.store.get(key)["result"]["export"], EXPORT)
        self.engine.run.side_effect = [1, ValueError("QUOTA_STOPPED_NO_RETRY")]
        self.engine.export.side_effect = ValueError("synthetic")
        self.store.resume(key, self.digest, list(range(2, count + 1)), count - 1, 10)
        self.worker.once()
        self.assertEqual(self.store.get(key)["error"], "EXPORT_FAILED")
        self.engine.export.reset_mock(side_effect=True)
        return key

    def test_captured_chunk_is_exported_even_if_a_later_chunk_fails(self):
        key = self.export_lost_after_second_chunk(3)
        self.engine.run.side_effect = ValueError("synthetic")
        self.engine.outcome.return_value = "FAILED"
        self.store.resume(key, self.digest, [3], 1, 10)
        self.worker.once()
        row = self.store.get(key)
        self.engine.export.assert_called_once_with(KEY, [1, 2], [3])
        self.assertEqual((row["error"], row["frames"]), ("CHUNK_FAILED_NO_RETRY", 2))

    def test_cancelled_continuation_can_be_asked_again(self):
        key = self.export_lost_after_second_chunk(2)
        self.store.resume(key, self.digest, [], 0, 10)
        self.store.cancel(key)
        row = self.store.get(key)
        # The earlier, incomplete export must not look finished either.
        self.assertEqual((row["state"], row["error"]), ("CANCELLED", "RUN_INCOMPLETE_CAN_CONTINUE"))
        self.assertTrue(self.store.progress(row)["can_continue"])
        self.store.resume(key, self.digest, [], 0, 10)
        self.worker.once()
        self.engine.export.assert_called_once_with(KEY, [1, 2], [])
        self.assertIsNone(self.store.get(key)["error"])

    def test_reused_export_with_missing_chunks_is_marked(self):
        for video, missing, code in (("Tst00000001", 1, "CHUNK_FAILED_NO_RETRY"), ("Tst00000002", 0, None)):
            key = self.store.submit(video, "synthetic", 10)[0]["id"]
            self.engine.prepare.return_value = {"existing": (KEY, self.root)}
            with patch("ytresearch.web.worker.archive.package", return_value={**EXPORT, "missing_chunks": missing}):
                self.worker.once()
            row = self.store.get(key)
            self.assertEqual((row["state"], row["error"]), ("REVIEW_REQUIRED", code))

    def test_finished_job_has_nothing_to_continue(self):
        key = self.approved(1)
        self.engine.run.return_value = 1
        self.worker.once()
        with self.assertRaisesRegex(ValueError, "NOTHING_TO_CONTINUE"):
            self.store.resume(key, self.digest, [], 0, 10)

    def test_unknown_failure_text_is_never_stored(self):
        key = self.approved(1)
        self.engine.check_next.side_effect = ValueError("fixture /private/path")
        self.worker.once()
        self.assertEqual(self.store.get(key)["error"], "OPERATION_STOPPED_NO_RETRY")

    def test_local_upload_uses_local_preparation(self):
        self.store.submit_local(DIGEST, "lecture.mp4", 10)
        self.engine.prepare_local.return_value = {"plan": {"job_id": KEY, "indices": [1]}, "plan_sha256": "p"}
        self.worker.once()
        self.engine.prepare_local.assert_called_once_with(DIGEST)
        self.engine.prepare.assert_not_called()


class StageTests(Base):
    """Real Engine, Store and Worker; only process and disk calls are replaced."""

    def attempt(self, *, free=FREE, invoke=None, cli=None):
        key = self.store.submit(VID, URL, 10)[0]["id"]
        engine = Engine(self.cfg)
        meta = json.dumps({"id": VID, "extractor_key": "Youtube", "live_status": "not_live", "duration": 200})
        with patch.object(engine, "pin"), \
                patch.object(engine, "invoke", side_effect=invoke, return_value=meta) as self.invoked, \
                patch.object(engine, "cli", side_effect=cli) as self.cli, \
                patch.object(shutil, "disk_usage", return_value=SimpleNamespace(free=free)):
            Worker(self.cfg, self.store, engine).once()
        return self.store.get(key)

    def test_full_disk_is_found_before_any_request_and_can_be_registered_again(self):
        row = self.attempt(free=20 * 1024**3 - 1)
        self.invoked.assert_not_called()
        self.assertEqual((row["error"], row["external_stage"]), ("DISK_SPACE_BLOCKED", "NONE"))
        again, reused = self.store.submit(VID, URL, 10)
        self.assertEqual((again["id"], again["state"], reused), (row["id"], "QUEUED_PREPARE", False))

    def test_metadata_request_is_recorded_first(self):
        row = self.attempt(invoke=a.YouTubeInputError("YOUTUBE_METADATA_NETWORK_FAILED"))
        self.assertEqual((row["state"], row["external_stage"]), ("BLOCKED", "METADATA_REQUESTED"))
        self.assertTrue(self.store.submit(VID, URL, 10)[1])

    def test_download_request_is_recorded_first(self):
        row = self.attempt(cli=[{"status": "ACQUISITION_PLANNED_NO_NETWORK", "acquisition_key": KEY,
                                 "plan": {"video_id": VID}}, ValueError("AV_DOWNLOAD_FAILED_NO_REPLAY")])
        self.assertEqual((row["error"], row["external_stage"]), ("SOURCE_DOWNLOAD_FAILED", "DOWNLOAD_REQUESTED"))
        self.assertTrue(self.store.submit(VID, URL, 10)[1])
        self.assertGreater(self.cli.call_args.kwargs["timeout"], MEASURED + 3600)


class LowMemoryV2EngineTests(Base):
    profile = "low_memory_v2"

    def test_disk_floor_includes_the_original_and_its_merge_copy(self):
        engine = Engine(self.cfg)
        floor = 21 * 1024**3
        with patch.object(shutil, "disk_usage", return_value=SimpleNamespace(free=floor + 2 * 1024**3 - 1)):
            with self.assertRaisesRegex(ValueError, "DISK_SPACE_BLOCKED"):
                engine.disk_guard()
            engine.disk_guard(source_on_disk=True)
        with patch.object(shutil, "disk_usage", return_value=SimpleNamespace(free=floor - 1)):
            with self.assertRaisesRegex(ValueError, "DISK_SPACE_BLOCKED"):
                engine.disk_guard(source_on_disk=True)

    def test_profile_and_source_limit_reach_the_engine(self):
        engine = Engine(self.cfg)
        done = SimpleNamespace(returncode=0, stdout=b"{}", stderr=b"")
        with patch.object(engine_module.subprocess, "run", return_value=done) as run:
            engine.invoke(["synthetic"])
        self.assertEqual(run.call_args.kwargs["env"]["YTR_ENGINE_PROFILE"], "low_memory_v2")
        meta = json.dumps({"id": VID, "extractor_key": "Youtube", "live_status": "not_live", "duration": 1500})
        with patch.object(engine, "invoke", return_value=meta), \
                patch.object(engine, "cli", side_effect=ValueError("synthetic")) as cli, \
                patch.object(shutil, "disk_usage", return_value=SimpleNamespace(free=FREE)):
            with self.assertRaisesRegex(ValueError, "ACQUISITION_PLAN_FAILED"):
                engine._prepare_url(VID, URL, None)
        args = cli.call_args.args
        self.assertEqual(args[args.index("--max-bytes") + 1], str(1024**3))


class LocalPreparationTests(Base):
    def prepare(self, **probe):
        engine = Engine(self.cfg)
        value = {"sha256": DIGEST, "size_bytes": 10, "duration_ms": 1000, **probe}
        with patch.object(engine, "pin"), patch.object(engine, "invoke", return_value=json.dumps(value)), \
                patch.object(engine, "cli", return_value={"status": "READY", "job_id": KEY}) as self.cli, \
                patch.object(engine, "plan", return_value={"job_id": KEY}), \
                patch.object(shutil, "disk_usage", return_value=SimpleNamespace(free=FREE)):
            return engine.prepare_local(DIGEST)

    def test_upload_is_prepared_as_a_local_file_without_download(self):
        self.assertEqual(self.prepare()["plan"], {"job_id": KEY})
        self.cli.assert_called_once()
        args = self.cli.call_args.args
        self.assertEqual(args[args.index("--local-media") + 1], "uploads/" + DIGEST + ".mp4")
        self.assertNotIn("--confirm-download", args)
        self.assertFalse([x for x in args if "youtube" in x])
        self.assertGreater(self.cli.call_args.kwargs["timeout"], MEASURED)

    def test_long_or_changed_file_stops_before_encoding(self):
        for probe, code in (({"duration_ms": 1800001}, "VIDEO_DURATION_LIMIT"),
                            ({"sha256": "e" * 64}, "SOURCE_VERIFY_FAILED"),
                            ({"size_bytes": 2 * 1024**3 + 1}, "SOURCE_VERIFY_FAILED")):
            with self.assertRaisesRegex(a.YouTubeInputError, "^" + code + "$"):
                self.prepare(**probe)
            self.cli.assert_not_called()

    def job(self, source, *folders):
        raw = b.json_bytes({"source": source})
        key = b.digest(raw)
        b.write_once(self.cfg.root, Path("av-manual") / key / "job.json", raw)
        for name in folders:
            (self.cfg.root / "av-manual" / key / name).mkdir(parents=True)
        return key

    def test_unfinished_local_preparation_is_not_a_conflict_but_an_attempt_is(self):
        source = {"kind": "LOCAL_MP4", "video_id": None, "visual": {"sha256": DIGEST}}
        key = self.job(source)
        self.assertIsNone(Engine(self.cfg).existing(digest=DIGEST))
        (self.cfg.root / "av-manual" / key / "acp").mkdir()
        with self.assertRaisesRegex(ValueError, "EXISTING_JOB_REVIEW_REQUIRED"):
            Engine(self.cfg).existing(digest=DIGEST)

    def test_most_complete_export_of_one_job_is_reused(self):
        small, full = "1" * 20, "2" * 20
        key = self.job({"video_id": VID}, "exports/" + small, "exports/" + full)
        states = {small: ["COMPLETE", "MISSING"], full: ["COMPLETE", "PARTIAL"]}
        def verify(root, directory, job):
            return {"quality": {"chunks": [{"state": x} for x in states[directory.name]]}}, "f" * 64
        with patch.object(engine_module.archive, "verify", side_effect=verify):
            found = Engine(self.cfg).existing(VID)
            self.assertEqual((found[0], found[1].name), (key, full))
            states[small] = states[full]
            with self.assertRaisesRegex(ValueError, "EXISTING_JOB_REVIEW_REQUIRED"):
                Engine(self.cfg).existing(VID)


class OutcomeTests(Base):
    def outcome(self, capture=None, **chunk):
        engine = Engine(self.cfg)
        row = {"index": 1, "state": "MISSING", "acp_attempt_exists": True, "format_recovery": None,
               "response_sha256": None, **chunk}
        if capture is not None:
            path = self.cfg.root / "av-manual" / KEY / "acp/0001/capture.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b.json_bytes(capture))
        with patch.object(engine, "inspect", return_value={"state": {"chunks": [row]}}):
            return engine.outcome(KEY, 1)

    def test_only_sealed_evidence_decides(self):
        self.assertEqual(self.outcome(), "UNCERTAIN")
        self.assertEqual(self.outcome(acp_attempt_exists=False), "NOT_STARTED")
        self.assertEqual(self.outcome({"owned_child_stopped": False}), "UNCERTAIN")
        self.assertEqual(self.outcome({"owned_child_stopped": True}), "FAILED")
        good = {"status": "CAPTURED", "response_state": "PARTIAL", "response_sha256": "e" * 64,
                "prompt_frame_written": True, "owned_child_stopped": True}
        self.assertEqual(self.outcome(good, state="PARTIAL", response_sha256="e" * 64), "CAPTURED")

    def test_unreadable_state_is_uncertain(self):
        engine = Engine(self.cfg)
        with patch.object(engine, "inspect", side_effect=ValueError("ENGINE_COMMAND_FAILED")):
            self.assertEqual(engine.outcome(KEY, 1), "UNCERTAIN")


class ProfileScopeTests(unittest.TestCase):
    def doc(self, **fields):
        meta = {"width": fields.pop("width", 1920), "height": fields.pop("height", 1080)}
        size = fields.pop("size", 1024**3)
        return {"kind": "LOCAL_MP4", "duration_ms": 1800000,
                "visual": {"metadata": meta, "size_bytes": size}, **fields}

    def test_v2_accepts_long_large_and_portrait_sources(self):
        self.assertFalse(av_product.low_scope("", self.doc(height=2160)))
        for doc in (self.doc(), self.doc(kind="ACQUIRED_YOUTUBE"), self.doc(width=1080, height=1920)):
            self.assertTrue(av_product.low_scope("low_memory_v2", doc))
        for doc in (self.doc(duration_ms=1800001), self.doc(width=3840, height=2160),
                    self.doc(kind="CACHED_YOUTUBE")):
            with self.assertRaisesRegex(ValueError, "AV_LOW_MEMORY_SOURCE_SCOPE"):
                av_product.low_scope("low_memory_v2", doc)

    def test_v1_scope_is_unchanged(self):
        good = dict(kind="ACQUIRED_YOUTUBE", duration_ms=300000, size=512 * 1024**2)
        self.assertTrue(av_product.low_scope("low_memory_v1", self.doc(**good)))
        for bad in ({"kind": "LOCAL_MP4"}, {"duration_ms": 300001}, {"size": 512 * 1024**2 + 1},
                    {"width": 1080, "height": 1920}):
            with self.assertRaisesRegex(ValueError, "AV_LOW_MEMORY_SOURCE_SCOPE"):
                av_product.low_scope("low_memory_v1", self.doc(**{**good, **bad}))


if __name__ == "__main__":
    unittest.main()
