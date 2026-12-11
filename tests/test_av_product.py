"""Audiovisual offline product slice with generated media and OCR fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from ytresearch import av_source as s, av_visual as v, av_extract as e
from ytresearch import av_bundle as f, av_product as p, research_batch as b

HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"


def tsv(lines):
    rows = [HEADER]
    for i,text in enumerate(lines,1):
        rows.append("5\t1\t1\t1\t%d\t1\t1\t%d\t80\t8\t95\t%s\n"%(i,i*10,text))
    return "".join(rows).encode()


class AVTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="av",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.src = self.root/"s"
        self.out = self.root/"o"
        self.src.mkdir()
        self.out.mkdir()

    def make_video(self):
        path = self.src/"fixture.mp4"
        subprocess.run([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi",
                        "-i","testsrc2=size=160x120:rate=5:duration=2","-an",
                        "-c:v","libx264","-pix_fmt","yuv420p",str(path)],
                       capture_output=True,check=True,timeout=30)
        return path

    def test_acquisition_proposal_no_network(self):
        with patch("subprocess.Popen",side_effect=AssertionError("external")):
            result = s.acquisition_plan("https://youtu.be/"+"Tst00000001")
        self.assertFalse(result["network_download_performed"])
        self.assertEqual(result["max_height"],2160)
        with self.assertRaises(b.BatchError):
            s.acquisition_plan("https://example.org/fixture")

    def test_source_real_silent_media(self):
        self.make_video()
        doc = s.resolve(self.src,local_media="fixture.mp4")
        self.assertEqual(doc["duration_ms"],2000)
        self.assertEqual(doc["audio_status"],"NO_AUDIO_STREAM")
        self.assertEqual(s.recheck(self.src,doc),doc)
        with self.assertRaises(b.BatchError):
            s.resolve(self.src,local_media="../fixture.mp4")

    def test_source_size_limit(self):
        self.make_video()
        with self.assertRaisesRegex(b.BatchError,"AV_SOURCE_SIZE"):
            s.resolve(self.src,local_media="fixture.mp4",max_bytes=1)

    def test_highres_manifest_exact(self):
        path=self.make_video()
        vid="Tst00000001"
        base=self.src/"data/videos"/vid
        base.mkdir(parents=True)
        obj={"schema_version":1,"video_id":vid,"assets":{"highres_video":{
             "cached_path":"fixture.mp4","sha256":b.sha(path),"size_bytes":path.stat().st_size}}}
        (base/"media_cache.json").write_bytes(b.json_bytes(obj))
        self.assertEqual(s.resolve(self.src,video=vid)["visual"]["sha256"],b.sha(path))
        obj["assets"]["highres_video"]["sha256"]="0"*64
        (base/"media_cache.json").write_bytes(b.json_bytes(obj))
        with self.assertRaisesRegex(b.BatchError,"AV_CACHE_CHANGED"):
            s.resolve(self.src,video=vid)

    def test_tile_change_not_global_average(self):
        a=Image.new("L",(96,54),0)
        z=a.copy()
        z.paste(255,(0,0,8,6))
        self.assertTrue(v.changed(v.signature(a),v.signature(z)))
        self.assertFalse(v.changed(v.signature(a),v.signature(a)))

    def test_real_decode_and_sealed_bundle(self):
        self.make_video()
        with patch.object(e,"tesseract",side_effect=AssertionError("OCR not requested")):
            result=p.run(self.out,self.src,local_media="fixture.mp4")
        base=Path("av")/result["job_id"]
        seal=f.verify(self.out,base)
        self.assertFalse(seal["release_ready"])
        quality=json.loads((self.out/base/"quality.json").read_text())
        self.assertEqual(quality["decoded_frames"],10)
        self.assertEqual(quality["physical_speech_partition_ms"],2000)
        self.assertEqual(quality["speech_missing_or_noncomplete_spans"],[])
        self.assertEqual(quality["ocr_processed_frames"],0)
        self.assertFalse(quality["visual_completeness_verified"])
        self.assertEqual(p.run(self.out,self.src,local_media="fixture.mp4")["status"],"REVIEW_REQUIRED_REUSED")
        (self.out/base/"report.md").write_text("changed")
        with self.assertRaisesRegex(b.BatchError,"AV_BUNDLE_ARTIFACT_CHANGED"):
            p.run(self.out,self.src,local_media="fixture.mp4")

    def test_explicit_ocr_fixture_and_evidence(self):
        self.make_video()
        raw=tsv(["def run():","x = 1","Epoch loss"])
        with patch.object(e,"tesseract",return_value=raw) as engine:
            result=p.run(self.out,self.src,local_media="fixture.mp4",ocr=True)
        base=self.out/"av"/result["job_id"]
        self.assertGreater(engine.call_count,0)
        for kind in ("code","formula","chart","slide"):
            self.assertTrue(json.loads((base/(kind+".json")).read_text()))
        self.assertTrue((base/"ocr/f000001.tsv").is_file())
        self.assertTrue(all(x["review_required"] for x in json.loads((base/"code.json").read_text())))

    def test_ocr_bounds_and_nonfinite(self):
        with self.assertRaises(b.BatchError):
            e.parse_tsv(tsv(["abc"]),10,10)
        with self.assertRaises(b.BatchError):
            e.parse_tsv(tsv(["abc"]).replace(b"\t95\t",b"\tnan\t"),160,120)

    def test_table_candidate_and_formula_safety(self):
        raw=[HEADER]
        for i in range(1,4):
            for j,x in enumerate((1,80),1):
                raw.append("5\t1\t1\t1\t%d\t%d\t%d\t%d\t10\t8\t90\t%d\n"%(i,j,x,i*10,i*j))
        words=e.parse_tsv("".join(raw).encode(),160,120)
        frame={"id":"f000001","sha256":"0"*64,"time_ms":0,"width":160,"height":120}
        tables=[x for x in e.candidates(frame,words) if x["type"]=="TABLE"]
        self.assertEqual(tables[0]["structured_content"]["rows"],[["1","2"],["2","4"],["3","6"]])
        self.assertIn(b"'=1+1",f.table_csv([["=1+1",None]]))
        self.assertFalse(tables[0]["structured_content"]["grid_verified"])

    def test_speech_missing_and_partition(self):
        doc={"duration_ms":2000,"audio_status":"EMBEDDED_AUDIO"}
        self.assertEqual(f.speech_track(doc,None)[0]["state"],"NOT_EXTRACTED")
        with self.assertRaises(b.BatchError):
            f.speech_track(doc,{"segments":[{"start_ms":1,"end_ms":2000}]})

    def test_decode_cap_fail_closed(self):
        self.make_video()
        doc=s.resolve(self.src,local_media="fixture.mp4")
        with self.assertRaisesRegex(b.BatchError,"AV_DECODE_LIMIT"):
            v.scan(self.out,self.src,doc,Path("fixture"),max_decoded=1)
        self.assertFalse((self.out/"fixture/manifest.json").exists())

    def test_unsealed_no_replay(self):
        self.make_video()
        with patch.object(v,"scan",side_effect=b.BatchError("AV_FIXTURE_STOP")):
            with self.assertRaises(b.BatchError):
                p.run(self.out,self.src,local_media="fixture.mp4")
        with patch.object(v,"scan") as scan:
            with self.assertRaises(FileExistsError):
                p.run(self.out,self.src,local_media="fixture.mp4")
            scan.assert_not_called()

    def test_no_automatic_speech_or_partial_reference(self):
        self.make_video()
        with self.assertRaisesRegex(b.BatchError,"AV_SPEECH_INPUT_SCOPE"):
            p.run(self.out,self.src,local_media="fixture.mp4",speech_plan="fixture")
        self.assertEqual(list(self.out.iterdir()),[])


if __name__=="__main__":
    unittest.main()
