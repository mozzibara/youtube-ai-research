"""Explicit single-video media acquisition; never a model or approval route.

Offline plan is default. Actual network download requires a separate explicit
confirmation, uses an installed yt-dlp module, and is never retried by this
application. No browser cookies, user configuration, arbitrary arguments,
subtitle download or implicit provider call.
"""
from pathlib import Path
import importlib.util
import re
import subprocess
import sys

from . import research_batch as b
from . import transcript_workflow as w
from . import wp6_workspace as workspace
from .manual_verbatim import SINGLE_INPUT_CONTRACT

LIMIT = 250 * 1024 * 1024
TIMEOUT = 600


def plan(root, video):
    root = b.safe_root(root)
    vid = workspace.video_id(video)
    body = {"schema": "wp6_acquisition_v1", "video_id": vid,
            "format": "b[ext=mp4][height<=720]", "max_bytes": LIMIT, "timeout_seconds": TIMEOUT}
    raw = b.json_bytes(body)
    key = b.digest(raw)
    base = Path("data/wp6-acquisitions") / key
    b.write_once(root, base / "plan.json", raw)
    return {"status": "ACQUISITION_PLANNED_NO_NETWORK", "acquisition_sha256": key,
            "network_download_performed": False, "model_requests": 0,
            "live_execution_authorized": False}


def load(root, key):
    root = b.safe_root(root)
    if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{64}", key):
        raise b.BatchError("WP6_ACQUISITION_KEY_INVALID")
    base = Path("data/wp6-acquisitions") / key
    raw = b.read_bytes(b.safe_path(root, base / "plan.json"))
    obj = b.parse_json(raw)
    if (not isinstance(obj, dict) or b.digest(raw) != key or
            set(obj) != {"schema", "video_id", "format", "max_bytes", "timeout_seconds"} or
            obj["schema"] != "wp6_acquisition_v1" or workspace.video_id(obj["video_id"]) != obj["video_id"]
            or obj["format"] != "b[ext=mp4][height<=720]" or obj["max_bytes"] != LIMIT
            or obj["timeout_seconds"] != TIMEOUT):
        raise b.BatchError("WP6_ACQUISITION_PLAN_INVALID")
    return root, base, obj


def command(vid):
    # Construct canonical URL only from validated ID; never accept user flags.
    if workspace.video_id(vid) != vid:
        raise b.BatchError("WP6_ACQUISITION_VIDEO_ID_REQUIRED")
    return [sys.executable, "-I", "-B", "-m", "yt_dlp", "--ignore-config",
            "--no-plugin-dirs", "--no-cache-dir", "--no-playlist", "--no-overwrites",
            "--no-continue", "--no-progress", "--quiet", "--no-simulate",
            "--retries", "0", "--fragment-retries", "0", "--socket-timeout", "20",
            "--max-filesize", str(LIMIT), "--match-filter", "!is_live",
            "-f", "b[ext=mp4][height<=720]", "-o", "source.%(ext)s",
            "--print", "after_move:%(id)s", "--", "https://www.youtube.com/watch?v=" + vid]


