"""Cache, queue, run-control and export verification fixtures."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w
from ytresearch import production_controller as p
from ytresearch import wp6_workspace as x


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()

    def plan(self, ms):
        obj = w.make_plan("a"*64, ms, ms, "efficiency", b.LENGTH_MODEL,
                          len(w.windows(ms, "efficiency")))
        pid = w.plan_id(obj)
        b.write_once(self.root, w.base_for(pid) / "plan.json", b.json_bytes(obj))
        return pid

    def test_cache_exact_id_and_bytes(self):
        vid = "Tst00000001"
        media = self.root / "sample.mp4"
        media.write_bytes(b"synthetic")
        rel = Path("data/videos") / vid / "media_cache.json"
        doc = {"schema_version": 1, "video_id": vid, "assets": {
               "video": {"cached_path": str(media), "size_bytes": media.stat().st_size,
                         "sha256": b.sha(media)}, "subtitle_json3": {"private": "ignored"}}}
        b.write_once(self.root, rel, b.json_bytes(doc))
        def source(root, relative):
            return b.lecture_source_context(root, relative), 300001, 300001
        with patch.object(w, "source_info", side_effect=source), \
                patch("subprocess.Popen", side_effect=AssertionError("external process")):
            first = x.prepare(self.root, self.root, video=vid, use_cache=True)
            self.assertEqual(first, x.prepare(self.root, self.root, video=vid, use_cache=True))
            self.assertFalse(first["download_performed"])
            media.write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError, "CACHE_ASSET_CHANGED"):
                x.prepare(self.root, self.root, video=vid, use_cache=True)

    def test_queue_order_and_integrity(self):
        a, z = self.plan(300000), self.plan(600000)
        result = x.queue_plan(self.root, [z, a])
        self.assertEqual(result, x.queue_plan(self.root, [z, a]))
        status = x.queue_status(self.root, result["queue_sha256"])
        self.assertEqual([r["plan_id"] for r in status["plans"]], [z, a])
        self.assertFalse(status["queue_execution_enabled"])
        with self.assertRaises(b.BatchError):
            x.queue_plan(self.root, [a, a])

    def test_export_missing_sealed_file_is_not_recreated(self):
        pid = self.plan(300000)
        result = x.export(self.root, pid)
        key = result["bundle_sha256"]
        self.assertEqual(x.verify_export(self.root, pid, key)["verified_artifacts"], 5)
        target = self.root / result["relative_directory"] / "transcript.raw.txt"
        target.unlink()
        with self.assertRaisesRegex(b.BatchError, "ARTIFACT_CHANGED"):
            x.export(self.root, pid)
        self.assertFalse(target.exists())

    def test_run_progress_does_not_acquire_or_release_lock(self):
        pid = self.plan(300000)
        run_id = "a"*32
        lock = Path("phase2-batches/live-controller.lock")
        b.write_once(self.root, lock, b"fixture lock")
        start = {"run_id": run_id, "policy_sha256": "b"*64, "plan_id": pid,
                 "requested_count": 1, "lock_sha256": b.digest(b"fixture lock")}
        b.write_once(self.root, p.control_path(run_id, "start.json"), b.json_bytes(start))
        result = x.progress(self.root, run_id)
        self.assertEqual(result["status"], "RUN_LOCK_MATCH_CANDIDATE")
        self.assertIsNone(result["settled"])
        self.assertEqual((self.root / lock).read_bytes(), b"fixture lock")
        b.write_once(self.root, p.control_path(run_id, "end.json"), b.json_bytes({
            "start_sha256": b.digest(b.json_bytes(start)), "status": "CAPTURED_REQUESTED_SCOPE",
            "reserved": 1, "settled": 1}))
        self.assertEqual(x.progress(self.root, run_id)["settled"], 1)
        self.assertFalse(x.progress(self.root, run_id)["snapshot_is_authoritative"])


if __name__ == "__main__":
    unittest.main()
