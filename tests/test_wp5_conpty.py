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
                "marker_observed": True, "output_bytes": 200, "output_sha256": "a"*64}
        with patch.object(c, "os", SimpleNamespace(name="nt")), \
                patch.object(c.subprocess, "run") as run:
            for bad in ({**good, "marker_observed": False}, {**good, "truncated": True},
                        {**good, "drained": False}, {**good, "output_bytes": 0},
                        {**good, "raw": "private"}, {**good, "completed": 1}):
                run.side_effect = self.worker_result(json.dumps(bad).encode())
                self.assertEqual(c.smoke()["status"], c.UNKNOWN)
            run.side_effect = self.worker_result(json.dumps(good).encode())
            result = c.smoke()
            self.assertEqual(result["status"], c.PASS)
            self.assertEqual(result["current_input_identity"], "UNKNOWN")
            self.assertFalse(result["agy_transport_verified"])
            self.assertFalse(result["live_execution_authorized"])
            self.assertEqual(result["model_requests"], 0)
            self.assertEqual(run.call_args.args[0][-1], "--worker")
            self.assertEqual(run.call_args.kwargs["timeout"], 25)

    def test_worker_errors_are_classified_without_raw_content(self):
        import subprocess
        with patch.object(c, "os", SimpleNamespace(name="nt")), \
                patch.object(c.subprocess, "run") as run:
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

    @unittest.skipUnless(os.name == "nt", "Windows native API only")
    def test_native_smoke_is_bounded_and_does_not_authorize(self):
        # CI hosts may not expose ConPTY; record UNKNOWN rather than asserting
        # provider/UI capability from a synthetic transport.
        report = c.smoke()
        print("WP5_CONPTY_SYNTHETIC_STATUS=" + report["status"] + ":" + report["reason"], flush=True)
        self.assertIn(report["status"], (c.PASS, c.UNKNOWN))
        self.assertTrue(report["synthetic_only"])
        self.assertFalse(report["agy_transport_verified"])
        self.assertFalse(report["live_execution_authorized"])
        self.assertEqual(report["model_requests"], 0)


if __name__ == "__main__":
    unittest.main()
