"""Explicit, separately consented high-resolution acquisition and receipt.

No model/AGY/ACP route. No implicit network on planning, resolving or reuse.
Download uses installed yt-dlp and its native FFmpeg stream-copy merge.
"""
from __future__ import annotations

import importlib.util
from contextlib import contextmanager
import os
import stat
import struct
import tempfile
from pathlib import Path
import re
import shutil
import subprocess
import sys

from . import av_source as s, research_batch as b

SCHEMA = "av_acquisition_v2"
BASE = Path("av-acq")

AUTH_PATH_ENV = "YTR_YOUTUBE_AUTH_SESSION_PATH"
AUTH_ERRORS = frozenset({
    "YOUTUBE_AUTH_REQUIRED", "YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE",
    "YOUTUBE_AUTH_CREDENTIAL_INVALID", "YOUTUBE_METADATA_NETWORK_FAILED",
    "YOUTUBE_METADATA_TIMEOUT", "YOUTUBE_METADATA_COMMAND_FAILED",
    "YOUTUBE_METADATA_RESPONSE_INVALID", "YOUTUBE_METADATA_CONTRACT_FAILED",
    "VIDEO_DURATION_LIMIT", "ENGINE_INDEX_PERMISSION", "PRECHECK_PIN_FAILED",
    "PRECHECK_FAILED", "ACQUISITION_PLAN_FAILED", "SOURCE_DOWNLOAD_FAILED",
    "SOURCE_DOWNLOAD_AUTH_REQUIRED", "SOURCE_DOWNLOAD_TIMEOUT",
    "SOURCE_VERIFY_FAILED", "CHUNK_PREPARE_FAILED", "PLAN_REGISTER_FAILED",
    "DISK_SPACE_BLOCKED", "LOW_MEMORY_HEADROOM_BLOCKED", "EXISTING_JOB_REVIEW_REQUIRED"
})


class YouTubeInputError(ValueError):
    """Only stable public codes, never credential values or raw output."""
    def __init__(self, code):
        super().__init__(code if code in AUTH_ERRORS else "YOUTUBE_METADATA_COMMAND_FAILED")


def metadata_error(stderr):
    s = stderr[:65536].decode("utf-8", "replace").lower()
    if any(x in s for x in ("sign in to confirm", "not a bot", "login required",
                            "cookies are no longer valid", "login is required")):
        return "YOUTUBE_AUTH_REQUIRED"
    if any(x in s for x in ("http error", "timed out", "connection reset",
                            "temporary failure in name resolution")):
        return "YOUTUBE_METADATA_NETWORK_FAILED"
    return "YOUTUBE_METADATA_COMMAND_FAILED"


def validate_cookie_bytes(raw):
    from .web.credential_files import validate_bytes
    try:
        validate_bytes(raw)
    except ValueError:
        raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_INVALID") from None


def _service_credential_permissions(fd, st):
    # Legacy owner-only files remain valid. On systemd 254+, a root-owned
    # credential may use a named-user ACL; its read mask appears as mode 0440.
    if not st.st_mode & 0o077:
        return True
    uid = os.geteuid()
    if st.st_uid != 0 or uid == 0 or stat.S_IMODE(st.st_mode) != 0o440:
        return False
    # Linux POSIX ACL xattr v2: owner r, this UID r, group none,
    # mask r, other none. Reject missing, extra or broader ACL entries.
    expected = struct.pack("<I", 2) + b"".join(
        struct.pack("<HHI", tag, perm, ident)
        for tag, perm, ident in ((1, 4, 0xffffffff), (2, 4, uid),
                                 (4, 0, 0xffffffff), (16, 4, 0xffffffff),
                                 (32, 0, 0xffffffff)))
    try:
        return (bool(os.fstatvfs(fd).f_flag & os.ST_RDONLY)
                and os.getxattr(fd, "system.posix_acl_access") == expected)
    except OSError:
        return False


