"""Synthetic offline tests for the isolated fixed-bin pilot."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import timed_pilot as t


def response(word="alpha"):
    return {"segments": [
        {"start_seconds": s, "end_seconds": e, "transcript": word,
         "status": "COMPLETE", "uncertainties": []} for s, e in t.WINDOWS]}


def trace(obj=None, *, content=None, prompt=t.PROMPT, media=None, extra=None):
    user = {"type": "USER_INPUT", "source": "USER_EXPLICIT", "status": "DONE",
            "content": prompt, "media": [{"fixture": True}] if media is None else media}
    model = {"type": "PLANNER_RESPONSE", "source": "MODEL", "status": "DONE",
             "content": b.json_bytes(obj).decode("utf-8") if content is None else content}
    rows = [user] + (extra or []) + [model]
    return b"\n".join(json.dumps(row, ensure_ascii=True).encode("ascii") for row in rows)


class TimedPilotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def fixture(self, word):
        media = self.root / (word + ".mp4")
        media.write_bytes(("fixture media " + word).encode())
        caption = self.root / (word + ".json3")
        raw = b.json_bytes({"events": [
            {"tStartMs": (60 + s) * 1000, "dDurationMs": 59000,
             "segs": [{"utf8": word}]} for s, _ in t.WINDOWS]})
        caption.write_bytes(raw)
        full, _ = b.caption_proxy_window(raw, 60, 300)
        reference = self.root / (word + ".txt")
        reference.write_bytes(full.encode())
        with patch.object(b, "check_media", return_value={"duration_seconds": 300, "bytes": media.stat().st_size}):
            bid = b.prepare(self.root, media.name, reference.name, "CAPTION_PROXY", [b.LENGTH_MODEL])
        _, base, plan = b.load_plan(self.root, bid)
        job = plan["jobs"][0]
        b.claim(self.root, base, job)
        b.capture(self.root, base, job, b.json_bytes({"transcript": "wrong",
                  "status": "COMPLETE", "uncertainties": []}), 3)
        b.write_once(self.root, base / "lecture-source.json", b.json_bytes({
            "batch_id": bid, "clip_sha256": plan["media_sha256"],
            "start_seconds": 60, "duration_seconds": 300,
            "source_manifest_assets_verified": True}))
        assets = {"subtitle_json3": {"sha256": b.digest(raw), "size_bytes": len(raw)},
                  "primary_video": {"sha256": b.sha(media), "size_bytes": media.stat().st_size}}
        profile = {"schema": "wp2_lecture_clip_v1", "source_assets": assets,
                   "start_seconds": 60, "duration_seconds": 300,
                   "video": "H264_640x360_1FPS", "audio": "AAC_16000_MONO_64K"}
        clipdir = Path("lecture-clips") / b.digest(b.json_bytes(profile))[:24]
        b.copy_media(self.root, clipdir / "sample.mp4", media, plan["media_sha256"])
        b.write_once(self.root, clipdir / "clip.json", b.json_bytes({
            "profile": profile, "media_sha256": plan["media_sha256"]}))
        return bid, SimpleNamespace(validated_assets=assets, found={"subtitle_json3": caption})

    def test_strict_fixed_bins_and_claimed_silence(self):
        obj = response()
        self.assertEqual(t.validate(b.json_bytes(obj)), obj)
        for mutate in (
            lambda x: x["segments"].pop(),
            lambda x: x["segments"][1].update(start_seconds=0),
            lambda x: x["segments"][0].update(start_seconds=False),
            lambda x: x["segments"][0].update(end_seconds=61),
            lambda x: x["segments"][0].update(transcript=""),
            lambda x: x["segments"][0].update(status="UNAVAILABLE"),
            lambda x: x["segments"][0].update(status="NO_SPEECH"),
            lambda x: x["segments"][0].update(uncertainties=[1]),
            lambda x: x.update(extra=True),
        ):
            bad = copy.deepcopy(obj)
            mutate(bad)
            with self.assertRaises(b.BatchError):
                t.validate(b.json_bytes(bad))
        obj["segments"][0].update(status="NO_SPEECH", transcript="")
        obj["segments"][1].update(status="UNAVAILABLE", transcript="")
        self.assertEqual(t.validate(b.json_bytes(obj)), obj)
        with self.assertRaises(b.BatchError):
            t.validate(b'{"segments":[],"segments":[]}')

    def test_trace_rejects_conflicts_extra_turn_wrong_prompt_and_tool(self):
        a = trace(response())
        self.assertEqual(t.pair_response(a, a), (b.json_bytes(response()), "TIMED_AGREEING_ALIASES"))
        for other in (
            trace(response("beta")),
            trace(response(), prompt=b.PROMPT),
            trace(response(), media=[]),
            trace(response(), media=[{"other": True}]),
            trace(response(), extra=[{"type": "USER_INPUT", "source": "USER_EXPLICIT", "status": "DONE"}]),
            trace(response(), extra=[{"type": "PLANNER_RESPONSE", "source": "MODEL", "status": "DONE",
                                      "content": "x", "tool_calls": [{"fixture": True}]}]),
        ):
            self.assertIsNone(t.pair_response(a, other))

    def test_degraded_alias_requires_malformed_json_not_schema_invalid(self):
        obj = response()
        full = trace(obj)
        body = b.json_bytes(obj).decode("utf-8")
        short = trace(content=body[:250])
        self.assertEqual(t.pair_response(full, short),
                         (b.json_bytes(obj), "TIMED_FULL_PRIMARY_MALFORMED_ALIAS"))
        self.assertIsNone(t.pair_response(full, trace(content=body[:50])))
        self.assertIsNone(t.pair_response(full, trace({"segments": obj["segments"][:3]})))
        self.assertIsNone(t.pair_response(full, trace(content=body[:250], media=[{"wrong": True}])))

    def test_prepare_and_score_redacted_with_caption_boundary_policy(self):
        bid, ctx = self.fixture("alpha")
        with patch.object(b, "completed_live_job", return_value={}), patch.object(
                b, "lecture_source_context", return_value=ctx), patch.object(
                b, "stage_window", side_effect=AssertionError("no live call")):
            plan = t.prepare(self.root, bid, self.root, ["fixture"])
            self.assertEqual(plan, t.prepare(self.root, bid, self.root, ["fixture"]))
            base, loaded, full, refs = t.load(self.root, bid)
            self.assertEqual(loaded, plan)
            self.assertEqual([p.name for p in (self.root / base / "j01/media").iterdir()], ["sample.mp4"])
            self.assertEqual(len(refs), 5)
            result = t.score(plan, full, refs, response())
            self.assertEqual(result["joined_metrics"]["normalized_cer"]["edits"], 0)
            self.assertTrue(all(r["metrics"]["normalized_cer"]["edits"] == 0 for r in result["segments"]))
            self.assertFalse(result["timestamps_acoustically_verified"])
            self.assertNotIn("alpha", json.dumps(result))
            obj = response()
            obj["segments"][0].update(status="NO_SPEECH", transcript="")
            result = t.score(plan, full, refs, obj)
            self.assertEqual(result["segments"][0]["signals"], ["NO_SPEECH_SELF_REPORT_NOT_VERIFIED"])
            self.assertEqual(result["segments"][0]["metrics"]["normalized_cer"]["rate"], 1)
            self.assertEqual(t.report(self.root, bid)["status"], "PENDING")
            (self.root / base / "evaluation-only/0.txt").write_bytes(b"tampered")
            with self.assertRaisesRegex(b.BatchError, "TIMED_REFERENCE_HASH_MISMATCH"):
                t.load(self.root, bid)

    def test_no_calls_without_authorization_or_two_valid_inputs(self):
        a, ctx = self.fixture("alpha")
        z, _ = self.fixture("beta")
        with patch.object(b, "completed_live_job", return_value={}), patch.object(
                b, "lecture_source_context", return_value=ctx), patch.object(
                b, "stage_window", side_effect=AssertionError("no live call")):
            for bids, auth, budget in (([a, z], False, 2), ([a], True, 2),
                                       ([a, a], True, 2), ([a, z], True, 3),
                                       ([a, z], True, 2.0)):
                with self.assertRaisesRegex(b.BatchError, "TIMED_TWO_SAMPLE_AUTHORIZATION_REQUIRED"):
                    t.run(self.root, bids, self.root, ["fixture"], authorized=auth, max_new_calls=budget)
            with self.assertRaisesRegex(b.BatchError, "TIMED_SOURCE_NOT_UNIQUELY_MATCHED"):
                t.run(self.root, [a, z], self.root, ["fixture"], authorized=True, max_new_calls=2)
            self.assertFalse((self.root / t.base_for(a) / "j01/claim.json").exists())
            self.assertFalse((self.root / "phase2-batches/live-controller.lock").exists())

    def test_model_quarantine_precedes_timed_reservation_and_gui(self):
        a, ac = self.fixture("alpha")
        z, zc = self.fixture("beta")
        with patch.object(b, "completed_live_job", return_value={}), patch.object(
                b, "lecture_source_context", side_effect=lambda root, m: {"a": ac, "z": zc}[m]), patch.object(
                b, "context_cli_preflight") as preflight, patch.object(b, "gui_context") as gui, patch.object(
                b, "persist_session_baseline") as baseline, patch.object(b, "stage_window") as stage:
            with self.assertRaisesRegex(b.BatchError, "WP5_LIVE_MODEL_"):
                t.run(self.root, [a, z], self.root, ["a", "z"], authorized=True, max_new_calls=2)
            for mocked in (preflight, gui, baseline, stage):
                mocked.assert_not_called()
            for bid in (a, z):
                self.assertFalse((self.root / t.base_for(bid) / "j01/claim.json").exists())
                self.assertEqual(t.report(self.root, bid)["status"], "PENDING")
            self.assertFalse((self.root / "phase2-batches/live-controller.lock").exists())

    def test_two_reservations_success_then_no_reuse_and_tamper_blocked(self):
        a, ac = self.fixture("alpha")
        z, zc = self.fixture("beta")
        responses = [trace(response("alpha")), trace(response("beta"))]
        with patch.object(b, "completed_live_job", return_value={}), patch.object(
                b, "lecture_source_context", side_effect=lambda root, m: {"a": ac, "z": zc}[m]), patch.object(
                b, "require_live_model_verification"), patch.object(
                b, "context_cli_preflight", return_value=("fixture", {})), patch.object(
                b, "gui_context", return_value=(object(), object())), patch.object(
                b, "persist_session_baseline", return_value=("fixture", set())), patch.object(
                b, "stage_window", return_value=(1, "fixture")) as stage, patch.object(
                b, "close_pilot_window", return_value="CLOSED"), patch.object(
                t, "wait_pair", side_effect=[(r, r, t.pair_response(r, r)) for r in responses]):
            result = t.run(self.root, [a, z], self.root, ["a", "z"], authorized=True, max_new_calls=2)
            self.assertEqual(result["reserved_calls"], 2)
            self.assertEqual(result["script_submitted_model_requests"], 0)
            self.assertEqual(stage.call_count, 2)
            self.assertTrue(all(call.kwargs["prompt"] == t.PROMPT for call in stage.call_args_list))
            self.assertTrue(all(r["joined_metrics"]["normalized_cer"]["edits"] == 0 for r in result["results"]))
            with self.assertRaisesRegex(b.BatchError, "TIMED_EXISTING_RESERVATION_NO_RETRY"):
                t.run(self.root, [a, z], self.root, ["a", "z"], authorized=True, max_new_calls=2)
            self.assertEqual(stage.call_count, 2)
            path = self.root / t.base_for(a) / "j01/response.json"
            path.write_bytes(b"tampered")
            with self.assertRaisesRegex(b.BatchError, "TIMED_CAPTURE_MISMATCH"):
                t.report(self.root, a)

    def test_onset_partition_does_not_duplicate_crossing_events(self):
        raw = b.json_bytes({"events": [
            {"tStartMs": 59000, "dDurationMs": 3000, "segs": [{"utf8": "pre"}]},
            {"tStartMs": 119000, "dDurationMs": 4000, "segs": [{"utf8": "cross"}]},
            {"tStartMs": 120000, "dDurationMs": 1000, "segs": [{"utf8": "next"}]}]})
        full, _ = b.caption_proxy_window(raw, 60, 300)
        refs, crossing = t.onset_references(raw, 60, full)
        self.assertEqual(refs, ["pre\ncross", "next", "", "", ""])
        self.assertEqual(crossing, [2, 0, 0, 0, 0])
        with self.assertRaisesRegex(b.BatchError, "TIMED_ONSET_REFERENCE_NOT_EXACT_PARTITION"):
            t.onset_references(raw, 60, "different")

    def test_boundary_alignment_separates_content_from_wrong_cut(self):
        distance, cuts = t.boundary_alignment(["abc", "d", "efgh"], ["ab", "cd", "efgh"])
        self.assertEqual(distance, 0)
        self.assertEqual(cuts[0]["optimal_reference_offset_min"], 3)
        self.assertEqual(cuts[0]["optimal_reference_offset_max"], 3)
        self.assertEqual(cuts[0]["nearest_optimal_offset_distance_chars"], 1)
        self.assertEqual(cuts[0]["forced_cut_extra_edits"], 2)
        self.assertFalse(cuts[0]["expected_offset_is_optimal"])
        self.assertTrue(cuts[1]["expected_offset_is_optimal"])
        distance, cuts = t.boundary_alignment(["a", "a"], ["aa", "a"])
        self.assertEqual(distance, 1)
        self.assertEqual(cuts[0]["optimal_offset_count"], 2)
        self.assertTrue(cuts[0]["expected_offset_is_optimal"])

    def test_alignment_report_uses_existing_capture_only(self):
        a, ac = self.fixture("alpha")
        z, zc = self.fixture("beta")
        responses = [trace(response("alpha")), trace(response("beta"))]
        with patch.object(b, "completed_live_job", return_value={}), patch.object(
                b, "lecture_source_context", side_effect=lambda root, m: {"a": ac, "z": zc}[m]), patch.object(
                b, "require_live_model_verification"), patch.object(
                b, "context_cli_preflight", return_value=("fixture", {})), patch.object(
                b, "gui_context", return_value=(object(), object())), patch.object(
                b, "persist_session_baseline", return_value=("fixture", set())), patch.object(
                b, "stage_window", return_value=(1, "fixture")) as stage, patch.object(
                b, "close_pilot_window", return_value="CLOSED"), patch.object(
                t, "wait_pair", side_effect=[(r, r, t.pair_response(r, r)) for r in responses]):
            t.run(self.root, [a, z], self.root, ["a", "z"], authorized=True, max_new_calls=2)
            result = t.alignment_report(self.root, a, self.root, ["a", "z"])
            self.assertEqual(result["joined_edits"], 0)
            self.assertEqual(result["fixed_cut_extra_edits"], 0)
            self.assertEqual(len(result["boundaries"]), 4)
            self.assertTrue(all(x["expected_offset_is_optimal"] for x in result["boundaries"]))
            self.assertEqual(result["model_requests"], 0)
            self.assertFalse(result["timestamps_acoustically_verified"])
            self.assertEqual(result, t.alignment_report(self.root, a, self.root, ["a", "z"]))
            self.assertEqual(stage.call_count, 2)
            self.assertNotIn("alpha", json.dumps(result))

    def test_first_timeout_consumes_reservation_and_blocks_second(self):
        a, ac = self.fixture("alpha")
        z, zc = self.fixture("beta")
        with patch.object(b, "completed_live_job", return_value={}), patch.object(
                b, "lecture_source_context", side_effect=lambda root, m: {"a": ac, "z": zc}[m]), patch.object(
                b, "require_live_model_verification"), patch.object(
                b, "context_cli_preflight", return_value=("fixture", {})), patch.object(
                b, "gui_context", return_value=(object(), object())), patch.object(
                b, "persist_session_baseline", return_value=("fixture", set())), patch.object(
                b, "stage_window", return_value=(1, "fixture")) as stage, patch.object(
                t, "wait_pair", side_effect=b.BatchError("TIMED_CAPTURE_TIMEOUT_NO_RETRY")):
            with self.assertRaisesRegex(b.BatchError, "TIMED_CAPTURE_TIMEOUT_NO_RETRY"):
                t.run(self.root, [a, z], self.root, ["a", "z"], authorized=True, max_new_calls=2)
            self.assertEqual(t.report(self.root, a)["status"], "RESERVED_NO_VALID_CAPTURE_NO_RETRY")
            self.assertEqual(t.report(self.root, z)["status"], "PENDING")
            with self.assertRaisesRegex(b.BatchError, "TIMED_EXISTING_RESERVATION_NO_RETRY"):
                t.run(self.root, [a, z], self.root, ["a", "z"], authorized=True, max_new_calls=2)
            self.assertEqual(stage.call_count, 1)


if __name__ == "__main__":
    unittest.main()
