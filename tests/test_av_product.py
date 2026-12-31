"""Audiovisual offline product slice with generated media and OCR fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import av
from PIL import Image
from ytresearch import av_source as s, av_visual as v, av_extract as e
from ytresearch import av_bundle as f, av_product as p, research_batch as b
from ytresearch import transcript_workflow as w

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
        self.assertEqual(result["max_height"],1080)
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


    def test_manual_media_limit_two_pass_fallback_preserves_windows_and_fails_closed(self):
        # Synthetic metadata and encoder outputs: reproduce a 300s UHD chunk
        # exceeding every capped CRF size attempt, without decoding a long video.
        (self.src/"fixture.mp4").write_bytes(b"synthetic source")
        meta={"width":3840,"height":2160,"duration_ms":668834,
              "audio":{"codec":"aac"}}
        doc={"duration_ms":668834,"audio_status":"EMBEDDED_AUDIO",
             "visual":{"path":"fixture.mp4","metadata":meta}}
        for fail in (False,True):
            with self.subTest(fallback_oversized=fail):
                root=self.out/("fail" if fail else "fit")
                root.mkdir()
                calls=[]
                def encode(args,**kwargs):
                    calls.append(list(args))
                    self.assertEqual(args[args.index("-b:a")+1],"192k")
                    self.assertNotIn("-vf",args)
                    self.assertEqual(kwargs["timeout"],1800)
                    if "-pass" in args:
                        self.assertNotIn("-crf",args)
                        self.assertEqual(args[args.index("-b:v")+1],"154666")
                        self.assertEqual(args[args.index("-t")+1],"300.0")
                        if args[args.index("-pass")+1]=="1":
                            self.assertIn("-an",args)
                            self.assertEqual(args[-1],os.devnull)
                            Path(args[args.index("-passlogfile")+1]+".log").write_bytes(b"stats")
                            return subprocess.CompletedProcess(args,0,b"",b"")
                    else:
                        self.assertEqual(args[args.index("-crf")+1],"15")
                        self.assertEqual(self.option(args,"-preset"),"veryfast")
                        self.assertEqual(int(self.option(args,"-bufsize")),
                                         10*int(self.option(args,"-maxrate")))
                    target=Path(args[-1])
                    oversized=(target.name=="0001.part.mp4" and
                               ("-pass" not in args or fail))
                    with target.open("wb") as handle:
                        handle.truncate(p.MANUAL_MEDIA_LIMIT+1 if oversized else 1000)
                    return subprocess.CompletedProcess(args,0,b"",b"")
                def inspect(root,relative,max_bytes):
                    path=root/relative
                    length=68834 if path.stem=="0003" else 300000
                    return {"metadata":{**meta,"duration_ms":length},
                            "sha256":b.sha(path),"size_bytes":path.stat().st_size}
                with patch.object(s,"recheck"),patch.object(s,"inspect",side_effect=inspect), \
                     patch("shutil.which",return_value="mock-ffmpeg"), \
                     patch("subprocess.run",side_effect=encode), \
                     patch.object(p,"_manual_source_audio",return_value=("aac",0)), \
                     patch.object(p,"manual_auto",side_effect=AssertionError("no AGY")):
                    if fail:
                        with self.assertRaisesRegex(b.BatchError,"AV_MANUAL_MEDIA_LIMIT_UNSATISFIED"):
                            p.manual_prepare(root,self.src,doc)
                        self.assertEqual(len(calls),5)
                        self.assertFalse(list(root.rglob("chunks.json")))
                        self.assertFalse(list(root.rglob("*.mp4")))
                    else:
                        result=p.manual_prepare(root,self.src,doc)
                        self.assertEqual(len(calls),7)
                        rows=result["chunks"]
                        self.assertEqual([(c["start_ms"],c["end_ms"]) for c in rows],
                                         [(0,300000),(300000,600000),(600000,668834)])
                        self.assertTrue(all(c["state"]=="MISSING" and
                                            not c["acp_attempt_exists"] and
                                            c["media_size_bytes"]<=p.MANUAL_MEDIA_LIMIT and
                                            c["acp_request_upper_bytes"]<=p.ACP_REQUEST_LIMIT
                                            for c in rows))
                        self.assertEqual(p.manual_prepare(root,self.src,doc),result)
                        self.assertEqual(len(calls),7)  # existing prepared job reused
                    # First window, 300 s with AAC 192k: 14.2, 13 and 12 MB targets.
                    self.assertEqual([self.option(c,"-maxrate") for c in calls[:3]],
                                     ["181229","150161","124271"])
                    self.assertEqual([c[c.index("-pass")+1] for c in calls if "-pass" in c],
                                     ["1","2"])
                    self.assertFalse(list(root.rglob("*.part.mp4")))
                    self.assertFalse(list(root.rglob("rate-*")))
                    self.assertFalse(list(root.rglob("acp")))
                self.assertEqual((self.src/"fixture.mp4").read_bytes(),b"synthetic source")

    def test_manual_target_encode_real_short_uhd_fixture(self):
        # Exercise both actual FFmpeg passes with only four generated frames.
        path=self.src/"uhd.mp4"
        ffmpeg=shutil.which("ffmpeg")
        subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-f","lavfi",
                        "-i","testsrc2=size=3840x2160:rate=2:duration=2","-f","lavfi",
                        "-i","sine=frequency=440:sample_rate=48000:duration=2",
                        "-c:v","libx264","-preset","ultrafast","-threads","2",
                        "-c:a","aac","-b:a","192k",str(path)],
                       check=True,capture_output=True,timeout=120)
        original=b.sha(path)
        target=self.out/"target.mp4"
        common=[ffmpeg,"-hide_banner","-loglevel","error","-nostdin","-y",
                "-ss","0.0","-i",str(path),"-t","2.0","-map","0:v:0",
                "-map","0:a:0?","-c:v","libx264","-preset","veryfast","-rc-lookahead","30",
                "-trellis","1","-fps_mode","passthrough","-c:a","copy","-copypriorss:a","0"]
        p._manual_target_encode(common,target,154666)
        asset=s.inspect(self.out,Path("target.mp4"),max_bytes=p.MANUAL_MEDIA_LIMIT)
        metadata=asset["metadata"]
        self.assertEqual((metadata["width"],metadata["height"]),(3840,2160))
        self.assertEqual(metadata["audio"]["codec"],"aac")
        self.assertTrue(set(self.audio_track(target)[2])<=set(self.audio_track(path)[2]))
        self.assertLessEqual(abs(metadata["duration_ms"]-2000),1000)
        self.assertEqual(b.sha(path),original)
        self.assertFalse(list(self.out.glob("rate-*")))

    def ffmpeg(self,*args):
        subprocess.run([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error","-y",*map(str,args)],
                       check=True,capture_output=True,timeout=120)

    def prepare_recorded(self,name,windows=None):
        """Run the real preparation and keep the ffmpeg command lines."""
        doc=s.resolve(self.src,local_media=name)
        commands=[]
        real=subprocess.run
        def record(args,**kwargs):
            commands.append(list(args))
            return real(args,**kwargs)
        spans=windows or w.windows(doc["duration_ms"],"efficiency")
        with patch("ytresearch.transcript_workflow.windows",return_value=spans), \
             patch("subprocess.run",side_effect=record):
            result=p.manual_prepare(self.out,self.src,doc)
        return doc,result,commands

    @staticmethod
    def option(command,name):
        return command[command.index(name)+1]

    def test_manual_first_encode_is_capped_and_bound_holds_on_noise(self):
        self.ffmpeg("-f","lavfi","-i","color=gray:size=640x360:rate=30:duration=6",
                    "-vf","noise=alls=100:allf=t+u","-c:v","libx264","-preset","ultrafast",
                    "-qp","10","-pix_fmt","yuv420p",self.src/"noise.mp4")
        self.assertGreater((self.src/"noise.mp4").stat().st_size,p.MANUAL_MEDIA_LIMIT)
        _,result,commands=self.prepare_recorded("noise.mp4")
        self.assertEqual(len(commands),1)
        cmd=commands[0]
        for name,value in (("-preset","veryfast"),("-rc-lookahead","30"),("-trellis","1"),
                           ("-crf","15"),
                           # (14_200_000*8 - no audio) // (6 s + 9 s), ten times that buffered.
                           ("-maxrate","7573333"),("-bufsize","75733330")):
            self.assertEqual(self.option(cmd,name),value,name)
        for absent in ("-pass","-threads","-threads:v","-filter_threads","-vf"):
            self.assertNotIn(absent,cmd)
        size=result["chunks"][0]["media_size_bytes"]
        # The cap, not the content, decided the size.
        self.assertTrue(7_000_000<size<=p.MANUAL_MEDIA_LIMIT,size)

    def make_av(self,name,audio,seconds=6):
        inputs=["-f","lavfi","-i","testsrc2=size=160x120:rate=30:duration=%d"%seconds]
        if audio:
            inputs+=["-f","lavfi","-i","anoisesrc=sample_rate=48000:amplitude=0.3:duration=%d"%seconds]
        self.ffmpeg(*inputs,"-c:v","libx264","-preset","ultrafast","-g","600","-pix_fmt","yuv420p",
                    *(audio or ["-an"]),self.src/name)

    @staticmethod
    def audio_track(path):
        """Codec, average bit rate and packet payloads of the first audio track."""
        with av.open(str(path)) as container:
            stream=container.streams.audio[0]
            codec,rate=stream.codec_context.name,stream.codec_context.bit_rate
            return codec,rate,[bytes(x) for x in container.demux(stream) if x.size]

    two_windows=[{"index":1,"start_ms":0,"end_ms":3010},{"index":2,"start_ms":3010,"end_ms":6000}]

    def test_manual_copies_aac_up_to_192k_and_reencodes_other_audio(self):
        cases=(("aac128",["-c:a","aac","-b:a","128k"],True),
               ("aac256",["-c:a","aac","-b:a","256k","-ac","2"],False),
               ("ac3",["-c:a","ac3","-b:a","128k"],False),
               ("silent",None,False))
        for name,audio,copied in cases:
            with self.subTest(audio=name):
                self.make_av(name+".mp4",audio)
                doc,result,commands=self.prepare_recorded(name+".mp4",self.two_windows)
                self.assertEqual(len(commands),2)
                for command,row in zip(commands,result["chunks"]):
                    clip=self.out/row["media"]
                    if copied:
                        self.assertEqual(self.option(command,"-c:a"),"copy")
                        self.assertEqual(self.option(command,"-copypriorss:a"),"0")
                        self.assertNotIn("-b:a",command)
                        packets=self.audio_track(self.src/(name+".mp4"))[2]
                        self.assertTrue(set(self.audio_track(clip)[2])<=set(packets))
                        # The clip's own audio rate plus 8 kbit/s of container is budgeted.
                        length=row["end_ms"]-row["start_ms"]
                        rate=self.window_rate(self.src/(name+".mp4"),row)
                        self.assertEqual(int(self.option(command,"-maxrate")),
                                         (14_200_000*8000-(rate+8000)*length)//(length+9000))
                    else:
                        self.assertEqual(self.option(command,"-c:a"),"aac")
                        self.assertEqual(self.option(command,"-b:a"),"192k")
                        self.assertNotIn("-copypriorss:a",command)
                        if audio:
                            self.assertEqual(self.audio_track(clip)[0],"aac")
                        else:
                            self.assertIsNone(s.inspect(self.out,Path(row["media"]))["metadata"]["audio"])

    @staticmethod
    def window_rate(path,row):
        """Bit rate of the audio packets that start inside one window."""
        with av.open(str(path)) as container:
            size=sum(x.size for x in container.demux(audio=0) if x.pts is not None
                     and row["start_ms"]<=1000*x.pts*x.time_base<row["end_ms"])
        return size*8000//(row["end_ms"]-row["start_ms"])

    def test_manual_budgets_the_audio_of_each_window_not_the_file_average(self):
        # Near silence, then noise: the file average hides most of the second window.
        self.ffmpeg("-f","lavfi","-i","testsrc2=size=160x120:rate=30:duration=6",
                    "-f","lavfi","-i","aevalsrc='if(gte(t,3),0.5*(2*random(0)-1),0)':s=48000:d=6",
                    "-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",
                    "-c:a","aac","-b:a","128k",self.src/"uneven.mp4")
        _,result,commands=self.prepare_recorded("uneven.mp4",self.two_windows)
        rates=[self.window_rate(self.src/"uneven.mp4",row) for row in result["chunks"]]
        self.assertGreater(rates[1],3*rates[0])
        for command,row,rate in zip(commands,result["chunks"],rates):
            self.assertEqual(self.option(command,"-c:a"),"copy")
            length=row["end_ms"]-row["start_ms"]
            self.assertEqual(int(self.option(command,"-maxrate")),
                             (14_200_000*8000-(rate+8000)*length)//(length+9000))

    def test_manual_window_with_only_the_end_of_an_audio_packet_is_reencoded(self):
        self.ffmpeg("-f","lavfi","-i","testsrc2=size=160x120:rate=30:duration=6",
                    "-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=3.02",
                    "-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",
                    "-c:a","aac","-b:a","128k",self.src/"tail.mp4")
        _,result,commands=self.prepare_recorded("tail.mp4",self.two_windows)
        self.assertEqual([self.option(c,"-c:a") for c in commands],["copy","aac"])
        self.assertEqual(self.audio_track(self.out/result["chunks"][1]["media"])[0],"aac")

    def test_manual_audio_copy_needs_a_known_rate_within_the_limit(self):
        self.make_av("a.mp4",["-c:a","aac","-b:a","128k"])
        for rate,expected in ((0,"aac"),(192_001,"aac"),(192_000,"copy")):
            with self.subTest(rate=rate):
                out=self.root/("rate-%s"%rate)
                out.mkdir()
                with patch.object(self,"out",out), \
                     patch.object(p,"_manual_source_audio",return_value=("aac",rate)):
                    _,_,commands=self.prepare_recorded("a.mp4",self.two_windows)
                self.assertEqual(self.option(commands[0],"-c:a"),expected)

    @staticmethod
    def onsets(path,ignore_editlist):
        """Times at which a player shows the white frame and plays the first loud sample."""
        options={"ignore_editlist":"1"} if ignore_editlist else {}
        with av.open(str(path),options=options) as container:
            flash=next(float(f.pts*f.time_base) for f in container.decode(video=0)
                       if f.to_image().convert("L").getpixel((80,60))>128)
        with av.open(str(path),options=options) as container:
            for frame in container.decode(audio=0):
                samples=memoryview(bytes(frame.planes[0])).cast("f")[:frame.samples]
                loud=next((i for i,x in enumerate(samples) if abs(x)>0.2),None)
                if loud is not None:
                    return flash,float(frame.pts*frame.time_base)+loud/frame.sample_rate

    def test_manual_second_window_keeps_audio_and_video_in_sync(self):
        # A flash and a beep at 5 s. The second window starts at 3.01 s: between
        # two AAC packets and far from the only keyframe.
        self.ffmpeg("-f","lavfi","-i","color=black:size=160x120:rate=30:duration=8,"
                    "drawbox=w=160:h=120:color=white:t=fill:enable='between(t,4.99,5.4)'",
                    "-f","lavfi","-i","aevalsrc='if(between(t,5,5.4),0.8*sin(2*PI*1000*t),0)':"
                    "s=48000:d=8","-c:v","libx264","-preset","ultrafast","-g","600",
                    "-sc_threshold","0","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k",
                    self.src/"sync.mp4")
        _,result,commands=self.prepare_recorded("sync.mp4",[
            {"index":1,"start_ms":0,"end_ms":3010},{"index":2,"start_ms":3010,"end_ms":8000}])
        self.assertEqual(self.option(commands[1],"-c:a"),"copy")
        for ignore in (False,True):
            with self.subTest(ignore_editlist=ignore):
                flash,beep=self.onsets(self.out/result["chunks"][1]["media"],ignore)
                self.assertLessEqual(abs(flash-beep),0.1,(flash,beep))
                self.assertLessEqual(abs(beep-1.99),0.1,beep)

    def test_manual_clips_keep_frames_resolution_and_boundaries(self):
        self.make_av("same.mp4",["-c:a","aac","-b:a","128k"])
        _,result,_=self.prepare_recorded("same.mp4",self.two_windows)
        for row in result["chunks"]:
            length=row["end_ms"]-row["start_ms"]
            before="before%d.mp4"%row["index"]
            # The command used before this change, for the same window.
            self.ffmpeg("-ss",row["start_ms"]/1000,"-i",self.src/"same.mp4","-t",length/1000,
                        "-map","0:v:0","-map","0:a:0?","-c:v","libx264","-preset","fast",
                        "-fps_mode","passthrough","-c:a","aac","-b:a","192k","-crf","15",
                        "-movflags","+faststart",self.out/before)
            old=s.inspect(self.out,Path(before))["metadata"]
            new=s.inspect(self.out,Path(row["media"]))["metadata"]
            self.assertEqual((new["width"],new["height"]),(old["width"],old["height"]))
            self.assertEqual(row["boundary_delta_ms"],old["duration_ms"]-length)
            self.assertEqual(self.frames(self.out/row["media"]),self.frames(self.out/before))

    @staticmethod
    def frames(path):
        with av.open(str(path)) as container:
            return sum(1 for _ in container.decode(video=0))

    def test_manual_jobs_of_the_previous_policy_stay_readable_and_reusable(self):
        previous="AGY_ACP_20MB_WIRE_CAPPED_CRF_V1"
        self.make_av("old.mp4",["-c:a","aac","-b:a","128k"])
        for profile,encodes in ((None,0),("low_memory_v2",2)):
            with self.subTest(profile=profile), patch.dict(os.environ):
                if profile:
                    os.environ["YTR_ENGINE_PROFILE"]=profile
                out=self.root/("policy-%s"%profile)
                out.mkdir()
                with patch.object(self,"out",out):
                    with patch.object(p,"MANUAL_MEDIA_POLICY",previous):
                        _,old,_=self.prepare_recorded("old.mp4",self.two_windows)
                    _,new,commands=self.prepare_recorded("old.mp4",self.two_windows)
                self.assertNotEqual(new["job_id"],old["job_id"])
                # Only general profiles copy the previous clips that still fit.
                self.assertEqual(len(commands),encodes)
                if not encodes:
                    self.assertEqual([c["media_sha256"] for c in new["chunks"]],
                                     [c["media_sha256"] for c in old["chunks"]])
                _,_,job,_=p.manual_load(out,old["job_id"])
                self.assertEqual(job["media_policy"],previous)
                self.assertEqual(p.manual_status(out,old["job_id"]),old)

    def test_manual_partial_projection_preserves_response_and_missing_intervals(self):
        media=self.out/"clip.mp4"
        media.write_bytes(b"offline export fixture")
        base=Path("av-manual")/"fixture"
        def chunk(index,start,end):
            return {"index":index,"start_ms":start,"end_ms":end,"duration_ms":end-start,
                    "boundary_delta_ms":0,"media":"clip.mp4","media_sha256":b.sha(media)}
        def visual(start,end,text,labels):
            return {"start_ms":start,"end_ms":end,"precision_ms":100,"text":text,
                    "expected":{"chart_labels":labels,"chart_series":[]}}
        obj={"status":"PARTIAL","speech_events":[],"limitations":["fixture gap"],
             "visual_events":[visual(100,400,"Oct 21, 2026\n$221.97",["Oct 21, 2026","$221.97"]),
                              visual(600,900,"Dec 6, 2026\n$23.00",["Dec 6, 2026"])]}
        raw=b.json_bytes(obj)
        results=[(chunk(1,0,1000),"PARTIAL",raw,obj,None,None),
                 (chunk(2,1000,2000),"MISSING",None,None,None,None)]
        old_identity={"job_id":"fixture","responses":[
            {"index":1,"state":"PARTIAL","response_sha256":b.digest(raw),"error":None},
            {"index":2,"state":"MISSING","response_sha256":None,"error":None}]}
        old=self.out/base/"exports"/b.digest(b.json_bytes(old_identity))[:20]
        old.mkdir(parents=True)
        (old/"report.md").write_bytes(b"old export preserved")
        with patch("shutil.which",return_value=None):
            result=f.build_manual(self.out,base,"fixture",{"source":{"duration_ms":2000}},results)
            self.assertEqual(f.build_manual(self.out,base,"fixture",{"source":{"duration_ms":2000}},results),result)
        target=Path(result["output_path"])
        self.assertNotEqual(target,old)
        self.assertEqual((old/"report.md").read_bytes(),b"old export preserved")
        self.assertEqual((target/"responses/0001.json").read_bytes(),raw)
        timeline=json.loads((target/"timeline.json").read_bytes())["events"]
        missing=[r for r in timeline if r["type"]=="VISUAL_MISSING"]
        self.assertEqual([(r["start_ms"],r["end_ms"]) for r in missing],
                         [(0,100),(400,600),(900,1000),(1000,2000)])
        self.assertEqual(result["quality"]["visual_gap_count"],3)
        self.assertEqual(result["quality"]["visual_gap_ms"],400)
        self.assertEqual(result["quality"]["chart_label_candidate_count"],1)
        pair=json.loads((target/"structure.json").read_bytes())["chart_label_candidates"][0]
        self.assertEqual(pair["date_iso"],"2026-10-21")
        self.assertEqual(pair["value_label"],"$221.97")
        self.assertFalse(pair["independently_verified"])
        self.assertEqual(pair["response_sha256"],b.digest(raw))
        self.assertIn(b"2026-10-21",(target/"charts/date-labels.csv").read_bytes())
        self.assertEqual(json.loads((target/"chart_series.json").read_bytes()),[])
        self.assertEqual(result["quality"]["status"],"MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED")
        self.assertEqual(result["model_requests"],0)


    def test_manual_complete_gaps_and_planned_boundary_projection(self):
        media=self.out/"clip.mp4";media.write_bytes(b"offline fixture")
        base=Path("av-manual")/"fixture"
        def chunk(index,start,end,duration):
            return {"index":index,"start_ms":start,"end_ms":end,"duration_ms":duration,
                    "boundary_delta_ms":duration-(end-start),"media":"clip.mp4","media_sha256":b.sha(media)}
        def speech(start,end,text):
            return {"start_ms":start,"end_ms":end,"state":"SPEECH","text":text,"precision_ms":100}
        def visual(start,end,text):
            return {"start_ms":start,"end_ms":end,"precision_ms":100,"text":text,"expected":{}}
        a={"status":"PARTIAL","speech_events":[speech(0,1033,"first original")],
           "visual_events":[visual(100,200,"a"),visual(900,1033,"b")],"limitations":[]}
        z={"status":"COMPLETE","speech_events":[speech(0,967,"second original")],
           "visual_events":[visual(200,400,"c")],"limitations":[]}
        raw_a,raw_z=b.json_bytes(a),b.json_bytes(z)
        results=[(chunk(1,0,1000,1033),"PARTIAL",raw_a,a,None,None),
                 (chunk(2,1000,2000,967),"COMPLETE",raw_z,z,None,None)]
        identity={"job_id":"fixture","responses":[
            {"index":1,"state":"PARTIAL","response_sha256":b.digest(raw_a),"error":None},
            {"index":2,"state":"COMPLETE","response_sha256":b.digest(raw_z),"error":None}],
            "projection":"partial_gaps_chart_labels_v2"}
        old=self.out/base/"exports"/b.digest(b.json_bytes(identity))[:20]
        old.mkdir(parents=True);(old/"report.md").write_bytes(b"old")
        with patch("shutil.which",return_value=None), \
             patch("subprocess.run",side_effect=AssertionError("no external process")):
            result=f.build_manual(self.out,base,"fixture",{"source":{"duration_ms":2000}},results)
            self.assertEqual(result,f.build_manual(self.out,base,"fixture",{"source":{"duration_ms":2000}},results))
        target=Path(result["output_path"])
        self.assertNotEqual(target,old)
        self.assertEqual((old/"report.md").read_bytes(),b"old")
        self.assertEqual((target/"responses/0001.json").read_bytes(),raw_a)
        self.assertEqual((target/"responses/0002.json").read_bytes(),raw_z)
        events=json.loads((target/"timeline.json").read_bytes())["events"]
        speech_rows=[r for r in events if r["type"]=="SPEECH"]
        self.assertEqual([(r["start_ms"],r["end_ms"]) for r in speech_rows],
                         [(0,1000),(1000,1967),(1967,2000)])
        self.assertEqual(speech_rows[0]["text"],"first original")
        self.assertEqual(speech_rows[0]["observed_end_ms"],1033)
        self.assertEqual(speech_rows[-1]["reason"],"CLIP_SHORTER_THAN_PLANNED")
        vis=[r for r in events if r["type"]=="VISUAL"]
        self.assertEqual(vis[1]["end_ms"],1000)
        self.assertEqual(vis[1]["observed_end_ms"],1033)
        gaps=[r for r in events if r["type"]=="VISUAL_MISSING"]
        self.assertEqual([(r["start_ms"],r["end_ms"]) for r in gaps],
                         [(0,100),(200,900),(1000,1200),(1400,1967),(1967,2000)])
        self.assertEqual([r["state"] for r in gaps],["MISSING","MISSING","UNOBSERVED","UNOBSERVED","MISSING"])
        self.assertEqual(result["quality"]["visual_gap_count"],5)
        self.assertEqual(result["quality"]["visual_gap_ms"],1600)
        self.assertFalse(result["quality"]["accuracy_verified"])
        self.assertEqual(result["model_requests"],0)
        self.assertTrue(all(0<=r["start_ms"]<r["end_ms"]<=2000 for r in events))
        limitations=[]
        self.assertIsNone(f.manual_project_event(speech(1000,1033,"outside"),
            "SPEECH",results[0][0],b.digest(raw_a),limitations))
        self.assertEqual(limitations[0]["event"]["text"],"outside")

    def test_manual_gap_ocr_observations_are_not_interval_restoration(self):
        gaps=[{"start_ms":100,"end_ms":200,"chunk":1},
              {"start_ms":300,"end_ms":400,"chunk":1}]
        def obs(time,text):
            return {"time_ms":time,"raw_content":text,"frame_id":str(time),
                    "frame_sha256":"0"*64}
        rows=f.local_gap_lines(gaps,[obs(99,"outside"),obs(100,"same"),
             obs(150,"same"),obs(199,"different"),obs(200,"outside"),
             obs(300,"same"),obs(399," "),obs(400,"outside")])
        self.assertEqual([r["time_ms"] for r in rows],[100,199,300])
        self.assertTrue(all(r["review_required"] and r["basis"]=="PARTIAL_VISUAL_GAP" for r in rows))
        self.assertEqual([(r["gap_start_ms"],r["gap_end_ms"]) for r in rows],
                         [(100,200),(100,200),(300,400)])
        for text,labels in [
            ("Feb 30, 2026\n$1.00",["Feb 30, 2026","$1.00"]),
            ("Oct 21, 2026\n$1.00\nDec 8, 2026\n$2.00",
             ["Oct 21, 2026","$1.00","Dec 8, 2026","$2.00"]),
            ("Oct 21, 2026\nother\n$1.00",["Oct 21, 2026","$1.00"])]:
            self.assertIsNone(f.manual_chart_label_pair({"text":text,"expected":{"chart_labels":labels}}))


    def test_gap_ocr_reuses_sealed_observation_and_only_predicts_missing(self):
        from ytresearch import av_checkpoint as c, av_specialist as sp
        from unittest.mock import MagicMock
        local=self.out/"local"
        local.mkdir()
        doc={"visual":{"sha256":"a"*64},"duration_ms":1000}
        contract=sp.paddle_identity(profile=sp.PADDLE_MAX640_PROFILE)
        old={"schema":"av_job_v5","structure_schema":"av_structure_paddle_v1",
             "ocr":False,"source":doc,"policy":{"sample_ms":800},"specialist":contract}
        key=b.digest(b.json_bytes(old));base=Path("av-jobs")/key
        c.seal(local,base/"job.json",old)
        frames=[]
        for i,t in enumerate((100,300,400,700),1):
            fid="f%06d"%i;path="frames/"+fid+".png"
            from io import BytesIO
            buf=BytesIO();Image.new("RGB",(16,16),(i,0,0)).save(buf,format="PNG")
            raw=buf.getvalue();b.write_once(local,base/path,raw)
            frames.append({"id":fid,"path":path,"sha256":b.digest(raw),
                           "size_bytes":len(raw),"width":16,"height":16,"time_ms":t})
        index={"schema":"av_visual_index_v2","source_sha256":"a"*64,"duration_ms":1000,
               "policy":old["policy"],"frames":frames,"unique_pngs":4,
               "retained_bytes":sum(x["size_bytes"] for x in frames)}
        c.seal(local,base/"scan.json",index)
        raw=b.json_bytes({"width":16,"height":16,"model_settings":{
             "use_doc_preprocessor":False,"use_seal_recognition":False,"use_chart_recognition":False},
             "parsing_res_list":[],"overall_ocr_res":{"rec_texts":["visible"],
             "rec_boxes":[[1,1,8,8]],"rec_scores":[0.9]}})
        frame=frames[1];rec=sp.projection_record(local,base,frame,raw,None)
        b.write_once(local,base/rec["raw_path"],raw)
        c.Journal(local,base,key).seal_ocr(frame,rec)
        old_seal=(local/base/"cp"/(frame["id"]+".json")).read_bytes()
        obj={"status":"PARTIAL","visual_events":[{"start_ms":0,"end_ms":200},
              {"start_ms":500,"end_ms":1000}]}
        chunks=[({"index":1,"start_ms":0,"duration_ms":1000},"PARTIAL",
                 b.json_bytes(obj),obj,None,None),
                ({"index":2,"start_ms":1000,"duration_ms":500},"MISSING",None,None,None,None)]
        worker=MagicMock();worker.__enter__.return_value.predict.return_value=raw
        args=(self.out,Path("av-manual")/"fixture",local,key,doc,chunks,self.src,"paddle")
        with patch.object(s,"recheck"),patch.object(sp,"runtime_paddle_identity",return_value=contract), \
             patch.object(sp,"PaddleWorker",return_value=worker) as factory:
            partial,new=f.manual_gap_supplement(*args[:-1],None,cached_only=True)
            self.assertEqual(new,0);factory.assert_not_called()
            self.assertEqual(partial["gap_evidence"]["observed_count"],1)
            self.assertEqual(partial["gap_evidence"]["missing_count"],1)
            self.assertEqual(partial["gap_evidence"]["missing_frames"][0]["frame_id"],frames[2]["id"])
            self.assertEqual(partial["gap_evidence"]["existing_checkpoint_count"],1)
            self.assertFalse((self.out/"av-manual"/"fixture"/"gap-ocr").exists())
            supplement,new=f.manual_gap_supplement(*args)
            self.assertEqual(new,1)
            self.assertEqual(supplement["gap_evidence"]["selected_count"],2)
            self.assertEqual(supplement["gap_evidence"]["existing_checkpoint_count"],1)
            self.assertEqual([x["time_ms"] for x in supplement["observations"]],[300,400])
            worker.__enter__.return_value.predict.assert_called_once()
            factory.reset_mock()
            again,new=f.manual_gap_supplement(*args)
            self.assertEqual(new,0);factory.assert_not_called()
            self.assertEqual(again["manifest_sha256"],supplement["manifest_sha256"])
            saved,new=f.manual_gap_supplement(*args[:-1],None,cached_only=True)
            self.assertEqual(new,0);factory.assert_not_called()
            self.assertEqual(saved["gap_evidence"]["cached_observation_count"],1)
            self.assertEqual(saved["gap_evidence"]["missing_count"],0)
            self.assertEqual(saved["gap_evidence"]["observed_count"],2)
            self.assertNotEqual(saved["manifest_sha256"],partial["manifest_sha256"])
            self.assertEqual((local/base/"cp"/(frame["id"]+".json")).read_bytes(),old_seal)
            self.assertFalse((local/base/"cp"/(frames[2]["id"]+".json")).exists())
            self.assertFalse((local/base/"manifest.json").exists())
            (local/base/rec["raw_path"]).write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError,"AV_GAP_OCR_CHECKPOINT_CHANGED"):
                f.manual_gap_supplement(*args)
            factory.assert_not_called()


    def test_cached_only_export_reuses_base_images_without_ffmpeg(self):
        from io import BytesIO
        buf=BytesIO();Image.new("RGB",(8,8),"white").save(buf,format="PNG")
        png=buf.getvalue()
        media=self.out/"clip.mp4";media.write_bytes(b"fixture")
        base=Path("av-manual")/"fixture"
        chunk={"index":1,"start_ms":0,"end_ms":1000,"duration_ms":1000,
               "boundary_delta_ms":0,"media":"clip.mp4","media_sha256":b.sha(media)}
        obj={"status":"PARTIAL","speech_events":[],"limitations":[],
             "visual_events":[{"start_ms":0,"end_ms":200,"precision_ms":100,
                               "text":"visible","expected":{}}]}
        results=[(chunk,"PARTIAL",b.json_bytes(obj),obj,None,None)]
        job={"source":{"duration_ms":1000}}
        with patch("shutil.which",return_value="mock-ffmpeg"), \
             patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,png,b"")):
            original=f.build_manual(self.out,base,"fixture",job,results)
        source=Path(original["output_path"])
        selection={"cached_only":True,"selected_count":1,"observed_count":0,
                   "existing_checkpoint_count":0,"cached_observation_count":0,
                   "missing_count":1,"missing_frames":[{"frame_id":"f000001","time_ms":300,
                   "frame_sha256":"a"*64,"reason":"NO_SAVED_OCR_OBSERVATION"}]}
        supplement={"job_id":"local","manifest_sha256":b.digest(b.json_bytes(selection)),
                    "gap_evidence":selection,"observations":[],"frames":{},"raw_outputs":{}}
        with patch("shutil.which",side_effect=AssertionError("no ffmpeg lookup")), \
             patch("subprocess.run",side_effect=AssertionError("no frame extraction")):
            result=f.build_manual(self.out,base,"fixture",job,results,supplement=supplement)
            self.assertEqual(f.build_manual(self.out,base,"fixture",job,results,supplement=supplement),result)
            self.assertNotEqual(result["output_path"],original["output_path"])
            target=Path(result["output_path"])
            self.assertEqual((target/"images/0001-0001.png").read_bytes(),png)
            self.assertEqual((source/"images/0001-0001.png").read_bytes(),png)
            self.assertEqual(result["quality"]["local_ocr_missing_frames"],1)
            self.assertEqual(result["quality"]["local_ocr_observed_frames"],0)
            self.assertEqual(result["quality"]["visual_gap_ms"],800)
            self.assertFalse(result["quality"]["local_ocr_full_video_complete"])
            self.assertEqual(result["model_requests"],0)
            (source/"images/0001-0001.png").write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError,"AV_GAP_CACHED_BASE_CHANGED"):
                f.build_manual(self.out,base,"fixture",job,results,supplement=supplement)
            (source/"images/0001-0001.png").write_bytes(png)
            legacy_identity={"job_id":"fixture","responses":[{"index":1,"state":"PARTIAL",
                "response_sha256":b.digest(results[0][2]),"error":None}],
                "projection":"partial_gaps_chart_labels_v2"}
            legacy_key=b.digest(b.json_bytes(legacy_identity))
            legacy=source.parent/legacy_key[:20]
            source.rename(legacy)
            manifest=json.loads((legacy/"manifest.json").read_bytes())
            manifest["export_sha256"]=legacy_key
            (legacy/"manifest.json").write_bytes(b.json_bytes(manifest))
            reused=f.build_manual(self.out,base,"fixture",job,results,supplement=supplement)
            self.assertEqual((Path(reused["output_path"])/"images/0001-0001.png").read_bytes(),png)
            self.assertEqual((legacy/"images/0001-0001.png").read_bytes(),png)
            self.assertNotEqual(reused["output_path"],result["output_path"])



    def local_asr_fixture(self):
        from io import BytesIO
        from ytresearch import av_speech as m
        buf=BytesIO();Image.new("RGB",(8,8),"white").save(buf,format="PNG")
        png=buf.getvalue()
        media=self.out/"clip.mp4";media.write_bytes(b"fixture")
        doc={"duration_ms":1000,"audio_status":"EMBEDDED_AUDIO","visual":{
            "sha256":b.sha(media),"size_bytes":media.stat().st_size,"metadata":{
                "start_ms":0,"audio":{"start_ms":0,"duration_ms":1000}}}}
        window={"index":1,"start_ms":0,"end_ms":1000}
        job={"schema":p.MANUAL_SCHEMA,"source":doc,"windows":[window]}
        key=b.digest(b.json_bytes(job));base=p.manual_base(key)
        chunk={**window,"duration_ms":1000,"boundary_delta_ms":0,"media":"clip.mp4",
               "media_sha256":b.sha(media),"media_size_bytes":media.stat().st_size,
               "response":(base/"incoming/0001.json").as_posix()}
        obj={"status":"PARTIAL","speech_events":[{"start_ms":0,"end_ms":1000,
            "state":"MISSING","text":"","precision_ms":100}],"limitations":["no audio"],
            "visual_events":[{"start_ms":0,"end_ms":900,"precision_ms":100,
                               "text":"visible","expected":{"slide":["visible"]}}]}
        raw=b.json_bytes(obj)
        b.write_once(self.out,base/"job.json",b.json_bytes(job))
        b.write_once(self.out,base/"chunks.json",b.json_bytes([chunk]))
        b.write_once(self.out,chunk["response"],raw)
        b.write_once(self.out,base/"acp/0001/capture.json",b.json_bytes({
            "status":"CAPTURED","response_state":"PARTIAL","response_sha256":b.digest(raw),
            "prompt_frame_written":True,"owned_child_stopped":True}))
        with patch("shutil.which",return_value="mock-ffmpeg"), \
             patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,png,b"")):
            prior=f.build_manual(self.out,base,key,job,p.manual_results(self.out,[chunk]))
        manifest={"schema":m.LOCAL_ASR_MODEL_SCHEMA,"model":"Systran/faster-whisper-large-v3",
                  "revision":"edaa852ec7e145841d8ffdb056a99866b5f0a478",
                  "files":{k:{"size_bytes":1,"sha256":"a"*64} for k in m.LOCAL_ASR_FILES},
                  "versions":{k:"fixture" for k in m.LOCAL_ASR_PACKAGES}}
        model={"manifest":manifest,"manifest_sha256":m.digest(manifest)}
        audio={"sample_rate":16000,"samples":16000,"start_sample":0,
               "pcm_sha256":"a"*64,"audio_tail_samples":0}
        segments=[{"start":.1,"end":.4,"text":"candidate","avg_logprob":-.2,
                   "no_speech_prob":.01,"compression_ratio":1.0,"temperature":0}]
        language={"language":"ko","language_probability":.9}
        return key,base,Path(prior["output_path"]),model,audio,segments,language

    def test_local_asr_export_one_shot_cache_and_no_visual_reprocessing(self):
        from ytresearch import av_speech as m
        key,base,prior,model,audio,segments,language=self.local_asr_fixture()
        before={x.relative_to(prior).as_posix():b.sha(x) for x in prior.rglob("*") if x.is_file()}
        with patch.object(s,"recheck"),patch.object(m,"local_asr_model",return_value=model) as check, \
             patch.object(m,"local_asr_decode",return_value=("pcm",audio)) as decode, \
             patch.object(m,"local_asr_infer",return_value=(segments,language)) as infer, \
             patch("shutil.which",side_effect=AssertionError("no executable lookup")), \
             patch("subprocess.run",side_effect=AssertionError("no external process")), \
             patch("subprocess.Popen",side_effect=AssertionError("no dispatch")):
            result=p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src)
            self.assertEqual(result["local_asr_inference_runs"],1)
            self.assertEqual(check.call_count,2)
            decode.assert_called_once();infer.assert_called_once()
            target=Path(result["output_path"])
            self.assertNotEqual(target,prior)
            self.assertEqual(result["quality"]["local_asr"]["remaining_missing_ms"],700)
            self.assertEqual(result["quality"]["visual_gap_ms"],100)
            self.assertFalse(result["quality"]["accuracy_verified"])
            for name,digest in before.items():
                self.assertEqual(b.sha(prior/name),digest)
                if name not in ("manifest.json","timeline.json","quality.json","report.md","transcript.txt"):
                    self.assertEqual(b.sha(target/name),digest)
            self.assertIn(b"[LOCAL_ASR_CANDIDATE] candidate",(target/"transcript.txt").read_bytes())
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_ATTEMPT_EXISTS_NO_REPLAY"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src)
            infer.assert_called_once()
            cached=p.manual_export(self.out,key,source_root=self.src,
                                    local_asr_evidence=result["local_asr_evidence_sha256"])
            self.assertEqual(cached["output_path"],result["output_path"])
            self.assertEqual(cached["local_asr_inference_runs"],0)
            decode.assert_called_once();infer.assert_called_once()
            self.assertEqual(check.call_count,2)
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_EVIDENCE_CHANGED"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_evidence="f"*64)
            # Preserve source export on all ASR paths, and fail closed on damaged input/output.
            (target/"images/0001-0001.png").write_bytes(b"damaged")
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_EXPORT_CHANGED"):
                p.manual_export(self.out,key,source_root=self.src,
                                local_asr_evidence=result["local_asr_evidence_sha256"])
            (prior/"images/0001-0001.png").write_bytes(b"damaged")
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_BASE_CHANGED"):
                p.manual_export(self.out,key,source_root=self.src,
                                local_asr_evidence=result["local_asr_evidence_sha256"])
            infer.assert_called_once()

    def test_local_asr_failed_attempt_and_option_scope(self):
        from ytresearch import av_speech as m
        key,base,prior,model,audio,segments,language=self.local_asr_fixture()
        with patch.object(s,"recheck"),patch.object(m,"local_asr_model",return_value=model), \
             patch.object(m,"local_asr_decode",return_value=("pcm",audio)), \
             patch.object(m,"local_asr_infer",side_effect=b.BatchError("FIXTURE_STOP")) as infer:
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_OPTION_SCOPE"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,gap_ocr=True)
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_OPTION_SCOPE"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                local_asr_evidence="a"*64)
            infer.assert_not_called()
            with self.assertRaisesRegex(b.BatchError,"FIXTURE_STOP"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src)
            self.assertTrue((self.out/base/"local-asr/intent.json").is_file())
            self.assertTrue((self.out/base/"local-asr/failure.json").is_file())
            self.assertFalse((self.out/base/"local-asr/evidence.json").exists())
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_ATTEMPT_EXISTS_NO_REPLAY"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src)
            infer.assert_called_once()
            self.assertTrue((prior/"manifest.json").exists())



    def test_local_asr_raw_survives_global_validation_failure(self):
        from ytresearch import av_speech as m
        key,base,prior,model,audio,segments,language=self.local_asr_fixture()
        language["language_probability"]=2
        with patch.object(s,"recheck"),patch.object(m,"local_asr_model",return_value=model), \
             patch.object(m,"local_asr_decode",return_value=("pcm",audio)), \
             patch.object(m,"local_asr_infer",return_value=(segments,language)) as infer:
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_LANGUAGE"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src)
            raw=b.parse_json((self.out/base/"local-asr/raw-segments.json").read_bytes())
            self.assertEqual(raw["segments"],segments)
            self.assertEqual(raw["language"],language)
            self.assertFalse((self.out/base/"local-asr/evidence.json").exists())
            self.assertTrue((self.out/base/"local-asr/failure.json").is_file())
            link={"intent_sha256":b.sha(self.out/base/"local-asr/intent.json"),
                  "failure_sha256":b.sha(self.out/base/"local-asr/failure.json")}
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_RECOVERY_PRIOR_FILES"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                local_asr_recovery=link)
            infer.assert_called_once()

    def test_local_asr_recovery_preserves_legacy_failure_and_one_slot(self):
        from ytresearch import av_speech as m
        key,base,prior,model,audio,segments,language=self.local_asr_fixture()
        _,_,job,chunks=p.manual_load(self.out,key)
        context=f.local_asr_base(self.out,base,key,job,p.manual_results(self.out,chunks))
        old_intent={"schema":"av_local_asr_intent_v1","binding":context["binding"],
                    "model":model,"config":m.LOCAL_ASR_CONFIG,"audio":audio}
        old_failure={"schema":"av_local_asr_failure_v1","code":"AV_LOCAL_ASR_SEGMENT",
                     "retry_authorized":False}
        old=base/"local-asr"
        b.write_once(self.out,old/"intent.json",b.json_bytes(old_intent))
        b.write_once(self.out,old/"failure.json",b.json_bytes(old_failure))
        link={"intent_sha256":m.digest(old_intent),"failure_sha256":m.digest(old_failure)}
        invalid={**segments[0],"start":.5,"end":.5,"text":"zero duration"}
        rows=segments+[invalid]
        folder=self.out/base/"local-asr-recovery-v1"
        with patch.object(s,"recheck"),patch.object(m,"local_asr_model",return_value=model), \
             patch.object(m,"local_asr_decode",return_value=("pcm",audio)), \
             patch.object(m,"local_asr_infer",return_value=(rows,language)) as infer, \
             patch("subprocess.Popen",side_effect=AssertionError("no dispatch")), \
             patch("subprocess.run",side_effect=AssertionError("no extraction")):
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_RECOVERY_PRIOR_CHANGED"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                local_asr_recovery={**link,"failure_sha256":"f"*64})
            with patch.object(m,"local_asr_decode",return_value=("pcm",{**audio,"pcm_sha256":"b"*64})):
                with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_RECOVERY_INPUT_CHANGED"):
                    p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                    local_asr_recovery=link)
            infer.assert_not_called()
            self.assertFalse(folder.exists())
            result=p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                   local_asr_recovery=link)
            infer.assert_called_once()
            evidence=b.parse_json((folder/"evidence.json").read_bytes())
            self.assertEqual(evidence["segments"],segments)
            self.assertEqual(evidence["rejected_segments"],[{"index":1,"reasons":["NONPOSITIVE_DURATION"]}])
            self.assertEqual((folder/"raw-segments.json").read_bytes(),b.json_bytes(evidence["raw_capture"]))
            self.assertEqual(evidence["raw_capture"]["intent"]["recovery"],link)
            self.assertEqual(result["quality"]["local_asr"]["remaining_missing_ms"],700)
            self.assertEqual(result["quality"]["local_asr"]["raw_segments"],2)
            self.assertEqual(result["quality"]["local_asr"]["rejected_segments"],1)
            self.assertEqual(b.sha(self.out/old/"intent.json"),link["intent_sha256"])
            self.assertEqual(b.sha(self.out/old/"failure.json"),link["failure_sha256"])
            self.assertEqual((Path(result["output_path"])/"images/0001-0001.png").read_bytes(),
                             (prior/"images/0001-0001.png").read_bytes())
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_ATTEMPT_EXISTS_NO_REPLAY"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                local_asr_recovery=link)
            cached=p.manual_export(self.out,key,source_root=self.src,
                local_asr_evidence=result["local_asr_evidence_sha256"],local_asr_recovery=link)
            self.assertEqual(cached["local_asr_inference_runs"],0)
            self.assertEqual(cached["output_path"],result["output_path"])
            infer.assert_called_once()
            (folder/"raw-segments.json").write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_RAW_CHANGED"):
                p.manual_export(self.out,key,source_root=self.src,
                    local_asr_evidence=result["local_asr_evidence_sha256"],local_asr_recovery=link)
            infer.assert_called_once()



    def test_local_asr_recovery_failure_consumes_only_extra_slot(self):
        from ytresearch import av_speech as m
        key,base,prior,model,audio,segments,language=self.local_asr_fixture()
        _,_,job,chunks=p.manual_load(self.out,key)
        context=f.local_asr_base(self.out,base,key,job,p.manual_results(self.out,chunks))
        old_intent={"schema":"av_local_asr_intent_v1","binding":context["binding"],
                    "model":model,"config":m.LOCAL_ASR_CONFIG,"audio":audio}
        old_failure={"schema":"av_local_asr_failure_v1","code":"AV_LOCAL_ASR_SEGMENT",
                     "retry_authorized":False}
        old=base/"local-asr"
        b.write_once(self.out,old/"intent.json",b.json_bytes(old_intent))
        b.write_once(self.out,old/"failure.json",b.json_bytes(old_failure))
        link={"intent_sha256":m.digest(old_intent),"failure_sha256":m.digest(old_failure)}
        folder=self.out/base/"local-asr-recovery-v1"
        with patch.object(s,"recheck"),patch.object(m,"local_asr_model",return_value=model), \
             patch.object(m,"local_asr_decode",return_value=("pcm",audio)), \
             patch.object(m,"local_asr_infer",side_effect=b.BatchError("FIXTURE_STOP")) as infer:
            with self.assertRaisesRegex(b.BatchError,"FIXTURE_STOP"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                local_asr_recovery=link)
            self.assertTrue((folder/"intent.json").is_file())
            self.assertTrue((folder/"failure.json").is_file())
            self.assertFalse((folder/"evidence.json").exists())
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_ATTEMPT_EXISTS_NO_REPLAY"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src,
                                local_asr_recovery=link)
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_ATTEMPT_EXISTS_NO_REPLAY"):
                p.manual_export(self.out,key,source_root=self.src,local_asr_model_dir=self.src)
            infer.assert_called_once()
            self.assertEqual(b.sha(self.out/old/"intent.json"),link["intent_sha256"])
            self.assertEqual(b.sha(self.out/old/"failure.json"),link["failure_sha256"])
            self.assertTrue((prior/"manifest.json").exists())


    def test_local_asr_cache_boundary_reprojection_preserves_both_exports(self):
        import math
        from ytresearch import av_speech as m
        key,base,prior,model,audio,segments,language=self.local_asr_fixture()
        _,_,job,chunks=p.manual_load(self.out,key)
        context=f.local_asr_base(self.out,base,key,job,p.manual_results(self.out,chunks))
        old_intent={"schema":"av_local_asr_intent_v1","binding":context["binding"],
                    "model":model,"config":m.LOCAL_ASR_CONFIG,"audio":audio}
        old_failure={"schema":"av_local_asr_failure_v1","code":"AV_LOCAL_ASR_SEGMENT",
                     "retry_authorized":False}
        old=base/"local-asr"
        b.write_once(self.out,old/"intent.json",b.json_bytes(old_intent))
        b.write_once(self.out,old/"failure.json",b.json_bytes(old_failure))
        link={"intent_sha256":m.digest(old_intent),"failure_sha256":m.digest(old_failure)}
        folder=base/"local-asr-recovery-v1"
        intent={**old_intent,"recovery":link}
        rows=[{**segments[0],"end":math.nextafter(.4,math.inf)},
              {**segments[0],"start":.4,"end":.6,"text":"second"}]
        raw=m.local_asr_raw_capture(intent,rows,language)
        v2=m.local_asr_admit(raw,context["binding"])
        for name,value in (("intent.json",intent),("raw-segments.json",raw),("evidence.json",v2)):
            b.write_once(self.out,folder/name,b.json_bytes(value))
        v2sha=m.digest(v2)
        with patch.object(s,"recheck"), \
             patch.object(m,"local_asr_model",side_effect=AssertionError("no model load")), \
             patch.object(m,"local_asr_decode",side_effect=AssertionError("no decode")), \
             patch.object(m,"local_asr_infer",side_effect=AssertionError("no inference")), \
             patch("subprocess.Popen",side_effect=AssertionError("no dispatch")), \
             patch("subprocess.run",side_effect=AssertionError("no extraction")):
            args={"source_root":self.src,"local_asr_evidence":v2sha,"local_asr_recovery":link}
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_PRIOR_EXPORT_REQUIRED"):
                p.manual_export(self.out,key,**args,local_asr_reproject=True)
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_OPTION_SCOPE"):
                p.manual_export(self.out,key,**args,local_asr_model_dir=self.src,local_asr_reproject=True)
            original=p.manual_export(self.out,key,**args)
            target=Path(original["output_path"])
            self.assertEqual(original["quality"]["local_asr"]["candidate_ms"],0)
            frozen={x:b.sha(x) for path in (prior,target,self.out/old,self.out/folder)
                    for x in path.rglob("*") if x.is_file()}
            corrected=p.manual_export(self.out,key,**args,local_asr_reproject=True)
            self.assertEqual(corrected["local_asr_inference_runs"],0)
            self.assertEqual(corrected["local_asr_reprojected_from"],v2sha)
            self.assertEqual(corrected["quality"]["local_asr"]["candidate_ms"],500)
            self.assertEqual(corrected["quality"]["local_asr"]["remaining_missing_ms"],500)
            new=Path(corrected["output_path"])
            self.assertNotIn(new,(prior,target))
            self.assertEqual(b.parse_json((new/"asr-evidence.json").read_bytes())["schema"],
                             m.LOCAL_ASR_V3_SCHEMA)
            self.assertEqual(b.sha(new/"images/0001-0001.png"),b.sha(prior/"images/0001-0001.png"))
            self.assertEqual({x:b.sha(x) for x in frozen},frozen)
            self.assertEqual(p.manual_export(self.out,key,**args,local_asr_reproject=True)["output_path"],
                             corrected["output_path"])
            (target/"transcript.txt").write_bytes(b"changed")
            with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_ASR_EXPORT_CHANGED"):
                p.manual_export(self.out,key,**args,local_asr_reproject=True)


    def test_low_memory_streamed_export_identical_and_failure_unsealed(self):
        media=self.out/"clip.mp4"
        shutil.copyfile(self.make_video(),media)
        chunk={"index":1,"start_ms":0,"end_ms":2000,"duration_ms":2000,
               "boundary_delta_ms":0,"media":"clip.mp4","media_sha256":b.sha(media)}
        obj={"status":"PARTIAL","speech_events":[],"limitations":[],
             "visual_events":[{"start_ms":i,"end_ms":i+300,"precision_ms":100,
                              "text":"synthetic","expected":{}} for i in (0,500,1000)]}
        raw=b.json_bytes(obj)
        results=[(chunk,"PARTIAL",raw,obj,None,None)]
        job={"source":{"duration_ms":2000}}
        original=f.build_manual(self.out,Path("ordinary"),"fixture",job,results)
        standard=Path(original["output_path"])
        identity=standard.name
        frozen={x.relative_to(standard).as_posix():b.sha(x)
                for x in standard.rglob("*") if x.is_file()}
        self.assertEqual(len(list((standard/"images").glob("*.png"))),3)
        lowjob={**job,"runtime_profile":"low_memory_v1"}
        target=self.out/"low"/"exports"/identity
        real_run=subprocess.run
        calls=[]
        def inspect(*args,**kwargs):
            if calls:
                self.assertTrue((target/"images"/("0001-%04d.png"%len(calls))).is_file())
            calls.append(1)
            return real_run(*args,**kwargs)
        with patch("subprocess.run",side_effect=inspect):
            result=f.build_manual(self.out,Path("low"),"fixture",lowjob,results)
        self.assertEqual(len(calls),3)
        self.assertEqual(Path(result["output_path"]),target)
        self.assertEqual({x.relative_to(target).as_posix():b.sha(x)
                          for x in target.rglob("*") if x.is_file()},frozen)
        self.assertEqual(f.build_manual(self.out,Path("low"),"fixture",lowjob,results),result)
        write=b.write_once
        def fail(root,relative,data):
            if relative.name=="0001-0002.png":
                raise OSError("synthetic write failure")
            return write(root,relative,data)
        with patch.object(b,"write_once",side_effect=fail):
            with self.assertRaisesRegex(b.BatchError,"AV_LOW_MEMORY_ARTIFACT_WRITE_FAILED"):
                f.build_manual(self.out,Path("failed"),"fixture",lowjob,results)
        failed=self.out/"failed"/"exports"/identity
        self.assertTrue((failed/"images/0001-0001.png").is_file())
        self.assertFalse((failed/"manifest.json").exists())
        # An interrupted export is rebuilt; its unsealed files are kept aside.
        partial={x.relative_to(failed).as_posix():b.sha(x) for x in failed.rglob("*") if x.is_file()}
        again=f.build_manual(self.out,Path("failed"),"fixture",lowjob,results)
        self.assertEqual(Path(again["output_path"]),failed)
        self.assertEqual({x.relative_to(failed).as_posix():b.sha(x)
                          for x in failed.rglob("*") if x.is_file()},frozen)
        self.assertEqual([x.name for x in failed.parent.iterdir()],[identity])
        aside,=(self.out/"failed"/"unsealed").iterdir()
        self.assertEqual({x.relative_to(aside).as_posix():b.sha(x)
                          for x in aside.rglob("*") if x.is_file()},partial)
        self.assertEqual({x.relative_to(standard).as_posix():b.sha(x)
                          for x in standard.rglob("*") if x.is_file()},frozen)

    def test_low_memory_prepare_profile_threads_and_identity(self):
        # Synthetic oversized source; real encoder is not needed to prove flags.
        source=self.src/"fixture.mp4"
        with source.open("wb") as handle:
            handle.truncate(p.MANUAL_MEDIA_LIMIT+1)
        meta={"width":1920,"height":1080,"duration_ms":300000,"audio":{"codec":"aac"}}
        doc={"kind":"ACQUIRED_YOUTUBE","duration_ms":300000,"audio_status":"EMBEDDED_AUDIO",
             "visual":{"path":"fixture.mp4","metadata":meta,"size_bytes":source.stat().st_size,
                       "sha256":b.sha(source)}}
        commands=[]
        def encode(args,**kwargs):
            commands.append(args)
            Path(args[-1]).write_bytes(b"synthetic clip")
            return subprocess.CompletedProcess(args,0,b"",b"")
        def inspect(root,relative,max_bytes):
            file=root/relative
            return {"metadata":meta,"sha256":b.sha(file),"size_bytes":file.stat().st_size}
        for profile in ("low_memory_v1","low_memory_v2"):
            with self.subTest(profile=profile):
                out=self.root/profile
                out.mkdir()
                commands.clear()
                with patch.dict(os.environ,{"YTR_ENGINE_PROFILE":profile}), \
                     patch.object(s,"recheck"),patch.object(s,"inspect",side_effect=inspect), \
                     patch.object(p,"_manual_source_audio",return_value=("aac",128_000)), \
                     patch("shutil.which",return_value="mock-ffmpeg"), \
                     patch("subprocess.run",side_effect=encode):
                    result=p.manual_prepare(out,self.src,doc)
                self.assertEqual(len(commands),1)
                cmd=commands[0]
                self.assertLess(cmd.index("-threads"),cmd.index("-i"))
                self.assertLess(cmd.index("-filter_threads"),cmd.index("-i"))
                self.assertEqual(self.option(cmd,"-threads"),"2")
                self.assertEqual(self.option(cmd,"-threads:v"),"3")
                self.assertEqual(self.option(cmd,"-filter_threads"),"1")
                self.assertEqual(self.option(cmd,"-crf"),"15")
                self.assertEqual(self.option(cmd,"-preset"),"veryfast")
                self.assertEqual(self.option(cmd,"-c:a"),"copy")
                self.assertNotIn("-vf",cmd)
                key=result["job_id"]
                job=b.parse_json((out/"av-manual"/key/"job.json").read_bytes())
                self.assertEqual(job["runtime_profile"],profile)
                self.assertEqual(len(result["chunks"]),1)
                with self.assertRaisesRegex(b.BatchError,"AV_LOW_MEMORY_SUPPLEMENT_DISABLED"):
                    p.manual_export(out,key,gap_ocr=True)


if __name__=="__main__":
    unittest.main()
