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
        self.assertEqual(e["write_error"], 109)
        self.assertEqual(e["written"], 0)
        self.assertEqual(e["attempts"], 1)
        self.assertIs(e["handle_cleanup_verified"], True)
        self.assertIs(e["live_execution_authorized"], False)
