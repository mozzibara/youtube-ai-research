"""Owned terminal fixture: no AGY, no native dispatch or private data."""
from concurrent.futures import ThreadPoolExecutor
import unittest

from ytresearch import wp5_terminal_rehearsal as t


class TerminalRehearsalTests(unittest.TestCase):
    def test_all_fixed_scenarios_fail_closed(self):
        before = {"prepare_failure", "session_changed", "process_changed",
                  "input_changed", "approval_denied", "approval_wrong",
                  "lock_lost", "cancel_before_reserve"}
        for scenario in t.SCENARIOS:
            with self.subTest(scenario=scenario):
                result = t.rehearse(scenario)
                self.assertFalse(result["live_execution_authorized"])
                self.assertFalse(result["native_conpty_exercised"])
                self.assertFalse(result["actual_approval_created"])
                self.assertFalse(result["actual_reservation_created"])
                self.assertFalse(result["replay_authorized"])
                self.assertEqual(result["model_requests"], 0)
                if scenario in ("success", "duplicate_submit"):
                    self.assertEqual(result["state"], "SYNTHETIC_SETTLED")
                    self.assertEqual(result["synthetic_settled"], 1)
                    self.assertEqual(result["response_sha256"], t._sha(t.RESPONSE))
                elif scenario in before:
                    self.assertEqual(result["state"], "STOPPED_BEFORE_RESERVATION")
                    self.assertEqual(result["synthetic_reserved"], 0)
                    self.assertEqual(result["synthetic_writes"], 0)
                else:
                    self.assertEqual(result["state"], "STOPPED_CONSUMED_NO_REPLAY")
                    self.assertEqual(result["synthetic_reserved"], 1)
                    self.assertEqual(result["synthetic_settled"], 0)
                expected = 0 if scenario in before | {"cancel_after_reserve", "reservation_wrong"} else 1
                self.assertEqual(result["synthetic_attempts"], expected)
                self.assertEqual(result["synthetic_writes"], expected)

    def test_no_write_before_reservation(self):
        run = t._Fixture("success")
        for _ in range(2):
            with self.assertRaises(t._Stopped):
                run.submit("0"*64)
        self.assertEqual(run.writes, 0)
        self.assertEqual(run.attempts, 0)
        self.assertEqual(run.state, "NEW")

    def test_concurrent_submit_has_one_writer(self):
        run = t._Fixture("success")
        reservation = run.reserve(run.approve(run.prepare(), True))
        def submit(_):
            try:
                run.submit(reservation)
                return True
            except t._Stopped:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(submit, range(20))), 1)
        self.assertEqual((run.attempts, run.writes, run.settled), (1, 1, 1))

    def test_partial_write_never_retried(self):
        run = t._Fixture("partial_write")
        reservation = run.reserve(run.approve(run.prepare(), True))
        for _ in range(2):
            with self.assertRaises(t._Stopped):
                run.submit(reservation)
        self.assertEqual((run.reserved, run.attempts, run.writes, run.settled), (1, 1, 1, 0))

    def test_post_reservation_binding_change_preserves_slot(self):
        run = t._Fixture("success")
        reservation = run.reserve(run.approve(run.prepare(), True))
        run.process = "changed"
        with self.assertRaises(t._Stopped):
            run.submit(reservation)
        self.assertEqual(run.state, "STOPPED_CONSUMED_NO_REPLAY")
        self.assertEqual((run.reserved, run.writes), (1, 0))

    def test_unknown_scenario_rejected(self):
        with self.assertRaises(ValueError):
            t.rehearse("real")
