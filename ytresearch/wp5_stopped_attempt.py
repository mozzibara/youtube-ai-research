"""Read-only audit and explicit permanent review of a stopped release attempt.

No model, GUI, subprocess, recovery, retry, refund or provider-non-use claim.
The existing ledger review is the only mutation and requires operator consent.
"""
from __future__ import annotations

from . import research_batch as b
from . import transcript_controller as c
from . import production_controller as p
from . import wp5_release_acceptance as release


def _require(condition):
    if not condition:
        raise b.BatchError("WP5_STOPPED_RELEASE_EVIDENCE_MISMATCH")


def _raw(root, path):
    return b.read_bytes(b.safe_path(root, path))


def _audit_locked(root, contract, expected_sha, run_id):
    if not release.is_experiment(contract):
        raise b.BatchError("WP5_STOPPED_RELEASE_EXPERIMENT_REQUIRED")
    inv, slots, consumed = release._validate(root, contract, expected_sha)
    slot = slots[0]
    _require(consumed == 1 and slot["state"] in ("RESERVED_UNRESOLVED", "REVIEWED_FAILURE"))
    policy, sha = p.load_policy(root, slot["policy_sha256"])
    _require(policy["plans"] == [slot["plan_id"]] and policy["total_calls"] == 1)
    rows = [row for row in inv["rows"] if row["plan_id"] == slot["plan_id"]
            and row["index"] == 1 and row["batch_id"] == slot["batch_id"]]
    _require(len(rows) == 1)
    row = rows[0]
    folder = row["base"] / row["job"]["id"]
    start = p.read_run_start(root, run_id)
    _require(start["policy_sha256"] == sha and start["plan_id"] == slot["plan_id"]
             and start["requested_count"] == 1)
    start_sha = b.digest(b.json_bytes(start))
    end = p.optional(root, p.control_path(run_id, "end.json"))
    _require(end == {"start_sha256": start_sha, "status": "STOPPED_OR_FAILED",
                     "reserved": 1, "settled": 0})
    reservation_raw = _raw(root, p.file_for(row, "reservations"))
    _require(b.parse_json(reservation_raw) == p.reservation(row, sha))
    reservation_sha = b.digest(reservation_raw)
    progress = p.optional(root, p.control_path(run_id, "progress/0001.json"))
    _require(progress == {"start_sha256": start_sha, "sequence": 1, "phase": "RESERVED",
                         "chunk_index": 1, "reserved": 1, "settled": 0,
                         "ledger_record_sha256": reservation_sha})
    claim_raw = _raw(root, folder / "claim.json")
    _require(b.parse_json(claim_raw) == {"job": row["job"], "reservation": "POSSIBLE_SUBMISSION"})
    marker_raw = _raw(root, folder / "wp5-release-experiment-launch.json")
    _require(b.parse_json(marker_raw) == {"contract_sha256": expected_sha,
            "permit": {"plan_id": slot["plan_id"], "index": 1, "policy_sha256": sha},
            "claim_sha256": b.digest(claim_raw)})
    launch_raw = _raw(root, folder / "tui-launch-candidate.json")
    launch = b.parse_json(launch_raw)
    _require(isinstance(launch, dict) and launch.get("requested_model") == release.MODEL
             and launch.get("requested_effort") == "high"
             and launch.get("native_executable_sha256") == contract["native_executable_sha256"]
             and launch.get("live_execution_authorized") is False
             and launch.get("selection_candidate_only") is True)
    obs_raw = _raw(root, folder / "wp5-release-tui-observation.json")
    obs = b.parse_json(obs_raw)
    _require(isinstance(obs, dict) and obs.get("status") == "TUI_STAGED_UNKNOWN_OR_MISMATCH")
    forbidden = ("wp5-manual-submit-intent.json", "response.txt", "receipt.json", "live-pilot.json",
                 "live-session.snapshot", "live-session-alias.snapshot", "wp5-trace-pair-evidence.json",
                 "wp5-post-close-recovery.json", "wp4-recovery-attestation.json")
    absent = all(not b.safe_path(root, folder / name).exists() for name in forbidden)
    _require(not b.safe_path(root, p.file_for(row, "settlements")).exists())
    baseline_raw = _raw(root, folder / "session-baseline.json")
    baseline = b.parse_json(baseline_raw)
    names = baseline.get("directory_names") if isinstance(baseline, dict) else None
    _require(isinstance(names, list) and len(names) <= 10000
             and all(isinstance(name, str) for name in names) and len(set(names)) == len(names)
             and baseline.get("schema") == "wp1_session_baseline_v1")
    after = b.fresh_brain_dirs()
    new_count = missing_count = None
    if after is not None:
        new_count = len(after[1] - set(names))
        missing_count = len(set(names) - after[1])
    eligible = absent and new_count == missing_count == 0 and slot["state"] == "RESERVED_UNRESOLVED"
    report = {"schema": "wp5_stopped_release_audit_v1", "contract_sha256": expected_sha,
              "policy_sha256": sha, "run_id": run_id, "plan_id": slot["plan_id"],
              "batch_id": slot["batch_id"], "state": slot["state"],
              "reservation_sha256": reservation_sha, "claim_sha256": b.digest(claim_raw),
              "launch_marker_sha256": b.digest(marker_raw), "launch_candidate_sha256": b.digest(launch_raw),
              "observation_sha256": b.digest(obs_raw), "baseline_sha256": b.digest(baseline_raw),
              "run_start_sha256": start_sha, "run_end_sha256": b.digest(b.json_bytes(end)),
              "run_progress_sha256": b.digest(b.json_bytes(progress)),
              "submission_and_capture_artifacts_absent": absent,
              "individual_predicates_saved": obs.get("individual_predicates_saved") is True,
              "new_session_directory_count": new_count, "missing_baseline_directory_count": missing_count,
              "new_consumed_or_reserved": consumed, "remaining_ceiling_not_authorization": 0,
              "review_eligible_after_operator_inactive_confirmation": eligible,
              "status": ("REVIEWED_FAILURE_PRESERVED" if slot["state"] == "REVIEWED_FAILURE"
                         else "PRE_SUBMIT_FAILURE_REVIEW_CANDIDATE" if eligible
                         else "STOP_EVIDENCE_INCOMPLETE_NO_REPLAY"),
              "provider_usage_verified": False, "actual_provider_requests": None,
              "reservation_refund_authorized": False, "replay_authorized": False,
              "live_execution_authorized": False, "release_ready": False, "model_requests": 0}
    return report


