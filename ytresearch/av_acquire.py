"""Explicit, separately consented high-resolution acquisition and receipt.

No model/AGY/ACP route. No implicit network on planning, resolving or reuse.
Download uses installed yt-dlp and its native FFmpeg stream-copy merge.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys

from . import av_source as s, research_batch as b

SCHEMA = "av_acquisition_v2"
BASE = Path("av-acq")


def plan(root, video, *, max_bytes=s.MAX_BYTES, max_height=s.NEW_YOUTUBE_MAX_HEIGHT,
         min_height=1, timeout_seconds=3600):
    root = b.safe_root(root)
    s.integer(max_height, 1, s.NEW_YOUTUBE_MAX_HEIGHT, "AV_NEW_DOWNLOAD_HEIGHT_LIMIT")
    proposal = s.acquisition_plan(video, max_bytes=max_bytes, max_height=max_height,
                                  timeout_seconds=timeout_seconds)
    s.integer(min_height, 1, max_height, "AV_MIN_HEIGHT")
    body = {"schema":SCHEMA,"video_id":proposal["video_id"],
            "max_bytes":max_bytes,"max_height":max_height,"min_height":min_height,
            "timeout_seconds":timeout_seconds,"format_policy":"MP4_M4A_NATIVE_MUX_V1"}
    raw = b.json_bytes(body)
    key = b.digest(raw)
    b.write_once(root,BASE/key/"plan.json",raw)
    return {"status":"ACQUISITION_PLANNED_NO_NETWORK","acquisition_key":key,
            "plan":body,"network_download_performed":False,"model_requests":0,
            "live_execution_authorized":False}


def existing_default_receipt_key(root, video, *, max_bytes=s.MAX_BYTES, min_height=1):
    """Prefer a sealed 1080p default receipt, otherwise the exact legacy 2160p receipt.

    Only look up deterministic default-plan identities; never create a plan,
    scan unrelated jobs, or authorize a download. The caller still verifies it.
    """
    root = b.safe_root(root)
    for height in (s.NEW_YOUTUBE_MAX_HEIGHT, 2160):
        proposal = s.acquisition_plan(video, max_bytes=max_bytes, max_height=height)
        body = {"schema":SCHEMA,"video_id":proposal["video_id"],
                "max_bytes":max_bytes,"max_height":height,"min_height":min_height,
                "timeout_seconds":3600,"format_policy":"MP4_M4A_NATIVE_MUX_V1"}
        key = b.digest(b.json_bytes(body))
        if receipt_base(root,BASE/key) is not None:
            return key
    return None


def load(root, key):
    root = b.safe_root(root)
    s.need(isinstance(key,str) and re.fullmatch(r"[0-9a-f]{64}",key) is not None,
           "AV_ACQUISITION_KEY")
    base = BASE/key
    raw = b.read_bytes(b.safe_path(root,base/"plan.json"))
    obj = b.parse_json(raw)
    s.need(b.digest(raw)==key and isinstance(obj,dict) and
           set(obj)=={"schema","video_id","max_bytes","max_height","min_height",
                      "timeout_seconds","format_policy"} and obj["schema"]==SCHEMA and
           obj["format_policy"]=="MP4_M4A_NATIVE_MUX_V1" and
           s.video_id(obj["video_id"])==obj["video_id"],"AV_ACQUISITION_PLAN_INVALID")
    s.acquisition_plan(obj["video_id"],max_bytes=obj["max_bytes"],
                       max_height=obj["max_height"],timeout_seconds=obj["timeout_seconds"])
    s.integer(obj["min_height"],1,obj["max_height"],"AV_MIN_HEIGHT")
    return root,base,obj


def command(obj, ffmpeg):
    # A combined native MP4 is a declared format-selection alternative,
    # not a second download attempt or a re-encode. No arbitrary flags.
    h, low = obj["max_height"],obj["min_height"]
    filt = "[height<=%d][height>=%d]" % (h,low)
    fmt = "bv[ext=mp4]"+filt+"+ba[ext=m4a]/b[ext=mp4]"+filt
    return [sys.executable,"-I","-B","-m","yt_dlp",
            "--ignore-config","--no-plugin-dirs","--no-cache-dir","--no-playlist",
            "--no-overwrites","--no-continue","--no-progress","--quiet","--no-simulate",
            "--retries","0","--fragment-retries","0","--extractor-retries","0",
            "--file-access-retries","0","--abort-on-unavailable-fragments",
            "--socket-timeout","20","--max-filesize",str(obj["max_bytes"]),
            "--match-filter","!is_live & !is_upcoming",
            "--no-write-subs","--no-write-auto-subs","--no-write-thumbnail",
            "--no-write-info-json","--no-embed-metadata","--no-exec",
            "--ffmpeg-location",str(ffmpeg),"-f",fmt,"-S","height",
            "--merge-output-format","mp4","-o","source.%(ext)s",
            "--print","after_move:%(id)s","--print","after_move:%(duration)s",
            "--", "https://www.youtube.com/watch?v="+obj["video_id"]]


def identity(root, base, obj):
    from decimal import Decimal, InvalidOperation
    raw = b.read_bytes(b.safe_path(root,base/"download-id.txt"),limit=256)
    lines = raw.splitlines()
    s.need(len(lines)==2 and lines[0]==obj["video_id"].encode("ascii"),"AV_DOWNLOAD_ID")
    try:
        duration = Decimal(lines[1].decode("ascii"))
    except (InvalidOperation,UnicodeError):
        raise b.BatchError("AV_DOWNLOAD_DURATION") from None
    s.need(duration.is_finite() and 0 < duration <= s.MAX_MS/1000,
           "AV_DOWNLOAD_DURATION")
    asset = s.inspect(root,base/"source.mp4",obj["max_bytes"])
    meta = asset["metadata"]
    s.need(obj["min_height"]<=meta["height"]<=obj["max_height"] and meta["audio"] is not None,
           "AV_DOWNLOAD_STREAM_OR_RESOLUTION")
    # Compare site-reported duration, embedded A/V offsets and ends.
    # This is a structural check, not acoustic/visual alignment proof.
    a = meta["audio"]
    s.need(abs(Decimal(meta["duration_ms"])-duration*1000)<=2000 and
           abs(a["start_ms"])<=1100 and
           abs(a["start_ms"]+a["duration_ms"]-meta["duration_ms"])<=1100,
           "AV_DOWNLOAD_TIMELINE_MISMATCH")
    return asset,b.digest(raw)


def receipt(root, base, obj, key):
    intent = b.read_bytes(b.safe_path(root,base/"intent.json"))
    expected = b.json_bytes({"acquisition_key":key,"action":"ONE_EXPLICIT_DOWNLOAD_AND_NATIVE_MUX"})
    s.need(intent==expected,"AV_ACQUISITION_INTENT_CHANGED")
    asset,idh = identity(root,base,obj)
    return {"schema":"av_acquisition_receipt_v2","acquisition_key":key,
            "video_id":obj["video_id"],"asset":asset,"download_id_sha256":idh,
            "intent_sha256":b.digest(intent),"mux_policy":obj["format_policy"],
            "actual_codec_preservation_verified":False,
            "network_download_performed":True,"model_requests":0}


def receipt_base(root, base):
    # Keep legacy receipt and source paths unchanged. A recovery has its own
    # directory and may be resolved only when its new receipt is sealed.
    if b.safe_path(root,base/"receipt.json").exists():
        return base
    recovered = base/"recovery"
    if b.safe_path(root,recovered/"receipt.json").exists():
        return recovered
    return None


def download_result(root, base):
    """Verify private diagnostic bytes; old receipts predate these files."""
    log = b.safe_path(root,base/"download-stderr.txt")
    result = b.safe_path(root,base/"download-result.json")
    if not log.exists() and not result.exists():
        return None
    obj = b.parse_json(b.read_bytes(result))
    output = b.safe_path(root,base/"download-id.txt")
    s.need(isinstance(obj,dict) and set(obj)=={
        "schema","status","returncode","stderr_sha256","stderr_bytes",
        "stdout_sha256","stdout_bytes"} and obj["schema"]=="av_download_result_v1"
        and log.is_file() and output.is_file()
        and obj["stderr_sha256"]==b.sha(log) and obj["stderr_bytes"]==log.stat().st_size
        and obj["stdout_sha256"]==b.sha(output) and obj["stdout_bytes"]==output.stat().st_size,
        "AV_DOWNLOAD_DIAGNOSTICS_CHANGED")
    return obj


def failed_snapshot(root, base, key):
    # Deliberately narrow: no complete or partial media, no sealed receipt,
    # no uncertain timeout/spawn failure. Legacy evidence needs explicit owner
    # confirmation that the previous downloader is no longer running.
    folder = b.safe_path(root,base)
    names = {p.name for p in folder.iterdir()} - {"recovery"}
    legacy = {"plan.json","intent.json","download-id.txt"}
    modern = legacy | {"download-stderr.txt","download-result.json"}
    s.need(names in (legacy,modern),"AV_RECOVERY_FAILED_EVIDENCE_SCOPE")
    files = {name:b.safe_path(root,base/name) for name in sorted(names)}
    s.need(all(p.is_file() for p in files.values()),"AV_RECOVERY_FAILED_EVIDENCE_SCOPE")
    expected = b.json_bytes({"acquisition_key":key,"action":"ONE_EXPLICIT_DOWNLOAD_AND_NATIVE_MUX"})
    s.need(b.digest(b.read_bytes(files["plan.json"]))==key
           and b.read_bytes(files["intent.json"])==expected
           and files["download-id.txt"].stat().st_size==0,
           "AV_RECOVERY_FAILED_EVIDENCE_SCOPE")
    if names==modern:
        result = download_result(root,base)
        s.need(result["status"]=="EXITED" and type(result["returncode"]) is int
               and result["returncode"]!=0,"AV_RECOVERY_PREVIOUS_EXIT_UNVERIFIED")
    return {name:{"sha256":b.sha(p),"size_bytes":p.stat().st_size}
            for name,p in files.items()}


def verify_recovery_link(root, base, key):
    raw = b.read_bytes(b.safe_path(root,base/"recovery"/"recovery.json"))
    expected = {"schema":"av_acquisition_recovery_v1","acquisition_key":key,
                "prior_files":failed_snapshot(root,base,key)}
    s.need(raw==b.json_bytes(expected),"AV_RECOVERY_PRIOR_EVIDENCE_CHANGED")


def verify(root,key):
    root,base,obj = load(root,key)
    selected = receipt_base(root,base)
    s.need(selected is not None,"AV_ACQUISITION_RECEIPT_MISSING")
    if selected!=base:
        verify_recovery_link(root,base,key)
    diagnostics = download_result(root,selected)
    if selected!=base or diagnostics is not None:
        s.need(diagnostics is not None and diagnostics["status"]=="EXITED"
               and type(diagnostics["returncode"]) is int and diagnostics["returncode"]==0,
               "AV_DOWNLOAD_DIAGNOSTICS_CHANGED")
    raw = b.read_bytes(b.safe_path(root,selected/"receipt.json"))
    actual = receipt(root,selected,obj,key)
    s.need(raw==b.json_bytes(actual),"AV_ACQUISITION_RECEIPT_CHANGED")
    return actual


def preflight(root, base, obj):
    s.need(obj["max_height"]<=s.NEW_YOUTUBE_MAX_HEIGHT,"AV_NEW_DOWNLOAD_HEIGHT_LIMIT")
    s.need(importlib.util.find_spec("yt_dlp") is not None,"AV_YTDLP_NOT_INSTALLED")
    ffmpeg = shutil.which("ffmpeg")
    s.need(ffmpeg is not None,"AV_FFMPEG_REQUIRED")
    # Conservative free-space estimate for input streams + mux output.
    s.need(shutil.disk_usage(b.safe_path(root,base)).free >= 2*obj["max_bytes"],
           "AV_DISK_HEADROOM")
    return ffmpeg


def download_once(root, base, obj, key, ffmpeg, *, recovery=False):
    cwd = b.safe_path(root,base)
    before = {"recovery.json"} if recovery else {"plan.json"}
    s.need({p.name for p in cwd.iterdir()}==before,"AV_ACQUISITION_UNSEALED_NO_REPLAY")
    intent = b.safe_path(root,base/"intent.json")
    with intent.open("xb") as handle:
        handle.write(b.json_bytes({"acquisition_key":key,"action":"ONE_EXPLICIT_DOWNLOAD_AND_NATIVE_MUX"}))
        handle.flush()
        b.os.fsync(handle.fileno())
    out_path = b.safe_path(root,base/"download-id.txt")
    err_path = b.safe_path(root,base/"download-stderr.txt")
    status,code = "NOT_STARTED",None
    try:
        with out_path.open("xb") as output, err_path.open("xb") as errors:
            try:
                proc = subprocess.run(command(obj,ffmpeg),cwd=cwd,stdin=subprocess.DEVNULL,
                                      stdout=output,stderr=errors,
                                      timeout=obj["timeout_seconds"],check=False)
                status,code = "EXITED",proc.returncode
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
                raise
            except OSError:
                status = "SPAWN_OR_IO_ERROR"
                raise
            except KeyboardInterrupt:
                status = "INTERRUPTED"
                raise
            finally:
                for handle in (output,errors):
                    handle.flush()
                    b.os.fsync(handle.fileno())
    finally:
        if out_path.is_file() and err_path.is_file():
            b.write_once(root,base/"download-result.json",b.json_bytes({
                "schema":"av_download_result_v1","status":status,"returncode":code,
                "stderr_sha256":b.sha(err_path),"stderr_bytes":err_path.stat().st_size,
                "stdout_sha256":b.sha(out_path),"stdout_bytes":out_path.stat().st_size}))
    s.need(code==0,"AV_DOWNLOAD_FAILED_NO_REPLAY")
    s.need({p.name for p in cwd.iterdir()}==before | {
        "intent.json","download-id.txt","download-stderr.txt","download-result.json","source.mp4"},
        "AV_DOWNLOAD_UNEXPECTED_ARTIFACTS")
    rec = receipt(root,base,obj,key)
    if recovery:
        verify_recovery_link(root,base.parent,key)
    b.write_once(root,base/"receipt.json",b.json_bytes(rec))
    return {"status":"ACQUISITION_RECEIPT_SEALED","receipt":verify(root,key),
            "new_network_download_performed":True,"model_requests":0}


def acquire(root,key,*,confirmed=False):
    root,base,obj = load(root,key)
    if receipt_base(root,base) is not None:
        result = verify(root,key)
        return {"status":"ACQUISITION_REUSED","receipt":result,
                "new_network_download_performed":False,"model_requests":0}
    s.need(confirmed is True,"AV_EXPLICIT_DOWNLOAD_CONSENT_REQUIRED")
    ffmpeg = preflight(root,base,obj)
    return download_once(root,base,obj,key,ffmpeg)


def recover(root,key,*,confirmed=False):
    """One separately approved recovery, never an automatic retry."""
    root,base,obj = load(root,key)
    s.need(confirmed is True,"AV_EXPLICIT_RECOVERY_CONSENT_REQUIRED")
    target = b.safe_path(root,base/"recovery")
    s.need(not target.exists(),"AV_RECOVERY_ALREADY_ATTEMPTED")
    prior = failed_snapshot(root,base,key)
    ffmpeg = preflight(root,base,obj)
    # Exclusive directory creation consumes the one recovery slot, even if
    # interrupted before the child starts. No original file is moved/deleted.
    try:
        target.mkdir()
    except FileExistsError:
        raise b.BatchError("AV_RECOVERY_ALREADY_ATTEMPTED") from None
    b.write_once(root,base/"recovery"/"recovery.json",b.json_bytes({
        "schema":"av_acquisition_recovery_v1","acquisition_key":key,"prior_files":prior}))
    verify_recovery_link(root,base,key)
    return download_once(root,base/"recovery",obj,key,ffmpeg,recovery=True)


def resolve(root,key,*,video):
    root,_,obj = load(root,key)
    s.need(s.video_id(video)==obj["video_id"],"AV_ACQUISITION_VIDEO_MISMATCH")
    rec = verify(root,key)
    asset = rec["asset"]
    return {"schema":s.SCHEMA,"kind":"ACQUIRED_YOUTUBE","video_id":obj["video_id"],
            "acquisition_key":key,"visual":asset,"speech":asset,
            "audio_status":"EMBEDDED_AUDIO","duration_ms":asset["metadata"]["duration_ms"],
            "max_bytes":obj["max_bytes"],"source_faithfulness_verified":False}
