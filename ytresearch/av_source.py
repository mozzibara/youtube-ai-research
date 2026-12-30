"""Versioned local audiovisual source and acquisition planning (no download)."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import re

from . import research_batch as b
from .wp6_workspace import video_id

MAX_BYTES = 8 * 1024**3
MAX_MS = 24 * 3600 * 1000
MAX_PIXELS = 4096 * 2160
NEW_YOUTUBE_MAX_HEIGHT = 1080
LOW_MEMORY_PROFILES = ("low_memory_v1", "low_memory_v2")
SCHEMA = "av_source_v1"


def need(ok, code):
    if not ok:
        raise b.BatchError(code)


def integer(value, low, high, code):
    need(type(value) is int and low <= value <= high, code)
    return value


def ms(pts, time_base):
    need(pts is not None and time_base is not None, "AV_TIME_UNAVAILABLE")
    return int(Fraction(pts) * Fraction(time_base) * 1000)


def inspect(root, relative, max_bytes=MAX_BYTES):
    """Read one explicitly selected local MP4; no external URL demux."""
    import av
    path = b.safe_path(root, relative)
    need(path.suffix.lower() == ".mp4" and path.is_file(), "AV_LOCAL_MP4_REQUIRED")
    size = path.stat().st_size
    integer(size, 1, max_bytes, "AV_SOURCE_SIZE")
    h = b.sha(path)
    with path.open("rb") as handle, av.open(
        handle, mode="r", format="mov",
        options={"enable_drefs": "0", "use_absolute_path": "0",
                 "protocol_whitelist": "file,pipe"}
    ) as c:
        need(len(c.streams.video) == 1 and len(c.streams.audio) <= 1,
             "AV_STREAM_SELECTION_REQUIRED")
        v = c.streams.video[0]
        width, height = v.codec_context.width, v.codec_context.height
        need(0 < width * height <= MAX_PIXELS, "AV_SOURCE_RESOLUTION_LIMIT")
        duration = integer(ms(v.duration, v.time_base), 1, MAX_MS, "AV_DURATION_LIMIT")
        start = ms(v.start_time, v.time_base)
        audio = None
        if c.streams.audio:
            a = c.streams.audio[0]
            audio = {"start_ms": ms(a.start_time, a.time_base) - start,
                     "duration_ms": integer(ms(a.duration, a.time_base), 1, MAX_MS,
                                            "AV_AUDIO_DURATION_LIMIT"),
                     "codec": a.codec_context.name}
        meta = {"width": width, "height": height, "duration_ms": duration,
                "start_ms": start, "time_base": str(v.time_base),
                "average_rate": str(v.average_rate) if v.average_rate else None,
                "video_codec": v.codec_context.name, "audio": audio}
    need(path.stat().st_size == size and b.sha(path) == h, "AV_SOURCE_CHANGED")
    return {"path": path.relative_to(b.safe_root(root)).as_posix(),
            "sha256": h, "size_bytes": size, "metadata": meta}


def cache_entry(root, item, max_bytes):
    need(isinstance(item, dict) and isinstance(item.get("cached_path"), str),
         "AV_CACHE_ENTRY_INVALID")
    path = Path(item["cached_path"])
    if path.is_absolute():
        need(path.is_relative_to(root), "AV_CACHE_OUTSIDE_ROOT")
        path = path.relative_to(root)
    asset = inspect(root, path, max_bytes)
    need(asset["sha256"] == item.get("sha256") and
         asset["size_bytes"] == item.get("size_bytes"), "AV_CACHE_CHANGED")
    return asset


def resolve(root, *, local_media=None, video=None, max_bytes=MAX_BYTES):
    root = b.safe_root(root)
    integer(max_bytes, 1, MAX_BYTES, "AV_SOURCE_BUDGET")
    need((local_media is None) != (video is None), "AV_INPUT_SCOPE")
    if video is None:
        asset = inspect(root, local_media, max_bytes)
        vid, kind = None, "LOCAL_MP4"
        speech = asset if asset["metadata"]["audio"] else None
    else:
        vid = video_id(video)
        raw = b.read_bytes(b.safe_path(root, Path("data/videos") / vid / "media_cache.json"))
        obj = b.parse_json(raw)
        need(isinstance(obj, dict) and obj.get("schema_version") == 1
             and obj.get("video_id") == vid and isinstance(obj.get("assets"), dict),
             "AV_CACHE_MANIFEST_INVALID")
        assets = obj["assets"]
        # Prefer the manifest-pinned high-resolution video. Never silently
        # fall back to a lower-quality asset on invalid high-resolution bytes.
        key = "highres_video" if "highres_video" in assets else "video"
        asset = cache_entry(root, assets.get(key), max_bytes)
        speech = asset if asset["metadata"]["audio"] else None
        if speech is None and key == "highres_video" and "video" in assets:
            candidate = cache_entry(root, assets["video"], max_bytes)
            if candidate["metadata"]["audio"]:
                speech = candidate
        kind = "CACHED_YOUTUBE"
    need(asset["size_bytes"] + (speech["size_bytes"] if speech and speech != asset else 0)
         <= max_bytes, "AV_COMBINED_SOURCE_BUDGET")
    # Separate renditions are not assumed synchronized even if durations agree.
    audio_status = ("EMBEDDED_AUDIO" if speech == asset else
                    "SEPARATE_RENDITION_UNVERIFIED" if speech else
                    "NO_EMBEDDED_AUDIO_OR_UNSUPPORTED_SIDECAR" if video else "NO_AUDIO_STREAM")
    return {"schema": SCHEMA, "kind": kind, "video_id": vid,
            "visual": asset, "speech": speech, "audio_status": audio_status,
            "duration_ms": asset["metadata"]["duration_ms"], "max_bytes": max_bytes,
            "source_faithfulness_verified": False}


def recheck(root, doc):
    need(isinstance(doc, dict) and doc.get("schema") == SCHEMA, "AV_SOURCE_SCHEMA")
    if doc["kind"] == "ACQUIRED_YOUTUBE":
        from . import av_acquire
        actual = av_acquire.resolve(root, doc["acquisition_key"], video=doc["video_id"])
    elif doc["kind"] == "LOCAL_MP4":
        actual = resolve(root, local_media=doc["visual"]["path"], max_bytes=doc["max_bytes"])
    else:
        actual = resolve(root, video=doc["video_id"], max_bytes=doc["max_bytes"])
    need(actual == doc, "AV_SOURCE_MANIFEST_CHANGED")
    return actual


def acquisition_plan(video, *, max_bytes=MAX_BYTES, max_height=NEW_YOUTUBE_MAX_HEIGHT, timeout_seconds=3600):
    """Offline proposal only. No executable downloader or implicit consent."""
    vid = video_id(video)
    integer(max_bytes, 1, MAX_BYTES, "AV_SOURCE_BUDGET")
    integer(max_height, 1, 2160, "AV_HEIGHT_BUDGET")
    integer(timeout_seconds, 1, 7200, "AV_TIMEOUT_BUDGET")
    return {"schema": "av_acquisition_proposal_v1", "video_id": vid,
            "max_total_bytes": max_bytes, "max_height": max_height,
            "timeout_seconds": timeout_seconds,
            "prefer_separate_native_streams": True, "allow_quality_loss": False,
            "network_download_performed": False, "requires_explicit_download_consent": True,
            "model_requests": 0, "live_execution_authorized": False}