def audit(root, contract, expected_sha, run_id):
    with c.controller_lock(root) as root:
        body = _audit_locked(root, contract, expected_sha, run_id)
        return {**body, "audit_sha256": b.digest(b.json_bytes(body))}


def review_binding_locked(root, row, scope, operator_digest):
    """Recheck exact evidence under the existing production review lock."""
    if not isinstance(scope, dict) or set(scope) != {"contract", "contract_sha256", "run_id", "audit_sha256"}:
        raise b.BatchError("WP5_STOPPED_RELEASE_REVIEW_SCOPE_INVALID")
    report = _audit_locked(root, scope["contract"], scope["contract_sha256"], scope["run_id"])
    digest = b.digest(b.json_bytes(report))
    if (digest != scope["audit_sha256"] or report["plan_id"] != row["plan_id"]
            or report["batch_id"] != row["batch_id"]
            or report["review_eligible_after_operator_inactive_confirmation"] is not True):
        raise b.BatchError("WP5_STOPPED_RELEASE_REVIEW_BLOCKED")
    return b.digest(b.json_bytes({"schema": "wp5_stopped_release_review_binding_v1",
                                  "audit_sha256": digest, "operator_review_sha256": operator_digest}))


def review(root, contract, expected_sha, run_id, audit_sha256, *, actor, reason, confirmed_inactive=False):
    if not release.is_experiment(contract) or not isinstance(contract.get("slots"), list) or len(contract["slots"]) != 1:
        raise b.BatchError("WP5_STOPPED_RELEASE_EXPERIMENT_REQUIRED")
    slot = contract["slots"][0]
    if not isinstance(slot, dict):
        raise b.BatchError("WP5_STOPPED_RELEASE_REVIEW_SCOPE_INVALID")
    scope = {"contract": contract, "contract_sha256": expected_sha, "run_id": run_id,
             "audit_sha256": audit_sha256}
    result = p.review(root, slot["plan_id"], 1, actor=actor, reason=reason,
                      confirmed_inactive=confirmed_inactive, stopped_release=scope)
    return {"status": "REVIEWED_FAILURE_CONSUMED_NO_REPLAY", "ledger": result,
            "audit_sha256": audit_sha256, "provider_usage_verified": False,
            "reservation_refund_authorized": False, "replay_authorized": False,
            "live_execution_authorized": False, "release_ready": False, "model_requests": 0}
