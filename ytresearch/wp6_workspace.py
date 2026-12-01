"""WP6 offline user-facing workspace over existing WP4/WP5 contracts.

No network, model adapter, approval, reservation, download, retry or new
production ledger. Source paths and response bytes stay in private roots.
"""
from __future__ import annotations

from pathlib import Path
import os
import re
from urllib.parse import urlsplit, parse_qs

from . import research_batch as b
from . import transcript_workflow as w
from . import transcript_controller as c
from . import production_controller as production
from .manual_verbatim import SINGLE_INPUT_CONTRACT, VIDEO_RE

MAX_PLANS = 100
COMPLETE = {"CAPTURED_COMPLETE_SELF_REPORT", "CAPTURED_REUSED_COMPLETE_SELF_REPORT"}
BLOCKED = {"BLOCKED_UNSETTLED_CLAIM", "BLOCKED_UNSETTLED_PRODUCTION_RESERVATION", "INVALID_CAPTURE"}


def video_id(value):
    """Only well-formed YouTube IDs/HTTPS URLs; never fetch or resolve."""
    if (not isinstance(value, str) or len(value) > 2048 or value != value.strip()
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
        raise b.BatchError("WP6_VIDEO_INPUT_INVALID")
    if VIDEO_RE.fullmatch(value):
        return value
    try:
        url = urlsplit(value)
        if (url.scheme != "https" or url.username is not None or url.password is not None
                or url.port is not None or url.fragment):
            raise ValueError
        host = url.hostname
        if host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
            if url.path == "/watch":
                ids = parse_qs(url.query, keep_blank_values=True, max_num_fields=32).get("v", [])
                if len(ids) != 1:
                    raise ValueError
                vid = ids[0]
            else:
                match = re.fullmatch(r"/(?:shorts|live)/([A-Za-z0-9_-]{11})/?", url.path)
                if not match:
                    raise ValueError
                vid = match.group(1)
        elif host == "youtu.be":
            vid = url.path.strip("/")
        else:
            raise ValueError
        if not VIDEO_RE.fullmatch(vid):
            raise ValueError
        return vid
    except (ValueError, UnicodeError):
        raise b.BatchError("WP6_VIDEO_INPUT_INVALID") from None


def local_manifest(source_root, local_media):
    root = b.safe_root(source_root)
    path = b.safe_path(root, local_media)
    if path.suffix.lower() != ".mp4" or not path.is_file() or path.stat().st_size <= 0:
        raise b.BatchError("WP6_LOCAL_MP4_REQUIRED")
    size = path.stat().st_size
    media_hash = b.sha(path)
    if path.stat().st_size != size:
        raise b.BatchError("WP6_LOCAL_MEDIA_CHANGED")
    # Synthetic local identifier is only for the existing manifest contract.
    # Full media SHA and path remain bound by the separate manifest key.
    asset = {"path": path.relative_to(root).as_posix(), "size_bytes": size, "sha256": media_hash}
    doc = {"schema_version": SINGLE_INPUT_CONTRACT,
           "video_id": "L" + media_hash[:10], "assets": {"primary_video": asset}}
    raw = b.json_bytes(doc)
    relative = Path("data") / "wp6-local-inputs" / (b.digest(raw) + ".json")
    b.write_once(root, relative, raw)
    return relative


def cache_manifest(source_root, requested):
    """Read the exact existing media_cache.json, no directory scan or download."""
    root = b.safe_root(source_root)
    if not isinstance(requested, str) or not VIDEO_RE.fullmatch(requested):
        raise b.BatchError("WP6_VIDEO_INPUT_INVALID")
    raw = b.read_bytes(b.safe_path(root, Path("data/videos") / requested / "media_cache.json"))
    obj = b.parse_json(raw)
    if (not isinstance(obj, dict) or type(obj.get("schema_version")) is not int
            or obj["schema_version"] != 1 or obj.get("video_id") != requested
            or not isinstance(obj.get("assets"), dict)):
        raise b.BatchError("WP6_CACHE_MANIFEST_INVALID")
    assets = {}
    for old, new in (("video", "primary_video"), ("audio", "audio")):
        item = obj["assets"].get(old)
        if item is None and old == "audio":
            continue
        if (not isinstance(item, dict) or not isinstance(item.get("cached_path"), str)
                or type(item.get("size_bytes")) is not int or item["size_bytes"] <= 0
                or not isinstance(item.get("sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])):
            raise b.BatchError("WP6_CACHE_ASSET_INVALID")
        path = Path(item["cached_path"])
        if path.is_absolute():
            try:
                path = path.relative_to(root)
            except ValueError:
                raise b.BatchError("WP6_CACHE_ASSET_OUTSIDE_ROOT") from None
        path = b.safe_path(root, path)
        if (not path.is_file() or path.stat().st_size != item["size_bytes"]
                or b.sha(path) != item["sha256"]):
            raise b.BatchError("WP6_CACHE_ASSET_CHANGED")
        assets[new] = {"path": path.relative_to(root).as_posix(),
                       "size_bytes": item["size_bytes"], "sha256": item["sha256"]}
    # Captions/high-res evaluation material intentionally excluded.
    doc = b.json_bytes({"schema_version": SINGLE_INPUT_CONTRACT, "video_id": requested, "assets": assets})
    relative = Path("data/wp6-cache-inputs") / (b.digest(doc) + ".json")
    b.write_once(root, relative, doc)
    return relative


def prepare(root, source_root, *, video=None, local_media=None, manifest=None,
            profile="efficiency", model=b.LENGTH_MODEL, max_calls=None, stage_media=False, use_cache=False):
    if ((video is None) == (local_media is None) or type(stage_media) is not bool
            or type(use_cache) is not bool
            or (video is not None and ((manifest is None) == (not use_cache)))
            or (local_media is not None and (manifest is not None or use_cache))):
        raise b.BatchError("WP6_INPUT_SCOPE_INVALID")
    root, source_root = b.safe_root(root), b.safe_root(source_root)
    if profile not in w.PROFILES or model not in w.MODELS:
        raise b.BatchError("WP6_PLAN_PROFILE_OR_MODEL_INVALID")
    if max_calls is not None and (type(max_calls) is not int or not 1 <= max_calls <= w.MAX_CHUNKS):
        raise b.BatchError("WP4_PRIMARY_BUDGET_INSUFFICIENT_OR_INVALID")
    with c.controller_lock(root):
        if video is not None:
            requested = video_id(video)
            relative = (cache_manifest(source_root, requested) if use_cache else
                        b.safe_path(source_root, manifest).relative_to(source_root))
            kind = "CACHED_YOUTUBE_MANIFEST"
            # Verify the requested identity before media probing.
            declared = b.parse_json(b.read_bytes(b.safe_path(source_root, relative)))
            if not isinstance(declared, dict) or declared.get("video_id") != requested:
                raise b.BatchError("WP6_VIDEO_MANIFEST_MISMATCH")
        else:
            relative = local_manifest(source_root, local_media)
            requested = None
            kind = "LOCAL_MP4"
        ctx, video_ms, audio_ms = w.source_info(source_root, relative)
        if requested is not None and ctx.video_id != requested:
            raise b.BatchError("WP6_VIDEO_MANIFEST_MISMATCH")
        slots = len(w.windows(video_ms, profile))
        plan = w.make_plan(b.digest(b.json_bytes(ctx.validated_assets)), video_ms, audio_ms,
                           profile, model, slots if max_calls is None else max_calls)
        pid = w.plan_id(plan)
        b.write_once(root, w.base_for(pid) / "plan.json", b.json_bytes(plan))
        stage = w.stage(root, pid, source_root, relative, controller_locked=True) if stage_media else None
        return {"status": "OFFLINE_WORKSPACE_PLAN_READY", "plan_id": pid,
                "input_kind": kind, "duration_ms": video_ms, "planned_chunks": slots,
                "profile": profile, "model": model, "effort": plan["effort"],
                "plan_ceiling": plan["max_calls"], "plan_ceiling_is_approval": False,
                "stage": stage, "download_performed": False, "approval_created": False,
                "model_requests": 0, "live_execution_authorized": False}


def summarize(summary):
    rows = summary["chunks"]
    total = len(rows)
    complete = sum(row["state"] in COMPLETE for row in rows)
    captured = sum(row["state"].startswith("CAPTURED_") for row in rows)
    blocked = [row["index"] for row in rows if row["state"] in BLOCKED]
    if blocked:
        action = "RECOVER_OR_REVIEW_EXISTING_ATTEMPT"
    elif complete == total:
        action = "EXPORT_REVIEW_REQUIRED"
    elif any(row["state"] == "NOT_STAGED" for row in rows):
        action = "STAGE_EXPLICIT_SOURCE"
    elif any(row["state"] == "PENDING" for row in rows):
        action = "LIVE_MODEL_GATE_BLOCKED"
    else:
        action = "EXPORT_PARTIAL_AND_REVIEW"
    return {"plan_id": summary["plan_id"], "duration_ms": summary["duration_ms"],
            "planned_chunks": total, "staged_chunks": summary["staged_chunks"],
            "captured_chunks": captured, "complete_self_report_chunks": complete,
            "reused_chunks": summary["reused_chunks"],
            "captured_span_ms": summary["captured_span_ms"],
            "complete_self_report_span_ms": summary["complete_self_report_span_ms"],
            "missing_or_noncomplete_span_ms": summary["missing_or_noncomplete_span_ms"],
            "reserved_primary_calls": summary["reserved_primary_calls"],
            "plan_ceiling": summary["max_calls"], "blocking_chunks": blocked,
            "next_action": action, "source_faithfulness_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def status(root, pid):
    root = b.safe_root(root)
    with c.controller_lock(root):
        return summarize(w.status(root, pid, controller_locked=True))


def batch_status(root, plans):
    if (not isinstance(plans, (list, tuple)) or not 1 <= len(plans) <= MAX_PLANS
            or any(not isinstance(p, str) for p in plans) or len(set(plans)) != len(plans)):
        raise b.BatchError("WP6_BATCH_PLAN_SCOPE_INVALID")
    for pid in plans:
        w.base_for(pid)
    root = b.safe_root(root)
    with c.controller_lock(root):
        rows = [summarize(w.status(root, pid, controller_locked=True)) for pid in plans]
    keys = ("planned_chunks", "staged_chunks", "captured_chunks", "complete_self_report_chunks",
            "reused_chunks", "duration_ms", "captured_span_ms", "complete_self_report_span_ms",
            "missing_or_noncomplete_span_ms")
    return {"status": "OFFLINE_BATCH_STATUS", "plans": rows,
            "totals": {k: sum(row[k] for row in rows) for k in keys},
            "totals_are_plan_sums_not_unique_source_coverage": True,
            "pooled_approval_created": False, "live_execution_authorized": False,
            "model_requests": 0}


def export_path_preflight(root, folder, *, windows=None):
    """Conservative portable path budget for new immutable export artifacts.
    
    No OS configuration change. Count UTF-16 code units, including the
    actual create_immutable temporary filename structure. Existing sealed
    bundles can still be verified without this new-write check.
    """
    windows = os.name == "nt" if windows is None else windows
    if not windows:
        return
    for name in sorted(EXPORT_NAMES | {"manifest.json"}):
        # Lexical measurement before any OS lookup of an overlong path.
        path = Path(root) / folder / name
        tmp = path.parent / ("." + name + "." + str(os.getpid()) + "." + "a"*8 + ".partial")
        chars = len(str(tmp).encode("utf-16-le")) // 2
        if chars > 259:
            raise b.BatchError("WP6_EXPORT_WINDOWS_PATH_BUDGET_EXCEEDED_USE_SHORT_PRIVATE_ROOT")


def bundle(root, base, plan, rows, texts, summary):
    # Called only after w.inspect validates exact bindings and capture hashes.
    segments = []
    raw_blocks = []
    markdown = ["# REVIEW_REQUIRED — physical-window transcript",
                "Original response text only; no restored text or word timestamps."]
    for row, text in zip(rows, texts, strict=True):
        state = row["state"]
        label = f'[{w.seconds(row["start_ms"])}–{w.seconds(row["end_ms"])} s] {state}'
        segments.append({"index": row["index"], "start_ms": row["start_ms"], "end_ms": row["end_ms"],
                         "state": state, "original_transcript": text, "restored_transcript": None,
                         "review_required": True,
                         "response_sha256": row.get("response_sha256"),
                         "batch_id": row.get("batch_id"),
                         "reused_from_batch_id": row.get("reused_from_batch_id")})
        display = text if isinstance(text, str) and text.strip() else "[MISSING OR UNAVAILABLE]"
        raw_blocks.extend((label, display))
        # Literal indented code block: model-supplied markdown/HTML is data.
        literal = display.replace("\r\n", "\n").replace("\r", "\n")
        markdown.extend(("## " + label, "\n".join("    " + line for line in literal.split("\n"))))
    quality = {"schema": "wp6_quality_summary_v1", **summarize(summary),
               "review_required": True, "caption_or_human_accuracy_measured": False,
               "automatic_restoration_applied": False,
               "noncomplete_chunks": [row["index"] for row in rows if row["state"] not in COMPLETE],
               "quality_signals": [{"index": row["index"], "signals": row.get("signals")} for row in rows]}
    provenance = {"schema": "wp6_provenance_v1", "plan_id": summary["plan_id"],
                  "source_assets_sha256": plan["source_assets_sha256"],
                  "prompt_sha256": plan["prompt_sha256"], "model": plan["model"], "effort": plan["effort"],
                  "model_identity_historical_plan_only": True, "physical_windows": plan["chunks"],
                  "captures": [{k: seg[k] for k in ("index", "batch_id", "response_sha256",
                                                   "reused_from_batch_id")} for seg in segments],
                  "source_faithfulness_verified": False}
    artifacts = {
        "transcript.json": b.json_bytes({"schema": "wp6_transcript_v1", "plan_id": summary["plan_id"],
                                      "review_required": True, "segments": segments}),
        "transcript.raw.txt": ("\n\n".join(raw_blocks) + "\n").encode("utf-8"),
        "transcript.final.md": ("\n\n".join(markdown) + "\n").encode("utf-8"),
        "quality-report.json": b.json_bytes(quality),
        "provenance.json": b.json_bytes(provenance),
    }
    if any(len(raw) > MAX_EXPORT_BYTES for raw in artifacts.values()):
        raise b.BatchError("WP6_EXPORT_ARTIFACT_TOO_LARGE")
    manifest = {"schema": "wp6_export_bundle_v1", "plan_id": summary["plan_id"],
                "review_required": True, "source_faithfulness_verified": False,
                "artifacts": {name: {"sha256": b.digest(raw), "size_bytes": len(raw)}
                              for name, raw in artifacts.items()}}
    seal = b.json_bytes(manifest)
    key = b.digest(seal)
    folder = base / "wp6-exports" / key
    # A sealed but damaged bundle must not be silently repaired.
    try:
        sealed = b.safe_path(root, folder / "manifest.json").exists()
    except OSError:
        export_path_preflight(root, folder)
        raise
    if sealed:
        verify_export(root, summary["plan_id"], key)
    else:
        export_path_preflight(root, folder)
        # Publish the immutable manifest last. Partial artifacts never count as sealed.
        for name, raw in artifacts.items():
            b.write_once(root, folder / name, raw)
        b.write_once(root, folder / "manifest.json", seal)
    return {"status": "REVIEW_REQUIRED_EXPORT", "plan_id": summary["plan_id"],
            "bundle_sha256": key, "relative_directory": folder.as_posix(),
            "artifacts": manifest["artifacts"], "review_required": True,
            "missing_or_noncomplete_span_ms": summary["missing_or_noncomplete_span_ms"],
            "live_execution_authorized": False, "model_requests": 0}


def export(root, pid):
    root = b.safe_root(root)
    with c.controller_lock(root):
        return bundle(*w.inspect(root, pid, controller_locked=True))



EXPORT_NAMES = {"transcript.json", "transcript.raw.txt", "transcript.final.md",
                "quality-report.json", "provenance.json"}
MAX_EXPORT_BYTES = 256 * 1024 * 1024


def verify_export(root, pid, key):
    root = b.safe_root(root)
    if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{64}", key):
        raise b.BatchError("WP6_EXPORT_KEY_INVALID")
    folder = w.base_for(pid) / "wp6-exports" / key
    raw = b.read_bytes(b.safe_path(root, folder / "manifest.json"))
    obj = b.parse_json(raw)
    if (b.digest(raw) != key or not isinstance(obj, dict)
            or obj.get("schema") != "wp6_export_bundle_v1" or obj.get("plan_id") != pid
            or obj.get("review_required") is not True or obj.get("source_faithfulness_verified") is not False
            or not isinstance(obj.get("artifacts"), dict) or set(obj["artifacts"]) != EXPORT_NAMES):
        raise b.BatchError("WP6_EXPORT_MANIFEST_INVALID")
    for name, item in obj["artifacts"].items():
        if (not isinstance(item, dict) or set(item) != {"sha256", "size_bytes"}
                or type(item["size_bytes"]) is not int or not 0 <= item["size_bytes"] <= MAX_EXPORT_BYTES
                or not isinstance(item["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])):
            raise b.BatchError("WP6_EXPORT_ARTIFACT_INVALID")
        path = b.safe_path(root, folder / name)
        if not path.is_file() or path.stat().st_size != item["size_bytes"] or b.sha(path) != item["sha256"]:
            raise b.BatchError("WP6_EXPORT_ARTIFACT_CHANGED")
    return {"status": "EXPORT_INTEGRITY_VERIFIED_REVIEW_REQUIRED", "plan_id": pid,
            "bundle_sha256": key, "verified_artifacts": len(EXPORT_NAMES),
            "source_faithfulness_verified": False, "live_execution_authorized": False, "model_requests": 0}


def observed_progress(root, start):
    folder = b.safe_path(root, production.control_path(start["run_id"], "progress"))
    if not folder.exists():
        return 0, 0, 0
    # create_immutable publishes via a temporary file plus hardlink. A reader
    # may see the unpublished temporary during a live checkpoint write.
    names = sorted(x.name for x in folder.iterdir()
                   if not re.fullmatch(r"\.[0-9]{4}\.json\.[0-9]+\.[a-f0-9]{8}\.partial", x.name))
    if (len(names) > 2*start["requested_count"] or
            names != [f"{i:04d}.json" for i in range(1, len(names)+1)]):
        raise b.BatchError("WP6_PROGRESS_SEQUENCE_INVALID")
    reserved = settled = 0
    active = None
    active_reservation_sha = None
    seen = set()
    for seq, name in enumerate(names, 1):
        raw = b.read_bytes(b.safe_path(root, folder.relative_to(root)/name))
        obj = b.parse_json(raw)
        phase = "RESERVED" if seq % 2 else "SETTLED"
        index = obj.get("chunk_index") if isinstance(obj, dict) else None
        if type(index) is not int or not 1 <= index <= w.MAX_CHUNKS:
            raise b.BatchError("WP6_PROGRESS_RECORD_INVALID")
        if phase == "RESERVED":
            if index in seen:
                raise b.BatchError("WP6_PROGRESS_RECORD_INVALID")
            seen.add(index)
            active = index
            reserved += 1
        else:
            if active != index:
                raise b.BatchError("WP6_PROGRESS_RECORD_INVALID")
            settled += 1
            active = None
        kind = "reservations" if phase == "RESERVED" else "settlements"
        ledger = b.read_bytes(b.safe_path(root, production.file_for(
            {"plan_id": start["plan_id"], "index": index}, kind)))
        rec = b.parse_json(ledger)
        def hash_field(value):
            return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None
        if not isinstance(rec, dict) or ledger != b.json_bytes(rec):
            raise b.BatchError("WP6_PROGRESS_LEDGER_INVALID")
        if phase == "RESERVED":
            if (set(rec) != {"policy_sha256", "plan_id", "index", "batch_id", "model",
                             "source_key", "media_key", "reservation"}
                    or rec["policy_sha256"] != start["policy_sha256"]
                    or rec["plan_id"] != start["plan_id"] or type(rec["index"]) is not int
                    or rec["index"] != index or rec["reservation"] != "POSSIBLE_SUBMISSION"
                    or not isinstance(rec["batch_id"], str)
                    or not re.fullmatch(r"batch-[a-f0-9]{24}", rec["batch_id"])
                    or rec["model"] not in w.MODELS
                    or not all(hash_field(rec[k]) for k in ("source_key", "media_key"))):
                raise b.BatchError("WP6_PROGRESS_LEDGER_INVALID")
            active_reservation_sha = b.digest(ledger)
        else:
            required = {"reservation_sha256", "response_sha256"}
            optional = {"manual_submission_intent_sha256", "live_evidence_sha256",
                        "trace_pair_evidence_sha256", "post_close_recovery_sha256"}
            if (not required <= set(rec) <= required | optional
                    or rec["reservation_sha256"] != active_reservation_sha
                    or not all(hash_field(val) for val in rec.values())
                    or ("manual_submission_intent_sha256" in rec) != ("live_evidence_sha256" in rec)):
                raise b.BatchError("WP6_PROGRESS_LEDGER_INVALID")
            active_reservation_sha = None
        expected = {"start_sha256": b.digest(b.json_bytes(start)), "sequence": seq,
                    "phase": phase, "chunk_index": index, "reserved": reserved,
                    "settled": settled, "ledger_record_sha256": b.digest(ledger)}
        if obj != expected or raw != b.json_bytes(expected):
            raise b.BatchError("WP6_PROGRESS_RECORD_INVALID")
    return reserved, settled, len(names)


def progress(root, run_id):
    """Lock-free immutable run-control observation, not a budget snapshot."""
    root = b.safe_root(root)
    start = production.read_run_start(root, run_id)
    start_sha = b.digest(b.json_bytes(start))
    end = production.optional(root, production.control_path(run_id, "end.json"))
    if end is not None:
        if (not isinstance(end, dict) or set(end) != {"start_sha256", "status", "reserved", "settled"}
                or end["start_sha256"] != start_sha
                or end["status"] not in ("STOPPED_OR_FAILED", "PAUSED_AT_SETTLEMENT_BOUNDARY",
                                         "CAPTURED_REQUESTED_SCOPE")
                or type(end["reserved"]) is not int or type(end["settled"]) is not int
                or not 0 <= end["settled"] <= end["reserved"] <= start["requested_count"]
                or (end["status"] != "STOPPED_OR_FAILED" and end["settled"] != end["reserved"])):
            raise b.BatchError("WP6_RUN_END_INVALID")
        state = "ENDED_RECORD_OBSERVED"
        reserved, settled = end["reserved"], end["settled"]
    else:
        try:
            production.verify_run_lock(root, start)
            state = "RUN_LOCK_MATCH_CANDIDATE"
        except b.BatchError:
            state = "RUN_STATE_UNKNOWN"
        reserved = settled = None
    observed_reserved, observed_settled, count = observed_progress(root, start)
    if end is not None and (observed_reserved > reserved or observed_settled > settled):
        raise b.BatchError("WP6_PROGRESS_END_CONTRADICTION")
    return {"status": state, "run_id": run_id, "plan_id": start["plan_id"],
            "requested_chunks": start["requested_count"], "reserved": reserved, "settled": settled,
            "observed_reserved_boundaries": observed_reserved, "observed_settled_boundaries": observed_settled,
            "progress_records": count, "observed_counts_are_lower_bounds": True,
            "snapshot_is_authoritative": False, "provider_usage_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def queue_plan(root, plans):
    root = b.safe_root(root)
    with c.controller_lock(root):
        if (not isinstance(plans, (list, tuple)) or not 1 <= len(plans) <= MAX_PLANS
                or any(not isinstance(pid, str) for pid in plans) or len(set(plans)) != len(plans)):
            raise b.BatchError("WP6_BATCH_PLAN_SCOPE_INVALID")
        for pid in plans:
            w.load(root, pid)
        obj = {"schema": "wp6_offline_queue_v1", "plans": list(plans),
               "live_execution_authorized": False}
        raw = b.json_bytes(obj)
        key = b.digest(raw)
        b.write_once(root, Path("wp6-queues") / (key + ".json"), raw)
        return {"status": "OFFLINE_QUEUE_CREATED", "queue_sha256": key,
                "planned_videos": len(plans), "approval_created": False,
                "live_execution_authorized": False, "model_requests": 0}


def queue_status(root, key):
    root = b.safe_root(root)
    if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{64}", key):
        raise b.BatchError("WP6_QUEUE_KEY_INVALID")
    raw = b.read_bytes(b.safe_path(root, Path("wp6-queues") / (key + ".json")))
    obj = b.parse_json(raw)
    if (b.digest(raw) != key or not isinstance(obj, dict)
            or set(obj) != {"schema", "plans", "live_execution_authorized"}
            or obj["schema"] != "wp6_offline_queue_v1" or obj["live_execution_authorized"] is not False):
        raise b.BatchError("WP6_QUEUE_INVALID")
    result = batch_status(root, obj["plans"])
    return {**result, "queue_sha256": key, "queue_execution_enabled": False}
