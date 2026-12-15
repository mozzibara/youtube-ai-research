"""Pinned no-submit Carbon TUI launch candidate (not verified model evidence)."""
from __future__ import annotations

import json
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


# These are required provenance channels, not authenticated source labels.
# A structurally valid supplied preimage must never unlock the live fence.
PAIRED_EVIDENCE_SOURCES = {
    "DISTRIBUTION": "OFFICIAL_DISTRIBUTION_RECORD",
    "CONTAINMENT": "OS_ENFORCEMENT_RECORD",
    "BILLING": "PROVIDER_ACCOUNT_BILLING_RECORD",
    "LINEAGE": "INDEPENDENT_SOURCE_LINEAGE_REVIEW",
    "STAGE": "CORRELATED_CLIENT_INPUT_RECORD",
    "CLOSURE": "OWNED_SESSION_EXIT_RECORD",
    "FAILURE": "INDEPENDENT_FAILURE_REVIEW",
    "REVIEW": "INDEPENDENT_RESULT_REVIEW",
}


def paired_evidence_bytes(kind, evidence, binding):
    """Check exact bounded evidence preimages, without authenticating origin."""
    from . import av_speech as m
    m.fields(evidence,("schema","kind","source","binding","artifact_hex","artifact_sha256"),
             "PROVENANCE_FIELDS")
    m.require(kind in PAIRED_EVIDENCE_SOURCES and
              evidence["schema"]=="wp5_paired_evidence_v2" and evidence["kind"]==kind and
              evidence["source"]==PAIRED_EVIDENCE_SOURCES[kind] and
              evidence["binding"]==binding,"PROVENANCE_SCOPE")
    encoded=evidence["artifact_hex"]
    m.require(isinstance(encoded,str) and 0<len(encoded)<=2*m.LIMIT and
              m.sha(evidence["artifact_sha256"]),"PROVENANCE_SIZE")
    try:raw=bytes.fromhex(encoded)
    except ValueError:raise b.BatchError("AGY_V2_PROVENANCE_ENCODING") from None
    m.require(bool(raw) and raw.hex()==encoded and b.digest(raw)==evidence["artifact_sha256"],
              "PROVENANCE_BYTES")
    return raw


def paired_activation_binding(contract,contract_sha,readiness,activation):
    """Validate supplied activation inputs; no trust, approval or mutation."""
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.fields(activation,("schema","config_evidence","lineage"),"ACTIVATION_FIELDS")
    m.require(activation["schema"]=="wp5_paired_activation_v2" and
              isinstance(readiness,dict) and readiness.get("contract_sha256")==contract_sha and
              readiness.get("history_sha256")==contract["history_sha256"] and
              m.sha(readiness.get("runtime_path_sha256")),"ACTIVATION_SCOPE")
    config=readiness.get("transport_config")
    paired_candidate(contract,contract_sha,config,"A")
    history=readiness.get("history_snapshot")
    m.require(isinstance(history,dict) and m.digest(history)==contract["history_sha256"] and
              history.get("schema")=="wp5_paired_legacy_history_v2" and
              isinstance(history.get("reservations"),list) and
              isinstance(history.get("claimed_batches"),list),"ACTIVATION_HISTORY")
    scope={k:contract[k] for k in ("executable_sha256","source_sha256",
                                  "source_manifest_sha256","history_sha256")}
    evidence=activation["config_evidence"]
    m.fields(evidence,("DISTRIBUTION","CONTAINMENT","BILLING"),"ACTIVATION_CONFIG_EVIDENCE")
    for kind,record in evidence.items():
        paired_evidence_bytes(kind,record,scope)
        m.require(m.digest(record)==config[kind.lower()+"_evidence_sha256"],
                  "ACTIVATION_CONFIG_PREIMAGE")
    lineage=m.strict_json(paired_evidence_bytes("LINEAGE",activation["lineage"],scope))
    m.fields(lineage,("current_origin_sha256","historical_origins"),"LINEAGE_FIELDS")
    origin=lineage["current_origin_sha256"]
    rows=history["reservations"]+history["claimed_batches"]
    m.require(all(isinstance(row,dict) and m.sha(row.get("media_sha256")) and
                  row["media_sha256"]!=contract["source_sha256"] for row in rows),
              "LINEAGE_HISTORY_MEDIA")
    ids={m.digest(row) for row in rows}
    m.require(len(ids)==len(rows) and m.sha(origin) and
              isinstance(lineage["historical_origins"],list),"LINEAGE_IDENTITIES")
    seen=set()
    for row in lineage["historical_origins"]:
        m.fields(row,("history_row_sha256","origin_sha256"),"LINEAGE_ROW")
        key=row["history_row_sha256"]
        m.require(m.sha(key) and key in ids and key not in seen and
                  m.sha(row["origin_sha256"]) and row["origin_sha256"]!=origin,
                  "LINEAGE_REUSE_OR_UNKNOWN")
        seen.add(key)
    m.require(seen==ids,"LINEAGE_INCOMPLETE")
    return {"schema":"wp5_paired_activation_binding_v2","contract_sha256":contract_sha,
            "readiness_sha256":m.digest(readiness),"activation_sha256":m.digest(activation),
            "supplied_preimages_match":True,"supplied_lineage_complete":True,
            "provenance_authenticated":False,"actual_source_lineage_verified":False,
            "effective_containment_verified":False,"actual_billing_verified":False,
            "production_activation_allowed":False,"authorized_submissions":0,
            "live_execution_authorized":False,"model_requests":0,"release":"HOLD"}


