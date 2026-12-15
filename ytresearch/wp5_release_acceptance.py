"""Bounded two-step acceptance contract over the existing WP4/WP5 ledger.

Preview and audit never submit or create approvals. The optional production
step fence is evaluated under the existing controller lock. The default
model quarantine remains; an explicit one-shot experiment has its own schema.
Exactly one separate approval generation and
one possible submission per slot; no replay, fallback, or budget refund.
"""
from __future__ import annotations

import re

from . import research_batch as b
from . import transcript_workflow as w
from . import transcript_controller as c
from . import production_controller as p
from . import wp6_workspace as x

MODEL = "gemini-4-carbon-high"
SHA = re.compile(r"[a-f0-9]{64}")
SCHEMA = "wp5_release_acceptance_contract_v1"
EXPERIMENT_SCHEMA = "wp5_release_one_shot_experiment_v1"
EXPERIMENT_FIELD = "release_experimental_one_shot"


def is_experiment(contract):
    return isinstance(contract, dict) and contract.get("schema") == EXPERIMENT_SCHEMA


def _experiment_scope(slots, chain):
    if len(slots) != 1 or not _hash(slots[0].get("lineage_sha256")):
        raise b.BatchError("WP5_RELEASE_EXPERIMENT_EXACT_SINGLE_CLONE_REQUIRED")
    if any(record and record.get(EXPERIMENT_FIELD) is True for _, _, record in chain):
        raise b.BatchError("WP5_RELEASE_EXPERIMENT_ALREADY_USED")


def bind_approval_proposal(proposal, scope):
    if not is_experiment(scope["contract"]):
        return proposal
    bound = {"generation_proposal_sha256": proposal["proposal_sha256"],
             "release_contract_sha256": scope["contract_sha256"],
             "experimental_one_shot": True}
    return {**proposal, "proposal_sha256": b.digest(b.json_bytes(bound)),
            "experimental_approval_binding": bound,
            "preparation_status": "BLOCKED_NO_VERIFIED_ISOLATED_TRANSPORT",
            "provider_model_verified": False, "native_mp4_delivery_verified": False}


