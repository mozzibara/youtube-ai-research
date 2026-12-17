"""WP5-T offline transport feasibility and exact input/evidence contract.

No prompt construction for real media, no AGY launch, no approval mutation.
A prior ACP config snapshot is not a current session or provider proof.
"""
from __future__ import annotations

import re

from . import production_controller as p
from . import research_batch as b
from . import transcript_controller as c
from . import transcript_workflow as w
from . import wp5_final_preflight as f
from . import wp5_observation_contract as o
from . import wp5_offline_review as offline
from . import wp5_release_acceptance as release
from . import wp5_tui_launch as tui

SHA = re.compile(r"[a-f0-9]{64}")
MODEL = release.MODEL


def _hash(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def _require(condition):
    if not condition:
        raise b.BatchError("WP5_TRANSPORT_EVIDENCE_SCOPE_MISMATCH")


def saved_selection(raw, expected_sha, executable_sha):
    """Re-use the pinned final no-submit wrapper, never reconnect or replay."""
    _require(_hash(expected_sha) and _hash(executable_sha)
             and isinstance(raw, bytes) and 0 < len(raw) <= offline.MAX_ARTIFACT
             and b.digest(raw) == expected_sha)
    obj = offline.strict_json(raw)
    _require(isinstance(obj, dict)
             and obj.get("schema") == "wp56_final_no_submit_acceptance_v1"
             and obj.get("status") == "FINAL_NO_SUBMIT_CHECKS_COMPLETE_LIVE_BLOCKED"
             and obj.get("production_history_unchanged") is True
             and obj.get("baseline_and_intent_preserved") is True
             and obj.get("prior_connection_replayed") is False
             and obj.get("prior_diagnostic_replayed") is False
             and obj.get("global_settings_changed_by_script") is False
             and obj.get("live_execution_authorized") is False
             and obj.get("provider_usage_verified") is False
             and type(obj.get("script_submitted_model_requests")) is int
             and obj["script_submitted_model_requests"] == 0)
    checks = obj.get("checks")
    _require(isinstance(checks, dict))
    executable, report, historical = (checks.get(k) for k in ("executable", "acp_selection", "historical_input"))
    _require(isinstance(executable, dict) and executable.get("sha256") == executable_sha
             and executable.get("status") == "SAME_NATIVE_EXECUTABLE_AS_BASELINE"
             and isinstance(report, dict) and report.get("synthetic_only") is False
             and report.get("descendant_cleanup_verified") is False
             and isinstance(historical, dict)
             and historical.get("status") == "HISTORICAL_LOCAL_INPUT_HASHES_VERIFIED")
    selection = f.selection_evidence(report, MODEL)
    preflight = checks.get("preflight")
    _require(isinstance(preflight, dict) and preflight.get("selection_evidence") == selection
             and preflight.get("historical_input") == historical
             and preflight.get("live_execution_authorized") is False)
    return report, selection, historical


def media_contract(size, capabilities):
    """ACP v1 resource-blob is an encoding candidate, not video ingress."""
    if type(size) is not int or not 0 < size <= b.MAX_MEDIA:
        raise b.BatchError("WP5_TRANSPORT_MEDIA_SIZE_INVALID")
    if capabilities is not None and (not isinstance(capabilities, dict)
            or set(capabilities) != {"image", "audio", "embeddedContext"}
            or any(type(x) is not bool for x in capabilities.values())):
        raise b.BatchError("WP5_TRANSPORT_CAPABILITY_INVALID")
    caps = capabilities or {}
    return {"mime_type": "video/mp4", "media_bytes": size,
            "base64_payload_bytes_estimate": 4 * ((size + 2) // 3),
            "standard_video_content_block": False,
            "embedded_resource_blob_candidate": caps.get("embeddedContext") is True,
            "resource_link_is_native_video_proof": False,
            "image_or_audio_substitution_allowed": False,
            "audio_capability": caps.get("audio"),
            "native_mp4_delivery_verified": False,
            "provider_media_ingress_verified": False,
            "actual_payload_constructed": False}


def preflight(root, pid, executable_sha, *, selection_raw=None, selection_sha=None,
              conpty_report=None, uia_observation=None):
    """Check exact historical clone, evidence and ledger under lock, never reserve."""
    if not _hash(executable_sha):
        raise b.BatchError("WP5_TRANSPORT_EXECUTABLE_PIN_REQUIRED")
    if (selection_raw is None) != (selection_sha is None):
        raise b.BatchError("WP5_TRANSPORT_EVIDENCE_PIN_REQUIRED")
    report = selection = historical = None
    if selection_raw is not None:
        report, selection, historical = saved_selection(selection_raw, selection_sha, executable_sha)
    with c.controller_lock(root) as root:
        slot = release._slot(root, pid)
        _require(_hash(slot["lineage_sha256"]))
        lineage = b.parse_json(b.read_bytes(b.safe_path(root, w.base_for(pid) / "wp5-release-lineage.json")))
        if historical is not None:
            for key in ("media_sha256", "prompt_sha256", "source_assets_sha256", "window"):
                _require(historical.get(key) == slot[key])
            _require(historical.get("plan_id") == lineage["historical_plan_id"]
                     and historical.get("batch_id") == lineage["historical_batch_id"])
            # Re-validate original source using the current local binding.
            _require(f.historical_input(root, lineage["historical_plan_id"], 1) == historical)
        _, base, plan = b.load_plan(root, slot["batch_id"])
        _, media = b.workspace(root, base, plan["jobs"][0], plan)
        size = media.stat().st_size
        tui.resolve(executable_sha)  # read/hash only, never execute
        policy, policy_sha = p.load_policy(root)
        inv = p.inventory(root, policy, policy_sha)
        ledger = p.summary(policy, policy_sha, inv)
        rows = [row for row in ledger["states"] if row["plan_id"] == pid and row["chunk_index"] == 1]
        _require(len(rows) == 1)
        binding = {"schema": "wp5_transport_input_binding_v1", "slot": slot,
                   "native_executable_sha256": executable_sha, "media_bytes": size,
                   "historical_selection_report_sha256": selection_sha,
                   "historical_acp_session_candidate_sha256": (
                       selection["session_candidate_sha256"] if selection else None),
                   "policy_sha256": policy_sha, "ledger_summary_sha256": b.digest(b.json_bytes(ledger))}
        fusion = o.fuse(acp_report=report, conpty_report=conpty_report, uia_observation=uia_observation)
        # Historical evidence is deliberately not a current session binding.
        return {"schema": "wp5_transport_preflight_v1",
                "status": "BLOCKED_BEFORE_APPROVAL_OR_RESERVATION",
                "binding": binding, "binding_sha256": b.digest(b.json_bytes(binding)),
                "media_contract": media_contract(size, selection["prompt_capabilities"] if selection else None),
                "observation": fusion, "ledger": {"state": rows[0]["state"],
                    "generation_count": ledger["generation_count"],
                    "consumed_or_reserved": ledger["consumed_or_reserved"],
                    "cumulative_consumed_or_reserved": ledger["cumulative_consumed_or_reserved"],
                    "remaining_calls": ledger["remaining_calls"]},
                "preferred_transport": "ACP_RESEARCH_ONLY",
                "conpty_fallback": "BLOCKED_UNVERIFIED_OWNED_TRANSPORT_AND_MEDIA",
                "uia_role": "OBSERVATION_ONLY", "automatic_transport_fallback": False,
                "state_path": ["INPUT_BOUND", "HISTORICAL_EVIDENCE_REVIEWED",
                               "CURRENT_SESSION_UNVERIFIED", "NATIVE_MP4_UNVERIFIED", "BLOCKED"],
                "current_session_verified": False, "provider_model_verified": False,
                "native_mp4_delivery_verified": False, "approval_created": False,
                "reservation_created": False, "submission_invited": False,
                "agy_launched": False, "live_execution_authorized": False,
                "replay_authorized": False, "model_requests": 0}
