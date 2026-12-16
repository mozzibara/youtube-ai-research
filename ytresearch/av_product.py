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



# V8 personal local manual product. This never launches or submits to AGY.
# A user's saved response is an operator-supplied observation, not a legacy
# capture, approval, provider receipt or settlement.
MANUAL_SCHEMA = "av_manual_product_v1"
MANUAL_MEDIA_LIMIT = 50 * 1024**2
MANUAL_MEDIA_POLICY = "AGY_50MIB_CAPPED_CRF_V1"


def manual_base(key):
    from . import av_speech as m
    s.need(m.sha(key),"AV_MANUAL_JOB_ID")
    return Path("av-manual")/key


def manual_exists(root,key):
    # Do not inspect legacy roots before their own dispatcher/validation.
    from . import av_speech as m
    if not m.sha(key) or not (Path(root)/"av-manual"/key/"job.json").is_file():
        return False
    return b.safe_path(root,manual_base(key)/"job.json").is_file()


def manual_load(root,key):
    root=b.safe_root(root)
    base=manual_base(key)
    job=b.parse_json(b.read_bytes(b.safe_path(root,base/"job.json")))
    s.need(job["schema"]==MANUAL_SCHEMA and b.digest(b.json_bytes(job))==key,
           "AV_MANUAL_JOB_CHANGED")
    chunks=b.parse_json(b.read_bytes(b.safe_path(root,base/"chunks.json")))
    s.need(len(chunks)==len(job["windows"]) and
           all(all(row[k]==window[k] for k in ("index","start_ms","end_ms"))
               for row,window in zip(chunks,job["windows"],strict=True)),
           "AV_MANUAL_CHUNKS_CHANGED")
    return root,base,job,chunks


