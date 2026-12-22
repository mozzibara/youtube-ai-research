"""R04 paired v2 offline tests; all inputs and reviews synthetic."""
import unittest
from pathlib import Path
import tempfile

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
                       "raw_limit_bytes":m.LIMIT,"job_id":"7"*64,
                       "code_head":"a"*40,"ci_run_id":1,"gold_sha256":m.digest(self.gold),
                       "frame_index_sha256":m.digest(self.index),
                       "slots":[{"id":k,"purpose":p,"prompt_sha256":b.digest(m.PROMPTS[k].encode())}
                                for k,p in (("A","SPEECH_ONLY"),("B","JOINT_AV"))]}
        for key in ("source_sha256","source_manifest_sha256","paddle_manifest_sha256",
                    "executable_sha256","config_sha256","history_sha256","rights_sha256",
                    "human_gold_review_sha256","paddle_review_sha256"):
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


    def architecture_preflight_inputs(self):
        frame={"id":"f","sha256":"a"*64,"time_ms":1000,"width":100,"height":100}
        index={"frames":[frame],"timing_gaps_over_policy":[]}
        gold={"windows":[{"id":"w","start_ms":0,"end_ms":300000,
             "text":"example","salient_text":["example"],
             "expected":{"slide":["example"],"code":["x"],"terminal":["ok"],
                 "formula":["x^2"],"table":[["item"]],"table_spans":[[0,0,1,1,"item"]],
                 "chart_labels":["x"],"chart_axis_labels":[[0,"x","0"]],
                 "chart_series":[[0,5,5]],"chart_points":[[0,5,5]],
                 "diagram":[["X","to","Y"]]},
             "chart_pixel_tolerance":2,
             "chart_calibration":[{"plot":0,"frame_id":"f","frame_sha256":"a"*64,
                 "bbox":[0,0,100,100],"scale":"linear",
                 "x_ticks":[[0,0],[100,10]],"y_ticks":[[100,0],[0,10]]}]}]}
        local=[{"frame_id":"f","frame_sha256":"a"*64,"time_ms":1000,
                "text":"","expected":{k:[] for k in m.KEYS}}]
        return local,gold,index

    def test_architecture_input_preflight_allows_failed_local_quality(self):
        local,gold,index=self.architecture_preflight_inputs()
        before=m.digest([local,gold,index])
        report=m.architecture_input_preflight(local,gold,index)
        self.assertTrue(report["ready"])
        self.assertEqual(report["local_normalized_cer"],1.0)
        self.assertTrue(m.sha(report["local_common_scores_sha256"]))
        self.assertFalse(report["local_quality_pass_required"])
        self.assertFalse(report["actual_authority_verified"])
        self.assertEqual(report["authorized_reservations"],0)
        self.assertEqual(m.digest([local,gold,index]),before)

    def test_architecture_input_preflight_missing_frame_and_gap(self):
        local,gold,index=self.architecture_preflight_inputs()
        gold["windows"][0]["start_ms"]=2000
        index["timing_gaps_over_policy"]=[{}]
        local[0]["frame_sha256"]="b"*64
        report=m.architecture_input_preflight(local,gold,index)
        self.assertFalse(report["ready"])
        self.assertEqual(report["blockers"],["LOCAL_FRAME_BINDING","NATIVE_TIMING_GAPS",
                                             "MISSING_EVALUATION_FRAMES"])
        self.assertIsNone(report["local_common_scores_sha256"])

    def test_architecture_input_preflight_invalid_units(self):
        local,gold,index=self.architecture_preflight_inputs()
        gold["windows"][0]["expected"]["code"]=[{}]
        local[0]["expected"]["formula"]=[[]]
        report=m.architecture_input_preflight(local,gold,index)
        self.assertEqual(report["blockers"],["REFERENCE_UNIT_SCHEMA","LOCAL_UNIT_SCHEMA"])
        self.assertEqual(report["reference_unit_errors"],[{"window_id":"w","kind":"code"}])
        self.assertEqual(report["local_unit_errors"],[{"frame_id":"f","kind":"formula"}])

    def test_architecture_input_preflight_reference_outside_plot(self):
        local,gold,index=self.architecture_preflight_inputs()
        gold["windows"][0]["expected"]["chart_points"]=[[0,50,5]]
        gold["windows"][0]["expected"]["chart_series"]=[[0,50,5]]
        report=m.architecture_input_preflight(local,gold,index)
        self.assertEqual(report["blockers"],["REFERENCE_POINT_OUTSIDE_CALIBRATION"])
        self.assertEqual(report["chart_reference_outside_windows"],["w"])
        self.assertIsNone(report["local_common_scores_sha256"])

    def test_architecture_input_preflight_empty_denominator(self):
        local,gold,index=self.architecture_preflight_inputs()
        gold["windows"][0]["expected"]["code"]=[]
        report=m.architecture_input_preflight(local,gold,index)
        self.assertEqual(report["blockers"],["EMPTY_REFERENCE_DENOMINATOR"])
        self.assertIn("code",report["empty_reference_metrics"])

    def test_architecture_contract_preserves_base_and_budget(self):
        local=[{"frame_id":"f","frame_sha256":"a"*64,"time_ms":1000,
                "text":"example","expected":{"slide":["example"]}}]
        old=m.digest(self.contract)
        ext=m.architecture_contract(self.contract,self.sha,local)
        self.assertEqual(m.digest(self.contract),old)
        self.assertEqual(ext["base_contract_sha256"],old)
        self.assertEqual(ext["max_new_slots"],2)
        self.assertEqual(ext["additional_hybrid_slots"],0)
        self.assertEqual(ext["authorized_submissions"],0)
        self.assertEqual(ext["authorized_reservations"],0)
        self.assertFalse(ext["live_execution_authorized"])
        self.assertEqual(ext["local_observations_sha256"],m.digest(local))
        self.assertNotEqual(m.digest(ext),m.digest(m.architecture_contract(
            self.contract,self.sha,[{**local[0],"text":"changed"}])))

    def test_architecture_merge_is_gold_free_and_atomic(self):
        local=[{"frame_id":"f","frame_sha256":"a"*64,"time_ms":1000,
                "text":"wrong","expected":{"slide":["example"],"code":["local"],
                    "table":[["a"]],"table_spans":[[0,0,1,1,"a"]]}}]
        obj=m.parse("B",self.capture("B"))
        obj["visual_events"][0]["expected"].update(
            terminal=["command"],table=[["b"]],table_spans=[[0,0,1,1,"b"]])
        before=m.digest(local);other=m.digest(obj)
        out=m.architecture_merge(local,obj)[0]
        self.assertEqual(out["text"],"")
        self.assertEqual(out["expected"]["slide"],["example"])
        self.assertEqual(out["expected"]["code"],["local"])
        self.assertEqual(out["expected"]["terminal"],["command"])
        self.assertEqual(out["expected"]["table"],[])
        self.assertEqual(out["expected"]["table_spans"],[])
        self.assertEqual(out["decisions"]["screen"],"CONFLICT_UNKNOWN")
        self.assertEqual(out["decisions"]["table+table_spans"],"CONFLICT_UNKNOWN")
        self.assertEqual(m.digest(local),before);self.assertEqual(m.digest(obj),other)
        obj["visual_events"][0]["start_ms"]=1001
        out=m.architecture_merge(local,obj)[0]
        self.assertIsNone(out["b_event_index"])
        self.assertEqual(out["expected"]["terminal"],[])
        obj["status"]="PARTIAL"
        with self.assertRaises(b.BatchError):m.architecture_merge(local,obj)

    def test_architecture_common_label_and_cell_metrics(self):
        z=m.parse("B",self.capture("B"))
        self.gold["windows"][0]["expected"].update(chart_labels=["x","y","x"],
             table=[["a",None]],table_spans=[[0,0,1,2,"a"]])
        z["visual_events"][0]["expected"].update(chart_labels=["x","x","y"],
             table=[["a",None]],table_spans=[[0,0,1,2,"a"]])
        legacy=m.score_visual(z,self.gold,self.index)
        common=m.score_visual(z,self.gold,self.index,common_metrics=True)
        self.assertEqual(legacy["typed"]["chart_labels"]["correct"],1)
        self.assertEqual(common["typed"]["chart_labels"]["correct"],3)
        self.assertEqual(common["typed"]["visible_table_cells"],m.q.counts(1,1,1))
        z["visual_events"][0]["expected"]["table"]=[["a","fabricated"]]
        common=m.score_visual(z,self.gold,self.index,common_metrics=True)
        self.assertEqual(common["typed"]["visible_table_cells"],m.q.counts(1,2,1))

    def test_architecture_review_exact_candidate_binding(self):
        local=[];obj=m.parse("B",self.capture("B"));hybrid=[]
        ext=m.architecture_contract(self.contract,self.sha,local)
        review={"schema":"av_architecture_native_review_v1",
                "architecture_contract_sha256":m.digest(ext),"gold_blind":True,
                "reviewer_identity_sha256":"8"*64,
                "candidates":{k:{"candidate_sha256":m.digest(v),"native_claims_reviewed":True,
                                  "semantic_review_pass":True,"critical_fabrication_count":0}
                              for k,v in (("P",local),("B",obj),("H",hybrid))}}
        self.assertEqual(m.architecture_review(ext,local,obj,hybrid,review),{"P":True,"B":True,"H":True})
        review["candidates"]["H"]["critical_fabrication_count"]=1
        self.assertFalse(m.architecture_review(ext,local,obj,hybrid,review)["H"])
        review["gold_blind"]=False
        with self.assertRaises(b.BatchError):m.architecture_review(ext,local,obj,hybrid,review)
        review["gold_blind"]=True
        with self.assertRaises(b.BatchError):m.architecture_review(ext,local,obj,[{}],review)

    def test_architecture_route_hybrid_can_pass_both_baselines_fail(self):
        kw={"operational":True,"a_speech":True,"b_speech":True,
            "p_visual":False,"b_visual":False,"h_visual":True}
        passes,choice=m.architecture_route_candidates(**kw)
        self.assertEqual(passes,{"SEPARATED":False,"JOINT_AGY":False,"HYBRID_AGY_PADDLE":True})
        self.assertEqual(choice,"HYBRID_AGY_PADDLE")
        for overrides in ({"operational":False},{"a_speech":False},{"b_speech":False},{"h_visual":False}):
            passes,choice=m.architecture_route_candidates(**{**kw,**overrides})
            self.assertFalse(any(passes.values()))
            self.assertTrue(choice.startswith("BLOCKED_"))
        self.assertEqual(m.architecture_route_candidates(**{**kw,"p_visual":True,"b_visual":True})[1],
                         "JOINT_AGY")

    def test_architecture_sample_retains_unmatched_claim_penalty(self):
        index={"frames":[{"id":"f","sha256":"a"*64,"time_ms":1000}]}
        local=[{"frame_id":"f","frame_sha256":"a"*64,"time_ms":1000,
                "text":"example","expected":{"slide":["example"]}}]
        # Original B claim outside the one predeclared first observation.
        extra={"start_ms":2000,"end_ms":3000,"precision_ms":1000,"text":"extra",
               "expected":{"slide":["extra"]}}
        obj=m.architecture_sample(local,self.gold,index,unmatched_b=[extra])
        score=m.score_visual(obj,self.gold,index,common_metrics=True)
        self.assertEqual(score["typed"]["slide"]["precision"],.5)
        self.assertEqual(score["unmatched_visual_event_indices"],[1])
        local[0]["frame_sha256"]="b"*64
        with self.assertRaises(b.BatchError):m.architecture_sample(local,self.gold,index)

    def test_architecture_readiness_requires_frozen_extension(self):
        from unittest.mock import patch
        from ytresearch import wp5_release_acceptance as release
        basic={"status":"PAIRED_READINESS_BLOCKED","readiness":{},
               "authorized_submissions":0,"live_execution_authorized":False}
        with patch.object(release,"paired_readiness",return_value=basic):
            with self.assertRaisesRegex(b.BatchError,"ARCHITECTURE_PREPARATION_REQUIRED"):
                release.architecture_readiness("p","a","s",self.contract["job_id"],self.sha)
        bound={**basic,"readiness":{"architecture_contract_sha256":"8"*64}}
        with patch.object(release,"paired_readiness",return_value=bound):
            report=release.architecture_readiness("p","a","s",self.contract["job_id"],self.sha)
        self.assertEqual(report["status"],"PAIRED_EARLY_FEASIBILITY_BLOCKED")
        self.assertEqual(report["authorized_submissions"],0)
        self.assertFalse(report["live_execution_authorized"])

    def test_architecture_sidecar_no_clobber(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            artifacts={k:b"{}" for k in m.ARCH_PREP_FILES}
            folder=m.seal_sidecar(root,self.contract["job_id"],self.sha,"architecture-prepare",artifacts)
            self.assertEqual(m.read_sidecar(root,self.contract["job_id"],self.sha,"architecture-prepare"),artifacts)
            with self.assertRaises(b.BatchError):
                m.seal_sidecar(root,self.contract["job_id"],self.sha,"architecture-prepare",
                               {**artifacts,"local-observations.json":b"[]"})
            (root/folder/"local-observations.json").write_bytes(b"[]")
            with self.assertRaises(b.BatchError):
                m.read_sidecar(root,self.contract["job_id"],self.sha,"architecture-prepare")

    def test_pair_is_never_authorization(self):
        a=self.capture();z=self.capture("B")
        r=self.evaluate(a,self.review(a),raw_b=z,review_b=self.review(z,"B"))
        self.assertTrue(r["a_supplied_checks_pass"])
        self.assertTrue(r["b_supplied_checks_pass"])
        self.assertEqual(r["speech_delta"],0)
        self.assertEqual(r["speech_a"]["full_clip"]["raw_cer"],0)
        self.assertEqual(r["speech_b"]["full_clip"]["raw_wer"],0)
        from unittest.mock import patch
        onset=m.q.text_stats([("alpha beta","alpha beta")])
        with patch.object(m.q,"text_stats",side_effect=[
                onset,b.BatchError("AV_QUALITY_DISTANCE_LIMIT")]):
            bounded=m.speech_metrics(m.parse("A",a),self.gold)
        self.assertEqual(bounded["normalized_cer"],0)
        self.assertEqual(bounded["full_clip"]["status"],"NOT_SCORED_DISTANCE_LIMIT")
        self.assertIsNone(bounded["full_clip"]["raw_cer"])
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
        for raw,code in ((b'{"a":1,"a":2}',"AGY_V2_DUPLICATE_KEY"),
                         (b'{"a":{"x":1,"x":2}}',"AGY_V2_DUPLICATE_KEY"),
                         (b'{"a":NaN}',"AGY_V2_NONFINITE"),
                         (b'{"a":Infinity}',"AGY_V2_NONFINITE"),
                         (b'{"a":-Infinity}',"AGY_V2_NONFINITE"),
                         (b'{"a":}',"AGY_V2_INVALID_JSON"),
                         (b'\xff',"AGY_V2_INVALID_JSON")):
            with self.subTest(code=code,raw=raw):
                with self.assertRaisesRegex(b.BatchError,"^"+code+"$"):
                    m.strict_json(raw)
        self.assertEqual(m.strict_json(b'{"a":1}'),{"a":1})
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

    def test_unmatched_visual_claims_and_table_conflict(self):
        z=m.parse("B",self.capture("B"))
        z["visual_events"][0]["end_ms"]=200000
        z["visual_events"][0]["expected"].update(
            table=[["wrong"]],table_spans=[[0,0,1,1,"right"]])
        z["visual_events"].append({"start_ms":200000,"end_ms":300000,
            "precision_ms":1000,"text":"unmatched","expected":{
                "slide":["extra"],"chart_series":[[0,5,5]]}})
        g=self.gold["windows"][0]
        g["expected"].update(table=[["right"]],table_spans=[[0,0,1,1,"right"]])
        report=m.score_visual(z,self.gold,self.index)
        self.assertEqual(report["unmatched_visual_event_indices"],[1])
        self.assertEqual(report["typed"]["slide"]["precision"],.5)
        self.assertGreater(report["screen"]["raw_edits"],0)
        self.assertEqual(report["table_representation_conflicts"],[0])
        self.assertEqual(report["typed"]["table_spans"]["precision"],1)
        # All authoritative scores could pass even with a conflicting grid;
        # the explicit conflict must prevent a joint candidate.
        perfect={**report,"screen":{"normalized_cer":0},
                 "typed":{k:{"expected":1,"precision":1,"recall":1}
                          for k in report["typed"]},
                 "unmatched_visual_event_indices":[]}
        chart={"expected":1,"precision":1,"recall":1}
        links={"all_claims_linked_and_supplied_reviewed":True}
        self.assertFalse(m.paired_visual_pass(perfect,chart,links))
        perfect["table_representation_conflicts"]=[]
        self.assertTrue(m.paired_visual_pass(perfect,chart,links))
        perfect["unmatched_visual_event_indices"]=[1]
        self.assertFalse(m.paired_visual_pass(perfect,chart,links))
        self.assertEqual(m.calibrated_scores(z,self.gold,self.index)["predicted"],1)

    def test_b_operational_failure_is_not_separated_route(self):
        raw=self.capture("B");obj=m.parse("B",raw);review=self.review(raw,"B")
        self.assertEqual(m.paired_route_candidate(obj,review,joint_pass=False,paddle_pass=True),
                         "AGY_SPEECH_PADDLE_VISUAL")
        self.assertEqual(m.paired_route_candidate(obj,review,joint_pass=True,paddle_pass=True),
                         "JOINT_AGY")
        for key in ("settled","no_unexpected_tools","no_substitution","capture_complete",
                    "containment_review_pass","cost_review_pass"):
            with self.subTest(key=key):
                self.assertEqual(m.paired_route_candidate(obj,{**review,key:False},
                                 joint_pass=False,paddle_pass=True),"BLOCKED_B_OPERATIONAL_EVIDENCE")
        for status in ("PARTIAL","REFUSED"):
            self.assertEqual(m.paired_route_candidate({**obj,"status":status},review,
                             joint_pass=False,paddle_pass=True),"BLOCKED_B_OPERATIONAL_EVIDENCE")
        self.assertEqual(m.paired_route_candidate(obj,review,joint_pass=False,paddle_pass=False),
                         "BLOCKED_VISUAL_QUALITY")

    def test_calibration_uses_frozen_local_frame(self):
        self.index={"frames":[{"time_ms":1000,"id":"f000001","sha256":"a"*64,
                               "width":100,"height":100}]}
        g=self.gold["windows"][0]
        g["expected"]["chart_points"]=[[0,5,5]]
        g["chart_pixel_tolerance"]=2
        g["chart_calibration"]=[{"plot":0,"frame_id":"f000001","frame_sha256":"a"*64,
                                 "bbox":[0,0,100,100],"scale":"linear",
                                 "x_ticks":[[0,0],[100,10]],"y_ticks":[[100,0],[0,10]]}]
        z=m.parse("B",self.capture("B"))
        z["visual_events"][0]["expected"]["chart_series"]=[[0,5,5.1]]
        self.assertEqual(m.calibrated_scores(z,self.gold,self.index)["correct"],1)
        z["visual_events"][0]["expected"]["chart_series"]=[[0,5,6]]
        self.assertEqual(m.calibrated_scores(z,self.gold,self.index)["correct"],0)
        g["chart_calibration"][0]["frame_sha256"]="b"*64
        with self.assertRaisesRegex(b.BatchError,"CALIBRATION_BINDING"):
            m.calibrated_scores(z,self.gold,self.index)

    def test_native_link_uses_actual_pixels_and_rejects_changed_crop(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve();base=Path("job");(root/base).mkdir()
            path=root/base/"frame.png"
            Image.new("RGB",(20,20),"white").save(path)
            frame={"time_ms":1000,"id":"f000001","path":"frame.png",
                   "sha256":b.sha(path),"width":20,"height":20}
            index={"frames":[frame]}
            raw=self.capture("B");obj=m.parse("B",raw)
            row={"window_id":"w","event_index":0,"frame_id":frame["id"],
                 "frame_sha256":frame["sha256"],"bbox":[0,0,20,20],
                 "crop_rgb_sha256":m.crop_digest(root,base,frame,[0,0,20,20]),
                 "claims_reviewed":True}
            review={"contract_sha256":self.sha,"response_sha256":b.digest(raw),"windows":[row]}
            self.assertTrue(m.native_links(root,base,obj,self.gold,index,review,
                                           self.sha,b.digest(raw))["all_claims_linked_and_supplied_reviewed"])
            row["crop_rgb_sha256"]="b"*64
            with self.assertRaisesRegex(b.BatchError,"NATIVE_LINK_CHANGED"):
                m.native_links(root,base,obj,self.gold,index,review,self.sha,b.digest(raw))

    def test_sidecar_no_clobber_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            artifacts={k:b"{}" for k in m.A_FILES}
            base=m.seal_sidecar(root,"7"*64,self.sha,"review-a",artifacts)
            self.assertEqual(m.read_sidecar(root,"7"*64,self.sha,"review-a"),artifacts)
            self.assertEqual(m.seal_sidecar(root,"7"*64,self.sha,"review-a",artifacts),base)
            altered={**artifacts,"response-a.json":b'{"changed":1}'}
            with self.assertRaisesRegex(b.BatchError,"SIDECAR_CONFLICT"):
                m.seal_sidecar(root,"7"*64,self.sha,"review-a",altered)
            (root/base/"response-a.json").write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError,"SIDECAR_CHANGED"):
                m.read_sidecar(root,"7"*64,self.sha,"review-a")

    def test_sidecar_partial_directory_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            folder=root/m.pair_dir("7"*64,self.sha,"review-a")
            folder.mkdir(parents=True)
            (folder/"response-a.json").write_bytes(b"{}")
            with self.assertRaisesRegex(b.BatchError,"SIDECAR_UNSEALED_OR_EXTRA"):
                m.seal_sidecar(root,"7"*64,self.sha,"review-a",{k:b"{}" for k in m.A_FILES})

    def test_comparison_claims_preserve_separate_tracks(self):
        a=self.capture();z=self.capture("B")
        native={"windows":[{"event_index":0,"frame_id":"f000001"}]}
        report={"engine_selection_candidate":"JOINT_AGY"}
        files=m.comparison_artifacts(report,self.contract,a,z,native)
        timeline=b.parse_json(files["timeline.json"])
        self.assertEqual([x["slot"] for x in timeline["events"]],["A","B","B"])
        self.assertTrue(all(x["review_required"] for x in timeline["events"]))
        self.assertTrue(all(not x["provider_timing_verified"] for x in timeline["events"]))
        self.assertIn(b"not accepted speech",files["transcript.txt"])

    def test_product_cli_partial_options_blocked(self):
        from ytresearch import av_cli
        from contextlib import redirect_stdout
        from io import StringIO
        out=StringIO()
        with redirect_stdout(out):
            code=av_cli.main(["extract-export","7"*64,"--root","unused",
                              "--paired-phase","prepare"])
        self.assertEqual(code,1)
        result=b.parse_json(out.getvalue().encode())
        self.assertEqual(result["failure_code"],"AV_PAIRED_EXPORT_SCOPE")
        self.assertFalse(result["live_execution_authorized"])

    def operational_config(self):
        cfg={"schema":"wp5_paired_tui_config_v2","distribution_evidence_sha256":"a"*64,
             "containment_evidence_sha256":"b"*64,"billing_evidence_sha256":"c"*64,
             "sandbox":True,"permission_bypass":False,"no_extra_paid_usage":True,
             "manual_submission":True}
        self.contract["config_sha256"]=m.digest(cfg)
        self.sha=m.digest(self.contract)
        return cfg

    def test_paired_operational_journal_success_and_failed_a(self):
        from ytresearch import wp5_release_acceptance as r
        cfg=self.operational_config()
        a=self.capture();z=self.capture("B")
        result=r.paired_rehearsal(self.contract,self.sha,cfg,self.gold,self.index,
                                 a,self.review(a),raw_b=z,review_b=self.review(z,"B"))
        self.assertEqual(result["states"],{"A":"REVIEW_PASS","B":"REVIEW_PASS"})
        self.assertEqual(result["consumed_slots"],2)
        self.assertEqual(result["event_count"],14)
        self.assertFalse(result["production_ledger_modified"])
        self.assertEqual(result["authorized_submissions"],0)
        wrong=self.capture(text="wrong")
        result=r.paired_rehearsal(self.contract,self.sha,cfg,self.gold,self.index,
                                 wrong,self.review(wrong),raw_b=z,review_b=self.review(z,"B"))
        self.assertEqual(result["states"],{"A":"REVIEW_FAIL","B":"NEW"})
        self.assertEqual(result["consumed_slots"],1)

    def test_paired_journal_interrupted_boundaries(self):
        from ytresearch import wp5_release_acceptance as r
        cfg=self.operational_config();a=self.capture();z=self.capture("B")
        for action,state in (("RESERVE","RESERVED"),("STAGE","STAGED"),
                             ("INTENT","INTENT_RECORDED"),("CAPTURE","CAPTURED")):
            result=r.paired_rehearsal(self.contract,self.sha,cfg,self.gold,self.index,
                        a,self.review(a),raw_b=z,review_b=self.review(z,"B"),stop_after=action)
            self.assertEqual(result["states"],{"A":state,"B":"NEW"})
            self.assertEqual(result["consumed_slots"],1)
            self.assertFalse(result["live_execution_authorized"])

    def test_paired_journal_chain_and_replay(self):
        from ytresearch import production_controller as p,wp5_authorization as auth
        cfg=self.operational_config()
        proposal=auth.paired_proposal(self.contract,self.sha,[],"A","9"*64,domain="SYNTHETIC")
        with self.assertRaisesRegex(b.BatchError,"APPROVAL_ORDER"):
            auth.paired_proposal(self.contract,self.sha,[],"B","9"*64,domain="SYNTHETIC")
        with self.assertRaisesRegex(b.BatchError,"EXPLICIT_SLOT_CONSENT_REQUIRED"):
            auth.paired_consent_payload(self.contract,self.sha,[],"A","9"*64,
                       proposal["proposal_sha256"],actor="fixture",reason="Synthetic explicit paired consent test",
                       confirmed=False,domain="SYNTHETIC")
        consent=auth.paired_consent_payload(self.contract,self.sha,[],"A","9"*64,
                   proposal["proposal_sha256"],actor="fixture",reason="Synthetic explicit paired consent test",
                   confirmed=True,domain="SYNTHETIC")
        event=p.paired_event(self.contract,self.sha,[],"A","APPROVE",consent,domain="SYNTHETIC")
        with self.assertRaisesRegex(b.BatchError,"APPROVAL_ORDER"):
            p.paired_event(self.contract,self.sha,[event],"A","APPROVE",consent,domain="SYNTHETIC")
        with self.assertRaisesRegex(b.BatchError,"EVENT_CHAIN"):
            p.paired_replay(self.contract,self.sha,[event],domain="PRODUCTION")
        with self.assertRaisesRegex(b.BatchError,"EVENT_CHAIN"):
            p.paired_replay(self.contract,self.sha,[{**event,"previous_sha256":"0"*64}],domain="SYNTHETIC")
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            p._paired_append_synthetic(root,self.contract,self.sha,"A","APPROVE",consent)
            with self.assertRaisesRegex(b.BatchError,"LEGACY_AUTHORITY_BLOCKED"):
                p.inventory(root,{},self.sha)
            with self.assertRaisesRegex(b.BatchError,"APPROVAL_ORDER"):
                p._paired_append_synthetic(root,self.contract,self.sha,"A","APPROVE",consent)
            path=root/p.PAIRED_V2/"001.json"
            path.write_bytes(b"{}")
            with self.assertRaises(b.BatchError):
                p.paired_read_journal(root,self.contract,self.sha,domain="SYNTHETIC")

    def test_paired_history_reads_real_legacy_fixture(self):
        from unittest.mock import patch
        from ytresearch import production_controller as p,transcript_workflow as w
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            plan=w.make_plan("8"*64,300000,300000,"efficiency",b.LENGTH_MODEL,1)
            pid=w.plan_id(plan);base=w.base_for(pid);win=plan["chunks"][0]
            folder=w.chunk_folder(base,win)
            raw=b"synthetic historical fixture bytes"
            media=b.digest(raw)
            b.write_once(root,base/"plan.json",b.json_bytes(plan))
            b.write_once(root,folder/"sample.mp4",raw)
            with patch.object(b,"check_media",return_value={"duration_seconds":300.0,"bytes":len(raw)}):
                bid=b.prepare(root,folder/"sample.mp4",models=[b.LENGTH_MODEL],trial=w.trial_for(pid,1))
            b.write_once(root,folder/"clip.json",b.json_bytes({"plan_id":pid,"window":win,"media_sha256":media}))
            b.write_once(root,folder/"binding.json",b.json_bytes({"plan_id":pid,"window":win,
                                                                 "batch_id":bid,"media_sha256":media}))
            with patch.object(b,"validate_live_proofs",return_value={}):
                sha=p.configure(root,[pid],1,{b.LENGTH_MODEL:1},"batch-"+"a"*24,"batch-"+"b"*24)["policy_sha256"]
            with self.assertRaisesRegex(b.BatchError,"PRIOR_GENERATION_NOT_TERMINAL"):
                p.paired_history(root)
            p.close_approval(root,sha,actor="fixture",reason="Synthetic unused approval closed",confirmed=True)
            before=p.inspect(root)
            history=p.paired_history(root)
            self.assertEqual(history["policy_sha256"],sha)
            self.assertEqual(history["cumulative_consumed_or_reserved"],0)
            self.assertEqual(history["reservations"],[])
            self.assertFalse(history["original_source_lineage_verified"])
            self.assertEqual(before,p.inspect(root))
            self.assertFalse((root/p.PAIRED_V2).exists())

    def test_paired_transport_remains_hard_blocked(self):
        from ytresearch import wp5_tui_launch as tui
        cfg=self.operational_config()
        candidate=tui.paired_candidate(self.contract,self.sha,cfg,"A")
        self.assertNotIn("--dangerously-skip-permissions",candidate["arguments"])
        self.assertFalse(candidate["launch_allowed"])
        with self.assertRaisesRegex(b.BatchError,"ACTUAL_TRANSPORT_UNVERIFIED"):
            tui.require_paired_live_transport()
        cfg["permission_bypass"]=True
        self.contract["config_sha256"]=m.digest(cfg);self.sha=m.digest(self.contract)
        with self.assertRaisesRegex(b.BatchError,"TRANSPORT_CONFIG"):
            tui.paired_candidate(self.contract,self.sha,cfg,"A")

    def test_production_domain_relabel_never_grants_authority(self):
        from ytresearch import production_controller as p, wp5_authorization as auth
        self.operational_config()
        proposal=auth.paired_proposal(self.contract,self.sha,[],"A","9"*64,domain="PRODUCTION")
        self.assertEqual(proposal["authorized_submissions"],0)
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_CONSENT_NOT_ENABLED"):
            auth.paired_consent_payload(self.contract,self.sha,[],"A","9"*64,
                       proposal["proposal_sha256"],actor="fixture",reason="Synthetic explicit paired consent test",
                       confirmed=True,domain="PRODUCTION")
        event={"schema":p.PAIRED_SCHEMA,"domain":"PRODUCTION","sequence":1,
               "previous_sha256":self.sha,"contract_sha256":self.sha,"slot":"A",
               "action":"APPROVE","payload":{"proposal_sha256":"a"*64,
                     "consent_sha256":"b"*64,"prior_review_sha256":None}}
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_EVIDENCE_UNVERIFIED"):
            p.paired_replay(self.contract,self.sha,[event],domain="PRODUCTION")

    def test_paired_recovery_disposition_never_replays(self):
        from ytresearch import production_controller as p
        self.operational_config()
        events=[]
        def add(action,payload):
            events.append(p.paired_event(self.contract,self.sha,events,"A",action,payload,
                                         domain="SYNTHETIC"))
            return p.paired_replay(self.contract,self.sha,events,domain="SYNTHETIC")["tip_sha256"]
        approval=add("APPROVE",{"proposal_sha256":"a"*64,"consent_sha256":"b"*64,
                                "prior_review_sha256":None})
        reservation=add("RESERVE",{"approval_sha256":approval,"attempt_sha256":"c"*64})
        stage=add("STAGE",{"reservation_sha256":reservation,"transport_sha256":"d"*64,
                           "session_sha256":"e"*64})
        intent=add("INTENT",{"stage_sha256":stage,"manual_only":True})
        report=p.paired_recovery_disposition(self.contract,self.sha,events,domain="SYNTHETIC")
        self.assertEqual(report["phase"],"INTENT_RECORDED")
        self.assertEqual(report["consumed_slots"],1)
        self.assertFalse(report["replay_authorized"])
        self.assertFalse(report["refund_authorized"])
        add("FAIL",{"last_event_sha256":intent,"failure_review_sha256":"f"*64,
                    "inactive_confirmed":True})
        report=p.paired_recovery_disposition(self.contract,self.sha,events,domain="SYNTHETIC")
        self.assertEqual(report["disposition"],"TERMINAL_NO_REPLAY")
        self.assertEqual(report["consumed_slots"],1)

    def test_paired_static_binding_checks_local_bytes(self):
        from unittest.mock import patch
        from ytresearch import wp5_tui_launch as tui, av_source
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            media=root/"sample.mp4";media.write_bytes(b"synthetic media fixture")
            exe=root/"fixture.exe";exe.write_bytes(b"synthetic executable fixture")
            source={"kind":"LOCAL_MP4","duration_ms":m.DURATION,"audio_status":"EMBEDDED_AUDIO",
                    "visual":{"path":"sample.mp4","sha256":b.sha(media)}}
            self.contract["source_sha256"]=b.sha(media)
            self.contract["source_manifest_sha256"]=m.digest(source)
            self.contract["executable_sha256"]=b.sha(exe)
            cfg=self.operational_config()
            prompts={k:v.encode("utf-8") for k,v in m.PROMPTS.items()}
            with patch.object(av_source,"recheck",return_value=source), patch.object(tui,"resolve",return_value=exe):
                report=tui.paired_static_binding(self.contract,self.sha,cfg,root,source,prompts)
                self.assertTrue(report["local_bytes_verified"])
                self.assertFalse(report["effective_containment_verified"])
                self.assertFalse(report["live_execution_authorized"])
                with self.assertRaisesRegex(b.BatchError,"STATIC_PROMPT_CHANGED"):
                    tui.paired_static_binding(self.contract,self.sha,cfg,root,source,{**prompts,"A":b"changed"})
                media.write_bytes(b"changed")
                with self.assertRaisesRegex(b.BatchError,"STATIC_MEDIA_CHANGED"):
                    tui.paired_static_binding(self.contract,self.sha,cfg,root,source,prompts)
                media.write_bytes(b"synthetic media fixture")
                exe.write_bytes(b"changed")
                with self.assertRaisesRegex(b.BatchError,"STATIC_EXECUTABLE_CHANGED"):
                    tui.paired_static_binding(self.contract,self.sha,cfg,root,source,prompts)

    def test_production_format_transaction_and_hard_fence(self):
        from ytresearch import production_controller as p, wp5_authorization as auth
        from ytresearch import wp5_release_acceptance as release, wp5_tui_launch as tui
        history={"schema":"wp5_paired_legacy_history_v2","reservations":[],
                 "claimed_batches":[{"media_sha256":"9"*64,"claim_sha256":"8"*64}]}
        self.contract["history_sha256"]=m.digest(history)
        scope={k:self.contract[k] for k in ("executable_sha256","source_sha256",
                                            "source_manifest_sha256","history_sha256")}
        def proof(kind,binding,raw=b"synthetic evidence"):
            return {"schema":"wp5_paired_evidence_v2","kind":kind,
                    "source":tui.PAIRED_EVIDENCE_SOURCES[kind],"binding":binding,
                    "artifact_hex":raw.hex(),"artifact_sha256":b.digest(raw)}
        cfg=self.operational_config()
        activation={"schema":"wp5_paired_activation_v2",
                    "config_evidence":{k:proof(k,scope) for k in ("DISTRIBUTION","CONTAINMENT","BILLING")},
                    "lineage":proof("LINEAGE",scope,b.json_bytes({
                        "current_origin_sha256":"2"*64,"historical_origins":[{
                            "history_row_sha256":m.digest(history["claimed_batches"][0]),
                            "origin_sha256":"3"*64}]}))}
        for kind,record in activation["config_evidence"].items():
            cfg[kind.lower()+"_evidence_sha256"]=m.digest(record)
        self.contract["config_sha256"]=m.digest(cfg);self.sha=m.digest(self.contract)
        ready={"contract_sha256":self.sha,"history_sha256":self.contract["history_sha256"],
               "runtime_path_sha256":"8"*64,"transport_config":cfg,"history_snapshot":history}
        bound=tui.paired_activation_binding(self.contract,self.sha,ready,activation)
        self.assertFalse(bound["provenance_authenticated"])
        self.assertFalse(bound["production_activation_allowed"])
        for bad_lineage,code in (([], "LINEAGE_INCOMPLETE"),
               ([{"history_row_sha256":m.digest(history["claimed_batches"][0]),
                  "origin_sha256":"2"*64}],"LINEAGE_REUSE_OR_UNKNOWN")):
            with self.assertRaisesRegex(b.BatchError,code):
                tui.paired_activation_binding(self.contract,self.sha,ready,{**activation,
                   "lineage":proof("LINEAGE",scope,b.json_bytes({
                     "current_origin_sha256":"2"*64,"historical_origins":bad_lineage}))})
        with self.assertRaisesRegex(b.BatchError,"PROVENANCE_BYTES"):
            tui.paired_activation_binding(self.contract,self.sha,ready,{**activation,
              "config_evidence":{**activation["config_evidence"],"BILLING":{
                 **activation["config_evidence"]["BILLING"],"artifact_hex":"00"}}})
        with self.assertRaisesRegex(b.BatchError,"ACTIVATION_CONFIG_PREIMAGE"):
            tui.paired_activation_binding(self.contract,self.sha,ready,{**activation,
              "config_evidence":{**activation["config_evidence"],"BILLING":proof("BILLING",scope,b"other")}})
        records=[]
        for bad in ({k:v for k,v in ready.items() if k!="transport_config"},
                    {**ready,"transport_config":{**cfg,"billing_evidence_sha256":"f"*64}}):
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_CONFIG_BINDING"):
                p.paired_production_reduce(self.contract,self.sha,bad,self.gold,self.index,[])
        def state():return p.paired_production_reduce(self.contract,self.sha,ready,self.gold,self.index,records)
        def add(slot,action,evidence):
            rec,result=p.paired_production_transition(self.contract,self.sha,ready,self.gold,self.index,
                                records,slot,action,evidence,state()["tip_sha256"])
            records.append(rec)
            return result["tip_sha256"]
        def run(slot,raw,*,degraded=False):
            prior=None if slot=="A" else state()["links"]["A"]["REVIEW"]
            proposal=auth.paired_production_proposal(self.contract,self.sha,m.digest(ready),
                         state()["tip_sha256"],slot,prior,bound["activation_sha256"])
            approval=add(slot,"APPROVE",{"proposal":proposal,"activation":activation,"consent":{
                         "proposal_sha256":m.digest(proposal),"actor":"fixture",
                         "reason":"Independent synthetic production format regression",
                         "confirmation":"APPROVE ONE "+slot}})
            attempt=m.digest({"slot":slot})
            reserve=add(slot,"RESERVE",{"approval_sha256":approval,"attempt_sha256":attempt})
            session=("2" if slot=="A" else "3")*64
            media=[{"synthetic_fixture":"local"}]
            observation={
                         "session_sha256":session,"prompt_sha256":b.digest(m.PROMPTS[slot].encode()),
                         "attachment_sha256":self.contract["source_sha256"],
                         "executable_sha256":self.contract["executable_sha256"],
                         "observed_model":m.MODEL,"observed_effort":m.EFFORT,
                         "containment_evidence_sha256":cfg["containment_evidence_sha256"],
                         "billing_evidence_sha256":cfg["billing_evidence_sha256"],
                         "media_envelope_sha256":m.digest(media),"no_substitution":True}
            stage_proof=proof("STAGE",{"contract_sha256":self.sha,"slot":slot,
                             "reservation_sha256":reserve,"attempt_sha256":attempt,
                             "observation":dict(observation)})
            observation["stage_evidence_sha256"]=m.digest(stage_proof)
            for key in ("containment_evidence_sha256","billing_evidence_sha256"):
                with self.assertRaisesRegex(b.BatchError,"PRODUCTION_STAGE_CONFIG_MISMATCH"):
                    add(slot,"STAGE",{"reservation_sha256":reserve,
                         "observation":{**observation,key:"f"*64},"stage_evidence":stage_proof})
            self.assertEqual(state()["recovery_phase"],"RESERVED")
            self.assertEqual(state()["recovery_disposition"],"STOP_REQUIRE_INACTIVE_AND_INDEPENDENT_REVIEW")
            with self.assertRaisesRegex(b.BatchError,"STAGE_PREIMAGE"):
                add(slot,"STAGE",{"reservation_sha256":reserve,"observation":{
                    **observation,"stage_evidence_sha256":"f"*64},"stage_evidence":stage_proof})
            stage=add(slot,"STAGE",{"reservation_sha256":reserve,"observation":observation,
                                   "stage_evidence":stage_proof})
            manual=auth.paired_manual_intent(self.contract,self.sha,slot,stage,observation,attempt,
                                             "SUBMIT ONE "+slot)
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_INTENT_ORDER"):
                add(slot,"INTENT",{**manual,"session_sha256":"f"*64})
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_STALE_TIP"):
                p.paired_production_transition(self.contract,self.sha,ready,self.gold,self.index,
                       records,slot,"INTENT",manual,reserve)
            intent=add(slot,"INTENT",manual)
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_INTENT_ORDER"):
                add(slot,"INTENT",manual)
            self.assertEqual(state()["recovery_phase"],"INTENT_RECORDED")
            self.assertFalse(state()["replay_authorized"])
            self.assertFalse(state()["refund_authorized"])
            # JSONL rows must be single physical lines.
            import json
            user={"type":"USER_INPUT","source":"USER_EXPLICIT","status":"DONE",
                  "content":m.PROMPTS[slot],"media":media}
            def trace_for(content,*,user_row=None,model_extra=None):
                return b"\n".join(json.dumps(row,ensure_ascii=False,separators=(",",":")).encode("utf-8")
                    for row in (user if user_row is None else user_row,
                       {"type":"PLANNER_RESPONSE","source":"MODEL","status":"DONE",
                        "content":content,**(model_extra or {})}))
            if degraded:
                obj=m.parse(slot,raw)
                # Synthetic long response. The historic raw trace bytes are
                # not available here; reproduce the observed shape, not text.
                obj["limitations"]=["가"*1900]
                raw=json.dumps(obj,ensure_ascii=False,sort_keys=True,
                               separators=(",",":")).encode("utf-8")
                content=raw.decode("utf-8")
                short=content[:860]+"\x01"+'x'*400+'"}'
                trace,alias=trace_for(content),trace_for(short)
                self.assertGreater(len(raw),4118)
                self.assertLess(len(short.encode("utf-8")),len(raw))
                for conflicting,code in (
                    (trace_for(self.capture(slot).decode()),"FULL_PRIMARY_VALID_SHORT_CONFLICT"),
                    (trace_for('{"status":"COMPLETE"}'),"FULL_PRIMARY_VALID_SHORT_CONFLICT"),
                    (trace_for(content[:90]+"\x01"+'"}'),"FULL_PRIMARY_PREFIX_CONFLICT"),
                    (trace_for(short,user_row={**user,"media":[{"other":"file"}]}),"PRODUCTION_TRACE_ENVELOPE"),
                    (trace_for(short,model_extra={"tool_calls":[{"name":"tool"}]}),"PRODUCTION_TRACE_ENVELOPE"),
                    (trace_for(short,model_extra={"other_session":"conflict"}),"FULL_PRIMARY_TURN_CONFLICT")):
                    with self.assertRaisesRegex(b.BatchError,code):
                        tui.paired_trace_pair(self.contract,self.sha,slot,observation,trace,conflicting)
                strict_prefix=content[:content.index("}")+1]
                with self.assertRaisesRegex(b.BatchError,"FULL_PRIMARY_PREFIX_CONFLICT"):
                    tui.paired_trace_pair(self.contract,self.sha,slot,observation,trace,
                                          trace_for(strict_prefix))
                with self.assertRaisesRegex(b.BatchError,"PRODUCTION_TRACE_TURN_COUNT"):
                    tui.paired_trace_pair(self.contract,self.sha,slot,observation,trace,
                                          alias+b"\n"+alias)
                partial=trace_for(json.dumps({**obj,"status":"PARTIAL"},ensure_ascii=False,
                                              sort_keys=True,separators=(",",":")))
                with self.assertRaisesRegex(b.BatchError,"FULL_PRIMARY_INCOMPLETE"):
                    tui.paired_trace_pair(self.contract,self.sha,slot,observation,partial,alias)
                with self.assertRaises(b.BatchError):
                    tui.paired_trace_pair(self.contract,self.sha,slot,observation,alias,trace)
            else:
                trace=alias=trace_for(raw.decode("utf-8"))
            evidence=tui.paired_capture_payload(self.contract,self.sha,slot,observation,intent,trace,alias)
            self.assertEqual(evidence["capture_source"],tui.PAIRED_FULL_PRIMARY_SOURCE if degraded
                             else tui.PAIRED_AGREEING_SOURCE)
            self.assertEqual(bytes.fromhex(evidence["response_hex"]),raw)
            self.assertEqual(bytes.fromhex(evidence["alias_hex"]),alias)
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_CAPTURE_BYTES"):
                add(slot,"CAPTURE",{**evidence,"alias_sha256":"d"*64})
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_CAPTURE_BYTES"):
                add(slot,"CAPTURE",{**evidence,"capture_source":"UNVERIFIED"})
            if degraded:
                with self.assertRaisesRegex(b.BatchError,"PRODUCTION_CAPTURE_BYTES"):
                    add(slot,"CAPTURE",{**evidence,"alias_hex":trace.hex(),
                         "alias_sha256":b.digest(trace)})
            capture=add(slot,"CAPTURE",evidence)
            closure=proof("CLOSURE",{"contract_sha256":self.sha,"slot":slot,
                          "attempt_sha256":attempt,"session_sha256":session,"intent_sha256":intent,
                          "capture_sha256":capture,"inactive_confirmed":True})
            settlement={"capture_sha256":capture,"session_sha256":session,
                        "closure_evidence_sha256":m.digest(closure),"closure_evidence":closure,
                        "inactive_confirmed":True}
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_CLOSURE_PREIMAGE"):
                add(slot,"SETTLE",{**settlement,"closure_evidence_sha256":"e"*64})
            settle=add(slot,"SETTLE",settlement)
            self.assertEqual(state()["states"][slot],"SETTLED")
            review=self.review(raw,slot);operator={"synthetic_review":True,"windows":[]}
            review.update(receipt_sha256=state()["links"][slot]["receipt"],
                          operator_review_sha256=m.digest(operator))
            review_proof=proof("REVIEW",{"contract_sha256":self.sha,"slot":slot,
                         "settlement_sha256":settle,"receipt_sha256":review["receipt_sha256"],
                         "response_sha256":b.digest(raw),"capture_source":evidence["capture_source"],
                         "trace_sha256":evidence["trace_sha256"],"alias_sha256":evidence["alias_sha256"],
                         "review_sha256":m.digest(review),"operator_review_sha256":m.digest(operator)})
            with self.assertRaisesRegex(b.BatchError,"PROVENANCE_SCOPE"):
                add(slot,"REVIEW",{"settlement_sha256":settle,"review":review,"operator_review":operator,
                         "review_evidence":{**review_proof,"source":"OS_ENFORCEMENT_RECORD"}})
            add(slot,"REVIEW",{"settlement_sha256":settle,"review":review,"operator_review":operator,
                               "review_evidence":review_proof})
        run("A",self.capture())
        self.assertEqual(state()["states"]["A"],"REVIEW_PASS")
        changed={**activation,"lineage":proof("LINEAGE",scope,b.json_bytes({
            "current_origin_sha256":"4"*64,"historical_origins":[{
                "history_row_sha256":m.digest(history["claimed_batches"][0]),
                "origin_sha256":"3"*64}]}))}
        proposal=auth.paired_production_proposal(self.contract,self.sha,m.digest(ready),
                    state()["tip_sha256"],"B",state()["links"]["A"]["REVIEW"],m.digest(changed))
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_ACTIVATION_CHANGED"):
            add("B","APPROVE",{"proposal":proposal,"activation":changed,"consent":{
                         "proposal_sha256":m.digest(proposal),"actor":"fixture",
                         "reason":"Independent synthetic production format regression",
                         "confirmation":"APPROVE ONE B"}})
        run("B",self.capture("B"),degraded=True)
        self.assertEqual(state()["links"]["A"]["capture_source"],tui.PAIRED_AGREEING_SOURCE)
        self.assertEqual(state()["links"]["B"]["capture_source"],tui.PAIRED_FULL_PRIMARY_SOURCE)
        self.assertNotEqual(state()["links"]["B"]["trace_sha256"],state()["links"]["B"]["alias_sha256"])
        self.assertEqual(state()["consumed_slots"],2)
        self.assertEqual(state()["states"]["B"],"REVIEW_PASS")
        self.assertEqual(state()["recovery_disposition"],"REVIEW_COMPLETE_NO_AUTOMATIC_NEXT_SLOT")
        self.assertFalse(state()["actual_settlement_verified"])
        # The exact reducer, not supplied receipt fields, defines the projection.
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_PAIR_NOT_REVIEWED"):
            release._paired_production_projection(self.contract,self.sha,ready,self.gold,self.index,records[:-1])
        changed_records=records[:-1]+[{**records[-1],"previous_sha256":"f"*64}]
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_RECORD_CHAIN"):
            release._paired_production_projection(self.contract,self.sha,ready,self.gold,self.index,changed_records)
        projected,binding=release._paired_production_projection(
            self.contract,self.sha,ready,self.gold,self.index,records)
        self.assertEqual(binding["journal_tip_sha256"],state()["tip_sha256"])
        self.assertEqual(binding["paddle_manifest_sha256"],self.contract["paddle_manifest_sha256"])
        for slot,ref in projected["links"].items():
            link=binding["slots"][slot]
            self.assertEqual(link["project_receipt_sha256"],ref["receipt"])
            self.assertEqual(link["response_sha256"],b.digest(ref["raw"]))
            self.assertEqual(link["event_sha256"]["SETTLE"],ref["SETTLE"])
            self.assertEqual(link["event_sha256"]["REVIEW"],ref["REVIEW"])
            self.assertEqual(link["trace_sha256"],ref["trace_sha256"])
            self.assertEqual(link["alias_sha256"],ref["alias_sha256"])
        self.assertEqual(binding["slots"]["B"]["capture_source"],tui.PAIRED_FULL_PRIMARY_SOURCE)
        # Test serialization only: this journal fixture has no real native
        # frame review or sealed local product. The bridge still requires both.
        report={**projected["links"]["B"]["quality"],"engine_selection_candidate":"BLOCKED_VISUAL_QUALITY"}
        result,artifacts=release._paired_production_artifacts(self.contract,projected,binding,report)
        self.assertEqual(set(artifacts),m.PRODUCTION_COMPARE_FILES)
        self.assertEqual(artifacts["response-a.json"],projected["links"]["A"]["raw"])
        self.assertEqual(artifacts["response-b.json"],projected["links"]["B"]["raw"])
        self.assertEqual(b.parse_json(artifacts["production-receipts.json"]),binding)
        self.assertEqual(b.parse_json(artifacts["timeline.json"])["production_receipts_sha256"],
                         m.digest(binding))
        self.assertFalse(result["actual_settlement_verified"])
        self.assertFalse(result["live_execution_authorized"])
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            for rec in records:
                b.write_once(root,p.PAIRED_V2/f"prod-{rec['sequence']:03d}.json",b.json_bytes(rec))
            self.assertEqual(p.paired_production_records(root,self.contract,self.sha,ready,self.gold,self.index),records)
            side=m.seal_sidecar(root,self.contract["job_id"],self.sha,"production-compare",artifacts)
            self.assertEqual(m.read_sidecar(root,self.contract["job_id"],self.sha,"production-compare"),artifacts)
            self.assertEqual(m.seal_sidecar(root,self.contract["job_id"],self.sha,"production-compare",artifacts),side)
            manifest=b.parse_json((root/side/"manifest.json").read_bytes())
            self.assertTrue(manifest["production_format_only"])
            self.assertFalse(manifest["actual_provenance_authenticated"])
            self.assertEqual(manifest["production_receipts_sha256"],b.digest(artifacts["production-receipts.json"]))
            self.assertFalse((root/m.pair_dir(self.contract["job_id"],self.sha,"compare")).exists())
            with self.assertRaisesRegex(b.BatchError,"SIDECAR_CONFLICT"):
                m.seal_sidecar(root,self.contract["job_id"],self.sha,"production-compare",
                               {**artifacts,"production-receipts.json":b"{}"})
            (root/side/"response-b.json").write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError,"SIDECAR_CHANGED"):
                m.read_sidecar(root,self.contract["job_id"],self.sha,"production-compare")
            with self.assertRaisesRegex(b.BatchError,"ACTUAL_TRANSPORT_UNVERIFIED"):
                p.paired_production_append(root,root,root,self.contract["job_id"],self.sha,
                             "A","APPROVE",{},self.sha)
            with self.assertRaisesRegex(b.BatchError,"ACTUAL_TRANSPORT_UNVERIFIED"):
                release.paired_production_compare(root,root,root,self.contract["job_id"],self.sha)
            with self.assertRaisesRegex(b.BatchError,"ACTUAL_TRANSPORT_UNVERIFIED"):
                tui.paired_read_session_capture(self.contract,self.sha,"A",{},None,None)
            (root/p.PAIRED_V2/"orphan").write_bytes(b"x")
            with self.assertRaisesRegex(b.BatchError,"PRODUCTION_JOURNAL_PARTIAL_OR_FOREIGN"):
                p.paired_production_records(root,self.contract,self.sha,ready,self.gold,self.index)
        records.clear()
        run("A",b"malformed output")
        self.assertEqual(state()["consumed_slots"],1)
        self.assertEqual(state()["states"],{"A":"REVIEW_FAIL","B":"NEW"})
        self.assertEqual(state()["recovery_disposition"],"TERMINAL_NO_REPLAY")
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_SLOT_ORDER"):
            run("B",self.capture("B"))
        # An interrupted attempt consumes its reservation. A failure review
        # cannot be transplanted from a different state or attempt.
        del records[2:]
        prior=state()["tip_sha256"]
        attempt=state()["links"]["A"]["attempt"]
        failure=proof("FAILURE",{"contract_sha256":self.sha,"slot":"A",
                      "last_event_sha256":prior,"phase":"RESERVED","attempt_sha256":attempt,
                      "session_sha256":None,"inactive_confirmed":True})
        terminal={"last_event_sha256":prior,"failure_review_sha256":m.digest(failure),
                  "failure_evidence":failure,"inactive_confirmed":True}
        with self.assertRaisesRegex(b.BatchError,"PRODUCTION_FAILURE_PREIMAGE"):
            add("A","FAIL",{**terminal,"failure_review_sha256":"f"*64})
        add("A","FAIL",terminal)
        self.assertEqual(state()["consumed_slots"],1)
        self.assertEqual(state()["recovery_disposition"],"TERMINAL_NO_REPLAY")
        self.assertFalse(state()["live_execution_authorized"])

    def personal_review(self,raw,slot="A"):
        review=self.review(raw,slot)
        review.pop("containment_review_pass")
        return {**review,"schema":m.PERSONAL_REVIEW_SCHEMA,"access_scope_review_pass":True}

    def personal_trace(self,slot,raw):
        media=[{"name":"experiment.mp4"}]
        observation={"schema":"wp5_personal_manual_stage_v1",
                     "session_sha256":("2" if slot=="A" else "3")*64,
                     "prompt_sha256":b.digest(m.PROMPTS[slot].encode()),
                     "attachment_sha256":self.contract["source_sha256"],
                     "executable_sha256":self.contract["executable_sha256"],
                     "observed_model":m.MODEL,"observed_effort":m.EFFORT,
                     "media_envelope_sha256":m.digest(media),"access_scope_review_pass":True,
                     "cost_review_pass":True,"no_substitution":True}
        import json
        full=b"\n".join(json.dumps(row,ensure_ascii=False,separators=(",",":")).encode("utf-8")
                        for row in ({"type":"USER_INPUT","source":"USER_EXPLICIT","status":"DONE",
                                     "content":m.PROMPTS[slot],"media":media},
                                    {"type":"PLANNER_RESPONSE","source":"MODEL","status":"DONE",
                                     "content":raw.decode("utf-8")}))
        return observation,full

    def test_personal_config_exact_binding_no_authority(self):
        config={"schema":m.PERSONAL_CONFIG_SCHEMA,"source_sha256":self.contract["source_sha256"],
                "executable_sha256":self.contract["executable_sha256"],
                "history_sha256":self.contract["history_sha256"],"owner":"fixture",
                "source_provenance_note":"synthetic","cost_setting_note":"subscription only",
                "access_scope_note":"ordinary supported permissions","manual_submission":True,
                "sandbox":True,"permission_bypass":False,"no_extra_paid_usage":True}
        self.contract["config_sha256"]=m.digest(config)
        self.sha=m.digest(self.contract)
        result=m.personal_config(self.contract,self.sha,config)
        self.assertFalse(result["live_execution_authorized"])
        self.assertFalse(result["effective_access_verified"])
        self.assertEqual(result["authorized_reservations"],0)
        for changed in ({**config,"permission_bypass":True},{**config,"owner":""},
                        {**config,"source_sha256":"f"*64}):
            self.contract["config_sha256"]=m.digest(changed)
            with self.assertRaises(b.BatchError):
                m.personal_config(self.contract,m.digest(self.contract),changed)

    def test_personal_scoring_reuses_exact_metrics_and_is_not_v2(self):
        a,z=self.capture(),self.capture("B")
        old=self.evaluate(a,self.review(a),raw_b=z,review_b=self.review(z,"B"))
        ra,rb=self.personal_review(a),self.personal_review(z,"B")
        result=m.evaluate_personal_supplied(self.contract,self.sha,self.gold,self.index,a,ra,
                                            raw_b=z,review_b=rb)
        for k,v in old.items():self.assertEqual(result[k],v)
        self.assertFalse(result["actual_access_boundary_verified"])
        with self.assertRaises(b.BatchError):self.evaluate(a,ra)
        with self.assertRaises(b.BatchError):
            m.evaluate_personal_supplied(self.contract,self.sha,self.gold,self.index,a,self.review(a))
        ra["access_scope_review_pass"]=False
        self.assertFalse(m.evaluate_personal_supplied(self.contract,self.sha,self.gold,self.index,a,ra)
                         ["a_supplied_checks_pass"])
        with self.assertRaises(b.BatchError):
            m.evaluate_personal_supplied(self.contract,self.sha,self.gold,self.index,a,ra,raw_b=z,review_b=rb)

    def test_personal_capture_exact_trace_and_stage_binding(self):
        from ytresearch import wp5_tui_launch as tui
        raw=self.capture()
        observation,full=self.personal_trace("A",raw)
        capture=tui.personal_capture_payload(self.contract,self.sha,"A",observation,"9"*64,full,full)
        review=self.personal_review(raw)
        self.assertEqual(tui.personal_capture_review(self.contract,self.sha,"A",capture,review)[0],raw)
        for changed in ({**capture,"alias_sha256":"f"*64},{**capture,"trace_hex":full.hex()+"00"},
                        {**capture,"observation":{**observation,"access_scope_review_pass":False}}):
            with self.assertRaises(b.BatchError):
                tui.personal_capture_review(self.contract,self.sha,"A",changed,review)
        with self.assertRaises(b.BatchError):
            tui.personal_capture_review(self.contract,self.sha,"A",capture,
                                        {**review,"session_sha256":"f"*64})
        with self.assertRaisesRegex(b.BatchError,"ACTUAL_TRANSPORT_UNVERIFIED"):
            tui.require_paired_live_transport()

    def test_personal_full_primary_reuses_strict_alias_rule(self):
        from ytresearch import wp5_tui_launch as tui
        raw=b.json_bytes({"status":"COMPLETE","limitations":["x"*300],
                           "speech_events":[{"start_ms":0,"end_ms":300000,"precision_ms":1000,
                                             "state":"SPEECH","text":"alpha beta"}],"visual_events":[]})
        observation,full=self.personal_trace("A",raw)
        # Reproduce the observed strict interior syntax-error pattern.
        prefix=raw.decode("utf-8")[:180]
        _,degraded=self.personal_trace("A",(prefix+"\x01"+'"}').encode("utf-8"))
        classified=tui.personal_capture_payload(self.contract,self.sha,"A",observation,"9"*64,full,degraded)
        self.assertEqual(classified["capture_source"],tui.PAIRED_FULL_PRIMARY_SOURCE)
        self.assertEqual(bytes.fromhex(classified["response_hex"]),raw)
        self.assertEqual(bytes.fromhex(classified["alias_hex"]),degraded)
        # A valid conflicting body must still be rejected.
        other=b.json_bytes({"status":"COMPLETE","limitations":[],
                           "speech_events":[{"start_ms":0,"end_ms":300000,"precision_ms":1000,
                                             "state":"SPEECH","text":"other"}],"visual_events":[]})
        _,short=self.personal_trace("A",other)
        with self.assertRaises(b.BatchError):
            tui.personal_capture_payload(self.contract,self.sha,"A",observation,"9"*64,full,short)

    def test_personal_proposal_has_no_authority_or_b_shortcut(self):
        from ytresearch import wp5_authorization as auth
        readiness={"schema":"wp5_personal_manual_readiness_v1","contract_sha256":self.sha,
                   "history_sha256":self.contract["history_sha256"],"architecture_contract_sha256":"e"*64,
                   "status":"PERSONAL_MANUAL_PREPARED_NOT_AUTHORIZED","actual_authority_verified":False,
                   "live_execution_authorized":False,"authorized_submissions":0,"authorized_reservations":0}
        proposal=auth.personal_manual_proposal(self.contract,self.sha,readiness)
        self.assertEqual(proposal["slot"],"A")
        self.assertEqual(proposal["max_new_slots"],1)
        self.assertFalse(proposal["live_execution_authorized"])
        with self.assertRaises(b.BatchError):
            auth.personal_manual_proposal(self.contract,self.sha,{**readiness,"authorized_submissions":1})

    def test_personal_transaction_reuses_budget_and_stops_failed_a(self):
        from ytresearch import production_controller as p, wp5_authorization as auth, wp5_tui_launch as tui
        ready={"schema":"wp5_personal_manual_readiness_v1","contract_sha256":self.sha,
               "history_sha256":self.contract["history_sha256"],"architecture_contract_sha256":"e"*64,
               "status":"PERSONAL_MANUAL_PREPARED_NOT_AUTHORIZED","actual_authority_verified":False,
               "live_execution_authorized":False,"authorized_submissions":0,"authorized_reservations":0}
        records=[]
        def state():return p.personal_manual_reduce(self.contract,self.sha,ready,self.gold,self.index,records)
        def add(slot,action,evidence):
            rec,after=p.personal_manual_transition(self.contract,self.sha,ready,self.gold,self.index,
                                                   records,slot,action,evidence,state()["tip_sha256"])
            records.append(rec)
            self.assertEqual(state(),after)
            return m.digest(rec)
        def run(slot,text="alpha beta"):
            before=state()
            proposal=auth._personal_manual_proposal(self.contract,self.sha,ready,slot,before["tip_sha256"],
                                None if slot=="A" else before["links"]["A"]["REVIEW"])
            consent={"proposal_sha256":m.digest(proposal),"actor":"fixture",
                     "reason":"Synthetic personal manual transaction regression",
                     "confirmation":"APPROVE ONE "+slot}
            # Preserve the shared 25-character minimum; the rejected
            # rehearsal record must not advance the chain or consume a slot.
            if before["states"][slot]=="NEW" and (slot=="A" or before["states"]["A"]=="REVIEW_PASS"):
                for reason in ("synthetic only","x"*24):
                    with self.assertRaisesRegex(b.BatchError,"WP4_CONTROLLER_REVIEW_ATTESTATION_REQUIRED"):
                        add(slot,"APPROVE",{"proposal":proposal,"consent":{**consent,"reason":reason}})
                    self.assertEqual(state(),before)
            approved=add(slot,"APPROVE",{"proposal":proposal,"consent":consent})
            attempt=("a" if slot=="A" else "b")*64
            reserved=add(slot,"RESERVE",{"approval_sha256":approved,"attempt_sha256":attempt})
            raw=self.capture(slot,text)
            observation,trace=self.personal_trace(slot,raw)
            staged=add(slot,"STAGE",{"reservation_sha256":reserved,"attempt_sha256":attempt,
                                     "observation":observation})
            intent=add(slot,"INTENT",{"stage_sha256":staged,"attempt_sha256":attempt,
                                    "session_sha256":observation["session_sha256"],"manual_confirmation":"SUBMIT ONE "+slot})
            captured=add(slot,"CAPTURE",{"capture":tui.personal_capture_payload(self.contract,self.sha,slot,
                                                                     observation,intent,trace,trace)})
            receipt=state()["links"][slot]["receipt"]
            settled=add(slot,"SETTLE",{"capture_sha256":captured,"receipt_sha256":receipt,"inactive_confirmed":True})
            operator={"fixture":slot}
            review={**self.personal_review(raw,slot),"receipt_sha256":receipt,
                    "operator_review_sha256":m.digest(operator)}
            add(slot,"REVIEW",{"settlement_sha256":settled,"review":review,"operator_review":operator})
        run("A")
        self.assertEqual(state()["states"],{"A":"REVIEW_PASS","B":"NEW"})
        run("B")
        result=state()
        self.assertEqual(result["states"],{"A":"REVIEW_PASS","B":"REVIEW_PASS"})
        self.assertEqual(result["consumed_slots"],2)
        self.assertFalse(result["actual_settlement_verified"])
        self.assertEqual(result["authorized_submissions"],0)
        # Synthetic preimages exercise the real reader's exact shared path,
        # not actual dispatch or a second production budget.
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            self.assertEqual(p.personal_manual_records(root,self.contract,self.sha,ready,self.gold,self.index),[])
            for rec in records:
                b.write_once(root,p.PAIRED_V2/f"personal-{rec['sequence']:03d}.json",b.json_bytes(rec))
            self.assertEqual(p.personal_manual_records(root,self.contract,self.sha,ready,self.gold,self.index),records)
            with self.assertRaisesRegex(b.BatchError,"PERSONAL_STALE_TIP"):
                p.personal_manual_transition(self.contract,self.sha,ready,self.gold,self.index,
                                             records,"B","REVIEW",{},self.sha)
            with self.assertRaises(b.BatchError):
                p.paired_read_journal(root,self.contract,self.sha,domain="SYNTHETIC")
            with self.assertRaises(b.BatchError):
                p.paired_production_records(root,self.contract,self.sha,ready,self.gold,self.index)
            path=root/p.PAIRED_V2/"personal-001.json"
            path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaisesRegex(b.BatchError,"PERSONAL_RECORD_CANONICAL"):
                p.personal_manual_records(root,self.contract,self.sha,ready,self.gold,self.index)
        with self.assertRaises(b.BatchError):run("B")
        del records[:]
        run("A","wrong")
        self.assertEqual(state()["states"],{"A":"REVIEW_FAIL","B":"NEW"})
        self.assertEqual(state()["consumed_slots"],1)
        with self.assertRaisesRegex(b.BatchError,"PERSONAL_SLOT_ORDER"):run("B")

    def test_personal_plan_before_intent_and_observation_after(self):
        from ytresearch import production_controller as p, wp5_authorization as auth, wp5_tui_launch as tui
        ready={"schema":"wp5_personal_manual_readiness_v1","contract_sha256":self.sha,
               "history_sha256":self.contract["history_sha256"],"architecture_contract_sha256":"e"*64,
               "status":"PERSONAL_MANUAL_PREPARED_NOT_AUTHORIZED","actual_authority_verified":False,
               "live_execution_authorized":False,"authorized_submissions":0,"authorized_reservations":0}
        records=[]
        def state():return p.personal_manual_reduce(self.contract,self.sha,ready,self.gold,self.index,records)
        def add(action,evidence,*,schema=p.PERSONAL_PLAN_RECORD_SCHEMA):
            rec,after=p.personal_manual_transition(self.contract,self.sha,ready,self.gold,self.index,
                       records,"A",action,evidence,state()["tip_sha256"],record_schema=schema)
            records.append(rec)
            return m.digest(rec)
        proposal=auth.personal_manual_proposal(self.contract,self.sha,ready)
        approved=add("APPROVE",{"proposal":proposal,"consent":{"proposal_sha256":m.digest(proposal),
            "actor":"fixture","reason":"Synthetic pre-dispatch ordering regression only",
            "confirmation":"APPROVE ONE A"}})
        attempt="a"*64
        reserved=add("RESERVE",{"approval_sha256":approved,"attempt_sha256":attempt})
        obs,trace=self.personal_trace("A",self.capture())
        plan={k:v for k,v in obs.items() if k not in ("schema","attachment_sha256","media_envelope_sha256")}
        plan.update(schema="wp5_personal_manual_stage_plan_v2",intended_media_sha256=self.contract["source_sha256"])
        stage={"reservation_sha256":reserved,"attempt_sha256":attempt,"observation":plan}
        before=state()
        for bad in ({**plan,"media_envelope_sha256":obs["media_envelope_sha256"]},
                    {**plan,"intended_media_sha256":"f"*64}):
            with self.assertRaises(b.BatchError):add("STAGE",{**stage,"observation":bad})
        with self.assertRaises(b.BatchError):add("STAGE",stage,schema=p.PERSONAL_RECORD_SCHEMA)
        self.assertEqual(state(),before)
        staged=add("STAGE",stage)
        with self.assertRaises(b.BatchError):
            add("CAPTURE",{"capture":tui.personal_capture_payload(self.contract,self.sha,"A",obs,"f"*64,trace,trace)})
        intent=add("INTENT",{"stage_sha256":staged,"attempt_sha256":attempt,
                             "session_sha256":plan["session_sha256"],"manual_confirmation":"SUBMIT ONE A"})
        before=state()
        wrong={**obs,"session_sha256":"f"*64}
        with self.assertRaisesRegex(b.BatchError,"PERSONAL_CAPTURE_PLAN_MISMATCH"):
            add("CAPTURE",{"capture":tui.personal_capture_payload(self.contract,self.sha,"A",wrong,intent,trace,trace)})
        self.assertEqual(state(),before)
        captured=add("CAPTURE",{"capture":tui.personal_capture_payload(self.contract,self.sha,"A",obs,intent,trace,trace)})
        receipt=state()["links"]["A"]["receipt"]
        settled=add("SETTLE",{"capture_sha256":captured,"receipt_sha256":receipt,"inactive_confirmed":True})
        operator={"fixture":"A"}
        review={**self.personal_review(self.capture()),"receipt_sha256":receipt,
                "operator_review_sha256":m.digest(operator)}
        add("REVIEW",{"settlement_sha256":settled,"review":review,"operator_review":operator})
        result=state()
        self.assertEqual(result["states"],{"A":"REVIEW_PASS","B":"NEW"})
        self.assertEqual(result["consumed_slots"],1)
        self.assertFalse(result["actual_settlement_verified"])
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual(result["authorized_reservations"],0)

    def test_personal_native_session_capture_exact_fresh_pair(self):
        from unittest import mock
        from ytresearch import wp5_tui_launch as tui
        obs,trace=self.personal_trace("A",self.capture())
        obs["session_sha256"]=m.digest({"session_name":"fresh"})
        plan={k:v for k,v in obs.items() if k not in ("schema","attachment_sha256","media_envelope_sha256")}
        plan.update(schema="wp5_personal_manual_stage_plan_v2",intended_media_sha256=self.contract["source_sha256"])
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            brain=root/".gemini"/"antigravity-cli"/"brain"
            (brain/"old").mkdir(parents=True)
            with mock.patch.object(b.Path,"home",return_value=root):
                baseline=b.fresh_brain_dirs()
                session=brain/"fresh";session.mkdir()
                full=session/"transcript_full.jsonl";short=session/"transcript.jsonl"
                full.write_bytes(trace)
                def capture():
                    return tui.personal_capture_from_session(self.contract,self.sha,"A",plan,obs,baseline,"f"*64)
                with self.assertRaisesRegex(b.BatchError,"PRODUCTION_TRACE_PAIR_MISSING"):capture()
                sub=session/"nested";sub.mkdir()
                (sub/short.name).write_bytes(trace)
                with self.assertRaisesRegex(b.BatchError,"PRODUCTION_TRACE_PAIR_DIRECTORY"):capture()
                (sub/short.name).unlink();sub.rmdir();short.write_bytes(trace)
                self.assertEqual(capture(),tui.personal_capture_payload(self.contract,self.sha,"A",obs,"f"*64,trace,trace))
                read=b.read_bytes
                def changed(path,limit):
                    raw=read(path,limit)
                    if path==full:full.write_bytes(raw+b" ")
                    return raw
                with mock.patch.object(b,"read_bytes",side_effect=changed):
                    with self.assertRaisesRegex(b.BatchError,"PRODUCTION_TRACE_PAIR_CHANGED"):capture()
                full.write_bytes(trace)
                (brain/"another").mkdir()
                with self.assertRaisesRegex(b.BatchError,"AMBIGUOUS_NEW_SESSION"):capture()
        with self.assertRaisesRegex(b.BatchError,"WP5_PERSONAL_ACTUAL_CLIENT_BOUNDARY_UNVERIFIED"):
            tui.require_personal_live_transport()

    def test_personal_writer_blocks_before_mutation(self):
        from ytresearch import production_controller as p, wp5_tui_launch as tui
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with self.assertRaisesRegex(b.BatchError,"WP5_PERSONAL_ACTUAL_CLIENT_BOUNDARY_UNVERIFIED"):
                p.personal_manual_append(root,None,None,None,self.sha,"A","APPROVE",{},self.sha)
            self.assertEqual(list(root.iterdir()),[])
        with self.assertRaisesRegex(b.BatchError,"WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED"):
            tui.require_paired_live_transport()

    def test_personal_capture_file_import_is_exact(self):
        from ytresearch import wp5_tui_launch as tui
        observation,trace=self.personal_trace("A",self.capture())
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/"full.jsonl").write_bytes(trace)
            (root/"short.jsonl").write_bytes(trace)
            actual=tui.personal_capture_from_files(self.contract,self.sha,"A",observation,"f"*64,
                                                   root,"full.jsonl","short.jsonl")
            self.assertEqual(actual,tui.personal_capture_payload(self.contract,self.sha,"A",observation,
                                                                "f"*64,trace,trace))
            with self.assertRaisesRegex(b.BatchError,"PERSONAL_DISTINCT_TRACE_PATHS"):
                tui.personal_capture_from_files(self.contract,self.sha,"A",observation,"f"*64,
                                                root,"full.jsonl","full.jsonl")

    def test_personal_pre_a_cli_routes_read_only(self):
        from unittest.mock import patch
        from ytresearch import av_cli,wp5_release_acceptance as release
        argv=["extract-export",self.contract["job_id"],"--root","av",
              "--source-root","source","--paired-production-root","prod",
              "--paired-contract-sha256",self.sha,"--paired-phase"]
        for phase,fn in (("personal-pre-a","personal_manual_pre_a"),("personal-status","personal_manual_status")):
            with patch.object(release,fn,return_value={"status":"PERSONAL_MANUAL_READ_ONLY",
                                                       "authorized_submissions":0}) as call:
                self.assertEqual(av_cli.main(argv+[phase]),0)
                call.assert_called_once_with("prod","av","source",self.contract["job_id"],self.sha)

    def test_v7_prompt_bytes_match_locked_policy(self):
        import re
        policy=(Path(__file__).resolve().parents[1]/"docs"/"FINAL_SCOPE.md").read_text(encoding="utf-8")
        def block(name):
            return re.search("BEGIN "+name+r"\n\n([\s\S]*?)\n\nEND "+name,policy)[1]
        common=block("COMMON_SPEECH_V7").rstrip("\n")
        prompts=m.v7_prompt_bytes()
        self.assertEqual(prompts["common"],common.encode("utf-8"))
        for slot,name in (("A","SPEECH_ONLY_V7"),("B","JOINT_VISUAL_V7")):
            expected=(common+"\n\n"+block(name).rstrip("\n")+"\n").encode("utf-8")
            self.assertEqual(prompts[slot],expected)
            self.assertTrue(prompts[slot].startswith(prompts["common"]+b"\n\n"))
            self.assertNotIn(b"\r",prompts[slot])
            self.assertFalse(prompts[slot].startswith(b"\xef\xbb\xbf"))
            self.assertNotEqual(prompts[slot],m.PROMPTS[slot].encode("utf-8"))
        m.validate(self.contract,self.sha)

    def test_v7_prompt_preparation_binding_no_legacy_authority(self):
        prepare={k:self.contract[k] for k in ("executable_sha256","code_head","ci_run_id","timeout_seconds")}
        prepare.update(code_head="b"*40,ci_run_id=2)
        bound,files=m.v7_prompt_artifacts(self.contract,self.sha,"9"*64,prepare)
        key=m.digest(bound)
        self.assertEqual(bound["legacy_contract_sha256"],self.sha)
        self.assertEqual(bound["architecture_contract_sha256"],"9"*64)
        self.assertEqual(bound["common_prompt_sha256"],b.digest(files["prompt-common.txt"]))
        for row in bound["slots"]:
            self.assertEqual(row["prompt_sha256"],b.digest(files["prompt-"+row["id"].lower()+".txt"]))
        self.assertEqual(bound["authorized_reservations"],0)
        self.assertFalse(bound["live_execution_authorized"])
        self.assertEqual(bound["model_requests"],0)
        with self.assertRaises(b.BatchError):
            m.validate(bound,key)
        for altered in ({**prepare,"executable_sha256":"0"*64},
                        {**prepare,"ci_run_id":True},{**prepare,"timeout_seconds":601}):
            with self.assertRaises(b.BatchError):
                m.v7_prompt_artifacts(self.contract,self.sha,"9"*64,altered)
        changed,_=m.v7_prompt_artifacts(self.contract,self.sha,"9"*64,{**prepare,"ci_run_id":3})
        self.assertNotEqual(m.digest(changed),key)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            path=m.seal_sidecar(root,self.contract["job_id"],key,m.V7_PREP_PHASE,files)
            self.assertEqual(m.read_sidecar(root,self.contract["job_id"],key,m.V7_PREP_PHASE),files)
            self.assertEqual(m.seal_sidecar(root,self.contract["job_id"],key,m.V7_PREP_PHASE,files),path)
            with self.assertRaises(b.BatchError):
                m.seal_sidecar(root,self.contract["job_id"],key,m.V7_PREP_PHASE,
                               {**files,"prompt-a.txt":files["prompt-a.txt"]+b"x"})
            (root/path/"prompt-a.txt").write_bytes(files["prompt-a.txt"]+b"x")
            with self.assertRaises(b.BatchError):
                m.read_sidecar(root,self.contract["job_id"],key,m.V7_PREP_PHASE)
        m.validate(self.contract,self.sha)

    def test_workflow_pin_only(self):
        old=f"git show {fence.PREVIOUS_PIN}:tools/check_final_scope.py | python - {fence.PREVIOUS_PIN}".encode()
        raw=b"before\n"+old+b"\nafter\n"
        self.assertEqual(fence.expected_workflow(raw,"a"*40),
                         raw.replace(fence.PREVIOUS_PIN.encode(),b"a"*40))
        with self.assertRaises(ValueError):
            fence.expected_workflow(raw+old,"a"*40)



