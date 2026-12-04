"""R03 selected-engine integration; mock inference, actual video and bundle."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch,MagicMock

from ytresearch import av_checkpoint as c,av_source as s,av_specialist as sp
from ytresearch import research_batch as b,av_extract as e


class SelectedIntegrationTests(unittest.TestCase):
    def test_cli_module_entrypoint(self):
        r=subprocess.run([sys.executable,"-m","ytresearch","extract-video","--help"],
                         capture_output=True,text=True,timeout=30)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("--paddle-root",r.stdout)

    def test_selected_job_checkpoint_bundle_and_tamper(self):
        with tempfile.TemporaryDirectory(prefix="avp",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None) as temp:
            root=Path(temp).resolve();src=root/"s";out=root/"o";src.mkdir();out.mkdir()
            subprocess.run([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi",
                            "-i","color=c=white:size=160x120:rate=5:duration=3","-an","-c:v","libx264","-pix_fmt","yuv420p",str(src/"fixture.mp4")],
                           capture_output=True,check=True,timeout=30)
            doc=s.resolve(src,local_media="fixture.mp4")
            raw=json.dumps({"width":160,"height":120,
                 "model_settings":{"use_doc_preprocessor":False,"use_seal_recognition":False,"use_chart_recognition":False},
                 "parsing_res_list":[{"block_label":"text","block_content":"Lecture","block_bbox":[4,5,80,25],"block_order":0},
                                     {"block_label":"text","block_content":"Example","block_bbox":[4,35,80,55],"block_order":1}],
                 "overall_ocr_res":{"rec_texts":["Lecture","Example"],"rec_boxes":[[4,5,80,25],[4,35,80,55]],"rec_scores":[.9,.9]}}).encode()
            fake=MagicMock();fake.__enter__.return_value=fake;fake.predict.return_value=raw
            with patch.object(sp,"check_prepared"),patch.object(sp,"PaddleWorker",return_value=fake),patch.object(e,"tesseract",side_effect=AssertionError("fallback")):
                key=c.prepare(out,src,doc,paddle_root=root)
                self.assertEqual(c.load(out,key)[2]["schema"],"av_job_v5")
                self.assertEqual(c.execute(out,src,key,paddle_root=root)["status"],"REVIEW_REQUIRED_COMPLETE")
                self.assertEqual(fake.predict.call_count,1)
                base=Path("av-jobs")/key
                self.assertEqual(c.verify(out,key)["visual_engine_contract"],sp.paddle_identity())
                self.assertEqual(c.read(out,base/"structure.json")["schema"],"av_structure_paddle_v1")
                self.assertEqual(c.execute(out,src,key,resume=True)["status"],"REVIEW_REQUIRED_COMPLETE")
                self.assertEqual(fake.predict.call_count,1)
                record=c.read(out,base/"visual.json")["records"][0]
                (out/base/record["raw_path"]).write_bytes(b"{}")
                with self.assertRaises(b.BatchError):c.verify(out,key)

    def test_selected_and_legacy_ocr_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch.object(s,"recheck"),patch.object(sp,"check_prepared"):
                with self.assertRaisesRegex(b.BatchError,"SINGLE_VISUAL_ENGINE"):
                    c.prepare(root,root,{"duration_ms":1000},ocr=True,paddle_root=root)


if __name__=="__main__":
    unittest.main()
