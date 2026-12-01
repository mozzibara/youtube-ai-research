"""Pinned no-submit TUI argument candidate; no real launch."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_tui_launch as t


class TuiLaunchTests(unittest.TestCase):
    def test_native_pin_and_base_effort_no_generation(self):
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td).resolve()/("agy.exe" if t.os.name=="nt" else "agy")
            exe.write_bytes(b"synthetic native fixture")
            job={"id":"j01","model":t.MODEL,"effort":"high"}
            with patch.object(t.shutil,"which",return_value=str(exe)), \
                 patch("subprocess.Popen",side_effect=AssertionError("no external process")):
                actual,args,evidence=t.candidate(job,b.sha(exe))
                self.assertEqual(actual,exe)
                self.assertEqual(args,["--model","gemini-4-carbon","--effort","high",
                                       "--dangerously-skip-permissions","--sandbox"])
                self.assertEqual(evidence["actual_model"],"UNKNOWN")
                self.assertFalse(evidence["live_execution_authorized"])
                with self.assertRaisesRegex(b.BatchError,"EXECUTABLE_CHANGED"):
                    t.candidate(job,"0"*64)
                with self.assertRaisesRegex(b.BatchError,"CARBON_HIGH"):
                    t.candidate({**job,"model":"gemini-4-neon-high"},b.sha(exe))

    def test_diagnostic_launch_option_never_accepted_by_production_staging(self):
        with patch.object(b,"require_wp4_dispatch",side_effect=AssertionError("unexpected dispatch")):
            with self.assertRaisesRegex(b.BatchError,"DIAGNOSTIC_ONLY"):
                b.stage_window(None,None,None,None,None,None,diagnostic_native_sha256="a"*64)
