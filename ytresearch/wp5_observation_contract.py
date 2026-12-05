"""WP5-R: candidate observation fusion and a fail-closed preparation boundary.

There is no verified isolated pre-submission AGY transport in this revision.
No supplied report, operator declaration, or combination of candidates can
open the production gate. All reducers are offline and redact raw contents.
"""
from __future__ import annotations

import re

from . import research_batch as b
from . import wp5_final_preflight as final
from . import wp5_conpty as native

MATCH, MISMATCH, UNKNOWN = "MATCH", "MISMATCH", "UNKNOWN"
SHA = re.compile(r"[a-f0-9]{64}")
MODEL = "gemini-4-carbon-high"


def _sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def _dict(value):
    return value if isinstance(value, dict) else {}


def _row(state, reason, observed=None):
    return {"state": state, "reason": reason, "observed": observed}


def reduce_states(rows):
    states = {row["state"] for row in rows.values()}
    return MISMATCH if MISMATCH in states else (MATCH if states == {MATCH} else UNKNOWN)


def _boolean(obj, key, expected, *, negative_unknown=False):
    val = obj.get(key)
    if type(val) is not bool:
        return _row(UNKNOWN, "NOT_OBSERVED")
    if val == expected:
        return _row(MATCH, "CANDIDATE_MATCH", val)
    return _row(UNKNOWN if negative_unknown else MISMATCH,
                "CANDIDATE_NOT_OBSERVED" if negative_unknown else "CANDIDATE_CONFLICT", val)


def _count(obj, key, expected, *, absent_unknown=False, incomplete_unknown=False, limit=4097):
    value = obj.get(key)
    if type(value) is not int or not 0 <= value <= limit:
        return _row(UNKNOWN, "COUNT_NOT_AVAILABLE")
    if value == expected:
        return _row(MATCH, "COUNT_MATCH", value)
    if absent_unknown and value == 0:
        return _row(UNKNOWN, "CANDIDATE_NOT_VISIBLE", value)
    if incomplete_unknown:
        return _row(UNKNOWN, "INCOMPLETE_OBSERVATION", value)
    return _row(MISMATCH, "COUNT_CONFLICT", value)


def _hash(obj, key):
    return _row(MATCH, "IDENTITY_CANDIDATE_PRESENT") if _sha(obj.get(key)) else _row(UNKNOWN, "IDENTITY_NOT_AVAILABLE")


def uia_predicates(observation):
    """Each legacy positive predicate remains mandatory, with typed results."""
    obs = _dict(observation)
    ui = _dict(obs.get("uia"))
    proc = _dict(obs.get("process_candidates"))
    rows = {
        "foreground_stable": _boolean(obs, "foreground_stable_during_probe", True),
        "exact_prompt": _boolean(obs, "exact_public_prompt_candidate_observed", True, negative_unknown=True),
        "model_warning_absent": _boolean(obs, "model_warning_candidate_observed", False),
        "uia_not_truncated": _boolean(ui, "truncated", False, negative_unknown=True),
        "visible_incomplete_nodes": _count(ui, "visible_incomplete_nodes", 0, incomplete_unknown=True, limit=128),
        "carbon_high_footer": _count(ui, "visible_carbon_high_footer_nodes", 1, absent_unknown=True, limit=128),
        "media_label": _count(ui, "visible_media_label_nodes", 1, absent_unknown=True, limit=128),
        "process_not_truncated": _boolean(proc, "truncated", False, negative_unknown=True),
        "window_identity": _hash(obs, "terminal_window_identity_sha256"),
        "launcher_identity": _hash(proc, "launcher_candidate_sha256"),
        "child_identity": _hash(proc, "named_child_candidate_sha256"),
    }
    for name in ("flash_medium_footer", "neon_high_footer", "argon_high_footer",
                 "fallback_warning", "unavailable_warning", "effort_warning"):
        rows[name] = _count(ui, "visible_" + name + "_nodes", 0, limit=128)
    for name in ("launcher_candidates", "named_agy_descendants", "named_agy_processes"):
        rows[name] = _count(proc, name, 1, absent_unknown=True)
    # Do not report absent warnings/alternate labels as a positive observation
    # when UIA is incomplete. A positive contradiction still vetoes.
    if not ui or ui.get("truncated") is not False or rows["visible_incomplete_nodes"]["state"] != MATCH:
        for name in ("model_warning_absent", "flash_medium_footer", "neon_high_footer",
                     "argon_high_footer", "fallback_warning", "unavailable_warning", "effort_warning"):
            if rows[name]["state"] == MATCH:
                rows[name] = _row(UNKNOWN, "INCOMPLETE_UIA_SCOPE", rows[name]["observed"])
    if obs.get("window_identity_conflict") is True:
        rows["window_identity"] = _row(MISMATCH, "WINDOW_IDENTITY_CHANGED")
    return rows


