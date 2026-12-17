"""Read-only final no-submit integration: historical bytes and candidate evidence.

No staging, write, approval, reservation, process, transport fallback or prompt
dispatch. A historical input is not a new executable plan. Even consistent
ACP and TUI observations cannot authorize generation.
"""
from __future__ import annotations

import re

from . import research_batch as b
from . import transcript_workflow as w
from . import wp5_offline_review as review

SHA = re.compile(r"[a-f0-9]{64}")


def _sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def historical_input(root, pid, index):
    root, base, plan = w.load(root, pid)
    if type(index) is not int or not 1 <= index <= len(plan["chunks"]):
        raise b.BatchError("WP5_FINAL_INPUT_INDEX_INVALID")
    window = plan["chunks"][index-1]
    binding = w.read_binding(root, base, pid, plan, window)
    if binding is None:
        raise b.BatchError("WP5_FINAL_HISTORICAL_INPUT_NOT_STAGED")
    record, _, batch = binding
    # read_binding independently checks both local copies and batch prompt.
    if (record["window"] != window or not _sha(record["media_sha256"])
            or batch["prompt_sha256"] != plan["prompt_sha256"]
            or plan["prompt_sha256"] != b.digest(b.PROMPT.encode("utf-8"))
            or batch["reference_sha256"] is not None
            or batch["reference_kind"] != "UNVERIFIED"):
        raise b.BatchError("WP5_FINAL_INPUT_IDENTITY_MISMATCH")
    return {"status": "HISTORICAL_LOCAL_INPUT_HASHES_VERIFIED",
            "plan_id": pid, "chunk_index": index, "window": window,
            "historical_model": plan["model"], "historical_effort": plan["effort"],
            "source_assets_sha256": plan["source_assets_sha256"],
            "prompt_sha256": batch["prompt_sha256"], "media_sha256": record["media_sha256"],
            "batch_id": record["batch_id"], "reference_supplied": False,
            "new_plan_created": False, "new_approval_created": False,
            "native_mp4_delivery_verified": False, "live_execution_authorized": False,
            "model_requests": 0}


def selection_evidence(report, model):
    review.model_plan(model, b.MODELS.get(model))
    if (not isinstance(report, dict) or report.get("schema") != "wp5_acp_probe_report_v1"
            or report.get("status") != "EXCHANGE_COMPLETE"
            or report.get("selection_requested") is not True
            or report.get("requested_model") != model
            or report.get("owned_child_stopped") is not True
            or report.get("reader_finished") is not True
            or report.get("generation_prompt_sent") is not False
            or report.get("live_execution_authorized") is not False
            or report.get("provider_usage_verified") is not False
            or type(report.get("script_submitted_model_requests")) is not int
            or report["script_submitted_model_requests"] != 0):
        raise b.BatchError("WP5_FINAL_SELECTION_EVIDENCE_INVALID")
    ex = report.get("exchange")
    if not isinstance(ex, dict):
        raise b.BatchError("WP5_FINAL_SELECTION_EVIDENCE_INVALID")
    protocol, selected = ex.get("protocol"), ex.get("selection")
    if not isinstance(protocol, dict) or not isinstance(selected, dict):
        raise b.BatchError("WP5_FINAL_SELECTION_EVIDENCE_INVALID")
    sid = protocol.get("session_candidate_sha256")
    changes = selected.get("changed_categories")
    hashes = selected.get("config_snapshot_sha256")
    final = selected.get("final_candidates")
    base = model[:-(len(b.MODELS[model])+1)]
    if (protocol.get("phase") != "SESSION_CANDIDATE" or not _sha(sid)
            or selected.get("session_candidate_sha256") != sid
            or selected.get("status") != "SAME_SESSION_CONFIG_READBACK_MATCH_CANDIDATE"
            or changes not in ([], ["model"], ["thought_level"], ["model", "thought_level"])
            or not isinstance(hashes, list) or len(hashes) != len(changes)+1
            or any(not _sha(h) for h in hashes)
            or report.get("attempted_methods") != ["initialize", "session/new"] + ["session/set_config_option"]*len(changes)
            or not isinstance(final, dict) or ex.get("session_options") != final
            or final.get("model_label_state") != "LABEL_MATCH_CANDIDATE"
            or final.get("effort_label_state") != "LABEL_MATCH_CANDIDATE"
            or final.get("current_known_model_candidate") not in (model, base)
            or final.get("current_known_effort_candidate") != b.MODELS[model]
            or final.get("effective_model") != "UNKNOWN" or final.get("effective_effort") != "UNKNOWN"):
        raise b.BatchError("WP5_FINAL_SELECTION_EVIDENCE_INVALID")
    caps = protocol.get("prompt_capabilities")
    if not isinstance(caps, dict) or any(type(caps.get(k)) is not bool
                                        for k in ("image", "audio", "embeddedContext")):
        raise b.BatchError("WP5_FINAL_SELECTION_EVIDENCE_INVALID")
    return {"status": "ACP_CONFIG_READBACK_CANDIDATE_ONLY",
            "requested_model": model, "requested_effort": b.MODELS[model],
            "session_candidate_sha256": sid, "prompt_capabilities": caps,
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
            "native_mp4_support": "UNKNOWN", "model_requests": 0,
            "live_execution_authorized": False}


