"""Quality scoring regressions, real generated media, no actual model/OCR."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import av_fixture as fixture,av_quality as q,av_checkpoint as c
from ytresearch import av_source as s,research_batch as b,av_extract as e


class MetricTests(unittest.TestCase):


    def test_selected_chart_label_order_and_legacy_order(self):
        gold=['Linear','2','1','0','0','1','2','Step','Log','100','10','1','0','1','2','Step']
        actual=['Linear','Log','2','100','1','10','0','1','0','1','2','0','1','2','Step','Step']
        self.assertEqual(q.chart_label_stats([(gold,actual)],selected=True),q.counts(16,16,16))
        self.assertEqual(q.chart_label_stats([(gold,actual)],selected=False),q.counts(16,16,2))

    def test_selected_chart_label_duplicates_and_wrong_text(self):
        result=q.chart_label_stats([(['x','x','y'],['x','y','y','Y'])],selected=True)
        self.assertEqual(result,q.counts(3,4,2))
        self.assertEqual(q.chart_label_stats([(['x'],[]),([],['x'])],selected=True),q.counts(1,1,0))
        self.assertEqual(q.chart_label_stats([([],[])],selected=True),q.counts(0,0,0))

    def test_paddle_projection_and_span_metrics(self):
        p={"slide":[],"code":[{"visible_line":None}],"terminal":[{"text":"Done"}],
           "formula":[{"latex_candidates":[r"\frac{3}{7}"]}],
           "table":[{"cells":[{"row":0,"column":0,"rowspan":1,"colspan":2,"text":"Header"}]}],
           "chart":[],"diagram":[{"links":[{"from":"Client","symbol":"→","to":"Server"}]}]}
        out=q.paddle_units(p)
        self.assertEqual(out["code"],[None])
        self.assertEqual(out["table"],[["Header",None]])
        self.assertEqual(out["table_spans"],[[0,0,1,2,"Header"]])
        self.assertEqual(out["diagram"],[["Client","→","Server"]])
        self.assertEqual(q.multiset_stats([([[0,0,1,2,"Header"]],[[0,0,1,1,"Header"]])])["correct"],0)

    def test_formula_tokens_keep_structure_and_penalize_extra_cells(self):
        a=r"\begin{bmatrix}1&0\\0&1\end{bmatrix}"
        z=r"\begin{bmatrix}1&0&{}\\0&1&{}\end{bmatrix}"
        self.assertEqual(q.formula_token_stats([([a],[a])])["precision"],1)
        metric=q.formula_token_stats([([a],[z])])
        self.assertEqual(metric["recall"],1)
        self.assertLess(metric["precision"],1)

    def test_chart_pixel_tolerance_not_wide_uncertainty(self):
        pred={"plot":0,"point":{"x_label":1,"pixel":[100,53],"y_interval":[0,10]},
              "x_fit":[.01,0],"y_fit":[-.02,2],"scale":"linear"}
        gold=[[0,1,1]]
        self.assertEqual(q.chart_point_stats([(gold,[pred],2)])["correct"],0)
        self.assertEqual(q.chart_point_stats([(gold,[pred],3)])["correct"],1)

    def test_selected_applicability_does_not_hide_missing_or_false_positive_types(self):
        none=q.counts(0,0,0)
        types={k:none for k in q.KINDS}
        metrics={k:none for k in ("formula_tokens","terminal","table_spans","chart_axis_labels","chart_points")}
        types["formula"]=q.counts(1,0,0)
        types["diagram"]=q.counts(0,1,0)
        types["chart_series"]=q.counts(1,1,0)
        metrics["chart_points"]=q.counts(1,1,1)
        na=q.selected_applicability(types,metrics)
        self.assertNotIn("formula_exact",na)
        self.assertNotIn("formula_tokens_required",na)
        self.assertNotIn("diagram_exact",na)
        self.assertIn("chart_series_exact",na)
        self.assertNotIn("chart_points_required",na)
        self.assertIn("table_exact",na)

    def test_selected_reference_coverage_is_per_window_and_per_anchor(self):
        table={"table":[["Header",None],["A","B"]],
               "table_spans":[[0,0,1,2,"Header"],[1,0,1,1,"A"],[1,1,1,1,"B"]]}
        chart={"chart_series":[[0,1,2],[0,2,3]],
               "chart_points":[[0,1,2],[0,2,3]]}
        windows=[{"id":"table","expected":table},
                 {"id":"chart","expected":chart}]
        self.assertEqual(q.selected_reference_gaps(windows),[])
        windows.append({"id":"missing","expected":{"table":[["C"]],
                        "chart_series":[[0,1,2]]}})
        self.assertEqual(q.selected_reference_gaps(windows),
                         [{"window_id":"missing","kind":"table_spans"},
                          {"window_id":"missing","kind":"chart_points"}])
        windows.pop()
        table["table_spans"].pop()
        chart["chart_points"].pop()
        self.assertEqual(q.selected_reference_gaps(windows),
                         [{"window_id":"table","kind":"table_spans"},
                          {"window_id":"chart","kind":"chart_points"}])

    def test_cer_wer_and_unicode(self):
        self.assertEqual(q.edit_distance("abc","axc"),1)
        x=q.text_stats([("가 나","가나"),("a b","a c")])
        self.assertEqual(x["raw_edits"],2)
        self.assertEqual(x["word_edits"],3)
        self.assertEqual(q.text_stats([("e\u0301","é")])["normalized_cer"],0)
        self.assertIsNone(q.text_stats([("","extra")])["raw_cer"])

    def test_missing_wrong_duplicate_are_penalized(self):
        x=q.exact_stats([(["a","b"],["a","a","b"]),(["c"],[])])
        self.assertEqual((x["correct"],x["expected"],x["predicted"]),(1,3,3))
        self.assertEqual(x["recall"],1/3)
        self.assertIsNone(q.exact_stats([([],[])])["recall"])

    def test_table_cell_units_and_row_shape(self):
        a=[["name","count"],["Alpha","2"]]
        z=[["name","count"],["Alpha","3"]]
        self.assertEqual(q.table_stats([(a,z)])["recall"],0.75)
        self.assertEqual(q.exact_stats([(a,z)])["recall"],0.5)

    def test_short_table_row_does_not_shift_later_coordinates(self):
        a=[["A","B"],["C","D"]]
        z=[["A"],["C","D"]]
        result=q.table_stats([(a,z)])
        self.assertEqual(result["correct"],3)
        self.assertEqual(result["recall"],0.75)
        self.assertEqual(result["precision"],1)
        result=q.table_stats([(a,[["A","B","extra"],["C","D"]])])
        self.assertEqual(result["correct"],4)
        self.assertEqual(result["extra_or_wrong"],1)

    def test_matching_text_cannot_accept_incomplete_speech(self):
        gold={"duration_ms":1000,"speech_applicability":"REFERENCE_REQUIRED",
              "speech":[{"start_ms":0,"end_ms":1000,"text":"hello"}]}
        row={"type":"SPEECH","start_ms":0,"end_ms":1000,"text":"hello",
             "state":"CAPTURED_REQUESTED_SCOPE"}
        result=q.speech_score(gold,[row])
        self.assertEqual(result["metrics"]["normalized_cer"],0)
        self.assertEqual(result["noncomplete_windows"],1)
        self.assertFalse(q.speech_threshold(result))
        row["state"]="CAPTURED_COMPLETE_SELF_REPORT"
        self.assertTrue(q.speech_threshold(q.speech_score(gold,[row])))
        row["text"]=" "
        result=q.speech_score(gold,[row])
        self.assertEqual(result["missing_windows"],1)
        self.assertFalse(q.speech_threshold(result))

    def test_speech_exact_windows_and_abstention(self):
        gold={"duration_ms":2000,"speech_applicability":"REFERENCE_REQUIRED",
              "speech":[{"start_ms":0,"end_ms":1000,"text":"hello"},
                        {"start_ms":1000,"end_ms":2000,"text":"world"}]}
        rows=[{"type":"SPEECH","start_ms":0,"end_ms":1000,"text":"hello","state":"CAPTURED"},
              {"type":"SPEECH","start_ms":1000,"end_ms":2000,"text":None,"state":"NOT_EXTRACTED"}]
        out=q.speech_score(gold,rows)
        self.assertEqual(out["missing_windows"],1)
        self.assertEqual(out["metrics"]["normalized_cer"],0.5)
        rows[1]["start_ms"]=1001
        with self.assertRaises(b.BatchError):
            q.speech_score(gold,rows)

    def test_speech_unmatched_window_not_reassigned(self):
        gold={"duration_ms":2000,"speech_applicability":"REFERENCE_REQUIRED",
              "speech":[{"start_ms":0,"end_ms":1000,"text":"hello"},
                        {"start_ms":1000,"end_ms":2000,"text":"world"}]}
        out=q.speech_score(gold,[{"type":"SPEECH","start_ms":0,"end_ms":2000,
                                  "text":"hello world","state":"CAPTURED"}])
        self.assertEqual(out["missing_windows"],2)
        self.assertEqual(out["unmatched_prediction_windows"],1)
        self.assertGreater(out["metrics"]["normalized_cer"],1)


class RenderedFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="avq",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root=Path(cls.tmp.name).resolve()
        cls.src=cls.root/"s";cls.out=cls.root/"o"
        cls.src.mkdir();cls.out.mkdir()
        fixture.generate(cls.src)
        cls.gold=json.loads((cls.src/"gold.json").read_text(encoding="utf-8"))
        cls.doc=s.resolve(cls.src,local_media="fixture.mp4")
        cls.key=c.prepare(cls.out,cls.src,cls.doc)
        with patch.object(e,"tesseract",side_effect=AssertionError("no OCR")):
            c.execute(cls.out,cls.src,cls.key)

    def test_rendered_visual_state_and_missing_ocr(self):
        report=q.evaluate(self.out,self.key,self.gold)
        self.assertEqual(report["fixture_marker"]["expected"],8)
        self.assertEqual(report["fixture_marker"]["matched"],8)
        self.assertEqual(report["screen_text"]["normalized_cer"],1)
        self.assertEqual(report["typed"]["chart_series"]["recall"],0)
        self.assertTrue(report["speech"]["correct_silence"])
        self.assertIn("speech_cer",report["fixture_not_applicable"])
        self.assertEqual(report["typed"]["table"]["expected"],6)
        self.assertFalse(report["fixture_thresholds_met"])
        self.assertEqual(report["offline_product_exit"],"BLOCKED")
        self.assertEqual(report["model_requests"],0)
        self.assertFalse(report["release_ready"])

    def test_wrong_gold_binding_and_partition(self):
        bad=copy.deepcopy(self.gold);bad["source_sha256"]="0"*64
        with self.assertRaisesRegex(b.BatchError,"AV_GOLD_SOURCE_MISMATCH"):
            q.evaluate(self.out,self.key,bad)
        bad=copy.deepcopy(self.gold);bad["windows"][0]["end_ms"]-=1
        with self.assertRaisesRegex(b.BatchError,"AV_GOLD_WINDOW_INVALID"):
            q.evaluate(self.out,self.key,bad)

    def test_gold_not_passed_to_extraction(self):
        # Evaluate altered reference only after the same sealed job exists.
        bad=copy.deepcopy(self.gold);bad["windows"][0]["marker_rgb"]=[0,0,0]
        report=q.evaluate(self.out,self.key,bad)
        self.assertEqual(report["fixture_marker"]["matched"],7)
        self.assertFalse(report["threshold_checks"]["fixture_marker_recall"])

    def test_nonempty_ocr_prediction_is_scored_not_gold_injected(self):
        key=c.prepare(self.out,self.src,self.doc,ocr=True)
        raw=("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
             "5\t1\t1\t1\t1\t1\t40\t55\t80\t20\t95\tUnrelated\n"
             "5\t1\t1\t1\t2\t1\t40\t120\t80\t20\t95\tPrediction\n").encode()
        with patch.object(e,"tesseract",return_value=raw):
            c.execute(self.out,self.src,key)
        report=q.evaluate(self.out,key,self.gold)
        self.assertGreater(report["screen_text"]["raw_edits"],0)
        self.assertGreater(report["typed"]["slide"]["predicted"],0)
        self.assertGreater(report["typed"]["slide"]["extra_or_wrong"],0)
        self.assertFalse(report["fixture_thresholds_met"])
        self.assertEqual(report["offline_product_exit"],"BLOCKED")

    def test_candidate_projection_preserves_abstentions(self):
        side={k:[] for k in ("slide_views","code_views","formula_candidates",
                            "table_candidates","chart_candidates","diagram_arrow_candidates")}
        side["formula_candidates"]=[{"frame_id":"f","latex_candidate":None}]
        side["chart_candidates"]=[{"frame_id":"f","observed_text":["Loss"],"series":None}]
        result=q.projection(side,"f")
        self.assertEqual(result["formula"],[])
        self.assertEqual(result["chart_labels"],["Loss"])
        self.assertEqual(result["chart_series"],[])


if __name__=="__main__":
    unittest.main()
