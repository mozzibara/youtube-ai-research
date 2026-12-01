"""Final acceptance fence using the real ledger with fixed synthetic bytes.

No actual GUI, model, external process, or new provider approval.
"""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import production_controller as p
from ytresearch import transcript_workflow as w
from ytresearch import wp5_authorization as auth
from ytresearch import wp5_release_acceptance as r


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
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

    def approve(self,pid):
        v=auth.preview(self.root,[pid],1,{r.MODEL:1})
        return auth.commit(self.root,[pid],1,{r.MODEL:1},v["proposal_sha256"],actor="fixture",
                           reason="Synthetic one slot approval only",confirmed=True)["policy"]["policy_sha256"]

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
        policy=self.approve(self.plans[0])
        before=p.inspect(self.root)
        self.assertEqual(r.audit(self.root,contract,sha)["status"],"SLOT_APPROVED_LIVE_FENCE_REQUIRED")
        scope={"contract":contract,"contract_sha256":sha,"reviews":[],"bundles":{}}
        with patch.object(b,"gui_context",side_effect=AssertionError("GUI forbidden")), \
             patch.object(b,"live_job",side_effect=AssertionError("model forbidden")):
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
