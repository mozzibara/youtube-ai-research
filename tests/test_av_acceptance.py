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
        self.assertIn("--paddle-profile",r.stdout)
        self.assertIn("TEXT_DET_MAX640_V1",r.stdout)

    def test_selected_job_checkpoint_bundle_and_tamper(self):
        with tempfile.TemporaryDirectory(prefix="avp",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None) as temp:
            root=Path(temp).resolve();src=root/"s";out=root/"o";src.mkdir();out.mkdir()
            subprocess.run([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi",
                            "-i","color=c=white:size=160x120:rate=5:duration=3","-an","-c:v","libx264","-pix_fmt","yuv420p",str(src/"fixture.mp4")],
                           capture_output=True,check=True,timeout=30)
            doc=s.resolve(src,local_media="fixture.mp4")
            preview_run=subprocess.run([sys.executable,"-m","ytresearch","extract-video",
                                        "--local-media","fixture.mp4","--root",str(out),
                                        "--source-root",str(src)],capture_output=True,text=True,timeout=60)
            self.assertEqual(preview_run.returncode,0,preview_run.stderr)
            preview=json.loads(preview_run.stdout)
            self.assertEqual(preview["status"],"LOCAL_PLAN_PREPARED")
            self.assertEqual(preview["coverage_status"],"PLANNED_NOT_MEASURED")
            self.assertEqual(preview["visual_sampling_policy"],c.load(out,preview["job_id"])[2]["policy"])
            self.assertEqual(preview["model_requests"],0)
            self.assertFalse(preview["live_execution_authorized"])
            raw=json.dumps({"width":160,"height":120,
                 "model_settings":{"use_doc_preprocessor":False,"use_seal_recognition":False,"use_chart_recognition":False},
                 "parsing_res_list":[{"block_label":"text","block_content":"Lecture","block_bbox":[4,5,80,25],"block_order":0},
                                     {"block_label":"text","block_content":"Example","block_bbox":[4,35,80,55],"block_order":1}],
                 "overall_ocr_res":{"rec_texts":["Lecture","Example"],"rec_boxes":[[4,5,80,25],[4,35,80,55]],"rec_scores":[.9,.9]}}).encode()
            fake=MagicMock();fake.__enter__.return_value=fake;fake.__exit__.return_value=False
            with patch.object(sp,"check_prepared"),patch.object(sp,"PaddleWorker",return_value=fake),patch.object(e,"tesseract",side_effect=AssertionError("fallback")):
                key=c.prepare(out,src,doc,paddle_root=root)
                self.assertEqual(c.load(out,key)[2]["schema"],"av_job_v5")
                self.assertEqual(c.load(out,key)[2]["specialist"]["network_policy"],sp.PADDLE_LOCAL_POLICY)
                with patch.dict(os.environ,{sp.PADDLE_POLICY_ENV:sp.PADDLE_PHYSICAL_POLICY}):
                    legacy=c.prepare(out,src,doc,paddle_root=root)
                    self.assertNotEqual(key,legacy)
                with self.assertRaisesRegex(b.BatchError,"AV_PADDLE_NETWORK_POLICY_MISMATCH"):
                    c.execute(out,src,legacy,paddle_root=root)
                self.assertFalse((out/"av-jobs"/legacy/"started").exists())
                fake.predict.assert_not_called()
                def pause_after_prediction(*args):
                    c.pause(out,key)
                    return raw
                fake.predict.side_effect=pause_after_prediction
                with self.assertRaisesRegex(b.BatchError,"AV_LOCAL_PAUSED"):
                    c.execute(out,src,key,paddle_root=root)
                self.assertEqual(c.progress(out,key)["status"],"PAUSE_REQUESTED")
                self.assertEqual(c.progress(out,key)["ocr_records_observed"],1)
                fake.predict.side_effect=AssertionError("sealed frame inferred twice")
                self.assertEqual(c.execute(out,src,key,resume=True,paddle_root=root)["status"],"REVIEW_REQUIRED_COMPLETE")
                self.assertEqual(fake.predict.call_count,1)
                base=Path("av-jobs")/key
                self.assertEqual(c.verify(out,key)["visual_engine_contract"],sp.paddle_identity())
                with patch.dict(os.environ,{sp.PADDLE_POLICY_ENV:sp.PADDLE_PHYSICAL_POLICY}):
                    self.assertEqual(c.verify(out,key)["visual_engine_contract"],sp.paddle_identity(sp.PADDLE_LOCAL_POLICY))
                self.assertEqual(c.read(out,base/"structure.json")["schema"],"av_structure_paddle_v1")
                self.assertEqual(c.execute(out,src,key,resume=True)["status"],"REVIEW_REQUIRED_COMPLETE")
                self.assertEqual(fake.predict.call_count,1)
                from ytresearch import av_quality as q
                manifest_before=(out/base/"manifest.json").read_bytes()
                gold={"schema":"av_gold_v1","corpus":"synthetic","source_sha256":doc["visual"]["sha256"],
                      "duration_ms":doc["duration_ms"],"speech_applicability":"NO_AUDIO_STREAM","speech":[],
                      "windows":[{"id":"all","start_ms":0,"end_ms":doc["duration_ms"],
                                  "text":"Lecture\nExample","salient_text":["Lecture","Example"],
                                  "expected":{"slide":["Lecture","Example"]}}]}
                original=q.evaluate(out,key,gold)
                reviewed=q.evaluate(out,key,gold,review_projection_v2=True)
                self.assertTrue(original["fixture_thresholds_met"])
                self.assertTrue(reviewed["projection_review"]["candidate_thresholds_met"])
                self.assertTrue(reviewed["projection_review"]["candidate_only"])
                self.assertFalse(reviewed["fixture_thresholds_met"])
                self.assertEqual(reviewed["screen_text"],original["screen_text"])
                self.assertEqual((out/base/"manifest.json").read_bytes(),manifest_before)
                self.assertEqual(fake.predict.call_count,1)
                # Same source and same sampling; a distinct inference profile
                # must create a separate job, run OCR there, and keep old bytes.
                repaired=c.prepare(out,src,doc,paddle_root=root,paddle_profile=sp.PADDLE_MAX640_PROFILE)
                self.assertNotEqual(repaired,key)
                self.assertEqual(c.load(out,repaired)[2]["specialist"],
                                 sp.paddle_identity(profile=sp.PADDLE_MAX640_PROFILE))
                self.assertFalse((out/"av-jobs"/repaired/"ocr").exists())
                fake.predict.reset_mock()
                fake.predict.side_effect=None
                fake.predict.return_value=raw
                with patch.object(sp,"PaddleWorker",return_value=fake) as launch:
                    self.assertEqual(c.execute(out,src,repaired,paddle_root=root)["status"],
                                     "REVIEW_REQUIRED_COMPLETE")
                    launch.assert_called_once_with(root,profile=sp.PADDLE_MAX640_PROFILE)
                self.assertEqual(fake.predict.call_count,1)
                self.assertEqual(c.verify(out,repaired)["visual_engine_contract"],
                                 sp.paddle_identity(profile=sp.PADDLE_MAX640_PROFILE))
                self.assertEqual((out/base/"manifest.json").read_bytes(),manifest_before)
                with patch.object(sp,"PaddleWorker",side_effect=AssertionError("completed profile relaunched")):
                    c.execute(out,src,repaired,resume=True,paddle_root=root)
                with self.assertRaisesRegex(b.BatchError,"AV_PADDLE_PROFILE_REQUIRES_ENGINE"):
                    c.prepare(out,src,doc,paddle_profile=sp.PADDLE_MAX640_PROFILE)
                record=c.read(out,base/"visual.json")["records"][0]
                (out/base/record["raw_path"]).write_bytes(b"{}")
                with self.assertRaises(b.BatchError):c.verify(out,key)
                with self.assertRaises(b.BatchError):q.evaluate(out,key,gold,review_projection_v2=True)

    def test_paired_cli_real_local_bundle_supplied_capture_only(self):
        # Exact 300s native source, mock OCR and synthetic claimed speech:
        # exercising product integration, NOT actual recognition acceptance.
        from ytresearch import av_speech as m,av_quality as q
        with tempfile.TemporaryDirectory(prefix="ap",dir=os.environ.get("RUNNER_TEMP") if os.name=="nt" else None) as temp:
            root=Path(temp).resolve()
            src=root/"s";out=root/"o";inputs=root/"i"
            for path in (src,out,inputs):path.mkdir()
            subprocess.run([shutil.which("ffmpeg"),"-hide_banner","-loglevel","error",
                "-f","lavfi","-i","color=c=white:size=160x120:rate=1:duration=300",
                "-f","lavfi","-i","sine=frequency=440:sample_rate=8000:duration=300",
                "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-t","300",
                str(src/"fixture.mp4")],capture_output=True,check=True,timeout=90)
            doc=s.resolve(src,local_media="fixture.mp4")
            self.assertEqual(doc["duration_ms"],300000)
            self.assertEqual(doc["audio_status"],"EMBEDDED_AUDIO")
            raw=b.json_bytes({"width":160,"height":120,
                 "model_settings":{"use_doc_preprocessor":False,"use_seal_recognition":False,
                                   "use_chart_recognition":False},
                 "parsing_res_list":[{"block_label":"text","block_content":"Example",
                                      "block_bbox":[4,5,80,25],"block_order":0}],
                 "overall_ocr_res":{"rec_texts":["Example"],"rec_boxes":[[4,5,80,25]],
                                    "rec_scores":[.9]}})
            fake=MagicMock();fake.__enter__.return_value=fake;fake.__exit__.return_value=False
            fake.predict.return_value=raw
            with patch.object(sp,"check_prepared"),patch.object(sp,"PaddleWorker",return_value=fake):
                key=c.prepare(out,src,doc,paddle_root=root,sample_ms=10000)
                c.execute(out,src,key,paddle_root=root)
            self.assertEqual(fake.predict.call_count,1)
            base=Path("av-jobs")/key
            original=(out/base/"manifest.json").read_bytes()
            sealed=c.verify(out,key);index=c.read(out,base/"visual-index.json")
            frame=index["frames"][0];source_sha=doc["visual"]["sha256"]
            gold={"schema":"av_gold_v1","source_sha256":source_sha,"duration_ms":300000,
                  "corpus":"synthetic_integration_not_human_gold",
                  "speech_applicability":"REFERENCE_REQUIRED",
                  "speech":[{"start_ms":0,"end_ms":300000,"text":"alpha beta"}],
                  "windows":[{"id":"w1","start_ms":0,"end_ms":299500,"text":"Example",
                      "salient_text":["Example"],"chart_pixel_tolerance":2,
                      "chart_calibration":[{"plot":0,"frame_id":frame["id"],
                         "frame_sha256":frame["sha256"],"bbox":[0,0,100,100],
                         "scale":"linear","x_ticks":[[0,0],[100,10]],
                         "y_ticks":[[100,0],[0,10]]}],
                      "expected":{"slide":["Example"],"code":["x = 1"],"terminal":["ok"],
                         "formula":["x^2"],"table":[["item"]],"table_spans":[[0,0,1,1,"item"]],
                         "chart_labels":["x","y"],"chart_axis_labels":[[0,"x","5"]],
                         "chart_series":[[0,5,5]],"chart_points":[[0,5,5]],
                         "diagram":[["X","→","Y"]]}},
                     {"id":"w2","start_ms":299500,"end_ms":300000,
                      "text":"brief","salient_text":["brief"],"expected":{}}]}
            p=q.evaluate(out,key,gold)
            data={"prepare.json":{"executable_sha256":"1"*64,"code_head":"a"*40,
                                  "ci_run_id":1,"timeout_seconds":600},
                  "gold.json":gold,"config.json":{"synthetic":True},
                  "history.json":{"synthetic":True},
                  "rights.json":{"source_sha256":source_sha,"full_transcription_allowed":True,
                                 "external_transfer_allowed":True},
                  "gold-review.json":{"source_sha256":source_sha,"gold_sha256":m.digest(gold),
                                      "human_reviewed":True},
                  "paddle-review.json":{"gold_sha256":m.digest(gold),
                      "bundle_manifest_sha256":m.digest(sealed),"quality_sha256":m.digest(p),
                      "critical_fabrication_count":0,"semantic_review_pass":False}}
            def put(name,value):
                (inputs/name).write_bytes(b.json_bytes(value))
            for name,value in data.items():put(name,value)
            def run(phase,sha=None,ok=True):
                cmd=[sys.executable,"-m","ytresearch","extract-export",key,
                     "--root",str(out),"--source-root",str(src),
                     "--paired-evidence-root",str(inputs),"--paired-phase",phase]
                if sha:cmd+=["--paired-contract-sha256",sha]
                cp=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
                self.assertEqual(cp.returncode,0 if ok else 1,cp.stdout+cp.stderr)
                result=json.loads(cp.stdout)
                self.assertEqual(result["model_requests"],0)
                self.assertFalse(result["live_execution_authorized"])
                return result
            preview=run("prepare");sha=preview["contract_sha256"]
            self.assertEqual(preview["status"],"OFFLINE_PAIR_PREVIEW_NOT_APPROVAL")
            self.assertEqual(run("prepare")["contract_sha256"],sha)
            self.assertEqual(run("compare",sha,ok=False)["status"],"BLOCKED")
            prepared=run("architecture-prepare",sha)
            extension_sha=prepared["architecture_contract_sha256"]
            frozen=m.read_sidecar(out,key,sha,"architecture-prepare")
            extension=m.strict_json(frozen["architecture-contract.json"])
            local=b.parse_json(frozen["local-observations.json"])
            self.assertEqual(extension_sha,m.digest(extension))
            self.assertEqual(extension["local_observations_sha256"],m.digest(local))
            self.assertEqual(prepared["input_preflight"],m.architecture_input_preflight(local,gold,index))
            self.assertFalse(prepared["input_preflight"]["local_quality_pass_required"])
            self.assertFalse(prepared["input_preflight"]["actual_authority_verified"])
            self.assertEqual(run("architecture-prepare",sha),prepared)
            self.assertEqual(run("architecture-merge",sha,ok=False)["status"],"BLOCKED")
            def capture(slot):
                return {"status":"COMPLETE","limitations":[],
                        "speech_events":[{"start_ms":0,"end_ms":300000,
                          "precision_ms":1000,"state":"SPEECH","text":"alpha beta"}],
                        "visual_events":[] if slot=="A" else [
                          {"start_ms":0,"end_ms":299500,"precision_ms":1000,
                           "text":"Example","expected":{"slide":["Example"]}}]}
            def review(slot,raw,operator):
                return {"contract_sha256":sha,"slot":slot,"response_sha256":b.digest(raw),
                        "session_sha256":("2" if slot=="A" else "3")*64,
                        "receipt_sha256":("4" if slot=="A" else "5")*64,
                        "operator_review_sha256":operator,"attachment_sha256":source_sha,
                        "model":m.MODEL,"effort":m.EFFORT,"settled":True,
                        "critical_fabrication_count":0,"timing_review_pass":True,
                        "no_unexpected_tools":True,"no_substitution":True,
                        "capture_complete":True,"containment_review_pass":True,
                        "cost_review_pass":True}
            a=b.json_bytes(capture("A"))
            (inputs/"response-a.json").write_bytes(a)
            put("review-a.json",review("A",a,"6"*64))
            ar=run("review-a",sha)
            self.assertTrue(ar["a_supplied_checks_pass"])
            self.assertFalse(ar["actual_settlement_verified"])
            bb=b.json_bytes(capture("B"))
            (inputs/"response-b.json").write_bytes(bb)
            native={"contract_sha256":sha,"response_sha256":b.digest(bb),
                    "windows":[{"window_id":"w1","event_index":0,"frame_id":frame["id"],
                      "frame_sha256":frame["sha256"],"bbox":[0,0,160,120],
                      "crop_rgb_sha256":m.crop_digest(out,base,frame,[0,0,160,120]),
                      "claims_reviewed":True}]}
            put("native-review-b.json",native)
            put("review-b.json",review("B",bb,m.digest(native)))
            final=run("compare",sha)
            self.assertEqual(final["engine_selection_candidate"],"BLOCKED_VISUAL_QUALITY")
            artifacts=m.read_sidecar(out,key,sha,"compare")
            self.assertEqual(artifacts["response-b.json"],bb)
            self.assertEqual(b.parse_json(artifacts["quality.json"])["speech_delta"],0)
            self.assertEqual((out/base/"manifest.json").read_bytes(),original)
            self.assertEqual(c.verify(out,key),sealed)
            self.assertEqual(run("compare",sha),final)
            merged=run("architecture-merge",sha)
            merge=m.read_sidecar(out,key,sha,"architecture-merge")
            hybrid=b.parse_json(merge["hybrid-observations.json"])
            self.assertEqual(merged["hybrid_sha256"],m.digest(hybrid))
            self.assertEqual(merge["response-b.json"],bb)
            arch_review={"schema":"av_architecture_native_review_v1",
                         "architecture_contract_sha256":extension_sha,"gold_blind":True,
                         "reviewer_identity_sha256":"9"*64,
                         "candidates":{k:{"candidate_sha256":m.digest(v),
                                          "native_claims_reviewed":True,
                                          "semantic_review_pass":True,
                                          "critical_fabrication_count":0}
                                       for k,v in (("P",local),("B",m.parse("B",bb)),("H",hybrid))}}
            put("architecture-review.json",arch_review)
            comparison=run("architecture-compare",sha)
            self.assertEqual(comparison["engine_selection_candidate"],"BLOCKED_QUALITY")
            self.assertFalse(any(comparison["route_supplied_checks_pass"].values()))
            self.assertEqual(comparison["speech_delta"],0)
            self.assertEqual(set(comparison["common_scores"]),{"P","B","H"})
            self.assertEqual(run("architecture-compare",sha),comparison)
            self.assertFalse(comparison["actual_provenance_authenticated"])
            self.assertEqual(m.architecture_canonical_comparison(
                out,src,key,sha,a,review("A",a,"6"*64),bb,review("B",bb,m.digest(native)),native
                ),b.parse_json(m.read_sidecar(out,key,sha,"architecture-compare")["quality.json"]))
            with self.assertRaises(b.BatchError):
                m.architecture_canonical_comparison(
                    out,src,key,sha,b"changed",review("A",a,"6"*64),bb,review("B",bb,m.digest(native)),native)
            self.assertEqual((out/base/"manifest.json").read_bytes(),original)
            self.assertEqual(c.verify(out,key),sealed)
            self.assertEqual(fake.predict.call_count,1)
            # Reused A capture changed on disk: reject, never repair or replay.
            (out/m.pair_dir(key,sha,"review-a")/"response-a.json").write_bytes(b"changed")
            self.assertEqual(run("compare",sha,ok=False)["status"],"BLOCKED")
            self.assertEqual(run("architecture-compare",sha,ok=False)["status"],"BLOCKED")

            # Reuse this exact sealed local bundle. A separate personal
            # preparation is synthetic, but exercises the real history,
            # Pre-A, and CLI rather than mocking the readiness function.
            from contextlib import redirect_stdout
            from io import StringIO
            from ytresearch import production_controller as prod,transcript_workflow as w
            from ytresearch import av_cli,wp5_tui_launch as tui,wp5_release_acceptance as release
            production=root/"p";production.mkdir()
            plan=w.make_plan("8"*64,300000,300000,"efficiency",b.LENGTH_MODEL,1)
            pid=w.plan_id(plan);legacy=w.base_for(pid);win=plan["chunks"][0]
            folder=w.chunk_folder(legacy,win)
            historical=b"synthetic historical fixture bytes"
            media=b.digest(historical)
            b.write_once(production,legacy/"plan.json",b.json_bytes(plan))
            b.write_once(production,folder/"sample.mp4",historical)
            with patch.object(b,"check_media",return_value={"duration_seconds":300.0,"bytes":len(historical)}):
                bid=b.prepare(production,folder/"sample.mp4",models=[b.LENGTH_MODEL],trial=w.trial_for(pid,1))
            b.write_once(production,folder/"clip.json",b.json_bytes(
                {"plan_id":pid,"window":win,"media_sha256":media}))
            b.write_once(production,folder/"binding.json",b.json_bytes(
                {"plan_id":pid,"window":win,"batch_id":bid,"media_sha256":media}))
            with patch.object(b,"validate_live_proofs",return_value={}):
                policy=prod.configure(production,[pid],1,{b.LENGTH_MODEL:1},
                       "batch-"+"a"*24,"batch-"+"b"*24)["policy_sha256"]
            prod.close_approval(production,policy,actor="fixture",
                                reason="Synthetic unused approval closed",confirmed=True)
            history=prod.paired_history(production)
            before=prod.inspect(production)
            exe=root/("agy.exe" if os.name=="nt" else "agy")
            exe.write_bytes(b"not a real client; synthetic hash fixture")
            exe_sha=b.sha(exe)
            put("prepare.json",{**data["prepare.json"],"executable_sha256":exe_sha})
            put("history.json",history)
            put("config.json",{"schema":m.PERSONAL_CONFIG_SCHEMA,"source_sha256":source_sha,
                "executable_sha256":exe_sha,"history_sha256":m.digest(history),"owner":"fixture",
                "source_provenance_note":"synthetic test","cost_setting_note":"subscription only",
                "access_scope_note":"ordinary permissions","manual_submission":True,
                "sandbox":True,"permission_bypass":False,"no_extra_paid_usage":True})
            # New consolidated preparation derives the existing config and
            # current history, not a caller-authored substitute.
            owner={k:v for k,v in m.strict_json((inputs/"config.json").read_bytes()).items()
                   if k not in ("schema","source_sha256","executable_sha256","history_sha256")}
            owner["schema"]="wp5_personal_owner_notes_v1"
            put("owner.json",owner)
            prepare_argv=["extract-export",key,"--root",str(out),"--source-root",str(src),
                          "--paired-production-root",str(production),"--paired-evidence-root",
                          str(inputs),"--paired-phase","personal-prepare"]
            def prepare_cli(expected):
                stream=StringIO()
                with redirect_stdout(stream):
                    self.assertEqual(av_cli.main(prepare_argv),expected)
                return json.loads(stream.getvalue())
            # The original 1 fps fixture has no frame in [299500,300000).
            # Keep its failure path: architecture preparation can report a
            # blocker, but actual Pre-A must not create a proposal from it.
            personal_sha=run("prepare")["contract_sha256"]
            blocked=run("architecture-prepare",personal_sha)["input_preflight"]
            self.assertFalse(blocked["ready"],blocked)
            self.assertIn("MISSING_EVALUATION_FRAMES",blocked["blockers"])
            self.assertIn("w2",blocked["missing_frame_windows"])
            argv=["extract-export",key,"--root",str(out),"--source-root",str(src),
                  "--paired-production-root",str(production),"--paired-contract-sha256",personal_sha,
                  "--paired-phase","personal-pre-a"]
            real_which=shutil.which
            def which(name,*args,**kwargs):
                return str(exe) if name=="agy" else real_which(name,*args,**kwargs)
            def cli(expected):
                stream=StringIO()
                with redirect_stdout(stream):
                    self.assertEqual(av_cli.main(argv),expected)
                return json.loads(stream.getvalue())
            with patch.object(tui.shutil,"which",side_effect=which):
                with self.assertRaisesRegex(b.BatchError,"AGY_V2_PERSONAL_INPUT_PREFLIGHT"):
                    release.personal_manual_readiness(production,out,src,key,personal_sha)
                rejected=cli(1)
                self.assertEqual(rejected["failure_code"],"AGY_V2_PERSONAL_INPUT_PREFLIGHT")
                self.assertNotIn("proposal",rejected)
                self.assertFalse((production/prod.PAIRED_V2).exists())
                self.assertEqual(prepare_cli(1)["failure_code"],"AGY_V2_PERSONAL_INPUT_PREFLIGHT")

            # Positive structural path: same sealed video/index/OCR, a
            # distinct synthetic Gold partition with the brief interval
            # starting at an actual periodic sample. No real Gold is edited.
            brief_start=index["frames"][1]["time_ms"]
            self.assertEqual(brief_start,10000)
            personal_gold={**gold,"windows":[
                {**gold["windows"][0],"end_ms":brief_start},
                {**gold["windows"][1],"start_ms":brief_start,"end_ms":brief_start+500},
                {"id":"w3","start_ms":brief_start+500,"end_ms":300000,
                 "text":"Example","expected":{}}]}
            self.assertTrue(all(m.first_frame(index,row) is not None
                                for row in personal_gold["windows"]))
            personal_quality=q.evaluate(out,key,personal_gold)
            put("gold.json",personal_gold)
            put("gold-review.json",{**data["gold-review.json"],"gold_sha256":m.digest(personal_gold)})
            put("paddle-review.json",{**data["paddle-review.json"],
                "gold_sha256":m.digest(personal_gold),"quality_sha256":m.digest(personal_quality)})
            with patch.object(tui.shutil,"which",side_effect=which):
                # Bad notes and overlapping evidence roots must not create
                # sidecars. Caller-supplied history/config are ignored.
                put("owner.json",{**owner,"permission_bypass":True})
                self.assertEqual(prepare_cli(1)["failure_code"],"AGY_V2_PERSONAL_CONFIG_BINDING")
                put("owner.json",owner)
                arg_pos=prepare_argv.index("--paired-evidence-root")+1
                prepare_argv[arg_pos]=str(src)
                self.assertEqual(prepare_cli(1)["failure_code"],"AGY_V2_PERSONAL_PREPARE_ROOT_SEPARATION")
                prepare_argv[arg_pos]=str(inputs)
                old_history=(inputs/"history.json").read_bytes()
                old_config=(inputs/"config.json").read_bytes()
                put("history.json",{"not":"current history"})
                put("config.json",{"not":"canonical config"})
                combined=prepare_cli(0)
                self.assertTrue(combined["proposal_is_not_consent"])
                self.assertFalse(combined["production_records_written"])
                self.assertFalse(combined["live_execution_authorized"])
                self.assertEqual(combined["authorized_reservations"],0)
                self.assertEqual(combined["pre_a_observations"]["status"],"BLOCKED_NOT_ACTUAL_READY")
                self.assertEqual(combined["preparation_sidecars"],["prepare","architecture-prepare"])
                self.assertEqual(combined["history_sha256"],m.digest(history))
                (inputs/"history.json").write_bytes(old_history)
                (inputs/"config.json").write_bytes(old_config)
            valid_sha=run("prepare")["contract_sha256"]
            self.assertEqual(combined["contract_sha256"],valid_sha)
            self.assertNotEqual(valid_sha,personal_sha)
            personal_sha=valid_sha
            valid=run("architecture-prepare",personal_sha)["input_preflight"]
            self.assertTrue(valid["ready"],valid)
            argv[argv.index("--paired-contract-sha256")+1]=personal_sha
            with patch.object(tui.shutil,"which",side_effect=which):
                ready=release.personal_manual_readiness(production,out,src,key,personal_sha)
                report=cli(0);obs=report["pre_a_observations"]
                self.assertEqual(report["proposal"]["readiness_sha256"],m.digest(ready))
                self.assertTrue(report["local_bytes_verified"])
                self.assertTrue(report["historical_raw_media_exclusion_verified"])
                self.assertEqual(obs["status"],"BLOCKED_NOT_ACTUAL_READY")
                self.assertEqual(obs["executable_sha256"],exe_sha)
                self.assertEqual(obs["source_sha256"],source_sha)
                self.assertEqual(obs["gold_sha256"],m.digest(personal_gold))
                self.assertEqual(obs["duration_ms"],300000)
                self.assertFalse(obs["local_quality_pass_required"])
                self.assertFalse(obs["supplied_paddle_semantic_review_pass"])
                self.assertIn("PADDLE_SEMANTIC_REVIEW_NOT_ACCEPTED",obs["blockers"])
                self.assertIn("EXACT_REMOTE_CI_AND_SCOPE_REVIEW_REQUIRED",obs["blockers"])
                self.assertFalse(obs["code_checkout"]["remote_ci_verified"])
                self.assertFalse(obs["supported_client_boundary_verified"])
                self.assertFalse(obs["actual_settlement_verified"])
                self.assertFalse(report["live_execution_authorized"])
                self.assertEqual(report["authorized_reservations"],0)
                self.assertEqual(report["model_requests"],0)
                self.assertNotIn("--dangerously-skip-permissions",obs["requested_arguments"])
                # V7 preparation reuses this verified local bundle and old
                # sidecars. It never writes production records or starts AGY.
                legacy_files=m.read_sidecar(out,key,personal_sha,"prepare")
                legacy_arch=m.read_sidecar(out,key,personal_sha,"architecture-prepare")
                old_prepare=(inputs/"prepare.json").read_bytes()
                v7_input={**m.strict_json(old_prepare),"code_head":"b"*40,"ci_run_id":2}
                put("prepare.json",v7_input)
                v7_args=[*prepare_argv[:-1],"personal-v7-prepare",
                         "--paired-contract-sha256",personal_sha]
                def v7_cli(expected):
                    stream=StringIO()
                    with redirect_stdout(stream):
                        self.assertEqual(av_cli.main(v7_args),expected)
                    return json.loads(stream.getvalue())
                with patch.object(release,"personal_pre_a_checkout",
                                  return_value={"status":"MISMATCH","observed_head":"a"*40,
                                                "tracked_clean":True,"remote_ci_verified":False}):
                    self.assertEqual(v7_cli(1)["failure_code"],"AGY_V2_V7_EXACT_LOCAL_CHECKOUT_REQUIRED")
                with patch.object(release,"personal_pre_a_checkout",
                                  return_value={"status":"MATCH","observed_head":"b"*40,
                                                "tracked_clean":True,"remote_ci_verified":False}):
                    v7=v7_cli(0)
                    self.assertEqual(v7["status"],"PERSONAL_V7_PROMPTS_PREPARED_NOT_AUTHORIZED")
                    self.assertEqual(v7["legacy_contract_sha256"],personal_sha)
                    self.assertFalse(v7["remote_ci_verified"])
                    self.assertFalse(v7["production_records_written"])
                    self.assertFalse(v7["live_execution_authorized"])
                    self.assertEqual(v7["authorized_reservations"],0)
                    self.assertEqual(v7["model_requests"],0)
                    v7_files=m.read_sidecar(out,key,v7["contract_sha256"],m.V7_PREP_PHASE)
                    self.assertEqual(v7_files["prompt-a.txt"],m.v7_prompt_bytes()["A"])
                    self.assertEqual(v7_files["prompt-b.txt"],m.v7_prompt_bytes()["B"])
                    self.assertEqual(v7_cli(0),v7)
                (inputs/"prepare.json").write_bytes(old_prepare)
                self.assertEqual(m.read_sidecar(out,key,personal_sha,"prepare"),legacy_files)
                self.assertEqual(m.read_sidecar(out,key,personal_sha,"architecture-prepare"),legacy_arch)
                self.assertFalse((production/prod.PAIRED_V2).exists())
                exe.write_bytes(b"changed executable")
                self.assertEqual(cli(1)["failure_code"],"WP5_TUI_EXECUTABLE_CHANGED")
                self.assertEqual(prepare_cli(1)["failure_code"],"WP5_TUI_EXECUTABLE_CHANGED")
            # Close the remaining offline connection from the existing
            # personal reducer into the actual native-bundle comparison.
            # All 14 records below exist ONLY in memory, not the real
            # shared journal; no actual stage, consent or receipt.
            from ytresearch import wp5_authorization as auth
            contract,_,_,ext,local_personal=m.load_architecture_preparation(out,src,key,personal_sha)
            raw_a,raw_b=b.json_bytes(capture("A")),b.json_bytes(capture("B"))
            obj=m.parse("B",raw_b)
            native_personal={"contract_sha256":personal_sha,"response_sha256":b.digest(raw_b),
                "windows":[]}
            for g in personal_gold["windows"]:
                f=m.first_frame(index,g)
                pos=next(i for i,r in enumerate(obj["visual_events"])
                         if r["start_ms"]<=f["time_ms"]<r["end_ms"])
                box=[0,0,f["width"],f["height"]]
                native_personal["windows"].append({"window_id":g["id"],"event_index":pos,
                    "frame_id":f["id"],"frame_sha256":f["sha256"],"bbox":box,
                    "crop_rgb_sha256":m.crop_digest(out,base,f,box),"claims_reviewed":True})
            records=[]
            def state():
                return prod.personal_manual_reduce(contract,personal_sha,ready,personal_gold,index,records)
            def add(slot,action,evidence):
                rec,_=prod.personal_manual_transition(contract,personal_sha,ready,personal_gold,index,
                    records,slot,action,evidence,state()["tip_sha256"])
                records.append(rec)
                return m.digest(rec)
            for slot,raw,operator in (("A",raw_a,{"synthetic_fixture":"A"}),
                                       ("B",raw_b,native_personal)):
                previous=state()
                proposal=auth._personal_manual_proposal(contract,personal_sha,ready,slot,
                    previous["tip_sha256"],None if slot=="A" else previous["links"]["A"]["REVIEW"])
                approval=add(slot,"APPROVE",{"proposal":proposal,"consent":{
                    "proposal_sha256":m.digest(proposal),"actor":"fixture",
                    "reason":"Synthetic comparison rehearsal only","confirmation":"APPROVE ONE "+slot}})
                attempt=("a" if slot=="A" else "b")*64
                reserved=add(slot,"RESERVE",{"approval_sha256":approval,"attempt_sha256":attempt})
                media=[{"name":"fixture.mp4"}]
                observation={"schema":"wp5_personal_manual_stage_v1",
                    "session_sha256":("2" if slot=="A" else "3")*64,
                    "prompt_sha256":b.digest(m.PROMPTS[slot].encode("utf-8")),
                    "attachment_sha256":source_sha,"executable_sha256":exe_sha,
                    "observed_model":m.MODEL,"observed_effort":m.EFFORT,
                    "media_envelope_sha256":m.digest(media),"access_scope_review_pass":True,
                    "cost_review_pass":True,"no_substitution":True}
                # Trace envelopes are JSONL, unlike the pretty-printed
                # canonical JSON used for journal and response bytes.
                trace=b"\n".join(json.dumps(r,ensure_ascii=False,separators=(",",":")).encode("utf-8")
                                  for r in (
                    {"type":"USER_INPUT","source":"USER_EXPLICIT","status":"DONE",
                     "content":m.PROMPTS[slot],"media":media},
                    {"type":"PLANNER_RESPONSE","source":"MODEL","status":"DONE",
                     "content":raw.decode("utf-8")}))
                self.assertEqual(len(trace.splitlines()),2)
                self.assertEqual(json.loads(trace.splitlines()[1])["content"].encode("utf-8"),raw)
                # The old pretty-printed envelopes must remain rejected.
                pretty=b"\n".join(b.json_bytes(json.loads(row)).strip()
                                   for row in trace.splitlines())
                with self.assertRaisesRegex(b.BatchError,"PRODUCTION_TRACE_TURN_COUNT"):
                    tui.personal_capture_payload(contract,personal_sha,slot,observation,"f"*64,
                                                 pretty,pretty)
                staged=add(slot,"STAGE",{"reservation_sha256":reserved,"attempt_sha256":attempt,
                    "observation":observation})
                intent=add(slot,"INTENT",{"stage_sha256":staged,"attempt_sha256":attempt,
                    "session_sha256":observation["session_sha256"],"manual_confirmation":"SUBMIT ONE "+slot})
                captured=add(slot,"CAPTURE",{"capture":tui.personal_capture_payload(
                    contract,personal_sha,slot,observation,intent,trace,trace)})
                receipt=state()["links"][slot]["receipt"]
                settled=add(slot,"SETTLE",{"capture_sha256":captured,"receipt_sha256":receipt,
                    "inactive_confirmed":True})
                supplied=review(slot,raw,m.digest(operator))
                supplied.pop("containment_review_pass")
                supplied.update(schema=m.PERSONAL_REVIEW_SCHEMA,contract_sha256=personal_sha,
                                receipt_sha256=receipt,access_scope_review_pass=True)
                add(slot,"REVIEW",{"settlement_sha256":settled,"review":supplied,
                                   "operator_review":operator})
            self.assertEqual(state()["states"],{"A":"REVIEW_PASS","B":"REVIEW_PASS"})
            self.assertEqual(state()["consumed_slots"],2)
            hybrid_personal=m.architecture_merge(local_personal,obj)
            architecture_review={"schema":"av_architecture_native_review_v1",
                "architecture_contract_sha256":m.digest(ext),"gold_blind":True,
                "reviewer_identity_sha256":"9"*64,
                "candidates":{k:{"candidate_sha256":m.digest(v),"native_claims_reviewed":True,
                    "semantic_review_pass":True,"critical_fabrication_count":0}
                    for k,v in (("P",local_personal),("B",obj),("H",hybrid_personal))}}
            compared=release.personal_manual_comparison_rehearsal(
                out,src,key,personal_sha,ready,records,architecture_review)
            self.assertEqual(set(compared["common_scores"]),{"P","B","H"})
            self.assertEqual(compared["speech_delta"],0)
            self.assertEqual(compared["engine_selection_candidate"],"BLOCKED_QUALITY")
            self.assertTrue(compared["structural_rehearsal_only"])
            self.assertFalse(compared["actual_settlement_verified"])
            self.assertFalse(compared["live_execution_authorized"])
            self.assertEqual(compared["model_requests"],0)
            self.assertEqual(compared["rehearsal_journal_tip_sha256"],state()["tip_sha256"])
            with self.assertRaisesRegex(b.BatchError,"PERSONAL_PAIR_NOT_REVIEWED"):
                release.personal_manual_comparison_rehearsal(
                    out,src,key,personal_sha,ready,records[:-1],architecture_review)
            with self.assertRaisesRegex(b.BatchError,"ARCH_REVIEW_SCOPE"):
                release.personal_manual_comparison_rehearsal(
                    out,src,key,personal_sha,ready,records,
                    {**architecture_review,"gold_blind":False})
            self.assertEqual(prod.inspect(production),before)
            self.assertFalse((production/prod.PAIRED_V2).exists())
            self.assertEqual((out/base/"manifest.json").read_bytes(),original)
            self.assertEqual(fake.predict.call_count,1)

    def test_personal_pre_a_checkout_unavailable_is_not_ci_proof(self):
        from ytresearch import wp5_release_acceptance as release
        with patch("subprocess.run",side_effect=FileNotFoundError):
            report=release.personal_pre_a_checkout("a"*40)
        self.assertEqual(report["status"],"UNAVAILABLE")
        self.assertIsNone(report["observed_head"])
        self.assertIsNone(report["tracked_clean"])
        self.assertFalse(report["remote_ci_verified"])

    def test_selected_and_legacy_ocr_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch.object(s,"recheck"),patch.object(sp,"check_prepared"):
                with self.assertRaisesRegex(b.BatchError,"SINGLE_VISUAL_ENGINE"):
                    c.prepare(root,root,{"duration_ms":1000},ocr=True,paddle_root=root)


if __name__=="__main__":
    unittest.main()
