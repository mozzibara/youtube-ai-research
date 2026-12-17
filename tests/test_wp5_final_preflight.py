"""Read-only final preflight with synthetic media and supplied candidates."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w
from ytresearch import wp5_final_preflight as f
from ytresearch import wp5_observation_contract as o

MODEL = "gemini-4-carbon-high"
SID = "a"*64


def report():
    final = {"model_label_state":"LABEL_MATCH_CANDIDATE","effort_label_state":"LABEL_MATCH_CANDIDATE",
             "current_known_model_candidate":"gemini-4-carbon","current_known_effort_candidate":"high",
             "effective_model":"UNKNOWN","effective_effort":"UNKNOWN"}
    return {"schema":"wp5_acp_probe_report_v1","status":"EXCHANGE_COMPLETE","selection_requested":True,
            "requested_model":MODEL,"owned_child_stopped":True,"reader_finished":True,
            "generation_prompt_sent":False,"live_execution_authorized":False,"provider_usage_verified":False,
            "script_submitted_model_requests":0,
            "attempted_methods":["initialize","session/new","session/set_config_option"],
            "exchange":{"protocol":{"phase":"SESSION_CANDIDATE","session_candidate_sha256":SID,
                       "prompt_capabilities":{"image":True,"audio":False,"embeddedContext":True}},
                "selection":{"status":"SAME_SESSION_CONFIG_READBACK_MATCH_CANDIDATE",
                             "session_candidate_sha256":SID,"changed_categories":["model"],
                             "config_snapshot_sha256":["b"*64,"c"*64],"final_candidates":final},
                "session_options":copy.deepcopy(final)}}


class FinalPreflightTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name).resolve()
        plan=w.make_plan("a"*64,300000,300000,"efficiency",b.LENGTH_MODEL,1)
        self.pid=w.plan_id(plan)
        self.base=w.base_for(self.pid)
        b.write_once(self.root,self.base/"plan.json",b.json_bytes(plan))
        window=plan["chunks"][0]
        folder=w.chunk_folder(self.base,window)
        b.write_once(self.root,folder/"sample.mp4",b"synthetic clip")
        media=b.safe_path(self.root,folder/"sample.mp4")
        digest=b.sha(media)
        with patch.object(b,"check_media",return_value={"duration_seconds":300,"bytes":media.stat().st_size}):
            bid=b.prepare(self.root,folder/"sample.mp4",models=[plan["model"]],trial=w.trial_for(self.pid,1))
        b.write_once(self.root,folder/"clip.json",b.json_bytes({"plan_id":self.pid,"window":window,"media_sha256":digest}))
        b.write_once(self.root,folder/"binding.json",b.json_bytes({"plan_id":self.pid,"window":window,"batch_id":bid,"media_sha256":digest}))
        self.media=media

    def test_readonly_historical_binding_and_live_fence(self):
        before={p.relative_to(self.root):b.sha(p) for p in self.root.rglob("*") if p.is_file()}
        with patch("subprocess.Popen",side_effect=AssertionError("external process")):
            result=f.assess(self.root,self.pid,1,MODEL,report())
        after={p.relative_to(self.root):b.sha(p) for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before,after)
        self.assertEqual(result["historical_input"]["media_sha256"],b.sha(self.media))
        self.assertEqual(result["historical_input"]["historical_model"],b.LENGTH_MODEL)
        self.assertEqual(result["actual_model"],"UNKNOWN")
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual(result["production_model_fence"],"WP5_LIVE_MODEL_EVIDENCE_REQUIRED")
        self.assertFalse((self.root/"wp4-production").exists())

    def test_tampered_historical_media_blocks(self):
        self.media.write_bytes(b"changed")
        with self.assertRaisesRegex(b.BatchError,"WP4_STAGED_MEDIA_CHANGED"):
            f.assess(self.root,self.pid,1,MODEL,report())

    def test_inconsistent_selector_evidence_blocks(self):
        for mutate in (
            lambda r:r["exchange"]["selection"].update(session_candidate_sha256="d"*64),
            lambda r:r.update(attempted_methods=["initialize","session/new"]),
            lambda r:r["exchange"]["session_options"].update(effective_model=MODEL),
            lambda r:r.update(generation_prompt_sent=True),
            lambda r:r.update(script_submitted_model_requests=False)):
            data=report()
            mutate(data)
            with self.assertRaisesRegex(b.BatchError,"WP5_FINAL_SELECTION_EVIDENCE_INVALID"):
                f.selection_evidence(data,MODEL)

    def test_tui_candidates_never_cross_session_or_authorize(self):
        common={"session_candidate_sha256":SID,"requested_model":MODEL,
                "cwd_candidate_matches":True,"live_execution_authorized":False,
                "trusted_producer_verified":False,"model_label_state":"LABEL_MATCH_CANDIDATE"}
        status={**common,"schema":"wp5_statusline_candidate_v1","version_matches":True,"sandbox_candidate":True}
        hook={**common,"schema":"wp5_preinvocation_candidate_v1","public_prompt_candidate_matches":True,
              "first_invocation_candidate":True}
        result=f.tui_candidates(status,hook,MODEL,SID)
        self.assertEqual(result["status"],"TUI_LABELS_CORRELATED_CANDIDATE_ONLY")
        self.assertEqual(result["actual_media_identity"],"UNKNOWN")
        self.assertFalse(result["live_execution_authorized"])
        with self.assertRaisesRegex(b.BatchError,"SCOPE_MISMATCH"):
            f.tui_candidates(status,{**hook,"session_candidate_sha256":"d"*64},MODEL,SID)
        self.assertEqual(f.tui_candidates(status,None,MODEL,SID)["status"],"TUI_EVIDENCE_MISSING")


    def test_fusion_keeps_acp_historical_and_preparation_read_only(self):
        evidence={**report(),"synthetic_only":False}
        before={p.relative_to(self.root):b.sha(p) for p in self.root.rglob("*") if p.is_file()}
        with patch("subprocess.Popen",side_effect=AssertionError("external process")):
            result=o.prepare(self.root,self.pid,1,acp_report=evidence)
        self.assertEqual(before,{p.relative_to(self.root):b.sha(p) for p in self.root.rglob("*") if p.is_file()})
        self.assertEqual(result["state"],"BLOCKED_BEFORE_APPROVAL_OR_RESERVATION")
        fusion=result["observation"]
        self.assertEqual(fusion["acp"]["state"],"MATCH")
        self.assertEqual(fusion["acp"]["reason"],"HISTORICAL_CONFIG_CANDIDATE_ONLY")
        self.assertFalse(fusion["acp"]["prompt_capabilities"]["audio"])
        for key in ("cross_transport_same_session_verified","provider_model_verified",
                    "current_prompt_verified","native_mp4_delivery_verified","live_execution_authorized"):
            self.assertFalse(fusion[key])
        self.assertEqual(o.fuse(acp_report={**evidence,"synthetic_only":True})["acp"]["state"],"UNKNOWN")
        self.assertEqual(o.fuse(acp_report={**evidence,"generation_prompt_sent":True})["acp"]["state"],"UNKNOWN")