def _hash(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def clone_300s(root, historical_pid, expected_media_sha256):
    """Stage a NEW Carbon plan from an exact existing full 300s input.

    No re-encode, reference, download, model, approval or claim. The old
    source identity and physical window are retained. An incomplete target
    is never silently repaired or overwritten.
    """
    if not _hash(expected_media_sha256):
        raise b.BatchError("WP5_RELEASE_EXPECTED_MEDIA_SHA_REQUIRED")
    with c.controller_lock(root) as root:
        old_policy, policy_sha = p.load_policy(root)
        inv = p.inventory(root, old_policy, policy_sha)
        if inv["blocked"] or inv["paused"] or inv["pending"]:
            raise b.BatchError("WP5_RELEASE_PRIOR_GENERATION_NOT_TERMINAL")
        if not inv["closed"] and old_policy["total_calls"] != inv["used"]:
            raise b.BatchError("WP5_RELEASE_PRIOR_UNUSED_APPROVAL_MUST_CLOSE")
        _, old_base, old = w.load(root, historical_pid)
        if (old["model"] == MODEL or old["duration_ms"] != 300000 or
                old["profile"] != "efficiency" or len(old["chunks"]) != 1):
            raise b.BatchError("WP5_RELEASE_FULL_HISTORICAL_300S_REQUIRED")
        win = old["chunks"][0]
        bound = w.read_binding(root, old_base, historical_pid, old, win)
        if bound is None or bound[0]["media_sha256"] != expected_media_sha256:
            raise b.BatchError("WP5_RELEASE_HISTORICAL_MEDIA_MISMATCH")
        if bound[2]["reference_kind"] != "UNVERIFIED" or bound[2]["reference_sha256"] is not None:
            raise b.BatchError("WP5_RELEASE_INPUT_SCOPE_INVALID")
        plan = w.make_plan(old["source_assets_sha256"], old["duration_ms"], old["audio_duration_ms"],
                           "efficiency", MODEL, 1)
        pid = w.plan_id(plan)
        base = w.base_for(pid)
        lineage = {"schema": "wp5_release_exact_input_lineage_v1",
                   "historical_plan_id": historical_pid, "historical_batch_id": bound[0]["batch_id"],
                   "target_plan_id": pid, "source_assets_sha256": old["source_assets_sha256"],
                   "window": win, "media_sha256": expected_media_sha256,
                   "prompt_sha256": old["prompt_sha256"], "reencoded": False}
        folder = w.chunk_folder(base, win)
        target = b.safe_path(root, base)
        if target.exists():
            # Idempotent reads only for a complete, exact previously staged clone.
            if (not b.safe_path(root, base / "plan.json").is_file()
                    or not b.safe_path(root, base / "wp5-release-lineage.json").is_file()):
                raise b.BatchError("WP5_RELEASE_INCOMPLETE_CLONE_NO_OVERWRITE")
            if b.read_bytes(b.safe_path(root, base / "wp5-release-lineage.json")) != b.json_bytes(lineage):
                raise b.BatchError("WP5_RELEASE_CLONE_LINEAGE_CONFLICT")
            slot = _slot(root, pid)
            if slot["media_sha256"] != expected_media_sha256:
                raise b.BatchError("WP5_RELEASE_CLONE_MEDIA_CHANGED")
            if any(row["batch_id"] == slot["batch_id"] for row in inv["reused"]) or any(
                    state["plan_id"] == pid and state["state"] != "PENDING" for state in inv["states"]):
                raise b.BatchError("WP5_RELEASE_CLONE_NOT_UNSTARTED")
        else:
            source = b.safe_path(root, w.chunk_folder(old_base, win) / "sample.mp4")
            # Refuse if the Carbon request identity already exists in history.
            source_key, media_key = c.request_keys(plan, win, expected_media_sha256)
            if source_key in inv["sources"] or media_key in inv["media"]:
                raise b.BatchError("WP5_RELEASE_INPUT_ALREADY_RESERVED")
            b.copy_media(root, folder / "sample.mp4", source, expected_media_sha256)
            bid = b.prepare(root, folder / "sample.mp4", models=[MODEL], trial=w.trial_for(pid, 1))
            _, _, batch = b.load_plan(root, bid)
            if batch["media_sha256"] != expected_media_sha256 or b.sha(source) != expected_media_sha256:
                raise b.BatchError("WP5_RELEASE_CLONE_MEDIA_CHANGED")
            b.write_once(root, folder / "clip.json", b.json_bytes({
                "plan_id": pid, "window": win, "media_sha256": expected_media_sha256}))
            b.write_once(root, folder / "binding.json", b.json_bytes({
                "plan_id": pid, "window": win, "batch_id": bid, "media_sha256": expected_media_sha256}))
            b.write_once(root, base / "wp5-release-lineage.json", b.json_bytes(lineage))
            b.write_once(root, base / "plan.json", b.json_bytes(plan))
            slot = _slot(root, pid)
        return {"status": "EXACT_HISTORICAL_MEDIA_STAGED_NO_APPROVAL", "slot": slot,
                "lineage_sha256": b.digest(b.json_bytes(lineage)), "reencoded": False,
                "new_approval_created": False, "live_execution_authorized": False, "model_requests": 0}


def _slot(root, pid):
    root, base, plan = w.load(root, pid)
    if (plan["model"] != MODEL or plan["effort"] != b.MODELS[MODEL]
            or plan["profile"] != "efficiency" or plan["max_calls"] != 1
            or len(plan["chunks"]) != 1 or plan["duration_ms"] != 300000
            or plan["chunks"][0] != {"index": 1, "start_ms": 0, "end_ms": 300000}):
        raise b.BatchError("WP5_RELEASE_SINGLE_300S_CARBON_PLAN_REQUIRED")
    bound = w.read_binding(root, base, pid, plan, plan["chunks"][0])
    if bound is None:
        raise b.BatchError("WP5_RELEASE_STAGED_INPUT_REQUIRED")
    record, _, batch = bound
    if (batch["reference_kind"] != "UNVERIFIED" or batch["reference_sha256"] is not None
            or batch["prompt_sha256"] != plan["prompt_sha256"]):
        raise b.BatchError("WP5_RELEASE_INPUT_SCOPE_INVALID")
    lineage_path = b.safe_path(root, base / "wp5-release-lineage.json")
    lineage_sha = None
    if lineage_path.exists():
        raw = b.read_bytes(lineage_path)
        lineage = b.parse_json(raw)
        if (not isinstance(lineage, dict) or lineage.get("schema") != "wp5_release_exact_input_lineage_v1"
                or lineage.get("target_plan_id") != pid or lineage.get("source_assets_sha256") != plan["source_assets_sha256"]
                or lineage.get("window") != plan["chunks"][0] or lineage.get("media_sha256") != record["media_sha256"]
                or lineage.get("prompt_sha256") != plan["prompt_sha256"] or lineage.get("reencoded") is not False
                or lineage.get("historical_plan_id") == pid):
            raise b.BatchError("WP5_RELEASE_CLONE_LINEAGE_CONFLICT")
        _, prior_base, prior = w.load(root, lineage.get("historical_plan_id"))
        if (prior["chunks"] != plan["chunks"] or prior["source_assets_sha256"] != plan["source_assets_sha256"]
                or prior["prompt_sha256"] != plan["prompt_sha256"]):
            raise b.BatchError("WP5_RELEASE_CLONE_LINEAGE_CONFLICT")
        prior_bound = w.read_binding(root, prior_base, lineage["historical_plan_id"], prior, prior["chunks"][0])
        if (prior_bound is None or prior_bound[0]["batch_id"] != lineage.get("historical_batch_id")
                or prior_bound[0]["media_sha256"] != record["media_sha256"]):
            raise b.BatchError("WP5_RELEASE_CLONE_LINEAGE_CONFLICT")
        lineage_sha = b.digest(raw)
    return {"plan_id": pid, "batch_id": record["batch_id"], "lineage_sha256": lineage_sha,
            "source_assets_sha256": plan["source_assets_sha256"],
            "media_sha256": record["media_sha256"], "prompt_sha256": plan["prompt_sha256"],
            "window": plan["chunks"][0], "model": MODEL, "effort": b.MODELS[MODEL]}


def _scope(root, plans):
    if (not isinstance(plans, list) or not 1 <= len(plans) <= 2
            or any(not isinstance(pid, str) for pid in plans) or len(set(plans)) != len(plans)):
        raise b.BatchError("WP5_RELEASE_SCOPE_INVALID")
    slots = [_slot(root, pid) for pid in plans]
    for key in ("batch_id", "source_assets_sha256", "media_sha256"):
        if len({slot[key] for slot in slots}) != len(slots):
            raise b.BatchError("WP5_RELEASE_DISTINCT_INPUTS_REQUIRED")
    return slots


def preview(root, plans, expected_executable_sha256, *, experimental_one_shot=False):
    """Freeze a read-only proposed acceptance contract; no approval is made."""
    if not _hash(expected_executable_sha256):
        raise b.BatchError("WP5_RELEASE_NATIVE_SHA_REQUIRED")
    with c.controller_lock(root) as root:
        policy, sha = p.load_policy(root)
        inv = p.inventory(root, policy, sha)
        chain = p.generation_chain(root)
        if inv["blocked"] or inv["paused"] or inv["pending"]:
            raise b.BatchError("WP5_RELEASE_PRIOR_GENERATION_NOT_TERMINAL")
        if not inv["closed"] and policy["total_calls"] != inv["used"]:
            raise b.BatchError("WP5_RELEASE_PRIOR_UNUSED_APPROVAL_MUST_CLOSE")
        slots = _scope(root, plans)
        if type(experimental_one_shot) is not bool:
            raise b.BatchError("WP5_RELEASE_EXPERIMENT_FLAG_INVALID")
        if experimental_one_shot:
            _experiment_scope(slots, chain)
        prior_plans = {pid for pol, _, _ in chain for pid in pol["plans"]}
        if set(plans) & prior_plans:
            raise b.BatchError("WP5_RELEASE_NEW_PLANS_REQUIRED")
        for slot in slots:
            rows = [r for r in inv["rows"] if r["batch_id"] == slot["batch_id"]]
            if len(rows) != 1 or rows[0]["source_key"] in inv["sources"] or rows[0]["media_key"] in inv["media"]:
                raise b.BatchError("WP5_RELEASE_INPUT_ALREADY_RESERVED")
            if any(row["batch_id"] == slot["batch_id"] for row in inv["reused"]):
                raise b.BatchError("WP5_RELEASE_REUSED_CAPTURE_NOT_NEW_PILOT")
        payload = {"schema": EXPERIMENT_SCHEMA if experimental_one_shot else SCHEMA, "slots": slots, "max_new_submissions": len(slots),
                   "native_executable_sha256": expected_executable_sha256,
                   "baseline_generation_count": len(chain), "baseline_policy_sha256": sha,
                   "baseline_history_sha256": p.history_digest(root, inv["rows"], prior_plans),
                   "baseline_consumed_or_reserved": sum(g["consumed_or_reserved"] for g in inv["history"]),
                   "mode": "MANUAL", "retry_slots_authorized": 0, "live_execution_authorized": False}
        return {"status": "RELEASE_CONTRACT_PREVIEW_NOT_APPROVAL", "contract": payload,
                "contract_sha256": b.digest(b.json_bytes(payload)), "model_requests": 0}


def _validate(root, contract, expected_sha):
    if (not isinstance(contract, dict) or set(contract) != {"schema", "slots", "max_new_submissions",
            "baseline_generation_count", "baseline_policy_sha256", "baseline_history_sha256",
            "baseline_consumed_or_reserved", "native_executable_sha256", "mode", "retry_slots_authorized", "live_execution_authorized"}
            or contract.get("schema") not in (SCHEMA, EXPERIMENT_SCHEMA) or not _hash(expected_sha)
            or b.digest(b.json_bytes(contract)) != expected_sha
            or type(contract.get("max_new_submissions")) is not int
            or not 1 <= contract["max_new_submissions"] <= 2
            or type(contract["baseline_generation_count"]) is not int
            or contract["baseline_generation_count"] < 1
            or type(contract["baseline_consumed_or_reserved"]) is not int
            or contract["baseline_consumed_or_reserved"] < 0
            or not _hash(contract["baseline_policy_sha256"]) or not _hash(contract["baseline_history_sha256"])
            or not _hash(contract["native_executable_sha256"])
            or contract["mode"] != "MANUAL" or type(contract["retry_slots_authorized"]) is not int
            or contract["retry_slots_authorized"] != 0 or contract["live_execution_authorized"] is not False):
        raise b.BatchError("WP5_RELEASE_CONTRACT_INVALID")
    slots = contract["slots"]
    if (not isinstance(slots, list) or len(slots) != contract["max_new_submissions"]
            or any(not isinstance(s, dict) for s in slots)
            or _scope(root, [s.get("plan_id") for s in slots]) != slots):
        raise b.BatchError("WP5_RELEASE_CONTRACT_INPUT_CHANGED")
    policy, sha = p.load_policy(root)
    inv = p.inventory(root, policy, sha)
    chain = p.generation_chain(root)
    n = contract["baseline_generation_count"]
    experimental = is_experiment(contract)
    if experimental:
        _experiment_scope(slots, chain[:n])
    if len(chain) < n or len(chain) > n+len(slots) or chain[n-1][1] != contract["baseline_policy_sha256"]:
        raise b.BatchError("WP5_RELEASE_GENERATION_SCOPE_CHANGED")
    prior = {pid for pol, _, _ in chain[:n] for pid in pol["plans"]}
    if (prior.intersection(s["plan_id"] for s in slots)
            or p.history_digest(root, inv["rows"], prior) != contract["baseline_history_sha256"]
            or sum(g["consumed_or_reserved"] for g in inv["history"][:n]) != contract["baseline_consumed_or_reserved"]):
        raise b.BatchError("WP5_RELEASE_BASELINE_HISTORY_CHANGED")
    rows = []
    for i, slot in enumerate(slots):
        matches = [r for r in inv["rows"] if r["plan_id"] == slot["plan_id"] and r["index"] == 1]
        if len(matches) != 1 or matches[0]["batch_id"] != slot["batch_id"]:
            raise b.BatchError("WP5_RELEASE_CONTRACT_INPUT_CHANGED")
        row = matches[0]
        if i < len(chain)-n:
            pol, owner_sha, record = chain[n+i]
            if (record is None or record.get("mode") != "MANUAL"
                    or record.get("release_contract_sha256") != expected_sha or record.get("release_slot") != i+1
                    or (record.get(EXPERIMENT_FIELD) is True) != experimental
                    or pol["plans"] != [slot["plan_id"]] or pol["total_calls"] != 1
                    or pol["model_caps"] != {MODEL: 1} or pol["retry_slots_authorized"] != 0):
                raise b.BatchError("WP5_RELEASE_GENERATION_SCOPE_CHANGED")
        else:
            owner_sha = None
        state = next(s for s in inv["states"] if s["plan_id"] == slot["plan_id"] and s["chunk_index"] == 1)
        if state["state"] == "REUSED_CAPTURE":
            raise b.BatchError("WP5_RELEASE_REUSED_CAPTURE_NOT_NEW_PILOT")
        if owner_sha is None and state["state"] != "PENDING":
            raise b.BatchError("WP5_RELEASE_UNAPPROVED_SLOT_CHANGED")
        response_sha = self_report = None
        if state["state"] == "CAPTURED":
            _, settled = inv["captured"][slot["batch_id"]]
            response_sha = settled["response_sha256"]
            report = p.row_report(root, row)
            self_report = report["model_reported_status"]
            evidence = b.parse_json(b.read_bytes(b.safe_path(root, row["base"] / row["job"]["id"] / "live-pilot.json")))
            if (evidence.get("release_native_executable_sha256") != contract["native_executable_sha256"]
                    or not _hash(evidence.get("release_tui_observation_sha256"))):
                raise b.BatchError("WP5_RELEASE_TUI_EVIDENCE_MISSING_OR_MISMATCH")
            if experimental and evidence.get("release_experiment_contract_sha256") != expected_sha:
                raise b.BatchError("WP5_RELEASE_EXPERIMENT_CAPTURE_EVIDENCE_MISSING")
        rows.append({**slot, "state": state["state"], "policy_sha256": owner_sha,
                     "response_sha256": response_sha, "response_self_report": self_report})
    # Never permit an early second approval or submission, even if the ledger
    # itself would otherwise accept it under a separate generation.
    for i, row in enumerate(rows):
        if row["policy_sha256"] is not None and any(
                r["state"] != "CAPTURED" or r["response_self_report"] != "COMPLETE" for r in rows[:i]):
            raise b.BatchError("WP5_RELEASE_PREVIOUS_SLOT_NOT_COMPLETE")
    consumed = sum(g["consumed_or_reserved"] for g in inv["history"][n:])
    if not 0 <= consumed <= len(slots):
        raise b.BatchError("WP5_RELEASE_BUDGET_EXCEEDED")
    return inv, rows, consumed


def _review_matches(row, review):
    """An explicitly supplied human review, not independent provider proof."""
    return (isinstance(review, dict) and set(review) == {"plan_id", "response_sha256", "media_sha256",
                "listened_full_window", "critical_content_preserved", "no_material_invention"}
            and review["plan_id"] == row["plan_id"] and review["response_sha256"] == row["response_sha256"]
            and review["media_sha256"] == row["media_sha256"]
            and all(review[k] is True for k in ("listened_full_window", "critical_content_preserved",
                                                "no_material_invention")))


def _decide(inv, rows, reviews):
    if not isinstance(reviews, list) or len(reviews) > len(rows):
        raise b.BatchError("WP5_RELEASE_REVIEW_SCOPE_INVALID")
    ids = [r.get("plan_id") if isinstance(r, dict) else None for r in reviews]
    if any(not isinstance(i, str) for i in ids) or len(set(ids)) != len(ids) or not set(ids) <= {r["plan_id"] for r in rows}:
        raise b.BatchError("WP5_RELEASE_REVIEW_SCOPE_INVALID")
    lookup = dict(zip(ids, reviews))
    if any(r["state"] not in ("CAPTURED", "PENDING") for r in rows) or inv["blocked"] or inv["paused"]:
        return "STOP_RECOVERY_OR_REVIEW_NO_REPLAY", None
    for row in rows:
        if row["state"] == "CAPTURED":
            if row["response_self_report"] != "COMPLETE":
                return "STOP_NONCOMPLETE_CAPTURE_NO_SECOND_CALL", None
            if not _review_matches(row, lookup.get(row["plan_id"])):
                return "STOP_HUMAN_FIDELITY_REVIEW_REQUIRED", None
        elif row["state"] == "PENDING":
            return ("NEED_SEPARATE_SLOT_APPROVAL" if row["policy_sha256"] is None
                    else "SLOT_APPROVED_LIVE_FENCE_REQUIRED"), row["plan_id"]
    return "STRUCTURAL_ACCEPTANCE_COMPLETE_RELEASE_BLOCKED", None


def _verified_exports(root, inv, rows, bundles):
    if not isinstance(bundles, dict) or not set(bundles) <= {r["plan_id"] for r in rows}:
        raise b.BatchError("WP5_RELEASE_EXPORT_SCOPE_INVALID")
    checked = []
    for row in rows:
        if row["plan_id"] in bundles:
            if row["state"] != "CAPTURED":
                raise b.BatchError("WP5_RELEASE_EXPORT_WITHOUT_CAPTURE")
            key = bundles[row["plan_id"]]
            proof = x.verify_export(root, row["plan_id"], key)
            folder = w.base_for(row["plan_id"]) / "wp6-exports" / key
            transcript = b.parse_json(b.read_bytes(b.safe_path(root, folder / "transcript.json"), x.MAX_EXPORT_BYTES))
            segments = transcript.get("segments") if isinstance(transcript, dict) else None
            captured_row, settled = inv["captured"][row["batch_id"]]
            response_raw = b.read_bytes(b.safe_path(root, captured_row["base"] / captured_row["job"]["id"] / "response.txt"))
            response = b.validate_response(response_raw)
            if (b.digest(response_raw) != settled["response_sha256"] or not isinstance(segments, list)
                    or len(segments) != 1 or not isinstance(segments[0], dict)
                    or segments[0].get("original_transcript") != response["transcript"]
                    or segments[0].get("restored_transcript") is not None
                    or segments[0].get("index") != 1 or segments[0].get("start_ms") != 0
                    or segments[0].get("end_ms") != 300000
                    or segments[0].get("response_sha256") != row["response_sha256"]
                    or segments[0].get("batch_id") != row["batch_id"]
                    or segments[0].get("state") != "CAPTURED_COMPLETE_SELF_REPORT"):
                raise b.BatchError("WP5_RELEASE_EXPORT_CAPTURE_MISMATCH")
            checked.append(proof)
    return checked


def _decision_with_exports(root, inv, rows, reviews, bundles):
    state, next_plan = _decide(inv, rows, reviews)
    checked = _verified_exports(root, inv, rows, bundles)
    verified = {item["plan_id"] for item in checked}
    if state in ("NEED_SEPARATE_SLOT_APPROVAL", "SLOT_APPROVED_LIVE_FENCE_REQUIRED",
                 "STRUCTURAL_ACCEPTANCE_COMPLETE_RELEASE_BLOCKED") and any(
            row["state"] == "CAPTURED" and row["plan_id"] not in verified for row in rows):
        return "STOP_EXPORT_INTEGRITY_REVIEW_REQUIRED", None, checked
    return state, next_plan, checked


def audit(root, contract, expected_sha, *, reviews=None, bundles=None):
    """Recompute the release verdict from persisted records, not UI claims."""
    reviews = [] if reviews is None else reviews
    bundles = {} if bundles is None else bundles
    with c.controller_lock(root) as root:
        inv, rows, consumed = _validate(root, contract, expected_sha)
        state, next_plan, checked = _decision_with_exports(root, inv, rows, reviews, bundles)
        return {"status": state, "contract_sha256": expected_sha, "slots": rows,
                "next_plan_id": next_plan, "new_consumed_or_reserved": consumed,
                "max_new_submissions": len(rows), "remaining_ceiling_not_authorization": len(rows)-consumed,
                "verified_exports": checked, **({"experimental_one_shot": True} if is_experiment(contract) else {}),
                "provider_model_verified": False,
                "native_mp4_delivery_verified": False, "auto_capability_verified": False,
                "release_ready": False, "main_merge_authorized": False, "live_execution_authorized": False,
                "model_requests": 0}


def verify_step_locked(root, contract, expected_sha, pid, policy_sha, count, reviews, bundles):
    """Production run calls this before the existing live fence, under its lock."""
    if type(count) is not int or count != 1:
        raise b.BatchError("WP5_RELEASE_ONE_SLOT_PER_RUN_REQUIRED")
    inv, rows, consumed = _validate(root, contract, expected_sha)
    state, next_plan, _ = _decision_with_exports(root, inv, rows, reviews, bundles)
    if (state != "SLOT_APPROVED_LIVE_FENCE_REQUIRED" or next_plan != pid
            or consumed >= len(rows) or next(r["policy_sha256"] for r in rows if r["plan_id"] == pid) != policy_sha):
        raise b.BatchError("WP5_RELEASE_STEP_BLOCKED")
    # Only the explicit experiment schema can select the separate dispatch path.
    return True


def verify_approval_locked(root, scope, plans, total, models, mode):
    if (not isinstance(scope, dict) or set(scope) != {"contract", "contract_sha256", "reviews", "bundles"}
            or type(total) is not int or total != 1 or models != {MODEL: 1} or mode != "MANUAL"):
        raise b.BatchError("WP5_RELEASE_APPROVAL_SCOPE_INVALID")
    inv, rows, consumed = _validate(root, scope["contract"], scope["contract_sha256"])
    state, next_plan, _ = _decision_with_exports(root, inv, rows, scope["reviews"], scope["bundles"])
    if state != "NEED_SEPARATE_SLOT_APPROVAL" or plans != [next_plan] or consumed >= len(rows):
        raise b.BatchError("WP5_RELEASE_APPROVAL_BLOCKED")
    # Ordinary contracts still require provider proof. Experimental contracts
    # may only prepare a one-shot approval; actual run requires separate consent.
    if not is_experiment(scope["contract"]):
        b.require_live_model_verification(MODEL, b.MODELS[MODEL])
    from . import wp5_tui_launch as tui
    tui.resolve(scope["contract"]["native_executable_sha256"])
    return True


def approval_preview(root, scope, pid):
    from . import wp5_authorization as auth
    with c.controller_lock(root) as root:
        verify_approval_locked(root, scope, [pid], 1, {MODEL: 1}, "MANUAL")
        proposal = auth._preview_locked(root, [pid], 1, {MODEL: 1}, "MANUAL")
        return bind_approval_proposal(proposal, scope)


def require_reserved_experiment(root, base, plan, job, permit, contract, native_sha256):
    """Revalidate the sealed one-shot approval and exact outstanding reservation.

    Called only under the production controller lock. This is not provider
    verification and grants nothing outside the reserved MANUAL experiment.
    """
    if not is_experiment(contract) or permit is None:
        raise b.BatchError("WP5_RELEASE_EXPERIMENT_SCOPE_REQUIRED")
    from . import wp5_observation_contract as observation
    observation.require_isolated_preparation()
    p.verify_dispatch(root, base, plan, job, permit)
    expected_sha = b.digest(b.json_bytes(contract))
    _, rows, consumed = _validate(root, contract, expected_sha)
    row = rows[0]
    if (consumed != 1 or row["state"] != "RESERVED_UNRESOLVED"
            or row["policy_sha256"] != permit["policy_sha256"]
            or row["plan_id"] != permit["plan_id"] or permit["index"] != 1
            or row["batch_id"] != base.name or row["media_sha256"] != plan["media_sha256"]
            or row["prompt_sha256"] != plan["prompt_sha256"]
            or job != {"id": "j01", "model": MODEL, "effort": "high"}
            or native_sha256 != contract["native_executable_sha256"]):
        raise b.BatchError("WP5_RELEASE_EXPERIMENT_RESERVATION_MISMATCH")
    from . import wp5_tui_launch as tui
    tui.resolve(native_sha256)
    return expected_sha


# AGY_OPERATIONAL_POLICY_V2: separate contract from the v1 speech batch.
PAIRED_INTEGRATION_PIN = "9aaa942c9814c50aa95c85e9dfd8474530ab762e"


def paired_readiness(root, av_root, source_root, job_id, contract_sha, *, activation=None):
    from . import av_speech as m
    from . import wp5_tui_launch as tui, wp5_authorization as auth
    with c.controller_lock(root) as root:
        contract,report,proposal=_paired_readiness_locked(root,av_root,source_root,job_id,contract_sha)
        binding=None
        if activation is not None:
            binding=tui.paired_activation_binding(contract,contract_sha,report,activation)
            proposal=auth.paired_production_proposal(contract,contract_sha,m.digest(report),
                     contract_sha,"A",None,binding["activation_sha256"])
        return {"status":"PAIRED_READINESS_BLOCKED","readiness":report,
                "activation_binding":binding,"a_proposal":proposal,
                "readiness_sha256":m.digest(report),"authorized_submissions":0,
                "live_execution_authorized":False,"model_requests":0,"release":"HOLD"}


def architecture_readiness(root,av_root,source_root,job_id,contract_sha):
    """Explicit early comparison readiness: still no actual authority."""
    result=paired_readiness(root,av_root,source_root,job_id,contract_sha)
    if result["readiness"].get("architecture_contract_sha256") is None:
        raise b.BatchError("WP5_PAIRED_ARCHITECTURE_PREPARATION_REQUIRED")
    return {**result,"status":"PAIRED_EARLY_FEASIBILITY_BLOCKED"}


def _paired_readiness_locked(root,av_root,source_root,job_id,contract_sha,*,existing=False):
    from . import av_speech as m
    from . import wp5_tui_launch as tui
    from . import av_checkpoint as avc
    from . import av_source as avs
    av_root,base,_=avc.load(av_root,job_id)
    contract,_,_=m.load_preparation(av_root,source_root,job_id,contract_sha)
    actual=p._paired_legacy_snapshot_locked(root) if existing else p.paired_history_locked(root)
    artifacts=m.read_sidecar(av_root,job_id,contract_sha,"prepare")
    m.require(m.strict_json(artifacts["history.json"])==actual and
              m.digest(actual)==contract["history_sha256"],"HISTORY_CHANGED")
    source=avc.read(av_root,base/"source.json")
    avs.recheck(source_root,source)
    prior={x["media_sha256"] for x in actual["reservations"]+actual["claimed_batches"]}
    m.require(contract["source_sha256"] not in prior,"HISTORICAL_MEDIA_REUSE")
    config=m.strict_json(artifacts["config.json"])
    candidates=[tui.paired_candidate(contract,contract_sha,config,k) for k in ("A","B")]
    static=tui.paired_static_binding(contract,contract_sha,config,source_root,source,
               {"A":artifacts["prompt-a.txt"],"B":artifacts["prompt-b.txt"]})
    report={"schema":"wp5_paired_readiness_v2","integration_pin":PAIRED_INTEGRATION_PIN,
            "contract_sha256":contract_sha,"history_sha256":m.digest(actual),
            "historical_raw_media_exclusion_verified":True,
            "historical_original_source_lineage_verified":False,
            "transport_candidates":candidates,"static_binding":static,
            "transport_config":config,"history_snapshot":actual,
            "runtime_path_sha256":b.digest(str(root).encode("utf-8")),
            "blockers":["HISTORICAL_ORIGINAL_SOURCE_LINEAGE_REVIEW_REQUIRED",
                        "ACTUAL_TRANSPORT_CONTAINMENT_ATTACHMENT_SESSION_UNVERIFIED",
                        "ACTUAL_DISTRIBUTION_PROVENANCE_AND_BILLING_REVIEW_REQUIRED",
                        "ACTUAL_PRODUCTION_RECEIPT_AND_OWNER_SLOT_APPROVAL_REQUIRED"],
            "authorized_submissions":0,"live_execution_authorized":False,
            "model_requests":0,"provider_usage":"UNKNOWN","release":"HOLD"}
    # Bind the optional immutable pre-A extension to the SAME readiness
    # digest consumed by existing proposals and the production reducer.
    # Absent extension preserves historical V2 readiness bytes.
    if b.safe_path(av_root,m.pair_dir(job_id,contract_sha,"architecture-prepare")).exists():
        _,gold,_,extension,local=m.load_architecture_preparation(av_root,source_root,job_id,contract_sha)
        if not existing:
            m.require(not any(b.safe_path(av_root,m.pair_dir(job_id,contract_sha,phase)).exists()
                              for phase in ("review-a","compare","architecture-merge","architecture-compare",
                                            "production-compare")),"ARCH_READINESS_AFTER_A")
        preflight=m.architecture_input_preflight(local,gold,avc.read(av_root,base/"visual-index.json"))
        m.require(preflight["ready"],"ARCH_INPUT_PREFLIGHT_BLOCKED")
        report.update(architecture_contract_sha256=m.digest(extension),
                      architecture_input_preflight=preflight,authorized_reservations=0,
                      early_feasibility_candidate_only=True,
                      architecture_actual_authority=False)
    from . import wp5_authorization as auth
    proposal=auth.paired_proposal(contract,contract_sha,[],"A",m.digest(report),
                                  domain="PRODUCTION")
    return contract,report,proposal



def paired_production_context_locked(root,av_root,source_root,job_id,contract_sha):
    from . import av_speech as m, av_checkpoint as avc
    contract,readiness,_=_paired_readiness_locked(root,av_root,source_root,job_id,contract_sha,existing=True)
    _,gold,_=m.load_preparation(av_root,source_root,job_id,contract_sha)
    av_root,base,_=avc.load(av_root,job_id)
    return contract,readiness,gold,avc.read(av_root,base/"visual-index.json")


def _paired_production_projection(contract,contract_sha,readiness,gold,index,records):
    """Pure structural projection from a fully reduced production-format chain.

    Supplied records (including fixtures) cannot establish actual settlement.
    The live bridge reads canonical records under the shared controller lock.
    """
    from . import av_speech as m
    state=p.paired_production_reduce(contract,contract_sha,readiness,gold,index,records)
    m.require(state["states"]["A"]=="REVIEW_PASS" and
              state["states"]["B"] in ("REVIEW_PASS","REVIEW_FAIL") and
              state["consumed_slots"]==2,"PRODUCTION_PAIR_NOT_REVIEWED")
    slots={}
    for slot,ref in state["links"].items():
        slots[slot]={"state":state["states"][slot],
                     "attempt_sha256":ref["attempt"],"session_sha256":ref["session"],
                     "response_sha256":ref["response"],"capture_source":ref["capture_source"],
                     "trace_sha256":ref["trace_sha256"],"alias_sha256":ref["alias_sha256"],
                     "project_receipt_sha256":ref["receipt"],
                     "review_sha256":m.digest(ref["review"]),
                     "operator_review_sha256":m.digest(ref["operator_review"]),
                     "event_sha256":{action:ref[action] for action in
                         ("APPROVE","RESERVE","STAGE","INTENT","CAPTURE","SETTLE","REVIEW")}}
    binding={"schema":"wp5_paired_av_receipt_binding_v2","contract_sha256":contract_sha,
             "job_id":contract["job_id"],"source_sha256":contract["source_sha256"],
             "source_manifest_sha256":contract["source_manifest_sha256"],
             "frame_index_sha256":contract["frame_index_sha256"],
             "gold_sha256":contract["gold_sha256"],
             "paddle_manifest_sha256":contract["paddle_manifest_sha256"],
             "paddle_review_sha256":contract["paddle_review_sha256"],
             "readiness_sha256":m.digest(readiness),"journal_tip_sha256":state["tip_sha256"],
             "record_count":state["event_count"],"consumed_slots":state["consumed_slots"],
             "slots":slots,"actual_settlement_verified":False,
             "actual_provenance_authenticated":False,"release":"HOLD"}
    return state,binding


def _paired_production_artifacts(contract,state,binding,report):
    """Assemble review-only artifacts; no filesystem or authority side effect."""
    from . import av_speech as m
    a,z=state["links"]["A"],state["links"]["B"]
    result={**report,"production_journal_tip_sha256":binding["journal_tip_sha256"],
            "project_receipt_sha256":{"A":a["receipt"],"B":z["receipt"]},
            "production_receipts_sha256":m.digest(binding),
            "actual_settlement_verified":False,"actual_provenance_authenticated":False,
            "authorized_submissions":0,"live_execution_authorized":False,
            "provider_usage":"UNKNOWN","release_ready":False,
            "offline_product_exit":"BLOCKED","release":"HOLD"}
    files=m.comparison_artifacts(result,contract,a["raw"],z["raw"],z["operator_review"])
    # Generated aggregate may exceed the single-response limit.
    timeline=b.parse_json(files["timeline.json"])
    timeline["production_receipts_sha256"]=result["production_receipts_sha256"]
    files.update({"timeline.json":b.json_bytes(timeline),
                  "response-a.json":a["raw"],"review-a.json":b.json_bytes(a["review"]),
                  "response-b.json":z["raw"],"review-b.json":b.json_bytes(z["review"]),
                  "native-review-b.json":b.json_bytes(z["operator_review"]),
                  "production-receipts.json":b.json_bytes(binding),
                  "quality.json":b.json_bytes(result)})
    return result,files


def paired_production_compare(root,av_root,source_root,job_id,contract_sha):
    """Dormant receipt-to-AV bridge. Never imports supplied synthetic receipts.

    Preserve the sealed local typed/CSV/frame/crop bundle. The production
    comparison sidecar links its exact manifest and canonical journal tip;
    the original trace bytes and settlement evidence remain in that journal.
    An invalid response or missing evidence blocks export without repair.
    """
    from . import av_speech as m, wp5_tui_launch as tui, av_checkpoint as avc
    tui.require_paired_live_transport()
    with c.controller_lock(root) as root:
        av_root,base,_=avc.load(av_root,job_id)
        with avc.owner(av_root,base):
            contract,readiness,gold,index=paired_production_context_locked(
                root,av_root,source_root,job_id,contract_sha)
            records=p.paired_production_records(root,contract,contract_sha,readiness,gold,index)
            state,binding=_paired_production_projection(contract,contract_sha,readiness,gold,index,records)
            a,z=state["links"]["A"],state["links"]["B"]
            _,_,paddle_review=m.load_preparation(av_root,source_root,job_id,contract_sha)
            report=m.compare_verified_local(av_root,source_root,contract,contract_sha,gold,
                        a["raw"],a["review"],raw_b=z["raw"],review_b=z["review"],
                        native_review=z["operator_review"],paddle_review=paddle_review)
            if readiness.get("architecture_contract_sha256"):
                architecture=m.architecture_canonical_comparison(
                    av_root,source_root,job_id,contract_sha,a["raw"],a["review"],
                    z["raw"],z["review"],z["operator_review"])
                m.require(architecture["architecture_contract_sha256"]==
                          readiness["architecture_contract_sha256"],"ARCH_PRODUCTION_BINDING")
                report.update(architecture_comparison=architecture,
                              engine_selection_candidate=architecture["engine_selection_candidate"])
            result,artifacts=_paired_production_artifacts(contract,state,binding,report)
            m.require(p.paired_production_records(root,contract,contract_sha,readiness,gold,index)==records,
                      "PRODUCTION_JOURNAL_CHANGED")
            relative=m.seal_sidecar(av_root,job_id,contract_sha,"production-compare",artifacts)
            return {**result,"sidecar_relative_path":relative}


def paired_capture_evidence(contract, contract_sha, slot, raw, review, intent_sha, transport):
    """Validate supplied capture identity; never attest a real settlement."""
    from . import av_speech as m
    m.validate(contract,contract_sha)
    obj=m.parse(slot,raw)
    checks=m.review_binding(contract_sha,slot,raw,review)
    m.require(m.sha(intent_sha) and transport["contract_sha256"]==contract_sha and
              transport["slot"]==slot and
              transport["prompt_sha256"]==next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot) and
              transport["media_sha256"]==review["attachment_sha256"]==contract["source_sha256"],
              "CAPTURE_IDENTITY")
    return {"schema":"wp5_paired_supplied_capture_v2","contract_sha256":contract_sha,
            "slot":slot,"intent_sha256":intent_sha,"transport_sha256":m.digest(transport),
            "response_sha256":b.digest(raw),"session_sha256":review["session_sha256"],
            "receipt_sha256":review["receipt_sha256"],
            "supplied_checks_pass":checks and obj["status"]=="COMPLETE",
            "actual_settlement_verified":False,"provider_usage":"UNKNOWN",
            "authorized_submissions":0,"live_execution_authorized":False}


