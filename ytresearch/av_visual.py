"""Bounded local full-frame change scan; original-resolution PNG evidence."""
from __future__ import annotations

from fractions import Fraction
from io import BytesIO
from pathlib import Path
import time

from . import research_batch as b
from . import av_source as s

MAX_RETAINED = 3000
MAX_DECODED = 1_000_000
MAX_PNG_BYTES = 512 * 1024**2


def signature(image):
    return tuple(image.convert("L").resize((96, 54)).getdata())


def changed(a, z, threshold=12):
    """Tile mean difference: small local changes need not alter whole frame."""
    if a is None:
        return True
    for y in range(0, 54, 6):
        for x in range(0, 96, 8):
            delta = sum(abs(a[j*96+i] - z[j*96+i])
                        for j in range(y, y+6) for i in range(x, x+8))
            if delta >= threshold * 48:
                return True
    return False


def scan(root, source_root, doc, base, *, sample_ms=1000, max_frames=MAX_RETAINED,
         max_decoded=MAX_DECODED, max_bytes=MAX_PNG_BYTES, timeout_seconds=600):
    import av
    s.recheck(source_root, doc)
    s.integer(sample_ms, 100, 10000, "AV_SAMPLE_INTERVAL")
    s.integer(max_frames, 1, MAX_RETAINED, "AV_FRAME_BUDGET")
    s.integer(max_decoded, 1, MAX_DECODED, "AV_DECODE_BUDGET")
    s.integer(max_bytes, 1, MAX_PNG_BYTES, "AV_EVIDENCE_BUDGET")
    s.integer(timeout_seconds, 1, 3600, "AV_SCAN_TIMEOUT")
    asset = doc["visual"]
    path = b.safe_path(source_root, asset["path"])
    duration = doc["duration_ms"]
    frames, gaps = [], []
    decoded, total_bytes = 0, 0
    prior = None
    retained_sig = None
    last_retained = -sample_ms
    last_time = None
    max_gap = 0
    deadline = time.monotonic() + timeout_seconds
    policy = {"sample_ms": sample_ms, "max_frames": max_frames,
              "max_decoded": max_decoded, "max_bytes": max_bytes,
              "timeout_seconds": timeout_seconds, "tile_threshold": 12}

    def retain(state, reason):
        nonlocal total_bytes, last_retained, retained_sig
        ts, pts, image, sig = state
        if frames and frames[-1]["time_ms"] == ts:
            return
        s.need(len(frames) < max_frames, "AV_RETAINED_FRAME_LIMIT")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        raw = buffer.getvalue()
        total_bytes += len(raw)
        s.need(total_bytes <= max_bytes, "AV_EVIDENCE_BYTE_LIMIT")
        name = "f%06d.png" % (len(frames)+1)
        b.write_once(root, base / "frames" / name, raw)
        frames.append({"id": name[:-4], "time_ms": ts, "pts": pts,
                       "sha256": b.digest(raw), "size_bytes": len(raw),
                       "width": image.width, "height": image.height,
                       "reason": reason, "path": "frames/" + name})
        last_retained, retained_sig = ts, sig

    with path.open("rb") as handle, av.open(
        handle, mode="r", format="mov",
        options={"enable_drefs": "0", "use_absolute_path": "0",
                 "protocol_whitelist": "file,pipe"}
    ) as c:
        stream = c.streams.video[0]
        for frame in c.decode(stream):
            decoded += 1
            s.need(decoded <= max_decoded and time.monotonic() <= deadline, "AV_DECODE_LIMIT")
            s.need(frame.pts is not None and frame.time_base is not None, "AV_FRAME_PTS_MISSING")
            ts = s.ms(frame.pts, frame.time_base) - asset["metadata"]["start_ms"]
            # Millisecond ties are possible at very high frame rates; fail
            # closed rather than silently collapse distinct observations.
            s.need(0 <= ts < duration and (last_time is None or ts > last_time),
                   "AV_FRAME_TIME_INVALID")
            if last_time is None and ts > 0:
                gaps.append([0, ts])
            if last_time is not None:
                delta = ts-last_time
                max_gap = max(max_gap, delta)
                if delta > sample_ms:
                    gaps.append([last_time, ts])
            s.need(0 < frame.width * frame.height <= s.MAX_PIXELS, "AV_FRAME_RESOLUTION")
            image = frame.to_image()
            sig = signature(image)
            state = (ts, frame.pts, image, sig)
            transition = changed(retained_sig, sig)
            if transition or ts-last_retained >= sample_ms:
                if transition and prior is not None:
                    retain(prior, "BEFORE_CHANGE")
                retain(state, "CHANGE" if transition else "PERIODIC")
            prior, last_time = state, ts
    s.need(prior is not None, "AV_NO_DECODED_FRAMES")
    retain(prior, "LAST")
    if duration-last_time > sample_ms:
        gaps.append([last_time, duration])
    s.recheck(source_root, doc)
    return {"schema": "av_visual_index_v1", "source_sha256": asset["sha256"],
            "duration_ms": duration, "policy": policy, "frames": frames,
            "decoded_frames": decoded, "last_decoded_ms": last_time,
            "max_interframe_gap_ms": max_gap, "timing_gaps_over_policy": gaps,
            "retained_bytes": total_bytes, "visual_completeness_verified": False,
            "decode_completed": True}


def verify(root, base, index, doc):
    s.need(index["schema"] == "av_visual_index_v1" and
           index["source_sha256"] == doc["visual"]["sha256"] and
           index["duration_ms"] == doc["duration_ms"], "AV_INDEX_SOURCE_MISMATCH")
    last = -1
    for i, frame in enumerate(index["frames"], 1):
        name = "f%06d" % i
        s.need(frame["id"] == name and frame["path"] == "frames/" + name + ".png"
               and last < frame["time_ms"] < doc["duration_ms"], "AV_INDEX_FRAME_INVALID")
        path = b.safe_path(root, base / frame["path"])
        s.need(path.is_file() and path.stat().st_size == frame["size_bytes"]
               and b.sha(path) == frame["sha256"], "AV_FRAME_CHANGED")
        last = frame["time_ms"]
    s.need(bool(index["frames"]), "AV_EMPTY_INDEX")
    return index