def capability_summary(observation):
    """Bounded counters and known diagnostic codes only; no arbitrary strings."""
    obs = _dict(observation)
    ui = _dict(obs.get("uia"))
    allowed = ("POWERSHELL_NOT_FOUND", "UIA_TIMEOUT", "UIA_PROCESS_NONZERO",
               "UIA_PROCESS_UNAVAILABLE", "UIA_OUTPUT_LIMIT", "UIA_INVALID_JSON",
               "UIA_INVALID_COUNTS", "UIA_INVALID_PROMPT_COUNTS", "UIA_INVALID_VISIBLE_COUNTS",
               "UIA_COUNTS_OBSERVED", "UIA_REASON_UNAVAILABLE")
    failure = ("WP5_OBSERVER_TARGET_INVALID", "WP5_OBSERVER_WINDOWS_REQUIRED",
               "WP5_OBSERVER_WINDOW_UNAVAILABLE", "WP5_OBSERVER_WINDOW_IDENTITY_CHANGED",
               "WP5_OBSERVER_WINDOW_PROCESS_UNKNOWN", "OBSERVER_UNAVAILABLE")
    reason = obs.get("uia_diagnostic_reason")
    error = obs.get("observer_failure_code")
    names = ("nodes", "text_patterns", "value_patterns", "edit_nodes", "focused_edit_candidates",
             "exact_public_prompt_matches", "unreadable_prompt_candidates", "visible_text_nodes",
             "visible_prompt_candidate_nodes", "visible_model_label_nodes", "visible_media_label_nodes")
    return {"uia_diagnostic_reason": reason if reason in allowed else "UIA_REASON_UNAVAILABLE",
            "observer_failure_code": error if error in failure else None,
            "counts": {k: ui[k] if type(ui.get(k)) is int and 0 <= ui[k] <= 128 else None for k in names}}


def fuse(*, acp_report=None, conpty_report=None, uia_observation=None):
    """Historical/supplied channels are separate; no cross-session authority."""
    acp = {"state": UNKNOWN, "reason": "ACP_REPORT_NOT_AVAILABLE"}
    if acp_report is not None:
        try:
            if not isinstance(acp_report, dict) or acp_report.get("synthetic_only") is not False:
                raise b.BatchError("WP5_ACP_ACTUAL_REPORT_REQUIRED")
            sel = final.selection_evidence(acp_report, MODEL)
            acp = {"state": MATCH, "reason": "HISTORICAL_CONFIG_CANDIDATE_ONLY",
                   "session_candidate_sha256": sel["session_candidate_sha256"],
                   "prompt_capabilities": {k: sel["prompt_capabilities"][k]
                                           for k in ("image", "audio", "embeddedContext")}}
        except (b.BatchError, ValueError, TypeError, KeyError):
            acp = {"state": UNKNOWN, "reason": "ACP_REPORT_INVALID_OR_UNCORRELATED"}
    # A synthetic terminal transport result is not an AGY transport adapter.
    conpty = {"state": UNKNOWN, "reason": "CONPTY_AGY_TRANSPORT_UNVERIFIED",
              "synthetic_transport_pass": False,
              "current_native_handshake_schema_verified": False}
    cp = _dict(conpty_report)
    evidence = _dict(cp.get("evidence"))
    if (cp.get("synthetic_only") is True and cp.get("status") == "SYNTHETIC_TRANSPORT_PASS"
            and cp.get("reason") == "FIXED_SYNTHETIC_CHILD_ONLY"
            and cp.get("agy_transport_verified") is False
            and cp.get("live_execution_authorized") is False
            and type(cp.get("model_requests")) is int and cp["model_requests"] == 0
            and all(evidence.get(k) is True for k in ("completed", "drained", "marker_observed"))
            and evidence.get("truncated") is False and _sha(evidence.get("output_sha256"))
            and type(evidence.get("output_bytes")) is int and 23 <= evidence["output_bytes"] <= 65536):
        conpty["synthetic_transport_pass"] = True
    # Legacy reports remain historical candidate evidence only. The new
    # strict schema includes owned cleanup and single-write counts.
    conpty["current_native_handshake_schema_verified"] = native.verified_success(cp)
    ui = uia_predicates(uia_observation)
    return {"schema": "wp5_observation_fusion_v1",
            "acp": acp, "conpty": conpty,
            "uia": {"state": reduce_states(ui), "predicates": ui,
                    "capabilities": capability_summary(uia_observation)},
            "cross_transport_same_session_verified": False,
            "provider_model_verified": False, "effective_effort_verified": False,
            "current_prompt_verified": False, "native_mp4_delivery_verified": False,
            "isolated_no_submit_transport_verified": False,
            "status": "PREPARATION_BLOCKED_CONFLICT" if reduce_states(ui) == MISMATCH
                      else "PREPARATION_BLOCKED_NO_VERIFIED_TRANSPORT",
            "live_execution_authorized": False, "model_requests": 0}


def prepare(root, pid, index, *, acp_report=None, conpty_report=None, uia_observation=None):
    """Offline input identity + independent channel review, no staging or dispatch."""
    historical = final.historical_input(root, pid, index)
    observed = fuse(acp_report=acp_report, conpty_report=conpty_report,
                    uia_observation=uia_observation)
    return {"schema": "wp5_pre_reservation_preparation_v1",
            "state": "BLOCKED_BEFORE_APPROVAL_OR_RESERVATION",
            "history_input": historical, "observation": observed,
            "state_path": ["LOCAL_INPUT_VERIFIED", "CANDIDATES_REVIEWED",
                           "OBSERVATION_CONFLICT" if observed["status"] == "PREPARATION_BLOCKED_CONFLICT"
                           else "ISOLATED_TRANSPORT_UNVERIFIED", "BLOCKED"],
            "approval_created": False, "reservation_created": False,
            "submission_invited": False, "replay_authorized": False,
            "live_execution_authorized": False, "model_requests": 0}


def require_isolated_preparation():
    """Production fence, not a report/flag parser.

    A future adapter must enforce no generation during preparation and
    correlate the exact same session and current input. None exists today.
    Do not accept a supplied positive report as authority.
    """
    raise b.BatchError("WP5_ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED")
