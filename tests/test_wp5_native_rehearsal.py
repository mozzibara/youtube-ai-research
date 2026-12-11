"""Native rehearsal integration; test doubles never authorize AGY."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_automation as a
from ytresearch import wp5_conpty as c
from ytresearch import wp5_native_rehearsal as n
from ytresearch.batch_worker_contract import offline_external_call_guard


def report():
    e = {"completed": True, "drained": True, "truncated": False, "marker_observed": True,
         "output_bytes": 281, "output_sha256": "a"*64, "ready_observed": True,
         "input_written": True, "ack_written": True, "input_hash_observed": True,
         "pid_observed": True, "wait_result": 0, "exit_code": 0, "read_error": 109,
         "windows_build": 26100, "std_console_mask": 0, "child_exit_verified": True,
         "reader_joined": True, "pseudoconsole_close_returned": True,
         "termination_requested": False, "termination_succeeded": False,
         "handle_close_failures": 0, "input_write_attempts": 1,
         "input_bytes_requested": len(c.FIXED_INPUT)+1,
         "input_bytes_written": len(c.FIXED_INPUT)+1, "ack_write_attempts": 1}
    return {**c._result(c.PASS, "FIXED_SYNTHETIC_CHILD_ONLY", e),
            "scenario": "success", "child_exit_stage": "COMPLETE"}


class NativeJournalTests(unittest.TestCase):
    def fixture(self, count):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return a.FixtureJournal(Path(tmp.name), count)

    def test_existing_journal_pause_resume_and_no_repeat(self):
        j = self.fixture(12)
        with offline_external_call_guard(), patch.object(c, "smoke", side_effect=lambda _: report()) as run:
            first = n._run(j, pause_after=6)
            self.assertEqual(first["status"], "PAUSED_AT_SETTLEMENT")
            self.assertEqual((first["reserved"], first["settled"], first["remaining"]), (6, 6, 6))
            second = n._run(a.FixtureJournal(j.root, 12))
            self.assertEqual((second["reserved"], second["settled"], second["remaining"]), (12, 12, 0))
            self.assertEqual(n._run(j)["native_attempts_this_run"], 0)
            self.assertEqual(run.call_count, 12)
        self.assertFalse(second["production_ledger_modified"])
        self.assertFalse(second["live_execution_authorized"])

    def test_failed_native_result_consumes_and_blocks(self):
        j = self.fixture(3)
        bad = c._result(c.UNKNOWN, "WORKER_TIMEOUT")
        with offline_external_call_guard(), patch.object(c, "smoke", side_effect=[report(), bad]) as run:
            first = n._run(j)
            self.assertEqual(first["status"], "STOPPED_CONSUMED_NO_REPLAY")
            self.assertEqual((first["reserved"], first["settled"], first["receipt_count"]), (2, 1, 2))
            self.assertEqual(first["blocking_phase"], "SUBMIT_INTENT")
            self.assertEqual(n._run(j)["status"], "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY")
            self.assertEqual(run.call_count, 2)

    def test_interrupted_intent_consumes_even_without_receipt(self):
        j = self.fixture(2)
        with offline_external_call_guard(), patch.object(c, "smoke") as run:
            first = n._run(j, interrupt_chunk=1)
            self.assertEqual((first["reserved"], first["settled"], first["receipt_count"]), (1, 0, 0))
            self.assertEqual(n._run(j)["native_attempts_this_run"], 0)
            run.assert_not_called()

    def test_missing_or_mutated_receipt_stops_before_next_attempt(self):
        j = self.fixture(2)
        with offline_external_call_guard(), patch.object(c, "smoke", return_value=report()) as run:
            n._run(j, pause_after=1)
            path = j.root / n._receipt_path(j, 1)
            raw = path.read_bytes()
            obj = b.parse_json(raw)
            obj["intent_sha256"] = "0"*64
            path.write_bytes(b.json_bytes(obj))
            with self.assertRaisesRegex(b.BatchError, "RECEIPT_BINDING_MISMATCH"):
                n._run(j)
            path.unlink()
            with self.assertRaisesRegex(b.BatchError, "RECEIPT_COUNT_MISMATCH"):
                n._run(j)
            self.assertEqual(run.call_count, 1)

    def test_interruptions_after_worker_receipt_and_seal(self):
        for stage, count, phase in (("after_worker", 0, "SUBMIT_INTENT"),
                                    ("after_receipt", 1, "SUBMIT_INTENT"),
                                    ("after_seal", 1, "CAPTURED")):
            with self.subTest(stage=stage):
                j = self.fixture(2)
                with offline_external_call_guard(), patch.object(c, "smoke", return_value=report()) as run:
                    first = n._run(j, interrupt_chunk=1, interrupt_stage=stage)
                    self.assertEqual((first["reserved"], first["settled"], first["receipt_count"]), (1, 0, count))
                    self.assertEqual(first["blocking_phase"], phase)
                    self.assertEqual(n._run(j)["native_attempts_this_run"], 0)
                    self.assertEqual(run.call_count, 1)

    def test_receipt_rehash_without_seal_rewrite_is_rejected(self):
        j = self.fixture(2)
        with offline_external_call_guard(), patch.object(c, "smoke", return_value=report()) as run:
            n._run(j, pause_after=1)
            path = j.root / n._receipt_path(j, 1)
            value = b.parse_json(path.read_bytes())
            value["report"]["evidence"]["output_sha256"] = "b"*64
            value["report_sha256"] = b.digest(b.json_bytes(value["report"]))
            path.write_bytes(b.json_bytes(value))
            with self.assertRaisesRegex(b.BatchError, "SETTLEMENT_SEAL_MISMATCH"):
                n._run(j)
            self.assertEqual(run.call_count, 1)

    def test_concurrent_run_is_blocked_before_dispatch(self):
        j = self.fixture(2)
        with n._exclusive_run(j), patch.object(c, "smoke") as run:
            with self.assertRaisesRegex(b.BatchError, "JOURNAL_BUSY"):
                n._run(j)
            run.assert_not_called()

    def test_existing_production_directory_is_refused(self):
        j = self.fixture(1)
        (j.root / "wp4-production").mkdir()
        with patch.object(c, "smoke") as run:
            with self.assertRaisesRegex(b.BatchError, "FIXTURE_ROOT_MUST_BE_ISOLATED"):
                n._run(j)
            run.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "Windows native API only")
    def test_native_sequential_settlement_and_failure_no_replay(self):
        import json
        j = self.fixture(6)
        first = n._run(j, pause_after=2)
        print("WP5_NATIVE_JOURNAL_FIRST=" + json.dumps(first, sort_keys=True), flush=True)
        self.assertEqual((first["reserved"], first["settled"]), (2, 2))
        second = n._run(a.FixtureJournal(j.root, 6), fault="nonzero_exit", fault_chunk=5)
        print("WP5_NATIVE_JOURNAL_FINAL=" + json.dumps(second, sort_keys=True), flush=True)
        self.assertEqual((second["reserved"], second["settled"], second["receipt_count"]), (5, 4, 5))
        self.assertEqual(second["remaining"], 1)
        self.assertEqual(second["status"], "STOPPED_CONSUMED_NO_REPLAY")
        self.assertTrue(second["last_report"]["fault_verified"])
        reopen = n._run(j)
        print("WP5_NATIVE_JOURNAL_REOPEN=" + json.dumps(reopen, sort_keys=True), flush=True)
        self.assertEqual(reopen["native_attempts_this_run"], 0)
