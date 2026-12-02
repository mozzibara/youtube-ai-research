"""Fail-closed aggregation: synthetic dictionaries never authorize live operation."""
import unittest

from ytresearch import wp5_ci_acceptance as c


class CiAcceptanceTests(unittest.TestCase):
    def test_missing_native_evidence_cannot_pass(self):
        report = c.reduce_evidence({}, windows=True)
        self.assertFalse(report["required_platform_evidence_complete"])
        self.assertFalse(any(report["checks"].values()))
        self.assertEqual(report["OFFLINE_IMPLEMENTATION_COMPLETE"], "REQUIRED_SCOPE_IMPLEMENTED_UNVERIFIED")
        self.assertEqual(report["offline_scope_exit"], "PENDING_EXACT_FULL_CI")
        self.assertEqual(report["OFFLINE_REGRESSION_VERIFIED"], "UNKNOWN")
        self.assertFalse(report["LIVE_EXECUTION_AUTHORIZED"])
        self.assertFalse(report["RELEASE_READY"])

    def test_duplicate_and_invalid_scenarios(self):
        self.assertEqual(c._exact_map([{"stage": "a"}, {"stage": "a"}], "stage", ("a", "b")), {})
        self.assertEqual(c._exact_map([{"stage": []}], "stage", ("a",)), {})
        self.assertFalse(c._crashes_ok([], True))
        self.assertFalse(c._ledger_ok({"native_attempts": 2}))

    def test_parent_handle_scope(self):
        good = {"synthetic_only": True, "live_execution_authorized": False, "model_requests": 0,
                "scope": "CURRENT_PARENT_ONLY", "before": 10, "samples": [10]*8, "delta": 0}
        self.assertTrue(c._handles_ok(good))
        self.assertFalse(c._handles_ok({**good, "samples": [13]*8, "delta": 3}))
        self.assertFalse(c._handles_ok({**good, "scope": "GLOBAL"}))
        self.assertFalse(c._handles_ok({**good, "model_requests": False}))
