"""Final acceptance fence using the real ledger with fixed synthetic bytes.

No actual GUI, model, external process, or new provider approval.
"""
from pathlib import Path
import json
import os
import tempfile
from contextlib import ExitStack
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import production_controller as p
from ytresearch import transcript_workflow as w
from ytresearch import wp5_authorization as auth
from ytresearch import wp5_release_acceptance as r
from ytresearch import wp5_tui_launch as tui
from ytresearch import wp5_observation_contract as observation
from ytresearch import wp5_stopped_attempt as stopped
from ytresearch import wp5_transport_contract as transport
from ytresearch import wp5_final_preflight as final_preflight
from ytresearch import wp6_workspace as x
from ytresearch.batch_worker_contract import offline_external_call_guard


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="w",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.old = self.plan("previous", b.LENGTH_MODEL)
        with patch.object(b, "validate_live_proofs", return_value={}):
            sha = p.configure(self.root,[self.old],1,{b.LENGTH_MODEL:1},"batch-"+"a"*24,"batch-"+"b"*24)["policy_sha256"]
        p.close_approval(self.root,sha,actor="fixture",reason="Synthetic unused scope closed",confirmed=True)
        self.plans = [self.plan("first",r.MODEL),self.plan("second",r.MODEL)]

    def plan(self, name, model, duration=300000):
        plan=w.make_plan(b.digest(name.encode()),duration,duration,"efficiency",model,
                         len(w.windows(duration,"efficiency")))
        pid=w.plan_id(plan)
        base=w.base_for(pid)
        b.write_once(self.root,base/"plan.json",b.json_bytes(plan))
        for win in plan["chunks"]:
            folder=w.chunk_folder(base,win)
            raw=b"synthetic release fixture "+name.encode()+b.json_bytes(win)
            sha=b.digest(raw)
            b.write_once(self.root,folder/"sample.mp4",raw)
            with patch.object(b,"check_media",return_value={"duration_seconds":(win["end_ms"]-win["start_ms"])/1000,
                                                           "bytes":len(raw)}):
                bid=b.prepare(self.root,folder/"sample.mp4",models=[model],trial=w.trial_for(pid,win["index"]))
            b.write_once(self.root,folder/"clip.json",b.json_bytes({"plan_id":pid,"window":win,"media_sha256":sha}))
            b.write_once(self.root,folder/"binding.json",b.json_bytes({"plan_id":pid,"window":win,"batch_id":bid,"media_sha256":sha}))
        return pid

    def preview(self):
        preview=r.preview(self.root,self.plans,"f"*64)
        return preview["contract"],preview["contract_sha256"]

    def approve(self,pid,scope=None):
        with patch.object(b,"require_live_model_verification"), patch.object(tui,"resolve",return_value=Path("fixture")):
            v=auth.preview(self.root,[pid],1,{r.MODEL:1}) if scope is None else r.approval_preview(self.root,scope,pid)
            return auth.commit(self.root,[pid],1,{r.MODEL:1},v["proposal_sha256"],actor="fixture",
                               reason="Synthetic one slot approval only",confirmed=True,release_scope=scope)["policy"]["policy_sha256"]

    def test_exact_clone_preserves_original_plan_and_bytes_without_approval(self):
        original = w.load(self.root,self.old)[2]
        prior = w.read_binding(self.root,w.base_for(self.old),self.old,original,original["chunks"][0])[0]
        before=p.inspect(self.root)
        with patch.object(b,"check_media",return_value={"duration_seconds":300.0,
                    "bytes":(self.root/w.chunk_folder(w.base_for(self.old),original["chunks"][0])/"sample.mp4").stat().st_size}), \
             patch("subprocess.Popen",side_effect=AssertionError("external process")):
            clone=r.clone_300s(self.root,self.old,prior["media_sha256"])
            self.assertEqual(clone,r.clone_300s(self.root,self.old,prior["media_sha256"]))
        self.assertNotEqual(clone["slot"]["plan_id"],self.old)
        self.assertEqual(clone["slot"]["media_sha256"],prior["media_sha256"])
        self.assertEqual(clone["slot"]["source_assets_sha256"],original["source_assets_sha256"])
        self.assertEqual(w.load(self.root,self.old)[2],original)
        self.assertEqual(p.inspect(self.root)["generations"],before["generations"])
        self.assertFalse(clone["new_approval_created"])
        with self.assertRaisesRegex(b.BatchError,"HISTORICAL_MEDIA_MISMATCH"):
            r.clone_300s(self.root,self.old,"0"*64)

    def test_preview_no_approval_or_reservation_and_pinned_two_slot_contract(self):
        before=p.inspect(self.root)
        contract,sha=self.preview()
        out=r.audit(self.root,contract,sha)
        self.assertEqual(out["status"],"NEED_SEPARATE_SLOT_APPROVAL")
        self.assertEqual(out["next_plan_id"],self.plans[0])
        self.assertEqual(out["max_new_submissions"],2)
        self.assertFalse(out["release_ready"])
        self.assertEqual(before,p.inspect(self.root))
        for plans in ([],self.plans+[self.old],[self.plans[0]]*2,[self.old]):
            with self.assertRaises(b.BatchError):
                r.preview(self.root,plans,"f"*64)
        with self.assertRaises(b.BatchError):
            r.audit(self.root,contract,"0"*64)

    def test_approved_step_still_quarantined_before_gui_and_reservation(self):
        contract,sha=self.preview()
        scope={"contract":contract,"contract_sha256":sha,"reviews":[],"bundles":{}}
        policy=self.approve(self.plans[0],scope)
        before=p.inspect(self.root)
        self.assertEqual(r.audit(self.root,contract,sha)["status"],"SLOT_APPROVED_LIVE_FENCE_REQUIRED")
        with patch.object(b,"gui_context",side_effect=AssertionError("GUI forbidden")), \
             patch.object(b,"live_job",side_effect=AssertionError("model forbidden")):
            with self.assertRaisesRegex(b.BatchError,"CONTRACT_REQUIRED"):
                p.run(self.root,self.plans[0],policy,1,authorized=True)
            with self.assertRaisesRegex(b.BatchError,"ONE_SLOT_PER_RUN"):
                p.run(self.root,self.plans[0],policy,2,authorized=True,release_scope=scope)
            with self.assertRaisesRegex(b.BatchError,"LIVE_MODEL_EVIDENCE_REQUIRED"):
                p.run(self.root,self.plans[0],policy,1,authorized=True,release_scope=scope)
        self.assertEqual(before,p.inspect(self.root))
        self.assertFalse((self.root/p.RUN_CONTROL).exists())

    def test_release_approval_cannot_be_created_before_actual_live_fence(self):
        contract,sha=self.preview()
        scope={"contract":contract,"contract_sha256":sha,"reviews":[],"bundles":{}}
        before=p.inspect(self.root)
        with self.assertRaisesRegex(b.BatchError,"LIVE_MODEL_EVIDENCE_REQUIRED"):
            r.approval_preview(self.root,scope,self.plans[0])
        with self.assertRaisesRegex(b.BatchError,"APPROVAL_BLOCKED"):
            r.approval_preview(self.root,scope,self.plans[1])
        with self.assertRaisesRegex(b.BatchError,"LIVE_MODEL_EVIDENCE_REQUIRED"):
            auth.commit(self.root,[self.plans[0]],1,{r.MODEL:1},"0"*64,actor="fixture",
                        reason="Synthetic blocked release approval",confirmed=True,release_scope=scope)
        self.assertEqual(before,p.inspect(self.root))

    def test_wrong_slot_approval_is_not_accepted(self):
        contract,sha=self.preview()
        self.approve(self.plans[1])
        with self.assertRaisesRegex(b.BatchError,"GENERATION_SCOPE_CHANGED"):
            r.audit(self.root,contract,sha)

    def test_partial_ambiguity_and_human_review_stop_second_slot(self):
        a={"plan_id":"first","state":"CAPTURED","response_self_report":"PARTIAL",
           "response_sha256":"a"*64,"media_sha256":"b"*64,"policy_sha256":"c"*64}
        z={"plan_id":"second","state":"PENDING","policy_sha256":None}
        inv={"blocked":[],"paused":[]}
        self.assertEqual(r._decide(inv,[a,z],[])[0],"STOP_NONCOMPLETE_CAPTURE_NO_SECOND_CALL")
        a["response_self_report"]="COMPLETE"
        self.assertEqual(r._decide(inv,[a,z],[])[0],"STOP_HUMAN_FIDELITY_REVIEW_REQUIRED")
        review={"plan_id":"first","response_sha256":"a"*64,"media_sha256":"b"*64,
                "listened_full_window":True,"critical_content_preserved":True,"no_material_invention":True}
        self.assertEqual(r._decide(inv,[a,z],[review]),("NEED_SEPARATE_SLOT_APPROVAL","second"))
        self.assertEqual(r._decide(inv,[a,z],[{**review,"media_sha256":"d"*64}])[0],
                         "STOP_HUMAN_FIDELITY_REVIEW_REQUIRED")
        a["state"]="RESERVED_UNRESOLVED"
        self.assertEqual(r._decide(inv,[a,z],[review])[0],"STOP_RECOVERY_OR_REVIEW_NO_REPLAY")

    def test_contract_never_declares_release_ready_from_human_review_alone(self):
        a={"plan_id":"first","state":"CAPTURED","response_self_report":"COMPLETE",
           "response_sha256":"a"*64,"media_sha256":"b"*64,"policy_sha256":"c"*64}
        review={"plan_id":"first","response_sha256":"a"*64,"media_sha256":"b"*64,
                "listened_full_window":True,"critical_content_preserved":True,"no_material_invention":True}
        self.assertEqual(r._decide({"blocked":[],"paused":[]},[a],[review]),
                         ("STRUCTURAL_ACCEPTANCE_COMPLETE_RELEASE_BLOCKED",None))


    def test_two_slot_real_ledger_rehearsal_exports_and_no_third_slot(self):
        contract,sha=self.preview()
        scope={"contract":contract,"contract_sha256":sha,"reviews":[],"bundles":{}}
        first,second=self.plans
        raw=b.json_bytes({"transcript":"synthetic acceptance only","uncertainties":[],"status":"COMPLETE"})
        trace=b"\n".join(json.dumps(row,ensure_ascii=False).encode("utf-8") for row in (
            {"type":"USER_INPUT","source":"USER_EXPLICIT","status":"DONE","content":b.PROMPT,"media":[{}]},
            {"type":"PLANNER_RESPONSE","source":"MODEL","status":"DONE","content":raw.decode()}))
        observation={"status":"TUI_STAGED_LABELS_CANDIDATE_ONLY","live_execution_authorized":False,
                     "actual_model":"UNKNOWN","actual_media_identity":"UNKNOWN"}
        def execute(pid,policy):
            with ExitStack() as stack:
                stack.enter_context(offline_external_call_guard())
                for module,name,value in (
                    (b,"require_live_model_verification",None),(tui,"resolve",Path("fixture")),
                    (b,"is_windows",True),(b,"validate_live_proofs",{}),
                    (b,"context_cli_preflight",("fixture",{})),(b,"gui_context",(object(),object())),
                    (b,"persist_session_baseline",(Path("fixture"),set())),
                    (b,"stage_window",(1,"synthetic")),(tui,"observe_staged_candidate",observation),
                    (b,"wait_live_pair",(trace,raw,trace)),(b,"close_pilot_window","CLOSED")):
                    stack.enter_context(patch.object(module,name,return_value=value))
                return p.run(self.root,pid,policy,1,authorized=True,release_scope=scope)
        for pid in (first,second):
            policy=self.approve(pid,scope)
            self.assertEqual(execute(pid,policy)["new_reserved_attempts"],1)
            report=r.audit(self.root,contract,sha,reviews=scope["reviews"],bundles=scope["bundles"])
            self.assertEqual(report["status"],"STOP_HUMAN_FIDELITY_REVIEW_REQUIRED")
            slot=next(row for row in report["slots"] if row["plan_id"]==pid)
            scope["reviews"].append({"plan_id":pid,"response_sha256":slot["response_sha256"],
                "media_sha256":slot["media_sha256"],"listened_full_window":True,
                "critical_content_preserved":True,"no_material_invention":True})
            report=r.audit(self.root,contract,sha,reviews=scope["reviews"],bundles=scope["bundles"])
            self.assertEqual(report["status"],"STOP_EXPORT_INTEGRITY_REVIEW_REQUIRED")
            # Real production root, real controller lock and actual WP6 bundle.
            self.assertEqual(x.status(self.root,pid)["complete_self_report_chunks"],1)
            scope["bundles"][pid]=x.export(self.root,pid)["bundle_sha256"]
            report=r.audit(self.root,contract,sha,reviews=scope["reviews"],bundles=scope["bundles"])
            self.assertEqual(report["status"],"NEED_SEPARATE_SLOT_APPROVAL" if pid==first else
                             "STRUCTURAL_ACCEPTANCE_COMPLETE_RELEASE_BLOCKED")
        self.assertEqual(report["new_consumed_or_reserved"],2)
        self.assertEqual(len(report["verified_exports"]),2)
        self.assertFalse(report["release_ready"])
        with self.assertRaisesRegex(b.BatchError,"APPROVAL_BLOCKED"):
            r.approval_preview(self.root,scope,second)
        with self.assertRaisesRegex(b.BatchError,"STEP_BLOCKED"):
            p.run(self.root,second,policy,1,authorized=True,release_scope=scope)


    def experiment(self):
        old = w.load(self.root,self.old)[2]
        win = old["chunks"][0]
        prior = w.read_binding(self.root,w.base_for(self.old),self.old,old,win)[0]
        with patch.object(b,"check_media",return_value={"duration_seconds":300.0,
                    "bytes":(self.root/w.chunk_folder(w.base_for(self.old),win)/"sample.mp4").stat().st_size}):
            pid = r.clone_300s(self.root,self.old,prior["media_sha256"])["slot"]["plan_id"]
        value = r.preview(self.root,[pid],"f"*64,experimental_one_shot=True)
        return pid, {"contract":value["contract"],"contract_sha256":value["contract_sha256"],"reviews":[],"bundles":{}}

    def test_experimental_contract_is_one_exact_clone_and_requires_separate_ack(self):
        for plans in (self.plans,[self.plans[0]]):
            with self.assertRaisesRegex(b.BatchError,"EXPERIMENT_EXACT_SINGLE_CLONE_REQUIRED"):
                r.preview(self.root,plans,"f"*64,experimental_one_shot=True)
        pid,scope = self.experiment()
        before = p.inspect(self.root)
        with patch.object(tui,"resolve",return_value=Path("fixture")):
            preview = r.approval_preview(self.root,scope,pid)
            self.assertIn("experimental_approval_binding",preview)
            with self.assertRaisesRegex(b.BatchError,"EXPERIMENT_EXPLICIT_ACK_REQUIRED"):
                auth.commit(self.root,[pid],1,{r.MODEL:1},preview["proposal_sha256"],actor="fixture",
                            reason="Synthetic risk acknowledgement",confirmed=True,release_scope=scope)
            with self.assertRaisesRegex(b.BatchError,"PROPOSAL_CHANGED"):
                auth.commit(self.root,[pid],1,{r.MODEL:1},preview["experimental_approval_binding"]["generation_proposal_sha256"],
                            actor="fixture",reason="Synthetic risk acknowledgement",confirmed=True,
                            release_scope=scope,experiment_acknowledged=True)
        self.assertEqual(before,p.inspect(self.root))
        with self.assertRaisesRegex(b.BatchError,"LIVE_MODEL_EVIDENCE_REQUIRED"):
            b.require_live_model_verification(r.MODEL,"high")
        with self.assertRaisesRegex(b.BatchError,"LIVE_MODEL_KNOWN_FALLBACK_RISK"):
            b.require_live_model_verification("gemini-3.8-flash-medium","medium")

    def experimental_fixture(self, stack, observed):
        stack.enter_context(offline_external_call_guard())
        # Rehearse only the sealed historical execution path; no production
        # preparation adapter exists. The real new fence is tested separately.
        stack.enter_context(patch.object(observation,"require_isolated_preparation"))
        for module,name,value in (
            (tui,"resolve",Path("fixture")),(b,"is_windows",True),(b,"validate_live_proofs",{}),
            (b,"context_cli_preflight",("fixture",{})),(b,"gui_context",(object(),object())),
            (b,"persist_session_baseline",(Path("fixture"),set())),
            (b,"stage_window",(1,"synthetic")),
            (tui,"observe_staged_candidate",observed),(b,"close_pilot_window","CLOSED")):
            stack.enter_context(patch.object(module,name,return_value=value))

    def approve_experiment(self,pid,scope):
        proposal = r.approval_preview(self.root,scope,pid)
        return auth.commit(self.root,[pid],1,{r.MODEL:1},proposal["proposal_sha256"],actor="fixture",
                           reason="Synthetic risk acknowledgement",confirmed=True,release_scope=scope,
                           experiment_acknowledged=True)["policy"]["policy_sha256"]

    def test_experimental_one_shot_real_ledger_failure_preserves_reservation(self):
        pid,scope = self.experiment()
        with ExitStack() as stack:
            self.experimental_fixture(stack,{"status":"TUI_STAGED_UNKNOWN_OR_MISMATCH"})
            never = stack.enter_context(patch.object(b,"wait_live_pair",side_effect=AssertionError("submission invitation forbidden")))
            policy = self.approve_experiment(pid,scope)
            before = p.inspect(self.root)
            with self.assertRaisesRegex(b.BatchError,"EXPERIMENT_EXPLICIT_ACK_REQUIRED"):
                p.run(self.root,pid,policy,1,authorized=True,release_scope=scope)
            with self.assertRaisesRegex(b.BatchError,"CONTRACT_REQUIRED"):
                p.run(self.root,pid,policy,1,authorized=True)
            self.assertEqual(before,p.inspect(self.root))
            with self.assertRaisesRegex(b.BatchError,"TUI_OBSERVATION_UNKNOWN_OR_MISMATCH"):
                p.run(self.root,pid,policy,1,authorized=True,release_scope=scope,experiment_acknowledged=True)
            never.assert_not_called()
            audit = r.audit(self.root,scope["contract"],scope["contract_sha256"])
            self.assertEqual(audit["new_consumed_or_reserved"],1)
            self.assertEqual(audit["remaining_ceiling_not_authorization"],0)
            self.assertEqual(audit["status"],"STOP_RECOVERY_OR_REVIEW_NO_REPLAY")
            self.assertFalse(audit["release_ready"])
            self.assertFalse(audit["provider_model_verified"])
            self.assertFalse(audit["native_mp4_delivery_verified"])
            with self.assertRaisesRegex(b.BatchError,"STEP_BLOCKED"):
                p.run(self.root,pid,policy,1,authorized=True,release_scope=scope,experiment_acknowledged=True)

    def test_experimental_success_is_structural_only_and_cannot_repeat(self):
        pid,scope = self.experiment()
        raw = b.json_bytes({"transcript":"synthetic experiment only","uncertainties":[],"status":"COMPLETE"})
        trace = b"\n".join(json.dumps(row,ensure_ascii=False).encode("utf-8") for row in (
            {"type":"USER_INPUT","source":"USER_EXPLICIT","status":"DONE","content":b.PROMPT,"media":[{}]},
            {"type":"PLANNER_RESPONSE","source":"MODEL","status":"DONE","content":raw.decode()}))
        observation = {"status":"TUI_STAGED_LABELS_CANDIDATE_ONLY","live_execution_authorized":False,
                       "actual_model":"UNKNOWN","actual_media_identity":"UNKNOWN"}
        with ExitStack() as stack:
            self.experimental_fixture(stack,observation)
            stack.enter_context(patch.object(b,"wait_live_pair",return_value=(trace,raw,trace)))
            policy = self.approve_experiment(pid,scope)
            # The actual default fence is not patched for this experiment.
            with self.assertRaisesRegex(b.BatchError,"LIVE_MODEL_EVIDENCE_REQUIRED"):
                b.require_live_model_verification(r.MODEL,"high")
            out = p.run(self.root,pid,policy,1,authorized=True,release_scope=scope,experiment_acknowledged=True)
            self.assertEqual(out["new_reserved_attempts"],1)
            self.assertEqual(out["script_submitted_model_requests"],0)
            audit = r.audit(self.root,scope["contract"],scope["contract_sha256"])
            self.assertEqual(audit["status"],"STOP_HUMAN_FIDELITY_REVIEW_REQUIRED")
            slot = audit["slots"][0]
            scope["reviews"].append({"plan_id":pid,"response_sha256":slot["response_sha256"],
                "media_sha256":slot["media_sha256"],"listened_full_window":True,
                "critical_content_preserved":True,"no_material_invention":True})
            scope["bundles"][pid] = x.export(self.root,pid)["bundle_sha256"]
            audit = r.audit(self.root,scope["contract"],scope["contract_sha256"],
                            reviews=scope["reviews"],bundles=scope["bundles"])
            self.assertEqual(audit["status"],"STRUCTURAL_ACCEPTANCE_COMPLETE_RELEASE_BLOCKED")
            for key in ("provider_model_verified","native_mp4_delivery_verified","auto_capability_verified",
                        "release_ready","main_merge_authorized","live_execution_authorized"):
                self.assertFalse(audit[key])
            self.assertEqual(audit["remaining_ceiling_not_authorization"],0)
            with self.assertRaisesRegex(b.BatchError,"STEP_BLOCKED"):
                p.run(self.root,pid,policy,1,authorized=True,release_scope=scope,experiment_acknowledged=True)
            with self.assertRaisesRegex(b.BatchError,"EXPERIMENT_ALREADY_USED"):
                r.preview(self.root,[pid],"f"*64,experimental_one_shot=True)


    def test_experiment_preparation_blocks_approval_and_reservation_before_side_effects(self):
        pid,scope=self.experiment()
        before=p.inspect(self.root)
        with ExitStack() as stack:
            stack.enter_context(offline_external_call_guard())
            stack.enter_context(patch.object(tui,"resolve",return_value=Path("fixture")))
            launch=stack.enter_context(patch.object(b,"live_job",side_effect=AssertionError("launch forbidden")))
            gui=stack.enter_context(patch.object(b,"gui_context",side_effect=AssertionError("GUI forbidden")))
            with self.assertRaisesRegex(b.BatchError,"ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED"):
                self.approve_experiment(pid,scope)
            self.assertEqual(before,p.inspect(self.root))
            # An old sealed approval is still fenced before any new reservation.
            with patch.object(observation,"require_isolated_preparation"):
                policy=self.approve_experiment(pid,scope)
            approved=p.inspect(self.root)
            with self.assertRaisesRegex(b.BatchError,"ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED"):
                p.run(self.root,pid,policy,1,authorized=True,release_scope=scope,experiment_acknowledged=True)
            self.assertEqual(approved,p.inspect(self.root))
            self.assertFalse((self.root/p.RUN_CONTROL).exists())
            launch.assert_not_called()
            gui.assert_not_called()

    def test_stopped_release_audit_and_permanent_review_no_refund(self):
        pid,scope=self.experiment()
        def baseline(root,folder):
            b.write_once(root,folder/"session-baseline.json",b.json_bytes({
                "schema":"wp1_session_baseline_v1","directory_names":["fixture-old"]}))
            return Path("fixture"),{"fixture-old"}
        def stage(root,base,job,plan,*args,**kw):
            folder=base/job["id"]
            claim=b.read_bytes(b.safe_path(root,folder/"claim.json"))
            b.write_once(root,folder/"wp5-release-experiment-launch.json",b.json_bytes({
                "contract_sha256":scope["contract_sha256"],"permit":kw["wp4_permit"],
                "claim_sha256":b.digest(claim)}))
            b.write_once(root,folder/"tui-launch-candidate.json",b.json_bytes({
                "requested_model":r.MODEL,"requested_effort":"high",
                "native_executable_sha256":"f"*64,"selection_candidate_only":True,
                "live_execution_authorized":False}))
            return 1,"synthetic"
        with ExitStack() as stack:
            self.experimental_fixture(stack,{"status":"TUI_STAGED_UNKNOWN_OR_MISMATCH"})
            stack.enter_context(patch.object(b,"persist_session_baseline",side_effect=baseline))
            stack.enter_context(patch.object(b,"stage_window",side_effect=stage))
            brain=stack.enter_context(patch.object(b,"fresh_brain_dirs",return_value=(Path("fixture"),{"fixture-old"})))
            policy=self.approve_experiment(pid,scope)
            with self.assertRaisesRegex(b.BatchError,"TUI_OBSERVATION_UNKNOWN_OR_MISMATCH"):
                p.run(self.root,pid,policy,1,authorized=True,release_scope=scope,experiment_acknowledged=True)
            run_id=next((self.root/p.RUN_CONTROL).iterdir()).name
            args=(self.root,scope["contract"],scope["contract_sha256"],run_id)
            before=p.inspect(self.root)
            result=stopped.audit(*args)
            self.assertEqual(before,p.inspect(self.root))
            self.assertEqual(result["status"],"PRE_SUBMIT_FAILURE_REVIEW_CANDIDATE")
            self.assertEqual(result["new_consumed_or_reserved"],1)
            self.assertFalse(result["provider_usage_verified"])
            self.assertIsNone(result["actual_provider_requests"])
            with self.assertRaisesRegex(b.BatchError,"STOPPED_RELEASE_BOUND_REVIEW_REQUIRED"):
                p.review(self.root,pid,1,actor="fixture",reason="Synthetic generic review must not bypass audit",confirmed_inactive=True)
            with self.assertRaisesRegex(b.BatchError,"INACTIVE_CONFIRMATION_REQUIRED"):
                stopped.review(*args,result["audit_sha256"],actor="fixture",reason="Synthetic stopped attempt permanent review")
            with self.assertRaisesRegex(b.BatchError,"STOPPED_RELEASE_REVIEW_BLOCKED"):
                stopped.review(*args,"0"*64,actor="fixture",reason="Synthetic stopped attempt permanent review",confirmed_inactive=True)
            brain.return_value=(Path("fixture"),{"fixture-old","unrelated-new"})
            self.assertEqual(stopped.audit(*args)["status"],"STOP_EVIDENCE_INCOMPLETE_NO_REPLAY")
            with self.assertRaisesRegex(b.BatchError,"STOPPED_RELEASE_REVIEW_BLOCKED"):
                stopped.review(*args,result["audit_sha256"],actor="fixture",reason="Synthetic stopped attempt permanent review",confirmed_inactive=True)
            brain.return_value=(Path("fixture"),{"fixture-old"})
            self.assertEqual(before,p.inspect(self.root))
            closed=stopped.review(*args,result["audit_sha256"],actor="fixture",
                                  reason="Synthetic stopped attempt permanent review",confirmed_inactive=True)
            self.assertEqual(closed["status"],"REVIEWED_FAILURE_CONSUMED_NO_REPLAY")
            self.assertEqual(closed["ledger"]["consumed_or_reserved"],1)
            self.assertEqual(closed["ledger"]["remaining_calls"],0)
            self.assertEqual(stopped.audit(*args)["status"],"REVIEWED_FAILURE_PRESERVED")
            with self.assertRaisesRegex(b.BatchError,"EXPERIMENT_ALREADY_USED"):
                r.preview(self.root,[pid],"f"*64,experimental_one_shot=True)


    def test_transport_preflight_binds_exact_clone_and_ledger_without_mutation(self):
        pid,scope=self.experiment()
        before=p.inspect(self.root)
        historical=final_preflight.historical_input(self.root,self.old,1)
        opts={"model_label_state":"LABEL_MATCH_CANDIDATE","effort_label_state":"LABEL_MATCH_CANDIDATE",
              "current_known_model_candidate":"gemini-4-carbon","current_known_effort_candidate":"high",
              "effective_model":"UNKNOWN","effective_effort":"UNKNOWN"}
        selection={"schema":"wp5_acp_probe_report_v1","status":"EXCHANGE_COMPLETE","selection_requested":True,
                   "requested_model":r.MODEL,"owned_child_stopped":True,"reader_finished":True,
                   "generation_prompt_sent":False,"live_execution_authorized":False,"provider_usage_verified":False,
                   "script_submitted_model_requests":0,"synthetic_only":False,"descendant_cleanup_verified":False,
                   "attempted_methods":["initialize","session/new","session/set_config_option"],
                   "exchange":{"protocol":{"phase":"SESSION_CANDIDATE","session_candidate_sha256":"a"*64,
                       "prompt_capabilities":{"image":True,"audio":False,"embeddedContext":True}},
                       "selection":{"status":"SAME_SESSION_CONFIG_READBACK_MATCH_CANDIDATE",
                           "session_candidate_sha256":"a"*64,"changed_categories":["model"],
                           "config_snapshot_sha256":["b"*64,"c"*64],"final_candidates":opts},
                       "session_options":opts}}
        wrapper={"schema":"wp56_final_no_submit_acceptance_v1",
                 "status":"FINAL_NO_SUBMIT_CHECKS_COMPLETE_LIVE_BLOCKED",
                 "production_history_unchanged":True,"baseline_and_intent_preserved":True,
                 "prior_connection_replayed":False,"prior_diagnostic_replayed":False,
                 "global_settings_changed_by_script":False,"live_execution_authorized":False,
                 "provider_usage_verified":False,"script_submitted_model_requests":0,
                 "checks":{"executable":{"sha256":"f"*64,"status":"SAME_NATIVE_EXECUTABLE_AS_BASELINE"},
                           "acp_selection":selection,"historical_input":historical,
                           "preflight":{"selection_evidence":final_preflight.selection_evidence(selection,r.MODEL),
                                        "historical_input":historical,"live_execution_authorized":False}}}
        raw=b.json_bytes(wrapper)
        with offline_external_call_guard(), patch.object(tui,"resolve",return_value=Path("fixture")):
            files_before={f.relative_to(self.root):b.sha(f) for f in self.root.rglob("*") if f.is_file()}
            report=transport.preflight(self.root,pid,"f"*64,selection_raw=raw,selection_sha=b.digest(raw))
            self.assertEqual(report["status"],"BLOCKED_BEFORE_APPROVAL_OR_RESERVATION")
            self.assertEqual(report["binding"]["slot"],scope["contract"]["slots"][0])
            self.assertEqual(report["binding_sha256"],b.digest(b.json_bytes(report["binding"])))
            self.assertTrue(report["media_contract"]["embedded_resource_blob_candidate"])
            self.assertFalse(report["media_contract"]["native_mp4_delivery_verified"])
            self.assertEqual(report["ledger"]["state"],"PENDING")
            self.assertFalse(report["current_session_verified"])
            self.assertFalse(report["reservation_created"])
            self.assertEqual(before,p.inspect(self.root))
            self.assertEqual(files_before,{f.relative_to(self.root):b.sha(f) for f in self.root.rglob("*") if f.is_file()})
            for kwargs in ({"selection_raw":raw,"selection_sha":"0"*64},{"selection_raw":raw}):
                with self.assertRaises(b.BatchError):
                    transport.preflight(self.root,pid,"f"*64,**kwargs)
            with self.assertRaises(b.BatchError):
                transport.preflight(self.root,self.plans[0],"f"*64)
            with self.assertRaisesRegex(b.BatchError,"ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED"):
                observation.require_isolated_preparation()