def paired_rehearsal(contract, contract_sha, config, gold, index, raw_a, review_a,
                     *, raw_b=None, review_b=None, stop_after=None):
    """Disposable persisted journal, actual AV evaluator, zero real authority.

    No caller-supplied runtime, driver, executable or launch callback.
    Failure and incomplete states are returned as evidence, never replayed.
    """
    import tempfile
    from pathlib import Path
    from . import av_speech as m
    from . import wp5_authorization as auth
    from . import wp5_tui_launch as tui
    m.validate(contract,contract_sha)
    m.require((raw_b is None)==(review_b is None),"B_EVIDENCE_PAIR")
    m.require(stop_after in (None,"RESERVE","STAGE","INTENT","CAPTURE"),"REHEARSAL_STOP")
    m.require(m.digest(gold)==contract["gold_sha256"] and
              m.digest(index)==contract["frame_index_sha256"],"EVALUATION_INPUT_CHANGED")
    with tempfile.TemporaryDirectory(prefix="wp5pair") as tmp:
        root=Path(tmp).resolve()
        state=p.paired_replay(contract,contract_sha,[],domain="SYNTHETIC")
        def append(slot,action,payload,*,evidence=None):
            return p._paired_append_synthetic(root,contract,contract_sha,slot,action,payload,evidence=evidence)
        def execute(slot,raw,review):
            events=p.paired_read_journal(root,contract,contract_sha,domain="SYNTHETIC")
            transport=tui.paired_candidate(contract,contract_sha,config,slot)
            ready=m.digest(transport)
            proposal=auth.paired_proposal(contract,contract_sha,events,slot,ready,domain="SYNTHETIC")
            consent=auth.paired_consent_payload(contract,contract_sha,events,slot,ready,
                     proposal["proposal_sha256"],actor="synthetic",reason="Offline paired journal rehearsal only",
                     confirmed=True,domain="SYNTHETIC")
            st=append(slot,"APPROVE",consent)
            st=append(slot,"RESERVE",{"approval_sha256":st["refs"][slot]["APPROVE"],
                        "attempt_sha256":m.digest({"contract":contract_sha,"slot":slot,"synthetic":True})})
            if stop_after=="RESERVE":return st
            st=append(slot,"STAGE",{"reservation_sha256":st["refs"][slot]["RESERVE"],
                     "transport_sha256":ready,"session_sha256":review["session_sha256"]})
            if stop_after=="STAGE":return st
            st=append(slot,"INTENT",{"stage_sha256":st["refs"][slot]["STAGE"],"manual_only":True})
            if stop_after=="INTENT":return st
            try:
                capture=paired_capture_evidence(contract,contract_sha,slot,raw,review,
                                                 st["refs"][slot]["INTENT"],transport)
            except b.BatchError:
                return append(slot,"FAIL",{"last_event_sha256":st["tip_sha256"],
                             "failure_review_sha256":m.digest({"synthetic_invalid_capture":True}),
                             "inactive_confirmed":True})
            st=append(slot,"CAPTURE",{"intent_sha256":st["refs"][slot]["INTENT"],
                      "response_sha256":capture["response_sha256"],"receipt_sha256":capture["receipt_sha256"],
                      "session_sha256":capture["session_sha256"]},evidence={
                          "response.json":raw,"review.json":b.json_bytes(review),
                          "transport.json":b.json_bytes(transport),"capture.json":b.json_bytes(capture)})
            if stop_after=="CAPTURE":return st
            st=append(slot,"SETTLE",{"capture_sha256":st["refs"][slot]["CAPTURE"],
                                    "receipt_sha256":capture["receipt_sha256"]})
            result=m.evaluate_supplied(contract,contract_sha,gold,index,raw_a,review_a,
                       **({"raw_b":raw_b,"review_b":review_b} if slot=="B" else {}))
            passed=result["a_supplied_checks_pass" if slot=="A" else "b_supplied_checks_pass"]
            return append(slot,"REVIEW",{"settlement_sha256":st["refs"][slot]["SETTLE"],
                          "review_sha256":m.digest(review),"quality_sha256":m.digest(result),
                          "passed":bool(passed and capture["supplied_checks_pass"])},
                          evidence={"review.json":b.json_bytes(review),"quality.json":b.json_bytes(result)})
        state=execute("A",raw_a,review_a)
        if state["states"]["A"]=="REVIEW_PASS" and raw_b is not None:
            state=execute("B",raw_b,review_b)
        events=p.paired_read_journal(root,contract,contract_sha,domain="SYNTHETIC")
        m.require(p.paired_replay(contract,contract_sha,events,domain="SYNTHETIC")==state,
                  "REHEARSAL_REPLAY_CHANGED")
        return {**state,"status":"SYNTHETIC_PAIR_JOURNAL_ONLY",
                "production_ledger_modified":False,"actual_settlement_verified":False,
                "live_execution_authorized":False,"authorized_submissions":0,
                "provider_usage":"UNKNOWN","release":"HOLD"}