def paired_stage_binding(contract,contract_sha,slot,observation,evidence,reservation,attempt):
    """Correlate the full stage preimage to its exact reservation and input."""
    from . import av_speech as m
    validate_paired_stage(contract,contract_sha,slot,observation)
    m.require(m.sha(reservation) and m.sha(attempt),"STAGE_RESERVATION_IDENTITY")
    binding={"contract_sha256":contract_sha,"slot":slot,"reservation_sha256":reservation,
             "attempt_sha256":attempt,"observation":{k:v for k,v in observation.items()
                                                      if k!="stage_evidence_sha256"}}
    paired_evidence_bytes("STAGE",evidence,binding)
    m.require(m.digest(evidence)==observation["stage_evidence_sha256"],"STAGE_PREIMAGE")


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


def _paired_trace_rows(contract,contract_sha,slot,observation,raw):
    """Strict two-row envelope; the response body remains unmodified."""

    validate_paired_stage(contract,contract_sha,slot,observation)
    return _trace_rows(slot,observation,raw)


def _trace_rows(slot,observation,raw):
    from . import av_speech as m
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
    try:response=model["content"].encode("utf-8","strict")
    except UnicodeError:raise b.BatchError("AGY_V2_PRODUCTION_TRACE_RESPONSE_ENCODING") from None
    m.require(0<len(response)<=m.LIMIT,"PRODUCTION_TRACE_RESPONSE_SIZE")
    return user,model,response


def paired_trace_response(contract,contract_sha,slot,observation,raw):
    """Return exact observed local response bytes; no repair or attestation."""
    return _paired_trace_rows(contract,contract_sha,slot,observation,raw)[2]


PAIRED_AGREEING_SOURCE = "SESSION_TRACE_AGREEING"
PAIRED_FULL_PRIMARY_SOURCE = "SESSION_FULL_PRIMARY"


def paired_trace_pair(contract,contract_sha,slot,observation,full,short):
    """Classify exactly one named pair; degraded evidence is not agreement.

    Adapt the observed WP4-J malformed-short pattern conservatively to the
    v2 schema. No assumed vendor byte cap, alias repair, or valid-conflict
    preference. Equal malformed/partial bodies are retained for failed review.
    """
    validate_paired_stage(contract,contract_sha,slot,observation)
    return _trace_pair(slot,observation,full,short)


