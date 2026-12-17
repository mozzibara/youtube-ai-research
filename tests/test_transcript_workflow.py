"""WP4 offline physical-window workflow; synthetic sources only."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w


class TranscriptWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.mp4"
        self.source.write_bytes(b"synthetic source")
        self.ctx = SimpleNamespace(found={"primary_video": self.source},
                                   validated_assets={"primary_video": {
                                       "sha256": b.sha(self.source),
                                       "size_bytes": self.source.stat().st_size}})
        self.live = patch.object(b, "live_batch", side_effect=AssertionError("live forbidden")).start()
        self.addCleanup(patch.stopall)

    def mocked_source(self, duration=600001):
        return patch.object(w, "source_info", return_value=(self.ctx, duration, duration))

    def build(self, duration=600001, profile="efficiency", cap=3):
        with self.mocked_source(duration):
            return w.plan_run(self.root, self.root, "fixture", profile, b.LENGTH_MODEL, cap)["plan_id"]

    def staged(self, pid, duration=600001):
        def encode(ctx, window, dest):
            dest.write_bytes(b"synthetic clip " + b.json_bytes(window))
        def check(path):
            # Read window from synthetic bytes, including staged copies.
            window = b.parse_json(path.read_bytes()[len(b"synthetic clip "):])
            return {"duration_seconds": (window["end_ms"] - window["start_ms"]) / 1000,
                    "bytes": path.stat().st_size}
        with self.mocked_source(duration), patch.object(w, "encode_clip", side_effect=encode), \
                patch.object(w, "validate_clip", side_effect=lambda p, win: check(p)), \
                patch.object(b, "check_media", side_effect=check):
            return w.stage(self.root, pid, self.root, "fixture")

    def capture(self, pid, index, response, *, valid=True):
        root, base, plan = w.load(self.root, pid)
        window = plan["chunks"][index]
        record, batch_base, batch_plan = w.read_binding(root, base, pid, plan, window)
        job = batch_plan["jobs"][0]
        b.claim(root, batch_base, job)
        if response is not None:
            b.capture(root, batch_base, job, b.json_bytes(response) if valid else b"invalid",
                      0, source="SESSION_TRACE_PILOT")
        return record, batch_base, job

    def test_profiles_cover_fractional_tail_and_budget(self):
        for profile, size in w.PROFILES.items():
            spans = w.windows(size * 2 + 1, profile)
            self.assertEqual([s["end_ms"] - s["start_ms"] for s in spans], [size, size - 999, 1000])
            self.assertEqual(spans[0]["start_ms"], 0)
            self.assertEqual(spans[-1]["end_ms"], size * 2 + 1)
            self.assertTrue(all(a["end_ms"] == z["start_ms"] for a, z in zip(spans, spans[1:])))
        self.assertEqual(w.duration_ms("300.0001"), 300001)
        for bad in ("NaN", "inf", "0", "-1", None):
            with self.assertRaises(b.BatchError):
                w.duration_ms(bad)
        with self.assertRaisesRegex(b.BatchError, "WP4_PRIMARY_BUDGET"):
            self.build(cap=2)
        with self.assertRaises(b.BatchError):
            w.make_plan("a"*64, 300000, 300000, "efficiency", "auto", 1)
        self.assertEqual(self.build(), self.build())
        self.assertNotEqual(self.build(), self.build(cap=4))
        self.assertFalse(w.load(self.root, self.build())[2]["live_execution_authorized"])

    def test_unstaged_export_marks_all_missing(self):
        pid = self.build()
        s = w.status(self.root, pid)
        self.assertEqual(s["staged_chunks"], 0)
        self.assertEqual(s["missing_or_noncomplete_span_ms"], 600001)
        result = w.export(self.root, pid)
        self.assertEqual(result, w.export(self.root, pid))
        payload = b.parse_json((self.root / w.base_for(pid) / "exports" /
                                (result["export_sha256"] + ".json")).read_bytes())
        self.assertTrue(payload["review_required"])
        self.assertTrue(all(x["transcript"] is None for x in payload["segments"]))

    def test_staging_reuses_exact_bindings_and_preserves_no_reference(self):
        pid = self.build()
        first = self.staged(pid)
        self.assertEqual(first["generated_clips"], 3)
        self.assertEqual(first["status"]["staged_chunks"], 3)
        self.assertEqual(first["status"]["reserved_primary_calls"], 0)
        second = self.staged(pid)
        self.assertEqual(second["generated_clips"], 0)
        self.assertEqual(second["reused_bound_clips"], 3)
        root, base, plan = w.load(self.root, pid)
        for window in plan["chunks"]:
            _, batch_base, batch_plan = w.read_binding(root, base, pid, plan, window)
            self.assertIsNone(batch_plan["reference_sha256"])
            self.assertFalse((self.root / batch_base / "evaluation-only").exists())
            self.assertFalse((self.root / batch_base / "j01/claim.json").exists())
        self.live.assert_not_called()

    def test_source_change_and_staged_media_tamper_block(self):
        pid = self.build()
        self.source.write_bytes(b"changed")
        with self.assertRaisesRegex(b.BatchError, "WP4_SOURCE_ASSET_CHANGED"):
            self.staged(pid)
        self.source.write_bytes(b"synthetic source")
        self.staged(pid)
        base = w.base_for(pid)
        (self.root / base / "chunks/0001/sample.mp4").write_bytes(b"changed")
        with self.assertRaisesRegex(b.BatchError, "WP4_STAGED_MEDIA_CHANGED"):
            w.status(self.root, pid)

    def test_unknown_submission_and_partial_output_never_retry(self):
        pid = self.build()
        self.staged(pid)
        self.capture(pid, 0, {"transcript": "first words", "status": "COMPLETE", "uncertainties": []})
        self.capture(pid, 1, None)
        self.capture(pid, 2, {"transcript": "last", "status": "PARTIAL", "uncertainties": ["unknown"]})
        with patch.object(b, "completed_live_job", return_value={}) as verify:
            s = w.status(self.root, pid)
            self.assertEqual(s["reserved_primary_calls"], 3)
            self.assertEqual(s["captured_span_ms"], 301000)
            self.assertEqual(s["complete_self_report_span_ms"], 300000)
            self.assertEqual(s["missing_or_noncomplete_span_ms"], 300001)
            self.assertFalse(s["all_chunks_complete_self_report"])
            self.assertEqual(s["chunks"][1]["recovery"], "EXISTING_CLAIM_RECOVERY_ONLY_NO_RESUBMIT")
            result = w.export(self.root, pid)
            raw = (self.root / w.base_for(pid) / "exports" / (result["export_sha256"] + ".txt")).read_text(encoding="utf-8")
            self.assertLess(raw.index("first words"), raw.index("[MISSING OR UNAVAILABLE]"))
            self.assertLess(raw.index("[MISSING OR UNAVAILABLE]"), raw.index("last"))
            self.assertNotIn("first words", json.dumps(result))
            self.assertEqual(verify.call_count, 4)
        self.live.assert_not_called()

    def test_schedule_respects_reserved_slots_and_blocks_unknown(self):
        pid = self.build(cap=4)
        self.assertEqual(w.schedule(self.root, pid, 1)["next_action"], "STAGE_ALL_CHUNKS_FIRST")
        self.staged(pid)
        self.assertEqual(w.schedule(self.root, pid, 0)["next_action"], "NO_NEW_CALLS_REQUESTED")
        with self.assertRaisesRegex(b.BatchError, "WP4_PROPOSED_CALLS_EXCEED"):
            w.schedule(self.root, pid, 4)
        proposal = w.schedule(self.root, pid, 2)
        self.assertEqual([x["index"] for x in proposal["proposed_batches"]], [1, 2])
        self.assertFalse(proposal["live_execution_authorized"])
        self.capture(pid, 0, {"transcript": "done", "status": "COMPLETE", "uncertainties": []})
        with patch.object(b, "completed_live_job", return_value={}):
            proposal = w.schedule(self.root, pid, 2)
            self.assertEqual([x["index"] for x in proposal["proposed_batches"]], [2, 3])
            self.capture(pid, 1, None)
            blocked = w.schedule(self.root, pid, 1)
            self.assertEqual(blocked["blocking_chunks"], [2])
            self.assertEqual(blocked["proposed_batches"], [])
            self.assertEqual(blocked["reserved_primary_calls"], 2)
        self.live.assert_not_called()

    def test_invalid_capture_and_unverified_evidence(self):
        pid = self.build()
        self.staged(pid)
        self.capture(pid, 0, {}, valid=False)
        s = w.status(self.root, pid)
        self.assertEqual(s["chunks"][0]["recovery"], "INVALID_CAPTURE_REVIEW_REQUIRED_NO_RESUBMIT")
        self.capture(pid, 1, {"transcript": "claimed", "status": "COMPLETE", "uncertainties": []})
        # There is no trace receipt: do not elevate a synthetically written capture.
        with self.assertRaises((b.BatchError, OSError)):
            w.export(self.root, pid)

    def test_plan_tamper_and_binding_swap(self):
        pid = self.build()
        self.staged(pid)
        path = self.root / w.base_for(pid) / "chunks/0001/binding.json"
        other = self.root / w.base_for(pid) / "chunks/0002/binding.json"
        path.write_bytes(other.read_bytes())
        with self.assertRaisesRegex(b.BatchError, "WP4_BINDING_WINDOW_MISMATCH"):
            w.status(self.root, pid)
        plan = self.root / w.base_for(pid) / "plan.json"
        plan.write_bytes(plan.read_bytes().replace(b'"overlap_ms": 0', b'"overlap_ms": 1'))
        with self.assertRaisesRegex(b.BatchError, "WP4_PLAN_IDENTITY_MISMATCH"):
            w.status(self.root, pid)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_actual_synthetic_mp4_pipeline(self):
        # Local generated A/V only; no downloaded media.
        self.source.unlink()
        subprocess.run([shutil.which("ffmpeg"), "-nostdin", "-v", "error",
                        "-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=2.2",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=2.2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", str(self.source)],
                       capture_output=True, check=True, timeout=30)
        self.ctx.validated_assets["primary_video"] = {
            "sha256": b.sha(self.source), "size_bytes": self.source.stat().st_size}
        with patch.object(b, "lecture_source_context", return_value=self.ctx):
            p = w.plan_run(self.root, self.root, "fixture", "quality", b.LENGTH_MODEL, 1)
            self.assertEqual(p["plan"]["primary_call_slots"], 1)
            result = w.stage(self.root, p["plan_id"], self.root, "fixture")
            self.assertEqual(result["generated_clips"], 1)
            self.assertEqual(result["status"]["reserved_primary_calls"], 0)
            self.assertEqual(result["status"]["chunks"][0]["state"], "PENDING")
        self.live.assert_not_called()


if __name__ == "__main__":
    unittest.main()