def personal_manual_context_locked(root,av_root,source_root,job_id,contract_sha,*,existing=False):
    """Reload the exact local preparation under the caller's shared lock.

    Existing personal records are validated separately in the same lock.
    This context is only a consistency check, not live authority.
    """
    from . import av_speech as m, av_checkpoint as avc, av_source as avs
    from . import wp5_tui_launch as tui
    av_root,base,_=avc.load(av_root,job_id)
    with avc.owner(av_root,base):
        contract,gold,paddle_review,extension,local=m.load_architecture_preparation(
            av_root,source_root,job_id,contract_sha)
        artifacts=m.read_sidecar(av_root,job_id,contract_sha,"prepare")
        history=(p._paired_legacy_snapshot_locked(root) if existing and
                     b.safe_path(root,p.PAIRED_V2).exists() else p.paired_history_locked(root))
        m.require(m.strict_json(artifacts["history.json"])==history and
                  m.digest(history)==contract["history_sha256"],"PERSONAL_HISTORY_CHANGED")
        prior={x["media_sha256"] for x in history["reservations"]+history["claimed_batches"]}
        m.require(contract["source_sha256"] not in prior,"HISTORICAL_MEDIA_REUSE")
        config=m.strict_json(artifacts["config.json"])
        checked=m.personal_config(contract,contract_sha,config)
        source=avc.read(av_root,base/"source.json")
        avs.recheck(source_root,source)
        tui.resolve(contract["executable_sha256"])
        for slot,name in (("A","prompt-a.txt"),("B","prompt-b.txt")):
            m.require(artifacts[name]==m.PROMPTS[slot].encode("utf-8"),"PERSONAL_PROMPT_CHANGED")
        preflight=m.architecture_input_preflight(local,gold,avc.read(av_root,base/"visual-index.json"))
        m.require(preflight["ready"],"PERSONAL_INPUT_PREFLIGHT")
        m.require(not any(b.safe_path(av_root,m.pair_dir(job_id,contract_sha,phase)).exists()
                      for phase in ("review-a","compare","production-compare",
                                    "architecture-merge","architecture-compare")),
                  "PERSONAL_READINESS_AFTER_A")
        readiness={"schema":"wp5_personal_manual_readiness_v1",
                "contract_sha256":contract_sha,"history_sha256":m.digest(history),
                "architecture_contract_sha256":m.digest(extension),"input_preflight":preflight,
                "paddle_review_sha256":m.digest(paddle_review),
                "config_review":checked,"runtime_path_sha256":b.digest(str(root).encode("utf-8")),
                "local_bytes_verified":True,"historical_raw_media_exclusion_verified":True,
                "historical_origin_owner_note_only":True,"actual_authority_verified":False,
                "status":"PERSONAL_MANUAL_PREPARED_NOT_AUTHORIZED",
                "blockers":["SUPPORTED_ACTUAL_CLIENT_BOUNDARY_UNVERIFIED",
                            "SHARED_DURABLE_WRITER_NOT_ENABLED","SEPARATE_SLOT_A_APPROVAL_REQUIRED"],
                "authorized_submissions":0,"authorized_reservations":0,
                "live_execution_authorized":False,"model_requests":0,
                "provider_usage":"UNKNOWN","release":"HOLD"}
        return contract,readiness,gold,avc.read(av_root,base/"visual-index.json")