def _trace_pair(slot,observation,full,short):
    from . import av_speech as m
    # Two hex snapshots plus one response must fit the 64 MiB journal record.
    m.require(isinstance(full,bytes) and isinstance(short,bytes) and
              0<len(full)+len(short)<=b.MAX_LOG,"PRODUCTION_TRACE_PAIR_SIZE")
    fu,fm,response=_trace_rows(slot,observation,full)
    if full==short:
        return response,PAIRED_AGREEING_SOURCE
    su,sm,alias=_trace_rows(slot,observation,short)
    m.require(fu==su and {k:v for k,v in fm.items() if k!="content"}==
              {k:v for k,v in sm.items() if k!="content"},"FULL_PRIMARY_TURN_CONFLICT")
    # A complete schema-valid full body is mandatory; syntactically valid
    # but schema-invalid short bodies are conflicts, never eligible.
    m.require(m.parse(slot,response)["status"]=="COMPLETE","FULL_PRIMARY_INCOMPLETE")
    f,s=fm["content"],sm["content"]
    m.require(len(s)<len(f) and len(alias)<len(response) and
              s.lstrip().startswith("{") and s.rstrip().endswith("}"),
              "FULL_PRIMARY_SHORT_SHAPE")
    try:
        json.loads(s)
    except json.JSONDecodeError as exc:
        offset=exc.pos
    except (ValueError,RecursionError,UnicodeError):
        raise b.BatchError("AGY_V2_FULL_PRIMARY_SHORT_NOT_SYNTAX_ERROR") from None
    else:
        raise b.BatchError("AGY_V2_FULL_PRIMARY_VALID_SHORT_CONFLICT")
    prefix=0
    for left,right in zip(f,s):
        if left!=right:break
        prefix+=1
    # Both observed historical cases had an interior syntax error at the
    # common-prefix boundary, not an exact strict-prefix truncation.
    m.require(128<=prefix<len(s.rstrip()) and offset==prefix,
              "FULL_PRIMARY_PREFIX_CONFLICT")
    return response,PAIRED_FULL_PRIMARY_SOURCE


def paired_capture_payload(contract,contract_sha,slot,observation,intent_sha,full,short):
    """Build canonical capture bytes; this is not actual-session evidence."""
    from . import av_speech as m
    m.require(m.sha(intent_sha),"PRODUCTION_INTENT_HASH")
    response,source=paired_trace_pair(contract,contract_sha,slot,observation,full,short)
    return {"intent_sha256":intent_sha,"session_sha256":observation["session_sha256"],
            "capture_source":source,"response_hex":response.hex(),
            "response_sha256":b.digest(response),"trace_hex":full.hex(),
            "trace_sha256":b.digest(full),"alias_hex":short.hex(),"alias_sha256":b.digest(short)}


def _read_fresh_trace_pair(observation,baseline):
    """Read only the two stable traces of the uniquely fresh session."""
    from . import av_speech as m
    session=b.session_from_baseline(baseline)
    m.require(session is not None and m.digest({"session_name":session.name})==
              observation["session_sha256"],"PRODUCTION_SESSION_IDENTITY")
    paths=b.scoped_session_candidates(session)
    m.require(len(paths)==2 and {x.name for x in paths}=={"transcript.jsonl","transcript_full.jsonl"},
              "PRODUCTION_TRACE_PAIR_MISSING")
    named={path.name:path for path in paths}
    m.require(named["transcript_full.jsonl"].parent==named["transcript.jsonl"].parent,
              "PRODUCTION_TRACE_PAIR_DIRECTORY")
    snapshots={name:b.read_bytes(path,b.MAX_LOG) for name,path in named.items()}
    m.require(all(b.read_bytes(path,b.MAX_LOG)==snapshots[name] for name,path in named.items()) and
              b.session_from_baseline(baseline)==session and
              b.scoped_session_candidates(session)==paths,"PRODUCTION_TRACE_PAIR_CHANGED")
    return snapshots["transcript_full.jsonl"],snapshots["transcript.jsonl"]