def validate_receipt(root, base, obj, key):
    raw = b.read_bytes(b.safe_path(root, base / "receipt.json"))
    rec = b.parse_json(raw)
    if (not isinstance(rec, dict) or set(rec) != {"acquisition_sha256", "manifest_sha256", "media_sha256",
                                                   "intent_sha256", "download_id_sha256"}
            or rec["acquisition_sha256"] != key):
        raise b.BatchError("WP6_ACQUISITION_RECEIPT_INVALID")
    intent = b.read_bytes(b.safe_path(root, base / "intent.json"))
    download_id = b.read_bytes(b.safe_path(root, base / "download-id.txt"), limit=128)
    expected_intent = b.json_bytes({"acquisition_sha256": key, "action": "ONE_EXPLICIT_NETWORK_DOWNLOAD"})
    if (intent != expected_intent or b.digest(intent) != rec["intent_sha256"]
            or download_id.strip() != obj["video_id"].encode("ascii")
            or b.digest(download_id) != rec["download_id_sha256"]):
        raise b.BatchError("WP6_ACQUISITION_EVIDENCE_CHANGED")
    mf = base / "manifest.json"
    if b.digest(b.read_bytes(b.safe_path(root, mf))) != rec["manifest_sha256"]:
        raise b.BatchError("WP6_ACQUISITION_MANIFEST_CHANGED")
    ctx = b.lecture_source_context(root, mf)
    if (ctx.video_id != obj["video_id"] or set(ctx.validated_assets) != {"primary_video"}
            or not 0 < ctx.validated_assets["primary_video"]["size_bytes"] <= LIMIT
            or ctx.validated_assets["primary_video"]["sha256"] != rec["media_sha256"]
            or ctx.found["primary_video"] != b.safe_path(root, base / "source.mp4")):
        raise b.BatchError("WP6_ACQUISITION_MEDIA_CHANGED")
    return {"status": "ACQUISITION_EXISTING_RECEIPT_REUSED", "acquisition_sha256": key,
            "manifest": mf.as_posix(), "network_download_performed": False,
            "model_requests": 0, "live_execution_authorized": False}


def acquire(root, key, *, confirmed=False):
    root, base, obj = load(root, key)
    if b.safe_path(root, base / "receipt.json").exists():
        return validate_receipt(root, base, obj, key)
    if confirmed is not True:
        raise b.BatchError("WP6_NETWORK_CONFIRMATION_REQUIRED")
    if importlib.util.find_spec("yt_dlp") is None:
        raise b.BatchError("WP6_YTDLP_NOT_INSTALLED")
    intent = b.safe_path(root, base / "intent.json")
    # Exclusive claim, not idempotent write_once: unresolved attempt is never retried.
    if any(b.safe_path(root, base / name).exists() for name in ("source.mp4", "manifest.json", "download-id.txt")):
        raise b.BatchError("WP6_ACQUISITION_EXISTING_UNSEALED_NO_REPLAY")
    intent_raw = b.json_bytes({"acquisition_sha256": key, "action": "ONE_EXPLICIT_NETWORK_DOWNLOAD"})
    with intent.open("xb") as f:
        f.write(intent_raw)
        f.flush()
        b.os.fsync(f.fileno())
    cwd = b.safe_path(root, base)
    output = b.safe_path(root, base / "download-id.txt")
    with output.open("xb") as f:
        result = subprocess.run(command(obj["video_id"]), cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=f, stderr=subprocess.DEVNULL, timeout=TIMEOUT, check=False)
        f.flush()
        b.os.fsync(f.fileno())
    download_id = b.read_bytes(output, limit=128)
    if result.returncode != 0 or download_id.strip() != obj["video_id"].encode("ascii"):
        raise b.BatchError("WP6_ACQUISITION_RESULT_UNVERIFIED_NO_REPLAY")
    media = b.safe_path(root, base / "source.mp4")
    if not media.is_file() or not 0 < media.stat().st_size <= LIMIT:
        raise b.BatchError("WP6_ACQUISITION_SIZE_INVALID_NO_REPLAY")
    video_ms, audio_ms = w.probe_source(media, "video"), w.probe_source(media, "audio")
    if abs(video_ms - audio_ms) > w.TOLERANCE_MS:
        raise b.BatchError("WP6_ACQUISITION_STREAM_MISMATCH")
    h = b.sha(media)
    manifest = b.json_bytes({"schema_version": SINGLE_INPUT_CONTRACT, "video_id": obj["video_id"],
                            "assets": {"primary_video": {"path": (base/"source.mp4").as_posix(),
                                       "size_bytes": media.stat().st_size, "sha256": h}}})
    b.write_once(root, base / "manifest.json", manifest)
    b.lecture_source_context(root, base / "manifest.json")
    b.write_once(root, base / "receipt.json", b.json_bytes({"acquisition_sha256": key,
                 "manifest_sha256": b.digest(manifest), "media_sha256": h,
                 "intent_sha256": b.digest(intent_raw), "download_id_sha256": b.digest(download_id)}))
    return {**validate_receipt(root, base, obj, key), "status": "ACQUISITION_RECEIPT_CREATED",
            "network_download_performed": True}