class LocalASRTests(unittest.TestCase):
    def model(self):
        manifest={"schema":m.LOCAL_ASR_MODEL_SCHEMA,"model":"Systran/faster-whisper-large-v3",
                  "revision":"edaa852ec7e145841d8ffdb056a99866b5f0a478",
                  "files":{k:{"size_bytes":1,"sha256":"a"*64} for k in m.LOCAL_ASR_FILES},
                  "versions":{k:"fixture" for k in m.LOCAL_ASR_PACKAGES}}
        return {"manifest":manifest,"manifest_sha256":m.digest(manifest)}

    def segment(self,start,end,text,**kwargs):
        return {"start":start,"end":end,"text":text,"avg_logprob":-0.2,
                "no_speech_prob":0.01,"compression_ratio":1.1,"temperature":0,**kwargs}

    def evidence(self,segments):
        binding={"duration_ms":1000,"job_id":"a"*64}
        return {"schema":m.LOCAL_ASR_SCHEMA,"binding":binding,"model":self.model(),
                "config":dict(m.LOCAL_ASR_CONFIG),"audio":{"sample_rate":16000,
                "samples":16400,"start_sample":0,"audio_tail_samples":400,"pcm_sha256":"c"*64},
                "segments":segments,"language":{"language":"ko","language_probability":0.9}}

    def row(self,start,end,state,text=""):
        return {"type":"SPEECH","time_ms":start,"start_ms":start,"end_ms":end,
                "state":state,"text":text,"chunk":1,"precision_ms":100,"response_sha256":"b"*64}

    def test_local_asr_gap_projection_preserves_original_and_uncertainty(self):
        base=[self.row(0,100,"SPEECH","existing"),self.row(100,1000,"MISSING")]
        evidence=self.evidence([self.segment(0.05,0.15,"crosses boundary"),
            self.segment(0.2,0.4," raw candidate "),self.segment(0.5,0.6,"uncertain",avg_logprob=-1.1),
            self.segment(0.9,1.01,"crosses video end")])
        m.local_asr_validate(evidence,evidence["binding"])
        result,metrics=m.local_asr_project(base,evidence,"d"*64)
        self.assertEqual(result[0],base[0])
        self.assertEqual([(r["start_ms"],r["end_ms"],r["state"]) for r in result],
                         [(0,100,"SPEECH"),(100,200,"MISSING"),(200,400,"SPEECH"),
                          (400,1000,"MISSING")])
        self.assertEqual(result[2]["text"]," raw candidate ")
        self.assertIsNone(result[2]["response_sha256"])
        self.assertEqual(result[2]["origin"],"LOCAL_ASR_CANDIDATE")
        self.assertTrue(result[2]["review_required"])
        self.assertEqual(metrics,{"candidate_segments":1,"unprojected_segments":3,
                                  "candidate_ms":200,"remaining_missing_ms":700})
        self.assertEqual(base[1]["start_ms"],100)

    def test_local_asr_empty_and_invalid_evidence(self):
        from copy import deepcopy
        evidence=self.evidence([])
        m.local_asr_validate(evidence,evidence["binding"])
        base=[self.row(0,1000,"MISSING")]
        self.assertEqual(m.local_asr_project(base,evidence,"d"*64)[0],base)
        for change in ("binding","model","offset","overlap","outside","nonfinite"):
            changed=deepcopy(evidence)
            if change=="binding":changed["binding"]["job_id"]="e"*64
            if change=="model":changed["model"]["manifest"]["versions"]["av"]="other"
            if change=="offset":changed["audio"]["start_sample"]=1
            if change=="overlap":changed["segments"]=[self.segment(.1,.4,"a"),self.segment(.3,.5,"b")]
            if change=="outside":changed["segments"]=[self.segment(.1,2,"a")]
            if change=="nonfinite":changed["segments"]=[self.segment(.1,.2,"a",avg_logprob=float("nan"))]
            with self.subTest(change=change),self.assertRaises(b.BatchError):
                m.local_asr_validate(changed,evidence["binding"])

    def test_local_asr_model_preflight_exact_files_and_runtime(self):
        from unittest.mock import patch
        from importlib.metadata import PackageNotFoundError
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve()
            with self.assertRaises(b.BatchError):
                m.local_asr_model(root)
            for name in m.LOCAL_ASR_FILES:
                (root/name).write_bytes(b"fixture")
            (root/"preprocessor_config.json").write_bytes(b.json_bytes({"feature_size":128,"sampling_rate":16000}))
            manifest=self.model()["manifest"]
            manifest["files"]={name:{"size_bytes":(root/name).stat().st_size,"sha256":b.sha(root/name)}
                               for name in m.LOCAL_ASR_FILES}
            (root/"ytr-asr-model.json").write_bytes(b.json_bytes(manifest))
            with patch("importlib.metadata.version",return_value="fixture"):
                self.assertEqual(m.local_asr_model(root)["manifest_sha256"],m.digest(manifest))
                (root/"tokenizer.json").unlink()
                with self.assertRaises(b.BatchError):
                    m.local_asr_model(root)
                (root/"tokenizer.json").write_bytes(b"fixture")
            with patch("importlib.metadata.version",side_effect=PackageNotFoundError):
                with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_DEPENDENCY_REQUIRED"):
                    m.local_asr_model(root)
            with patch("importlib.metadata.version",return_value="changed"):
                with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_RUNTIME_CHANGED"):
                    m.local_asr_model(root)

    def test_local_asr_infer_consumes_single_generator_fixed_options(self):
        import sys
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        segment=SimpleNamespace(**self.segment(.1,.2,"fixture"))
        engine=Mock()
        engine.model=SimpleNamespace(is_multilingual=True,n_mels=128)
        engine.transcribe.return_value=(iter([segment]),SimpleNamespace(language="ko",language_probability=.9))
        constructor=Mock(return_value=engine)
        with patch.dict(sys.modules,{"faster_whisper":SimpleNamespace(WhisperModel=constructor)}):
            rows,language=m.local_asr_infer("fixture","pcm")
        constructor.assert_called_once_with("fixture",device="cpu",compute_type="int8",local_files_only=True)
        engine.transcribe.assert_called_once_with("pcm",task="transcribe",language=None,beam_size=5,
            temperature=0.0,word_timestamps=False,vad_filter=False,initial_prompt=None,
            condition_on_previous_text=False)
        self.assertEqual(rows,[self.segment(.1,.2,"fixture")])
        self.assertEqual(language,{"language":"ko","language_probability":.9})



    def test_local_asr_raw_diagnostics_preserve_and_reject_individual_rows(self):
        from copy import deepcopy
        rows=[self.segment(.01,.05,"valid original "),
              self.segment(.1,.2,"bad confidence",no_speech_prob=1.2),
              self.segment(.25,.25,"zero duration"),
              self.segment(.3,.4,"overlap one"),
              self.segment(.35,.45,"overlap two"),
              self.segment(.5,.6,"nonfinite",avg_logprob=float("nan")),
              self.segment(.7,1.2,"beyond audio"),
              self.segment(.8,.9,"other valid")]
        legacy=self.evidence(rows)
        intent={k:legacy[k] for k in ("binding","model","config","audio")}
        intent["schema"]="av_local_asr_intent_v1"
        capture=m.local_asr_raw_capture(intent,rows,legacy["language"])
        raw=b.json_bytes(capture)
        self.assertEqual(capture["segments"][5]["avg_logprob"],{"nonfinite_float":"nan"})
        evidence=m.local_asr_admit(m.strict_json(raw),intent["binding"])
        self.assertEqual(evidence["segments"],[rows[0],rows[7]])
        self.assertEqual(evidence["raw_capture_sha256"],b.digest(raw))
        self.assertEqual(evidence["rejected_segments"],[
            {"index":1,"reasons":["NO_SPEECH_RANGE"]},
            {"index":2,"reasons":["NONPOSITIVE_DURATION"]},
            {"index":3,"reasons":["OVERLAP"]},{"index":4,"reasons":["OVERLAP"]},
            {"index":5,"reasons":["NONFINITE_OR_TYPE_AVG_LOGPROB"]},
            {"index":6,"reasons":["AUDIO_RANGE"]}])
        m.local_asr_validate(evidence,intent["binding"])
        base=[self.row(0,1000,"MISSING")]
        result,metrics=m.local_asr_project(base,evidence,m.digest(evidence))
        self.assertEqual([r["text"] for r in result if r["state"]=="SPEECH"],
                         ["valid original ","other valid"])
        self.assertEqual(metrics["remaining_missing_ms"],860)
        for field in ("segments","rejected_segments","raw_capture_sha256"):
            damaged=deepcopy(evidence)
            damaged[field]=[] if field!="raw_capture_sha256" else "f"*64
            with self.subTest(field=field),self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_ADMISSION_CHANGED"):
                m.local_asr_validate(damaged,intent["binding"])

    def test_local_asr_reversed_order_all_invalid_stays_missing(self):
        rows=[self.segment(.5,.6,"later"),self.segment(.1,.2,"earlier"),
              self.segment(.8,.9,"wrong temperature",temperature=.2)]
        old=self.evidence(rows)
        intent={k:old[k] for k in ("binding","model","config","audio")}
        intent["schema"]="av_local_asr_intent_v1"
        raw=m.local_asr_raw_capture(intent,rows,old["language"])
        result=m.local_asr_admit(raw,intent["binding"])
        self.assertEqual(result["segments"],[])
        self.assertEqual(result["rejected_segments"],[
            {"index":0,"reasons":["ORDER"]},{"index":1,"reasons":["ORDER"]},
            {"index":2,"reasons":["TEMPERATURE"]}])
        base=[self.row(0,1000,"MISSING")]
        self.assertEqual(m.local_asr_project(base,result,m.digest(result))[0],base)
        # Global envelope problems cannot be downgraded to row rejection.
        raw["language"]={"language":"ko","language_probability":2}
        with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_LANGUAGE"):
            m.local_asr_admit(raw,intent["binding"])



    def test_local_asr_exact_observed_float_boundary_cache_reprojection(self):
        import math
        from copy import deepcopy
        old=self.evidence([])
        old["binding"]["duration_ms"]=200300
        old["audio"].update(samples=3205840,audio_tail_samples=1040)
        rows=[self.segment(48.6,54.400000000000006,"first"),
              self.segment(54.4,56.4,"second")]
        intent={k:old[k] for k in ("binding","model","config","audio")}
        intent["schema"]="av_local_asr_intent_v1"
        raw=m.local_asr_raw_capture(intent,rows,old["language"])
        v2=m.local_asr_admit(raw,intent["binding"])
        frozen=b.json_bytes(v2)
        self.assertEqual(v2["rejected_segments"],[
            {"index":0,"reasons":["OVERLAP"]},{"index":1,"reasons":["OVERLAP"]}])
        v3=m.local_asr_reproject_evidence(v2,intent["binding"])
        self.assertEqual(v3["segments"],rows)
        self.assertEqual(v3["rejected_segments"],[])
        self.assertEqual(v3["prior_evidence_sha256"],b.digest(frozen))
        self.assertEqual(v3["raw_capture"],raw)
        self.assertEqual(b.json_bytes(v2),frozen)
        m.local_asr_validate(v2,intent["binding"])
        m.local_asr_validate(v3,intent["binding"])
        base=[self.row(0,200300,"MISSING")]
        result,metrics=m.local_asr_project(base,v3,m.digest(v3))
        self.assertEqual(metrics["candidate_ms"],7800)
        self.assertEqual([(r["start_ms"],r["end_ms"]) for r in result if r["state"]=="SPEECH"],
                         [(48600,54400),(54400,56400)])
        bad=deepcopy(v3);bad["prior_evidence_sha256"]="f"*64
        with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_REPROJECTION_CHANGED"):
            m.local_asr_validate(bad,intent["binding"])
        # Two ULPs and genuine sub-ms overlap remain rejected.
        for start in (math.nextafter(54.4,-math.inf),54.3999,54.39):
            changed=deepcopy(raw);changed["segments"][1]["start"]=start
            prior=m.local_asr_admit(changed,intent["binding"])
            corrected=m.local_asr_reproject_evidence(prior,intent["binding"])
            self.assertEqual(corrected["segments"],[])
            self.assertEqual(corrected["rejected_segments"],prior["rejected_segments"])


if __name__=="__main__":
    unittest.main()
