"""WP5 ConPTY fixture tests; no AGY, no provider interaction."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ytresearch import wp5_conpty as c


class ConptyTests(unittest.TestCase):
    def test_overwrite_does_not_retain_prior_output(self):
        raw = b"OLD PROMPT\r\x1b[2KNEW INPUT\x1b[2;1H\x1b[32mMEDIA\x1b[0m"
        self.assertEqual(c.render_fixture(raw, width=20, height=3), ("NEW INPUT", "MEDIA", ""))
        self.assertNotIn("OLD PROMPT", str(c.render_fixture(raw)))
        for invalid in (b"\x1b]52;secret\x07", b"\x1b[?1049h", b"\x1b[", b"\xff", b"x"*81):
            self.assertIsNone(c.render_fixture(invalid))
        self.assertIsNone(c.render_fixture(b"a", width=True))
        self.assertIsNone(c.render_fixture(b"x"*(c.MAX_BYTES+1)))

    @staticmethod
    def worker_result(raw, code=0):
        def worker(*args, **kwargs):
            if raw is not None:
                (Path(kwargs["cwd"]) / "result.json").write_bytes(raw)
            return SimpleNamespace(returncode=code, stdout=b"not the result channel")
        return worker

    def test_worker_evidence_never_grants_live(self):
        good = {"completed": True, "drained": True, "truncated": False,
                "marker_observed": True, "output_bytes": 200, "output_sha256": "a"*64,
                "ready_observed": True, "input_written": True, "ack_written": True,
                "input_hash_observed": True, "pid_observed": True, "wait_result": 0,
                "exit_code": 0, "read_error": 109, "windows_build": 26100, "std_console_mask": 0,
                "child_exit_verified": True, "reader_joined": True, "pseudoconsole_close_returned": True,
                "termination_requested": False, "termination_succeeded": False,
                "handle_close_failures": 0, "input_write_attempts": 1,
                "input_bytes_requested": len(c.FIXED_INPUT)+1, "input_bytes_written": len(c.FIXED_INPUT)+1,
                "ack_write_attempts": 1}
        with patch.object(c, "os", SimpleNamespace(name="nt")), \
                patch("ytresearch.wp5_owned_job.run_worker") as run:
            for bad in ({**good, "marker_observed": False}, {**good, "truncated": True},
                        {**good, "drained": False}, {**good, "output_bytes": 0},
                        {**good, "raw": "private"}, {**good, "completed": 1},
                        {**good, "input_written": False}, {**good, "ack_written": False},
                        {**good, "input_hash_observed": False}, {**good, "pid_observed": False},
                        {**good, "ready_observed": False}, {**good, "wait_result": 258},
                        {**good, "exit_code": 7}, {**good, "read_error": 5},
                        {**good, "std_console_mask": None}, {**good, "std_console_mask": True},
                        {**good, "std_console_mask": 8}, {**good, "child_exit_verified": False},
                        {**good, "reader_joined": False}, {**good, "pseudoconsole_close_returned": False},
                        {**good, "handle_close_failures": 1}, {**good, "termination_requested": True},
                        {**good, "input_write_attempts": 2}, {**good, "input_bytes_written": 3}):
                run.side_effect = self.worker_result(json.dumps(bad).encode())
                self.assertEqual(c.smoke()["status"], c.UNKNOWN)
            run.side_effect = self.worker_result(json.dumps(good).encode())
            result = c.smoke()
            self.assertEqual(result["status"], c.PASS)
            self.assertEqual(result["current_input_identity"], "UNKNOWN")
            self.assertFalse(result["agy_transport_verified"])
            self.assertFalse(result["live_execution_authorized"])
            self.assertEqual(result["model_requests"], 0)
            self.assertEqual(run.call_args.kwargs["scenario"], "success")

    def test_worker_errors_are_classified_without_raw_content(self):
        import subprocess
        with patch.object(c, "os", SimpleNamespace(name="nt")), \
                patch("ytresearch.wp5_owned_job.run_worker") as run:
            for err, reason in ((OSError("private"), "WORKER_PROCESS_UNAVAILABLE"),
                                (subprocess.TimeoutExpired("private", 25), "WORKER_TIMEOUT")):
                run.side_effect = err
                report = c.smoke()
                self.assertEqual(report["reason"], reason)
                self.assertNotIn("private", json.dumps(report))
            run.side_effect = None
            for code, raw, reason in ((1, b"private", "WORKER_NONZERO_EXIT"),
                                      (0, b"private", "WORKER_INVALID_JSON"),
                                      (0, b"x"*2049, "WORKER_OUTPUT_LIMIT"),
                                      (0, None, "WORKER_RESULT_MISSING")):
                run.side_effect = self.worker_result(raw, code)
                report = c.smoke()
                self.assertEqual(report["reason"], reason)
                self.assertFalse(report["live_execution_authorized"])
                self.assertNotIn("private", json.dumps(report))

    def test_failed_predicates_are_independent_and_redacted(self):
        evidence = {"completed": False, "drained": True, "truncated": False,
                    "marker_observed": True, "output_bytes": 500, "output_sha256": "a"*64,
                    "ready_observed": True, "input_written": False, "ack_written": False,
                    "input_hash_observed": False, "pid_observed": True,
                    "wait_result": 258, "exit_code": 259, "read_error": 109, "windows_build": 26100, "std_console_mask": 7,
                "child_exit_verified": True, "reader_joined": True, "pseudoconsole_close_returned": True,
                "termination_requested": False, "termination_succeeded": False,
                "handle_close_failures": 0, "input_write_attempts": 1,
                "input_bytes_requested": len(c.FIXED_INPUT)+1, "input_bytes_written": len(c.FIXED_INPUT)+1,
                "ack_write_attempts": 1}
        with patch.object(c, "os", SimpleNamespace(name="nt")), \
                patch("ytresearch.wp5_owned_job.run_worker", side_effect=self.worker_result(json.dumps(evidence).encode())):
            report = c.smoke()
        self.assertEqual(report["status"], c.UNKNOWN)
        self.assertEqual(set(report["failed_predicates"]), {
            "COMPLETED_NOT_VERIFIED", "INPUT_WRITTEN_NOT_VERIFIED", "ACK_WRITTEN_NOT_VERIFIED",
            "INPUT_HASH_OBSERVED_NOT_VERIFIED", "CHILD_WAIT_NOT_SIGNALED", "CHILD_EXIT_NONZERO_OR_UNKNOWN"})
        self.assertFalse(report["live_execution_authorized"])

    def test_native_error_is_classified(self):
        with patch.object(c, "os", SimpleNamespace(name="nt")), \
                patch("ytresearch.wp5_owned_job.run_worker", side_effect=self.worker_result(b'{"native_error":"DRAIN_TIMEOUT"}')):
            self.assertEqual(c.smoke()["reason"], "NATIVE_DRAIN_TIMEOUT")

    def test_fixed_child_protocol_and_hash(self):
        inputs = iter([c.FIXED_INPUT.decode("ascii"), c.FIXED_ACK.decode("ascii")])
        output = []
        code = c._fixture_exchange(lambda: next(inputs), lambda text: not output.append(text), 123, 0)
        self.assertEqual(code, 0)
        self.assertEqual(output[0], c.READY.decode("ascii") + "\r\n")
        self.assertIn(c.INPUT_DIGEST.decode("ascii"), output[1])
        self.assertIn("WP5_PID_123_END", output[1])
        self.assertIn("WP5_STD_CONSOLE_0_END", output[1])
        self.assertIn(c.MARKER.decode("ascii"), output[1])

    def test_fixed_child_stage_failures_do_not_retry(self):
        from unittest.mock import Mock
        good_input, good_ack = c.FIXED_INPUT.decode("ascii"), c.FIXED_ACK.decode("ascii")
        for reads, writes, code, read_count, write_count in (
            ([], [False], 14, 0, 1),
            ([None], [True], 15, 1, 1),
            (["wrong"], [True], 16, 1, 1),
            ([good_input], [True, False], 17, 1, 2),
            ([good_input, None], [True, True], 18, 2, 2),
            ([good_input, "wrong"], [True, True], 19, 2, 2),
            ([good_input, good_ack], [True, True], 0, 2, 2),
        ):
            with self.subTest(code=code):
                read, write = Mock(side_effect=reads), Mock(side_effect=writes)
                self.assertEqual(c._fixture_exchange(read, write, 123, 7), code)
                self.assertEqual(read.call_count, read_count)
                self.assertEqual(write.call_count, write_count)

    def test_native_fault_reducer_rejects_cleanup_or_retry(self):
        e = {"completed": False, "drained": True, "truncated": False,
             "marker_observed": False, "output_bytes": 100, "output_sha256": "a"*64,
             "ready_observed": True, "input_written": False, "ack_written": False,
             "input_hash_observed": False, "pid_observed": False, "wait_result": 258,
             "exit_code": 1, "read_error": 109, "windows_build": 26100, "std_console_mask": None,
             "child_exit_verified": True, "reader_joined": True, "pseudoconsole_close_returned": True,
             "termination_requested": True, "termination_succeeded": True,
             "handle_close_failures": 0, "input_write_attempts": 1,
             "input_bytes_requested": len(c.FIXED_INPUT)+1, "input_bytes_written": 3,
             "ack_write_attempts": 0}
        self.assertTrue(c.fault_verified("partial_input", e))
        self.assertFalse(c.fault_verified("timeout", e))
        for bad in ({**e, "child_exit_verified": False}, {**e, "reader_joined": False},
                    {**e, "handle_close_failures": 1}, {**e, "input_write_attempts": 2},
                    {**e, "termination_succeeded": False}, {**e, "input_bytes_written": 2}):
            self.assertFalse(c.fault_verified("partial_input", bad))
        closed = {**e, "input_bytes_written": 0, "wait_result": 0, "closed_input_write_error": 232}
        self.assertTrue(c.fault_verified("closed_input", closed))
        for error in (0, 5, 6, 995, True):
            self.assertFalse(c.fault_verified("closed_input", {**closed, "closed_input_write_error": error}))
        self.assertFalse(c.fault_verified("partial_input", closed))
        with self.assertRaises(ValueError):
            c.smoke("arbitrary")

    @unittest.skipUnless(os.name == "nt", "Windows native API only")
    def test_native_fault_matrix_never_authorizes(self):
        for scenario in c.FAULT_SCENARIOS:
            with self.subTest(scenario=scenario):
                report = c.smoke(scenario)
                print("WP5_CONPTY_FAULT_EVIDENCE=" + json.dumps(
                    {"scenario": scenario, "report": report}, sort_keys=True), flush=True)
                self.assertEqual(report["status"], c.UNKNOWN)
                self.assertFalse(report["live_execution_authorized"])
                self.assertEqual(report["model_requests"], 0)
                # The expected fault and cleanup must be observed on the CI
                # Windows host. No downgrade to a success if evidence is missing.
                self.assertTrue(report.get("fault_verified"), scenario)

    @unittest.skipUnless(os.name == "nt", "Windows native API only")
    def test_native_smoke_is_bounded_and_does_not_authorize(self):
        # CI hosts may not expose ConPTY; record UNKNOWN rather than asserting
        # provider/UI capability from a synthetic transport.
        report = c.smoke()
        print("WP5_CONPTY_SYNTHETIC_STATUS=" + report["status"] + ":" + report["reason"], flush=True)
        print("WP5_CONPTY_SYNTHETIC_EVIDENCE=" + json.dumps(report, sort_keys=True), flush=True)
        self.assertTrue(c.verified_success(report), report["reason"])
        self.assertTrue(report["synthetic_only"])
        self.assertFalse(report["agy_transport_verified"])
        self.assertFalse(report["live_execution_authorized"])
        self.assertEqual(report["model_requests"], 0)


if __name__ == "__main__":
    unittest.main()
