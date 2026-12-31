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
# Actual ACP 1.5.31 rejected the 39 MiB clip: "media exceeds 20MB limit".
# Conservatively fit BOTH decoded media and encoded wire within decimal 20 MB;
# the observed error alone does not establish how the server measures media.
MANUAL_MEDIA_LIMIT = 14_800_000
ACP_REQUEST_LIMIT = 20_000_000
MANUAL_MEDIA_POLICY = "AGY_ACP_20MB_WIRE_ONE_PASS_VBV_V2"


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


def _manual_target_encode(common,temp,video_bps):
    """One bounded two-pass average-rate fallback, with private temporary stats."""
    import os
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(prefix="rate-",dir=temp.parent) as stats:
        rate=["-b:v",str(video_bps),"-passlogfile",str(Path(stats)/"video")]
        subprocess.run(common+rate+["-pass","1","-an","-f","null",os.devnull],
                       check=True,capture_output=True,timeout=1800)
        subprocess.run(common+rate+["-pass","2","-movflags","+faststart",str(temp)],
                       check=True,capture_output=True,timeout=1800)


def _manual_source_audio(path,start_ms,end_ms):
    """Codec of the first audio track and the bit rate of its packets in one window."""
    import av
    with path.open("rb") as handle, av.open(
        handle,mode="r",format="mov",
        options={"enable_drefs":"0","use_absolute_path":"0","protocol_whitelist":"file,pipe"}
    ) as container:
        stream=container.streams.audio[0]
        # ffmpeg -ss also counts from the start time of the file.
        first=(container.start_time or 0)//1000
        container.seek(int((first+start_ms)/(1000*stream.time_base)),stream=stream)
        sizes=[]
        for packet in container.demux(stream):
            at=None if packet.pts is None else packet.pts*stream.time_base*1000-first
            if at is not None and at>=end_ms:
                break
            if at is not None and at>=start_ms:
                sizes.append(packet.size)
        # Rounding can move a packet across the cut, so one or two may not be copied.
        return stream.codec_context.name,(sum(sizes)*8000//(end_ms-start_ms) if len(sizes)>2 else 0)


def _manual_audio(source,embedded,window):
    """ffmpeg options and the bit rate to budget for a clip's audio."""
    if embedded:
        codec,rate=_manual_source_audio(source,window["start_ms"],window["end_ms"])
        if codec=="aac" and 0<rate<=192_000:
            # Packets before the cut are dropped: players that ignore edit lists
            # would play them early. 8 kbit/s covers their MP4 sample tables.
            return ["-c:a","copy","-copypriorss:a","0"],rate+8_000
    return ["-c:a","aac","-b:a","192k"],192_000 if embedded else 0


def low_scope(profile,doc):
    """True for a low-memory Web profile, after checking its source limits."""
    if profile not in s.LOW_MEMORY_PROFILES:
        return False
    meta=doc["visual"]["metadata"]
    if profile=="low_memory_v1":
        ok=(doc["kind"]=="ACQUIRED_YOUTUBE" and doc["duration_ms"]<=300000
            and meta["height"]<=1080 and doc["visual"]["size_bytes"]<=512*1024**2)
    else:
        # Portrait video costs the same memory as landscape at equal size.
        ok=(doc["kind"] in ("ACQUIRED_YOUTUBE","LOCAL_MP4") and doc["duration_ms"]<=1800000
            and min(meta["width"],meta["height"])<=1080
            and doc["visual"]["size_bytes"]<=2*1024**3)
    s.need(ok,"AV_LOW_MEMORY_SOURCE_SCOPE")
    return True


def manual_prepare(root,source_root,doc):
    """Prepare native-size clips and prompts. No OCR, network or AGY call."""
    import shutil
    import subprocess
    import os
    from . import av_speech as m, transcript_workflow as w
    root,source_root=b.safe_root(root),b.safe_root(source_root)
    profile=os.environ.get("YTR_ENGINE_PROFILE")
    s.recheck(source_root,doc)
    low=low_scope(profile,doc)
    s.need(doc["audio_status"] in ("EMBEDDED_AUDIO","NO_AUDIO_STREAM",
                                   "NO_EMBEDDED_AUDIO_OR_UNSUPPORTED_SIDECAR"),
           "AV_MANUAL_EMBEDDED_AUDIO_REQUIRED")
    windows=w.windows(doc["duration_ms"],"efficiency")
    job={"schema":MANUAL_SCHEMA,"source":doc,"windows":windows,
         "prompt_version":"V7_JOINT_AV_DURATION_ONLY","common_prompt_sha256":
         b.digest(m.v7_prompt_bytes()["common"])}
    # New preparation identity; old jobs and captured answers stay readable.
    old_key=b.digest(b.json_bytes(job))
    prior_key=b.digest(b.json_bytes({**job,"media_policy":"AGY_50MIB_CAPPED_CRF_V1",
                                    "media_limit_bytes":50*1024**2}))
    superseded_key=b.digest(b.json_bytes({**job,"media_policy":"AGY_ACP_20MB_WIRE_CAPPED_CRF_V1",
                                          "media_limit_bytes":MANUAL_MEDIA_LIMIT}))
    job["media_policy"]=MANUAL_MEDIA_POLICY
    job["media_limit_bytes"]=MANUAL_MEDIA_LIMIT
    if low:
        job["runtime_profile"]=profile
    key=b.digest(b.json_bytes(job))
    base=manual_base(key)
    b.write_once(root,base/"job.json",b.json_bytes(job))
    if b.safe_path(root,base/"chunks.json").exists():
        return manual_status(root,key)
    source=b.safe_path(source_root,doc["visual"]["path"])
    old_chunks={}
    for prior in (() if low else (superseded_key,prior_key,old_key)):
        if manual_exists(root,prior) and b.safe_path(root,manual_base(prior)/"chunks.json").exists():
            _,_,_,previous=manual_load(root,prior)
            for row in previous:
                old_chunks.setdefault(row["index"],row)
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
            audio,audio_bps=_manual_audio(source,doc["audio_status"]=="EMBEDDED_AUDIO",window)
            common=[exe,"-hide_banner","-loglevel","error","-nostdin","-y",
                    "-ss",str(window["start_ms"]/1000),"-i",str(source),
                    "-t",str(length/1000),"-map","0:v:0","-map","0:a:0?",
                    "-c:v","libx264","-preset","veryfast","-rc-lookahead","30","-trellis","1",
                    "-fps_mode","passthrough",*audio]
            if low:
                common[common.index("-i"):common.index("-i")]=["-threads","2","-filter_threads","1"]
                pos=common.index("-c:v")+2
                common[pos:pos]=["-threads:v","3"]
            try:
                for target in (14_200_000,13_000_000,12_000_000):
                    # x264 starts its VBV buffer 90% full (9 x rate), so the video
                    # stays within rate*(seconds+9) bits: (target-audio)/(seconds+9).
                    video_bps=max(64000,(target*8000-audio_bps*length)//(length+9000))
                    subprocess.run(common+["-crf","15","-maxrate",str(video_bps),
                                           "-bufsize",str(10*video_bps),
                                           "-movflags","+faststart",str(temp)],
                                   check=True,capture_output=True,timeout=1800)
                    if 0<temp.stat().st_size<=MANUAL_MEDIA_LIMIT:
                        temp.replace(dest)
                        break
                if not dest.exists():
                    # CRF/VBV caps do not guarantee final size, especially at 4K.
                    # Keep the original windows, dimensions and audio rate; reserve
                    # 1.8 MB of media-cap headroom for average-rate overshoot/muxing.
                    # Never reuse a failed CRF file as the fallback output.
                    if temp.exists():temp.unlink()
                    video_bps=max(64000,13_000_000*8000//length-audio_bps)
                    _manual_target_encode(common,temp,video_bps)
                    if temp.is_file() and 0<temp.stat().st_size<=MANUAL_MEDIA_LIMIT:
                        temp.replace(dest)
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
        wire_upper=acp_request_upper_bytes(dest,prompt,asset["size_bytes"])
        s.need(wire_upper<=ACP_REQUEST_LIMIT,"AV_ACP_REQUEST_LIMIT_REPREPARE")
        prompt_path=base/"prompts"/("%04d.txt"%i)
        b.write_once(root,prompt_path,prompt)
        chunks.append({**window,"duration_ms":actual,"boundary_delta_ms":actual-length,
                       "media":relative.as_posix(),"media_sha256":asset["sha256"],
                       "media_size_bytes":asset["size_bytes"],
                       "acp_request_upper_bytes":wire_upper,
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
                     "acp_attempt_exists":b.safe_path(root,base/"acp"/("%04d"%chunk["index"])).exists(),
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


# V9: independent personal product route. Historical no-prompt ACP probes
# and legacy production dispatch fences are deliberately not modified.
ACP_MIN_VERSION = (1,5,27)
ACP_TURN_TIMEOUT = 1800


def _acp_media_wire(sid,rid,media,prompt,blob):
    obj={"jsonrpc":"2.0","id":rid,"method":"session/prompt","params":{
        "sessionId":sid,"prompt":[
            {"type":"resource","resource":{"uri":media.as_uri(),"mimeType":"video/mp4","blob":blob}},
            {"type":"text","text":prompt.decode("utf-8","strict")}]}}
    return json.dumps(obj,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")+b"\n"


def acp_request_upper_bytes(media,prompt,media_bytes):
    """Exact Base64 length plus worst-case allowed session-ID JSON overhead."""
    overhead=len(_acp_media_wire("\U00010000"*256,4,media,prompt,""))
    return overhead+4*((media_bytes+2)//3)


def acp_media_frame(sid,rid,media,prompt):
    """One standard ACP embedded resource; no path-only media substitution."""
    import base64
    from . import av_speech as m
    raw=b.read_bytes(media,limit=MANUAL_MEDIA_LIMIT)
    s.need(0<len(raw)<=MANUAL_MEDIA_LIMIT,"AV_ACP_MEDIA_LIMIT")
    s.need(isinstance(sid,str) and 0<len(sid)<=256 and type(rid) is int
           and 2<=rid<=4 and isinstance(prompt,bytes) and 0<len(prompt)<=m.LIMIT,
           "AV_ACP_PROMPT_SCOPE")
    frame=_acp_media_wire(sid,rid,media,prompt,base64.b64encode(raw).decode("ascii"))
    s.need(len(frame)<=ACP_REQUEST_LIMIT,"AV_ACP_REQUEST_LIMIT_REPREPARE")
    return frame,b.digest(raw)


def acp_collect_turn(stream,wire,sid,rid,model):
    """Reuse the existing ACP frame/response parser for the V7 AV response.

    Store exact incoming turn bytes. A terminal response is mandatory;
    never append thought chunks, never approve server requests.
    """
    from . import wp5_acp_transport as t, wp5_structured_observer as observer
    from . import wp5_offline_review as review, av_speech as m
    chunks=[];size=0;total=0;message_id=None;thoughts=0
    for index in range(t.MAX_TURN_FRAMES):
        raw=stream.readline(review.MAX_ARTIFACT+2)
        s.need(bool(raw),"AV_ACP_EOF_NO_REPLAY")
        wire.write(raw);wire.flush()
        total+=len(raw)
        s.need(total<=b.MAX_LOG,"AV_ACP_TURN_LIMIT")
        obj=observer.read_frame(raw)
        if "method" not in obj:
            result=observer._response(obj,rid)
            if result is None:
                code=obj.get("error",{}).get("code")
                raise b.BatchError("AV_ACP_INVALID_PARAMS_NO_REPLAY" if code==-32602
                                   else "AV_ACP_RPC_ERROR_NO_REPLAY")
            s.need(result.get("stopReason")=="end_turn" and bool(chunks),
                   "AV_ACP_NONCOMPLETE_NO_REPLAY")
            return b"".join(chunks),{"terminal_reason":"end_turn",
                "frames":index+1,"message_chunks":len(chunks),
                "thought_chunks_ignored":thoughts}
        s.need(set(obj)=={"jsonrpc","method","params"} and obj.get("jsonrpc")=="2.0"
               and obj["method"]=="session/update" and isinstance(obj["params"],dict),
               "AV_ACP_SERVER_REQUEST_OR_UNEXPECTED_RPC")
        params=obj["params"]
        update=params.get("update")
        s.need(params.get("sessionId")==sid and isinstance(update,dict),
               "AV_ACP_SESSION_MISMATCH")
        kind=update.get("sessionUpdate")
        if kind=="config_option_update":
            opts=t.candidate_options({"configOptions":update.get("configOptions")},model)
            s.need(opts["model_label_state"]=="LABEL_MATCH_CANDIDATE" and
                   opts["effort_label_state"]=="LABEL_MATCH_CANDIDATE",
                   "AV_ACP_CONFIG_CHANGED")
            continue
        if kind in ("usage_update","session_info_update","available_commands_update"):
            continue
        s.need(kind in ("agent_message_chunk","agent_thought_chunk"),
               "AV_ACP_UNEXPECTED_UPDATE_NO_REPLAY")
        content=update.get("content")
        s.need(isinstance(content,dict) and content.get("type")=="text"
               and isinstance(content.get("text"),str),"AV_ACP_CONTENT_INVALID")
        if kind=="agent_thought_chunk":
            thoughts+=1
            continue
        mid=update.get("messageId")
        if mid is not None:
            s.need(isinstance(mid,str) and 0<len(mid)<=256 and
                   (message_id is None or message_id==mid),"AV_ACP_MESSAGE_ID_CONFLICT")
            message_id=mid
        text=content["text"].encode("utf-8","strict")
        size+=len(text)
        s.need(size<=m.LIMIT,"AV_ACP_RESPONSE_LIMIT")
        if text:chunks.append(text)
    raise b.BatchError("AV_ACP_FRAME_COUNT_LIMIT")


def _acp_product_exchange(proc,root,attempt,cwd,chunk,media,prompt):
    from . import wp5_acp_transport as t, wp5_acp_selection as selector
    from . import wp5_structured_observer as observer, av_speech as m
    methods=[];notifications=[];updates=[]
    model=m.MODEL+"-"+m.EFFORT
    t._send_metadata(proc,methods,0,"initialize",{"protocolVersion":1,"clientCapabilities":{}})
    init=observer._response(t._receive(proc.stdout,0,notifications),0)
    s.need(isinstance(init,dict) and init.get("protocolVersion")==1,"AV_ACP_PROTOCOL_REQUIRED")
    caps=init.get("agentCapabilities",{}).get("promptCapabilities",{})
    s.need(isinstance(caps,dict) and caps.get("embeddedContext") is not False,
           "AV_ACP_EMBEDDED_CONTEXT_NOT_ADVERTISED")
    t._send_metadata(proc,methods,1,"session/new",{"cwd":str(cwd),"mcpServers":[]},cwd=cwd)
    session=observer._response(t._receive(proc.stdout,1,notifications,config_updates=updates),1)
    s.need(isinstance(session,dict),"AV_ACP_SESSION_REQUIRED")
    sid=session.get("sessionId")
    s.need(isinstance(sid,str) and 0<len(sid)<=256,"AV_ACP_SESSION_REQUIRED")
    s.need(all(h==b.digest(sid.encode("utf-8")) for h,_ in notifications),
           "AV_ACP_SESSION_MISMATCH")
    selection=selector.select(proc,session,model,methods,notifications,updates)
    rid=len(methods)
    frame,media_hash=acp_media_frame(sid,rid,media,prompt)
    s.need(media_hash==chunk["media_sha256"],"AV_ACP_MEDIA_CHANGED")
    b.write_once(root,attempt/"session.json",b.json_bytes({
        "session_candidate_sha256":b.digest(sid.encode("utf-8")),
        "prompt_capabilities":caps,"selection":selection,"request_id":rid}))
    # Only this distinct V9 product path sends generation. Metadata-only
    # helpers remain closed to session/prompt. The large frame is intentional.
    b.write_once(root,attempt/"send.json",b.json_bytes({
        "media_sha256":media_hash,"prompt_sha256":b.digest(prompt),
        "request_sha256":b.digest(frame),"request_bytes":len(frame),
        "request_id":rid,"provider_usage":"UNKNOWN"}))
    with b.safe_path(root,attempt/"turn.jsonl").open("xb") as wire:
        written=proc.stdin.write(frame)
        s.need(written==len(frame),"AV_ACP_SHORT_WRITE_NO_REPLAY")
        proc.stdin.flush()
        b.write_once(root,attempt/"sent.json",b.json_bytes({"frame_bytes_written":written}))
        del frame
        return acp_collect_turn(proc.stdout,wire,sid,rid,model)


def _acp_product_once(root,base,chunk,exe,env,version):
    """One child process and one intended prompt, with original stream retained."""
    import os
    import queue
    import subprocess
    import threading
    from . import av_speech as m
    media=b.safe_path(root,chunk["media"])
    prompt=b.read_bytes(b.safe_path(root,chunk["prompt"]),limit=m.LIMIT)
    s.need(media.stat().st_size<=MANUAL_MEDIA_LIMIT and b.sha(media)==chunk["media_sha256"]
           and b.digest(prompt)==chunk["prompt_sha256"],"AV_ACP_MEDIA_OR_PROMPT_CHANGED")
    incoming=b.safe_path(root,chunk["response"])
    s.need(not incoming.exists(),"AV_ACP_EXISTING_RESPONSE_NO_REPLAY")
    attempt=base/"acp"/("%04d"%chunk["index"])
    folder=b.safe_path(root,attempt)
    folder.mkdir(parents=True,exist_ok=False)
    cwd=folder/"work";cwd.mkdir()
    b.write_once(root,attempt/"attempt.json",b.json_bytes({
        "schema":"av_acp_product_attempt_v1","chunk":chunk["index"],
        "media_sha256":chunk["media_sha256"],"prompt_sha256":chunk["prompt_sha256"],
        "cli_version":version,"executable_sha256":b.sha(exe),
        "requested_model":m.MODEL,"requested_effort":m.EFFORT,
        "provider_usage":"UNKNOWN"}))
    result=queue.Queue(maxsize=1)
    state="AV_ACP_PROCESS_FAILED_NO_REPLAY";response=None;summary=None;stopped=False
    with (folder/"stderr.log").open("xb") as err:
        proc=subprocess.Popen([str(exe),"acp","--sandbox"],cwd=cwd,env=env,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=err,shell=False)
        def worker():
            try:
                raw,info=_acp_product_exchange(proc,root,attempt,cwd,chunk,media,prompt)
                result.put(("CAPTURED",raw,info))
            except Exception as exc:
                result.put((b.public_error_code(exc),None,None))
        thread=threading.Thread(target=worker,daemon=True)
        thread.start()
        try:
            try:state,response,summary=result.get(timeout=ACP_TURN_TIMEOUT)
            except queue.Empty:state="AV_ACP_TIMEOUT_NO_REPLAY"
            except KeyboardInterrupt:state="AV_ACP_INTERRUPTED_NO_REPLAY"
        finally:
            # Only the owned process; never kill unrelated AGY sessions.
            try:
                if proc.poll() is None:
                    if not thread.is_alive():
                        proc.stdin.close()
                        try:proc.wait(timeout=3)
                        except subprocess.TimeoutExpired:proc.kill()
                    else:proc.kill()
                proc.wait(timeout=5)
                stopped=True
            except (OSError,subprocess.SubprocessError):pass
            thread.join(timeout=3)
            if not thread.is_alive():
                for stream in (proc.stdin,proc.stdout):
                    if stream and not stream.closed:stream.close()
    if not stopped or thread.is_alive():
        state="AV_ACP_CLEANUP_UNKNOWN_NO_REPLAY"
    row={"chunk":chunk["index"],"status":state,"attempt_path":str(folder),
         "prompt_send_attempted":(folder/"send.json").is_file(),
         "prompt_frame_written":(folder/"sent.json").is_file(),
         "owned_child_stopped":stopped,"provider_usage":"UNKNOWN"}
    if response is not None:
        b.write_once(root,chunk["response"],response)
        row.update(response_sha256=b.digest(response),turn=summary)
        try:
            obj,recovery=m.manual_import(response,chunk["duration_ms"])
            row.update(response_state=obj["status"],format_recovery=recovery)
        except (ValueError,OSError,TypeError,KeyError,RecursionError):
            row["response_state"]="INVALID"
    if (folder/"turn.jsonl").is_file():
        row["wire_sha256"]=b.sha(folder/"turn.jsonl")
    b.write_once(root,attempt/"capture.json",b.json_bytes(row))
    return row


def manual_auto(root,key,*,chunk_index=None,max_chunks=1):
    """Explicit sequential ACP use; no automatic retry, no hidden call count."""
    import os
    import re
    import shutil
    import subprocess
    root,base,job,chunks=manual_load(root,key)
    s.need(type(max_chunks) is int and 1<=max_chunks<=len(chunks) and
           (chunk_index is None or (type(chunk_index) is int and max_chunks==1)),
           "AV_ACP_CHUNK_LIMIT")
    if chunk_index is not None:
        selected=[c for c in chunks if c["index"]==chunk_index]
        s.need(len(selected)==1,"AV_ACP_CHUNK_INDEX")
        s.need(not b.safe_path(root,selected[0]["response"]).exists(),
               "AV_ACP_EXISTING_RESPONSE_NO_REPLAY")
    else:
        selected=[c for c in chunks if not b.safe_path(root,c["response"]).exists()][:max_chunks]
    if not selected:
        result=manual_status(root,key)
        result.update(acp_attempts=[],program_prompt_send_attempts=0,
                      program_prompt_frames_written=0)
        return result
    # Validate all selected media first; old oversized jobs must be re-prepared.
    for chunk in selected:
        from . import av_speech as m
        media=b.safe_path(root,chunk["media"])
        size=media.stat().st_size
        prompt=b.read_bytes(b.safe_path(root,chunk["prompt"]),limit=m.LIMIT)
        s.need(size<=MANUAL_MEDIA_LIMIT,"AV_ACP_MEDIA_LIMIT_REPREPARE")
        s.need(acp_request_upper_bytes(media,prompt,size)<=ACP_REQUEST_LIMIT,
               "AV_ACP_REQUEST_LIMIT_REPREPARE")
        s.need(not b.safe_path(root,base/"acp"/("%04d"%chunk["index"])).exists(),
               "AV_ACP_ATTEMPT_EXISTS_NO_REPLAY")
    executable=shutil.which("agy")
    s.need(executable is not None,"AV_ACP_AGY_REQUIRED")
    exe=Path(executable).resolve()
    s.need(exe.is_file() and exe.name.lower()==("agy.exe" if os.name=="nt" else "agy"),
           "AV_ACP_NATIVE_EXECUTABLE_REQUIRED")
    env=dict(os.environ,AGY_CLI_DISABLE_AUTO_UPDATE="true")
    cp=subprocess.run([str(exe),"--version"],cwd=b.safe_path(root,base),env=env,
                      capture_output=True,timeout=15,check=True)
    match=re.search(rb"(?<![\d.])(\d+)\.(\d+)\.(\d+)(?![\d.])",cp.stdout+cp.stderr)
    s.need(match is not None and tuple(int(v) for v in match.groups())>=ACP_MIN_VERSION,
           "AV_ACP_VERSION_1_5_27_REQUIRED")
    version=match.group().decode("ascii")
    paused=b.safe_path(root,base/"paused")
    if paused.exists():paused.unlink()
    attempts=[]
    for chunk in selected:
        row=_acp_product_once(root,base,chunk,exe,env,version)
        attempts.append(row)
        if row["status"]!="CAPTURED" or row.get("response_state")!="COMPLETE":break
    result=manual_status(root,key)
    result.update(acp_attempts=attempts,cli_version=version,
                  program_prompt_send_attempts=sum(r["prompt_send_attempted"] for r in attempts),
                  program_prompt_frames_written=sum(r["prompt_frame_written"] for r in attempts),
                  program_model_requests="UNKNOWN",model_requests="UNKNOWN",
                  provider_usage="UNKNOWN",effective_model="UNKNOWN",
                  effective_effort="UNKNOWN",provider_received_media_sha256="UNKNOWN")
    if attempts[-1]["status"]!="CAPTURED":
        result.update(status="BLOCKED",failure_code=attempts[-1]["status"])
    return result



def local_asr_prior_failure(root,base,binding,recovery):
    from . import av_speech as m
    m.local_asr_recovery_link(recovery)
    folder=base/"local-asr"
    path=b.safe_path(root,folder)
    s.need(path.is_dir() and {p.name for p in path.iterdir()}=={"intent.json","failure.json"},
           "AV_LOCAL_ASR_RECOVERY_PRIOR_FILES")
    intent_raw=b.read_bytes(b.safe_path(root,folder/"intent.json"),limit=m.LIMIT)
    failure_raw=b.read_bytes(b.safe_path(root,folder/"failure.json"),limit=m.LIMIT)
    s.need(b.digest(intent_raw)==recovery["intent_sha256"]
           and b.digest(failure_raw)==recovery["failure_sha256"],
           "AV_LOCAL_ASR_RECOVERY_PRIOR_CHANGED")
    intent=m.strict_json(intent_raw)
    s.need(intent_raw==b.json_bytes(intent) and set(intent)==
           {"schema","binding","model","config","audio"}
           and intent["schema"]=="av_local_asr_intent_v1" and intent["binding"]==binding
           and intent["config"]==m.LOCAL_ASR_CONFIG
           and failure_raw==b.json_bytes({"schema":"av_local_asr_failure_v1",
                                          "code":"AV_LOCAL_ASR_SEGMENT","retry_authorized":False}),
           "AV_LOCAL_ASR_RECOVERY_PRIOR_CONTRACT")
    return intent


def manual_local_asr(root,base,key,job,results,source_root,model_dir,evidence_sha256,recovery=None,
                     reproject=False):
    """Explicit one-shot inference or exact sealed evidence reuse; no dispatch."""
    from . import av_speech as m
    s.need(bool(source_root) and ((model_dir is None)!=(evidence_sha256 is None)),
           "AV_LOCAL_ASR_OPTION_SCOPE")
    s.need(type(reproject) is bool and (not reproject or
           (model_dir is None and evidence_sha256 is not None and recovery is not None)),
           "AV_LOCAL_ASR_REPROJECT_CACHE_ONLY")
    s.recheck(source_root,job["source"])
    context=f.local_asr_base(root,base,key,job,results)
    binding=context["binding"]
    prior=local_asr_prior_failure(root,base,binding,recovery) if recovery is not None else None
    folder=base/("local-asr-recovery-v1" if prior is not None else "local-asr")
    evidence_path=folder/"evidence.json"
    intent_path=folder/"intent.json"
    raw_path=folder/"raw-segments.json"
    if model_dir is not None:
        s.need(not b.safe_path(root,folder).exists(),"AV_LOCAL_ASR_ATTEMPT_EXISTS_NO_REPLAY")
        model=m.local_asr_model(model_dir)
        pcm,audio=m.local_asr_decode(context["media"],binding["duration_ms"])
        s.need(b.sha(context["media"])==binding["media_sha256"],"AV_LOCAL_ASR_MEDIA_CHANGED")
        intent={"schema":"av_local_asr_intent_v1","binding":binding,
                "model":model,"config":m.LOCAL_ASR_CONFIG,"audio":audio}
        if prior is not None:
            s.need(intent==prior and local_asr_prior_failure(root,base,binding,recovery)==prior,
                   "AV_LOCAL_ASR_RECOVERY_INPUT_CHANGED")
            intent["recovery"]=recovery
        b.safe_path(root,folder).mkdir(parents=True,exist_ok=False)
        b.write_once(root,intent_path,b.json_bytes(intent))
        try:
            segments,language=m.local_asr_infer(b.safe_root(model_dir),pcm)
            capture=m.local_asr_raw_capture(intent,segments,language)
            b.write_once(root,raw_path,b.json_bytes(capture))
            s.need(m.local_asr_model(model_dir)==model,"AV_LOCAL_ASR_MODEL_CHANGED")
            evidence=m.local_asr_admit(capture,binding)
            m.local_asr_validate(evidence,binding)
            if prior is not None:
                s.need(local_asr_prior_failure(root,base,binding,recovery)==prior,
                       "AV_LOCAL_ASR_RECOVERY_PRIOR_CHANGED")
            s.recheck(source_root,job["source"])
            s.need(f.local_asr_base(root,base,key,job,manual_results(root,[results[0][0]]))["binding"]
                   ==binding,"AV_LOCAL_ASR_BASE_CHANGED")
            s.need(b.read_bytes(b.safe_path(root,raw_path),limit=m.LIMIT)==b.json_bytes(capture)
                   and b.read_bytes(b.safe_path(root,intent_path),limit=m.LIMIT)==b.json_bytes(intent),
                   "AV_LOCAL_ASR_RAW_CHANGED")
            raw=b.json_bytes(evidence)
            b.write_once(root,evidence_path,raw)
        except (Exception,KeyboardInterrupt) as exc:
            b.write_once(root,folder/"failure.json",b.json_bytes({
                "schema":"av_local_asr_failure_v1","code":b.public_error_code(exc),
                "retry_authorized":False}))
            raise
        runs=1
    else:
        s.need(m.sha(evidence_sha256),"AV_LOCAL_ASR_EVIDENCE_DIGEST")
        raw=b.read_bytes(b.safe_path(root,evidence_path),limit=m.LIMIT)
        s.need(b.digest(raw)==evidence_sha256,"AV_LOCAL_ASR_EVIDENCE_CHANGED")
        evidence=m.local_asr_validate(m.strict_json(raw),binding)
        s.need(raw==b.json_bytes(evidence),"AV_LOCAL_ASR_EVIDENCE_CANONICAL")
        intent={"schema":"av_local_asr_intent_v1","binding":binding,
                "model":evidence["model"],"config":evidence["config"],"audio":evidence["audio"]}
        if prior is not None:
            s.need(intent==prior and evidence["schema"]==m.LOCAL_ASR_V2_SCHEMA,
                   "AV_LOCAL_ASR_RECOVERY_INPUT_CHANGED")
            intent["recovery"]=recovery
        if evidence["schema"]==m.LOCAL_ASR_V2_SCHEMA:
            s.need(evidence["raw_capture"]["intent"]==intent
                   and b.read_bytes(b.safe_path(root,raw_path),limit=m.LIMIT)
                       ==b.json_bytes(evidence["raw_capture"]),
                   "AV_LOCAL_ASR_RAW_CHANGED")
        s.need(b.read_bytes(b.safe_path(root,intent_path),limit=m.LIMIT)==b.json_bytes(intent)
               and not b.safe_path(root,folder/"failure.json").exists(),"AV_LOCAL_ASR_INTENT_BINDING")
        runs=0
    if prior is not None:
        s.need(local_asr_prior_failure(root,base,binding,recovery)==prior,
               "AV_LOCAL_ASR_RECOVERY_PRIOR_CHANGED")
    if reproject:
        # Verify existing V2 export, never recreate it or mutate its ledger.
        f.build_local_asr(root,base,context,raw,verify_only=True)
        raw=b.json_bytes(m.local_asr_reproject_evidence(evidence,binding))
    result=f.build_local_asr(root,base,context,raw)
    if reproject:
        result["local_asr_reprojected_from"]=evidence_sha256
    result.update(local_asr_inference_runs=runs,local_asr_review_required=True,
                  new_agy_attempts=0,new_ocr_calls=0,new_frame_extractions=0)
    return result


def manual_export(root,key,*,local_visual_root=None,local_visual_job=None,
                  source_root=None,paddle_root=None,gap_ocr=False,gap_ocr_cached_only=False,
                  local_asr_model_dir=None,local_asr_evidence=None,local_asr_recovery=None,
                  local_asr_reproject=False):
    root,base,job,chunks=manual_load(root,key)
    if job.get("runtime_profile") in s.LOW_MEMORY_PROFILES:
        s.need(not any((local_visual_root,local_visual_job,paddle_root,gap_ocr,
                        gap_ocr_cached_only,local_asr_model_dir,local_asr_evidence,
                        local_asr_recovery,local_asr_reproject)),
               "AV_LOW_MEMORY_SUPPLEMENT_DISABLED")
    if (local_asr_model_dir is not None or local_asr_evidence is not None or
            local_asr_recovery is not None or local_asr_reproject is not False):
        s.need(not any((local_visual_root,local_visual_job,paddle_root,gap_ocr,gap_ocr_cached_only)),
               "AV_LOCAL_ASR_OPTION_SCOPE")
        return manual_local_asr(root,base,key,job,manual_results(root,chunks),
                                source_root,local_asr_model_dir,local_asr_evidence,local_asr_recovery,
                                local_asr_reproject)
    s.need(bool(local_visual_root)==bool(local_visual_job),"AV_MANUAL_SUPPLEMENT_INPUT")
    s.need(not gap_ocr_cached_only or (gap_ocr and not paddle_root),
           "AV_GAP_CACHED_ONLY_SCOPE")
    s.need((bool(source_root and local_visual_root and (gap_ocr_cached_only or paddle_root)) if gap_ocr else
            not paddle_root or (source_root and not local_visual_root)),
           "AV_MANUAL_PADDLE_INPUT")
    results=manual_results(root,chunks)
    if gap_ocr:
        supplement,predictions=f.manual_gap_supplement(root,base,local_visual_root,local_visual_job,
            job["source"],results,source_root,paddle_root,cached_only=gap_ocr_cached_only)
        if gap_ocr_cached_only:
            s.need(supplement is not None and predictions==0,"AV_GAP_CACHED_ONLY_NO_OBSERVATIONS_SCOPE")
        result=f.build_manual(root,base,key,job,results,supplement=supplement)
        result.update(local_visual_job=local_visual_job,local_visual_root=str(local_visual_root),
                      local_ocr_new_predictions=predictions)
        return result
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
    plan.add_argument("--max-height",type=int,default=s.NEW_YOUTUBE_MAX_HEIGHT)
    plan.add_argument("--min-height",type=int,default=1)
    plan.add_argument("--timeout-seconds",type=int,default=3600)
    acquire = sub.add_parser("acquire")
    acquire.add_argument("--root",required=True)
    acquire.add_argument("--key",required=True)
    consent = acquire.add_mutually_exclusive_group()
    consent.add_argument("--confirm-download",action="store_true")
    consent.add_argument("--confirm-recovery",action="store_true",
                         help="One recovery of an exact failed key; confirm previous downloader has stopped")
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
                s.integer(args["max_height"],1,s.NEW_YOUTUBE_MAX_HEIGHT,"AV_NEW_DOWNLOAD_HEIGHT_LIMIT")
                minimum = args.pop("min_height")
                s.need(minimum==1,"AV_PERSISTED_PLAN_REQUIRED_FOR_MIN_HEIGHT")
                result = s.acquisition_plan(**args)
            else:
                result = a.plan(root,**args)
        elif command == "acquire":
            if args["confirm_recovery"]:
                result = a.recover(args["root"],args["key"],confirmed=True)
            else:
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
