"""Measure the low-memory product path on synthetic media. No network, no AGY.

The last stdout line is one JSON object. It is evidence only for the host that
ran it. The caller owns the empty --work folder and removes it afterwards.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
from ytresearch import av_product as product, av_source as source, research_batch as b
from . import archive

PROFILE = "low_memory_v2"
# A broken or misaligned clip scores far below this. It is not a quality goal.
SSIM_FLOOR = 0.5
STEP = 10_000


def ffmpeg(*args, log="error"):
    done = subprocess.run([shutil.which("ffmpeg"), "-hide_banner", "-loglevel", log, "-nostdin", "-y",
                           *map(str, args)], check=True, capture_output=True, timeout=7200)
    return done.stderr.decode("utf-8", "replace")


def synthesize(folder, seconds, size):
    """A 1080p30 MP4 close to, and never above, the requested size."""
    audio = 128_000
    rate = max(100_000, int(size * 0.97 * 8 / seconds) - audio)
    part, target = folder / "part.mp4", folder / "synthetic.mp4"
    # One short constant-rate segment is repeated without another encode.
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30", "-t", min(20, seconds), "-an",
           "-c:v", "libx264", "-preset", "ultrafast", "-threads", 2, "-bf", 0, "-g", 60, "-pix_fmt", "yuv420p",
           "-b:v", rate, "-minrate", rate, "-maxrate", rate, "-bufsize", rate, "-x264-params", "nal-hrd=cbr", part)
    ffmpeg("-stream_loop", -1, "-i", part, "-f", "lavfi", "-i", "sine=frequency=440", "-map", "0:v:0",
           "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", audio, "-t", seconds, target)
    part.unlink()
    source.need(target.stat().st_size <= size, "SYNTHETIC_SOURCE_SIZE")
    return target.name


def similarity(original, clip, chunk):
    text = ffmpeg("-threads", 1, "-ss", chunk["start_ms"] / 1000, "-t", chunk["duration_ms"] / 1000, "-i", original,
                  "-threads", 1, "-i", clip, "-filter_threads", 1, "-lavfi",
                  "[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]ssim", "-f", "null", "-",
                  log="info")
    return float(re.findall(r"SSIM .*All:([0-9.]+)", text)[-1])


def answer(duration):
    """A made-up response, so that the export has text and frames to handle."""
    spans = [(i, min(i + STEP, duration)) for i in range(0, duration, STEP)]
    return b.json_bytes({
        "status": "COMPLETE", "limitations": ["synthetic resource check"],
        "speech_events": [{"start_ms": x, "end_ms": y, "state": "SPEECH", "text": "synthetic speech",
                           "precision_ms": 100} for x, y in spans],
        "visual_events": [{"start_ms": x, "end_ms": y, "precision_ms": 100, "text": "synthetic frame",
                           "expected": {}} for x, y in spans]})


class DiskPeak(threading.Thread):
    def __init__(self, folder):
        super().__init__(daemon=True)
        self.folder, self.peak, self.done = folder, 0, threading.Event()

    def sample(self):
        total = 0
        for path in self.folder.rglob("*"):
            try:
                total += path.stat().st_size if path.is_file() else 0
            except OSError:
                pass
        self.peak = max(self.peak, total)

    def run(self):
        while not self.done.wait(0.5):
            self.sample()


def measure(work, seconds, mib):
    source.need(1 <= seconds <= 1800 and 1 <= mib <= 2048, "INVALID_MEASUREMENT_BOUNDS")
    source.need(work.is_absolute() and work.is_dir() and not any(work.iterdir()), "EMPTY_WORK_FOLDER_REQUIRED")
    source.need(shutil.which("ffmpeg") is not None, "FFMPEG_REQUIRED")
    os.environ["YTR_ENGINE_PROFILE"] = PROFILE
    root, originals, archives = (work / x for x in ("local", "source", "archives"))
    for folder in (root, originals, archives):
        folder.mkdir()
    begin, disk = time.monotonic(), DiskPeak(work)
    disk.start()
    try:
        name = synthesize(originals, seconds, mib * 1024**2)
        doc = source.resolve(originals, local_media=name)
        mark = time.time()
        plan = product.manual_prepare(root, originals, doc)
        chunks = []
        for chunk in plan["chunks"]:
            clip = b.safe_path(root, chunk["media"])
            finished = clip.stat().st_mtime
            chunks.append({"index": chunk["index"], "size_bytes": chunk["media_size_bytes"],
                           "elapsed_s": round(max(finished - mark, 0.001), 3)})
            mark = finished
        for row, chunk in zip(chunks, plan["chunks"]):
            row["ssim"] = similarity(originals / name, b.safe_path(root, chunk["media"]), chunk)
            source.need(row["ssim"] > SSIM_FLOOR, "CLIP_DOES_NOT_MATCH_SOURCE")
            b.write_once(root, Path(chunk["response"]), answer(chunk["duration_ms"]))
        started = time.monotonic()
        result = product.manual_export(root, plan["job_id"])
        packed = archive.package(root, Path(result["output_path"]), plan["job_id"], archives)
        exported = round(time.monotonic() - started, 3)
        disk.sample()
    finally:
        disk.done.set()
        disk.join()
    return {"status": "PASS", "profile": PROFILE, "synthetic": True, "model_requests": 0,
            "duration_ms": doc["duration_ms"], "source_bytes": doc["visual"]["size_bytes"], "chunks": chunks,
            "export": {"size_bytes": packed["size_bytes"], "images": packed["image_count"], "elapsed_s": exported},
            "disk_peak_bytes": disk.peak, "elapsed_s": round(time.monotonic() - begin, 3)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="existing empty absolute folder")
    parser.add_argument("--duration-s", type=int, required=True)
    parser.add_argument("--size-mib", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        out = measure(args.work, args.duration_s, args.size_mib)
    except Exception as exc:
        out = {"status": "FAIL", "error": b.public_error_code(exc)}
    print(json.dumps(out), flush=True)
    return 0 if out["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
