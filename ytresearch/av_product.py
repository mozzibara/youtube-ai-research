"""Offline product slice: cached URL/local MP4 to review-required evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import av_source as s, av_visual as v, av_extract as e, av_bundle as f
from . import research_batch as b, av_acquire as a


def run(root, source_root, *, local_media=None, video=None, ocr=False, language="eng",
        sample_ms=1000, speech_plan=None, speech_bundle=None, speech_manifest=None,
        acquisition_key=None, max_frames=3000, max_decoded=v.MAX_DECODED,
        max_evidence_bytes=512*1024**2, scan_timeout=3600):
    root, source_root = b.safe_root(root), b.safe_root(source_root)
    s.need(type(ocr) is bool,"AV_OCR_CONSENT")
    s.need(all(x is None for x in (speech_plan,speech_bundle,speech_manifest)) or
           all(x is not None for x in (speech_plan,speech_bundle,speech_manifest)),
           "AV_SPEECH_INPUT_SCOPE")
    if acquisition_key is not None:
        s.need(video is not None and local_media is None,"AV_ACQUISITION_INPUT_SCOPE")
        doc = a.resolve(source_root,acquisition_key,video=video)
    else:
        doc = s.resolve(source_root,local_media=local_media,video=video)
    policy = v.policy_for(doc["duration_ms"],sample_ms,max_frames,max_decoded,max_evidence_bytes,scan_timeout)
    speech = None
    if speech_plan is not None:
        speech = f.archived_speech(root,source_root,doc,speech_plan,speech_bundle,speech_manifest)
    contract = {"schema":"av_job_v2","source":doc,"ocr":ocr,"language":language if ocr else None,
                "scan_policy":policy,"speech_plan":speech_plan,"speech_bundle":speech_bundle,
                "speech_manifest":str(speech_manifest) if speech_manifest else None}
    key = b.digest(b.json_bytes(contract))
    base = Path("av")/key
    # Avoid a long nested path failure halfway through a Windows export.
    s.need(len(str(b.safe_path(root,base/"visual-candidates.json")))+40 < 250,
           "AV_OUTPUT_ROOT_TOO_LONG")
    b.write_once(root,base/"job.json",b.json_bytes(contract))
    if b.safe_path(root,base/"manifest.json").exists():
        f.verify(root,base)
        s.recheck(source_root,doc)
        return {"status":"REVIEW_REQUIRED_REUSED","job_id":key,"model_requests":0,
                "live_execution_authorized":False,"release":"HOLD"}
    # Cooperative exclusive ownership. A stopped/unsealed job is preserved,
    # not silently rerun, even if no model has been involved.
    intent = b.safe_path(root,base/"intent")
    with intent.open("xb") as handle:
        handle.write(b"LOCAL_ONLY\n")
        handle.flush()
        b.os.fsync(handle.fileno())
    index = v.scan(root,source_root,doc,base,sample_ms=sample_ms,max_frames=max_frames,
                   max_decoded=max_decoded,max_bytes=max_evidence_bytes,timeout_seconds=scan_timeout)
    visual = e.extract(root,base,index,ocr=ocr,language=language)
    s.recheck(source_root,doc)
    f.build(root,base,doc,index,visual,speech=speech)
    return {"status":"REVIEW_REQUIRED_LOCAL_BUNDLE","job_id":key,"model_requests":0,
            "live_execution_authorized":False,"release":"HOLD"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    plan = sub.add_parser("acquisition-plan")
    plan.add_argument("video")
    plan.add_argument("--root")
    plan.add_argument("--max-bytes",type=int,default=s.MAX_BYTES)
    plan.add_argument("--max-height",type=int,default=2160)
    plan.add_argument("--min-height",type=int,default=1)
    plan.add_argument("--timeout-seconds",type=int,default=3600)
    acquire = sub.add_parser("acquire")
    acquire.add_argument("--root",required=True)
    acquire.add_argument("--key",required=True)
    acquire.add_argument("--confirm-download",action="store_true")
    local = sub.add_parser("run")
    local.add_argument("--root",required=True)
    local.add_argument("--source-root",required=True)
    src = local.add_mutually_exclusive_group(required=True)
    src.add_argument("--video")
    src.add_argument("--local-media")
    local.add_argument("--ocr",action="store_true")
    local.add_argument("--language",default="eng")
    local.add_argument("--sample-ms",type=int,default=1000)
    local.add_argument("--acquisition-key")
    local.add_argument("--max-frames",type=int,default=3000)
    local.add_argument("--max-decoded",type=int,default=v.MAX_DECODED)
    local.add_argument("--max-evidence-bytes",type=int,default=512*1024**2)
    local.add_argument("--scan-timeout",type=int,default=3600)
    local.add_argument("--speech-plan")
    local.add_argument("--speech-bundle")
    local.add_argument("--speech-manifest")
    args = vars(parser.parse_args(argv))
    command = args.pop("command")
    try:
        if command == "acquisition-plan":
            root = args.pop("root")
            if root is None:
                minimum = args.pop("min_height")
                s.need(minimum==1,"AV_PERSISTED_PLAN_REQUIRED_FOR_MIN_HEIGHT")
                result = s.acquisition_plan(**args)
            else:
                result = a.plan(root,**args)
        elif command == "acquire":
            result = a.acquire(args["root"],args["key"],confirmed=args["confirm_download"])
        else:
            result = run(**args)
    except Exception as exc:
        print(json.dumps({"status":"BLOCKED","failure_code":b.public_error_code(exc),
                          "model_requests":0,"live_execution_authorized":False,"release":"HOLD"}))
        return 1
    print(json.dumps(result,ensure_ascii=True,sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
