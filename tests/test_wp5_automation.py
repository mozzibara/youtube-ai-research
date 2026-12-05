"""WP5 submission-state tests: synthetic evidence only, no actual input or AGY."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest

from ytresearch import research_batch as b
from ytresearch import wp5_automation as a
from ytresearch.batch_worker_contract import offline_external_call_guard


class WP5AutomationTests(unittest.TestCase):
    def fixture(self, n):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return a.FixtureJournal(Path(tmp.name), n)

    def test_observation_requires_exact_ready_and_staged_identity(self):
        ident = a.fixture_identity(1)
        for staged in (False, True):
            original = a.fixture_observation(ident, staged)
            self.assertEqual(a.assess_observation(ident, original, staged=staged), "SYNTHETIC_MATCH_ONLY")
            for key in original:
                missing = dict(original)
                del missing[key]
                self.assertEqual(a.assess_observation(ident, missing, staged=staged), "UNKNOWN", key)
                changed = dict(original)
                changed[key] = "wrong"
                self.assertEqual(a.assess_observation(ident, changed, staged=staged), "MISMATCH", key)
        staged = a.fixture_observation(ident, True)
        staged["attachment_count"] = True
        self.assertEqual(a.assess_observation(ident, staged, staged=True), "MISMATCH")

    def test_operator_actions_and_mode_never_enable_live(self):
        for mode, expected in (("MANUAL", 4), ("ASSISTED", 2), ("AUTO", 0)):
            j = self.fixture(2)
            with offline_external_call_guard():
                r = a.run_fixture(j, mode=mode)
            self.assertEqual(r["simulated_operator_actions"], expected)
            self.assertEqual(r["simulated_submissions_this_run"], 2)
            self.assertEqual(r["settled_chunks"], 2)
            self.assertEqual(r["remaining"], 0)
            self.assertFalse(r["live_execution_authorized"])
            self.assertEqual(r["model_requests"], 0)
            self.assertEqual(a.run_fixture(j)["simulated_submissions_this_run"], 0)

    def test_observation_fault_stops_before_submit_intent(self):
        for fault in ("FOCUS", "MEDIA", "PROMPT", "UNKNOWN", "MODEL", "EFFORT",
                      "MODEL_UNKNOWN", "FALLBACK", "MODEL_UNAVAILABLE", "EFFORT_UNSUPPORTED"):
            j = self.fixture(2)
            r = a.run_fixture(j, observation_fault=fault)
            self.assertEqual(r["reserved"], 1)
            self.assertEqual(r["simulated_submissions_this_run"], 0)
            self.assertEqual(r["blocking_phase"], "STAGED_VERIFIED")
            self.assertEqual(a.run_fixture(j)["status"], "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY")

    def test_every_interruption_boundary_preserves_no_repeat(self):
        for phase in a.STEPS:
            j = self.fixture(2)
            first = a.run_fixture(j, fail_at=(1, phase))
            second = a.run_fixture(a.FixtureJournal(j.root, 2))
            self.assertEqual(first["reserved"], 1)
            if phase == "SETTLED":
                self.assertEqual(second["settled_chunks"], 2)
                self.assertEqual(second["simulated_submissions_this_run"], 1)
            else:
                self.assertEqual(second["status"], "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY")
                self.assertEqual(second["simulated_submissions_this_run"], 0)
                self.assertEqual(second["reserved"], 1)

    def test_graceful_pause_resumes_only_pending(self):
        j = self.fixture(6)
        first = a.run_fixture(j, pause_after=3)
        self.assertEqual(first["status"], "PAUSED_AT_SETTLEMENT")
        self.assertEqual(first["settled_chunks"], 3)
        second = a.run_fixture(a.FixtureJournal(j.root, 6))
        self.assertEqual(second["settled_chunks"], 6)
        self.assertEqual(second["simulated_submissions_this_run"], 3)

    def test_event_tamper_and_gap_block(self):
        j = self.fixture(2)
        a.run_fixture(j)
        path = j.root / j.base / "events/000002.json"
        raw = path.read_bytes()
        record = b.parse_json(raw)
        record["evidence"]["observation"]["ready"] = False
        path.write_bytes(b.json_bytes(record))
        with self.assertRaisesRegex(b.BatchError, "EVENT_EVIDENCE_INVALID"):
            j.scan()
        path.write_bytes(raw)
        path.unlink()
        with self.assertRaisesRegex(b.BatchError, "EVENT_SEQUENCE_GAP"):
            j.scan()

    def test_existing_production_root_refused(self):
        j = self.fixture(1)
        (j.root / "wp4-production").mkdir()
        with self.assertRaisesRegex(b.BatchError, "FIXTURE_ROOT_MUST_BE_ISOLATED"):
            a.FixtureJournal(j.root, 1)

    def test_initial_cli_is_offline_and_requires_explicit_approval(self):
        from ytresearch import wp5_cli as cli
        parser = argparse.ArgumentParser()
        cli.add_parser(parser.add_subparsers(dest="command", required=True))
        for args in (["transcribe", "doctor"], ["transcribe", "validate", "--chunks", "2"]):
            with offline_external_call_guard(), redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cli.dispatch(parser.parse_args(args)), 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["model_requests"], 0)
            self.assertFalse(report["live_execution_authorized"])
        for operation in ("run", "resume", "approve"):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parser.parse_args(["transcribe", operation])

    def test_doctor_help_mentions_do_not_grant_live_authorization(self):
        from unittest.mock import patch
        from ytresearch import wp5_cli as cli
        evidence = b.model_help_evidence("--model gemini-synthetic-test")
        with patch.object(b, "context_cli_preflight",
                          return_value=("fixture", {}, evidence)) as preflight:
            report = cli.doctor(check_agy_cli=True)
        preflight.assert_called_once_with(return_help_evidence=True)
        self.assertEqual(report["model_help_evidence"], evidence)
        self.assertFalse(report["live_execution_authorized"])
        self.assertEqual(report["model_requests"], 0)

    def test_unified_manual_dispatch_requires_explicit_mode_and_authorization(self):
        from unittest.mock import patch
        from ytresearch import wp5_cli as cli
        parser = argparse.ArgumentParser()
        cli.add_parser(parser.add_subparsers(dest="command", required=True))
        options = ["--root", "fixture", "--plan", "fixture", "--policy-sha256", "a"*64,
                   "--max-new-calls", "2"]
        for operation in ("run", "resume"):
            with patch.object(cli.p, "run", return_value={"status": "MOCK"}) as execute:
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    parser.parse_args(["transcribe", operation, *options, "--mode", "MANUAL"])
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    parser.parse_args(["transcribe", operation, *options, "--mode", "AUTO", "--authorize-live"])
                execute.assert_not_called()
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(cli.dispatch(parser.parse_args(
                        ["transcribe", operation, *options, "--mode", "MANUAL", "--authorize-live"])), 0)
                execute.assert_called_once_with("fixture", "fixture", "a"*64, 2, authorized=True)

    def test_observer_never_treats_terminal_patterns_as_input_proof(self):
        from unittest.mock import patch
        from ytresearch import wp5_observer as o
        window = {"terminal_window_identity_sha256": "a"*64, "foreground_matches": True}
        capability = {"nodes": 4, "text_patterns": 1, "value_patterns": 1,
                      "edit_nodes": 1, "truncated": False}
        with patch.object(o, "window_state", return_value=window), \
                patch.object(o, "uia_capabilities", return_value=capability), \
                offline_external_call_guard():
            result = o.observe(123, "AGY_WP1_0123456789AB")
        self.assertTrue(result["uia_available"])
        self.assertEqual(result["prompt_identity"], "UNKNOWN")
        self.assertEqual(result["media_identity"], "UNKNOWN")
        self.assertFalse(result["auto_capability_verified"])
        self.assertFalse(result["assisted_capability_verified"])
        self.assertEqual(result["model_requests"], 0)
        with patch.object(o, "window_state", side_effect=[
                window, {**window, "terminal_window_identity_sha256": "b"*64}]), \
                patch.object(o, "uia_capabilities", return_value=capability):
            with self.assertRaisesRegex(b.BatchError, "WINDOW_IDENTITY_CHANGED"):
                o.observe(123, "AGY_WP1_0123456789AB")
        for hwnd, token in ((True, "AGY_WP1_0123456789AB"), (0, "AGY_WP1_0123456789AB"),
                            (123, "not-a-managed-window")):
            with self.assertRaisesRegex(b.BatchError, "TARGET_INVALID"):
                o.observe(hwnd, token)

    def test_uia_probe_uses_static_command_and_accepts_only_bounded_counts(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from ytresearch import wp5_observer as o
        valid = {"nodes": 4, "text_patterns": 1, "value_patterns": 1,
                 "edit_nodes": 1, "truncated": False}
        with patch.object(o.shutil, "which", return_value="powershell.exe"), \
                patch.object(o.subprocess, "run") as run:
            run.return_value = SimpleNamespace(stdout=json.dumps(valid).encode())
            self.assertEqual(o.uia_capabilities(123), valid)
            import base64
            self.assertEqual(run.call_args.args[0][-2], "-EncodedCommand")
            self.assertEqual(base64.b64decode(run.call_args.args[0][-1]).decode("utf-16-le"), o.UIA_SCRIPT)
            self.assertIn("-STA", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["env"]["WP5_OBSERVER_HWND"], "123")
            self.assertEqual(run.call_args.kwargs["timeout"], 12)
            for invalid in ({**valid, "nodes": 129}, {**valid, "edit_nodes": 5},
                            {**valid, "text_patterns": True}, {**valid, "text": "not allowed"}):
                run.return_value = SimpleNamespace(stdout=json.dumps(invalid).encode())
                self.assertIsNone(o.uia_capabilities(123))

    def test_uia_diagnostic_reasons_are_bounded_and_do_not_leak(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from ytresearch import wp5_observer as o
        import subprocess
        diag = {}
        with patch.object(o.shutil, "which", return_value="powershell.exe"), \
                patch.object(o.subprocess, "run") as run:
            for error, reason in (
                    (subprocess.TimeoutExpired("private", 12), "UIA_TIMEOUT"),
                    (subprocess.CalledProcessError(1, "private", stderr=b"private"), "UIA_PROCESS_NONZERO"),
                    (OSError("private"), "UIA_PROCESS_UNAVAILABLE")):
                run.side_effect = error
                self.assertIsNone(o.uia_capabilities(123, diagnostics=diag))
                self.assertEqual(diag, {"reason": reason})
            run.side_effect = None
            for raw, reason in ((b"private", "UIA_INVALID_JSON"), (b"x"*8193, "UIA_OUTPUT_LIMIT"),
                                (b'{"nodes":0}', "UIA_INVALID_COUNTS")):
                run.return_value = SimpleNamespace(stdout=raw)
                self.assertIsNone(o.uia_capabilities(123, diagnostics=diag))
                self.assertEqual(diag, {"reason": reason})
        with patch.object(o.shutil, "which", return_value=None):
            self.assertIsNone(o.uia_capabilities(123, diagnostics=diag))
            self.assertEqual(diag, {"reason": "POWERSHELL_NOT_FOUND"})

    def test_named_child_continuity_is_not_verified_identity(self):
        from ytresearch import wp5_observer as o
        process = {"truncated": False, "launcher_candidates": 1,
                   "launcher_candidate_sha256": "a"*64, "named_agy_descendants": 1,
                   "named_child_candidate_sha256": "b"*64}
        obs = {"terminal_window_identity_sha256": "c"*64, "process_candidates": process}
        report = o.compare_stages(obs, obs)
        self.assertTrue(report["same_named_agy_child_candidate"])
        self.assertEqual(report["agy_child_identity"], "UNKNOWN")
        self.assertFalse(report["live_execution_authorized"])
        changed = {**obs, "process_candidates": {**process, "named_child_candidate_sha256": "d"*64}}
        self.assertFalse(o.compare_stages(obs, changed)["same_named_agy_child_candidate"])
        for key, val in (("launcher_candidates", True), ("named_agy_descendants", True),
                         ("launcher_candidate_sha256", "invalid")):
            bad = {**obs, "process_candidates": {**process, key: val}}
            self.assertFalse(o.compare_stages(bad, bad)["same_named_agy_child_candidate"])
        bad = {**obs, "terminal_window_identity_sha256": "invalid"}
        self.assertFalse(o.compare_stages(bad, bad)["same_window_candidate"])

    def test_fresh_observation_after_intent_prevents_wrong_target_dispatch(self):
        for fault in ("AFTER_INTENT_FOCUS", "AFTER_INTENT_PROCESS", "AFTER_INTENT_UNKNOWN",
                      "AFTER_INTENT_MODEL", "AFTER_INTENT_EFFORT", "AFTER_INTENT_FALLBACK",
                      "AFTER_INTENT_WINDOW", "AFTER_INTENT_PROMPT", "AFTER_INTENT_MEDIA",
                      "AFTER_INTENT_DIALOG", "AFTER_INTENT_PRIOR_SUBMISSION"):
            j = self.fixture(2)
            first = a.run_fixture(j, dispatch_fault=fault)
            self.assertTrue(first["status"].startswith("BLOCKED_OBSERVATION_"))
            self.assertEqual(first["blocking_phase"], "SUBMIT_INTENT")
            self.assertEqual(first["simulated_submissions_this_run"], 0)
            self.assertEqual(a.run_fixture(j)["status"], "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY")

    def test_ambiguous_dispatch_never_replays_after_restart(self):
        j = self.fixture(2)
        first = a.run_fixture(j, dispatch_fault="AMBIGUOUS_SUBMISSION")
        self.assertEqual(first["status"], "SUBMISSION_UNKNOWN")
        self.assertEqual(first["simulated_submissions_this_run"], 1)
        self.assertEqual(first["simulated_observed_submissions"], 0)
        self.assertEqual(first["blocking_phase"], "SUBMIT_INTENT")
        second = a.run_fixture(a.FixtureJournal(j.root, 2))
        self.assertEqual(second["status"], "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY")
        self.assertEqual(second["simulated_submissions_this_run"], 0)
        self.assertEqual(second["reserved"], 1)

    def test_optional_prompt_probe_does_not_authorize_submission(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from ytresearch import wp5_observer as o
        window = {"terminal_window_identity_sha256": "a"*64, "foreground_matches": True}
        counts = {"nodes": 4, "text_patterns": 1, "value_patterns": 1,
                  "edit_nodes": 1, "truncated": False, "focused_edit_candidates": 1,
                  "exact_public_prompt_matches": 1, "unreadable_prompt_candidates": 0,
                  "document_nodes": 0, "visible_text_nodes": 1, "visible_incomplete_nodes": 0,
                  "selection_range_nodes": 1, "visible_fallback_warning_nodes": 0,
                  "visible_unavailable_warning_nodes": 0, "visible_effort_warning_nodes": 0,
                  "visible_model_label_nodes": 1, "visible_media_label_nodes": 1,
                  "visible_prompt_candidate_nodes": 1, "visible_flash_medium_footer_nodes": 0,
                  "visible_neon_high_footer_nodes": 1, "visible_argon_high_footer_nodes": 0,
                  "visible_carbon_high_footer_nodes": 0}
        with patch.object(o.shutil, "which", return_value="powershell.exe"), \
                patch.object(o.subprocess, "run") as run, \
                patch.object(o, "window_state", return_value=window):
            run.return_value = SimpleNamespace(stdout=json.dumps(counts).encode())
            report = o.observe(123, "AGY_WP1_0123456789AB", inspect_prompt=True)
            self.assertEqual(run.call_args.kwargs["env"]["WP5_OBSERVER_PROMPT_SHA"],
                             b.digest(b.PROMPT.encode("utf-8")))
            self.assertTrue(report["exact_public_prompt_candidate_observed"])
            self.assertEqual(report["prompt_identity"], "UNKNOWN")
            self.assertEqual(report["media_identity"], "UNKNOWN")
            self.assertFalse(report["auto_capability_verified"])
            self.assertFalse(report["live_execution_authorized"])
            run.return_value = SimpleNamespace(stdout=json.dumps({
                **counts, "exact_public_prompt_matches": 2}).encode())
            self.assertIsNone(o.uia_capabilities(123, inspect_prompt=True))

    def test_general_textpattern_warning_is_candidate_not_input_proof(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from ytresearch import wp5_observer as o
        window = {"terminal_window_identity_sha256": "a"*64, "foreground_matches": True}
        counts = {"nodes": 31, "text_patterns": 9, "value_patterns": 0,
                  "edit_nodes": 0, "truncated": False, "focused_edit_candidates": 0,
                  "exact_public_prompt_matches": 0, "unreadable_prompt_candidates": 0,
                  "document_nodes": 1, "visible_text_nodes": 2, "visible_incomplete_nodes": 1,
                  "selection_range_nodes": 1, "visible_fallback_warning_nodes": 1,
                  "visible_unavailable_warning_nodes": 1, "visible_effort_warning_nodes": 1,
                  "visible_model_label_nodes": 1, "visible_media_label_nodes": 1,
                  "visible_prompt_candidate_nodes": 1, "visible_flash_medium_footer_nodes": 0,
                  "visible_neon_high_footer_nodes": 1, "visible_argon_high_footer_nodes": 0,
                  "visible_carbon_high_footer_nodes": 0}
        with patch.object(o.shutil, "which", return_value="powershell.exe"), \
                patch.object(o.subprocess, "run") as run, \
                patch.object(o, "window_state", return_value=window):
            run.return_value = SimpleNamespace(stdout=json.dumps(counts).encode())
            report = o.observe(123, "AGY_WP1_0123456789AB", inspect_prompt=True)
            self.assertTrue(report["model_warning_candidate_observed"])
            self.assertFalse(report["visible_text_is_current_input_proof"])
            self.assertFalse(report["exact_public_prompt_candidate_observed"])
            self.assertEqual(report["model"], "UNKNOWN")
            self.assertEqual(report["media_identity"], "UNKNOWN")
            self.assertFalse(report["live_execution_authorized"])
            for invalid in ({**counts, "visible_fallback_warning_nodes": 3},
                            {**counts, "visible_incomplete_nodes": 8},
                            {**counts, "raw_text": "private"}):
                run.return_value = SimpleNamespace(stdout=json.dumps(invalid).encode())
                self.assertIsNone(o.uia_capabilities(123, inspect_prompt=True))

    def test_no_submit_probe_isolated_fixture_and_live_dispatch_fence(self):
        import shutil
        import tempfile
        from pathlib import Path
        from ytresearch import wp5_capability_probe as probe
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("FFmpeg unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            root, base, plan = probe.prepare(Path(tmp))
            job = plan["jobs"][0]
            self.assertTrue(probe.verify_scope(root, base, job, plan))
            self.assertFalse((root / base / job["id"] / "claim.json").exists())
            self.assertEqual(plan["trial"], probe.TRIAL)
            with self.assertRaisesRegex(b.BatchError, "PROBE_NO_LIVE_DISPATCH"):
                b.require_wp4_dispatch(root, base, plan, job)
            with self.assertRaisesRegex(b.BatchError, "PROBE_SCOPE_INVALID"):
                b.stage_window(root, base, job, plan, None, None, diagnostic_only=True)
            with self.assertRaisesRegex(b.BatchError, "PROBE_ROOT_NOT_ISOLATED"):
                probe.prepare(root)

    def test_no_submit_probe_requires_explicit_confirmation_and_closes_window(self):
        from unittest.mock import patch
        from pathlib import Path
        from ytresearch import wp5_capability_probe as probe
        from ytresearch import wp5_observer as observer
        with patch.object(b, "context_cli_preflight") as preflight:
            with self.assertRaisesRegex(b.BatchError, "NO_SUBMIT_CONFIRMATION_REQUIRED"):
                probe.run("fixture")
            preflight.assert_not_called()
        j = self.fixture(1)
        base = Path("phase2-batches/fixture")
        plan = {"jobs": [{"id": "j01", "model": b.LENGTH_MODEL,
                          "effort": b.MODELS[b.LENGTH_MODEL]}]}
        with patch.object(b, "is_windows", return_value=True), \
                patch.object(b, "context_cli_preflight"), \
                patch.object(b, "gui_context", return_value=(object(), object())), \
                patch.object(probe, "prepare", return_value=(j.root, base, plan)), \
                patch.object(b, "persist_session_baseline", return_value=(Path("fixture"), set())), \
                patch.object(b, "stage_window", return_value=(123, "AGY_WP1_0123456789AB")) as stage, \
                patch.object(observer, "observe", return_value={"auto_capability_verified": False}), \
                patch.object(b, "close_pilot_window", return_value="CLOSED") as close, \
                patch.object(probe, "trace_summary", return_value={"state": "NO_NEW_SESSION_OBSERVED"}), \
                offline_external_call_guard():
            report = probe.run("fixture", confirmed_no_submit=True)
            self.assertTrue(stage.call_args.kwargs["diagnostic_only"])
            close.assert_called_once()
        self.assertEqual(report["script_submitted_model_requests"], 0)
        self.assertEqual(report["requested_model"], b.LENGTH_MODEL)
        self.assertEqual(report["requested_effort"], b.MODELS[b.LENGTH_MODEL])
        self.assertEqual(report["actual_model"], "UNKNOWN")
        self.assertEqual(report["actual_effort"], "UNKNOWN")
        self.assertFalse(report["auto_capability_verified"])
        self.assertFalse(report["live_execution_authorized"])

    def test_differential_candidates_never_establish_current_input(self):
        from ytresearch import wp5_observer as o
        keys = (*o.DIFFERENTIAL_KEYS, "visible_media_label_nodes",
                "visible_fallback_warning_nodes", "visible_unavailable_warning_nodes",
                "visible_effort_warning_nodes")
        counts = dict.fromkeys(keys, 0)
        counts.update(visible_text_nodes=2, visible_incomplete_nodes=0, truncated=False,
                      visible_prompt_candidate_nodes=1)
        process = {"truncated": False, "launcher_candidates": 1,
                   "launcher_candidate_sha256": "b"*64}
        before = {"terminal_window_identity_sha256": "a"*64, "foreground_stable_during_probe": True,
                  "uia": counts, "process_candidates": process}
        after = {**before, "uia": {**counts, "visible_media_label_nodes": 1,
                                   "visible_prompt_candidate_nodes": 2}}
        report = o.compare_stages(before, after)
        self.assertEqual(report["visible_candidate_deltas"]["visible_prompt_candidate_nodes"], 1)
        self.assertEqual(report["current_input_identity"], "UNKNOWN")
        self.assertTrue(report["same_launcher_candidate"])
        self.assertFalse(report["live_execution_authorized"])
        for changed in ({**after, "foreground_stable_during_probe": False},
                        {**after, "terminal_window_identity_sha256": "c"*64},
                        {**after, "uia": {**after["uia"], "visible_incomplete_nodes": 1}}):
            self.assertIsNone(o.compare_stages(before, changed)["visible_candidate_deltas"])
        self.assertFalse(o.compare_stages(before, {**after, "process_candidates": None})["same_launcher_candidate"])

    def test_process_candidates_reject_ambiguous_and_raw_evidence(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from ytresearch import wp5_observer as o
        valid = {"truncated": False, "launcher_candidates": 1, "descendants": 2,
                 "named_agy_processes": 1, "named_agy_descendants": 1,
                 "launcher_candidate_sha256": "a"*64, "named_child_candidate_sha256": "b"*64}
        with patch.object(o.shutil, "which", return_value="powershell.exe"), \
                patch.object(o.subprocess, "run") as run:
            for invalid in ({**valid, "launcher_candidates": 2}, {**valid, "truncated": True},
                            {**valid, "named_agy_descendants": 3}, {**valid, "raw_command": "private"}):
                run.return_value = SimpleNamespace(stdout=json.dumps(invalid).encode())
                self.assertIsNone(o.process_candidates("AGY_WP1_0123456789AB"))
            run.return_value = SimpleNamespace(stdout=json.dumps(valid).encode())
            self.assertEqual(o.process_candidates("AGY_WP1_0123456789AB"), valid)
            import base64
            self.assertEqual(run.call_args.args[0][-2], "-EncodedCommand")
            self.assertEqual(base64.b64decode(run.call_args.args[0][-1]).decode("utf-16-le"), o.PROCESS_SCRIPT)

    def test_combined_probe_observes_before_after_and_closes_once(self):
        from unittest.mock import patch
        from ytresearch import wp5_capability_probe as probe
        from ytresearch import wp5_observer as o
        token = "AGY_WP1_0123456789AB"
        root = self.fixture(1).root
        base = Path("phase2-batches/fixture")
        plan = {"jobs": [{"id": "j01", "model": b.LENGTH_MODEL,
                          "effort": b.MODELS[b.LENGTH_MODEL]}]}
        observation = {"terminal_window_identity_sha256": "a"*64,
                       "foreground_stable_during_probe": True, "uia": None}
        process = {"launcher_candidates": 1, "named_agy_processes": 1,
                   "launcher_candidate_sha256": "b"*64, "truncated": False}
        state = {"terminal_window_identity_sha256": "a"*64, "foreground_matches": True}
        events = []

        def stage(*args, **kwargs):
            events.append("launch")
            kwargs["diagnostic_ready_observer"](123, token)
            events.append("stage")
            return 123, token

        def observe(*args, **kwargs):
            events.append("observe")
            return dict(observation)

        def close(*args):
            events.append("close")
            return "CLOSED"

        with patch.object(b, "is_windows", return_value=True), \
                patch.object(b, "context_cli_preflight", return_value=("fixture", {}, {})), \
                patch.object(b, "gui_context", return_value=(object(), object())), \
                patch.object(probe, "prepare", return_value=(root, base, plan)), \
                patch.object(b, "persist_session_baseline", return_value=(Path("fixture"), set())), \
                patch("tools.agy_media_probe.windows", side_effect=[[], [(123, token, None)], [(123, token, None)]]), \
                patch.object(b, "stage_window", side_effect=stage), \
                patch.object(o, "observe", side_effect=observe), \
                patch.object(o, "process_candidates", return_value=process), \
                patch.object(o, "window_state", return_value=state), \
                patch.object(b, "close_pilot_window", side_effect=close), \
                patch.object(probe, "trace_summary", return_value={"state": "NO_NEW_SESSION_OBSERVED"}), \
                offline_external_call_guard():
            report = probe.run("fixture", confirmed_no_submit=True, inspect_prompt=True, compare_stages=True)
        self.assertEqual(events, ["launch", "observe", "stage", "observe", "close"])
        self.assertTrue((root / "ready-observation.json").is_file())
        self.assertTrue((root / "staged-observation.json").is_file())
        self.assertEqual(report["stage_comparison"]["current_input_identity"], "UNKNOWN")
        self.assertFalse(report["live_execution_authorized"])
        self.assertEqual(report["script_submitted_model_requests"], 0)

    def test_combined_verification_preserves_archive_and_never_grants_live(self):
        from unittest.mock import patch
        from ytresearch import wp5_cli as cli
        history = {"blocked_attempts": 0, "global_rate_paused": False, "consumed_or_reserved": 1,
                   "cumulative_consumed_or_reserved": 1, "remaining_calls": 0}
        workflow = {"all_chunks_complete_self_report": True}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "archive"
            parent = Path(td) / "diagnostics"
            root.mkdir()
            parent.mkdir()
            diagnostic_id = "wp5-probe-" + "a"*32
            (parent / diagnostic_id).mkdir()
            report = {"diagnostic_id": diagnostic_id, "live_execution_authorized": False}
            with patch.object(cli.p, "inspect", return_value=history), \
                    patch.object(cli.w, "status", return_value=workflow), \
                    patch.object(cli.probe, "run", return_value=report) as run:
                result = cli.verify_local(root, "fixture", parent, confirmed_no_submit=True)
            run.assert_called_once_with(parent.resolve(), confirmed_no_submit=True, inspect_prompt=True, compare_stages=True)
            self.assertTrue(result["production_history_unchanged"])
            self.assertFalse(result["live_execution_authorized"])
            self.assertEqual(result["script_submitted_model_requests"], 0)
            self.assertTrue((parent / diagnostic_id / "combined-verification.json").is_file())
            with patch.object(cli.p, "inspect", side_effect=[history, {**history, "remaining_calls": 1}]), \
                    patch.object(cli.w, "status", return_value=workflow), \
                    patch.object(cli.probe, "run", return_value=report):
                with self.assertRaisesRegex(b.BatchError, "WP5_LOCAL_HISTORY_CHANGED"):
                    cli.verify_local(root, "fixture", parent, confirmed_no_submit=True)
            with self.assertRaisesRegex(b.BatchError, "WP5_PROBE_ROOT_NOT_ISOLATED"):
                cli.verify_local(root, "fixture", root, confirmed_no_submit=True)

    def test_candidate_scope_and_operator_declarations_remain_unverified(self):
        from ytresearch import wp5_capability_probe as probe
        base = Path("phase2-batches/fixture")
        plan = {"media_sha256": "a"*64}
        old = probe.scope_marker(base, plan, b.LENGTH_MODEL)
        self.assertEqual(old["schema"], "wp5_no_submit_probe_v1")
        for model in probe.CANDIDATE_MODELS:
            marker = probe.scope_marker(base, plan, model)
            self.assertEqual(marker["schema"], "wp5_no_submit_probe_v2")
            self.assertEqual(marker["requested_model"], model)
            self.assertEqual(marker["requested_effort"], b.MODELS[model])
            self.assertTrue(marker["no_submit"])
        with self.assertRaisesRegex(b.BatchError, "PROBE_MODEL_NOT_ALLOWED"):
            probe.scope_marker(base, plan, "unknown")
        with self.assertRaisesRegex(b.BatchError, "PROBE_MODEL_NOT_ALLOWED"):
            probe.prepare("fixture", model="unknown")
        declaration = probe.operator_observation("YNYUN")
        self.assertEqual(declaration["state"], "OPERATOR_DECLARATION_ONLY")
        self.assertEqual(declaration["answers"]["requested_effort_label_visible"], "N")
        self.assertEqual(declaration["answers"]["one_media_chip_visible"], "U")
        self.assertEqual(probe.operator_observation("private text")["state"], "UNAVAILABLE")
        self.assertNotIn("private text", json.dumps(probe.operator_observation("private text")))

    def test_scaled_synthetic_sequential_journals(self):
        for n in (6, 12, 30, 180, 720):
            with self.subTest(chunks=n), tempfile.TemporaryDirectory() as tmp:
                j = a.FixtureJournal(Path(tmp), n)
                r = a.run_fixture(j)
                self.assertEqual(r["settled_chunks"], n)
                self.assertEqual(r["simulated_submissions_this_run"], n)
                self.assertEqual(r["reserved"], n)
                self.assertEqual(r["remaining"], 0)
                self.assertEqual(j.scan()["events"], n * len(a.STEPS))
                self.assertEqual(r["model_requests"], 0)


if __name__ == "__main__":
    unittest.main()
