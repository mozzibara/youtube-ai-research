"""User-facing offline extraction CLI; no implicit network or model dispatch."""
from __future__ import annotations

import argparse
import json
import os
from contextlib import contextmanager
from pathlib import Path

from . import research_batch as b, av_source as s, av_acquire as a
from . import av_checkpoint as c, av_bundle as f, transcript_workflow as w
from . import av_specialist as sp


@contextmanager
def web_prepare_stage(code):
    try:
        yield
    except a.YouTubeInputError:
        raise
    except Exception as exc:
        if os.environ.get("YTR_WEB_PREPARATION")!="1":
            raise
        if code=="SOURCE_DOWNLOAD_FAILED" and str(exc) in (
                "AV_DOWNLOAD_ID","AV_DOWNLOAD_DURATION","AV_DOWNLOAD_STREAM_OR_RESOLUTION",
                "AV_DOWNLOAD_TIMELINE_MISMATCH","AV_SOURCE_SIZE","AV_SOURCE_RESOLUTION_LIMIT",
                "AV_STREAM_SELECTION_REQUIRED","AV_DOWNLOAD_UNEXPECTED_ARTIFACTS"):
            code="SOURCE_VERIFY_FAILED"
        raise a.YouTubeInputError(code) from None


def start(args):
    root,source=b.safe_root(args.root),b.safe_root(args.source_root)
    s.need(args.paddle_profile is None or args.paddle_root is not None,"AV_PADDLE_PROFILE_REQUIRES_ENGINE")
    s.need(not (args.paddle_root and args.ocr),"AV_SINGLE_VISUAL_ENGINE_REQUIRED")
    s.need(not (args.paddle_root and args.run_local and args.confirm_download),"AV_SEPARATE_NETWORK_AND_LOCAL_RUN")
    refs=(args.speech_plan,args.speech_bundle,args.speech_manifest)
    s.need(all(x is None for x in refs) or all(x is not None for x in refs),
           "AV_SPEECH_INPUT_SCOPE")
    s.need(not args.confirm_download or (args.acquisition_key and not any(refs)),
           "AV_DOWNLOAD_CONSENT_SCOPE")
    if args.local_media:
        s.need(args.url is None and not args.acquisition_key and not args.confirm_download,
               "AV_INPUT_SCOPE")
        doc=s.resolve(source,local_media=args.local_media)
    else:
        vid=s.video_id(args.url)
        cache=b.safe_path(source,Path("data/videos")/vid/"media_cache.json")
        if args.acquisition_key:
            _,_,contract=a.load(source,args.acquisition_key)
            s.need(contract["video_id"]==vid,"AV_ACQUISITION_VIDEO_MISMATCH")
            if args.confirm_download:
                with web_prepare_stage("SOURCE_DOWNLOAD_FAILED"):
                    a.acquire(source,args.acquisition_key,confirmed=True)
            with web_prepare_stage("SOURCE_VERIFY_FAILED"):
                doc=a.resolve(source,args.acquisition_key,video=vid)
        elif cache.exists():
            s.need(not args.confirm_download,"AV_UNEXPECTED_DOWNLOAD_CONSENT")
            doc=s.resolve(source,video=vid)
        else:
            s.need(not args.confirm_download,"AV_EXACT_ACQUISITION_KEY_REQUIRED")
            # Default URL runs may reuse the exact sealed historical acquisition.
            # An explicit --max-height selects a new policy identity instead.
            height = args.max_height if args.max_height is not None else s.NEW_YOUTUBE_MAX_HEIGHT
            s.integer(height,1,s.NEW_YOUTUBE_MAX_HEIGHT,"AV_NEW_DOWNLOAD_HEIGHT_LIMIT")
            s.integer(args.min_height,1,height,"AV_MIN_HEIGHT")
            existing = (a.existing_default_receipt_key(source,vid,max_bytes=args.max_bytes,
                         min_height=args.min_height) if args.max_height is None else None)
            if existing is not None:
                doc=a.resolve(source,existing,video=vid)
            else:
                plan=a.plan(source,vid,max_height=height,min_height=args.min_height,
                            max_bytes=args.max_bytes)
                return {**plan,"next_action":"EXPLICIT_ACQUISITION_KEY_AND_DOWNLOAD_CONSENT",
                        "release":"HOLD"}
    if getattr(args,"agy_manual",False):
        s.need(not any(refs) and not args.ocr and not args.paddle_root and
               not args.run_local,"AV_MANUAL_ENGINE_SCOPE")
        from . import av_product
        with web_prepare_stage("CHUNK_PREPARE_FAILED"):
            return av_product.manual_prepare(root,source,doc)
    speech=None
    if args.speech_plan:
        speech=f.archived_speech(root,source,doc,*refs)
    key=c.prepare(root,source,doc,ocr=args.ocr,language=args.language,speech=speech,
                  sample_ms=args.sample_ms,max_frames=args.max_frames,
                  max_evidence_bytes=args.max_evidence_bytes,scan_timeout=args.scan_timeout,paddle_root=args.paddle_root,
                  paddle_profile=args.paddle_profile or sp.PADDLE_LEGACY_PROFILE)
    job=c.load(root,key)[2]
    policy=job["policy"]
    preview={"job_id":key,"duration_ms":doc["duration_ms"],
             "visual_sampling_policy":policy,
             "visual_network_policy":job["specialist"]["network_policy"] if args.paddle_root else None,
             "coverage_status":"PLANNED_NOT_MEASURED",
             "resolution":[doc["visual"]["metadata"]["width"],doc["visual"]["metadata"]["height"]],
             "speech_status":"ARCHIVED" if speech else doc["audio_status"],
             "visual_engine":"PP_STRUCTURE_V3_LOCAL" if args.paddle_root else "TESSERACT_LEGACY" if args.ocr else "NONE",
             "unapproved_primary_speech_slots":0 if speech or doc["audio_status"]=="NO_AUDIO_STREAM"
                      else len(w.windows(doc["duration_ms"],"efficiency")),
             "model_requests":0,"live_execution_authorized":False,"release":"HOLD"}
    if args.paddle_root:
        preview["visual_inference_profile"]=sp.paddle_profile(job["specialist"])
    if not args.run_local:
        return {**preview,"status":"LOCAL_PLAN_PREPARED","next_action":"EXTRACT_RESUME"}
    try:
        return {**preview,**c.execute(root,source,key,paddle_root=args.paddle_root)}
    except (Exception,KeyboardInterrupt) as exc:
        return {**preview,"status":"LOCAL_STOPPED_OR_BLOCKED","failure_code":b.public_error_code(exc)}