def manual_prepare(root,source_root,doc):
    """Prepare native-size clips and prompts. No OCR, network or AGY call."""
    import shutil
    import subprocess
    from . import av_speech as m, transcript_workflow as w
    root,source_root=b.safe_root(root),b.safe_root(source_root)
    s.recheck(source_root,doc)
    s.need(doc["audio_status"] in ("EMBEDDED_AUDIO","NO_AUDIO_STREAM",
                                   "NO_EMBEDDED_AUDIO_OR_UNSUPPORTED_SIDECAR"),
           "AV_MANUAL_EMBEDDED_AUDIO_REQUIRED")
    windows=w.windows(doc["duration_ms"],"efficiency")
    job={"schema":MANUAL_SCHEMA,"source":doc,"windows":windows,
         "prompt_version":"V7_JOINT_AV_DURATION_ONLY","common_prompt_sha256":
         b.digest(m.v7_prompt_bytes()["common"])}
    # New preparation identity; old jobs and captured answers stay readable.
    old_key=b.digest(b.json_bytes(job))
    job["media_policy"]=MANUAL_MEDIA_POLICY
    job["media_limit_bytes"]=MANUAL_MEDIA_LIMIT
    key=b.digest(b.json_bytes(job))
    base=manual_base(key)
    b.write_once(root,base/"job.json",b.json_bytes(job))
    if b.safe_path(root,base/"chunks.json").exists():
        return manual_status(root,key)
    source=b.safe_path(source_root,doc["visual"]["path"])
    old_chunks={}
    if manual_exists(root,old_key) and b.safe_path(root,manual_base(old_key)/"chunks.json").exists():
        _,_,_,previous=manual_load(root,old_key)
        old_chunks={row["index"]:row for row in previous}
    chunks=[]
    for window in windows:
        i=window["index"]
        length=window["end_ms"]-window["start_ms"]
        relative=base/"media"/("%04d.mp4"%i)
        dest=b.safe_path(root,relative)
        # Reuse a compatible previous clip only when its actual bytes fit.
        # Do not migrate responses to a different encoded input.
        previous=old_chunks.get(i)
        if not dest.exists() and previous:
            old_path=b.safe_path(root,previous["media"])
            if old_path.is_file() and old_path.stat().st_size<=MANUAL_MEDIA_LIMIT:
                b.copy_media(root,relative,old_path,previous["media_sha256"])
        if not dest.exists() and len(windows)==1 and source.stat().st_size<=MANUAL_MEDIA_LIMIT:
            b.copy_media(root,relative,source,doc["visual"]["sha256"])
        if not dest.exists():
            exe=shutil.which("ffmpeg")
            s.need(exe is not None,"FFMPEG_REQUIRED")
            dest.parent.mkdir(parents=True,exist_ok=True)
            temp=dest.with_suffix(".part.mp4")
            common=[exe,"-hide_banner","-loglevel","error","-nostdin","-y",
                    "-ss",str(window["start_ms"]/1000),"-i",str(source),
                    "-t",str(length/1000),"-map","0:v:0","-map","0:a:0?",
                    "-c:v","libx264","-preset","fast","-crf","15",
                    "-fps_mode","passthrough","-c:a","aac","-b:a","192k"]
            try:
                # Already-known oversized clips go straight to a bounded
                # encode. Otherwise retain the original CRF15 quality if it fits.
                targets=[48,44,40]
                if not previous and not (len(windows)==1 and source.stat().st_size>MANUAL_MEDIA_LIMIT):
                    targets.insert(0,None)
                for target in targets:
                    rate=[]
                    if target is not None:
                        audio_bps=192000 if doc["audio_status"]=="EMBEDDED_AUDIO" else 0
                        video_bps=max(64000,target*1024**2*8000//length-audio_bps)
                        rate=["-maxrate",str(video_bps),"-bufsize",str(2*video_bps)]
                    subprocess.run(common+rate+["-movflags","+faststart",str(temp)],
                                   check=True,capture_output=True,timeout=1800)
                    if 0<temp.stat().st_size<=MANUAL_MEDIA_LIMIT:
                        temp.replace(dest)
                        break
                s.need(dest.exists(),"AV_MANUAL_MEDIA_LIMIT_UNSATISFIED")
            finally:
                if temp.exists():temp.unlink()
        asset=s.inspect(root,relative,max_bytes=MANUAL_MEDIA_LIMIT)
        meta=asset["metadata"]
        s.need(meta["width"]==doc["visual"]["metadata"]["width"] and
               meta["height"]==doc["visual"]["metadata"]["height"] and
               (doc["audio_status"]!="EMBEDDED_AUDIO" or meta["audio"] is not None),
               "AV_MANUAL_CHUNK_STREAMS")
        actual=meta["duration_ms"]
        s.need(abs(actual-length)<=1000,"AV_MANUAL_CHUNK_DURATION")
        prompt=m.manual_prompt(actual)
        prompt_path=base/"prompts"/("%04d.txt"%i)
        b.write_once(root,prompt_path,prompt)
        chunks.append({**window,"duration_ms":actual,"boundary_delta_ms":actual-length,
                       "media":relative.as_posix(),"media_sha256":asset["sha256"],
                       "media_size_bytes":asset["size_bytes"],
                       "prompt":prompt_path.as_posix(),"prompt_sha256":b.digest(prompt),
                       "response":(base/"incoming"/("%04d.json"%i)).as_posix()})
    s.recheck(source_root,doc)
    b.safe_path(root,base/"incoming").mkdir(parents=True,exist_ok=True)
    b.write_once(root,base/"chunks.json",b.json_bytes(chunks))
    return manual_status(root,key)


def manual_results(root,chunks):
    from . import av_speech as m
    rows=[]
    for chunk in chunks:
        raw=None;obj=None;error=None;recovery=None
        path=b.safe_path(root,chunk["response"])
        if path.exists():
            try:
                raw=b.read_bytes(path,limit=m.LIMIT)
                obj,recovery=m.manual_import(raw,chunk["duration_ms"])
            except (ValueError,OSError,TypeError,KeyError) as exc:
                error=b.public_error_code(exc)
        state=obj["status"] if obj is not None else "INVALID" if error else "MISSING"
        rows.append((chunk,state,raw,obj,error,recovery))
    return rows


def manual_status(root,key):
    root,base,job,chunks=manual_load(root,key)
    rows=[]
    for chunk,state,raw,obj,error,recovery in manual_results(root,chunks):
        rows.append({**chunk,"state":state,"error":error,"format_recovery":recovery,
                     "response_sha256":b.digest(raw) if raw is not None else None,
                     "media_path":str(b.safe_path(root,chunk["media"])),
                     "prompt_path":str(b.safe_path(root,chunk["prompt"])),
                     "response_path":str(b.safe_path(root,chunk["response"]))})
    paused=b.safe_path(root,base/"paused").exists()
    return {"status":"MANUAL_PAUSED" if paused else
            "MANUAL_RESULTS_READY" if all(x["state"]=="COMPLETE" and not x["format_recovery"] for x in rows)
            else "MANUAL_INPUT_OR_REVIEW_REQUIRED","job_id":key,"chunks":rows,
            "duration_ms":job["source"]["duration_ms"],"job_path":str(b.safe_path(root,base)),
            "program_model_requests":0,"model_requests":0,
            "provider_usage":"UNKNOWN","live_execution_authorized":False,"release":"HOLD"}


def manual_pause(root,key,paused=True):
    root,base,_,_=manual_load(root,key)
    marker=b.safe_path(root,base/"paused")
    if paused:b.write_once(root,base/"paused",b"PAUSED\n")
    elif marker.exists():marker.unlink()
    return manual_status(root,key)


def manual_export(root,key,*,local_visual_root=None,local_visual_job=None,
                  source_root=None,paddle_root=None):
    root,base,job,chunks=manual_load(root,key)
    s.need(bool(local_visual_root)==bool(local_visual_job),"AV_MANUAL_SUPPLEMENT_INPUT")
    s.need(not paddle_root or (source_root and not local_visual_root),
           "AV_MANUAL_PADDLE_INPUT")
    results=manual_results(root,chunks)
    if paddle_root:
        from . import av_checkpoint as c, av_specialist as sp
        # Explicit local supplement only. Use the original source and
        # existing checkpoint path; no AGY call or automatic fallback.
        s.need(any(obj is not None and obj["visual_events"]
                   for _,_,_,obj,_,_ in results),"AV_MANUAL_NO_VISUAL_FOR_SUPPLEMENT")
        local_visual_root=root
        local_visual_job=c.prepare(root,source_root,job["source"],
            sample_ms=800,max_frames=3000,paddle_root=paddle_root,
            paddle_profile=sp.PADDLE_MAX640_PROFILE)
        progress=c.execute(root,source_root,local_visual_job,resume=True,paddle_root=paddle_root)
        s.need(progress["status"]=="REVIEW_REQUIRED_COMPLETE","AV_MANUAL_LOCAL_OCR_INCOMPLETE")
    supplement=f.manual_local_supplement(local_visual_root,local_visual_job,job["source"]) if local_visual_root else None
    result=f.build_manual(root,base,key,job,results,supplement=supplement)
    if supplement is not None:
        result.update(local_visual_job=local_visual_job,
                      local_visual_root=str(local_visual_root))
    return result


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