def personal_manual_prepare(root,av_root,source_root,evidence_root,job_id):
    """One no-submit preparation using existing evidence and both locks.

    Only the two existing AV preparation sidecars may be sealed. Owner
    notes remain observations. Neither actual approval nor a personal
    production record is written, and no installed client is executed.
    """
    from . import av_speech as m, av_checkpoint as avc
    from . import wp5_tui_launch as tui
    root,av_root,source_root,evidence_root=map(b.safe_root,
                                              (root,av_root,source_root,evidence_root))
    # Preserve existing source/AV/production root layout. Only the
    # private supplied review evidence must be separate from each.
    m.require(all(not evidence_root.is_relative_to(path) and
                  not path.is_relative_to(evidence_root)
                  for path in (root,av_root,source_root)),
              "PERSONAL_PREPARE_ROOT_SEPARATION")
    names={"prepare.json","gold.json","rights.json","gold-review.json",
           "paddle-review.json","owner.json"}
    # Read exactly the supplied evidence names. No history or full config
    # supplied by the caller can replace the current shared inventory.
    inputs=m.read_evidence(evidence_root,names)
    owner=m.strict_json(inputs.pop("owner.json"))
    m.fields(owner,("schema","owner","source_provenance_note","cost_setting_note",
                    "access_scope_note","manual_submission","sandbox",
                    "permission_bypass","no_extra_paid_usage"),"PERSONAL_OWNER_FIELDS")
    m.require(owner["schema"]=="wp5_personal_owner_notes_v1","PERSONAL_OWNER_SCHEMA")
    prep=m.strict_json(inputs["prepare.json"])
    m.fields(prep,("executable_sha256","code_head","ci_run_id","timeout_seconds"),
             "PREPARE_FIELDS")
    with c.controller_lock(root) as root:
        history=p.paired_history_locked(root)
        av_root,base,_=avc.load(av_root,job_id)
        with avc.owner(av_root,base):
            source=avc.read(av_root,base/"source.json")
            source_sha=source["visual"]["sha256"]
            prior={x["media_sha256"] for x in history["reservations"]+history["claimed_batches"]}
            m.require(source_sha not in prior,"HISTORICAL_MEDIA_REUSE")
            tui.resolve(prep["executable_sha256"])
            config={**owner,"schema":m.PERSONAL_CONFIG_SCHEMA,
                    "source_sha256":source_sha,
                    "executable_sha256":prep["executable_sha256"],
                    "history_sha256":m.digest(history)}
            inputs.update({"config.json":b.json_bytes(config),"history.json":b.json_bytes(history)})
            proposal,artifacts=m.prepare_artifacts(av_root,source_root,job_id,inputs)
            contract=proposal["contract"];contract_sha=proposal["contract_sha256"]
            m.personal_config(contract,contract_sha,config)
            gold=m.strict_json(artifacts["gold.json"])
            local=m.architecture_local(av_root,job_id,contract,contract_sha)
            extension=m.architecture_contract(contract,contract_sha,local)
            arch={"architecture-contract.json":b.json_bytes(extension),
                  "local-observations.json":b.json_bytes(local)}
            index=avc.read(av_root,base/"visual-index.json")
            preflight=m.architecture_input_preflight(local,gold,index)
            m.require(preflight["ready"],"PERSONAL_INPUT_PREFLIGHT")
            m.require(not any(b.safe_path(av_root,m.pair_dir(job_id,contract_sha,phase)).exists()
                              for phase in ("review-a","compare","production-compare",
                                            "architecture-merge","architecture-compare")),
                      "PERSONAL_READINESS_AFTER_A")
            # Validate any prior immutable sidecars before creating either.
            # A crash/partial seal remains a blocker, never repaired here.
            for phase,expected in (("prepare",artifacts),("architecture-prepare",arch)):
                if b.safe_path(av_root,m.pair_dir(job_id,contract_sha,phase)).exists():
                    m.require(m.read_sidecar(av_root,job_id,contract_sha,phase)==expected,
                              "SIDECAR_CONFLICT")
            m.seal_sidecar(av_root,job_id,contract_sha,"prepare",artifacts)
            m.seal_sidecar(av_root,job_id,contract_sha,"architecture-prepare",arch)
    # Re-open using the ordinary Pre-A path, not an alternate readiness
    # predicate. Any intervening history/source change fails closed.
    report=personal_manual_pre_a(root,av_root,source_root,job_id,contract_sha)
    return {**report,"contract_sha256":contract_sha,
            "preparation_sidecars":["prepare","architecture-prepare"],
            "owner_notes_supplied_only":True,"production_records_written":False}


