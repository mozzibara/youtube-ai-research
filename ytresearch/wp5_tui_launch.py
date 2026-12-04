"""Pinned no-submit Carbon TUI launch candidate (not verified model evidence)."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil

from . import research_batch as b

MODEL = "gemini-4-carbon-high"


def resolve(expected_sha256):
    """No process is launched. Accept one native executable; never a wrapper."""
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_sha256):
        raise b.BatchError("WP5_TUI_NATIVE_SHA_REQUIRED")
    found = shutil.which("agy")
    if not found:
        raise b.BatchError("WP5_TUI_NATIVE_EXECUTABLE_REQUIRED")
    exe = Path(found).resolve()
    if not exe.is_file() or exe.name.lower() != ("agy.exe" if os.name == "nt" else "agy"):
        raise b.BatchError("WP5_TUI_NATIVE_EXECUTABLE_REQUIRED")
    if b.sha(exe) != expected_sha256:
        raise b.BatchError("WP5_TUI_EXECUTABLE_CHANGED")
    return exe


def candidate(job, expected_sha256):
    if job != {"id": "j01", "model": MODEL, "effort": "high"}:
        raise b.BatchError("WP5_TUI_CARBON_HIGH_CANDIDATE_REQUIRED")
    executable = resolve(expected_sha256)
    argv = ["--model", "gemini-4-carbon", "--effort", "high",
            "--dangerously-skip-permissions", "--sandbox"]
    return executable, argv, {"schema": "wp5_tui_launch_candidate_v1",
        "requested_model": MODEL, "requested_effort": "high", "native_executable_sha256": expected_sha256,
        "arguments": argv, "selection_candidate_only": True,
        "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN", "native_mp4_support": "UNKNOWN",
        "live_execution_authorized": False, "model_requests": 0}


def staged_candidate(observation):
    """Strict candidate gate with redacted per-condition evidence.

    UNKNOWN is not MATCH. Visible labels are not provider or input proof.
    The original positive criteria are retained (with strict scalar types).
    """
    from . import wp5_observation_contract as contract
    predicates = contract.uia_predicates(observation)
    valid = all(row["state"] == "MATCH" for row in predicates.values())
    return {"status": "TUI_STAGED_LABELS_CANDIDATE_ONLY" if valid else "TUI_STAGED_UNKNOWN_OR_MISMATCH",
            "observation_sha256": b.digest(b.json_bytes(observation)),
            "predicate_schema": "wp5_tui_predicates_v1",
            "predicates": predicates,
            "capabilities": contract.capability_summary(observation),
            "individual_predicates_saved": True,
            "observation_state": contract.reduce_states(predicates),
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN", "actual_prompt_identity": "UNKNOWN",
            "actual_media_identity": "UNKNOWN", "attachment_identity_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def observe_staged_candidate(hwnd, title):
    from . import wp5_observer as o
    try:
        first = o.observe(hwnd, title, inspect_prompt=True)
        process = o.process_candidates(title)
        after = o.window_state(hwnd, title)
    except b.BatchError as exc:
        code = b.public_error_code(exc)
        known = ("WP5_OBSERVER_TARGET_INVALID", "WP5_OBSERVER_WINDOWS_REQUIRED",
                 "WP5_OBSERVER_WINDOW_UNAVAILABLE", "WP5_OBSERVER_WINDOW_IDENTITY_CHANGED",
                 "WP5_OBSERVER_WINDOW_PROCESS_UNKNOWN")
        return staged_candidate({"observer_failure_code": code if code in known else "OBSERVER_UNAVAILABLE",
                                 "window_identity_conflict": code == "WP5_OBSERVER_WINDOW_IDENTITY_CHANGED"})
    if first["terminal_window_identity_sha256"] != after["terminal_window_identity_sha256"]:
        return staged_candidate({"observer_failure_code": "WP5_OBSERVER_WINDOW_IDENTITY_CHANGED",
                                 "window_identity_conflict": True})
    first["foreground_stable_during_probe"] = first["foreground_stable_during_probe"] and after["foreground_matches"]
    first["process_candidates"] = process
    return staged_candidate(first)


def paired_candidate(contract, contract_sha, config, slot):
    """Offline-only exact transport specification; never launches a process."""
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.fields(config,("schema","distribution_evidence_sha256","containment_evidence_sha256",
                     "billing_evidence_sha256","sandbox","permission_bypass",
                     "no_extra_paid_usage","manual_submission"),"TRANSPORT_CONFIG_FIELDS")
    m.require(m.digest(config)==contract["config_sha256"] and
              config["schema"]=="wp5_paired_tui_config_v2" and
              all(m.sha(config[k]) for k in ("distribution_evidence_sha256",
                    "containment_evidence_sha256","billing_evidence_sha256")) and
              config["sandbox"] is True and config["permission_bypass"] is False and
              config["no_extra_paid_usage"] is True and config["manual_submission"] is True and
              slot in ("A","B"),"TRANSPORT_CONFIG")
    return {"schema":"wp5_paired_transport_candidate_v2","contract_sha256":contract_sha,
            "slot":slot,"requested_model":m.MODEL,"requested_effort":m.EFFORT,
            "prompt_sha256":next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot),
            "media_sha256":contract["source_sha256"],
            "executable_sha256":contract["executable_sha256"],
            "arguments":["--model",m.MODEL,"--effort",m.EFFORT,"--sandbox"],
            "provider_model":"UNKNOWN","provider_media":"UNKNOWN",
            "effective_containment_verified":False,"actual_attachment_verified":False,
            "actual_session_correlation_verified":False,"actual_billing_verified":False,
            "launch_allowed":False,"live_execution_authorized":False,"model_requests":0}


def paired_static_binding(contract, contract_sha, config, source_root, source, prompts):
    """Verify local bytes without launching or staging an AGY session."""
    from . import av_speech as m
    from . import av_source as avs
    m.validate(contract,contract_sha)
    m.require(isinstance(prompts,dict) and set(prompts)=={"A","B"},"STATIC_PROMPT_SET")
    candidates={slot:paired_candidate(contract,contract_sha,config,slot)
                for slot in ("A","B")}
    for slot,raw in prompts.items():
        m.require(isinstance(raw,bytes) and raw==m.PROMPTS[slot].encode("utf-8") and
                  b.digest(raw)==candidates[slot]["prompt_sha256"],"STATIC_PROMPT_CHANGED")
    source_root=b.safe_root(source_root)
    avs.recheck(source_root,source)
    m.require(source["kind"]=="LOCAL_MP4" and source["duration_ms"]==m.DURATION and
              source["audio_status"]=="EMBEDDED_AUDIO" and
              m.digest(source)==contract["source_manifest_sha256"] and
              source["visual"]["sha256"]==contract["source_sha256"],"STATIC_SOURCE_CHANGED")
    media=b.safe_path(source_root,source["visual"]["path"])
    m.require(b.sha(media)==contract["source_sha256"],"STATIC_MEDIA_CHANGED")
    exe=resolve(contract["executable_sha256"])
    m.require(b.sha(exe)==contract["executable_sha256"],"STATIC_EXECUTABLE_CHANGED")
    return {"schema":"wp5_paired_static_binding_v2","contract_sha256":contract_sha,
            "executable_sha256":contract["executable_sha256"],
            "media_sha256":contract["source_sha256"],"source_manifest_sha256":m.digest(source),
            "prompt_sha256":{slot:b.digest(raw) for slot,raw in prompts.items()},
            "local_bytes_verified":True,"distribution_provenance_verified":False,
            "effective_containment_verified":False,"actual_attachment_verified":False,
            "actual_session_correlation_verified":False,"actual_billing_verified":False,
            "provider_model":"UNKNOWN","provider_media":"UNKNOWN",
            "authorized_submissions":0,"live_execution_authorized":False,
            "model_requests":0,"release":"HOLD"}


def validate_paired_stage(contract,contract_sha,slot,observation):
    """Validate the required local observation format, never its provenance."""
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.fields(observation,("session_sha256","prompt_sha256","attachment_sha256",
              "executable_sha256","observed_model","observed_effort","stage_evidence_sha256",
              "containment_evidence_sha256","billing_evidence_sha256","media_envelope_sha256","no_substitution"),
              "PRODUCTION_STAGE_FIELDS")
    m.require(slot in ("A","B") and all(m.sha(observation[k]) for k in
              ("session_sha256","stage_evidence_sha256","containment_evidence_sha256","billing_evidence_sha256","media_envelope_sha256"))
              and observation["prompt_sha256"]==next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot)
              and observation["attachment_sha256"]==contract["source_sha256"]
              and observation["executable_sha256"]==contract["executable_sha256"]
              and observation["observed_model"]==m.MODEL and observation["observed_effort"]==m.EFFORT
              and observation["no_substitution"] is True,"PRODUCTION_STAGE_IDENTITY")


def paired_trace_response(contract,contract_sha,slot,observation,raw):
    """Extract the exact local response bytes from one strict two-row trace.

    This validates observed local trace shape, not provider delivery or
    provenance. No legacy prompt/parser relaxation and no response repair.
    """
    from . import av_speech as m
    validate_paired_stage(contract,contract_sha,slot,observation)
    m.require(isinstance(raw,bytes) and 0<len(raw)<=b.MAX_LOG,"PRODUCTION_TRACE_SIZE")
    lines=[line for line in raw.splitlines() if line.strip()]
    m.require(len(lines)==2,"PRODUCTION_TRACE_TURN_COUNT")
    user,model=(m.strict_json(line) for line in lines)
    m.require(isinstance(user,dict) and isinstance(model,dict) and
              user.get("type")=="USER_INPUT" and user.get("source")=="USER_EXPLICIT" and
              user.get("status")=="DONE" and user.get("content")==m.PROMPTS[slot] and
              isinstance(user.get("media"),list) and len(user["media"])==1 and
              m.digest(user["media"])==observation["media_envelope_sha256"] and
              model.get("type")=="PLANNER_RESPONSE" and model.get("source")=="MODEL" and
              model.get("status")=="DONE" and isinstance(model.get("content"),str) and
              not user.get("tool_calls") and not model.get("tool_calls"),"PRODUCTION_TRACE_ENVELOPE")
    response=model["content"].encode("utf-8")
    m.require(0<len(response)<=m.LIMIT,"PRODUCTION_TRACE_RESPONSE_SIZE")
    return response


def paired_read_session_capture(contract,contract_sha,slot,observation,baseline,intent_sha):
    """Read a uniquely fresh, stable agreeing local trace pair; no AGY call.

    Dormant until the actual transport boundary is established. A caller
    cannot use a supplied observation or baseline to activate this path.
    """
    from . import av_speech as m
    require_paired_live_transport()
    m.require(m.sha(intent_sha),"PRODUCTION_INTENT_HASH")
    session=b.session_from_baseline(baseline)
    m.require(session is not None and m.digest({"session_name":session.name})==
              observation["session_sha256"],"PRODUCTION_SESSION_IDENTITY")
    paths=b.scoped_session_candidates(session)
    m.require(len(paths)==2 and {x.name for x in paths}=={"transcript.jsonl","transcript_full.jsonl"},
              "PRODUCTION_TRACE_PAIR_MISSING")
    full,alias=(b.read_bytes(x,b.MAX_LOG) for x in paths)
    m.require(full==alias and all(b.read_bytes(x,b.MAX_LOG)==full for x in paths) and
              b.session_from_baseline(baseline)==session,"PRODUCTION_TRACE_PAIR_CHANGED")
    response=paired_trace_response(contract,contract_sha,slot,observation,full)
    return {"intent_sha256":intent_sha,"session_sha256":observation["session_sha256"],
            "response_hex":response.hex(),"response_sha256":b.digest(response),
            "trace_hex":full.hex(),"trace_sha256":b.digest(full),"alias_sha256":b.digest(alias)}


def require_paired_live_transport():
    # No supplied boolean, receipt, test fixture or CLI flag may open this.
    # Actual client boundary evidence and separately approved implementation
    # must precede any production launch or reservation.
    raise b.BatchError("WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED")
