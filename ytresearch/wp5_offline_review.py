"""Pure WP5 model-selection and evidence review. No process or GUI adapter.

Official CLI documentation describes variant slugs, base+effort and statusline
JSON. These functions parse supplied artifacts only. They cannot authenticate
their source, change settings, launch AGY, grant approvals or submit prompts.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

from . import research_batch as b

MAX_ARTIFACT = 128 * 1024
VERSION = "1.5.16"
SHA = re.compile(r"[a-f0-9]{64}")
NAMES = {
    "gemini-3.8-flash-medium": "Gemini 3.8 Flash (Medium)",
    "gemini-3.8-flash-high": "Gemini 3.8 Flash (High)",
    "gemini-4-hydrogen-high": "Gemini 4 Hydrogen (High)",
    "gemini-4-neon-high": "Gemini 4 Neon (High)",
    "gemini-4-carbon-high": "Gemini 4 Carbon (High)",
    "gemini-4-argon-high": "Gemini 4 Argon (High)",
}
# The two observed fallback combinations are quarantined. Other combinations
# are unverified, not safe by elimination. Historical plans stay unchanged.
OBSERVED_RISKS = {
    "gemini-3.8-flash-medium": "OBSERVED_MODEL_UNAVAILABLE_FALLBACK",
    "gemini-4-argon-high": "OBSERVED_EFFORT_UNSUPPORTED_FALLBACK",
}


def model_plan(model, effort):
    if not isinstance(model, str) or model not in NAMES or effort != b.MODELS[model]:
        raise b.BatchError("WP5_MODEL_SELECTION_INVALID")
    base = model[:-(len(effort)+1)]
    return {"historical_model": model, "historical_effort": effort,
            "legacy_variant_plus_effort": OBSERVED_RISKS.get(model, "UNVERIFIED"),
            "candidate_variant_only": ["--model", model],
            "candidate_base_plus_effort": ["--model", base, "--effort", effort],
            "required_future_flags": ["--dangerously-skip-permissions", "--sandbox"],
            "candidate_only": True, "version_scope": VERSION,
            "account_availability": "UNKNOWN", "live_execution_authorized": False,
            "model_requests": 0}


def parse_catalog(raw):
    """Conservative parser for supplied documented slug/display rows."""
    if not isinstance(raw, bytes) or len(raw) > MAX_ARTIFACT:
        raise b.BatchError("WP5_CATALOG_SIZE_INVALID")
    try:
        lines = raw.decode("utf-8-sig").splitlines()
    except UnicodeError:
        raise b.BatchError("WP5_CATALOG_ENCODING_INVALID") from None
    matches = set()
    ambiguous = set()
    seen = set()
    for line in lines:
        match = re.fullmatch(r"\s*(gemini-[a-z0-9.-]{1,70})\s+(.{1,100})\s*", line)
        if not match:
            continue
        slug, label = match.groups()
        if slug not in NAMES:
            continue
        if slug in seen or label.strip() != NAMES[slug]:
            ambiguous.add(slug)
        seen.add(slug)
        if label.strip() == NAMES[slug]:
            matches.add(slug)
    return {"source": "SUPPLIED_CATALOG_UNAUTHENTICATED",
            "exact_known_rows": sorted(matches - ambiguous),
            "ambiguous_known_rows": sorted(ambiguous),
            "account_availability": "UNKNOWN", "live_execution_authorized": False,
            "model_requests": 0}


def strict_json(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_ARTIFACT:
        raise b.BatchError("WP5_EVIDENCE_SIZE_INVALID")
    def pairs(items):
        result = {}
        for key, val in items:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = val
        return result
    def bad_constant(_):
        raise ValueError("nonfinite")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs,
                          parse_constant=bad_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise b.BatchError("WP5_EVIDENCE_JSON_INVALID") from None


def statusline_candidate(raw, model, effort):
    """Reduce a supplied statusline JSON to bounded labels, never raw fields."""
    model_plan(model, effort)
    obj = strict_json(raw)
    if not isinstance(obj, dict):
        raise b.BatchError("WP5_STATUSLINE_SHAPE_INVALID")
    info = obj.get("model")
    state = "UNKNOWN"
    if obj.get("version") == VERSION and isinstance(info, dict):
        ident, label, level = info.get("id"), info.get("display_name"), info.get("effort")
        if all(isinstance(x, str) for x in (ident, label, level)):
            known = [m for m, name in NAMES.items() if ident in (m, name) and label == name]
            if len(known) == 1:
                state = ("LABEL_MATCH_CANDIDATE" if known[0] == model and level == effort
                         else "LABEL_MISMATCH_CANDIDATE")
    return {"source": "SUPPLIED_STATUSLINE_UNAUTHENTICATED", "model_label_state": state,
            "version_matches": obj.get("version") == VERSION,
            "idle_candidate": obj.get("agent_state") == "idle",
            "sandbox_candidate": isinstance(obj.get("sandbox"), dict)
                                  and obj["sandbox"].get("enabled") is True,
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
            "prompt_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}


def audit_report(raw):
    """Review completed historical no-submit report without touching its root.

    A structurally consistent report is still untrusted evidence. Negative
    evidence is retained; unknowns cannot be promoted even by a matching label.
    """
    obj = strict_json(raw)
    if not isinstance(obj, dict) or obj.get("status") != "LOCAL_DIFFERENTIAL_DIAGNOSTIC_COMPLETE_NOT_LIVE_APPROVAL":
        raise b.BatchError("WP5_REVIEW_REPORT_INVALID")
    diag = obj.get("diagnostic")
    if not isinstance(diag, dict) or diag.get("schema") != "wp5_no_submit_capability_report_v1":
        raise b.BatchError("WP5_REVIEW_REPORT_INVALID")
    if ("status" in diag and diag["status"] != "CAPABILITY_PROBE_COMPLETE_NOT_AUTOMATION_APPROVAL"):
        raise b.BatchError("WP5_REVIEW_REPORT_INVALID")
    for src in (obj, diag):
        if (src.get("live_execution_authorized") is not False
                or src.get("provider_usage_verified") is not False
                or src.get("auto_capability_verified") is not False
                or src.get("assisted_capability_verified") is not False
                or type(src.get("script_submitted_model_requests")) is not int
                or src["script_submitted_model_requests"] != 0
                or "model_requests" not in src or src["model_requests"] is not None):
            raise b.BatchError("WP5_REVIEW_UNSAFE_OR_CONTRADICTORY_REPORT")
    if (obj.get("production_history_unchanged") is not True or obj.get("new_approval_created") is not False
            or any(not isinstance(obj.get(k), str) or not SHA.fullmatch(obj[k])
                   for k in ("history_sha256", "archive_status_sha256"))
            or any(type(obj.get(k)) is not int or obj[k] < 0
                   for k in ("consumed_or_reserved", "cumulative_consumed_or_reserved", "remaining_calls"))
            or obj["cumulative_consumed_or_reserved"] < obj["consumed_or_reserved"]
            or diag.get("window_close_status") not in ("CLOSED", "ALREADY_CLOSED")):
        raise b.BatchError("WP5_REVIEW_REPORT_INVALID")
    # Historical reports are candidate evidence only. Reject contradictory
    # nested claims when present rather than quietly downgrading them.
    for src in (obj, diag):
        if any(k in src and src[k] != "UNKNOWN" for k in
               ("actual_model", "actual_effort", "model_availability")):
            raise b.BatchError("WP5_REVIEW_UNSAFE_OR_CONTRADICTORY_REPORT")
    trace = diag.get("trace_summary")
    if (not isinstance(trace, dict) or trace.get("state") not in (
            "NO_NEW_SESSION_OBSERVED", "NO_USER_OR_MODEL_ROWS_OBSERVED", "NO_TRACE_OBSERVED")
            or any(k not in trace or (trace[k] is not None and
                   (type(trace[k]) is not int or trace[k] != 0)) for k in ("user_rows", "model_rows"))):
        raise b.BatchError("WP5_REVIEW_TRACE_CONTRADICTION")
    if (trace["state"] == "NO_TRACE_OBSERVED" and
            any(trace[k] is not None for k in ("user_rows", "model_rows"))) or (
            trace["state"] != "NO_TRACE_OBSERVED" and
            any(trace[k] != 0 for k in ("user_rows", "model_rows"))):
        raise b.BatchError("WP5_REVIEW_TRACE_CONTRADICTION")
    selection = model_plan(diag.get("requested_model"), diag.get("requested_effort"))
    decl = diag.get("operator_observation")
    names = ("requested_model_label_visible", "requested_effort_label_visible",
             "full_public_prompt_visible", "one_media_chip_visible", "blocking_dialog_visible")
    answers = dict.fromkeys(names, "U")
    if decl is not None:
        if (not isinstance(decl, dict) or decl.get("state") not in ("OPERATOR_DECLARATION_ONLY", "UNAVAILABLE")
                or not isinstance(decl.get("answers"), dict) or set(decl["answers"]) != set(names)
                or any(v not in ("Y", "N", "U") for v in decl["answers"].values())
                or (decl["state"] == "UNAVAILABLE" and any(v != "U" for v in decl["answers"].values()))):
            raise b.BatchError("WP5_REVIEW_OPERATOR_DECLARATION_INVALID")
        answers = decl["answers"]
    before, after = diag.get("ready_observation"), diag.get("observation")
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise b.BatchError("WP5_REVIEW_OBSERVATION_INVALID")
    for obs in (before, after):
        if (any(k in obs and obs[k] is not False for k in
                ("live_execution_authorized", "auto_capability_verified", "assisted_capability_verified",
                 "provider_usage_verified", "visible_text_is_current_input_proof"))
                or any(k in obs and obs[k] != "UNKNOWN" for k in
                       ("model", "effort", "readiness", "prompt_identity", "media_identity",
                        "agy_child_identity", "prior_submission"))
                or ("model_requests" in obs and (type(obs["model_requests"]) is not int or obs["model_requests"] != 0))):
            raise b.BatchError("WP5_REVIEW_UNSAFE_OR_CONTRADICTORY_REPORT")
    from .wp5_observer import compare_stages
    comparison = compare_stages(before, after)
    reasons = []
    if answers[names[0]] == "N":
        reasons.append("OPERATOR_MODEL_LABEL_MISMATCH")
    if answers[names[1]] == "N":
        reasons.append("OPERATOR_EFFORT_LABEL_MISMATCH")
    if answers[names[2]] == "N" or answers[names[3]] == "N" or answers[names[4]] == "Y":
        reasons.append("OPERATOR_STAGING_MISMATCH")
    if any(obs.get("model_warning_candidate_observed") is True for obs in (before, after)):
        reasons.append("AUTOMATIC_WARNING_CANDIDATE")
    if any(obs.get("uia_available") is not True for obs in (before, after)):
        reasons.append("UIA_EVIDENCE_INCOMPLETE")
    if any(obs.get("foreground_stable_during_probe") is not True for obs in (before, after)):
        reasons.append("FOREGROUND_UNSTABLE_OR_UNKNOWN")
    if not comparison["same_window_candidate"] or not comparison["same_named_agy_child_candidate"]:
        reasons.append("PROCESS_CONTINUITY_UNVERIFIED")
    return {"status": "HISTORICAL_EVIDENCE_REVIEW_ONLY", "source_sha256": b.digest(raw),
            "operator_answers": answers, "model_selection": selection,
            "negative_or_missing_evidence": reasons,
            "same_window_candidate": comparison["same_window_candidate"],
            "same_named_agy_child_candidate": comparison["same_named_agy_child_candidate"],
            "trace_state": trace["state"], "reported_remaining_calls": obj["remaining_calls"],
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
            "provider_usage_verified": False, "prompt_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "auto_capability_verified": False, "assisted_capability_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def read_artifact(path):
    p = Path(path)
    if not p.is_file() or p.stat().st_size > MAX_ARTIFACT:
        raise b.BatchError("WP5_EVIDENCE_FILE_INVALID")
    with p.open("rb") as f:
        raw = f.read(MAX_ARTIFACT + 1)
    if len(raw) > MAX_ARTIFACT:
        raise b.BatchError("WP5_EVIDENCE_SIZE_INVALID")
    return raw


def review(*, report=None, catalog=None, statusline=None, model=None):
    if statusline is not None and model is None:
        raise b.BatchError("WP5_STATUSLINE_MODEL_REQUIRED")
    result = {"status": "OFFLINE_REVIEW_ONLY", "model_plans": [model_plan(m, b.MODELS[m]) for m in NAMES],
              "historical_report": audit_report(read_artifact(report)) if report is not None else None,
              "catalog": parse_catalog(read_artifact(catalog)) if catalog is not None else None,
              "statusline": statusline_candidate(read_artifact(statusline), model, b.MODELS[model])
                            if statusline is not None else None,
              "live_execution_authorized": False, "model_requests": 0}
    return result
