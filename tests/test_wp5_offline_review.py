"""Pure supplied-evidence tests. No real report or local user data."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_offline_review as r
from ytresearch import wp5_automation as a


def raw(obj):
    return json.dumps(obj).encode()


def report():
    process = {"truncated": False, "launcher_candidates": 1,
               "launcher_candidate_sha256": "a"*64, "named_agy_descendants": 1,
               "named_child_candidate_sha256": "b"*64}
    ready = {"terminal_window_identity_sha256": "c"*64, "foreground_stable_during_probe": True,
             "uia_available": False, "uia": None, "process_candidates": process}
    common = {"live_execution_authorized": False, "provider_usage_verified": False,
              "auto_capability_verified": False, "assisted_capability_verified": False,
              "script_submitted_model_requests": 0, "model_requests": None}
    return {**common, "status": "LOCAL_DIFFERENTIAL_DIAGNOSTIC_COMPLETE_NOT_LIVE_APPROVAL",
            "production_history_unchanged": True, "new_approval_created": False,
            "history_sha256": "d"*64, "archive_status_sha256": "e"*64,
            "consumed_or_reserved": 1, "cumulative_consumed_or_reserved": 1, "remaining_calls": 0,
            "diagnostic": {**common, "schema": "wp5_no_submit_capability_report_v1",
                "requested_model": "gemini-4-argon-high", "requested_effort": "high",
                "window_close_status": "CLOSED",
                "trace_summary": {"state": "NO_NEW_SESSION_OBSERVED", "user_rows": 0, "model_rows": 0},
                "ready_observation": ready, "observation": {**ready, "foreground_stable_during_probe": False},
                "operator_observation": {"state": "OPERATOR_DECLARATION_ONLY",
                    "answers": {"requested_model_label_visible": "N", "requested_effort_label_visible": "Y",
                                "full_public_prompt_visible": "Y", "one_media_chip_visible": "Y",
                                "blocking_dialog_visible": "N"}}}}


class OfflineReviewTests(unittest.TestCase):
    def test_model_variants_are_candidates_not_authorization(self):
        for model, effort in b.MODELS.items():
            p = r.model_plan(model, effort)
            self.assertEqual(p["candidate_variant_only"], ["--model", model])
            self.assertEqual(p["candidate_base_plus_effort"][-2:], ["--effort", effort])
            self.assertEqual(p["account_availability"], "UNKNOWN")
            self.assertFalse(p["live_execution_authorized"])
            with self.assertRaises(b.BatchError):
                b.require_live_model_verification(model, effort)
        with self.assertRaises(b.BatchError):
            r.model_plan("gemini-4-argon-high", "medium")

    def test_catalog_conflicts_duplicates_and_unknown_rows(self):
        result = r.parse_catalog(b"gemini-4-neon-high Gemini 4 Neon (High)\n"
                                 b"gemini-4-argon-high Gemini 4 Argon (High)\n"
                                 b"gemini-4-argon-high Gemini 4 Argon (High)\n"
                                 b"gemini-4-carbon-high Gemini 4 Neon (High)\n"
                                 b"gemini-private-model private label\n")
        self.assertEqual(result["exact_known_rows"], ["gemini-4-neon-high"])
        self.assertEqual(result["ambiguous_known_rows"], ["gemini-4-argon-high", "gemini-4-carbon-high"])
        self.assertNotIn("private", json.dumps(result))

    def test_statusline_match_mismatch_unknown_and_private_fields(self):
        payload = {"version": "1.5.16", "model": {"id": "Gemini 4 Argon (High)",
                   "display_name": "Gemini 4 Argon (High)", "effort": "high"},
                   "agent_state": "idle", "sandbox": {"enabled": True}, "cwd": "private"}
        for obj, state in ((payload, "LABEL_MATCH_CANDIDATE"),
                           ({**payload, "version": "1.5.17"}, "UNKNOWN"),
                           ({**payload, "model": None}, "UNKNOWN"),
                           ({**payload, "model": {"id": "gemini-4-neon-high",
                              "display_name": "Gemini 4 Neon (High)", "effort": "high"}},
                            "LABEL_MISMATCH_CANDIDATE")):
            out = r.statusline_candidate(raw(obj), "gemini-4-argon-high", "high")
            self.assertEqual(out["model_label_state"], state)
            self.assertEqual(out["actual_model"], "UNKNOWN")
            self.assertFalse(out["live_execution_authorized"])
            self.assertNotIn("private", json.dumps(out))

    def test_report_review_preserves_unknown_and_negative_evidence(self):
        result = r.audit_report(raw(report()))
        self.assertIn("OPERATOR_MODEL_LABEL_MISMATCH", result["negative_or_missing_evidence"])
        self.assertIn("UIA_EVIDENCE_INCOMPLETE", result["negative_or_missing_evidence"])
        self.assertTrue(result["same_named_agy_child_candidate"])
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual(result["actual_model"], "UNKNOWN")
        self.assertEqual(result["reported_remaining_calls"], 0)

    def test_report_conflicting_claims_rejected(self):
        for key, value in (("live_execution_authorized", True), ("script_submitted_model_requests", False),
                           ("model_requests", 0), ("production_history_unchanged", False),
                           ("provider_usage_verified", True), ("remaining_calls", -1)):
            with self.subTest(key=key), self.assertRaises(b.BatchError):
                r.audit_report(raw({**report(), key: value}))
        obj = report()
        obj["diagnostic"]["trace_summary"]["model_rows"] = 1
        with self.assertRaisesRegex(b.BatchError, "TRACE_CONTRADICTION"):
            r.audit_report(raw(obj))
        for malformed in (b'{"a":1,"a":2}', b'{"a":NaN}', b'\xff', b"x"*(r.MAX_ARTIFACT+1)):
            with self.assertRaises(b.BatchError):
                r.strict_json(malformed)

    def test_nested_report_claims_are_not_silently_downgraded(self):
        for key, val in (("actual_model", "gemini-4-argon-high"), ("actual_effort", "high"),
                         ("model_availability", "VERIFIED"), ("status", "LIVE_PASS")):
            obj = report()
            obj["diagnostic"][key] = val
            with self.assertRaises(b.BatchError):
                r.audit_report(raw(obj))
        for key, val in (("live_execution_authorized", True), ("model_requests", False),
                         ("prompt_identity", "VERIFIED"), ("media_identity", "VERIFIED"),
                         ("visible_text_is_current_input_proof", True)):
            obj = report()
            obj["diagnostic"]["observation"][key] = val
            with self.assertRaisesRegex(b.BatchError, "CONTRADICTORY_REPORT"):
                r.audit_report(raw(obj))

    def test_review_is_read_only(self):
        from ytresearch import wp5_cli
        import argparse
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "report.json"
            original = raw(report())
            p.write_bytes(original)
            with patch("subprocess.Popen", side_effect=AssertionError("external process")), \
                    patch.object(b, "write_once", side_effect=AssertionError("write")):
                result = r.review(report=p)
                self.assertEqual(p.read_bytes(), original)
                self.assertEqual(result["model_requests"], 0)
                parser = argparse.ArgumentParser()
                wp5_cli.add_parser(parser.add_subparsers())
                args = parser.parse_args(["transcribe", "offline-review", "--report", str(p)])
                self.assertEqual(args.wp5_operation, "offline-review")

    def test_mode_change_within_chunk_rejected_even_when_rehashed(self):
        with tempfile.TemporaryDirectory() as td:
            j = a.FixtureJournal(Path(td), 1)
            a.run_fixture(j, fail_at=(1, "READY_VERIFIED"))
            path = j.root / j.base / "events" / "000002.json"
            obj = json.loads(path.read_bytes())
            evidence = {**obj["evidence"], "mode": "MANUAL"}
            path.write_bytes(b.json_bytes(a.event_body(1, "READY_VERIFIED", obj["previous_sha256"], evidence)))
            with self.assertRaisesRegex(b.BatchError, "MODE_CHANGED"):
                j.scan()


if __name__ == "__main__":
    unittest.main()
