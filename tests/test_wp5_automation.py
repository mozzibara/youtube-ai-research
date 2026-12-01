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
        for fault in ("FOCUS", "MEDIA", "PROMPT", "UNKNOWN"):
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