def paired_read_session_capture(contract,contract_sha,slot,observation,baseline,intent_sha):
    """Read a uniquely fresh, stable named local trace pair; no AGY call.

    Dormant until the actual transport boundary is established. A caller
    cannot use a supplied observation or baseline to activate this path.
    """
    from . import av_speech as m
    require_paired_live_transport()
    m.require(m.sha(intent_sha),"PRODUCTION_INTENT_HASH")
    full,short=_read_fresh_trace_pair(observation,baseline)
    return paired_capture_payload(contract,contract_sha,slot,observation,intent_sha,full,short)


def require_paired_live_transport():
    # No supplied boolean, receipt, test fixture or CLI flag may open this.
    # Actual client boundary evidence and separately approved implementation
    # must precede any production launch or reservation.
    raise b.BatchError("WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED")


def personal_stage(contract,contract_sha,slot,observation):
    """Minimum observed input binding, not an assertion of OS isolation."""
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.fields(observation,("schema","session_sha256","prompt_sha256","attachment_sha256",
             "executable_sha256","observed_model","observed_effort","media_envelope_sha256",
             "access_scope_review_pass","cost_review_pass","no_substitution"),
             "PERSONAL_STAGE_FIELDS")
    m.require(slot in ("A","B") and observation["schema"]=="wp5_personal_manual_stage_v1" and
              all(m.sha(observation[k]) for k in ("session_sha256","media_envelope_sha256")) and
              observation["prompt_sha256"]==next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot) and
              observation["attachment_sha256"]==contract["source_sha256"] and
              observation["executable_sha256"]==contract["executable_sha256"] and
              observation["observed_model"]==m.MODEL and observation["observed_effort"]==m.EFFORT and
              all(observation[k] is True for k in
                  ("access_scope_review_pass","cost_review_pass","no_substitution")),
              "PERSONAL_STAGE_IDENTITY")


def personal_stage_plan(contract,contract_sha,slot,plan):
    """V2 pre-dispatch plan: bind intended bytes, not an unobserved envelope.

    This is candidate evidence only. It neither proves attachment delivery
    nor authorizes the operator to attach, launch or submit anything.
    """
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.fields(plan,("schema","session_sha256","prompt_sha256","intended_media_sha256",
                   "executable_sha256","observed_model","observed_effort",
                   "access_scope_review_pass","cost_review_pass","no_substitution"),
             "PERSONAL_STAGE_PLAN_FIELDS")
    m.require(slot in ("A","B") and plan["schema"]=="wp5_personal_manual_stage_plan_v2" and
              m.sha(plan["session_sha256"]) and
              plan["prompt_sha256"]==next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot) and
              plan["intended_media_sha256"]==contract["source_sha256"] and
              plan["executable_sha256"]==contract["executable_sha256"] and
              plan["observed_model"]==m.MODEL and plan["observed_effort"]==m.EFFORT and
              all(plan[k] is True for k in
                  ("access_scope_review_pass","cost_review_pass","no_substitution")),
              "PERSONAL_STAGE_PLAN_IDENTITY")


def personal_capture_matches_plan(contract,contract_sha,slot,plan,observation):
    """Require the observed post-intent attachment to match the prior plan.

    The envelope digest still comes from actual capture evidence. Supplied
    observations remain unauthenticated and cannot open the live fence.
    """
    from . import av_speech as m
    personal_stage_plan(contract,contract_sha,slot,plan)
    personal_stage(contract,contract_sha,slot,observation)
    expected={k:v for k,v in observation.items()
              if k not in ("schema","attachment_sha256","media_envelope_sha256")}
    expected.update(schema="wp5_personal_manual_stage_plan_v2",
                    intended_media_sha256=observation["attachment_sha256"])
    m.require(plan==expected,"PERSONAL_CAPTURE_PLAN_MISMATCH")


