"""Synthetic-only WP4 shared ledger regression tests."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_controller as c
from ytresearch import transcript_workflow as w

FLASH = b.LENGTH_MODEL
ARGON = "gemini-4-argon-high"
REASON = "Synthetic offline failure reviewed and inactive confirmed."


class TranscriptControllerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.live = patch.object(b, "live_job", side_effect=AssertionError("live call forbidden")).start()
        self.gui = patch.object(b, "gui_context", side_effect=AssertionError("GUI forbidden")).start()
        self.addCleanup(patch.stopall)

    def init(self, total=3, models=None):
        return c.initialize(self.root, total, models or {FLASH: total})

    def plan(self, name="fixture-a", n=2, model=FLASH, cap=None):
        return c.fixture_plan(self.root, name, n * 300000, "efficiency", model, cap or n)

    def run_plan(self, pid, n=1, **kw):
        return c.run_rehearsal(self.root, pid, n, **kw)

    def budget(self):
        return c.budget_status(self.root)

    def review(self, pid, index=1):
        return c.review_failure(self.root, pid, index, actor="test", reason=REASON,
                                confirmed_inactive=True)

    def test_shared_global_cap_and_idempotent_policy(self):
        self.init()
        a = self.plan()
        z = self.plan("fixture-b")
        self.run_plan(a)
        self.run_plan(z)
        self.run_plan(a)
        self.assertEqual(self.budget()["states"], {"CAPTURED": 3})
        self.assertEqual(self.budget()["remaining_calls"], 0)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_GLOBAL_CAP"):
            self.run_plan(z)
        self.assertEqual(self.init()["consumed_or_reserved_calls"], 3)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_POLICY_FROZEN"):
            self.init(4)
        self.live.assert_not_called()
        self.gui.assert_not_called()

    def test_model_cap_and_explicit_alternative(self):
        self.init(3, {FLASH: 1, ARGON: 2})
        a = self.plan()
        z = self.plan("fixture-b", model=ARGON)
        self.run_plan(a)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_MODEL_CAP"):
            self.run_plan(a)
        self.run_plan(z, 2)
        self.assertEqual(self.budget()["per_model"][FLASH]["remaining"], 0)
        self.assertEqual(self.budget()["per_model"][ARGON]["remaining"], 0)

    def test_changing_plan_cap_does_not_create_duplicate_slot(self):
        self.init(4)
        a = self.plan(cap=2)
        z = self.plan(cap=3)
        self.assertNotEqual(a, z)
        self.run_plan(a)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_DUPLICATE_INPUT"):
            self.run_plan(z)
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 1)

    def test_capture_recovery_after_crash_no_second_claim(self):
        self.init()
        a = self.plan()
        z = self.plan("fixture-b")
        with self.assertRaisesRegex(b.BatchError, "WP4_INJECTED_AFTER_CAPTURE"):
            self.run_plan(a, fault="AFTER_CAPTURE")
        self.assertEqual(self.budget()["states"], {"RESERVED": 1})
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_UNRESOLVED_ATTEMPT"):
            self.run_plan(z)
        with self.assertRaisesRegex(b.BatchError, "WP4_CONTROLLER_RECOVER_RECEIPT_FIRST"):
            self.review(a)
        self.assertEqual(c.settle_archive(self.root, a, 1), "CAPTURED")
        self.assertEqual(c.settle_archive(self.root, a, 1), "CAPTURED")
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 1)
        r = self.run_plan(a)
        self.assertEqual(r["simulated_attempts"], [{"chunk_index": 2, "state": "CAPTURED"}])

    def test_reserve_before_claim_crash_is_not_refunded(self):
        self.init()
        a = self.plan()
        with self.assertRaisesRegex(b.BatchError, "WP4_INJECTED_AFTER_RESERVE"):
            self.run_plan(a, fault="AFTER_RESERVE")
        with self.assertRaisesRegex(b.BatchError, "WP4_CONTROLLER_NO_RECOVERABLE_RECEIPT"):
            c.settle_archive(self.root, a, 1)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_UNRESOLVED_ATTEMPT"):
            self.run_plan(a)
        with self.assertRaisesRegex(b.BatchError, "INACTIVE_CONFIRMATION"):
            c.review_failure(self.root, a, 1, actor="test", reason=REASON, confirmed_inactive=False)
        self.review(a)
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 1)
        r = self.run_plan(a)
        self.assertEqual(r["simulated_attempts"][0]["chunk_index"], 2)
        self.assertEqual(self.budget()["states"], {"CAPTURED": 1, "REVIEWED_FAILURE": 1})

    def test_timeout_and_invalid_capture_keep_budget_and_block_all_plans(self):
        self.init(4)
        a = self.plan()
        z = self.plan("fixture-b")
        first = self.run_plan(a, 2, outcomes=["TIMEOUT", "SUCCESS"])
        self.assertEqual(first["simulated_attempts"], [{"chunk_index": 1, "state": "UNKNOWN"}])
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_UNRESOLVED_ATTEMPT"):
            self.run_plan(z)
        self.review(a)
        second = self.run_plan(z, 2, outcomes=["INVALID", "SUCCESS"])
        self.assertEqual(second["simulated_attempts"], [{"chunk_index": 1, "state": "INVALID"}])
        self.assertEqual(c.settle_archive(self.root, z, 1), "INVALID")
        self.review(z)
        self.assertEqual(self.budget()["remaining_calls"], 2)
        self.assertEqual(self.run_plan(a)["simulated_attempts"][0]["chunk_index"], 2)
        self.assertEqual(self.run_plan(z)["simulated_attempts"][0]["chunk_index"], 2)
        self.assertEqual(self.budget()["remaining_calls"], 0)

    def test_rate_limit_global_pause_cooldown_and_review(self):
        self.init()
        a = self.plan()
        z = self.plan("fixture-b")
        r = self.run_plan(a, outcomes=["RATE_LIMIT"], now=100)
        self.assertEqual(r["simulated_attempts"][0]["state"], "RATE_LIMITED")
        self.assertTrue(self.budget()["paused"])
        self.assertEqual(self.budget()["retry_not_before_epoch"], 160)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_RATE_PAUSED"):
            self.run_plan(z)
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_UNRESOLVED_ATTEMPT"):
            c.resume_rate(self.root, actor="test", reason=REASON, now=160)
        self.review(a)
        with self.assertRaisesRegex(b.BatchError, "COOLDOWN"):
            c.resume_rate(self.root, actor="test", reason=REASON, now=159)
        self.assertFalse(c.resume_rate(self.root, actor="test", reason=REASON, now=160)["paused"])
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 1)
        self.run_plan(z)
        self.assertEqual(self.budget()["remaining_calls"], 1)

    def test_concurrent_global_reservation_has_one_winner(self):
        self.init()
        a = self.plan()
        z = self.plan("fixture-b")
        def reserve(pid):
            try:
                return c.reserve_next(self.root, pid)["plan_id"]
            except b.BatchError as exc:
                return str(exc)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, [a, z]))
        self.assertEqual(sum(x in (a, z) for x in results), 1)
        self.assertIn("WP4_SHARED_UNRESOLVED_ATTEMPT", results)
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 1)

    def test_tampered_capture_and_untracked_claim_block(self):
        self.init()
        a = self.plan()
        z = self.plan("fixture-b")
        self.run_plan(a)
        _, rows = c.fixture_bindings(self.root, a)
        raw = self.root / rows[0]["base"] / "j01/response.txt"
        raw.write_bytes(b"tampered")
        with self.assertRaisesRegex(b.BatchError, "CAPTURE_HASH_MISMATCH"):
            self.run_plan(a)
        raw.write_bytes(c.RESPONSE)
        _, rows = c.fixture_bindings(self.root, z)
        b.claim(self.root, rows[0]["base"], rows[0]["job"])
        with self.assertRaisesRegex(b.BatchError, "WP4_CONTROLLER_UNTRACKED_CLAIM"):
            self.run_plan(z)

    def test_other_plan_corruption_and_untracked_claim_stop_every_plan(self):
        self.init(4)
        a = self.plan()
        z = self.plan("fixture-b")
        self.run_plan(a)
        _, rows = c.fixture_bindings(self.root, a)
        raw = self.root / rows[0]["base"] / "j01/response.txt"
        raw.write_bytes(b"tampered")
        with self.assertRaisesRegex(b.BatchError, "CAPTURE_HASH_MISMATCH"):
            self.run_plan(z)
        raw.write_bytes(c.RESPONSE)
        b.claim(self.root, rows[1]["base"], rows[1]["job"])
        with self.assertRaisesRegex(b.BatchError, "WP4_CONTROLLER_UNTRACKED_CLAIM"):
            self.run_plan(z)
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 1)

    def test_review_and_recovery_block_while_controller_active(self):
        self.init()
        a = self.plan()
        with self.assertRaisesRegex(b.BatchError, "WP4_INJECTED_AFTER_RESERVE"):
            self.run_plan(a, fault="AFTER_RESERVE")
        with c.controller_lock(self.root):
            with self.assertRaises(FileExistsError):
                self.review(a)
            with self.assertRaises(FileExistsError):
                c.settle_archive(self.root, a, 1)
            with self.assertRaises(FileExistsError):
                c.resume_rate(self.root, actor="test", reason=REASON, now=100)
        self.assertEqual(self.budget()["states"], {"RESERVED": 1})

    def test_synthetic_receipts_cannot_become_production_export(self):
        self.init()
        a = self.plan()
        self.run_plan(a)
        with self.assertRaisesRegex(b.BatchError, "UNSETTLED_OR_NONLIVE_CAPTURE_NO_RETRY"):
            w.export(self.root, a)
        result = self.run_plan(a)
        self.assertFalse(result["production_transcript_approved"])
        self.assertEqual(result["model_requests"], 0)
        self.assertNotIn("synthetic offline fixture only", json.dumps(result))

    def test_real_plan_refused_and_deleted_ledger_not_recreated(self):
        self.init()
        plan = w.make_plan("a"*64, 300000, 300000, "efficiency", FLASH, 1)
        pid = w.plan_id(plan)
        b.write_once(self.root, w.base_for(pid) / "plan.json", b.json_bytes(plan))
        with self.assertRaisesRegex(b.BatchError, "WP4_SYNTHETIC_FIXTURE_REQUIRED"):
            self.run_plan(pid)
        self.assertEqual(self.budget()["consumed_or_reserved_calls"], 0)
        c.db_path(self.root).unlink()
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_INITIALIZATION_INCOMPLETE_NO_RESET"):
            self.init()
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_LEDGER_MISSING_NO_RESET"):
            self.budget()

    def test_policy_and_db_tampering_fail_closed(self):
        self.init()
        path = self.root / c.BASE / "policy.json"
        original = path.read_bytes()
        path.write_bytes(b.json_bytes(c.policy(4, {FLASH: 4})))
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_POLICY_MISMATCH"):
            self.budget()
        path.write_bytes(original)
        with closing(sqlite3.connect(c.db_path(self.root))) as db:
            with db:
                db.execute("UPDATE policy SET sha='tampered'")
        with self.assertRaisesRegex(b.BatchError, "WP4_SHARED_POLICY_MISMATCH"):
            self.budget()

    def test_archive_preview_counts_existing_claims_across_plans(self):
        # No rehearsal ledger. Existing valid bindings are used; capture
        # verification is injected only for this synthetic test case.
        a = self.plan()
        z = self.plan("fixture-b")
        before = c.archive_preview(self.root, z, 3, {FLASH: 3}, 2)
        self.assertEqual(before["observed_reserved_claims"], 0)
        self.assertEqual(len(before["proposed_batches"]), 2)
        self.assertFalse(before["reservation_created"])
        _, rows = c.fixture_bindings(self.root, a)
        b.claim(self.root, rows[0]["base"], rows[0]["job"])
        blocked = c.archive_preview(self.root, z, 3, {FLASH: 3}, 2)
        self.assertEqual(blocked["observed_reserved_claims"], 1)
        self.assertEqual(blocked["next_action"], "RECOVER_OR_REVIEW_EXISTING_CLAIM_FIRST")
        self.assertEqual(blocked["proposed_batches"], [])
        b.capture(self.root, rows[0]["base"], rows[0]["job"], c.RESPONSE, 0,
                  source="SESSION_TRACE_PILOT")
        with patch.object(b, "completed_live_job", return_value={}):
            limited = c.archive_preview(self.root, z, 2, {FLASH: 2}, 2)
            self.assertEqual(limited["next_action"], "SHARED_BUDGET_INSUFFICIENT")
            self.assertEqual(limited["remaining_total_calls"], 1)
            ok = c.archive_preview(self.root, z, 2, {FLASH: 2}, 1)
            self.assertEqual(ok["next_action"], "AWAIT_SEPARATE_LIVE_AUTHORIZATION")
            self.assertEqual(len(ok["proposed_batches"]), 1)
            self.assertFalse(ok["live_execution_authorized"])
            self.assertFalse(ok["reservation_created"])
        self.assertFalse(c.db_path(self.root).exists())
        self.live.assert_not_called()

    def test_archive_preview_duplicate_input_and_synthetic_ledger_fence(self):
        a = self.plan(cap=2)
        z = self.plan(cap=3)
        _, rows = c.fixture_bindings(self.root, a)
        b.claim(self.root, rows[0]["base"], rows[0]["job"])
        b.capture(self.root, rows[0]["base"], rows[0]["job"], c.RESPONSE, 0,
                  source="SESSION_TRACE_PILOT")
        with patch.object(b, "completed_live_job", return_value={}):
            result = c.archive_preview(self.root, z, 3, {FLASH: 3}, 2)
            self.assertEqual(result["next_action"], "DUPLICATE_INPUT_REVIEW_REQUIRED")
            self.assertEqual(result["duplicate_target_chunks"], [1])
            self.assertEqual(result["proposed_batches"], [])
        self.init()
        with self.assertRaisesRegex(b.BatchError, "WP4_REHEARSAL_LEDGER_NOT_PRODUCTION_AUTHORITY"):
            c.archive_preview(self.root, z, 3, {FLASH: 3}, 1)

    def test_standalone_validation(self):
        result = c.validate()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["model_requests"], 0)
        self.assertFalse(result["live_execution_authorized"])


if __name__ == "__main__":
    unittest.main()
