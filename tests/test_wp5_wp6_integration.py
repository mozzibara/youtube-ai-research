"""Integrated synthetic transport, callback and media acquisition tests."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w
from ytresearch import wp5_structured_observer as s
from ytresearch import wp6_acquisition as a
from ytresearch import wp6_workspace as x

MODEL = "gemini-4-argon-high"
VID = "Tst00000001"


class IntegratedOfflineTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()

    def test_acp_fixture_protocol_no_prompt_or_external_process(self):
        states = {"success": "SESSION_CANDIDATE", "initialize_error": "INITIALIZE_ERROR",
                  "version_mismatch": "UNSUPPORTED_PROTOCOL", "session_error": "SESSION_ERROR",
                  "permission_request": "SYNTHETIC_PROTOCOL_BLOCKED",
                  "wrong_id": "SYNTHETIC_PROTOCOL_BLOCKED",
                  "malformed": "SYNTHETIC_PROTOCOL_BLOCKED", "timeout": "SYNTHETIC_TIMEOUT"}
        with patch("subprocess.Popen", side_effect=AssertionError("external process")):
            for scenario, expected in states.items():
                result = s.synthetic_exchange(MODEL, scenario)
                self.assertEqual(result["status"], expected)
                self.assertTrue(set(result["methods"]) <= {"initialize", "session/new"})
                self.assertFalse(result["live_execution_authorized"])
                self.assertEqual(result["real_rpc_requests"], 0)

    def test_statusline_draft_and_callback_capacity(self):
        (self.root/"workspace").mkdir()
        result = s.callback_draft(self.root, "workspace", MODEL)
        folder = self.root/"wp5-statusline-drafts"/result["draft_sha256"]
        settings = json.loads((folder/"settings-draft.json").read_bytes())
        self.assertFalse(settings["statusLine"]["enabled"])
        compile((folder/"callback.py").read_text(encoding="utf-8"), "fixture", "exec")
        obj = {"version":"1.5.16", "cwd":str(self.root/"workspace"), "agent_state":"idle"}
        with patch.object(s, "MAX_SLOTS", 2):
            self.assertEqual(s.capture_next(self.root, "workspace", MODEL, b.json_bytes(obj))["status"],
                             "CANDIDATE_CAPTURED")
            self.assertEqual(s.capture_next(self.root, "workspace", MODEL,
                             b.json_bytes({**obj, "email":"ignored"}))["status"], "CANDIDATE_UNCHANGED")
            self.assertEqual(s.capture_next(self.root, "workspace", MODEL,
                             b.json_bytes({**obj, "agent_state":"working"}))["status"], "CANDIDATE_CAPTURED")
            self.assertEqual(s.capture_next(self.root, "workspace", MODEL,
                             b.json_bytes({**obj, "agent_state":"error"}))["status"], "CALLBACK_CAPACITY_REACHED")

    def test_acquisition_no_implicit_network_then_synthetic_end_to_end(self):
        preview = a.plan(self.root, VID)
        key = preview["acquisition_sha256"]
        with patch.object(a.subprocess, "run") as run:
            with self.assertRaisesRegex(b.BatchError, "CONFIRMATION"):
                a.acquire(self.root, key)
            run.assert_not_called()
        def downloader(cmd, **kw):
            self.assertIn("--ignore-config", cmd)
            self.assertIn("--no-playlist", cmd)
            (kw["cwd"]/"source.mp4").write_bytes(b"synthetic media")
            return SimpleNamespace(returncode=0, stdout=VID.encode()+b"\n")
        with patch.object(a.importlib.util, "find_spec", return_value=object()), \
                patch.object(a.subprocess, "run", side_effect=downloader) as run, \
                patch.object(w, "probe_source", return_value=300001):
            acquired = a.acquire(self.root, key, confirmed=True)
            self.assertEqual(run.call_count, 1)
            reused = a.acquire(self.root, key)
            self.assertEqual(run.call_count, 1)
            self.assertFalse(reused["network_download_performed"])
            plan = x.prepare(self.root, self.root, video=VID, manifest=acquired["manifest"])
            self.assertEqual(plan["planned_chunks"], 2)
        queue = x.queue_plan(self.root, [plan["plan_id"]])
        self.assertEqual(x.queue_status(self.root, queue["queue_sha256"])["totals"]["planned_chunks"], 2)
        export = x.export(self.root, plan["plan_id"])
        self.assertEqual(x.verify_export(self.root, plan["plan_id"], export["bundle_sha256"])["verified_artifacts"], 5)
        self.assertEqual(export["missing_or_noncomplete_span_ms"], 300001)
        self.assertFalse((self.root/"wp4-production").exists())

    def test_failed_acquisition_keeps_intent_no_retry(self):
        key = a.plan(self.root, VID)["acquisition_sha256"]
        with patch.object(a.importlib.util, "find_spec", return_value=object()), \
                patch.object(a.subprocess, "run", return_value=SimpleNamespace(returncode=1, stdout=b"")) as run:
            with self.assertRaisesRegex(b.BatchError, "NO_REPLAY"):
                a.acquire(self.root, key, confirmed=True)
            with self.assertRaises(FileExistsError):
                a.acquire(self.root, key, confirmed=True)
            self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