def personal_capture_from_session(contract,contract_sha,slot,plan,observation,baseline,intent_sha):
    """Read-only candidate import, tied to a fresh native session.

    No dispatch or production mutation. Supplied baseline, plan and
    observation are not actual receipt authority.
    """
    from . import av_speech as m
    personal_capture_matches_plan(contract,contract_sha,slot,plan,observation)
    m.require(m.sha(intent_sha),"PERSONAL_INTENT_HASH")
    full,short=_read_fresh_trace_pair(observation,baseline)
    return personal_capture_payload(contract,contract_sha,slot,observation,intent_sha,full,short)


def personal_capture_payload(contract,contract_sha,slot,observation,intent_sha,full,short):
    """Canonical supplied capture; never dispatch, read live session or settle."""
    from . import av_speech as m
    personal_stage(contract,contract_sha,slot,observation)
    m.require(m.sha(intent_sha),"PERSONAL_INTENT_HASH")
    response,source=_trace_pair(slot,observation,full,short)
    return {"schema":"wp5_personal_manual_capture_v1","contract_sha256":contract_sha,
            "slot":slot,"observation":observation,"intent_sha256":intent_sha,
            "capture_source":source,"response_hex":response.hex(),"response_sha256":b.digest(response),
            "trace_hex":full.hex(),"trace_sha256":b.digest(full),
            "alias_hex":short.hex(),"alias_sha256":b.digest(short)}


def personal_capture_bytes(contract,contract_sha,slot,capture):
    """Validate the exact supplied raw trace pair before settlement/review."""
    from . import av_speech as m
    m.fields(capture,("schema","contract_sha256","slot","observation","intent_sha256",
              "capture_source","response_hex","response_sha256","trace_hex","trace_sha256",
              "alias_hex","alias_sha256"),"PERSONAL_CAPTURE_FIELDS")
    m.require(all(isinstance(capture[k],str) for k in ("trace_hex","alias_hex","response_hex")) and
              0<len(capture["trace_hex"])+len(capture["alias_hex"])<=2*b.MAX_LOG and
              len(capture["response_hex"])<=2*m.LIMIT,"PERSONAL_CAPTURE_SIZE")
    try:
        full,short=(bytes.fromhex(capture[k]) for k in ("trace_hex","alias_hex"))
    except ValueError:raise b.BatchError("AGY_V2_PERSONAL_CAPTURE_ENCODING") from None
    expected=personal_capture_payload(contract,contract_sha,slot,capture["observation"],
                                     capture["intent_sha256"],full,short)
    m.require(capture==expected,"PERSONAL_CAPTURE_CHANGED")
    return bytes.fromhex(expected["response_hex"])


def personal_capture_review(contract,contract_sha,slot,capture,review):
    """Check both raw traces, stage and result review before candidate scoring."""
    from . import av_speech as m
    raw=personal_capture_bytes(contract,contract_sha,slot,capture)
    m.personal_review_binding(contract_sha,slot,raw,review)
    m.require(review["session_sha256"]==capture["observation"]["session_sha256"] and
              review["attachment_sha256"]==contract["source_sha256"],
              "PERSONAL_CAPTURE_REVIEW_BINDING")
    return raw,review



def require_personal_live_transport():
    """Separate V5 gate; no inferred authority from supplied observations.

    The supported installed client's actual manual boundary has not been
    accepted. This is not a bypass or replacement of the V2 hard fence.
    """
    raise b.BatchError("WP5_PERSONAL_ACTUAL_CLIENT_BOUNDARY_UNVERIFIED")


def personal_capture_from_files(contract,contract_sha,slot,observation,intent_sha,
                                evidence_root,full_relative,short_relative):
    """Import exact supplied trace bytes; never read a live client or submit."""
    from . import av_speech as m
    full_path=b.safe_path(evidence_root,full_relative)
    short_path=b.safe_path(evidence_root,short_relative)
    m.require(full_path!=short_path,"PERSONAL_DISTINCT_TRACE_PATHS")
    full=b.read_bytes(full_path,limit=b.MAX_LOG)
    short=b.read_bytes(short_path,limit=b.MAX_LOG)
    return personal_capture_payload(contract,contract_sha,slot,observation,intent_sha,full,short)
