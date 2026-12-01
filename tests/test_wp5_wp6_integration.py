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

    def test_observer_isolation_ancestry_and_callback_ownership(self):
        from ytresearch import wp5_automation as auto
        cwd = self.root / "workspace"
        cwd.mkdir()
        raw = b.json_bytes({"version": "1.5.16", "cwd": str(cwd), "agent_state": "idle"})
        wrong = b.json_bytes({"version": "1.5.16", "cwd": str(self.root), "agent_state": "idle"})
        self.assertEqual(s.capture_next(self.root, "workspace", MODEL, wrong)["status"],
                         "CALLBACK_WORKSPACE_MISMATCH_NO_WRITE")
        self.assertFalse((self.root / "wp5-statusline").exists())
        original_write = b.write_once
        lock = self.root / "wp5-statusline/callback.lock"
        def replacement(root, relative, content):
            original_write(root, relative, content)
            lock.write_bytes(b"replacement")
        with patch.object(b, "write_once", side_effect=replacement):
            with self.assertRaisesRegex(b.BatchError, "LOCK_OWNERSHIP_LOST"):
                s.capture_next(self.root, "workspace", MODEL, raw)
        self.assertEqual(lock.read_bytes(), b"replacement")
        (self.root / "wp4-production").mkdir()
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "workspace").mkdir()
        for fn in (lambda: s.capture(nested, "workspace", 1, MODEL, raw),
                   lambda: s.capture_next(nested, "workspace", MODEL, raw),
                   lambda: s.callback_draft(nested, "workspace", MODEL),
                   lambda: auto.FixtureJournal(nested, 1)):
            with self.assertRaisesRegex(b.BatchError, "ISOLATED"):
                fn()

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
            kw["stdout"].write(VID.encode()+b"\n")
            return SimpleNamespace(returncode=0)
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

    def test_progress_ignores_only_unpublished_atomic_temp(self):
        from ytresearch import production_controller as p
        plan = w.make_plan("a"*64, 300000, 300000, "efficiency", b.LENGTH_MODEL, 1)
        pid = w.plan_id(plan)
        run_id = "a"*32
        lock = Path("phase2-batches/live-controller.lock")
        b.write_once(self.root, lock, b"fixture")
        start = {"run_id": run_id, "policy_sha256": "b"*64, "plan_id": pid,
                 "requested_count": 1, "lock_sha256": b.digest(b"fixture")}
        b.write_once(self.root, p.control_path(run_id, "start.json"), b.json_bytes(start))
        row = {"plan_id": pid, "index": 1, "batch_id": "batch-" + "a"*24,
               "model": b.LENGTH_MODEL, "source_key": "c"*64, "media_key": "d"*64}
        reserve = p.reservation(row, start["policy_sha256"])
        b.write_once(self.root, p.file_for(row, "reservations"), b.json_bytes(reserve))
        p.progress_checkpoint(self.root, start, row, 1, 0, "RESERVED")
        tmp = self.root / p.control_path(run_id, "progress/.0002.json.123.abcdef01.partial")
        tmp.write_bytes(b"unpublished")
        observed = x.progress(self.root, run_id)
        self.assertEqual(observed["observed_reserved_boundaries"], 1)
        self.assertEqual(observed["observed_settled_boundaries"], 0)
        self.assertIsNone(observed["settled"])
        self.assertTrue(tmp.exists())
        # Even matching checkpoint hash is insufficient if the referenced
        # ledger belongs to a different policy or malformed reservation.
        ledger = self.root / p.file_for(row, "reservations")
        original = ledger.read_bytes()
        checkpoint = tmp.parent / "0001.json"
        old = checkpoint.read_bytes()
        bad = b.json_bytes({**reserve, "policy_sha256": "e"*64})
        ledger.write_bytes(bad)
        checkpoint.write_bytes(b.json_bytes({**b.parse_json(old), "ledger_record_sha256": b.digest(bad)}))
        with self.assertRaisesRegex(b.BatchError, "PROGRESS_LEDGER_INVALID"):
            x.progress(self.root, run_id)
        ledger.write_bytes(original)
        checkpoint.write_bytes(old)
        (tmp.parent / "unexpected.json").write_bytes(b"unexpected")
        with self.assertRaisesRegex(b.BatchError, "PROGRESS_SEQUENCE"):
            x.progress(self.root, run_id)

    def test_export_size_limit_applies_before_seal(self):
        plan = w.make_plan("a"*64, 300000, 300000, "efficiency", b.LENGTH_MODEL, 1)
        pid = w.plan_id(plan)
        b.write_once(self.root, w.base_for(pid)/"plan.json", b.json_bytes(plan))
        with patch.object(x, "MAX_EXPORT_BYTES", 1):
            with self.assertRaisesRegex(b.BatchError, "ARTIFACT_TOO_LARGE"):
                x.export(self.root, pid)
        self.assertFalse((self.root / w.base_for(pid) / "wp6-exports").exists())

    def test_failed_acquisition_keeps_intent_no_retry(self):
        key = a.plan(self.root, VID)["acquisition_sha256"]
        with patch.object(a.importlib.util, "find_spec", return_value=object()), \
                patch.object(a.subprocess, "run", return_value=SimpleNamespace(returncode=1, stdout=b"")) as run:
            with self.assertRaisesRegex(b.BatchError, "NO_REPLAY"):
                a.acquire(self.root, key, confirmed=True)
            with self.assertRaisesRegex(b.BatchError, "UNSEALED_NO_REPLAY"):
                a.acquire(self.root, key, confirmed=True)
            self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
