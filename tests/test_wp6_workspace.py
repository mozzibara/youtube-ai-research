"""WP6 local/cached workflow tests; no network, GUI or provider."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w
from ytresearch import wp6_workspace as x


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        # The portable export contract budgets the complete immutable temp
        # filename. Windows hosted runners may have a long user-profile TEMP;
        # RUNNER_TEMP is the isolated short fixture parent, outside checkout.
        runner_temp = os.environ.get("RUNNER_TEMP") if os.name == "nt" else None
        parent = b.safe_root(runner_temp) if runner_temp else None
        self.temp = tempfile.TemporaryDirectory(prefix="w", dir=parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = self.root / "s"
        self.source.mkdir()
        self.output = self.root / "o"
        self.output.mkdir()
        (self.source / "sample.mp4").write_bytes(b"synthetic MP4 bytes")

    def test_video_input_strict(self):
        vid = "Tst00000001"
        # Assemble synthetic URLs so the public audit remains explicit.
        base = "https://www.youtube.com/"
        for value in (vid, base + "watch?v=" + vid, "https://youtu.be/" + vid,
                      base + "shorts/" + vid, base + "live/" + vid):
            self.assertEqual(x.video_id(value), vid)
        for value in (base+"watch?v="+vid+"&v="+vid, base+"playlist?list=fixture",
                      "https://example.org/"+vid, "http://youtu.be/"+vid,
                      "https://user" + "@" + "youtu.be/"+vid, "https://youtu.be:443/"+vid,
                      "https://youtu.be/"+vid+"#fragment", "../sample.mp4"):
            with self.subTest(value=value), self.assertRaises(b.BatchError):
                x.video_id(value)

    def test_local_plan_deterministic_and_stage_optional(self):
        # The real manifest validator hashes the synthetic local file.
        def source(root, relative):
            return b.lecture_source_context(root, relative), 300001, 300001
        with patch.object(w, "source_info", side_effect=source), \
                patch.object(w, "stage") as stage, \
                patch("subprocess.Popen", side_effect=AssertionError("external process")):
            first = x.prepare(self.output, self.source, local_media="sample.mp4")
            second = x.prepare(self.output, self.source, local_media="sample.mp4")
            self.assertEqual(first, second)
            self.assertEqual(first["planned_chunks"], 2)
            self.assertEqual(first["plan_ceiling"], 2)
            self.assertFalse(first["plan_ceiling_is_approval"])
            stage.assert_not_called()
            stage.return_value = {"generated_clips": 2, "model_requests": 0}
            staged = x.prepare(self.output, self.source, local_media="sample.mp4", stage_media=True)
            stage.assert_called_once()
            self.assertEqual(staged["plan_id"], first["plan_id"])
        self.assertFalse((self.output / "wp4-production").exists())
        self.assertFalse((self.output / "phase2-batches/live-controller.lock").exists())
        self.assertEqual(x.status(self.output, first["plan_id"])["next_action"], "STAGE_EXPLICIT_SOURCE")

    def test_cached_identity_before_probe_and_scope_errors(self):
        rel = x.local_manifest(self.source, "sample.mp4")
        with patch.object(w, "source_info") as probe:
            with self.assertRaisesRegex(b.BatchError, "VIDEO_MANIFEST_MISMATCH"):
                x.prepare(self.output, self.source, video="Tst00000001", manifest=rel)
            probe.assert_not_called()
            for options in ({"video":"Tst00000001"}, {"local_media":"sample.mp4","manifest":rel},
                            {"local_media":"sample.mp4","video":"Tst00000001"}, {}):
                with self.assertRaisesRegex(b.BatchError, "INPUT_SCOPE"):
                    x.prepare(self.output, self.source, **options)
        for path in ("../outside.mp4", self.source / "sample.mp4", "missing.mp4"):
            with self.assertRaises(b.BatchError):
                x.local_manifest(self.source, path)

    def plan(self, duration=300001):
        plan = w.make_plan("a"*64, duration, duration, "efficiency", b.LENGTH_MODEL,
                           len(w.windows(duration, "efficiency")))
        pid = w.plan_id(plan)
        b.write_once(self.output, w.base_for(pid)/"plan.json", b.json_bytes(plan))
        return pid

    def test_batch_and_partial_export_are_private_and_immutable(self):
        p1, p2 = self.plan(), self.plan(600001)
        result = x.batch_status(self.output, [p1, p2])
        self.assertEqual(result["totals"]["planned_chunks"], 5)
        self.assertEqual(result["totals"]["missing_or_noncomplete_span_ms"], 900002)
        self.assertFalse(result["pooled_approval_created"])
        with self.assertRaises(b.BatchError):
            x.batch_status(self.output, [p1, p1])
        first = x.export(self.output, p1)
        self.assertEqual(first, x.export(self.output, p1))
        folder = self.output / first["relative_directory"]
        seal = (folder / "manifest.json").read_bytes()
        self.assertEqual(b.digest(seal), first["bundle_sha256"])
        for name, info in first["artifacts"].items():
            self.assertEqual(b.sha(folder / name), info["sha256"])
        payload = json.loads((folder / "transcript.json").read_bytes())
        self.assertTrue(all(row["original_transcript"] is None and row["restored_transcript"] is None
                            for row in payload["segments"]))
        self.assertIn("[MISSING OR UNAVAILABLE]", (folder / "transcript.raw.txt").read_text(encoding="utf-8"))
        (folder / "transcript.raw.txt").write_bytes(b"tampered")
        with self.assertRaises((b.BatchError, b.VerbatimError, OSError)):
            x.export(self.output, p1)

    def test_original_text_not_interpreted_or_printed(self):
        pid = self.plan()
        root, base, plan, rows, texts, summary = w.inspect(self.output, pid)
        original = "# private text\n<script>example</script>\n```"
        rows[0].update(state="CAPTURED_PARTIAL_OR_UNAVAILABLE", response_sha256="a"*64)
        texts[0] = original
        summary.update(captured_span_ms=299001, missing_or_noncomplete_span_ms=300001)
        result = x.bundle(root, base, plan, rows, texts, summary)
        folder = root / result["relative_directory"]
        payload = json.loads((folder/"transcript.json").read_bytes())
        self.assertEqual(payload["segments"][0]["original_transcript"], original)
        self.assertIsNone(payload["segments"][0]["restored_transcript"])
        self.assertIn("    <script>", (folder/"transcript.final.md").read_text(encoding="utf-8"))
        self.assertNotIn("private text", json.dumps(result))

    def test_cli_workspace_commands_do_not_dispatch_live(self):
        import argparse
        from ytresearch import wp5_cli
        parser = argparse.ArgumentParser()
        wp5_cli.add_parser(parser.add_subparsers())
        pid = self.plan()
        args = parser.parse_args(["transcribe", "workspace-status", "--root", str(self.output),
                                  "--plan", pid])
        with patch("subprocess.Popen", side_effect=AssertionError("external process")), \
                patch("builtins.print") as out:
            self.assertEqual(wp5_cli.dispatch(args), 0)
            self.assertIn("STAGE_EXPLICIT_SOURCE", out.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