def add_parsers(sub):
    start=sub.add_parser("extract-video",help="Plan or run local audiovisual extraction")
    start.add_argument("url",nargs="?")
    start.add_argument("--local-media")
    start.add_argument("--agy-manual",action="store_true",help="Prepare clips for direct manual AGY use; no dispatch")
    start.add_argument("--root",required=True)
    start.add_argument("--source-root",required=True)
    start.add_argument("--acquisition-key")
    start.add_argument("--confirm-download",action="store_true")
    start.add_argument("--run-local",action="store_true")
    start.add_argument("--ocr",action="store_true",help="Legacy explicit Tesseract only; not a fallback")
    start.add_argument("--paddle-root",help="Exact prepared local R01 environment; connected local models by default; optional explicit YTR_PADDLE_NETWORK_POLICY")
    start.add_argument("--paddle-profile",choices=sp.PADDLE_PROFILES,
                       help="Explicit new-job inference profile; omitted preserves legacy. Resume uses sealed job profile.")
    start.add_argument("--language",default="eng")
    start.add_argument("--sample-ms",type=int,default=1000)
    start.add_argument("--max-frames",type=int,default=3000)
    start.add_argument("--max-evidence-bytes",type=int,default=512*1024**2)
    start.add_argument("--scan-timeout",type=int,default=3600)
    start.add_argument("--max-height",type=int,default=None,
                       help="New YouTube acquisition height cap (default 1080, maximum 1080); omitted permits sealed historical reuse")
    start.add_argument("--min-height",type=int,default=1)
    start.add_argument("--max-bytes",type=int,default=s.MAX_BYTES)
    for flag in ("speech-plan","speech-bundle","speech-manifest"):
        start.add_argument("--"+flag)
    for name in ("extract-status","extract-pause","extract-resume","extract-export"):
        cmd=sub.add_parser(name)
        cmd.add_argument("job_id")
        cmd.add_argument("--root",required=True)
        if name=="extract-resume":
            cmd.add_argument("--source-root",required=True)
            cmd.add_argument("--paddle-root")
            cmd.add_argument("--agy-auto",action="store_true",help="Explicit native ACP audiovisual execution")
            cmd.add_argument("--chunk-index",type=int,help="Select one missing clip")
            cmd.add_argument("--max-chunks",type=int,default=1,help="Explicit maximum pending clips; default one")
        if name=="extract-export":
            cmd.add_argument("--paddle-root",help="Explicit manual-product local OCR supplement; uses original source root")
            cmd.add_argument("--local-visual-root",help="Optional completed local OCR bundle root for same-video additions")
            cmd.add_argument("--local-visual-job",help="Existing local OCR job ID (completed bundle or explicit gap scan)")
            cmd.add_argument("--gap-ocr",action="store_true",help="Only missing visual intervals in returned partial responses; requires existing local scan")
            cmd.add_argument("--gap-ocr-cached-only",action="store_true",help="With --gap-ocr, use saved observations only; no Paddle root, new inference or frame extraction")
            asr=cmd.add_mutually_exclusive_group()
            asr.add_argument("--local-asr-model-dir",help="Explicit one-shot local ASR with pinned prepared model directory; no AGY")
            asr.add_argument("--local-asr-evidence",help="Exact SHA-256 of sealed local ASR evidence; no inference")
            cmd.add_argument("--paired-phase",choices=("prepare","review-a","compare","history","readiness","production-compare",
                                                       "architecture-prepare","architecture-merge","architecture-compare","architecture-readiness",
                                                       "personal-prepare","personal-pre-a","personal-status","personal-v7-prepare"),
                             help="Explicit offline AGY pair evidence export; never dispatches")
            cmd.add_argument("--paired-evidence-root",help="Separate private supplied evidence root")
            cmd.add_argument("--paired-production-root",help="Existing production root for offline history/readiness only")
            cmd.add_argument("--source-root",help="Original source root for paired verification")
            cmd.add_argument("--paired-contract-sha256",help="Exact prepared contract for review")



