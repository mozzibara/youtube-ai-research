"""Native Job Object and actual broken anonymous Pipe evidence."""
import json
import os
import unittest

from ytresearch import wp5_owned_job as j


@unittest.skipUnless(os.name == "nt", "Windows native API only")
class OwnedJobTests(unittest.TestCase):
    def test_worker_kill_and_watchdog(self):
        for scenario in ("force_worker", "watchdog"):
            with self.subTest(scenario=scenario):
                e = j.lifecycle_probe(scenario)
                print("WP5_OWNED_JOB_EVIDENCE=" + json.dumps(e, sort_keys=True), flush=True)
                for key in ("worker_job_member", "child_job_member", "job_limit_readback",
                            "worker_exit_verified", "child_exit_verified", "job_close_returned"):
                    self.assertIs(e[key], True, key)
                self.assertIs(e["worker_force_terminated"], scenario == "force_worker")
                self.assertIs(e["watchdog_timeout_observed"], scenario == "watchdog")
                self.assertEqual(e["handle_close_failures"], 0)
                self.assertIs(e["console_server_cleanup_verified"], False)
                self.assertIs(e["live_execution_authorized"], False)
                self.assertEqual(e["model_requests"], 0)

    def test_real_broken_pipe(self):
        e = j.broken_pipe_probe()
        print("WP5_BROKEN_PIPE_EVIDENCE=" + json.dumps(e, sort_keys=True), flush=True)
        self.assertIs(e["write_ok"], False)
        self.assertIn(e["write_error"], j.PIPE_CLOSURE_ERRORS)
        self.assertEqual(e["write_error_name"], j.PIPE_CLOSURE_ERRORS[e["write_error"]])
        self.assertEqual(e["requested"], len(b"wp5-fixed-pipe"))
        self.assertEqual(e["written"], 0)
        self.assertEqual(e["attempts"], 1)
        self.assertIs(e["handle_cleanup_verified"], True)
        self.assertIs(e["live_execution_authorized"], False)


    def test_job_attribute_failure_never_creates_or_resumes_worker(self):
        from unittest.mock import patch
        import tempfile
        real = j._apis()
        calls = []
        def api(name, *signature):
            if name == "UpdateProcThreadAttribute":
                return lambda *args: False
            if name in ("CreateProcessW", "ResumeThread"):
                def forbidden(*args):
                    calls.append(name)
                    raise AssertionError("uncontained execution")
                return forbidden
            return real(name, *signature)
        with tempfile.TemporaryDirectory() as tmp, patch.object(j, "_apis", return_value=api):
            with self.assertRaisesRegex(OSError, "JOB_ATTRIBUTE_SET"):
                j.run_worker(cwd=tmp, scenario="success")
        self.assertEqual(calls, [])
        print("WP5_JOB_DENIED_EVIDENCE=" + json.dumps({"scenario": "injected_job_attribute_failure",
              "create_or_resume_calls": len(calls), "synthetic_only": True,
              "live_execution_authorized": False, "model_requests": 0}), flush=True)

    def test_repeated_parent_handle_count(self):
        from ytresearch import wp5_conpty as c
        self.assertTrue(c.verified_success(c.smoke()))
        before = j.current_handle_count()
        counts = []
        for _ in range(8):
            self.assertTrue(c.verified_success(c.smoke()))
            counts.append(j.current_handle_count())
        delta = counts[-1] - before
        print("WP5_PARENT_HANDLE_EVIDENCE=" + json.dumps({"before": before, "samples": counts,
              "delta": delta, "scope": "CURRENT_PARENT_ONLY", "synthetic_only": True,
              "live_execution_authorized": False, "model_requests": 0}), flush=True)
        self.assertLessEqual(max(counts) - before, 2)