def read_service_credential():
    # systemd LoadCredential supplies an owner-authorized read-only file.
    # Never search browser profiles, prompt for credentials or read a user URL.
    root = os.environ.get("CREDENTIALS_DIRECTORY")
    if sys.platform != "linux" or not root or not Path(root).is_absolute():
        raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE")
    path = Path(root) / "ytr-youtube-cookies"
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            st = os.fstat(handle.fileno())
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                    or st.st_uid not in (0, os.geteuid())
                    or not _service_credential_permissions(handle.fileno(), st)
                    or not 0 < st.st_size <= 1024**2):
                raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_INVALID")
            raw = handle.read(1024**2 + 1)
            if len(raw) != st.st_size:
                raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_INVALID")
    except OSError:
        raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE") from None
    validate_cookie_bytes(raw)
    return raw


@contextmanager
def youtube_auth_session(mode):
    if mode == "anonymous":
        yield None
        return
    if mode != "owner_cookie":
        raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_INVALID")
    raw = read_service_credential()
    # yt-dlp may update its cookie jar. Use one ephemeral writable copy
    # for metadata and download; never modify the original credential.
    with tempfile.TemporaryDirectory(prefix="ytr-auth-") as folder:
        path = Path(folder) / "session.txt"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
        del raw
        yield str(path)


def auth_arguments(path):
    if path is None:
        return []
    try:
        p = Path(path)
        st = p.lstat()
        parent = p.parent.lstat()
        if (sys.platform != "linux" or not p.is_absolute()
                or p.resolve() != p or p.name != "session.txt"
                or not p.parent.name.startswith("ytr-auth-")
                or not stat.S_ISDIR(parent.st_mode)
                or parent.st_uid != os.geteuid() or parent.st_mode & 0o077
                or not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                or st.st_uid != os.geteuid() or st.st_mode & 0o077
                or not 0 < st.st_size <= 1024**2):
            raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_INVALID")
    except OSError:
        raise YouTubeInputError("YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE") from None
    return ["--cookies", str(p)]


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


def command(obj, ffmpeg, *, auth_file=None):
    # A combined native MP4 is a declared format-selection alternative,
    # not a second download attempt or a re-encode. No arbitrary flags.
    h, low = obj["max_height"],obj["min_height"]
    filt = "[height<=%d][height>=%d]" % (h,low)
    fmt = "bv[ext=mp4]"+filt+"+ba[ext=m4a]/b[ext=mp4]"+filt
    return [sys.executable,"-I","-B","-m","yt_dlp",
            "--ignore-config","--no-plugin-dirs","--no-cache-dir","--no-playlist",
            *auth_arguments(auth_file),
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
                auth_file = os.environ.get(AUTH_PATH_ENV)
                if auth_file is None:
                    proc = subprocess.run(command(obj,ffmpeg),cwd=cwd,stdin=subprocess.DEVNULL,
                                          stdout=output,stderr=errors,
                                          timeout=obj["timeout_seconds"],check=False)
                else:
                    # In authenticated mode do not retain raw downloader logs.
                    # Output receipt still requires exact ID and numeric duration.
                    with tempfile.TemporaryFile() as private_out, tempfile.TemporaryFile() as private_err:
                        try:
                            proc = subprocess.run(command(obj,ffmpeg,auth_file=auth_file),
                                cwd=cwd,stdin=subprocess.DEVNULL,stdout=private_out,
                                stderr=private_err,timeout=obj["timeout_seconds"],check=False)
                        finally:
                            private_out.seek(0)
                            lines = private_out.read(257).splitlines()
                            if (len(lines)==2 and lines[0]==obj["video_id"].encode("ascii")
                                    and re.fullmatch(rb"[0-9]{1,10}(?:\.[0-9]{1,9})?", lines[1])):
                                output.write(b"\n".join(lines)+b"\n")
                            private_err.seek(0)
                            raw = private_err.read(65536)
                            if raw:
                                errors.write((metadata_error(raw)+"\n").encode("ascii"))
                status,code = "EXITED",proc.returncode
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
                if os.environ.get(AUTH_PATH_ENV) is not None:
                    raise YouTubeInputError("SOURCE_DOWNLOAD_TIMEOUT") from None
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
    if code and os.environ.get(AUTH_PATH_ENV) is not None:
        safe = err_path.read_bytes()[:65536]
        if safe == b"YOUTUBE_AUTH_REQUIRED\n":
            raise YouTubeInputError("SOURCE_DOWNLOAD_AUTH_REQUIRED")
        raise YouTubeInputError("SOURCE_DOWNLOAD_FAILED")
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
