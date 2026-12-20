"""High-resolution acquisition contract and long-video retention regressions."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import warnings
from unittest.mock import patch

from ytresearch import av_acquire as a, av_source as s, av_visual as v
from ytresearch import av_product as p, av_bundle as f, av_extract as e, research_batch as b
from ytresearch.multimodal_quality import deduplicate_visual_frames
from PIL import Image

VID = "Tst00000002"


class AcquisitionAndLongVideo(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="av2",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.src=self.root/"s"
        self.out=self.root/"o"
        self.src.mkdir()
        self.out.mkdir()

    def fixture(self,path,*,static=False,duration=2,audio=True):
        ff=shutil.which("ffmpeg")
        video="color=c=blue:size=160x120:rate=5:duration="+str(duration) if static else "testsrc2=size=160x120:rate=5:duration="+str(duration)
        cmd=[ff,"-hide_banner","-loglevel","error","-f","lavfi","-i",video]
        if audio:
            cmd+=["-f","lavfi","-i","sine=frequency=440:sample_rate=16000:duration="+str(duration),"-c:a","aac"]
        else:
            cmd+=["-an"]
        subprocess.run(cmd+["-c:v","libx264","-pix_fmt","yuv420p",str(path)],
                       capture_output=True,check=True,timeout=60)

    def plan(self):
        return a.plan(self.src,VID,max_bytes=4*1024**2,max_height=1080,min_height=100)

    def test_persisted_plan_and_consent(self):
        with patch("subprocess.Popen",side_effect=AssertionError("no process")):
            x=self.plan()
            self.assertEqual(x,self.plan())
            self.assertFalse(x["network_download_performed"])
            with self.assertRaisesRegex(b.BatchError,"CONSENT_REQUIRED"):
                a.acquire(self.src,x["acquisition_key"])
        self.assertFalse((self.src/a.BASE/x["acquisition_key"]/"intent.json").exists())

    def test_legacy_plan_cannot_download_but_sealed_receipt_reuses(self):
        body=dict(self.plan()["plan"],max_height=2160)
        raw=b.json_bytes(body)
        key=b.digest(raw)
        b.write_once(self.src,a.BASE/key/"plan.json",raw)
        with patch("subprocess.Popen",side_effect=AssertionError("external")):
            with self.assertRaisesRegex(b.BatchError,"AV_NEW_DOWNLOAD_HEIGHT_LIMIT"):
                a.plan(self.src,VID,max_height=2160)
            with self.assertRaisesRegex(b.BatchError,"AV_NEW_DOWNLOAD_HEIGHT_LIMIT"):
                a.acquire(self.src,key,confirmed=True)
        self.assertFalse((self.src/a.BASE/key/"intent.json").exists())
        self.assertEqual(a.load(self.src,key)[2],body)
        self.assertIsNone(a.existing_default_receipt_key(self.src,VID,max_bytes=body["max_bytes"],min_height=100))
        b.write_once(self.src,a.BASE/key/"receipt.json",b"fixture")
        self.assertEqual(a.existing_default_receipt_key(self.src,VID,max_bytes=body["max_bytes"],min_height=100),key)
        with patch.object(a,"verify",return_value={"fixture":True}) as verify, patch("subprocess.Popen",side_effect=AssertionError("external")):
            self.assertFalse(a.acquire(self.src,key)["new_network_download_performed"])
            verify.assert_called_once_with(self.src,key)

    def test_native_mux_command_flags(self):
        _,_,obj=a.load(self.src,self.plan()["acquisition_key"])
        cmd=a.command(obj,"ffmpeg")
        self.assertIn("bv[ext=mp4][height<=1080][height>=100]+ba[ext=m4a]/b[ext=mp4][height<=1080][height>=100]",cmd)
        for flag in ("--merge-output-format","--abort-on-unavailable-fragments","--ignore-config","--no-plugin-dirs","--no-exec"):
            self.assertIn(flag,cmd)
        for flag in ("--retries","--fragment-retries","--extractor-retries","--file-access-retries"):
            self.assertEqual(cmd[cmd.index(flag)+1],"0")
        self.assertNotIn("--recode-video",cmd)

    def acquire_fixture(self,*,vid=VID,returncode=0):
        key=self.plan()["acquisition_key"]
        # Separate local streams actually muxed with FFmpeg stream copy.
        video=self.root/"video.mp4"
        audio=self.root/"audio.m4a"
        self.fixture(video,audio=False)
        ff=shutil.which("ffmpeg")
        subprocess.run([ff,"-hide_banner","-loglevel","error","-f","lavfi","-i",
                        "sine=frequency=440:sample_rate=16000:duration=2","-c:a","aac",str(audio)],
                       capture_output=True,check=True,timeout=30)
        real=subprocess.run
        def downloader(cmd,**kw):
            self.assertIn("yt_dlp",cmd)
            real([ff,"-hide_banner","-loglevel","error","-i",str(video),"-i",str(audio),
                  "-map","0:v:0","-map","1:a:0","-c","copy",str(kw["cwd"]/"source.mp4")],
                 capture_output=True,check=True,timeout=30)
            kw["stdout"].write((vid+"\n2\n").encode())
            return subprocess.CompletedProcess(cmd,returncode)
        with patch.object(a.importlib.util,"find_spec",return_value=True),patch.object(a.subprocess,"run",side_effect=downloader) as call:
            result=a.acquire(self.src,key,confirmed=True)
            self.assertEqual(call.call_count,1)
        return key,result

    def test_acquire_receipt_real_local_mux_and_offline_reuse(self):
        key,result=self.acquire_fixture()
        self.assertTrue(result["new_network_download_performed"]) # mocked downloader only
        rec=a.verify(self.src,key)
        self.assertEqual(rec["asset"]["metadata"]["height"],120)
        self.assertIsNotNone(rec["asset"]["metadata"]["audio"])
        with patch("subprocess.Popen",side_effect=AssertionError("no external process")):
            self.assertFalse(a.acquire(self.src,key)["new_network_download_performed"])
            with self.assertRaisesRegex(b.BatchError,"VIDEO_MISMATCH"):
                a.resolve(self.src,key,video="Tst00000003")
            result=p.run(self.out,self.src,video=VID,acquisition_key=key)
        source=json.loads((self.out/"av"/result["job_id"]/"source.json").read_text())
        self.assertEqual(source["kind"],"ACQUIRED_YOUTUBE")
        self.assertEqual(source["acquisition_key"],key)
        self.assertEqual(s.recheck(self.src,source),source)
        (self.src/a.BASE/key/"source.mp4").write_bytes(b"invalid")
        with self.assertRaises(Exception):
            a.verify(self.src,key)

    def test_wrong_download_id_no_replay(self):
        with self.assertRaisesRegex(b.BatchError,"AV_DOWNLOAD_ID"):
            self.acquire_fixture(vid="Tst00000003")
        key=self.plan()["acquisition_key"]
        with patch.object(a.importlib.util,"find_spec",return_value=True),patch.object(a.subprocess,"run") as call:
            with self.assertRaisesRegex(b.BatchError,"UNSEALED_NO_REPLAY"):
                a.acquire(self.src,key,confirmed=True)
            call.assert_not_called()

    def test_failed_downloader_stderr_and_exit_preserved(self):
        key=self.plan()["acquisition_key"]
        base=self.src/a.BASE/key
        def fail(cmd,**kw):
            kw["stderr"].write(b"fixture downloader error\\n")
            return subprocess.CompletedProcess(cmd,7)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run",side_effect=fail) as call:
            with self.assertRaisesRegex(b.BatchError,"AV_DOWNLOAD_FAILED_NO_REPLAY"):
                a.acquire(self.src,key,confirmed=True)
            with self.assertRaisesRegex(b.BatchError,"UNSEALED_NO_REPLAY"):
                a.acquire(self.src,key,confirmed=True)
            self.assertEqual(call.call_count,1)
        self.assertEqual((base/"download-stderr.txt").read_bytes(),b"fixture downloader error\\n")
        self.assertEqual(a.download_result(self.src,a.BASE/key)["returncode"],7)
        self.assertFalse((base/"receipt.json").exists())
        self.assertFalse((base/"recovery").exists())

    def test_modern_failure_recovery_evidence_and_cli_consent(self):
        from contextlib import redirect_stdout
        from io import StringIO
        key=self.plan()["acquisition_key"]
        base=self.src/a.BASE/key
        def fail(cmd,**kw):
            kw["stderr"].write(b"fixture")
            return subprocess.CompletedProcess(cmd,5)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run",side_effect=fail):
            with self.assertRaisesRegex(b.BatchError,"DOWNLOAD_FAILED_NO_REPLAY"):
                a.acquire(self.src,key,confirmed=True)
        before={p.name:p.read_bytes() for p in base.iterdir()}
        with patch.object(a,"recover",return_value={"status":"fixture"}) as recover, \
             redirect_stdout(StringIO()):
            self.assertEqual(p.main(["acquire","--root",str(self.src),
                                    "--key",key,"--confirm-recovery"]),0)
            recover.assert_called_once_with(str(self.src),key,confirmed=True)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run",side_effect=fail) as call:
            (base/"download-stderr.txt").write_bytes(b"tampered")
            with self.assertRaisesRegex(b.BatchError,"DIAGNOSTICS_CHANGED"):
                a.recover(self.src,key,confirmed=True)
            call.assert_not_called()
            (base/"download-stderr.txt").write_bytes(before["download-stderr.txt"])
            with self.assertRaisesRegex(b.BatchError,"DOWNLOAD_FAILED_NO_REPLAY"):
                a.recover(self.src,key,confirmed=True)
            self.assertEqual(call.call_count,1)
        self.assertEqual({name:(base/name).read_bytes() for name in before},before)
        self.assertEqual(a.download_result(self.src,a.BASE/key/"recovery")["returncode"],5)

    def test_timeout_preserves_diagnostics_but_blocks_recovery(self):
        key=self.plan()["acquisition_key"]
        def timeout(cmd,**kw):
            kw["stderr"].write(b"fixture timeout")
            raise subprocess.TimeoutExpired(cmd,1)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run",side_effect=timeout) as call:
            with self.assertRaises(subprocess.TimeoutExpired):
                a.acquire(self.src,key,confirmed=True)
            result=a.download_result(self.src,a.BASE/key)
            self.assertEqual(result["status"],"TIMEOUT")
            self.assertIsNone(result["returncode"])
            with self.assertRaisesRegex(b.BatchError,"PREVIOUS_EXIT_UNVERIFIED"):
                a.recover(self.src,key,confirmed=True)
            self.assertEqual(call.call_count,1)

    def legacy_failure(self):
        key=self.plan()["acquisition_key"]
        base=self.src/a.BASE/key
        b.write_once(self.src,a.BASE/key/"intent.json",b.json_bytes({
            "acquisition_key":key,"action":"ONE_EXPLICIT_DOWNLOAD_AND_NATIVE_MUX"}))
        b.write_once(self.src,a.BASE/key/"download-id.txt",b"")
        return key,base

    def test_one_explicit_legacy_recovery_and_reuse(self):
        key,base=self.legacy_failure()
        original={p.name:p.read_bytes() for p in base.iterdir()}
        video=self.root/"recovered-fixture.mp4"
        self.fixture(video)
        def recover_fixture(cmd,**kw):
            self.assertEqual(kw["cwd"],base/"recovery")
            shutil.copyfile(video,kw["cwd"]/"source.mp4")
            kw["stdout"].write((VID+"\\n2\\n").encode())
            kw["stderr"].write(b"fixture warning")
            return subprocess.CompletedProcess(cmd,0)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run",side_effect=recover_fixture) as call:
            with self.assertRaisesRegex(b.BatchError,"RECOVERY_CONSENT_REQUIRED"):
                a.recover(self.src,key)
            with self.assertRaisesRegex(b.BatchError,"UNSEALED_NO_REPLAY"):
                a.acquire(self.src,key,confirmed=True)
            result=a.recover(self.src,key,confirmed=True)
            self.assertEqual(result["status"],"ACQUISITION_RECEIPT_SEALED")
            with self.assertRaisesRegex(b.BatchError,"RECOVERY_ALREADY_ATTEMPTED"):
                a.recover(self.src,key,confirmed=True)
            self.assertFalse(a.acquire(self.src,key)["new_network_download_performed"])
            self.assertEqual(call.call_count,1)
        self.assertEqual({name:(base/name).read_bytes() for name in original},original)
        self.assertFalse((base/"receipt.json").exists())
        self.assertEqual(a.resolve(self.src,key,video=VID)["visual"]["path"],
                         (a.BASE/key/"recovery"/"source.mp4").as_posix())
        self.assertEqual(a.existing_default_receipt_key(self.src,VID,
            max_bytes=4*1024**2,min_height=100),key)
        self.assertEqual(s.recheck(self.src,a.resolve(self.src,key,video=VID)),
                         a.resolve(self.src,key,video=VID))
        (base/"download-id.txt").write_bytes(b"changed")
        with self.assertRaises(b.BatchError):
            a.verify(self.src,key)

    def test_failed_recovery_never_replays_or_mutates_original(self):
        key,base=self.legacy_failure()
        original={p.name:p.read_bytes() for p in base.iterdir()}
        def fail(cmd,**kw):
            kw["stderr"].write(b"recovery failed")
            return subprocess.CompletedProcess(cmd,9)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run",side_effect=fail) as call:
            with self.assertRaisesRegex(b.BatchError,"DOWNLOAD_FAILED_NO_REPLAY"):
                a.recover(self.src,key,confirmed=True)
            with self.assertRaisesRegex(b.BatchError,"RECOVERY_ALREADY_ATTEMPTED"):
                a.recover(self.src,key,confirmed=True)
            with self.assertRaisesRegex(b.BatchError,"UNSEALED_NO_REPLAY"):
                a.acquire(self.src,key,confirmed=True)
            self.assertEqual(call.call_count,1)
        self.assertEqual({name:(base/name).read_bytes() for name in original},original)
        self.assertEqual(a.download_result(self.src,a.BASE/key/"recovery")["returncode"],9)
        self.assertFalse((base/"recovery"/"receipt.json").exists())

    def test_recovery_rejects_existing_media_and_sealed_receipt(self):
        key,base=self.legacy_failure()
        with patch.object(a.subprocess,"run") as call:
            (base/"source.mp4").write_bytes(b"partial")
            with self.assertRaisesRegex(b.BatchError,"FAILED_EVIDENCE_SCOPE"):
                a.recover(self.src,key,confirmed=True)
            (base/"source.mp4").unlink()
            (base/"receipt.json").write_bytes(b"sealed")
            with self.assertRaisesRegex(b.BatchError,"FAILED_EVIDENCE_SCOPE"):
                a.recover(self.src,key,confirmed=True)
            call.assert_not_called()
        self.assertFalse((base/"recovery").exists())

    def test_long_plan_bounded(self):
        for duration in (3600000,86400000):
            policy=v.policy_for(duration,1000,3000,v.MAX_DECODED,512*1024**2,3600)
            self.assertTrue(policy["adaptive_sampling"])
            self.assertLessEqual(policy["bucket_count"]*policy["bucket_frame_limit"]+1,3000)

    def test_static_duplicate_png_and_ocr_reuse(self):
        self.fixture(self.src/"static.mp4",static=True,duration=5,audio=False)
        raw=("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
             "5\t1\t1\t1\t1\t1\t1\t1\t20\t8\t95\tExample\n").encode()
        with patch.object(e,"tesseract",return_value=raw) as call:
            result=p.run(self.out,self.src,local_media="static.mp4",ocr=True)
        folder=self.out/"av"/result["job_id"]
        index=json.loads((folder/"visual-index.json").read_text())
        self.assertEqual(index["decoded_frames"],25)
        self.assertEqual(index["unique_pngs"],1)
        self.assertGreater(len(index["frames"]),1)
        self.assertEqual(call.call_count,1)
        self.assertEqual(len(list((folder/"frames").glob("*.png"))),1)
        f.verify(self.out,Path("av")/result["job_id"])
        self.assertIn("frames/f000001.png",(folder/"report.md").read_text())

    def test_motion_budget_reports_suppression(self):
        self.fixture(self.src/"motion.mp4",duration=4,audio=False)
        doc=s.resolve(self.src,local_media="motion.mp4")
        index=v.scan(self.out,self.src,doc,Path("motion"),sample_ms=100,max_frames=5)
        self.assertEqual(index["decoded_frames"],20)
        self.assertLessEqual(len(index["frames"]),5)
        self.assertTrue(index["policy"]["adaptive_sampling"])
        self.assertEqual(index["frames"][0]["time_ms"],0)
        self.assertEqual(index["frames"][-1]["time_ms"],3800)
        self.assertFalse(index["visual_completeness_verified"])
        self.assertGreaterEqual(index["suppressed_change_candidates"],0)
        v.verify(self.out,Path("motion"),index,doc)

    def test_legacy_grayscale_dedup_without_deprecated_api(self):
        black = self.src/"black.png"
        white = self.src/"white.png"
        Image.new("RGB",(96,54),(0,0,0)).save(black)
        Image.new("RGB",(96,54),(255,255,255)).save(white)
        frames = [{"frame_id":name,"path":str(path),"actual_sec":ts}
                  for name,path,ts in (("a",black,0),("b",black,1),
                                       ("c",white,2),("d",black,121))]
        with warnings.catch_warnings():
            warnings.simplefilter("error",DeprecationWarning)
            kept,rejected=deduplicate_visual_frames(frames)
        self.assertEqual([row["frame_id"] for row in kept],["a","c","d"])
        self.assertEqual(rejected,[{"frame_id":"b","duplicate_of":"a",
                                    "timestamp_sec":1.0,"reason":"NEAR_IDENTICAL_PIXELS"}])


if __name__=="__main__":
    unittest.main()
