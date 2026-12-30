"""Offline resource check: the real product path on synthetic media only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
MODULE = "ytresearch.web.resource_check"


def check(work, *args):
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("YTR_ENGINE_PROFILE", None)
    done = subprocess.run([sys.executable, "-B", "-m", MODULE, "--work", str(work), *map(str, args)],
                          cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    return done.returncode, json.loads(done.stdout.strip().splitlines()[-1])


class ResourceCheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve() / "work"
        self.work.mkdir()

    def test_engine_environment_needs_no_web_packages(self):
        code = ("import sys,%s; bad={'fastapi','starlette','uvicorn','jinja2'}&set(sys.modules);"
                "sys.exit(1 if bad else 0)" % MODULE)
        self.assertEqual(subprocess.run([sys.executable, "-B", "-c", code], cwd=REPO).returncode, 0)

    def test_refuses_bad_bounds_and_a_used_folder(self):
        for args in (("--duration-s", 0, "--size-mib", 1), ("--duration-s", 1801, "--size-mib", 1),
                     ("--duration-s", 2, "--size-mib", 0), ("--duration-s", 2, "--size-mib", 2049)):
            code, out = check(self.work, *args)
            self.assertEqual((code, out), (1, {"status": "FAIL", "error": "INVALID_MEASUREMENT_BOUNDS"}))
        (self.work / "keep.txt").write_text("owner data")
        code, out = check(self.work, "--duration-s", 2, "--size-mib", 1)
        self.assertEqual((code, out["error"]), (1, "EMPTY_WORK_FOLDER_REQUIRED"))
        self.assertEqual([x.name for x in self.work.iterdir()], ["keep.txt"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required")
    def test_real_encode_export_and_package_of_an_oversized_source(self):
        # 16 MiB in 3 s exceeds the per-chunk limit, so the clip is re-encoded.
        code, out = check(self.work, "--duration-s", 3, "--size-mib", 16)
        self.assertEqual((code, out["status"]), (0, "PASS"), out)
        self.assertEqual(out["duration_ms"], 3000)
        self.assertTrue(14 * 1024**2 < out["source_bytes"] <= 16 * 1024**2, out)
        self.assertEqual([c["index"] for c in out["chunks"]], [1])
        chunk = out["chunks"][0]
        self.assertTrue(0 < chunk["size_bytes"] <= 14_800_000)
        self.assertTrue(0.5 < chunk["ssim"] <= 1, out)
        self.assertGreater(chunk["elapsed_s"], 0)
        self.assertGreater(out["export"]["size_bytes"], 0)
        self.assertGreaterEqual(out["disk_peak_bytes"], out["source_bytes"] + chunk["size_bytes"])
        self.assertEqual((out["profile"], out["synthetic"], out["model_requests"]), ("low_memory_v2", True, 0))


if __name__ == "__main__":
    unittest.main()
