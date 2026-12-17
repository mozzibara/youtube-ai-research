"""Supplied PreInvocation payloads and direct Python callback only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ytresearch import research_batch as b
from ytresearch import wp5_preinvoke_guard as g

MODEL = "gemini-4-carbon-high"


class PreInvocationGuardTests(unittest.TestCase):
    def test_disabled_draft_and_callback_always_terminates(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            cwd = root / "workspace"
            cwd.mkdir()
            result = g.draft(root, "workspace", MODEL)
            folder = root / "wp5-preinvocation-drafts" / result["draft_sha256"]
            fragment = json.loads((folder / "hooks-draft.json").read_bytes())
            self.assertFalse(fragment["wp5-diagnostic-terminate-only"]["enabled"])
            self.assertFalse((cwd / ".agents").exists())
            script = folder / "guard.py"
            compile(script.read_text(encoding="utf-8"), "fixture", "exec")
            obj = {"hookEventName":"PreInvocation","cwd":str(cwd),"workspacePaths":[str(cwd)],
                   "conversationId":"fixture-private-id","invocationNum":0,
                   "modelName":MODEL,"lastUserInput":b.PROMPT,"transcriptPath":"private-unused"}
            def invoke(raw):
                proc = subprocess.run([sys.executable,"-I","-B",str(script)],input=raw,
                                      capture_output=True,check=True,timeout=20,cwd=cwd)
                self.assertEqual(json.loads(proc.stdout), g.terminate_response())
            invoke(b"not-json")
            self.assertFalse((root / "preinvocation-candidate.json").exists())
            invoke(b.json_bytes({**obj,"cwd":str(root)}))
            self.assertFalse((root / "preinvocation-candidate.json").exists())
            invoke(b.json_bytes(obj))
            evidence = root / "preinvocation-candidate.json"
            old = evidence.read_bytes()
            observed = json.loads(old)
            self.assertTrue(observed["first_invocation_candidate"])
            self.assertTrue(observed["public_prompt_candidate_matches"])
            self.assertEqual(observed["model_label_state"],"LABEL_MATCH_CANDIDATE")
            self.assertEqual(observed["termination_honored"],"UNKNOWN")
            self.assertEqual(observed["media_identity"],"UNKNOWN")
            self.assertNotIn(b"private-unused",old)
            self.assertNotIn(b"fixture-private-id",old)
            invoke(b.json_bytes({**obj,"lastUserInput":"changed"}))
            self.assertEqual(evidence.read_bytes(),old)
            self.assertFalse(observed["live_execution_authorized"])
            self.assertFalse((cwd / ".agents").exists())

    def test_rejects_production_ancestry(self):
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td).resolve()
            (parent / "wp4-production").mkdir()
            root = parent / "nested"
            root.mkdir()
            (root / "workspace").mkdir()
            with self.assertRaisesRegex(b.BatchError,"ISOLATED"):
                g.draft(root,"workspace",MODEL)