def tui_candidates(statusline, hook, model, expected_session_sha256):
    """Correlate supplied TUI candidates only; never borrow an ACP session."""
    review.model_plan(model, b.MODELS.get(model))
    if not _sha(expected_session_sha256):
        raise b.BatchError("WP5_FINAL_TUI_SESSION_INVALID")
    if statusline is None or hook is None:
        return {"status": "TUI_EVIDENCE_MISSING", "same_session_candidate": False,
                "live_execution_authorized": False, "model_requests": 0}
    for value, schema in ((statusline, "wp5_statusline_candidate_v1"),
                          (hook, "wp5_preinvocation_candidate_v1")):
        if (not isinstance(value, dict) or value.get("schema") != schema
                or value.get("session_candidate_sha256") != expected_session_sha256
                or value.get("requested_model") != model
                or value.get("cwd_candidate_matches") is not True
                or value.get("live_execution_authorized") is not False
                or value.get("trusted_producer_verified") is not False):
            raise b.BatchError("WP5_FINAL_TUI_CANDIDATE_SCOPE_MISMATCH")
    labels = (statusline.get("model_label_state") == hook.get("model_label_state") == "LABEL_MATCH_CANDIDATE"
              and statusline.get("version_matches") is True and statusline.get("sandbox_candidate") is True
              and hook.get("public_prompt_candidate_matches") is True
              and hook.get("first_invocation_candidate") is True)
    return {"status": "TUI_LABELS_CORRELATED_CANDIDATE_ONLY" if labels else "TUI_LABELS_UNKNOWN_OR_MISMATCH",
            "same_session_candidate": True, "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
            "actual_prompt_identity": "UNKNOWN", "actual_media_identity": "UNKNOWN",
            "hook_termination_verified": False, "live_execution_authorized": False, "model_requests": 0}


def assess(root, pid, index, model, report):
    historical = historical_input(root, pid, index)
    selector = selection_evidence(report, model)
    # Assert the production fence, do not replace it with any candidate.
    try:
        b.require_live_model_verification(model, b.MODELS[model])
    except b.BatchError as exc:
        fence = b.public_error_code(exc)
    else:
        raise b.BatchError("WP5_FINAL_LIVE_FENCE_UNEXPECTEDLY_OPEN")
    return {"status": "NO_SUBMIT_PREFLIGHT_COMPLETE_LIVE_BLOCKED",
            "historical_input": historical, "selection_evidence": selector,
            "production_model_fence": fence,
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
            "actual_prompt_identity": "UNKNOWN", "actual_media_identity": "UNKNOWN",
            "actual_statusline_integration_verified": False,
            "actual_preinvocation_termination_verified": False,
            "live_dispatch_and_settlement_verified": False,
            "remaining_live_blockers": ["TRUSTED_EFFECTIVE_MODEL_AND_EFFORT",
                "REAL_NATIVE_MP4_INPUT_CONTRACT", "CURRENT_PROMPT_AND_MP4_IDENTITY",
                "LIVE_DISPATCH_AND_SETTLEMENT_INTEGRATION", "SEPARATE_LIVE_APPROVAL"],
            "new_approval_created": False, "live_execution_authorized": False, "model_requests": 0}
