"""Pinned no-submit TUI argument candidate; no real launch."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_tui_launch as t
from ytresearch import wp5_observation_contract as o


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


    def test_staged_candidate_requires_visible_evidence_but_never_authorizes(self):
        obs={"foreground_stable_during_probe":True,"exact_public_prompt_candidate_observed":True,
             "model_warning_candidate_observed":False,"terminal_window_identity_sha256":"a"*64,
             "uia":{"truncated":False,"visible_incomplete_nodes":0,"visible_carbon_high_footer_nodes":1,
                    "visible_flash_medium_footer_nodes":0,"visible_neon_high_footer_nodes":0,
                    "visible_argon_high_footer_nodes":0,"visible_fallback_warning_nodes":0,
                    "visible_unavailable_warning_nodes":0,"visible_effort_warning_nodes":0,
                    "visible_media_label_nodes":1},
             "process_candidates":{"truncated":False,"launcher_candidates":1,"named_agy_descendants":1,
                    "named_agy_processes":1,"launcher_candidate_sha256":"b"*64,"named_child_candidate_sha256":"c"*64}}
        out=t.staged_candidate(obs)
        self.assertEqual(out["status"],"TUI_STAGED_LABELS_CANDIDATE_ONLY")
        self.assertEqual(out["actual_media_identity"],"UNKNOWN")
        self.assertTrue(out["individual_predicates_saved"])
        self.assertEqual(out["observation_state"],"MATCH")
        self.assertTrue(all(x["state"]=="MATCH" for x in out["predicates"].values()))
        self.assertFalse(out["live_execution_authorized"])
        for changed in ({**obs,"uia":None},{**obs,"foreground_stable_during_probe":False},
                        {**obs,"uia":{**obs["uia"],"visible_fallback_warning_nodes":1}},
                        {**obs,"process_candidates":{**obs["process_candidates"],"named_agy_processes":2}}):
            self.assertEqual(t.staged_candidate(changed)["status"],"TUI_STAGED_UNKNOWN_OR_MISMATCH")


    def test_missing_and_conflicting_observations_are_distinct_and_redacted(self):
        unknown=t.staged_candidate({"uia":None,"process_candidates":None,"private_text":"never export this"})
        self.assertEqual(unknown["observation_state"],"UNKNOWN")
        self.assertEqual(unknown["predicates"]["exact_prompt"]["state"],"UNKNOWN")
        self.assertNotIn("never export this",str(unknown))
        mismatch=t.staged_candidate({"uia":{"visible_neon_high_footer_nodes":1}})
        self.assertEqual(mismatch["observation_state"],"MISMATCH")
        self.assertEqual(mismatch["predicates"]["neon_high_footer"]["state"],"MISMATCH")
        ambiguous=t.staged_candidate({"uia":{"visible_carbon_high_footer_nodes":0,
                                             "visible_incomplete_nodes":False}})
        self.assertEqual(ambiguous["predicates"]["carbon_high_footer"]["state"],"UNKNOWN")
        self.assertEqual(ambiguous["predicates"]["visible_incomplete_nodes"]["state"],"UNKNOWN")
        self.assertFalse(ambiguous["live_execution_authorized"])

    def test_synthetic_conpty_does_not_supply_agy_readiness(self):
        report={"synthetic_only":True,"status":"SYNTHETIC_TRANSPORT_PASS","reason":"FIXED_SYNTHETIC_CHILD_ONLY",
                "agy_transport_verified":False,"live_execution_authorized":False,"model_requests":0,
                "evidence":{"completed":True,"drained":True,"marker_observed":True,"truncated":False,
                            "output_sha256":"a"*64,"output_bytes":32}}
        fused=o.fuse(conpty_report=report)
        self.assertTrue(fused["conpty"]["synthetic_transport_pass"])
        self.assertFalse(fused["conpty"]["current_native_handshake_schema_verified"])
        self.assertEqual(fused["conpty"]["state"],"UNKNOWN")
        self.assertFalse(fused["isolated_no_submit_transport_verified"])
        self.assertFalse(fused["live_execution_authorized"])
        with self.assertRaisesRegex(b.BatchError,"ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED"):
            o.require_isolated_preparation()
