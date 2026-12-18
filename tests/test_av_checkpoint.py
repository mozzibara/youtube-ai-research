"""Offline checkpoint, CLI, and visual sidecar regressions."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from ytresearch import av_checkpoint as c,av_cli as cli,av_visual as v
from ytresearch import av_source as s,av_extract as e,research_batch as b
from ytresearch import av_structure as st


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="av3",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.src=self.root/"s"
        self.out=self.root/"o"
        self.src.mkdir()
        self.out.mkdir()
        subprocess.run([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi",
                        "-i","color=c=blue:size=160x120:rate=5:duration=3","-an",
                        "-c:v","libx264","-pix_fmt","yuv420p",str(self.src/"fixture.mp4")],
                       capture_output=True,check=True,timeout=30)
        self.doc=s.resolve(self.src,local_media="fixture.mp4")

    def prepare(self,**kw):
        return c.prepare(self.out,self.src,self.doc,**kw)

    def base(self,key):
        return Path("av-jobs")/key

    def test_bucket_interruption_explicit_resume(self):
        key=self.prepare()
        original=c.Journal.bucket
        def stop(j,*args):
            original(j,*args)
            raise b.BatchError("FIXTURE_INTERRUPTED")
        with patch.object(c.Journal,"bucket",stop):
            with self.assertRaisesRegex(b.BatchError,"FIXTURE_INTERRUPTED"):
                c.execute(self.out,self.src,key)
        self.assertGreater(c.progress(self.out,key)["bucket_records_observed"],0)
        with self.assertRaisesRegex(b.BatchError,"RESUME_REQUIRED"):
            c.execute(self.out,self.src,key)
        result=c.execute(self.out,self.src,key,resume=True)
        self.assertEqual(result["status"],"REVIEW_REQUIRED_COMPLETE")
        self.assertEqual(result["model_requests"],0)
        c.verify(self.out,key)

    def test_ocr_checkpoint_resume_skips_sealed_engine_work(self):
        key=self.prepare(ocr=True)
        raw=("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
             "5\t1\t1\t1\t1\t1\t1\t1\t20\t8\t95\tExample\n").encode()
        original=c.Journal.seal_ocr
        def stop(j,*args):
            original(j,*args)
            raise b.BatchError("FIXTURE_OCR_INTERRUPTED")
        with patch.object(e,"tesseract",return_value=raw),patch.object(c.Journal,"seal_ocr",stop):
            with self.assertRaisesRegex(b.BatchError,"FIXTURE_OCR_INTERRUPTED"):
                c.execute(self.out,self.src,key)
        with patch.object(e,"tesseract",side_effect=AssertionError("duplicate OCR")), \
             patch.object(v,"scan",side_effect=AssertionError("scan already sealed")):
            self.assertEqual(c.execute(self.out,self.src,key,resume=True)["status"],
                             "REVIEW_REQUIRED_COMPLETE")

    def test_pause_and_resume(self):
        key=self.prepare()
        c.pause(self.out,key)
        with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_PAUSED"):
            c.execute(self.out,self.src,key)
        self.assertEqual(c.execute(self.out,self.src,key,resume=True)["status"],"REVIEW_REQUIRED_COMPLETE")

    def test_cooperative_contention(self):
        key=self.prepare()
        with c.owner(self.out,self.base(key)):
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_JOB_BUSY"):
                c.execute(self.out,self.src,key,resume=True)

    def test_changed_source_blocks_resume(self):
        key=self.prepare()
        (self.src/"fixture.mp4").write_bytes(b"invalid")
        with self.assertRaises(Exception):
            c.execute(self.out,self.src,key,resume=True)

    def test_tampered_bucket_not_repaired(self):
        key=self.prepare()
        original=c.Journal.bucket
        def stop(j,*args):
            original(j,*args)
            raise b.BatchError("FIXTURE_INTERRUPTED")
        with patch.object(c.Journal,"bucket",stop),self.assertRaises(b.BatchError):
            c.execute(self.out,self.src,key)
        path=next((self.out/self.base(key)/"cp").glob("b*.json"))
        path.write_bytes(b"{}")
        with self.assertRaises(Exception):
            c.execute(self.out,self.src,key,resume=True)
        self.assertEqual(path.read_bytes(),b"{}")

    def call(self,*args):
        out=StringIO()
        with redirect_stdout(out):
            code=cli.main(list(args))
        return code,json.loads(out.getvalue())

    def test_single_cli_plan_resume_export(self):
        code,plan=self.call("extract-video","--root",str(self.out),"--source-root",str(self.src),
                            "--local-media","fixture.mp4")
        self.assertEqual(code,0)
        self.assertEqual(plan["status"],"LOCAL_PLAN_PREPARED")
        key=plan["job_id"]
        code,result=self.call("extract-resume",key,"--root",str(self.out),"--source-root",str(self.src))
        self.assertEqual(code,0)
        self.assertEqual(result["status"],"REVIEW_REQUIRED_COMPLETE")
        code,result=self.call("extract-export",key,"--root",str(self.out))
        self.assertEqual(code,0)
        self.assertTrue((self.out/result["report_relative_path"]).is_file())

    def test_missing_cache_plan_never_downloads(self):
        with patch("subprocess.Popen",side_effect=AssertionError("external")):
            code,result=self.call("extract-video","Tst00000002","--root",str(self.out),
                                  "--source-root",str(self.src))
        self.assertEqual(code,0)
        self.assertFalse(result["network_download_performed"])
        self.assertEqual(result["plan"]["max_height"],1080)
        self.assertEqual(result["model_requests"],0)

    def test_new_url_cap_and_explicit_lower_cap(self):
        opts=("extract-video","Tst00000002","--root",str(self.out),
              "--source-root",str(self.src),"--agy-manual")
        with patch("subprocess.Popen",side_effect=AssertionError("external")):
            code,result=self.call(*opts,"--max-height","2160")
            self.assertEqual(code,1)
            self.assertEqual(result["failure_code"],"AV_NEW_DOWNLOAD_HEIGHT_LIMIT")
            code,result=self.call(*opts,"--max-height","720")
            self.assertEqual(code,0)
            self.assertEqual(result["plan"]["max_height"],720)

    def test_default_url_reuses_legacy_receipt_but_explicit_cap_plans(self):
        from ytresearch import av_acquire as a,av_product as p
        vid="Tst00000002"
        body={"schema":a.SCHEMA,"video_id":vid,"max_bytes":s.MAX_BYTES,
              "max_height":2160,"min_height":1,"timeout_seconds":3600,
              "format_policy":"MP4_M4A_NATIVE_MUX_V1"}
        raw=b.json_bytes(body)
        key=b.digest(raw)
        b.write_once(self.src,a.BASE/key/"plan.json",raw)
        b.write_once(self.src,a.BASE/key/"receipt.json",b"fixture")
        opts=("extract-video",vid,"--root",str(self.out),
              "--source-root",str(self.src),"--agy-manual")
        with patch.object(a,"resolve",return_value=self.doc) as resolve, \
             patch.object(p,"manual_prepare",return_value={"status":"MANUAL_INPUT_OR_REVIEW_REQUIRED"}) as prepare, \
             patch("subprocess.Popen",side_effect=AssertionError("external")):
            code,result=self.call(*opts)
            self.assertEqual(code,0)
            resolve.assert_called_once_with(self.src,key,video=vid)
            prepare.assert_called_once_with(self.out,self.src,self.doc)
            resolve.reset_mock()
            prepare.reset_mock()
            code,result=self.call(*opts,"--max-height","1080")
            self.assertEqual(code,0)
            self.assertEqual(result["plan"]["max_height"],1080)
            self.assertNotEqual(result["acquisition_key"],key)
            resolve.assert_not_called()
            prepare.assert_not_called()

    def test_code_overlap_is_only_candidate(self):
        self.assertEqual(st.overlap(["a","b","c"],["b","c","d"]),2)
        self.assertEqual(st.overlap(["a","a","a"],["a","a","a"]),0)
        self.assertEqual(st.overlap(["a","b"],["b","c"]),0)

    def test_linear_formula_candidate_abstains_on_layout(self):
        self.assertEqual(st.formula_candidate("x ≤ 2"),r"x \le  2")
        self.assertIsNone(st.formula_candidate("x^2 = 1"))
        self.assertIsNone(st.formula_candidate("x = (1+2"))
        self.assertIsNone(st.formula_candidate("√x = 2"))

    def test_geometry_table_and_chart_numeric_labels(self):
        def row(y,shift=0):
            return {"text":"1 2","bbox":[0,y,90,10],"words":[
                {"text":"1","bbox":[0+shift,y,10,10]},
                {"text":"2","bbox":[80+shift,y,10,10]}]}
        lines=[row(0),row(20),row(40)]
        table=st.table_candidate(lines)
        self.assertEqual(table["column_count"],2)
        self.assertIsNone(table["row_spans"])
        self.assertIsNone(st.table_candidate([row(0),row(20),row(40,30)]))
        self.assertEqual(len(st.chart_ticks(lines)),6)

    def test_explicit_diagram_arrow_only(self):
        lines=[{"text":"Client → Server","bbox":[0,0,100,10]},
               {"text":"Unconnected text","bbox":[0,20,100,10]}]
        candidates=st.diagram_arrows(lines)
        self.assertEqual(len(candidates),1)
        self.assertEqual(candidates[0]["left_label"],"Client")
        self.assertFalse(candidates[0]["connection_verified"])

    def test_download_identity_and_refs_before_network(self):
        from ytresearch import av_acquire as a
        key=a.plan(self.src,"Tst00000002")["acquisition_key"]
        with patch.object(a,"acquire",side_effect=AssertionError("unexpected download")) as acquire:
            code,result=self.call("extract-video","Tst00000003","--root",str(self.out),
                "--source-root",str(self.src),"--acquisition-key",key,"--confirm-download")
            self.assertEqual(code,1)
            self.assertEqual(result["failure_code"],"AV_ACQUISITION_VIDEO_MISMATCH")
            code,result=self.call("extract-video","Tst00000002","--root",str(self.out),
                "--source-root",str(self.src),"--acquisition-key",key,"--confirm-download",
                "--speech-plan","fixture")
            self.assertEqual(code,1)
            acquire.assert_not_called()


if __name__=="__main__":
    unittest.main()