COMMANDS={"extract-video","extract-status","extract-pause","extract-resume","extract-export"}


def _manual_job(args):
    from . import av_product
    return av_product.manual_exists(args.root,args.job_id)


def dispatch(args):
    try:
        if args.command=="extract-video":
            result=start(args)
        elif args.command in ("extract-status","extract-pause","extract-resume","extract-export") and _manual_job(args):
            from . import av_product as manual
            if args.command=="extract-status":result=manual.manual_status(args.root,args.job_id)
            elif args.command=="extract-pause":result=manual.manual_pause(args.root,args.job_id)
            elif args.command=="extract-resume":
                if getattr(args,"agy_auto",False):
                    s.need(not args.paddle_root,"AV_ACP_OCR_SEPARATE")
                    result=manual.manual_auto(args.root,args.job_id,chunk_index=args.chunk_index,
                                              max_chunks=args.max_chunks)
                else:
                    s.need(getattr(args,"chunk_index",None) is None and
                           getattr(args,"max_chunks",1)==1,"AV_ACP_OPTION_SCOPE")
                    result=manual.manual_pause(args.root,args.job_id,False)
            else:
                s.need(not any((args.paired_phase,args.paired_evidence_root,args.paired_production_root,
                                args.paired_contract_sha256)),"AV_MANUAL_EXPORT_SCOPE")
                result=manual.manual_export(args.root,args.job_id,
                    local_visual_root=getattr(args,"local_visual_root",None),
                    local_visual_job=getattr(args,"local_visual_job",None),
                    source_root=args.source_root,paddle_root=getattr(args,"paddle_root",None),
                    gap_ocr=getattr(args,"gap_ocr",False),
                    gap_ocr_cached_only=getattr(args,"gap_ocr_cached_only",False),
                    **({"local_asr_model_dir":args.local_asr_model_dir}
                       if getattr(args,"local_asr_model_dir",None) is not None else {}),
                    **({"local_asr_evidence":args.local_asr_evidence}
                       if getattr(args,"local_asr_evidence",None) is not None else {}))
        elif args.command=="extract-status":
            result=c.progress(args.root,args.job_id)
        elif args.command=="extract-pause":
            result=c.pause(args.root,args.job_id)
        elif args.command=="extract-resume":
            s.need(not getattr(args,"agy_auto",False) and getattr(args,"chunk_index",None) is None
                   and getattr(args,"max_chunks",1)==1,"AV_ACP_MANUAL_JOB_REQUIRED")
            result=c.execute(args.root,args.source_root,args.job_id,resume=True,paddle_root=args.paddle_root)
        else:
            s.need(not any((getattr(args,"local_visual_root",None),
                            getattr(args,"local_visual_job",None),
                            getattr(args,"paddle_root",None),getattr(args,"gap_ocr",False),
                            getattr(args,"gap_ocr_cached_only",False),
                            getattr(args,"local_asr_model_dir",None),
                            getattr(args,"local_asr_evidence",None))),"AV_MANUAL_SUPPLEMENT_SCOPE")
            if args.paired_phase=="personal-v7-prepare":
                s.need(args.paired_production_root and args.paired_evidence_root and
                       args.source_root and args.paired_contract_sha256,
                       "AV_PERSONAL_V7_PREPARE_SCOPE")
                from . import wp5_release_acceptance as release
                result=release.personal_v7_prompt_prepare(args.paired_production_root,args.root,
                            args.source_root,args.paired_evidence_root,args.job_id,
                            args.paired_contract_sha256)
                print(json.dumps(result,ensure_ascii=True,sort_keys=True))
                return 0
            if args.paired_phase=="personal-prepare":
                s.need(args.paired_production_root and args.paired_evidence_root and
                       args.source_root and not args.paired_contract_sha256,
                       "AV_PERSONAL_PREPARE_SCOPE")
                from . import wp5_release_acceptance as release
                result=release.personal_manual_prepare(args.paired_production_root,args.root,
                            args.source_root,args.paired_evidence_root,args.job_id)
                print(json.dumps(result,ensure_ascii=True,sort_keys=True))
                return 0
            if args.paired_phase in ("history","readiness","production-compare","architecture-readiness",
                                     "personal-pre-a","personal-status"):
                s.need(args.paired_production_root and not args.paired_evidence_root,
                       "AV_PAIRED_HISTORY_SCOPE")
                from . import production_controller as prod, wp5_release_acceptance as release
                if args.paired_phase=="history":
                    s.need(not args.source_root and not args.paired_contract_sha256,
                           "AV_PAIRED_HISTORY_SCOPE")
                    c.verify(args.root,args.job_id)
                    result={"status":"PAIRED_HISTORY_READ_ONLY",
                            "history":prod.paired_history(args.paired_production_root),
                            "model_requests":0,"authorized_submissions":0,
                            "live_execution_authorized":False,"release":"HOLD"}
                else:
                    s.need(args.source_root and args.paired_contract_sha256,
                           "AV_PAIRED_READINESS_SCOPE")
                    fn=(release.paired_production_compare if args.paired_phase=="production-compare"
                        else release.architecture_readiness if args.paired_phase=="architecture-readiness"
                        else release.personal_manual_pre_a if args.paired_phase=="personal-pre-a"
                        else release.personal_manual_status if args.paired_phase=="personal-status"
                        else release.paired_readiness)
                    result=fn(args.paired_production_root,args.root,
                              args.source_root,args.job_id,args.paired_contract_sha256)
                print(json.dumps(result,ensure_ascii=True,sort_keys=True))
                return 0
            s.need(not args.paired_production_root,"AV_PAIRED_HISTORY_SCOPE")
            if any((args.paired_phase,args.paired_evidence_root,args.source_root,args.paired_contract_sha256)):
                s.need(args.paired_phase and args.paired_evidence_root and args.source_root,
                       "AV_PAIRED_EXPORT_SCOPE")
                from . import av_speech
                result=av_speech.product_export(args.root,args.source_root,
                            args.paired_evidence_root,args.job_id,args.paired_phase,
                            args.paired_contract_sha256)
                print(json.dumps(result,ensure_ascii=True,sort_keys=True))
                return 1 if result["status"]=="STOP_A_FAILED" else 0
            c.verify(args.root,args.job_id)
            result={"status":"REVIEW_REQUIRED_EXPORT_VERIFIED","job_id":args.job_id,
                    "report_relative_path":(Path("av-jobs")/args.job_id/"report.md").as_posix(),
                    "model_requests":0,"release":"HOLD"}
    except (Exception,KeyboardInterrupt) as exc:
        result={"status":"BLOCKED","failure_code":(str(exc) if isinstance(exc,a.YouTubeInputError)
                and str(exc) in a.AUTH_ERRORS else b.public_error_code(exc)),
                "model_requests":"UNKNOWN" if getattr(args,"agy_auto",False) else 0,
                "provider_usage":"UNKNOWN","live_execution_authorized":False,"release":"HOLD"}
    print(json.dumps(result,ensure_ascii=True,sort_keys=True))
    return 1 if result["status"] in ("BLOCKED","LOCAL_STOPPED_OR_BLOCKED") else 0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    add_parsers(parser.add_subparsers(dest="command",required=True))
    return dispatch(parser.parse_args(argv))


if __name__=="__main__":
    raise SystemExit(main())