def personal_v7_prompt_prepare(root,av_root,source_root,evidence_root,job_id,contract_sha):
    """Seal only a V7 prompt preparation against the existing personal inputs.

    No AGY launch, connection, consent, reservation or production record.
    The legacy preparation remains immutable. Remote CI and installed-client
    actual support still require separate independent review.
    """
    from . import av_speech as m, av_checkpoint as avc
    root,av_root,source_root,evidence_root=map(b.safe_root,
                                              (root,av_root,source_root,evidence_root))
    m.require(all(not evidence_root.is_relative_to(path) and
                  not path.is_relative_to(evidence_root)
                  for path in (root,av_root,source_root)),
              "PERSONAL_PREPARE_ROOT_SEPARATION")
    prepare=m.strict_json(m.evidence_bytes(evidence_root,"prepare.json"))
    with c.controller_lock(root) as root:
        contract,readiness,_,_=personal_manual_context_locked(
            root,av_root,source_root,job_id,contract_sha)
        bound,artifacts=m.v7_prompt_artifacts(contract,contract_sha,
                            readiness["architecture_contract_sha256"],prepare)
        checkout=personal_pre_a_checkout(prepare["code_head"])
        m.require(checkout["status"]=="MATCH" and
                  checkout["observed_head"]==prepare["code_head"] and
                  checkout["tracked_clean"] is True,"V7_EXACT_LOCAL_CHECKOUT_REQUIRED")
        bound_sha=m.digest(bound)
        av_root,base,_=avc.load(av_root,job_id)
        with avc.owner(av_root,base):
            # Recheck sealed identities at the write boundary. The source,
            # Gold and local projection were already validated by context;
            # no new OCR or scan and no alteration of the old sidecars.
            old=m.read_sidecar(av_root,job_id,contract_sha,"prepare")
            arch=m.read_sidecar(av_root,job_id,contract_sha,"architecture-prepare")
            m.require(old["contract.json"]==b.json_bytes(contract) and
                      m.digest(m.strict_json(arch["architecture-contract.json"]))==
                      bound["architecture_contract_sha256"],"V7_BASE_PREPARATION_CHANGED")
            relative=m.seal_sidecar(av_root,job_id,bound_sha,m.V7_PREP_PHASE,artifacts)
    return {"status":"PERSONAL_V7_PROMPTS_PREPARED_NOT_AUTHORIZED",
            "job_id":job_id,"contract_sha256":bound_sha,
            "legacy_contract_sha256":contract_sha,
            "architecture_contract_sha256":bound["architecture_contract_sha256"],
            "sidecar_relative_path":relative,
            "common_prompt_sha256":bound["common_prompt_sha256"],
            "prompt_sha256":{row["id"]:row["prompt_sha256"] for row in bound["slots"]},
            "code_checkout":checkout,"ci_run_id_candidate":prepare["ci_run_id"],
            "remote_ci_verified":False,"supported_client_boundary_verified":False,
            "actual_authority_verified":False,"actual_settlement_verified":False,
            "production_records_written":False,"authorized_submissions":0,
            "authorized_reservations":0,"live_execution_authorized":False,
            "model_requests":0,"provider_usage":"UNKNOWN","release":"HOLD",
            "blockers":[*readiness["blockers"],"EXACT_REMOTE_CI_AND_SCOPE_REVIEW_REQUIRED",
                        "OWNER_SOURCE_RIGHTS_AND_GOLD_REVIEW_REQUIRED",
                        "ACTUAL_COST_ACCESS_AND_SESSION_BOUNDARY_REQUIRED",
                        "V7_ACTUAL_WRITER_NOT_IMPLEMENTED"]}


