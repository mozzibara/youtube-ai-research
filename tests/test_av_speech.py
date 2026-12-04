"""R04 paired v2 offline tests; all inputs and reviews synthetic."""
import copy
import unittest

from ytresearch import av_speech as m, research_batch as b
from tools import check_final_scope as fence


class PairedOfflineTests(unittest.TestCase):
    def setUp(self):
        self.gold={"speech":[{"start_ms":0,"end_ms":300000,"text":"alpha beta"}],
                   "windows":[{"id":"w","start_ms":0,"end_ms":300000,
                               "text":"example","expected":{"slide":["example"]},
                               "salient_text":["example"]}]}
        self.index={"frames":[{"time_ms":1000}]}
        self.contract={**m.policy_fields(),"window":[0,300000],"timeout_seconds":600,
                       "raw_limit_bytes":m.LIMIT,"gold_sha256":m.digest(self.gold),
                       "frame_index_sha256":m.digest(self.index),
                       "slots":[{"id":k,"purpose":p,"prompt_sha256":b.digest(m.PROMPTS[k].encode())}
                                for k,p in (("A","SPEECH_ONLY"),("B","JOINT_AV"))]}
        for key in ("source_sha256","source_manifest_sha256","paddle_manifest_sha256",
                    "executable_sha256","config_sha256","history_sha256","rights_sha256",
                    "human_gold_review_sha256"):
            self.contract[key]="1"*64
        self.sha=m.digest(self.contract)

    def capture(self,slot="A",text="alpha beta",state="SPEECH"):
        return b.json_bytes({"status":"COMPLETE","limitations":[],
                             "speech_events":[{"start_ms":0,"end_ms":300000,
                                               "precision_ms":1000,"state":state,"text":text}],
                             "visual_events":[] if slot=="A" else [
                                 {"start_ms":0,"end_ms":300000,"precision_ms":1000,
                                  "text":"example","expected":{"slide":["example"]}}]})

    def review(self,raw,slot="A"):
        return {"contract_sha256":self.sha,"slot":slot,"response_sha256":b.digest(raw),
                "session_sha256":("2" if slot=="A" else "3")*64,
                "receipt_sha256":("4" if slot=="A" else "5")*64,
                "attachment_sha256":"1"*64,"operator_review_sha256":"6"*64,
                "model":m.MODEL,"effort":m.EFFORT,"settled":True,
                "critical_fabrication_count":0,"timing_review_pass":True,
                "no_unexpected_tools":True,"no_substitution":True,
                "capture_complete":True,"containment_review_pass":True,
                "cost_review_pass":True}

    def evaluate(self,a,ra,**kw):
        return m.evaluate_supplied(self.contract,self.sha,self.gold,self.index,a,ra,**kw)

    def test_pair_is_never_authorization(self):
        a=self.capture();z=self.capture("B")
        r=self.evaluate(a,self.review(a),raw_b=z,review_b=self.review(z,"B"))
        self.assertTrue(r["a_supplied_checks_pass"])
        self.assertTrue(r["b_supplied_checks_pass"])
        self.assertEqual(r["speech_delta"],0)
        self.assertEqual(r["visual_b"]["screen"]["normalized_cer"],0)
        self.assertFalse(r["visual_b"]["calibrated_chart_points_verified"])
        self.assertFalse(r["actual_settlement_verified"])
        self.assertEqual(r["authorized_submissions"],0)
        self.assertFalse(r["live_execution_authorized"])

    def test_b_requires_a_pass(self):
        a=self.capture(text="wrong");z=self.capture("B")
        self.assertEqual(self.evaluate(a,self.review(a))["status"],"STOP_A_FAILED")
        with self.assertRaisesRegex(b.BatchError,"B_BEFORE_A_PASS"):
            self.evaluate(a,self.review(a),raw_b=z,review_b=self.review(z,"B"))

    def test_b_session_or_receipt_reuse_rejected(self):
        a=self.capture();z=self.capture("B");ra=self.review(a);rb=self.review(z,"B")
        for k in ("session_sha256","receipt_sha256"):
            bad={**rb,k:ra[k]}
            with self.assertRaisesRegex(b.BatchError,"B_IDENTITY"):
                self.evaluate(a,ra,raw_b=z,review_b=bad)

    def test_contract_cap_and_prompt_tamper(self):
        for key,value in (("max_new_slots",3),("authorized_submissions",1),("mode","AUTO"),
                          ("slots",[])):
            bad={**self.contract,key:value}
            with self.assertRaises(b.BatchError):
                m.validate(bad,m.digest(bad))

    def test_gold_drift_and_capture_tamper(self):
        a=self.capture();r=self.review(a)
        with self.assertRaises(b.BatchError):
            self.evaluate(self.capture(text="other"),r)
        self.gold["speech"][0]["text"]="other"
        with self.assertRaisesRegex(b.BatchError,"EVALUATION_INPUT_CHANGED"):
            self.evaluate(a,r)

    def test_duplicate_keys_and_incomplete_partition(self):
        with self.assertRaisesRegex(b.BatchError,"DUPLICATE_KEY"):
            m.strict_json(b'{"a":1,"a":2}')
        obj=m.parse("A",self.capture())
        obj["speech_events"][0]["end_ms"]=299999
        with self.assertRaisesRegex(b.BatchError,"INCOMPLETE_SPEECH"):
            m.parse("A",b.json_bytes(obj))
        with self.assertRaisesRegex(b.BatchError,"A_VISUAL_FORBIDDEN"):
            m.parse("A",self.capture("B"))

    def test_unsettled_or_substituted_a_stops(self):
        a=self.capture()
        for k in ("settled","no_substitution","capture_complete","containment_review_pass","cost_review_pass"):
            r=self.review(a);r[k]=False
            self.assertFalse(self.evaluate(a,r)["a_supplied_checks_pass"])

    def test_visual_missing_items_not_correct(self):
        z=m.parse("B",self.capture("B"))
        z["visual_events"]=[]
        r=m.score_visual(z,self.gold,self.index)
        self.assertEqual(r["typed"]["slide"]["recall"],0)
        self.assertEqual(r["salient_matched"],0)

    def test_workflow_pin_only(self):
        old=f"git show {fence.V1_PIN}:tools/check_final_scope.py | python - {fence.V1_PIN}".encode()
        raw=b"before\n"+old+b"\nafter\n"
        self.assertEqual(fence.expected_workflow(raw,"a"*40),
                         raw.replace(fence.V1_PIN.encode(),b"a"*40))
        with self.assertRaises(ValueError):
            fence.expected_workflow(raw+old,"a"*40)


if __name__=="__main__":
    unittest.main()
