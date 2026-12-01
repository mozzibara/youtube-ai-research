"""No-call structured observation fixtures."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_structured_observer as s

MODEL = "gemini-4-argon-high"


def raw(obj):
    return json.dumps(obj).encode()


class StructuredTests(unittest.TestCase):
    def test_statusline_sink_redacts_and_binds_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            cwd = root / "workspace"
            cwd.mkdir()
            obj = {"version": "1.5.16", "cwd": str(cwd), "session_id": "private-id",
                   "conversation_id": "private-id", "agent_state": "idle",
                   "model": {"id": MODEL, "display_name": "Gemini 4 Argon (High)", "effort": "high"},
                   "sandbox": {"enabled": True}, "transcript_path": "private-path"}
            with patch("subprocess.Popen", side_effect=AssertionError("external process")):
                result = s.capture(root, "workspace", 1, MODEL, raw(obj))
                self.assertEqual(result, s.capture(root, "workspace", 1, MODEL, raw(obj)))
                self.assertTrue(result["cwd_candidate_matches"])
                self.assertTrue(s.compare_candidates(result, result)["same_session_candidate"])
                self.assertFalse(result["live_execution_authorized"])
                self.assertNotIn("private-id", json.dumps(result))
                self.assertNotIn("private-path", json.dumps(result))
                self.assertNotIn(str(cwd), json.dumps(result))
                with self.assertRaises((b.BatchError, b.VerbatimError, OSError)):
                    s.capture(root, "workspace", 1, MODEL, raw({**obj, "agent_state": "working"}))
                (root / "wp4-production").mkdir()
                with self.assertRaisesRegex(b.BatchError, "ISOLATED"):
                    s.capture(root, "workspace", 2, MODEL, raw(obj))

    def test_acp_capability_and_session_are_not_media_proof(self):
        init = {"jsonrpc": "2.0", "id": 0, "result": {"protocolVersion": 1,
                "agentCapabilities": {"promptCapabilities": {"image": True, "audio": True,
                                                               "embeddedContext": True}}}}
        session = {"jsonrpc": "2.0", "id": 1, "result": {"sessionId": "private-session",
                   "models": {"currentModelId": MODEL}}}
        result = s.acp_review(raw([init, session]), MODEL)
        self.assertEqual(result["phase"], "SESSION_CANDIDATE")
        self.assertEqual(result["model_label_state"], "LABEL_MATCH_CANDIDATE")
        self.assertEqual(result["native_mp4_support"], "UNKNOWN")
        self.assertFalse(result["live_execution_authorized"])
        self.assertNotIn("private-session", json.dumps(result))
        self.assertEqual(s.acp_review(raw([init]), MODEL)["phase"], "INITIALIZED_CANDIDATE")
        for invalid in ([init, {"jsonrpc": "2.0", "method": "session/request_permission", "id": 1}],
                        [init, {**session, "id": True}], [init, session, session],
                        [{**init, "result": {"protocolVersion": 2}}, session],
                        [{**init, "result": {"protocolVersion": 1,
                            "agentCapabilities": {"promptCapabilities": {"audio": 1}}}}]):
            with self.assertRaises(b.BatchError):
                s.acp_review(raw(invalid), MODEL)


if __name__ == "__main__":
    unittest.main()