def personal_manual_readiness(root,av_root,source_root,job_id,contract_sha):
    """Read-only V5 candidate readiness under the existing shared lock."""
    with c.controller_lock(root) as root:
        _,readiness,_,_=personal_manual_context_locked(root,av_root,source_root,job_id,contract_sha)
        return readiness


def personal_pre_a_checkout(expected_head):
    """Local tracked checkout observation, not a GitHub CI attestation."""
    from pathlib import Path
    import subprocess
    repo=Path(__file__).resolve().parents[1]
    report={"expected_head":expected_head,"observed_head":None,
            "tracked_clean":None,"status":"UNAVAILABLE","remote_ci_verified":False}
    def git(*args):
        return subprocess.run(["git","--no-optional-locks","-c","core.fsmonitor=false",
                               "-C",str(repo),*args],check=True,capture_output=True,
                              timeout=15).stdout
    try:
        top=Path(git("rev-parse","--show-toplevel").decode("utf-8").strip()).resolve()
        if top!=repo:return report
        head=git("rev-parse","HEAD").decode("ascii").strip()
        if not re.fullmatch(r"[0-9a-f]{40}",head):return report
        clean=not git("status","--porcelain","--untracked-files=no")
        if git("rev-parse","HEAD").decode("ascii").strip()!=head:return report
    except (OSError,ValueError,subprocess.SubprocessError):
        return report
    return {**report,"observed_head":head,"tracked_clean":clean,
            "status":"MATCH" if head==expected_head and clean else "MISMATCH"}


