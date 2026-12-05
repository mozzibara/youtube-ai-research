"""WP4 offline full-span transcription planning and archived capture assembly.

No provider invocation, download, GUI launch, or retry submission is exposed.
The existing research_batch owns per-clip capture and reservation semantics.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from . import research_batch as b

SCHEMA = "wp4_physical_transcript_v1"
PROFILES = {"efficiency": 300000, "quality": 120000}
MODELS = (b.LENGTH_MODEL, "gemini-4-argon-high", "gemini-4-carbon-high")
MAX_DURATION_MS = 24 * 60 * 60 * 1000
MAX_CHUNKS = 720
ENCODING = "H264_640x360_1FPS_AAC_16000_MONO_64K_V1"
TOLERANCE_MS = 1100
AUDIO_TOLERANCE_MS = 150
MIN_TAIL_MS = 1000


def duration_ms(value):
    try:
        d = Decimal(str(value))
        if not d.is_finite() or not 0 < d <= MAX_DURATION_MS / 1000:
            raise ValueError
        return int((d * 1000).to_integral_value(rounding=ROUND_CEILING))
    except (InvalidOperation, ValueError, TypeError, OverflowError):
        raise b.BatchError("WP4_DURATION_INVALID") from None


def seconds(ms):
    return f"{ms // 1000}.{ms % 1000:03d}"


def windows(duration, profile):
    if type(duration) is not int or not 0 < duration <= MAX_DURATION_MS or profile not in PROFILES:
        raise b.BatchError("WP4_WINDOW_INPUT_INVALID")
    size = PROFILES[profile]
    spans = [{"index": i, "start_ms": start, "end_ms": min(start + size, duration)}
             for i, start in enumerate(range(0, duration, size), 1)]
    if len(spans) > MAX_CHUNKS:
        raise b.BatchError("WP4_CHUNK_LIMIT")
    # A subsecond final tail can lose its sole video frame at 1 fps.
    # Shift only the last internal boundary; preserve the count, duration,
    # zero overlap and maximum configured chunk length.
    if len(spans) > 1 and spans[-1]["end_ms"] - spans[-1]["start_ms"] < MIN_TAIL_MS:
        boundary = duration - MIN_TAIL_MS
        spans[-2]["end_ms"] = boundary
        spans[-1]["start_ms"] = boundary
    return spans


def probe_source(path, kind):
    """Local ffprobe only; use explicit stream duration, fail closed if absent."""
    exe = shutil.which("ffprobe")
    if not exe:
        raise b.BatchError("FFPROBE_REQUIRED")
    proc = subprocess.run([exe, "-v", "error", "-protocol_whitelist", "file,pipe", "-show_streams", "-show_format",
                           "-of", "json", str(path)], capture_output=True, timeout=30, check=True)
    data = b.parse_json(proc.stdout)
    if not isinstance(data, dict) or not isinstance(data.get("streams"), list):
        raise b.BatchError("WP4_SOURCE_STREAMS_INVALID")
    streams = [s for s in data["streams"] if s.get("codec_type") == kind]
    if len(streams) != 1:
        raise b.BatchError("WP4_SOURCE_SINGLE_STREAM_REQUIRED")
    stream = streams[0]
    start = stream.get("start_time")
    try:
        origin = Decimal(str(start))
        if not origin.is_finite() or abs(origin) > Decimal("0.100"):
            raise ValueError
    except (InvalidOperation, ValueError, TypeError):
        raise b.BatchError("WP4_SOURCE_TIMELINE_ORIGIN_UNVERIFIED") from None
    return duration_ms(stream.get("duration"))


def source_info(source_root, manifest):
    ctx = b.lecture_source_context(source_root, manifest)
    video = probe_source(ctx.found["primary_video"], "video")
    audio = probe_source(ctx.found.get("audio", ctx.found["primary_video"]), "audio")
    if abs(video - audio) > TOLERANCE_MS:
        raise b.BatchError("WP4_SOURCE_AV_DURATION_MISMATCH")
    # The requested span is the video stream duration, not a caption range.
    return ctx, video, audio


def make_plan(assets_sha, video_ms, audio_ms, profile, model, max_calls):
    if (not isinstance(assets_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", assets_sha)
            or model not in MODELS or type(audio_ms) is not int or not 0 < audio_ms <= MAX_DURATION_MS
            or type(video_ms) is not int or abs(video_ms - audio_ms) > TOLERANCE_MS):
        raise b.BatchError("WP4_PLAN_INPUT_INVALID")
    spans = windows(video_ms, profile)
    if type(max_calls) is not int or max_calls < len(spans) or max_calls > MAX_CHUNKS:
        raise b.BatchError("WP4_PRIMARY_BUDGET_INSUFFICIENT_OR_INVALID")
    return {"schema": SCHEMA, "source_assets_sha256": assets_sha, "duration_ms": video_ms,
            "audio_duration_ms": audio_ms, "profile": profile, "model": model,
            "effort": b.MODELS[model], "encoding": ENCODING, "overlap_ms": 0,
            "minimum_final_tail_ms": MIN_TAIL_MS, "audio_tolerance_ms": AUDIO_TOLERANCE_MS,
            "primary_call_slots": len(spans), "max_calls": max_calls,
            "retry_slots_authorized": 0, "live_execution_authorized": False,
            "prompt_sha256": b.digest(b.PROMPT.encode("utf-8")), "chunks": spans}


def plan_id(plan):
    return "wp4-" + b.digest(b.json_bytes(plan))


def base_for(pid):
    if not isinstance(pid, str) or not re.fullmatch(r"wp4-[a-f0-9]{64}", pid):
        raise b.BatchError("WP4_PLAN_ID_INVALID")
    return Path("wp4-transcripts") / pid


def plan_run(root, source_root, manifest, profile, model, max_calls):
    root = b.safe_root(root)
    ctx, video, audio = source_info(source_root, manifest)
    plan = make_plan(b.digest(b.json_bytes(ctx.validated_assets)), video, audio,
                     profile, model, max_calls)
    pid = plan_id(plan)
    b.write_once(root, base_for(pid) / "plan.json", b.json_bytes(plan))
    return {"plan_id": pid, "plan": plan, "model_requests": 0}


def load(root, pid):
    root = b.safe_root(root)
    base = base_for(pid)
    plan = b.parse_json(b.read_bytes(b.safe_path(root, base / "plan.json")))
    if not isinstance(plan, dict) or plan_id(plan) != pid:
        raise b.BatchError("WP4_PLAN_IDENTITY_MISMATCH")
    expected = make_plan(plan["source_assets_sha256"], plan["duration_ms"], plan["audio_duration_ms"],
                         plan["profile"], plan["model"], plan["max_calls"])
    if plan != expected:
        raise b.BatchError("WP4_PLAN_CONTRACT_MISMATCH")
    return root, base, plan


def trial_for(pid, index):
    return f"wp4-{pid[4:28]}-{index:03d}"


def chunk_folder(base, window):
    return base / "chunks" / f'{window["index"]:04d}'


def encode_clip(ctx, window, dest):
    """Reuse the WP2 encoding profile, with millisecond physical windows."""
    exe = shutil.which("ffmpeg")
    if not exe:
        raise b.BatchError("FFMPEG_REQUIRED")
    start = seconds(window["start_ms"])
    length = seconds(window["end_ms"] - window["start_ms"])
    cmd = [exe, "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file,pipe", "-ss", start,
           "-i", str(ctx.found["primary_video"])]
    audio = ctx.found.get("audio")
    if audio is not None:
        cmd += ["-protocol_whitelist", "file,pipe", "-ss", start, "-i", str(audio)]
    cmd += ["-t", length, "-map", "0:v:0", "-map", "1:a:0" if audio is not None else "0:a:0",
            "-vf", "scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2,fps=1:round=up",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
            "-c:a", "aac", "-ar", "16000", "-ac", "1", "-b:a", "64k",
            "-movflags", "+faststart", str(dest)]
    subprocess.run(cmd, capture_output=True, timeout=240, check=True)


def validate_clip(path, window):
    meta = b.check_media(path)
    expected = window["end_ms"] - window["start_ms"]
    if abs(duration_ms(meta["duration_seconds"]) - expected) > TOLERANCE_MS:
        raise b.BatchError("WP4_CLIP_DURATION_MISMATCH")
    # Container duration alone can hide a truncated audio stream.
    a = probe_source(path, "audio")
    v = probe_source(path, "video")
    if abs(a - expected) > AUDIO_TOLERANCE_MS or abs(v - expected) > TOLERANCE_MS:
        raise b.BatchError("WP4_CLIP_STREAM_DURATION_MISMATCH")
    return meta


def verified_assets(ctx):
    for role, record in ctx.validated_assets.items():
        path = ctx.found[role]
        if path.stat().st_size != record["size_bytes"] or b.sha(path) != record["sha256"]:
            raise b.BatchError("WP4_SOURCE_ASSET_CHANGED")


def read_binding(root, base, pid, plan, window):
    folder = chunk_folder(base, window)
    path = b.safe_path(root, folder / "binding.json")
    if not path.exists():
        return None
    record = b.parse_json(b.read_bytes(path))
    if not isinstance(record, dict) or set(record) != {"plan_id", "window", "batch_id", "media_sha256"}:
        raise b.BatchError("WP4_BINDING_INVALID")
    if record["plan_id"] != pid or record["window"] != window:
        raise b.BatchError("WP4_BINDING_WINDOW_MISMATCH")
    _, batch_base, batch_plan = b.load_plan(root, record["batch_id"])
    if (batch_plan["trial"] != trial_for(pid, window["index"])
            or batch_plan["jobs"] != [{"id": "j01", "model": plan["model"], "effort": plan["effort"]}]
            or batch_plan["reference_kind"] != "UNVERIFIED" or batch_plan["reference_sha256"] is not None
            or batch_plan["media_sha256"] != record["media_sha256"]
            or abs(duration_ms(batch_plan["media"]["duration_seconds"]) -
                   (window["end_ms"] - window["start_ms"])) > TOLERANCE_MS):
        raise b.BatchError("WP4_BATCH_BINDING_MISMATCH")
    _, media = b.workspace(root, batch_base, batch_plan["jobs"][0], batch_plan)
    original = b.safe_path(root, folder / "sample.mp4")
    if not original.is_file() or b.sha(original) != record["media_sha256"] or b.sha(media) != record["media_sha256"]:
        raise b.BatchError("WP4_STAGED_MEDIA_CHANGED")
    clip = b.parse_json(b.read_bytes(b.safe_path(root, folder / "clip.json")))
    if clip != {"plan_id": pid, "window": window, "media_sha256": record["media_sha256"]}:
        raise b.BatchError("WP4_CLIP_RECEIPT_MISMATCH")
    return record, batch_base, batch_plan


def stage(root, pid, source_root, manifest, *, controller_locked=False):
    root, base, plan = load(root, pid)
    lock = b.safe_path(root, base / "stage.lock")
    with lock.open("xb") as handle:
        handle.write(b"WP4_OFFLINE_STAGE\n")
    try:
        ctx, video, audio = source_info(source_root, manifest)
        if (b.digest(b.json_bytes(ctx.validated_assets)) != plan["source_assets_sha256"]
                or video != plan["duration_ms"] or audio != plan["audio_duration_ms"]):
            raise b.BatchError("WP4_SOURCE_IDENTITY_CHANGED")
        generated = reused = 0
        for window in plan["chunks"]:
            if read_binding(root, base, pid, plan, window) is not None:
                reused += 1
                continue
            folder = chunk_folder(base, window)
            dest = b.safe_path(root, folder / "sample.mp4")
            receipt_path = b.safe_path(root, folder / "clip.json")
            if dest.exists() or receipt_path.exists():
                # A complete clip receipt can be reused after interruption.
                # A half-written/unreceipted clip never becomes trusted.
                if not dest.is_file() or not receipt_path.is_file():
                    raise b.BatchError("WP4_INCOMPLETE_CLIP_NO_OVERWRITE")
                receipt = b.parse_json(b.read_bytes(receipt_path))
                if receipt != {"plan_id": pid, "window": window, "media_sha256": b.sha(dest)}:
                    raise b.BatchError("WP4_CLIP_RECEIPT_MISMATCH")
                validate_clip(dest, window)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                    candidate = Path(tmp) / "sample.mp4"
                    encode_clip(ctx, window, candidate)
                    validate_clip(candidate, window)
                    verified_assets(ctx)
                    media_hash = b.sha(candidate)
                    b.copy_media(root, folder / "sample.mp4", candidate, media_hash)
                    b.write_once(root, folder / "clip.json", b.json_bytes({
                        "plan_id": pid, "window": window, "media_sha256": media_hash}))
                generated += 1
            verified_assets(ctx)
            media_hash = b.sha(dest)
            bid = b.prepare(root, folder / "sample.mp4", models=[plan["model"]],
                            trial=trial_for(pid, window["index"]))
            b.write_once(root, folder / "binding.json", b.json_bytes({
                "plan_id": pid, "window": window, "batch_id": bid, "media_sha256": media_hash}))
            read_binding(root, base, pid, plan, window)
        return {"plan_id": pid, "generated_clips": generated, "reused_bound_clips": reused,
                "model_requests": 0, "live_execution_authorized": False,
                "status": status(root, pid, controller_locked=controller_locked)}
    finally:
        lock.unlink()


def inspect(root, pid, *, controller_locked=False):
    root, base, plan = load(root, pid)
    rows, texts = [], []
    production_states = {}
    if b.safe_path(root, Path("wp4-production")).exists():
        from . import production_controller as production
        if controller_locked:
            # Internal callers already own the controller lock (WP6/CLI).
            # Do not recursively acquire an exclusive filesystem lock.
            lock = b.safe_path(root, Path("phase2-batches") / "live-controller.lock")
            if not lock.is_file():
                raise b.BatchError("WP4_PRODUCTION_LOCK_REQUIRED")
            policy, sha = production.load_policy(root)
            prod = production.summary(policy, sha, production.inventory(root, policy, sha))
        else:
            prod = production.inspect(root)
        production_states = {r["chunk_index"]: r for r in prod["states"]
                             if r["plan_id"] == pid}
    reserved = 0
    for window in plan["chunks"]:
        row = dict(window, state="NOT_STAGED", batch_id=None, reserved=False)
        text = None
        bound = read_binding(root, base, pid, plan, window)
        if bound is not None:
            record, batch_base, batch_plan = bound
            job = batch_plan["jobs"][0]
            result = b.report(root, record["batch_id"])["jobs"][0]
            row.update(batch_id=record["batch_id"], state=result["status"], reserved=result["claim_exists"])
            prod_row = production_states.get(window["index"], {})
            prod_state = prod_row.get("state")
            if prod_state == "CLOSED_UNSTARTED":
                row.update(state="CLOSED_UNSTARTED", production_state=prod_state)
                rows.append(row)
                texts.append(None)
                continue
            if prod_state == "REUSED_CAPTURE":
                _, source_base, source_plan = b.load_plan(root, prod_row["reused_from_batch_id"])
                if len(source_plan["jobs"]) != 1 or source_plan["media_sha256"] != batch_plan["media_sha256"]:
                    raise b.BatchError("WP5_REUSE_IDENTITY_MISMATCH")
                source_job = source_plan["jobs"][0]
                source_result = b.report(root, prod_row["reused_from_batch_id"])["jobs"][0]
                b.completed_live_job(root, source_base, source_job, source_result)
                raw = b.read_bytes(b.safe_path(root, source_base / source_job["id"] / "response.txt"))
                if b.digest(raw) != prod_row["response_sha256"]:
                    raise b.BatchError("WP5_REUSE_RESPONSE_CHANGED")
                response = b.validate_response(raw)
                if response["status"] != "COMPLETE":
                    raise b.BatchError("WP5_REUSE_INCOMPLETE")
                row.update(state="CAPTURED_REUSED_COMPLETE_SELF_REPORT", production_state=prod_state,
                           reserved=False, model_reported_status=response["status"],
                           signals=b.retry_quality(response), capture_source=source_result["capture_source"],
                           reused_from_batch_id=prod_row["reused_from_batch_id"],
                           response_sha256=b.digest(raw))
                rows.append(row)
                texts.append(response["transcript"])
                continue
            if prod_state in ("RESERVED_UNRESOLVED", "REVIEWED_FAILURE"):
                row.update(state=("BLOCKED_UNSETTLED_PRODUCTION_RESERVATION" if prod_state == "RESERVED_UNRESOLVED"
                                  else "REVIEWED_FAILURE_NO_RETRY"), reserved=True,
                           production_state=prod_state)
                reserved += 1
                rows.append(row)
                texts.append(None)
                continue
            claim = b.safe_path(root, batch_base / job["id"] / "claim.json")
            if result["claim_exists"]:
                if b.parse_json(b.read_bytes(claim)) != {"job": job, "reservation": "POSSIBLE_SUBMISSION"}:
                    raise b.BatchError("WP4_CLAIM_INVALID")
                reserved += 1
            if result["status"] == "CAPTURED":
                b.completed_live_job(root, batch_base, job, result)
                raw = b.read_bytes(b.safe_path(root, batch_base / job["id"] / "response.txt"))
                receipt = b.parse_json(b.read_bytes(b.safe_path(root, batch_base / job["id"] / "receipt.json")))
                if b.digest(raw) != receipt["response_sha256"]:
                    raise b.BatchError("WP4_CAPTURE_HASH_CHANGED")
                response = b.validate_response(raw)
                text = response["transcript"]
                row.update(model_reported_status=response["status"],
                           signals=b.retry_quality(response), capture_source=result["capture_source"],
                           response_sha256=b.digest(raw))
                row["state"] = ("CAPTURED_COMPLETE_SELF_REPORT" if response["status"] == "COMPLETE"
                                else "CAPTURED_PARTIAL_OR_UNAVAILABLE")
            elif result["status"] == "BLOCKED_UNSETTLED_CLAIM":
                row["recovery"] = "EXISTING_CLAIM_RECOVERY_ONLY_NO_RESUBMIT"
            elif result["status"] == "INVALID_CAPTURE":
                row["recovery"] = "INVALID_CAPTURE_REVIEW_REQUIRED_NO_RESUBMIT"
        rows.append(row)
        texts.append(text)
    if len({r["batch_id"] for r in rows if r["batch_id"] is not None}) != sum(r["batch_id"] is not None for r in rows):
        raise b.BatchError("WP4_DUPLICATE_BATCH_BINDING")
    if reserved > plan["max_calls"] or reserved > plan["primary_call_slots"]:
        raise b.BatchError("WP4_BUDGET_EXCEEDED")
    complete = sum(r["end_ms"] - r["start_ms"] for r in rows
                   if r["state"] in ("CAPTURED_COMPLETE_SELF_REPORT", "CAPTURED_REUSED_COMPLETE_SELF_REPORT"))
    captured = sum(r["end_ms"] - r["start_ms"] for r in rows
                   if r["state"].startswith("CAPTURED_"))
    return root, base, plan, rows, texts, {"plan_id": pid, "duration_ms": plan["duration_ms"],
            "staged_chunks": sum(r["batch_id"] is not None for r in rows),
            "planned_chunks": len(rows), "reserved_primary_calls": reserved,
            "max_calls": plan["max_calls"], "retry_slots_authorized": 0,
            "reused_chunks": sum(r["state"] == "CAPTURED_REUSED_COMPLETE_SELF_REPORT" for r in rows),
            "captured_span_ms": captured, "complete_self_report_span_ms": complete,
            "missing_or_noncomplete_span_ms": plan["duration_ms"] - complete,
            "all_chunks_complete_self_report": complete == plan["duration_ms"],
            "semantic_verification": False, "live_execution_authorized": False,
            "model_requests": 0, "chunks": rows}


def status(root, pid, *, controller_locked=False):
    return inspect(root, pid, controller_locked=controller_locked)[-1]


def schedule(root, pid, max_new_calls):
    """Read-only next-action proposal; never opens a lease or invokes AGY."""
    if type(max_new_calls) is not int or not 0 <= max_new_calls <= MAX_CHUNKS:
        raise b.BatchError("WP4_NEW_CALL_LIMIT_INVALID")
    if b.safe_path(root, Path("wp4-production")).exists():
        raise b.BatchError("WP4_USE_PRODUCTION_CONTROLLER")
    summary = status(root, pid)
    rows = summary["chunks"]
    reserved = summary["reserved_primary_calls"]
    remaining = min(summary["max_calls"] - reserved, summary["planned_chunks"] - reserved)
    pending = [r for r in rows if r["state"] == "PENDING"]
    blocked = [r for r in rows if r["state"] in ("BLOCKED_UNSETTLED_CLAIM", "INVALID_CAPTURE")]
    action, candidates = "NO_PENDING_PRIMARY_CALLS", []
    if blocked:
        action = "RECOVER_OR_REVIEW_EXISTING_CLAIM_FIRST"
    elif summary["staged_chunks"] != summary["planned_chunks"]:
        action = "STAGE_ALL_CHUNKS_FIRST"
    elif pending:
        if max_new_calls > remaining:
            raise b.BatchError("WP4_PROPOSED_CALLS_EXCEED_REMAINING_BUDGET")
        candidates = [{"index": r["index"], "batch_id": r["batch_id"],
                       "start_ms": r["start_ms"], "end_ms": r["end_ms"]}
                      for r in pending[:max_new_calls]]
        action = "AWAIT_SEPARATE_LIVE_AUTHORIZATION" if candidates else "NO_NEW_CALLS_REQUESTED"
    return {"plan_id": pid, "next_action": action, "reserved_primary_calls": reserved,
            "remaining_primary_slots": remaining, "requested_new_calls": max_new_calls,
            "proposed_batches": candidates, "blocking_chunks": [r["index"] for r in blocked],
            "live_execution_authorized": False, "retry_slots_authorized": 0,
            "model_requests": 0}


def export(root, pid):
    root, base, plan, rows, texts, summary = inspect(root, pid)
    # Private artifact. Do not return the transcript to the terminal.
    payload = {"schema": "wp4_transcript_export_v1", "plan_id": pid,
               "review_required": True, "source_faithfulness_verified": False,
               "summary": summary, "segments": [
                   {"start_ms": row["start_ms"], "end_ms": row["end_ms"],
                    "state": row["state"], "transcript": text,
                    **({"reused_from_batch_id": row["reused_from_batch_id"],
                        "response_sha256": row["response_sha256"]} if "reused_from_batch_id" in row else {})}
                   for row, text in zip(rows, texts)]}
    raw = b.json_bytes(payload)
    key = b.digest(raw)
    b.write_once(root, base / "exports" / (key + ".json"), raw)
    blocks = ["# REVIEW_REQUIRED — source-window transcript",
              "Chunk boundaries are physical requested windows, not word timestamps."]
    for row, text in zip(rows, texts):
        blocks += [f'[{seconds(row["start_ms"])}–{seconds(row["end_ms"])} s] {row["state"]}',
                   text if text is not None and text.strip() else "[MISSING OR UNAVAILABLE]"]
    out = ("\n\n".join(blocks) + "\n").encode("utf-8")
    b.write_once(root, base / "exports" / (key + ".txt"), out)
    return {"plan_id": pid, "export_sha256": key, "text_sha256": b.digest(out),
            "review_required": True, "model_requests": 0,
            "missing_or_noncomplete_span_ms": summary["missing_or_noncomplete_span_ms"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for op in ("plan", "stage", "status", "export", "schedule"):
        p = sub.add_parser(op)
        p.add_argument("--root", required=True)
        if op != "plan":
            p.add_argument("--plan", required=True)
        if op in ("plan", "stage"):
            p.add_argument("--source-root", required=True)
            p.add_argument("--manifest", required=True)
        if op == "schedule":
            p.add_argument("--max-new-calls", type=int, required=True)
        if op == "plan":
            p.add_argument("--profile", choices=tuple(PROFILES), default="efficiency")
            p.add_argument("--model", choices=MODELS, default=b.LENGTH_MODEL)
            p.add_argument("--max-calls", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            result = plan_run(args.root, args.source_root, args.manifest, args.profile,
                              args.model, args.max_calls)
        elif args.command == "stage":
            result = stage(args.root, args.plan, args.source_root, args.manifest)
        elif args.command == "status":
            result = status(args.root, args.plan)
        elif args.command == "schedule":
            result = schedule(args.root, args.plan, args.max_new_calls)
        else:
            result = export(args.root, args.plan)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError,
            subprocess.SubprocessError) as exc:
        print("WP4_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
