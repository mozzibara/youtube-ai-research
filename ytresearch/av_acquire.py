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
        if b.safe_path(root,BASE/key/"receipt.json").exists():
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


def verify(root,key):
    root,base,obj = load(root,key)
    raw = b.read_bytes(b.safe_path(root,base/"receipt.json"))
    actual = receipt(root,base,obj,key)
    s.need(raw==b.json_bytes(actual),"AV_ACQUISITION_RECEIPT_CHANGED")
    return actual


def acquire(root,key,*,confirmed=False):
    root,base,obj = load(root,key)
    if b.safe_path(root,base/"receipt.json").exists():
        result = verify(root,key)
        return {"status":"ACQUISITION_REUSED","receipt":result,
                "new_network_download_performed":False,"model_requests":0}
    s.need(confirmed is True,"AV_EXPLICIT_DOWNLOAD_CONSENT_REQUIRED")
    # Legacy sealed receipts remain valid; unsealed >1080p plans cannot download.
    s.need(obj["max_height"]<=s.NEW_YOUTUBE_MAX_HEIGHT,"AV_NEW_DOWNLOAD_HEIGHT_LIMIT")
    s.need(importlib.util.find_spec("yt_dlp") is not None,"AV_YTDLP_NOT_INSTALLED")
    ffmpeg = shutil.which("ffmpeg")
    s.need(ffmpeg is not None,"AV_FFMPEG_REQUIRED")
    cwd = b.safe_path(root,base)
    # Conservative free-space estimate for input streams + mux output.
    # Not a filesystem quota, and concurrent writers can consume space.
    s.need(shutil.disk_usage(cwd).free >= 2*obj["max_bytes"],"AV_DISK_HEADROOM")
    s.need({p.name for p in cwd.iterdir()}=={"plan.json"},"AV_ACQUISITION_UNSEALED_NO_REPLAY")
    intent = b.safe_path(root,base/"intent.json")
    with intent.open("xb") as handle:
        handle.write(b.json_bytes({"acquisition_key":key,"action":"ONE_EXPLICIT_DOWNLOAD_AND_NATIVE_MUX"}))
        handle.flush()
        b.os.fsync(handle.fileno())
    with b.safe_path(root,base/"download-id.txt").open("xb") as output:
        proc = subprocess.run(command(obj,ffmpeg),cwd=cwd,stdin=subprocess.DEVNULL,
                              stdout=output,stderr=subprocess.DEVNULL,
                              timeout=obj["timeout_seconds"],check=False)
        output.flush()
        b.os.fsync(output.fileno())
    s.need(proc.returncode==0,"AV_DOWNLOAD_FAILED_NO_REPLAY")
    s.need({p.name for p in cwd.iterdir()}=={"plan.json","intent.json","download-id.txt","source.mp4"},
           "AV_DOWNLOAD_UNEXPECTED_ARTIFACTS")
    rec = receipt(root,base,obj,key)
    b.write_once(root,base/"receipt.json",b.json_bytes(rec))
    return {"status":"ACQUISITION_RECEIPT_SEALED","receipt":verify(root,key),
            "new_network_download_performed":True,"model_requests":0}


def resolve(root,key,*,video):
    root,_,obj = load(root,key)
    s.need(s.video_id(video)==obj["video_id"],"AV_ACQUISITION_VIDEO_MISMATCH")
    rec = verify(root,key)
    asset = rec["asset"]
    return {"schema":s.SCHEMA,"kind":"ACQUIRED_YOUTUBE","video_id":obj["video_id"],
            "acquisition_key":key,"visual":asset,"speech":asset,
            "audio_status":"EMBEDDED_AUDIO","duration_ms":asset["metadata"]["duration_ms"],
            "max_bytes":obj["max_bytes"],"source_faithfulness_verified":False}