def personal_manual_pre_a(root,av_root,source_root,job_id,contract_sha):
    """Single no-submit Pre-A check; observations and proposals are not authority."""
    from . import wp5_authorization as auth, av_speech as m
    with c.controller_lock(root) as root:
        contract,readiness,_,_=personal_manual_context_locked(root,av_root,source_root,job_id,contract_sha)
        proposal=auth.personal_manual_proposal(contract,contract_sha,readiness)
        # Keep the historical readiness/proposal digest unchanged. Report the
        # additional current local observations separately, never as a receipt.
        artifacts=m.read_sidecar(av_root,job_id,contract_sha,"prepare")
        review=m.strict_json(artifacts["paddle-review.json"])
        m.require(m.digest(review)==contract["paddle_review_sha256"],
                  "PERSONAL_PRE_A_REVIEW_CHANGED")
        checkout=personal_pre_a_checkout(contract["code_head"])
        blockers=[*readiness["blockers"],"EXACT_REMOTE_CI_AND_SCOPE_REVIEW_REQUIRED",
                  "OWNER_SOURCE_RIGHTS_AND_GOLD_REVIEW_REQUIRED",
                  "ACTUAL_COST_ACCESS_AND_SESSION_BOUNDARY_REQUIRED"]
        if checkout["status"]!="MATCH":blockers.append("EXACT_LOCAL_CHECKOUT_REQUIRED")
        if not review["semantic_review_pass"]:blockers.append("PADDLE_SEMANTIC_REVIEW_NOT_ACCEPTED")
        details={"schema":"wp5_personal_pre_a_observations_v1",
                 "status":"BLOCKED_NOT_ACTUAL_READY","code_checkout":checkout,
                 "ci_run_id_candidate":contract["ci_run_id"],
                 "source_sha256":contract["source_sha256"],
                 "source_manifest_sha256":contract["source_manifest_sha256"],
                 "duration_ms":m.DURATION,"gold_sha256":contract["gold_sha256"],
                 "frame_index_sha256":contract["frame_index_sha256"],
                 "paddle_manifest_sha256":contract["paddle_manifest_sha256"],
                 "rights_record_sha256":contract["rights_sha256"],
                 "gold_review_record_sha256":contract["human_gold_review_sha256"],
                 "paddle_review_sha256":contract["paddle_review_sha256"],
                 "supplied_paddle_semantic_review_pass":review["semantic_review_pass"],
                 "supplied_paddle_critical_fabrication_count":review["critical_fabrication_count"],
                 "owner_notes_are_not_authenticated_evidence":True,
                 "local_quality_pass_required":False,
                 "executable_sha256":contract["executable_sha256"],
                 "requested_arguments":["--model",m.MODEL,"--effort",m.EFFORT,"--sandbox"],
                 "prompt_sha256":{v["id"]:v["prompt_sha256"] for v in contract["slots"]},
                 "supported_client_boundary_verified":False,
                 "actual_settlement_verified":False,"provider_usage":"UNKNOWN",
                 "blockers":blockers}
        return {**readiness,"proposal":proposal,"proposal_is_not_consent":True,
                "pre_a_observations":details,
                "next_action":"VERIFY_ACTUAL_SUPPORTED_BOUNDARY_AND_SEPARATE_A_APPROVAL"}


def personal_manual_status(root,av_root,source_root,job_id,contract_sha):
    """Read the shared personal chain, without resuming or granting consent."""
    with c.controller_lock(root) as root:
        contract,readiness,gold,index=personal_manual_context_locked(
            root,av_root,source_root,job_id,contract_sha,existing=True)
        records=p.personal_manual_records(root,contract,contract_sha,readiness,gold,index)
        state=p.personal_manual_reduce(contract,contract_sha,readiness,gold,index,records)
        return {**{k:v for k,v in state.items() if k!="links"},
                "status":"PERSONAL_MANUAL_READ_ONLY","blockers":readiness["blockers"]}



def personal_manual_comparison_rehearsal(root,source_root,job_id,contract_sha,
                                        readiness,records,architecture_review_record):
    """Connect only a structurally settled rehearsal pair to common scoring."""
    from . import av_speech as m, av_checkpoint as avc
    contract,gold,_,extension,_=m.load_architecture_preparation(root,source_root,job_id,contract_sha)
    root,base,_=avc.load(root,job_id)
    m.require(readiness.get("architecture_contract_sha256")==m.digest(extension),
              "PERSONAL_ARCHITECTURE_BINDING")
    state=p.personal_manual_reduce(contract,contract_sha,readiness,gold,
                                    avc.read(root,base/"visual-index.json"),records)
    m.require(state["states"]["A"]=="REVIEW_PASS" and
              state["states"]["B"] in ("REVIEW_PASS","REVIEW_FAIL") and
              state["consumed_slots"]==2,"PERSONAL_PAIR_NOT_REVIEWED")
    a,z=state["links"]["A"],state["links"]["B"]
    report=m.personal_comparison_review(root,source_root,job_id,contract_sha,
                capture_a=a["capture"],capture_b=z["capture"],review_a=a["review"],review_b=z["review"],
                native_review=z["operator_review"],architecture_review_record=architecture_review_record)
    return {**report,"rehearsal_journal_tip_sha256":state["tip_sha256"],
            "structural_rehearsal_only":True,"actual_settlement_verified":False}
