"""Portable conservative Windows export path and URL input regressions."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w
from ytresearch import wp6_workspace as x


class PathBudgetTests(unittest.TestCase):
    def test_windows_budget_rejects_long_temp_before_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folder = Path("wp4-transcripts") / ("wp4-"+"a"*64) / "wp6-exports" / ("b"*64)
            with patch.object(b, "safe_path", side_effect=lambda root, rel: Path("R:/") / rel):
                x.export_path_preflight(root, folder, windows=True)
            with patch.object(b, "safe_path", side_effect=lambda root, rel: Path("R:/") / ("a"*100) / rel):
                with self.assertRaisesRegex(b.BatchError, "WINDOWS_PATH_BUDGET"):
                    x.export_path_preflight(root, folder, windows=True)
            plan = w.make_plan("a"*64, 300000, 300000, "efficiency", b.LENGTH_MODEL, 1)
            pid = w.plan_id(plan)
            b.write_once(root, w.base_for(pid)/"plan.json", b.json_bytes(plan))
            with patch.object(x, "export_path_preflight", side_effect=b.BatchError("WP6_EXPORT_WINDOWS_PATH_BUDGET")):
                with self.assertRaisesRegex(b.BatchError, "WINDOWS_PATH_BUDGET"):
                    x.export(root, pid)
            self.assertFalse((root / w.base_for(pid) / "wp6-exports").exists())

    def test_url_control_and_duplicate_empty_identity(self):
        prefix = "https://" + "youtube.com/watch?v="
        for url in (prefix+"Tst00000001&v=", prefix+"Tst00000001\n", 
                    "https://you\ttube.com/watch?v=Tst00000001"):
            with self.assertRaisesRegex(b.BatchError, "VIDEO_INPUT_INVALID"):
                x.video_id(url)
        self.assertEqual(x.video_id(prefix+"Tst00000001"), "Tst00000001")
