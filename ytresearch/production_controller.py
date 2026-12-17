"""WP4 production dispatch contract; actual TUI submission requires explicit owner action.

The offline rehearsal ledger is never promoted to real usage. This module
uses immutable reservation/settlement records under the existing shared
runtime lock; the lock is cooperative, not a provider-wide quota fence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

from . import research_batch as b
from . import transcript_workflow as w
from . import transcript_controller as c

BASE = Path("wp4-production")
SCHEMA = "wp4_production_authorization_v1"
CLOSED = ("CLOSED", "ALREADY_CLOSED", "OPERATOR_CONFIRMED_CLOSED")


def policy_payload(plans, total, models, paired, pilot, allow_full_primary, bindings_sha=None):
    cap = c.policy(total, models)
    if (not isinstance(plans, list) or not 1 <= len(plans) <= 100
            or len(set(plans)) != len(plans) or type(allow_full_primary) is not bool):
        raise b.BatchError("WP4_PRODUCTION_SCOPE_INVALID")
    for pid in plans:
        w.base_for(pid)
    if (not all(isinstance(x, str) and re.fullmatch(r"batch-[a-f0-9]{24}", x)
                for x in (paired, pilot)) or paired == pilot):
        raise b.BatchError("WP4_PRODUCTION_PROOF_IDS_INVALID")
    if bindings_sha is not None and (not isinstance(bindings_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", bindings_sha)):
        raise b.BatchError("WP4_PRODUCTION_BINDINGS_SHA_INVALID")
    return {"schema": SCHEMA, "plans": sorted(plans), "total_calls": cap["total_calls"],
            "bindings_sha256": bindings_sha,
            "model_caps": cap["model_caps"], "paired_batch": paired, "pilot_batch": pilot,
            "allow_full_primary": allow_full_primary, "retry_slots_authorized": 0,
            "requires_explicit_live_confirmation": True}


def policy_file(root):
    return b.safe_path(root, BASE / "policy.json")


def load_legacy_policy(root, expected=None):
    raw = b.read_bytes(policy_file(root))
    p = b.parse_json(raw)
    if p != policy_payload(p["plans"], p["total_calls"], p["model_caps"],
                           p["paired_batch"], p["pilot_batch"], p["allow_full_primary"], p["bindings_sha256"]) or p["bindings_sha256"] is None:
        raise b.BatchError("WP4_PRODUCTION_POLICY_INVALID")
    sha = b.digest(raw)
    marker = b.parse_json(b.read_bytes(b.safe_path(root, BASE / "policy-seal.json")))
    if marker != {"policy_sha256": sha} or (expected is not None and expected != sha):
        raise b.BatchError("WP4_PRODUCTION_POLICY_CHANGED")
    return p, sha


GENERATION_DIR = BASE / "generations"
GENERATION_SEALS = BASE / "generation-seals"
GENERATION_SCHEMA = "wp5_approval_generation_v1"


def generation_chain(root):
    """Keep the sealed WP4 policy as generation zero; append canonical records."""
    first, sha = load_legacy_policy(root)
    chain = [(first, sha, None)]
    path = b.safe_path(root, GENERATION_DIR)
    entries = sorted(path.iterdir()) if path.exists() else []
    seals_path = b.safe_path(root, GENERATION_SEALS)
    seals = sorted(x.name for x in seals_path.iterdir()) if seals_path.exists() else []
    if [x.name for x in entries] != seals:
        raise b.BatchError("WP5_GENERATION_SEAL_SET_MISMATCH")
    if len(entries) > 100:
        raise b.BatchError("WP5_GENERATION_LIMIT")
    plans = set(first["plans"])
    for i, entry in enumerate(entries, 1):
        if entry.name != f"{i:06d}.json":
            raise b.BatchError("WP5_GENERATION_SEQUENCE_GAP")
        raw = b.read_bytes(b.safe_path(root, GENERATION_DIR / entry.name))
        seal = b.parse_json(b.read_bytes(b.safe_path(root, GENERATION_SEALS / entry.name)))
        if seal != {"generation_sha256": b.digest(raw)}:
            raise b.BatchError("WP5_GENERATION_SEAL_MISMATCH")
        rec = b.parse_json(raw)
        allowed_fields = set(rec) if isinstance(rec, dict) else set()
        release_fields = {"release_contract_sha256", "release_slot"}
        if allowed_fields & release_fields:
            if (not release_fields <= allowed_fields or not isinstance(rec["release_contract_sha256"], str)
                    or not re.fullmatch(r"[a-f0-9]{64}", rec["release_contract_sha256"])
                    or type(rec["release_slot"]) is not int or rec["release_slot"] not in (1, 2)):
                raise b.BatchError("WP5_RELEASE_GENERATION_RECORD_INVALID")
            allowed_fields -= release_fields
        if "release_experimental_one_shot" in allowed_fields:
            if (rec["release_experimental_one_shot"] is not True or not release_fields <= set(rec)
                    or rec["release_slot"] != 1 or any(old and old.get("release_experimental_one_shot") is True
                                                       for _, _, old in chain)):
                raise b.BatchError("WP5_RELEASE_EXPERIMENT_GENERATION_INVALID")
            allowed_fields.remove("release_experimental_one_shot")
        if (not isinstance(rec, dict) or allowed_fields not in ({
                "schema", "generation", "previous_policy_sha256", "previous_history_sha256",
                "policy", "mode", "approval_sha256", "proposal_sha256"}, {
                "schema", "generation", "previous_policy_sha256", "previous_history_sha256",
                "policy", "mode", "approval_sha256", "proposal_sha256", "reuse_sha256"})
                or rec["schema"] != GENERATION_SCHEMA or type(rec["generation"]) is not int
                or rec["generation"] != i or rec["previous_policy_sha256"] != chain[-1][1]
                or rec["mode"] != "MANUAL" or raw != b.json_bytes(rec)
                or any(not isinstance(rec[k], str) or not re.fullmatch(r"[a-f0-9]{64}", rec[k])
                       for k in ("previous_history_sha256", "approval_sha256", "proposal_sha256"))):
            raise b.BatchError("WP5_GENERATION_RECORD_INVALID")
        if "reuse_sha256" in rec and (not isinstance(rec["reuse_sha256"], str)
                or not re.fullmatch(r"[a-f0-9]{64}", rec["reuse_sha256"])):
            raise b.BatchError("WP5_GENERATION_REUSE_SHA_INVALID")
        pol = rec["policy"]
        if (pol != policy_payload(pol["plans"], pol["total_calls"], pol["model_caps"],
                                  first["paired_batch"], first["pilot_batch"],
                                  first["allow_full_primary"], pol["bindings_sha256"])
                or pol["bindings_sha256"] is None or plans.intersection(pol["plans"])):
            raise b.BatchError("WP5_GENERATION_POLICY_INVALID")
        if "release_contract_sha256" in rec and (len(pol["plans"]) != 1 or pol["total_calls"] != 1
                or pol["model_caps"] != {"gemini-4-carbon-high": 1}):
            raise b.BatchError("WP5_RELEASE_GENERATION_RECORD_INVALID")
        plans.update(pol["plans"])
        chain.append((pol, b.digest(raw), rec))
    return chain


def load_policy(root, expected=None):
    policy, sha, _ = generation_chain(root)[-1]
    if expected is not None and expected != sha:
        raise b.BatchError("WP4_PRODUCTION_POLICY_CHANGED")
    return policy, sha


CLOSURES = BASE / "closures"
CLOSURE_SEALS = BASE / "closure-seals"


def reuse_digest(root, rows, plans):
    records = []
    for row in rows:
        if row["plan_id"] in plans:
            link = optional(root, file_for(row, "reuses"))
            if link is not None:
                records.append(link)
    return b.digest(b.json_bytes(records))


def history_digest(root, rows, plans):
    prior = []
    for row in rows:
        if row["plan_id"] in plans:
            records = {kind: optional(root, file_for(row, kind)) for kind in
                       ("reservations", "settlements", "reviews", "rate-pauses", "rate-resumes")}
            reuse = optional(root, file_for(row, "reuses"))
            if reuse is not None:
                records["reuse"] = reuse
            prior.append({"plan_id": row["plan_id"], "index": row["index"], "records": records})
    directory = b.safe_path(root, CLOSURES)
    if directory.exists():
        for entry in sorted(directory.iterdir()):
            rec = optional(root, CLOSURES / entry.name)
            if not isinstance(rec, dict) or not isinstance(rec.get("plans"), list):
                raise b.BatchError("WP5_CLOSURE_INVALID")
            if set(rec["plans"]) <= plans:
                prior.append({"closure": rec})
    return b.digest(b.json_bytes(prior))


def file_for(row, kind):
    return BASE / kind / (row["plan_id"] + "-" + str(row["index"]) + ".json")


def optional(root, path):
    p = b.safe_path(root, path)
    return b.parse_json(b.read_bytes(p)) if p.exists() else None


def rows_for(root, p):
    folder = b.safe_path(root, Path("wp4-transcripts"))
    names = sorted(x.name for x in folder.iterdir())
    if len(names) > 100 or not set(p["plans"]) <= set(names):
        raise b.BatchError("WP4_PRODUCTION_SCOPE_CHANGED")
    rows = []
    for pid in names:
        _, base, plan = w.load(root, pid)
        if pid in p["plans"] and plan["model"] not in p["model_caps"]:
            raise b.BatchError("WP4_PRODUCTION_MODEL_NOT_AUTHORIZED")
        for window in plan["chunks"]:
            bound = w.read_binding(root, base, pid, plan, window)
            if bound is None:
                if pid in p["plans"]:
                    raise b.BatchError("WP4_PRODUCTION_ALL_CHUNKS_REQUIRED")
                continue
            record, batch_base, batch_plan = bound
            if record["batch_id"] in (p["paired_batch"], p["pilot_batch"]):
                raise b.BatchError("WP4_PRODUCTION_PROOF_BATCH_REUSED")
            # Synthetic media bytes are not accepted into the production policy.
            if plan["source_assets_sha256"] in {c.fixture_assets(n) for n in c.FIXTURES}:
                raise b.BatchError("WP4_PRODUCTION_SYNTHETIC_INPUT_FORBIDDEN")
            source, media = c.request_keys(plan, window, record["media_sha256"])
            rows.append({"plan_id": pid, "index": window["index"], "batch_id": record["batch_id"],
                         "model": plan["model"], "source_key": source, "media_key": media,
                         "base": batch_base, "job": batch_plan["jobs"][0], "batch_plan": batch_plan})
    if len({x["batch_id"] for x in rows}) != len(rows):
        raise b.BatchError("WP4_PRODUCTION_DUPLICATE_BINDING")
    return rows


def binding_digest(rows, p):
    return b.digest(b.json_bytes([{k: r[k] for k in
                                  ("plan_id", "index", "batch_id", "model", "source_key", "media_key")}
                                 for r in rows if r["plan_id"] in p["plans"]]))


def reservation(row, sha):
    return {"policy_sha256": sha, **{k: row[k] for k in
            ("plan_id", "index", "batch_id", "model", "source_key", "media_key")},
            "reservation": "POSSIBLE_SUBMISSION"}


def row_report(root, row):
    folder = row["base"] / row["job"]["id"]
    claim = b.safe_path(root, folder / "claim.json")
    if not claim.exists() and any(b.safe_path(root, folder / name).exists() for name in
            ("response.txt", "receipt.json", "live-session.snapshot",
             "live-session-alias.snapshot", "live-pilot.json", "wp4-recovery-attestation.json",
             "wp5-manual-submit-intent.json", "wp5-trace-pair-evidence.json",
             "wp5-post-close-recovery.json")):
        raise b.BatchError("WP5_ORPHAN_CAPTURE_WITHOUT_CLAIM")
    if claim.exists() and b.parse_json(b.read_bytes(claim)) != {
            "job": row["job"], "reservation": "POSSIBLE_SUBMISSION"}:
        raise b.BatchError("WP4_PRODUCTION_CLAIM_INVALID")
    return b.report(root, row["batch_id"])["jobs"][0]


def matching_user_envelopes(full, alias):
    """Production requires correlation of input envelopes, not only output text."""
    try:
        def input_row(raw):
            return b.parse_json(next(line for line in raw.splitlines() if line.strip()))
        first, second = input_row(full), input_row(alias)
        keys = ("type", "source", "status", "content", "media")
        return (isinstance(first, dict) and isinstance(second, dict)
                and all(k in first and k in second and first[k] == second[k] for k in keys)
                and first["type"] == "USER_INPUT" and first["source"] == "USER_EXPLICIT"
                and first["status"] == "DONE" and isinstance(first["media"], list)
                and len(first["media"]) == 1)
    except (StopIteration, ValueError, TypeError, KeyError, UnicodeError, b.BatchError):
        return False


def manual_intent_path(row):
    return row["base"] / row["job"]["id"] / "wp5-manual-submit-intent.json"


def record_manual_intent(root, base, plan, job, permit, hwnd, title):
    """Exclusive local intent before operator is invited to submit.

    Window identity is only a stage identifier, not proof of foreground,
    prompt, attachment ingress, readiness, or actual submission.
    """
    verify_dispatch(root, base, plan, job, permit)
    if type(hwnd) is not int or hwnd <= 0 or not isinstance(title, str) or not title:
        raise b.BatchError("WP5_MANUAL_WINDOW_IDENTITY_INVALID")
    row = {"base": base, "job": job}
    folder = base / job["id"]
    claim = b.read_bytes(b.safe_path(root, folder / "claim.json"))
    if b.parse_json(claim) != {"job": job, "reservation": "POSSIBLE_SUBMISSION"}:
        raise b.BatchError("WP4_PRODUCTION_CLAIM_INVALID")
    obj = {"schema": "wp5_manual_submit_intent_v1",
           "permit": permit, "batch_id": base.name,
           "claim_sha256": b.digest(claim), "media_sha256": plan["media_sha256"],
           "window_identity_sha256": b.digest(b.json_bytes({"hwnd": hwnd, "title": title})),
           "operator_verification_required": True, "automatic_submission": False,
           "provider_submission_verified": False}
    raw = b.json_bytes(obj)
    path = b.safe_path(root, manual_intent_path(row))
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        b.os.fsync(handle.fileno())
    return b.digest(raw)


def validate_manual_intent(root, row, evidence):
    path = b.safe_path(root, manual_intent_path(row))
    if not path.exists():
        res = optional(root, file_for(row, "reservations"))
        if ("manual_submission_intent_sha256" in evidence
                or (res is not None and res["policy_sha256"] != load_legacy_policy(root)[1])):
            raise b.BatchError("WP5_MANUAL_INTENT_MISSING")
        return False  # historical WP4 evidence must remain readable
    raw = b.read_bytes(path)
    obj = b.parse_json(raw)
    res = optional(root, file_for(row, "reservations"))
    folder = row["base"] / row["job"]["id"]
    if (not isinstance(obj, dict) or set(obj) != {"schema", "permit", "batch_id",
            "claim_sha256", "media_sha256", "window_identity_sha256",
            "operator_verification_required", "automatic_submission",
            "provider_submission_verified"}
            or obj["schema"] != "wp5_manual_submit_intent_v1"
            or res is None
            or obj["permit"] != {"plan_id": row["plan_id"], "index": row["index"],
                                 "policy_sha256": res["policy_sha256"]}
            or obj["batch_id"] != row["batch_id"]
            or obj["media_sha256"] != row["batch_plan"]["media_sha256"]
            or obj["claim_sha256"] != b.digest(b.read_bytes(b.safe_path(root, folder / "claim.json")))
            or not isinstance(obj["window_identity_sha256"], str)
            or not re.fullmatch(r"[a-f0-9]{64}", obj["window_identity_sha256"])
            or obj["operator_verification_required"] is not True
            or obj["automatic_submission"] is not False
            or obj["provider_submission_verified"] is not False
            or raw != b.json_bytes(obj)
            or evidence.get("submission_mode") != "MANUAL"
            or evidence.get("manual_submission_intent_sha256") != b.digest(raw)):
        raise b.BatchError("WP5_MANUAL_INTENT_INVALID")
    return True


def trace_pair_record(full, alias, source):
    primary = source == b.FULL_PRIMARY_SOURCE
    if source not in ("SESSION_TRACE_PILOT", b.FULL_PRIMARY_SOURCE):
        raise b.BatchError("WP5_TRACE_PAIR_SOURCE_INVALID")
    raw = b.session_log_candidate(full, live=True)
    second = b.session_log_candidate(alias, live=True)
    if (raw is None or not matching_user_envelopes(full, alias)
            or (primary and b.full_primary_candidate(full, alias) != raw)
            or (not primary and (second is None or
                b.compare_capture_candidate(second, raw) not in ("EXACT_TEXT_MATCH", "JSON_CONTENT_MATCH")))):
        raise b.BatchError("WP5_TRACE_PAIR_INVALID")
    return {"schema": "wp5_trace_pair_evidence_v1", "capture_source": source,
            "session_sha256": b.digest(full), "alias_sha256": b.digest(alias),
            "response_sha256": b.digest(raw),
            "completion_evidence": ("FULL_PRIMARY_MALFORMED_ALIAS_STABLE_30S" if primary
                                    else "TWO_AGREEING_DONE_TRACES_STABLE_5S"),
            "provider_ingress_verified": False}


def saved_pair_proof(root, folder, full, alias):
    proof = optional(root, folder / "wp5-trace-pair-evidence.json")
    if proof is not None:
        if not isinstance(proof, dict) or proof != trace_pair_record(full, alias, proof.get("capture_source")):
            raise b.BatchError("WP5_SAVED_TRACE_PAIR_PROOF_INVALID")
    return proof


def validate_post_close_proof(root, folder, full, alias):
    record = optional(root, folder / "wp5-post-close-recovery.json")
    if record is None:
        return None
    attestation = optional(root, folder / "wp4-recovery-attestation.json")
    raw = b.session_log_candidate(full, live=True)
    second = b.session_log_candidate(alias, live=True)
    if (not isinstance(record, dict) or not isinstance(attestation, dict)
            or raw is None or second is None
            or not matching_user_envelopes(full, alias)
            or b.compare_capture_candidate(second, raw) not in ("EXACT_TEXT_MATCH", "JSON_CONTENT_MATCH")
            or record != {"schema": "wp5_post_close_session_recovery_v1",
                "review_sha256": attestation.get("review_sha256"),
                "baseline_sha256": b.digest(b.read_bytes(b.safe_path(root, folder / "session-baseline.json"))),
                "session_sha256": b.digest(full), "alias_sha256": b.digest(alias),
                "response_sha256": b.digest(raw), "same_session_operator_attested": True,
                "provider_ingress_verified": False}
            or attestation.get("session_sha256") != b.digest(full)
            or attestation.get("alias_sha256") != b.digest(alias)
            or not isinstance(record["review_sha256"], str)
            or not re.fullmatch(r"[a-f0-9]{64}", record["review_sha256"])):
        raise b.BatchError("WP5_POST_CLOSE_RECOVERY_PROOF_INVALID")
    return record


def settled_evidence(root, row, report):
    allowed = ("SESSION_TRACE_PILOT", "SESSION_TRACE_RECOVERY", b.FULL_PRIMARY_SOURCE)
    source = report.get("capture_source")
    if source not in allowed:
        raise b.BatchError("WP5_PRODUCTION_CAPTURE_SOURCE_REQUIRED")
    evidence = b.completed_live_job(root, row["base"], row["job"], report)
    folder = row["base"] / row["job"]["id"]
    full = b.read_bytes(b.safe_path(root, folder / "live-session.snapshot"), b.MAX_LOG)
    alias = b.read_bytes(b.safe_path(root, folder / "live-session-alias.snapshot"), b.MAX_LOG)
    if (evidence.get("capture_source") != source or evidence.get("alias_sha256") != b.digest(alias)
            or not matching_user_envelopes(full, alias)):
        raise b.BatchError("WP5_PRODUCTION_INPUT_EVIDENCE_MISMATCH")
    proof = saved_pair_proof(root, folder, full, alias)
    if proof is not None:
        if (evidence.get("trace_pair_evidence_sha256") != b.digest(b.json_bytes(proof))
                or evidence.get("capture_source") != proof["capture_source"]
                or evidence.get("completion_evidence") != proof["completion_evidence"]):
            raise b.BatchError("WP5_TRACE_PAIR_PROOF_LINK_INVALID")
    elif "trace_pair_evidence_sha256" in evidence:
        raise b.BatchError("WP5_TRACE_PAIR_PROOF_MISSING")
    validate_post_close_proof(root, folder, full, alias)
    validate_manual_intent(root, row, evidence)
    release_obs = b.safe_path(root, folder / "wp5-release-tui-observation.json")
    if release_obs.exists() or "release_tui_observation_sha256" in evidence:
        raw_obs = b.read_bytes(release_obs)
        obs = b.parse_json(raw_obs)
        if (not isinstance(obs, dict) or obs.get("status") != "TUI_STAGED_LABELS_CANDIDATE_ONLY"
                or obs.get("live_execution_authorized") is not False
                or obs.get("actual_model") != "UNKNOWN" or obs.get("actual_media_identity") != "UNKNOWN"
                or evidence.get("release_tui_observation_sha256") != b.digest(raw_obs)
                or not isinstance(evidence.get("release_native_executable_sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", evidence["release_native_executable_sha256"])):
            raise b.BatchError("WP5_RELEASE_TUI_EVIDENCE_CHANGED")
    raw = b.read_bytes(b.safe_path(root, folder / "response.txt"))
    receipt = b.parse_json(b.read_bytes(b.safe_path(root, folder / "receipt.json")))
    if receipt["response_sha256"] != b.digest(raw):
        raise b.BatchError("WP4_PRODUCTION_RESPONSE_CHANGED")
    return b.digest(raw)


def settlement_record(root, row, rep, reservation_sha):
    record = {"reservation_sha256": reservation_sha,
              "response_sha256": settled_evidence(root, row, rep)}
    intent = b.safe_path(root, manual_intent_path(row))
    if intent.exists():
        folder = row["base"] / row["job"]["id"]
        record["manual_submission_intent_sha256"] = b.digest(b.read_bytes(intent))
        record["live_evidence_sha256"] = b.digest(b.read_bytes(
            b.safe_path(root, folder / "live-pilot.json")))
    proof_path = b.safe_path(root, row["base"] / row["job"]["id"] / "wp5-trace-pair-evidence.json")
    if proof_path.exists():
        record["trace_pair_evidence_sha256"] = b.digest(b.read_bytes(proof_path))
    recovered_path = b.safe_path(root, row["base"] / row["job"]["id"] / "wp5-post-close-recovery.json")
    if recovered_path.exists():
        record["post_close_recovery_sha256"] = b.digest(b.read_bytes(recovered_path))
    return record


def _legacy_inventory(root, p, sha):
    """Revalidate all bound claims, settled receipts and immutable records."""
    # configure validates a new legacy policy before the first seal exists.
    chain = generation_chain(root) if policy_file(root).exists() else [(p, sha, None)]
    if (p, sha) != chain[-1][:2]:
        raise b.BatchError("WP4_PRODUCTION_POLICY_CHANGED")
    owners, counts, historical_plans = {}, {}, set()
    combined = {**p, "plans": [], "model_caps": {}}
    for policy, policy_sha, rec in chain:
        combined["plans"].extend(policy["plans"])
        combined["model_caps"].update(policy["model_caps"])
        counts[policy_sha] = {m: 0 for m in policy["model_caps"]}
        for pid in policy["plans"]:
            owners[pid] = (policy, policy_sha)
    rows = rows_for(root, combined)
    closed = {}
    known_closures = set()
    for policy, policy_sha, rec in chain:
        path = CLOSURES / (policy_sha + ".json")
        closure = optional(root, path)
        seal = optional(root, CLOSURE_SEALS / path.name)
        if closure is None and seal is None:
            continue
        if closure is None or seal != {"closure_sha256": b.digest(b.json_bytes(closure))}:
            raise b.BatchError("WP5_CLOSURE_SEAL_MISMATCH")
        known_closures.add(path.name)
        expected = [r for r in rows if r["plan_id"] in policy["plans"]
                    and optional(root, file_for(r, "reservations")) is None
                    and optional(root, file_for(r, "reuses")) is None]
        if (not isinstance(closure, dict) or set(closure) != {
                "schema", "policy_sha256", "plans", "unstarted_bindings_sha256", "review_sha256"}
                or closure["schema"] != "wp5_approval_closure_v1"
                or closure["policy_sha256"] != policy_sha or closure["plans"] != policy["plans"]
                or closure["unstarted_bindings_sha256"] != binding_digest(expected, policy)
                or not isinstance(closure["review_sha256"], str)
                or not re.fullmatch(r"[a-f0-9]{64}", closure["review_sha256"])):
            raise b.BatchError("WP5_CLOSURE_INVALID")
        closed[policy_sha] = closure
    for location in (CLOSURES, CLOSURE_SEALS):
        directory = b.safe_path(root, location)
        if directory.exists() and {x.name for x in directory.iterdir()} != known_closures:
            raise b.BatchError("WP5_ORPHAN_CLOSURE")
    for policy, policy_sha, rec in chain:
        if policy["bindings_sha256"] != binding_digest(rows, policy):
            raise b.BatchError("WP4_PRODUCTION_APPROVED_BINDINGS_CHANGED")
        reuse_sha = reuse_digest(root, rows, policy["plans"])
        expected_reuse = rec.get("reuse_sha256") if rec is not None else None
        if reuse_sha != (expected_reuse or b.digest(b.json_bytes([]))):
            raise b.BatchError("WP5_GENERATION_REUSE_CHANGED")
        if rec is not None and rec["previous_history_sha256"] != history_digest(root, rows, historical_plans):
            raise b.BatchError("WP5_GENERATION_HISTORY_CHANGED")
        historical_plans.update(policy["plans"])
    seen = {kind: set() for kind in ("reservations", "settlements", "reviews", "rate-pauses", "rate-resumes")}
    consumed = {m: 0 for m in p["model_caps"]}
    sources, media = set(), set()
    blocked, paused, pending = [], [], []
    states = []
    reuse_names, reused, captured = set(), [], {}
    for row in rows:
        rep = row_report(root, row)
        records = {}
        for kind in seen:
            path = file_for(row, kind)
            value = optional(root, path)
            records[kind] = value
            if value is not None:
                seen[kind].add(path.name)
        res, done, review, pause, resume = (records[k] for k in seen)
        reuse_path = file_for(row, "reuses")
        reuse = optional(root, reuse_path)
        if reuse is not None:
            reuse_names.add(reuse_path.name)
            if res is not None or rep["claim_exists"] or any(x is not None for x in (done, review, pause, resume)):
                raise b.BatchError("WP5_REUSE_HAS_OWN_ATTEMPT")
            reused.append((row, reuse))
            state = "REUSED_CAPTURE"
        elif res is None:
            if rep["claim_exists"] or any(x is not None for x in (done, review, pause, resume)):
                raise b.BatchError("WP4_PRODUCTION_UNTRACKED_CLAIM_OR_RECORD")
            owner = owners.get(row["plan_id"])
            if owner is not None and owner[1] in closed:
                state = "CLOSED_UNSTARTED"
            elif row["plan_id"] in p["plans"]:
                pending.append(row)
                state = "PENDING"
            elif row["plan_id"] in owners:
                raise b.BatchError("WP5_HISTORICAL_GENERATION_NOT_TERMINAL")
            else:
                state = "PENDING"
        else:
            owner = owners.get(row["plan_id"])
            if (owner is None or res != reservation(row, owner[1])
                    or row["source_key"] in sources or row["media_key"] in media):
                raise b.BatchError("WP4_PRODUCTION_RESERVATION_IDENTITY_MISMATCH")
            sources.add(row["source_key"])
            media.add(row["media_key"])
            owner_policy, owner_sha = owner
            counts[owner_sha][row["model"]] += 1
            if owner_sha == sha:
                consumed[row["model"]] += 1
            identity = b.digest(b.json_bytes(res))
            if done is not None:
                if (review is not None or rep["status"] != "CAPTURED" or
                        (rep.get("capture_source") == b.FULL_PRIMARY_SOURCE and not owner_policy["allow_full_primary"]) or
                        done != settlement_record(root, row, rep, identity)):
                    raise b.BatchError("WP4_PRODUCTION_SETTLEMENT_INVALID")
                state = "CAPTURED"
                captured[row["batch_id"]] = (row, done)
            elif review is not None:
                if (set(review) != {"reservation_sha256", "review_sha256", "archive_status"}
                        or review["reservation_sha256"] != identity
                        or review["archive_status"] != rep["status"]
                        or rep["status"] == "CAPTURED"):
                    raise b.BatchError("WP4_PRODUCTION_REVIEW_INVALID")
                state = "REVIEWED_FAILURE"
            else:
                blocked.append(row)
                state = "RESERVED_UNRESOLVED"
            if pause is not None:
                if (set(pause) != {"reservation_sha256", "not_before_epoch", "review_sha256"}
                        or pause["reservation_sha256"] != identity
                        or type(pause["not_before_epoch"]) is not int):
                    raise b.BatchError("WP4_PRODUCTION_PAUSE_INVALID")
                if resume is None:
                    paused.append(row)
                elif (set(resume) != {"pause_sha256", "review_sha256", "resumed_epoch"}
                      or resume["pause_sha256"] != b.digest(b.json_bytes(pause))
                      or type(resume["resumed_epoch"]) is not int
                      or resume["resumed_epoch"] < pause["not_before_epoch"]
                      or state == "RESERVED_UNRESOLVED"):
                    raise b.BatchError("WP4_PRODUCTION_RESUME_INVALID")
            elif resume is not None:
                raise b.BatchError("WP4_PRODUCTION_RESUME_WITHOUT_PAUSE")
        if row["plan_id"] in owners and owners[row["plan_id"]][1] != sha:
            if state not in ("CAPTURED", "REVIEWED_FAILURE", "CLOSED_UNSTARTED", "REUSED_CAPTURE") or row in paused:
                raise b.BatchError("WP5_HISTORICAL_GENERATION_NOT_TERMINAL")
        states.append({"plan_id": row["plan_id"], "chunk_index": row["index"],
                       "state": state, "archive_status": rep["status"]})
    for row, reuse in reused:
        if not isinstance(reuse, dict):
            raise b.BatchError("WP5_REUSE_RECORD_INVALID")
        source = captured.get(reuse.get("source_batch_id"))
        if (source is None or row_report(root, source[0]).get("model_reported_status") != "COMPLETE"
                or reuse != reuse_record(row, *source)):
            raise b.BatchError("WP5_REUSE_RECORD_INVALID")
        state = next(x for x in states if x["plan_id"] == row["plan_id"] and x["chunk_index"] == row["index"])
        state["reused_from_batch_id"] = source[0]["batch_id"]
        state["response_sha256"] = source[1]["response_sha256"]
    seen["reuses"] = reuse_names
    for kind, known in seen.items():
        directory = b.safe_path(root, BASE / kind)
        if directory.exists() and {x.name for x in directory.iterdir()} != known:
            raise b.BatchError("WP4_PRODUCTION_ORPHAN_RECORD")
    used = sum(consumed.values())
    history = []
    for policy, policy_sha, rec in chain:
        per_model = counts[policy_sha]
        total_used = sum(per_model.values())
        if total_used > policy["total_calls"] or any(per_model[m] > cap for m, cap in policy["model_caps"].items()):
            raise b.BatchError("WP4_PRODUCTION_BUDGET_EXCEEDED")
        history.append({"policy_sha256": policy_sha, "max_total_calls": policy["total_calls"],
                        "consumed_or_reserved": total_used, "per_model": per_model,
                        "active": policy_sha == sha, "closed": policy_sha in closed})
    if any(owners[r["plan_id"]][1] in closed for r in blocked + paused):
        raise b.BatchError("WP5_CLOSED_GENERATION_UNRESOLVED")
    return {"closed": sha in closed, "history": history, "rows": rows,
            "captured": captured, "reused": [r for r, _ in reused], "pending": pending, "blocked": blocked, "paused": paused,
            "sources": sources, "media": media, "consumed": consumed, "states": states,
            "used": used}


PAIRED_V2 = BASE / "paired-v2"
PAIRED_SCHEMA = "wp5_paired_journal_event_v2"
PAIRED_ACTIONS = ("APPROVE", "RESERVE", "STAGE", "INTENT", "CAPTURE", "SETTLE", "REVIEW", "FAIL")


def inventory(root, p, sha):
    # A separate v2 namespace may never silently disappear from the legacy
    # accounting view. Even an incomplete journal fences legacy authority.
    if b.safe_path(root, PAIRED_V2).exists():
        raise b.BatchError("WP5_PAIRED_V2_LEGACY_AUTHORITY_BLOCKED")
    return _legacy_inventory(root, p, sha)


def paired_history_locked(root):
    """Read the existing real legacy inventory under its shared lock."""
    root=b.safe_root(root)
    if b.safe_path(root, PAIRED_V2).exists():
        raise b.BatchError("WP5_PAIRED_V2_JOURNAL_ALREADY_PRESENT")
    return _paired_legacy_snapshot_locked(root)


def _paired_legacy_snapshot_locked(root):
    # Read-only legacy history for the v2 transaction; never legacy authority.
    policy,policy_sha=load_policy(root)
    inv=_legacy_inventory(root,policy,policy_sha)
    if inv["blocked"] or inv["paused"] or inv["pending"] or (
            not inv["closed"] and inv["used"]!=policy["total_calls"]):
        raise b.BatchError("WP5_PAIRED_V2_PRIOR_GENERATION_NOT_TERMINAL")
    chain=generation_chain(root)
    plans={pid for pol,_,_ in chain for pid in pol["plans"]}
    reserved=[]
    for row in inv["rows"]:
        res=optional(root,file_for(row,"reservations"))
        if res is None:
            continue
        _,_,plan=w.load(root,row["plan_id"])
        reserved.append({"plan_id":row["plan_id"],"index":row["index"],
                         "batch_id":row["batch_id"],
                         "source_assets_sha256":plan["source_assets_sha256"],
                         "media_sha256":row["batch_plan"]["media_sha256"],
                         "reservation_sha256":b.digest(b.json_bytes(res))})
    # Include historical claimed research batches outside the production
    # ledger. Never equate a new encoding or prompt hash with a fresh source.
    folder=b.safe_path(root,Path("phase2-batches"))
    entries=sorted(x.name for x in folder.iterdir() if x.name.startswith("batch-"))
    if len(entries)>4096:
        raise b.BatchError("WP5_PAIRED_V2_HISTORY_LIMIT")
    claims=[]
    for bid in entries:
        _,base,plan=b.load_plan(root,bid)
        for job in plan["jobs"]:
            claim=b.safe_path(root,base/job["id"]/"claim.json")
            if claim.exists():
                b.workspace(root,base,job,plan)
                claims.append({"batch_id":bid,"job_id":job["id"],
                               "media_sha256":plan["media_sha256"],
                               "claim_sha256":b.digest(b.read_bytes(claim))})
    return {"schema":"wp5_paired_legacy_history_v2","policy_sha256":policy_sha,
            "history_sha256":history_digest(root,inv["rows"],plans),
            "generation_count":len(chain),
            "cumulative_consumed_or_reserved":sum(g["consumed_or_reserved"] for g in inv["history"]),
            "reservations":reserved,"claimed_batches":claims,
            "original_source_lineage_verified":False,"provider_usage":"UNKNOWN"}


def paired_history(root):
    with c.controller_lock(root) as root:
        return paired_history_locked(root)


def paired_replay(contract, contract_sha, events, *, domain):
    """Strict typed event reduction; no authorization or provider action.

    A journal can be rehearsed in a disposable root. Real event writing
    is not exposed until the actual transport boundary is accepted.
    """
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.require(domain in ("SYNTHETIC","PRODUCTION"),"JOURNAL_DOMAIN")
    m.require(isinstance(events,list) and len(events)<=16,"JOURNAL_LIMIT")
    state={"A":"NEW","B":"NEW"}
    previous=contract_sha
    refs={"A":{},"B":{}}
    sessions=set()
    receipts=set()
    attempts=set()
    approvals=set()
    consumed=0
    for i,event in enumerate(events,1):
        m.fields(event,("schema","domain","sequence","previous_sha256","contract_sha256",
                        "slot","action","payload"),"EVENT_FIELDS")
        slot,action,payload=event["slot"],event["action"],event["payload"]
        m.require(event["schema"]==PAIRED_SCHEMA and event["domain"]==domain and
                  type(event["sequence"]) is int and event["sequence"]==i and
                  event["previous_sha256"]==previous and event["contract_sha256"]==contract_sha and
                  slot in state and action in PAIRED_ACTIONS,"EVENT_CHAIN")
        m.require(slot=="A" and state["B"]=="NEW" or slot=="B" and state["A"]=="REVIEW_PASS",
                  "JOURNAL_ORDER")
        prior=state[slot]; link=refs[slot]
        def shape(names):
            m.fields(payload,names,"EVENT_PAYLOAD")
        def hashes(*names):
            m.require(all(m.sha(payload.get(n)) for n in names),"EVENT_HASH")
        def bound(field,old):
            m.require(payload.get(field)==link.get(old) and m.sha(payload.get(field)),
                      "EVENT_BINDING")
        if action=="APPROVE":
            shape(("proposal_sha256","consent_sha256","prior_review_sha256"))
            hashes("proposal_sha256","consent_sha256")
            m.require(prior=="NEW" and payload["consent_sha256"] not in approvals and
                      payload["prior_review_sha256"]==(None if slot=="A" else refs["A"].get("REVIEW")),
                      "APPROVAL_ORDER")
            approvals.add(payload["consent_sha256"]);new="APPROVED"
        elif action=="RESERVE":
            shape(("approval_sha256","attempt_sha256"))
            bound("approval_sha256","APPROVE");hashes("attempt_sha256")
            m.require(prior=="APPROVED" and consumed<2 and payload["attempt_sha256"] not in attempts,
                      "RESERVATION_ORDER")
            attempts.add(payload["attempt_sha256"]);consumed+=1;new="RESERVED"
        elif action=="STAGE":
            shape(("reservation_sha256","transport_sha256","session_sha256"))
            bound("reservation_sha256","RESERVE");hashes("transport_sha256","session_sha256")
            m.require(prior=="RESERVED" and payload["session_sha256"] not in sessions,
                      "STAGE_ORDER")
            sessions.add(payload["session_sha256"]);link["session"]=payload["session_sha256"];new="STAGED"
        elif action=="INTENT":
            shape(("stage_sha256","manual_only"))
            bound("stage_sha256","STAGE")
            m.require(prior=="STAGED" and payload["manual_only"] is True,"INTENT_ORDER")
            new="INTENT_RECORDED"
        elif action=="CAPTURE":
            shape(("intent_sha256","response_sha256","receipt_sha256","session_sha256"))
            bound("intent_sha256","INTENT");bound("session_sha256","session")
            hashes("response_sha256","receipt_sha256")
            m.require(prior=="INTENT_RECORDED" and payload["receipt_sha256"] not in receipts,
                      "CAPTURE_ORDER")
            receipts.add(payload["receipt_sha256"]);link["response"]=payload["response_sha256"]
            link["receipt"]=payload["receipt_sha256"];new="CAPTURED"
        elif action=="SETTLE":
            shape(("capture_sha256","receipt_sha256"))
            bound("capture_sha256","CAPTURE");bound("receipt_sha256","receipt")
            m.require(prior=="CAPTURED","SETTLEMENT_ORDER");new="SETTLED"
        elif action=="REVIEW":
            shape(("settlement_sha256","review_sha256","quality_sha256","passed"))
            bound("settlement_sha256","SETTLE");hashes("review_sha256","quality_sha256")
            m.require(prior=="SETTLED" and type(payload["passed"]) is bool,"REVIEW_ORDER")
            new="REVIEW_PASS" if payload["passed"] else "REVIEW_FAIL"
        else:
            shape(("last_event_sha256","failure_review_sha256","inactive_confirmed"))
            hashes("failure_review_sha256")
            m.require(prior in ("APPROVED","RESERVED","STAGED","INTENT_RECORDED","CAPTURED","SETTLED") and
                      payload["last_event_sha256"]==previous and payload["inactive_confirmed"] is True,
                      "FAILURE_ORDER")
            new="STOPPED_NO_REPLAY"
        previous=b.digest(b.json_bytes(event));link[action]=previous;state[slot]=new
    # A valid hash chain is not trusted production provenance.
    # Relabeling a rehearsal cannot establish actual authority.
    m.require(domain!="PRODUCTION" or not events,"PRODUCTION_EVIDENCE_UNVERIFIED")
    return {"domain":domain,"states":state,"event_count":len(events),"tip_sha256":previous,
            "consumed_slots":consumed,"unspent_slots":2-consumed,"refs":refs,
            "actual_production_authority":False,"authorized_submissions":0,
            "model_requests":0,"provider_usage":"UNKNOWN","release":"HOLD"}


def paired_recovery_disposition(contract, contract_sha, events, *, domain):
    """Classify a verified chain without granting continuation or refund."""
    state=paired_replay(contract,contract_sha,events,domain=domain)
    active=next((slot for slot in ("B","A") if state["states"][slot]!="NEW"),None)
    phase=state["states"][active] if active else "NEW"
    if phase in ("APPROVED","RESERVED","STAGED","INTENT_RECORDED","CAPTURED","SETTLED"):
        disposition="STOP_REQUIRE_INACTIVE_AND_INDEPENDENT_REVIEW"
    elif phase in ("REVIEW_FAIL","STOPPED_NO_REPLAY"):
        disposition="TERMINAL_NO_REPLAY"
    elif phase=="REVIEW_PASS":
        disposition="REVIEW_COMPLETE_NO_AUTOMATIC_NEXT_SLOT"
    else:
        disposition="NO_ATTEMPT"
    return {"schema":"wp5_paired_recovery_disposition_v2","domain":domain,
            "contract_sha256":contract_sha,"journal_tip_sha256":state["tip_sha256"],
            "slot":active,"phase":phase,"disposition":disposition,
            "consumed_slots":state["consumed_slots"],"refund_authorized":False,
            "replay_authorized":False,"authorized_submissions":0,
            "live_execution_authorized":False,"provider_usage":"UNKNOWN",
            "release":"HOLD"}


def paired_event(contract, contract_sha, events, slot, action, payload, *, domain):
    previous=paired_replay(contract,contract_sha,events,domain=domain)
    event={"schema":PAIRED_SCHEMA,"domain":domain,"sequence":len(events)+1,
           "previous_sha256":previous["tip_sha256"],"contract_sha256":contract_sha,
           "slot":slot,"action":action,"payload":payload}
    paired_replay(contract,contract_sha,events+[event],domain=domain)
    return event


def paired_read_journal(root, contract, contract_sha, *, domain):
    """Exact ordered event bytes, strict chain; partial records block."""
    folder=b.safe_path(root,PAIRED_V2)
    if not folder.exists():
        return []
    if not folder.is_dir():
        raise b.BatchError("WP5_PAIRED_V2_JOURNAL_INVALID")
    all_names={x.name for x in folder.iterdir()}
    files=sorted(n for n in all_names if re.fullmatch(r"[0-9]{3}\.json",n))
    if not files or len(files)>16 or files!=[f"{i:03d}.json" for i in range(1,len(files)+1)]:
        raise b.BatchError("WP5_PAIRED_V2_JOURNAL_SEQUENCE")
    events=[]
    for name in files:
        raw=b.read_bytes(b.safe_path(root,PAIRED_V2/name))
        event=b.parse_json(raw)
        if raw!=b.json_bytes(event):
            raise b.BatchError("WP5_PAIRED_V2_JOURNAL_CANONICAL")
        events.append(event)
    paired_replay(contract,contract_sha,events,domain=domain)
    evidence_dirs=set()
    from . import av_speech as m
    from . import wp5_release_acceptance as release
    prior=[]
    for event in events:
        action,slot=event["action"],event["slot"]
        payload=event["payload"]
        if action in ("CAPTURE","REVIEW"):
            name=f'{event["sequence"]:03d}-evidence'
            evidence_dirs.add(name)
            base=PAIRED_V2/name
            expected=({"response.json","review.json","transport.json","capture.json"}
                      if action=="CAPTURE" else {"review.json","quality.json"})
            path=b.safe_path(root,base)
            m.require(path.is_dir() and {x.name for x in path.iterdir()}==expected,
                      "JOURNAL_EVIDENCE_SET")
            raw={k:b.read_bytes(b.safe_path(root,base/k),limit=64*1024**2)
                 for k in expected}
            review=m.strict_json(raw["review.json"])
            before=paired_replay(contract,contract_sha,prior,domain=domain)
            if action=="CAPTURE":
                transport=m.strict_json(raw["transport.json"])
                capture=release.paired_capture_evidence(contract,contract_sha,slot,
                         raw["response.json"],review,payload["intent_sha256"],transport)
                m.require(raw["capture.json"]==b.json_bytes(capture) and
                          capture["response_sha256"]==payload["response_sha256"] and
                          capture["receipt_sha256"]==payload["receipt_sha256"] and
                          capture["session_sha256"]==payload["session_sha256"] and
                          capture["transport_sha256"]==next(
                            e["payload"]["transport_sha256"] for e in prior
                            if e["slot"]==slot and e["action"]=="STAGE"),
                          "JOURNAL_CAPTURE_CHANGED")
            else:
                quality=b.parse_json(raw["quality.json"])
                flag="a_supplied_checks_pass" if slot=="A" else "b_supplied_checks_pass"
                # Review and quality evidence belong to the captured response.
                capture_event=next(e for e in prior if e["slot"]==slot and e["action"]=="CAPTURE")
                capdir=PAIRED_V2/f'{capture_event["sequence"]:03d}-evidence'
                m.require(raw["review.json"]==b.read_bytes(b.safe_path(root,capdir/"review.json"),
                                                            limit=m.LIMIT) and
                          m.digest(review)==payload["review_sha256"] and
                          m.digest(quality)==payload["quality_sha256"] and
                          type(quality.get(flag)) is bool and
                          payload["passed"]==quality[flag] and
                          review["response_sha256"]==before["refs"][slot]["response"],
                          "JOURNAL_REVIEW_CHANGED")
        prior.append(event)
    if all_names!=set(files)|evidence_dirs:
        raise b.BatchError("WP5_PAIRED_V2_JOURNAL_ORPHAN_EVIDENCE")
    return events


def _paired_append_synthetic(root, contract, contract_sha, slot, action, payload, *, evidence=None):
    # Only the disposable rehearsal calls this helper. Not a production
    # approval/dispatch entrypoint. Never replay an existing sequence.
    with c.controller_lock(root) as root:
        if policy_file(root).exists():
            raise b.BatchError("WP5_PAIRED_V2_SYNTHETIC_PRODUCTION_ROOT")
        events=paired_read_journal(root,contract,contract_sha,domain="SYNTHETIC")
        event=paired_event(contract,contract_sha,events,slot,action,payload,domain="SYNTHETIC")
        rel=PAIRED_V2/f"{event['sequence']:03d}.json"
        if action in ("CAPTURE","REVIEW"):
            expected=({"response.json","review.json","transport.json","capture.json"}
                      if action=="CAPTURE" else {"review.json","quality.json"})
            if not isinstance(evidence,dict) or set(evidence)!=expected:
                raise b.BatchError("WP5_PAIRED_V2_JOURNAL_EVIDENCE_REQUIRED")
            evidence_dir=PAIRED_V2/f"{event['sequence']:03d}-evidence"
            for name,raw in sorted(evidence.items()):
                b.write_once(root,evidence_dir/name,raw)
        elif evidence is not None:
            raise b.BatchError("WP5_PAIRED_V2_JOURNAL_UNEXPECTED_EVIDENCE")
        b.write_once(root,rel,b.json_bytes(event))
        after=paired_read_journal(root,contract,contract_sha,domain="SYNTHETIC")
        if after!=events+[event]:
            raise b.BatchError("WP5_PAIRED_V2_JOURNAL_CHANGED")
        return paired_replay(contract,contract_sha,after,domain="SYNTHETIC")


PAIRED_PRODUCTION_SCHEMA = "wp5_paired_production_record_v2"


def paired_production_reduce(contract, contract_sha, readiness, gold, index, records):
    """Production-format structural validation only. Never an authority source.

    Unlike rehearsal events, each immutable record includes its bound
    evidence. Raw capture is independent of parsing and quality review.
    A trusted client boundary must still be established before any write.
    """
    from . import av_speech as m, wp5_authorization as auth, wp5_tui_launch as tui
    m.validate(contract,contract_sha)
    m.require(m.digest(gold)==contract["gold_sha256"] and
              m.digest(index)==contract["frame_index_sha256"],"EVALUATION_INPUT_CHANGED")
    m.require(isinstance(readiness,dict) and readiness.get("contract_sha256")==contract_sha and
              readiness.get("history_sha256")==contract["history_sha256"] and
              m.sha(readiness.get("runtime_path_sha256")),"PRODUCTION_READINESS_BINDING")
    # Validate the actual frozen config preimage, not arbitrary hash-shaped
    # stage evidence. This proves consistency, not provenance or authority.
    config=readiness.get("transport_config")
    m.require(isinstance(config,dict) and m.digest(config)==contract["config_sha256"],
              "PRODUCTION_CONFIG_BINDING")
    tui.paired_candidate(contract,contract_sha,config,"A")
    m.require(isinstance(records,list) and len(records)<=16,"PRODUCTION_RECORD_LIMIT")
    states={"A":"NEW","B":"NEW"}; links={"A":{},"B":{}}
    previous=contract_sha;consumed=0; sessions=set();receipts=set()
    ready_sha=m.digest(readiness)
    for seq,rec in enumerate(records,1):
        m.fields(rec,("schema","sequence","previous_sha256","contract_sha256",
                      "readiness_sha256","slot","action","evidence"),"PRODUCTION_RECORD_FIELDS")
        slot,action,e=rec["slot"],rec["action"],rec["evidence"]
        m.require(rec["schema"]==PAIRED_PRODUCTION_SCHEMA and type(rec["sequence"]) is int and
                  rec["sequence"]==seq and rec["previous_sha256"]==previous and
                  rec["contract_sha256"]==contract_sha and rec["readiness_sha256"]==ready_sha and
                  slot in states and action in PAIRED_ACTIONS,"PRODUCTION_RECORD_CHAIN")
        m.require((slot=="A" and states["B"]=="NEW") or
                  (slot=="B" and states["A"]=="REVIEW_PASS"),"PRODUCTION_SLOT_ORDER")
        prior=states[slot]; ref=links[slot]
        def shape(*names):m.fields(e,names,"PRODUCTION_EVIDENCE_FIELDS")
        def hashes(*names):m.require(all(m.sha(e.get(k)) for k in names),"PRODUCTION_EVIDENCE_HASH")
        def bound(key,old):m.require(e.get(key)==ref.get(old) and m.sha(e.get(key)),"PRODUCTION_EVENT_BINDING")
        if action=="APPROVE":
            shape("proposal","consent","activation")
            m.require(prior=="NEW","PRODUCTION_APPROVAL_ORDER")
            activation=tui.paired_activation_binding(contract,contract_sha,readiness,e["activation"])
            activation_sha=activation["activation_sha256"]
            m.require(slot=="A" or activation_sha==links["A"]["activation"],
                      "PRODUCTION_ACTIVATION_CHANGED")
            proposal=auth.paired_production_proposal(contract,contract_sha,ready_sha,previous,slot,
                        None if slot=="A" else links["A"]["REVIEW"],activation_sha)
            ref["activation"]=activation_sha
            m.require(e["proposal"]==proposal,"PRODUCTION_PROPOSAL_CHANGED")
            auth.validate_paired_production_consent(proposal,e["consent"])
            new="APPROVED"
        elif action=="RESERVE":
            shape("approval_sha256","attempt_sha256");bound("approval_sha256","APPROVE");hashes("attempt_sha256")
            m.require(prior=="APPROVED" and consumed<2 and
                      e["attempt_sha256"]!=links["A"].get("attempt") and
                      e["attempt_sha256"]!=links["B"].get("attempt"),"PRODUCTION_RESERVATION_ORDER")
            consumed+=1;ref["attempt"]=e["attempt_sha256"];new="RESERVED"
        elif action=="STAGE":
            shape("reservation_sha256","observation","stage_evidence");bound("reservation_sha256","RESERVE")
            observation=e["observation"]
            tui.validate_paired_stage(contract,contract_sha,slot,observation)
            m.require(all(observation[k]==config[k] for k in
                          ("containment_evidence_sha256","billing_evidence_sha256")),
                      "PRODUCTION_STAGE_CONFIG_MISMATCH")
            session=observation["session_sha256"]
            m.require(prior=="RESERVED" and session not in sessions,"PRODUCTION_STAGE_ORDER")
            tui.paired_stage_binding(contract,contract_sha,slot,observation,e["stage_evidence"],
                                     ref["RESERVE"],ref["attempt"])
            sessions.add(session);ref["session"]=session;ref["observation"]=observation;new="STAGED"
        elif action=="INTENT":
            shape("stage_sha256","attempt_sha256","session_sha256","stage_evidence_sha256",
                  "manual_confirmation");bound("stage_sha256","STAGE")
            m.require(prior=="STAGED" and e==auth.paired_manual_intent(
                      contract,contract_sha,slot,ref["STAGE"],ref["observation"],ref["attempt"],
                      e["manual_confirmation"]),"PRODUCTION_INTENT_ORDER")
            new="INTENT_RECORDED"
        elif action=="CAPTURE":
            shape("intent_sha256","session_sha256","capture_source","response_hex","response_sha256",
                  "trace_hex","trace_sha256","alias_hex","alias_sha256")
            bound("intent_sha256","INTENT");bound("session_sha256","session")
            hashes("response_sha256","trace_sha256","alias_sha256")
            m.require(prior=="INTENT_RECORDED" and
                      all(isinstance(e[k],str) and len(e[k])>0 for k in
                          ("response_hex","trace_hex","alias_hex")) and
                      len(e["response_hex"])<=2*m.LIMIT and
                      len(e["trace_hex"])+len(e["alias_hex"])<=2*b.MAX_LOG,
                      "PRODUCTION_CAPTURE_ORDER")
            try:
                trace=bytes.fromhex(e["trace_hex"]);alias=bytes.fromhex(e["alias_hex"])
            except ValueError:raise b.BatchError("WP5_PAIRED_CAPTURE_ENCODING") from None
            m.require(trace.hex()==e["trace_hex"] and alias.hex()==e["alias_hex"] and
                      b.digest(trace)==e["trace_sha256"] and b.digest(alias)==e["alias_sha256"],
                      "PRODUCTION_CAPTURE_BYTES")
            expected=tui.paired_capture_payload(contract,contract_sha,slot,ref["observation"],
                                               ref["INTENT"],trace,alias)
            m.require(e==expected,"PRODUCTION_CAPTURE_BYTES")
            ref["raw"]=bytes.fromhex(expected["response_hex"])
            ref["response"]=e["response_sha256"];ref["capture_source"]=e["capture_source"]
            ref["trace_sha256"]=e["trace_sha256"];ref["alias_sha256"]=e["alias_sha256"]
            new="CAPTURED"
        elif action=="SETTLE":
            shape("capture_sha256","session_sha256","closure_evidence_sha256","closure_evidence","inactive_confirmed")
            bound("capture_sha256","CAPTURE");bound("session_sha256","session")
            hashes("closure_evidence_sha256")
            m.require(prior=="CAPTURED" and e["inactive_confirmed"] is True,"PRODUCTION_SETTLEMENT_ORDER")
            tui.paired_evidence_bytes("CLOSURE",e["closure_evidence"],
                     {"contract_sha256":contract_sha,"slot":slot,"attempt_sha256":ref["attempt"],
                      "session_sha256":ref["session"],"intent_sha256":ref["INTENT"],
                      "capture_sha256":ref["CAPTURE"],"inactive_confirmed":True})
            m.require(m.digest(e["closure_evidence"])==e["closure_evidence_sha256"],
                      "PRODUCTION_CLOSURE_PREIMAGE")
            # The project receipt is derived, never a caller-chosen identity.
            receipt=m.digest({"schema":"wp5_paired_project_receipt_v2",
                     "contract_sha256":contract_sha,"slot":slot,"attempt_sha256":ref["attempt"],
                     "intent_sha256":ref["INTENT"],"capture_sha256":ref["CAPTURE"],
                     "session_sha256":ref["session"],"response_sha256":ref["response"],
                     "capture_source":ref["capture_source"],"trace_sha256":ref["trace_sha256"],
                     "alias_sha256":ref["alias_sha256"],
                     "closure_evidence_sha256":e["closure_evidence_sha256"]})
            m.require(receipt not in receipts,"PRODUCTION_RECEIPT_REUSE")
            receipts.add(receipt);ref["receipt"]=receipt;new="SETTLED"
        elif action=="REVIEW":
            shape("settlement_sha256","review","operator_review","review_evidence");bound("settlement_sha256","SETTLE")
            m.require(prior=="SETTLED","PRODUCTION_REVIEW_ORDER")
            review=e["review"]
            m.review_binding(contract_sha,slot,ref["raw"],review)
            m.require(review["session_sha256"]==ref["session"] and
                      review["receipt_sha256"]==ref["receipt"] and
                      review["attachment_sha256"]==contract["source_sha256"] and
                      review["operator_review_sha256"]==m.digest(e["operator_review"]),
                      "PRODUCTION_REVIEW_BINDING")
            tui.paired_evidence_bytes("REVIEW",e["review_evidence"],
                     {"contract_sha256":contract_sha,"slot":slot,"settlement_sha256":ref["SETTLE"],
                      "receipt_sha256":ref["receipt"],"response_sha256":ref["response"],
                      "capture_source":ref["capture_source"],"trace_sha256":ref["trace_sha256"],
                      "alias_sha256":ref["alias_sha256"],
                      "review_sha256":m.digest(review),"operator_review_sha256":m.digest(e["operator_review"])})
            try:
                if slot=="A":
                    quality=m.evaluate_supplied(contract,contract_sha,gold,index,ref["raw"],review)
                else:
                    ar=links["A"]
                    quality=m.evaluate_supplied(contract,contract_sha,gold,index,ar["raw"],ar["review"],
                                               raw_b=ref["raw"],review_b=review)
                passed=quality["a_supplied_checks_pass" if slot=="A" else "b_supplied_checks_pass"]
            except b.BatchError:
                # Preserve invalid/partial output and settled accounting.
                quality={"status":"INVALID_OR_UNSCORABLE_RESPONSE","release":"HOLD"}
                passed=False
            ref["review"]=review;ref["operator_review"]=e["operator_review"]
            ref["quality"]=quality;new="REVIEW_PASS" if passed else "REVIEW_FAIL"
        else:
            shape("last_event_sha256","failure_review_sha256","failure_evidence","inactive_confirmed")
            hashes("failure_review_sha256")
            m.require(prior in ("APPROVED","RESERVED","STAGED","INTENT_RECORDED","CAPTURED","SETTLED") and
                      e["last_event_sha256"]==previous and e["inactive_confirmed"] is True,
                      "PRODUCTION_FAILURE_ORDER")
            tui.paired_evidence_bytes("FAILURE",e["failure_evidence"],
                     {"contract_sha256":contract_sha,"slot":slot,"last_event_sha256":previous,
                      "phase":prior,"attempt_sha256":ref.get("attempt"),
                      "session_sha256":ref.get("session"),"inactive_confirmed":True})
            m.require(m.digest(e["failure_evidence"])==e["failure_review_sha256"],
                      "PRODUCTION_FAILURE_PREIMAGE")
            new="STOPPED_NO_REPLAY"
        previous=m.digest(rec);ref[action]=previous;states[slot]=new
    # Reopening a production-format chain never implies permission to resume.
    active=next((slot for slot in ("B","A") if states[slot]!="NEW"),None)
    phase=states[active] if active else "NEW"
    if phase in ("APPROVED","RESERVED","STAGED","INTENT_RECORDED","CAPTURED","SETTLED"):
        disposition="STOP_REQUIRE_INACTIVE_AND_INDEPENDENT_REVIEW"
    elif phase in ("REVIEW_FAIL","STOPPED_NO_REPLAY"):
        disposition="TERMINAL_NO_REPLAY"
    elif phase=="REVIEW_PASS":
        disposition="REVIEW_COMPLETE_NO_AUTOMATIC_NEXT_SLOT"
    else:
        disposition="NO_ATTEMPT"
    return {"states":states,"links":links,"tip_sha256":previous,"consumed_slots":consumed,
            "active_slot":active,"recovery_phase":phase,"recovery_disposition":disposition,
            "refund_authorized":False,"replay_authorized":False,
            "event_count":len(records),"actual_settlement_verified":False,
            "authorized_submissions":0,"live_execution_authorized":False,
            "provider_usage":"UNKNOWN","release":"HOLD"}


def paired_production_records(root,contract,contract_sha,readiness,gold,index):
    """Read canonical production-format records; no trust promotion."""
    from . import av_speech as m
    folder=b.safe_path(root,PAIRED_V2)
    if not folder.exists():return []
    m.require(folder.is_dir(),"PRODUCTION_JOURNAL_INVALID")
    files=sorted(x.name for x in folder.iterdir())
    m.require(0<len(files)<=16 and files==[f"prod-{i:03d}.json" for i in range(1,len(files)+1)],
              "PRODUCTION_JOURNAL_PARTIAL_OR_FOREIGN")
    records=[]
    for name in files:
        raw=b.read_bytes(b.safe_path(root,PAIRED_V2/name),limit=64*1024**2)
        rec=b.parse_json(raw)
        m.require(raw==b.json_bytes(rec),"PRODUCTION_RECORD_CANONICAL")
        records.append(rec)
    paired_production_reduce(contract,contract_sha,readiness,gold,index,records)
    return records


def paired_production_transition(contract,contract_sha,readiness,gold,index,records,
                                 slot,action,evidence,expected_tip):
    """Pure next-record validation. No lock, disk write, launch or authority."""
    from . import av_speech as m
    before=paired_production_reduce(contract,contract_sha,readiness,gold,index,records)
    m.require(expected_tip==before["tip_sha256"],"PRODUCTION_STALE_TIP")
    rec={"schema":PAIRED_PRODUCTION_SCHEMA,"sequence":len(records)+1,
         "previous_sha256":expected_tip,"contract_sha256":contract_sha,
         "readiness_sha256":m.digest(readiness),"slot":slot,"action":action,"evidence":evidence}
    after=paired_production_reduce(contract,contract_sha,readiness,gold,index,records+[rec])
    return rec,after


def paired_production_append(root,av_root,source_root,job_id,contract_sha,
                             slot,action,evidence,expected_tip):
    """Dormant writer: no launch, callback, auto-submit or caller bypass.

    The existing hard client-boundary gate rejects before lock or mutation.
    The future enabled implementation must verify trusted evidence there.
    """
    from . import wp5_tui_launch as tui, wp5_release_acceptance as release, av_speech as m
    tui.require_paired_live_transport()
    with c.controller_lock(root) as root:
        contract,readiness,gold,index=release.paired_production_context_locked(
            root,av_root,source_root,job_id,contract_sha)
        records=paired_production_records(root,contract,contract_sha,readiness,gold,index)
        rec,after=paired_production_transition(contract,contract_sha,readiness,gold,index,records,
                                               slot,action,evidence,expected_tip)
        # One immutable canonical record includes all event evidence.
        b.write_once(root,PAIRED_V2/f"prod-{rec['sequence']:03d}.json",b.json_bytes(rec))
        m.require(paired_production_records(root,contract,contract_sha,readiness,gold,index)==records+[rec],
                  "PRODUCTION_JOURNAL_CHANGED")
        return {k:v for k,v in after.items() if k!="links"}


def summary(p, sha, inv):
    return {"policy_sha256": sha, "bindings_sha256": p["bindings_sha256"], "max_total_calls": p["total_calls"],
            "consumed_or_reserved": inv["used"], "remaining_calls": 0 if inv["closed"] else p["total_calls"] - inv["used"],
            "approval_closed": inv["closed"], "revoked_unused_calls": p["total_calls"] - inv["used"] if inv["closed"] else 0,
            "per_model": {m: {"cap": n, "consumed_or_reserved": inv["consumed"][m]}
                          for m, n in p["model_caps"].items()},
            "generation_count": len(inv["history"]),
            "cumulative_consumed_or_reserved": sum(x["consumed_or_reserved"] for x in inv["history"]),
            "generations": inv["history"],
            "blocked_attempts": len(inv["blocked"]), "global_rate_paused": bool(inv["paused"]),
            "states": inv["states"], "provider_usage_verified": False,
            "retry_slots_authorized": 0, "model_requests": 0}


def configure(root, plans, total, models, paired, pilot, allow_full_primary=False):
    root = b.safe_root(root)
    p = policy_payload(plans, total, models, paired, pilot, allow_full_primary)
    with c.controller_lock(root):
        if b.safe_path(root, c.BASE / "policy.json").exists() or c.db_path(root).exists():
            raise b.BatchError("WP4_REHEARSAL_LEDGER_NOT_PRODUCTION_AUTHORITY")
        path = policy_file(root)
        seal = b.safe_path(root, BASE / "policy-seal.json")
        if path.exists() or seal.exists():
            old, existing = load_policy(root)
            if {**old, "bindings_sha256": None} != p:
                raise b.BatchError("WP4_PRODUCTION_POLICY_CHANGED")
            return summary(old, existing, inventory(root, old, existing))
        if b.safe_path(root, BASE).exists():
            raise b.BatchError("WP4_PRODUCTION_EXISTING_LEDGER_NO_RESET")
        b.validate_live_proofs(root, paired, pilot)
        p["bindings_sha256"] = binding_digest(rows_for(root, p), p)
        raw = b.json_bytes(p)
        sha = b.digest(raw)
        inv = inventory(root, p, sha)
        if inv["used"] or inv["blocked"] or inv["paused"]:
            raise b.BatchError("WP4_PRODUCTION_FRESH_LEDGER_REQUIRED")
        # Immutable policy first; an interrupted seal write fails closed.
        b.write_once(root, BASE / "policy.json", raw)
        b.write_once(root, BASE / "policy-seal.json", b.json_bytes({"policy_sha256": sha}))
        return summary(p, sha, inv)


def prepare(root, source_root, manifest, profile, model, total, models,
            paired, pilot, allow_full_primary=False):
    """One offline command: validate proofs, plan, stage, freeze exact scope.

    No GUI, provider CLI or model request. A fresh production policy is
    required; do not silently replace an existing authorization.
    """
    root = b.safe_root(root)
    c.policy(total, models)
    if model not in models:
        raise b.BatchError("WP4_PRODUCTION_MODEL_NOT_AUTHORIZED")
    if b.safe_path(root, BASE).exists():
        raise b.BatchError("WP4_PRODUCTION_ALREADY_CONFIGURED_USE_STATUS")
    b.validate_live_proofs(root, paired, pilot)
    plan = w.plan_run(root, source_root, manifest, profile, model, w.MAX_CHUNKS)
    pid = plan["plan_id"]
    staged = w.stage(root, pid, source_root, manifest)
    configured = configure(root, [pid], total, models, paired, pilot, allow_full_primary)
    return {"status": "PREPARED_NOT_AUTHORIZED_FOR_LIVE", "plan_id": pid,
            "generated_clips": staged["generated_clips"], "reused_clips": staged["reused_bound_clips"],
            "planned_chunks": plan["plan"]["primary_call_slots"], "policy": configured,
            "model_requests": 0, "live_execution_authorized": False}


def inspect(root):
    with c.controller_lock(root) as root:
        p, sha = load_policy(root)
        return summary(p, sha, inventory(root, p, sha))


def reuse_record(target, source, settlement):
    if (target["batch_id"] == source["batch_id"] or target["source_key"] != source["source_key"]
            or target["media_key"] != source["media_key"] or target["model"] != source["model"]
            or target["batch_plan"]["media_sha256"] != source["batch_plan"]["media_sha256"]):
        raise b.BatchError("WP5_REUSE_IDENTITY_MISMATCH")
    return {"schema": "wp5_exact_capture_reuse_v1",
            "target_plan_id": target["plan_id"], "target_index": target["index"],
            "target_batch_id": target["batch_id"], "source_batch_id": source["batch_id"],
            "source_key": target["source_key"], "media_key": target["media_key"],
            "source_settlement_sha256": b.digest(b.json_bytes(settlement)),
            "response_sha256": settlement["response_sha256"]}


def reuse_completed(root, pid):
    """Link exactly identical settled captures before approving a new plan.

    Original response and receipt remain untouched. Reuse cannot create a
    claim or reserve an attempt; failed/partial responses are never reused.
    """
    w.base_for(pid)
    with c.controller_lock(root) as root:
        policy, sha = load_policy(root)
        inv = inventory(root, policy, sha)
        if inv["blocked"] or inv["paused"]:
            raise b.BatchError("WP5_REUSE_UNRESOLVED_ATTEMPT")
        if any(pid in p["plans"] for p, _, _ in generation_chain(root)):
            raise b.BatchError("WP5_REUSE_BEFORE_APPROVAL_REQUIRED")
        targets = [r for r in inv["rows"] if r["plan_id"] == pid]
        _, _, plan = w.load(root, pid)
        if len(targets) != plan["primary_call_slots"]:
            raise b.BatchError("WP4_PRODUCTION_ALL_CHUNKS_REQUIRED")
        reused = {r["batch_id"] for r in inv["reused"]}
        links = []
        for target in targets:
            if target["batch_id"] in reused:
                continue
            matches = [(source, settlement) for source, settlement in inv["captured"].values()
                       if source["source_key"] == target["source_key"]
                       and source["media_key"] == target["media_key"]]
            if len(matches) > 1:
                raise b.BatchError("WP5_REUSE_AMBIGUOUS")
            if not matches:
                continue
            source, settlement = matches[0]
            rep = row_report(root, source)
            if rep.get("model_reported_status") != "COMPLETE":
                continue
            links.append((target, reuse_record(target, source, settlement)))
        for target, link in links:
            b.write_once(root, file_for(target, "reuses"), b.json_bytes(link))
        final = inventory(root, policy, sha)
        count = sum(r["plan_id"] == pid for r in final["reused"])
        return {"status": "EXACT_CAPTURE_REUSE_CHECKED", "plan_id": pid,
                "new_reused_chunks": len(links), "reused_chunks": count,
                "remaining_unstarted_chunks": len(targets)-count, "model_requests": 0,
                "live_execution_authorized": False}


def close_approval(root, expected_sha, *, actor, reason, confirmed=False):
    """Permanently retire unused scope without creating attempts or refunding usage."""
    if confirmed is not True:
        raise b.BatchError("WP5_CLOSURE_CONFIRMATION_REQUIRED")
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_sha):
        raise b.BatchError("WP4_PRODUCTION_POLICY_SHA_REQUIRED")
    proof = c.review_digest(actor, reason)
    with c.controller_lock(root) as root:
        p, sha = load_policy(root, expected_sha)
        inv = inventory(root, p, sha)
        if inv["blocked"] or inv["paused"]:
            raise b.BatchError("WP5_CLOSURE_UNRESOLVED_ATTEMPT")
        if inv["closed"]:
            raise b.BatchError("WP5_APPROVAL_ALREADY_CLOSED")
        record = {"schema": "wp5_approval_closure_v1", "policy_sha256": sha,
                  "plans": p["plans"], "unstarted_bindings_sha256": binding_digest(inv["pending"], p),
                  "review_sha256": proof}
        b.write_once(root, CLOSURES / (sha + ".json"), b.json_bytes(record))
        b.write_once(root, CLOSURE_SEALS / (sha + ".json"),
                     b.json_bytes({"closure_sha256": b.digest(b.json_bytes(record))}))
        return summary(p, sha, inventory(root, p, sha))


def select(root, p, sha, pid, count):
    if pid not in p["plans"] or type(count) is not int or not 1 <= count <= w.MAX_CHUNKS:
        raise b.BatchError("WP4_PRODUCTION_RUN_SCOPE_INVALID")
    inv = inventory(root, p, sha)
    if inv["blocked"] or inv["paused"]:
        raise b.BatchError("WP4_PRODUCTION_RECOVERY_REQUIRED")
    if inv["closed"]:
        raise b.BatchError("WP5_APPROVAL_CLOSED")
    candidates = [r for r in inv["pending"] if r["plan_id"] == pid][:count]
    used = inv["used"]
    model_used = dict(inv["consumed"])
    sources, media = set(inv["sources"]), set(inv["media"])
    for row in candidates:
        used += 1
        model_used[row["model"]] += 1
        if used > p["total_calls"] or model_used[row["model"]] > p["model_caps"][row["model"]]:
            raise b.BatchError("WP4_PRODUCTION_BUDGET_INSUFFICIENT")
        if row["source_key"] in sources or row["media_key"] in media:
            raise b.BatchError("WP4_PRODUCTION_DUPLICATE_INPUT")
        sources.add(row["source_key"])
        media.add(row["media_key"])
    return candidates


def verify_dispatch(root, base, plan, job, permit):
    """Check persisted reservation against exact batch, policy and runtime lock."""
    if not isinstance(permit, dict) or set(permit) != {"plan_id", "index", "policy_sha256"}:
        raise b.BatchError("WP4_PRODUCTION_PERMIT_INVALID")
    root = b.safe_root(root)
    lock = b.safe_path(root, Path("phase2-batches") / "live-controller.lock")
    if not lock.is_file():
        raise b.BatchError("WP4_PRODUCTION_LOCK_REQUIRED")
    p, sha = load_policy(root, permit["policy_sha256"])
    inv = inventory(root, p, sha)
    matches = [r for r in inv["blocked"] if r["plan_id"] == permit["plan_id"]
               and r["index"] == permit["index"] and r["base"] == base
               and r["batch_plan"] == plan and r["job"] == job]
    if len(matches) != 1 or len(inv["blocked"]) != 1 or inv["paused"]:
        raise b.BatchError("WP4_PRODUCTION_PERMIT_NOT_RESERVED")
    return True


def settle(root, row, sha):
    if b.safe_path(root, PAIRED_V2).exists():
        raise b.BatchError("WP5_PAIRED_V2_LEGACY_AUTHORITY_BLOCKED")
    res = optional(root, file_for(row, "reservations"))
    if res != reservation(row, sha):
        raise b.BatchError("WP4_PRODUCTION_RESERVATION_REQUIRED")
    rep = row_report(root, row)
    if rep["status"] != "CAPTURED":
        raise b.BatchError("WP4_PRODUCTION_CAPTURE_REQUIRED")
    policy, _ = load_policy(root, sha)
    if rep.get("capture_source") == b.FULL_PRIMARY_SOURCE and not policy["allow_full_primary"]:
        raise b.BatchError("WP5_PRODUCTION_FULL_PRIMARY_NOT_AUTHORIZED")
    record = settlement_record(root, row, rep, b.digest(b.json_bytes(res)))
    if optional(root, file_for(row, "reviews")) is not None:
        raise b.BatchError("WP4_PRODUCTION_REVIEWED_ATTEMPT_NO_SETTLEMENT")
    b.write_once(root, file_for(row, "settlements"), b.json_bytes(record))
    return record


RUN_CONTROL = BASE / "run-control"


def control_path(run_id, name):
    if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
        raise b.BatchError("WP5_RUN_ID_INVALID")
    return RUN_CONTROL / run_id / name


def read_run_start(root, run_id):
    start = optional(root, control_path(run_id, "start.json"))
    if (not isinstance(start, dict) or set(start) !=
            {"run_id", "policy_sha256", "plan_id", "requested_count", "lock_sha256"}
            or start["run_id"] != run_id
            or any(not isinstance(start[k], str) or not re.fullmatch(r"[a-f0-9]{64}", start[k])
                   for k in ("policy_sha256", "lock_sha256"))
            or type(start["requested_count"]) is not int
            or not 1 <= start["requested_count"] <= w.MAX_CHUNKS):
        raise b.BatchError("WP5_RUN_CONTROL_INVALID")
    w.base_for(start["plan_id"])
    return start


def verify_run_lock(root, start):
    lock = b.safe_path(root, Path("phase2-batches") / "live-controller.lock")
    if not lock.is_file() or b.digest(b.read_bytes(lock)) != start["lock_sha256"]:
        raise b.BatchError("WP5_RUN_LOCK_CHANGED")


def pause_request(root, run_id):
    """Cooperative stop request tied to one run, not a provider cancellation."""
    root = b.safe_root(root)
    start = read_run_start(root, run_id)
    verify_run_lock(root, start)
    if optional(root, control_path(run_id, "end.json")) is not None:
        raise b.BatchError("WP5_RUN_ALREADY_ENDED")
    request = {"run_id": run_id, "start_sha256": b.digest(b.json_bytes(start)),
               "action": "PAUSE_BEFORE_NEXT_RESERVATION"}
    b.write_once(root, control_path(run_id, "pause.json"), b.json_bytes(request))
    return {"status": "PAUSE_REQUEST_RECORDED_NOT_ACKNOWLEDGED", "run_id": run_id,
            "provider_cancellation": False, "model_requests": 0}


def emergency_request(root, run_id):
    """Stop at the next cooperative checkpoint, never terminate a process."""
    root = b.safe_root(root)
    start = read_run_start(root, run_id)
    verify_run_lock(root, start)
    if optional(root, control_path(run_id, "end.json")) is not None:
        raise b.BatchError("WP5_RUN_ALREADY_ENDED")
    request = {"run_id": run_id, "start_sha256": b.digest(b.json_bytes(start)),
               "action": "STOP_AT_NEXT_CHECKPOINT"}
    b.write_once(root, control_path(run_id, "emergency.json"), b.json_bytes(request))
    return {"status": "EMERGENCY_REQUEST_RECORDED_NOT_ACKNOWLEDGED", "run_id": run_id,
            "provider_cancellation": False, "model_requests": 0}


def check_emergency(root, start):
    verify_run_lock(root, start)
    run_id = start["run_id"]
    request = optional(root, control_path(run_id, "emergency.json"))
    if request is not None:
        if request != {"run_id": run_id, "start_sha256": b.digest(b.json_bytes(start)),
                       "action": "STOP_AT_NEXT_CHECKPOINT"}:
            raise b.BatchError("WP5_EMERGENCY_REQUEST_INVALID")
        raise b.BatchError("WP5_EMERGENCY_STOP_NO_REPLAY")


def pause_requested(root, start):
    verify_run_lock(root, start)
    run_id = start["run_id"]
    request = optional(root, control_path(run_id, "pause.json"))
    if request is None:
        return False
    if request != {"run_id": run_id, "start_sha256": b.digest(b.json_bytes(start)),
                   "action": "PAUSE_BEFORE_NEXT_RESERVATION"}:
        raise b.BatchError("WP5_PAUSE_REQUEST_INVALID")
    return True


def progress_checkpoint(root, start, row, reserved, settled, phase):
    """Informational durable boundary, linked to the real ledger record."""
    sequence = 2 * reserved - 1 if phase == "RESERVED" else 2 * settled
    kind = "reservations" if phase == "RESERVED" else "settlements"
    record = b.read_bytes(b.safe_path(root, file_for(row, kind)))
    body = {"start_sha256": b.digest(b.json_bytes(start)), "sequence": sequence,
            "phase": phase, "chunk_index": row["index"], "reserved": reserved,
            "settled": settled, "ledger_record_sha256": b.digest(record)}
    b.write_once(root, control_path(start["run_id"], f"progress/{sequence:04d}.json"),
                 b.json_bytes(body))


def run(root, pid, expected_sha, count, *, authorized=False, release_scope=None,
        experiment_acknowledged=False):
    """Live entrypoint; only call after separate explicit owner authorization."""
    if authorized is not True:
        raise b.BatchError("WP4_PRODUCTION_EXPLICIT_AUTHORIZATION_REQUIRED")
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_sha):
        raise b.BatchError("WP4_PRODUCTION_POLICY_SHA_REQUIRED")
    with c.controller_lock(root) as root:
        p, sha = load_policy(root, expected_sha)
        current_record = generation_chain(root)[-1][2]
        if current_record is not None and "release_contract_sha256" in current_record:
            if (not isinstance(release_scope, dict)
                    or release_scope.get("contract_sha256") != current_record["release_contract_sha256"]):
                raise b.BatchError("WP5_RELEASE_CONTRACT_REQUIRED")
        experimental_contract = None
        if release_scope is not None:
            if not isinstance(release_scope, dict) or set(release_scope) != {"contract", "contract_sha256", "reviews", "bundles"}:
                raise b.BatchError("WP5_RELEASE_SCOPE_INVALID")
            from . import wp5_release_acceptance as release
            release.verify_step_locked(root, release_scope["contract"], release_scope["contract_sha256"],
                                       pid, sha, count, release_scope["reviews"], release_scope["bundles"])
            if release.is_experiment(release_scope["contract"]):
                if experiment_acknowledged is not True:
                    raise b.BatchError("WP5_RELEASE_EXPERIMENT_EXPLICIT_ACK_REQUIRED")
                experimental_contract = release_scope["contract"]
        if experiment_acknowledged is not False and experimental_contract is None:
            raise b.BatchError("WP5_RELEASE_EXPERIMENT_SCOPE_REQUIRED")
        candidates = select(root, p, sha, pid, count)
        if not candidates:
            return {"status": "NO_PENDING", **summary(p, sha, inventory(root, p, sha))}
        # The generic fence remains mandatory except for the sealed experiment.
        if experimental_contract is None:
            for row in candidates:
                b.require_live_model_verification(row["model"], row["job"]["effort"])
        elif len(candidates) != 1 or candidates[0]["model"] != "gemini-4-carbon-high":
            raise b.BatchError("WP5_RELEASE_EXPERIMENT_SCOPE_REQUIRED")
        else:
            from . import wp5_observation_contract as observation
            observation.require_isolated_preparation()
        release_native_sha256 = None
        if release_scope is not None:
            from . import wp5_tui_launch as tui
            release_native_sha256 = release_scope["contract"]["native_executable_sha256"]
            tui.resolve(release_native_sha256)
        if not b.is_windows():
            raise b.BatchError("WP4_PRODUCTION_WINDOWS_REQUIRED")
        b.validate_live_proofs(root, p["paired_batch"], p["pilot_batch"])
        b.context_cli_preflight()
        pg, clipboard = b.gui_context()
        run_id = uuid.uuid4().hex
        lock = b.safe_path(root, Path("phase2-batches") / "live-controller.lock")
        start = {"run_id": run_id, "policy_sha256": sha, "plan_id": pid,
                 "requested_count": count, "lock_sha256": b.digest(b.read_bytes(lock))}
        b.write_once(root, control_path(run_id, "start.json"), b.json_bytes(start))
        print("WP5_RUN_ID=" + run_id, flush=True)
        reserved = 0
        settled = 0
        status = "STOPPED_OR_FAILED"
        try:
            for row in candidates:
                check_emergency(root, start)
                if pause_requested(root, start):
                    status = "PAUSED_AT_SETTLEMENT_BOUNDARY"
                    break
                # Recheck the whole ledger before each reservation.
                next_rows = select(root, p, sha, pid, 1)
                if not next_rows or next_rows[0] != row:
                    raise b.BatchError("WP4_PRODUCTION_NEXT_INPUT_CHANGED")
                if pause_requested(root, start):
                    status = "PAUSED_AT_SETTLEMENT_BOUNDARY"
                    break
                check_emergency(root, start)
                if experimental_contract is None:
                    b.require_live_model_verification(row["model"], row["job"]["effort"])
                else:
                    release.verify_step_locked(root, experimental_contract, release_scope["contract_sha256"],
                                               pid, sha, 1, release_scope["reviews"], release_scope["bundles"])
                    tui.resolve(release_native_sha256)
                    observation.require_isolated_preparation()
                b.write_once(root, file_for(row, "reservations"), b.json_bytes(reservation(row, sha)))
                reserved += 1
                progress_checkpoint(root, start, row, reserved, settled, "RESERVED")
                permit = {"plan_id": pid, "index": row["index"], "policy_sha256": sha}
                # A pause arriving after this reservation takes effect after
                # this attempt settles. Exceptions retain the reservation.
                launch = {"release_native_sha256": release_native_sha256} if release_native_sha256 is not None else {}
                if experimental_contract is not None:
                    launch["experimental_contract"] = experimental_contract
                b.live_job(root, row["base"], row["batch_plan"], row["job"], pg, clipboard,
                           allow_full_primary=p["allow_full_primary"], wp4_permit=permit, **launch,
                           stop_check=lambda: check_emergency(root, start))
                settle(root, row, sha)
                settled += 1
                progress_checkpoint(root, start, row, reserved, settled, "SETTLED")
                check_emergency(root, start)
            else:
                status = "CAPTURED_REQUESTED_SCOPE"
            result = {"status": status, **summary(p, sha, inventory(root, p, sha)),
                      "run_id": run_id, "model_requests": None if reserved else 0,
                      "new_reserved_attempts": reserved, "script_submitted_model_requests": 0}
            return result
        except BaseException:
            status = "STOPPED_OR_FAILED"
            raise
        finally:
            b.write_once(root, control_path(run_id, "end.json"), b.json_bytes({
                "start_sha256": b.digest(b.json_bytes(start)), "status": status,
                "reserved": reserved, "settled": settled}))


def find_reserved(root, p, sha, pid, index):
    inv = inventory(root, p, sha)
    rows = [r for r in inv["blocked"] if r["plan_id"] == pid and r["index"] == index]
    if len(rows) != 1:
        raise b.BatchError("WP4_PRODUCTION_UNRESOLVED_RESERVATION_REQUIRED")
    return rows[0]


def recover_session_snapshots(root, row, attestation):
    """Post-close, explicitly same-session recovery from original local aliases.

    Only a unique new session since the immutable baseline and two independently
    agreeing valid responses are accepted. No degraded proof is synthesized.
    """
    folder = row["base"] / row["job"]["id"]
    baseline_raw = b.read_bytes(b.safe_path(root, folder / "session-baseline.json"))
    baseline = b.parse_json(baseline_raw)
    names = baseline.get("directory_names") if isinstance(baseline, dict) else None
    if (not isinstance(baseline, dict) or baseline.get("schema") != "wp1_session_baseline_v1"
            or not isinstance(names, list) or len(names) > 10000
            or any(not isinstance(n, str) for n in names) or len(names) != len(set(names))):
        raise b.BatchError("WP5_RECOVERY_BASELINE_INVALID")
    brain = b.brain_root()
    if brain is None:
        raise b.BatchError("WP5_RECOVERY_BASELINE_UNAVAILABLE")
    session = b.session_from_baseline((brain, set(names)))
    if session is None:
        raise b.BatchError("WP5_RECOVERY_NO_NEW_SESSION")
    pair, _ = b.read_agreeing_pair(session)
    if pair is None or not matching_user_envelopes(pair[0], pair[2]):
        raise b.BatchError("WP5_RECOVERY_SESSION_PAIR_NOT_AGREEING")
    # Re-read both aliases after the operator confirms the session is closed.
    # Equality is a local consistency check, not a provider completion proof.
    again, _ = b.read_agreeing_pair(session)
    if again != pair or b.session_from_baseline((brain, set(names))) != session:
        raise b.BatchError("WP5_RECOVERY_SESSION_CHANGED")
    full, raw, alias = pair
    for name, data in (("live-session.snapshot", full), ("live-session-alias.snapshot", alias)):
        path = b.safe_path(root, folder / name)
        if path.exists() and b.read_bytes(path, b.MAX_LOG) != data:
            raise b.BatchError("WP5_RECOVERY_EXISTING_SNAPSHOT_CONFLICT")
    proof = {"schema": "wp5_post_close_session_recovery_v1",
             "review_sha256": attestation, "baseline_sha256": b.digest(baseline_raw),
             "session_sha256": b.digest(full), "alias_sha256": b.digest(alias),
             "response_sha256": b.digest(raw), "same_session_operator_attested": True,
             "provider_ingress_verified": False}
    b.write_once(root, folder / "wp5-post-close-recovery.json", b.json_bytes(proof))
    b.write_once(root, folder / "live-session.snapshot", full)
    b.write_once(root, folder / "live-session-alias.snapshot", alias)


def recover(root, pid, index, *, operator_closed=False, same_session_confirmed=False,
            actor="", reason=""):
    """Recover saved trace pair/receipt only; never launch, replay or resubmit."""
    if operator_closed is not True:
        raise b.BatchError("WP4_PRODUCTION_CLOSE_ATTESTATION_REQUIRED")
    proof = c.review_digest(actor, reason)
    with c.controller_lock(root) as root:
        p, sha = load_policy(root)
        row = find_reserved(root, p, sha, pid, index)
        rep = row_report(root, row)
        if not rep["claim_exists"]:
            raise b.BatchError("WP4_PRODUCTION_EXISTING_CLAIM_REQUIRED")
        folder = row["base"] / row["job"]["id"]
        if not all(b.safe_path(root, folder / name).exists() for name in
                   ("live-session.snapshot", "live-session-alias.snapshot")):
            if same_session_confirmed is not True:
                raise b.BatchError("WP5_RECOVERY_SAME_SESSION_ATTESTATION_REQUIRED")
            recover_session_snapshots(root, row, proof)
        full = b.read_bytes(b.safe_path(root, folder / "live-session.snapshot"), b.MAX_LOG)
        alias = b.read_bytes(b.safe_path(root, folder / "live-session-alias.snapshot"), b.MAX_LOG)
        raw = b.session_log_candidate(full, live=True)
        second = b.session_log_candidate(alias, live=True)
        primary = False
        if raw is None:
            raise b.BatchError("WP4_PRODUCTION_RECOVERY_TRACE_INVALID")
        if not matching_user_envelopes(full, alias):
            raise b.BatchError("WP4_PRODUCTION_RECOVERY_ENVELOPE_CONFLICT")
        if second is None:
            primary = p["allow_full_primary"] and b.full_primary_candidate(full, alias) == raw
            if not primary:
                raise b.BatchError("WP4_PRODUCTION_RECOVERY_TRACE_INVALID")
        elif b.compare_capture_candidate(second, raw) not in ("EXACT_TEXT_MATCH", "JSON_CONTENT_MATCH"):
            raise b.BatchError("WP4_PRODUCTION_RECOVERY_TRACE_CONFLICT")
        b.validate_response(raw)
        source = b.FULL_PRIMARY_SOURCE if primary else "SESSION_TRACE_PILOT"
        pair_proof = saved_pair_proof(root, folder, full, alias)
        evidence = optional(root, folder / "live-pilot.json")
        if evidence is None:
            evidence = {"capture_source": source,
                        "automatic_session_extraction_observed": True,
                        "completion_evidence": ("FULL_PRIMARY_MALFORMED_ALIAS_STABLE_30S" if primary
                                                else "TWO_AGREEING_DONE_TRACES_STABLE_5S"),
                        "full_primary_authorized": bool(primary), "independent_alias_agreement": not primary,
                        "alias_sha256": b.digest(alias), "session_sha256": b.digest(full),
                        "provider_terminal_event_verified": False, "provider_ingress_verified": False,
                        "script_submitted_model_requests": 0,
                        "window_close_status": "OPERATOR_CONFIRMED_CLOSED"}
            # Snapshots alone do not prove prior 30-second stabilization.
            # Never reconstruct degraded evidence when the original receipt is absent.
            if primary and pair_proof is None:
                raise b.BatchError("WP4_PRODUCTION_DEGRADED_RECOVERY_REQUIRES_ORIGINAL_EVIDENCE")
            if pair_proof is not None:
                source = pair_proof["capture_source"]
                evidence["trace_pair_evidence_sha256"] = b.digest(b.json_bytes(pair_proof))
            else:
                evidence["completion_evidence"] = "POST_CLOSE_TWO_AGREEING_DONE_TRACES"
                source = "SESSION_TRACE_RECOVERY"
            evidence["capture_source"] = source
            if rep["status"] == "CAPTURED":
                existing_raw = b.read_bytes(b.safe_path(root, folder / "response.txt"))
                if (rep["capture_source"] not in ("SESSION_TRACE_PILOT", "SESSION_TRACE_RECOVERY", b.FULL_PRIMARY_SOURCE)
                        or (pair_proof is not None and rep["capture_source"] != pair_proof["capture_source"])
                        or (primary and rep["capture_source"] != b.FULL_PRIMARY_SOURCE)
                        or b.compare_capture_candidate(raw, existing_raw) not in
                        ("EXACT_TEXT_MATCH", "JSON_CONTENT_MATCH")):
                    raise b.BatchError("WP4_PRODUCTION_EXISTING_CAPTURE_CONFLICT")
                source = rep["capture_source"]
                evidence["capture_source"] = source
            intent = b.safe_path(root, manual_intent_path(row))
            if intent.exists():
                evidence["manual_submission_intent_sha256"] = b.digest(b.read_bytes(intent))
                evidence["submission_mode"] = "MANUAL"
                validate_manual_intent(root, row, evidence)
            b.write_once(root, folder / "live-pilot.json", b.json_bytes(evidence))
        else:
            source = evidence["capture_source"]
            if (evidence["session_sha256"] != b.digest(full) or evidence["alias_sha256"] != b.digest(alias)
                    or evidence["window_close_status"] not in CLOSED):
                raise b.BatchError("WP4_PRODUCTION_RECOVERY_EVIDENCE_INVALID")
        b.write_once(root, folder / "wp4-recovery-attestation.json", b.json_bytes({
            "review_sha256": proof, "session_sha256": b.digest(full), "alias_sha256": b.digest(alias)}))
        if rep["status"] == "BLOCKED_UNSETTLED_CLAIM":
            if b.capture(root, row["base"], row["job"], raw, None, source=source) != "CAPTURED":
                raise b.BatchError("WP4_PRODUCTION_RECOVERY_CAPTURE_INVALID")
        settle(root, row, sha)
        return summary(p, sha, inventory(root, p, sha))


def review(root, pid, index, *, actor, reason, confirmed_inactive=False, rate_after=None,
           stopped_release=None):
    """Permanently consume a failed slot; never retry. Rate pause is explicit."""
    if confirmed_inactive is not True:
        raise b.BatchError("WP4_PRODUCTION_INACTIVE_CONFIRMATION_REQUIRED")
    proof = c.review_digest(actor, reason)
    if rate_after is not None and (type(rate_after) is not int or not 0 <= rate_after <= 86400):
        raise b.BatchError("WP4_PRODUCTION_RATE_DELAY_INVALID")
    with c.controller_lock(root) as root:
        p, sha = load_policy(root)
        row = find_reserved(root, p, sha, pid, index)
        rep = row_report(root, row)
        if rep["status"] == "CAPTURED":
            raise b.BatchError("WP4_PRODUCTION_RECOVER_CAPTURE_FIRST")
        folder = row["base"] / row["job"]["id"]
        full_path = b.safe_path(root, folder / "live-session.snapshot")
        alias_path = b.safe_path(root, folder / "live-session-alias.snapshot")
        if full_path.exists() and alias_path.exists():
            full = b.read_bytes(full_path, b.MAX_LOG)
            alias = b.read_bytes(alias_path, b.MAX_LOG)
            first, second = (b.session_log_candidate(raw, live=True) for raw in (full, alias))
            if (first is not None and second is not None
                    and b.compare_capture_candidate(second, first) in ("EXACT_TEXT_MATCH", "JSON_CONTENT_MATCH")
                    and matching_user_envelopes(full, alias)):
                raise b.BatchError("WP4_PRODUCTION_REVIEW_TRACE_RECOVERY_FIRST")
            if (p["allow_full_primary"] and first is not None
                    and b.full_primary_candidate(full, alias) == first
                    and (optional(root, folder / "live-pilot.json") is not None
                         or saved_pair_proof(root, folder, full, alias) is not None)):
                raise b.BatchError("WP4_PRODUCTION_REVIEW_TRACE_RECOVERY_FIRST")
        current = generation_chain(root)[-1][2]
        if (current and current.get("release_experimental_one_shot") is True
                and not b.safe_path(root, manual_intent_path(row)).exists()):
            obs = optional(root, folder / "wp5-release-tui-observation.json")
            if (isinstance(obs, dict) and obs.get("status") == "TUI_STAGED_UNKNOWN_OR_MISMATCH"
                    and stopped_release is None):
                raise b.BatchError("WP5_STOPPED_RELEASE_BOUND_REVIEW_REQUIRED")
        if stopped_release is not None:
            from . import wp5_stopped_attempt as stopped
            proof = stopped.review_binding_locked(root, row, stopped_release, proof)
        res_sha = b.digest(b.json_bytes(reservation(row, sha)))
        if rate_after is not None:
            b.write_once(root, file_for(row, "rate-pauses"), b.json_bytes({
                "reservation_sha256": res_sha, "not_before_epoch": int(time.time()) + rate_after,
                "review_sha256": proof}))
        b.write_once(root, file_for(row, "reviews"), b.json_bytes({
            "reservation_sha256": res_sha, "review_sha256": proof, "archive_status": rep["status"]}))
        return summary(p, sha, inventory(root, p, sha))


def resume_rate(root, *, actor, reason):
    proof = c.review_digest(actor, reason)
    with c.controller_lock(root) as root:
        p, sha = load_policy(root)
        inv = inventory(root, p, sha)
        if inv["blocked"] or not inv["paused"]:
            raise b.BatchError("WP4_PRODUCTION_RATE_RESUME_BLOCKED")
        now = int(time.time())
        for row in inv["paused"]:
            pause = optional(root, file_for(row, "rate-pauses"))
            if now < pause["not_before_epoch"]:
                raise b.BatchError("WP4_PRODUCTION_RATE_COOLDOWN")
        for row in inv["paused"]:
            pause = optional(root, file_for(row, "rate-pauses"))
            b.write_once(root, file_for(row, "rate-resumes"), b.json_bytes({
                "pause_sha256": b.digest(b.json_bytes(pause)), "review_sha256": proof, "resumed_epoch": now}))
        return summary(p, sha, inventory(root, p, sha))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for op in ("prepare", "configure", "status", "run", "recover", "review", "resume-rate"):
        x = sub.add_parser(op)
        x.add_argument("--root", required=True)
        if op in ("configure", "run", "recover", "review"):
            x.add_argument("--plan", required=True, action="append" if op == "configure" else "store")
        if op == "prepare":
            x.add_argument("--source-root", required=True)
            x.add_argument("--manifest", required=True)
            x.add_argument("--profile", choices=tuple(w.PROFILES), default="efficiency")
            x.add_argument("--model", choices=w.MODELS, default=b.LENGTH_MODEL)
        if op in ("prepare", "configure"):
            x.add_argument("--max-total-calls", required=True, type=int)
            x.add_argument("--model-cap", required=True, action="append")
            x.add_argument("--paired-batch", required=True)
            x.add_argument("--pilot-batch", required=True)
            x.add_argument("--allow-full-primary", action="store_true")
        if op == "run":
            x.add_argument("--policy-sha256", required=True)
            x.add_argument("--max-new-calls", required=True, type=int)
            x.add_argument("--authorize-live", action="store_true")
        if op in ("recover", "review"):
            x.add_argument("--chunk", required=True, type=int)
        if op in ("recover", "review", "resume-rate"):
            x.add_argument("--actor", required=True)
            x.add_argument("--reason", required=True)
        if op == "recover":
            x.add_argument("--operator-closed", action="store_true")
            x.add_argument("--same-session-confirmed", action="store_true")
        if op == "review":
            x.add_argument("--confirmed-inactive", action="store_true")
            x.add_argument("--rate-after", type=int)
    a = parser.parse_args(argv)
    try:
        if a.command == "prepare":
            result = prepare(a.root, a.source_root, a.manifest, a.profile, a.model,
                             a.max_total_calls, c.model_caps(a.model_cap), a.paired_batch,
                             a.pilot_batch, a.allow_full_primary)
        elif a.command == "configure":
            result = configure(a.root, a.plan, a.max_total_calls, c.model_caps(a.model_cap),
                               a.paired_batch, a.pilot_batch, a.allow_full_primary)
        elif a.command == "status":
            result = inspect(a.root)
        elif a.command == "run":
            result = run(a.root, a.plan, a.policy_sha256, a.max_new_calls, authorized=a.authorize_live)
        elif a.command == "recover":
            result = recover(a.root, a.plan, a.chunk, operator_closed=a.operator_closed,
                             actor=a.actor, reason=a.reason,
                             same_session_confirmed=a.same_session_confirmed)
        elif a.command == "review":
            result = review(a.root, a.plan, a.chunk, actor=a.actor, reason=a.reason,
                            confirmed_inactive=a.confirmed_inactive, rate_after=a.rate_after)
        else:
            result = resume_rate(a.root, actor=a.actor, reason=a.reason)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError,
            subprocess.SubprocessError) as exc:
        print("WP4_PRODUCTION_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


# Personal-use structural rehearsal. The existing synthetic reducer is the
# only state/budget counter used here. No second persistent journal, real
# reservation, actual settlement or writer is created or exposed.
PERSONAL_RECORD_SCHEMA = "wp5_personal_manual_record_v1"
PERSONAL_PLAN_RECORD_SCHEMA = "wp5_personal_manual_record_v2"


def personal_manual_reduce(contract,contract_sha,readiness,gold,index,records):
    from . import av_speech as m, wp5_authorization as auth, wp5_tui_launch as tui
    m.validate(contract,contract_sha)
    m.require(m.digest(gold)==contract["gold_sha256"] and
              m.digest(index)==contract["frame_index_sha256"],"PERSONAL_EVALUATION_INPUT")
    # Validate even an empty rehearsal. A proposal remains a candidate.
    auth.personal_manual_proposal(contract,contract_sha,readiness)
    m.require(isinstance(records,list) and len(records)<=16,"PERSONAL_RECORD_LIMIT")
    m.require(not records or isinstance(records[0],dict),"PERSONAL_RECORD_FIELDS")
    schema=records[0].get("schema") if records else PERSONAL_RECORD_SCHEMA
    m.require(schema in (PERSONAL_RECORD_SCHEMA,PERSONAL_PLAN_RECORD_SCHEMA),"PERSONAL_RECORD_SCHEMA")
    previous=contract_sha
    projected=[]
    links={"A":{},"B":{}}
    ready_sha=m.digest(readiness)
    for seq,rec in enumerate(records,1):
        m.fields(rec,("schema","sequence","previous_sha256","contract_sha256",
                      "readiness_sha256","slot","action","evidence"),"PERSONAL_RECORD_FIELDS")
        slot,action,e=rec["slot"],rec["action"],rec["evidence"]
        m.require(rec["schema"]==schema and type(rec["sequence"]) is int and
                  rec["sequence"]==seq and rec["previous_sha256"]==previous and
                  rec["contract_sha256"]==contract_sha and rec["readiness_sha256"]==ready_sha and
                  slot in ("A","B") and action in PAIRED_ACTIONS,"PERSONAL_RECORD_CHAIN")
        state=paired_replay(contract,contract_sha,projected,domain="SYNTHETIC")
        m.require((slot=="A" and state["states"]["B"]=="NEW") or
                  (slot=="B" and state["states"]["A"]=="REVIEW_PASS"),"PERSONAL_SLOT_ORDER")
        prior=state["states"][slot]
        ref=links[slot]; synthetic=state["refs"][slot]
        def shape(*names):m.fields(e,names,"PERSONAL_EVENT_FIELDS")
        def bound(k,old):m.require(m.sha(e.get(k)) and e[k]==ref.get(old),"PERSONAL_EVENT_BINDING")
        if action=="APPROVE":
            shape("proposal","consent")
            m.require(prior=="NEW","PERSONAL_APPROVAL_ORDER")
            proposal=auth._personal_manual_proposal(contract,contract_sha,readiness,slot,previous,
                          None if slot=="A" else links["A"].get("REVIEW"))
            m.require(e["proposal"]==proposal,"PERSONAL_PROPOSAL_CHANGED")
            auth.validate_paired_production_consent(proposal,e["consent"])
            payload={"proposal_sha256":m.digest(proposal),"consent_sha256":m.digest(e["consent"]),
                     "prior_review_sha256":None if slot=="A" else state["refs"]["A"]["REVIEW"]}
        elif action=="RESERVE":
            shape("approval_sha256","attempt_sha256");bound("approval_sha256","APPROVE")
            m.require(prior=="APPROVED" and m.sha(e["attempt_sha256"]),"PERSONAL_RESERVE_ORDER")
            ref["attempt"]=e["attempt_sha256"]
            payload={"approval_sha256":synthetic["APPROVE"],"attempt_sha256":ref["attempt"]}
        elif action=="STAGE":
            shape("reservation_sha256","attempt_sha256","observation")
            bound("reservation_sha256","RESERVE");bound("attempt_sha256","attempt")
            m.require(prior=="RESERVED","PERSONAL_STAGE_ORDER")
            stage_check=(tui.personal_stage_plan if schema==PERSONAL_PLAN_RECORD_SCHEMA else tui.personal_stage)
            stage_check(contract,contract_sha,slot,e["observation"])
            ref["observation"]=e["observation"];ref["session"]=e["observation"]["session_sha256"]
            payload={"reservation_sha256":synthetic["RESERVE"],"transport_sha256":m.digest(e["observation"]),
                     "session_sha256":ref["session"]}
        elif action=="INTENT":
            shape("stage_sha256","attempt_sha256","session_sha256","manual_confirmation")
            bound("stage_sha256","STAGE");bound("attempt_sha256","attempt");bound("session_sha256","session")
            m.require(prior=="STAGED" and e["manual_confirmation"]=="SUBMIT ONE "+slot,"PERSONAL_INTENT_ORDER")
            payload={"stage_sha256":synthetic["STAGE"],"manual_only":True}
        elif action=="CAPTURE":
            shape("capture")
            cap=e["capture"]
            m.require(prior=="INTENT_RECORDED" and isinstance(cap,dict) and
                      cap.get("intent_sha256")==ref.get("INTENT"),"PERSONAL_CAPTURE_ORDER")
            if schema==PERSONAL_PLAN_RECORD_SCHEMA:
                tui.personal_capture_matches_plan(contract,contract_sha,slot,
                                                   ref["observation"],cap.get("observation"))
            else:
                m.require(cap.get("observation")==ref.get("observation"),"PERSONAL_CAPTURE_ORDER")
            raw=tui.personal_capture_bytes(contract,contract_sha,slot,cap)
            ref["capture"]=cap;ref["raw"]=raw
            ref["receipt"]=m.digest({"schema":"wp5_personal_manual_receipt_v1",
                 "contract_sha256":contract_sha,"slot":slot,"attempt_sha256":ref["attempt"],
                 "intent_sha256":ref["INTENT"],"capture_sha256":m.digest(cap)})
            payload={"intent_sha256":synthetic["INTENT"],"response_sha256":b.digest(raw),
                     "receipt_sha256":ref["receipt"],"session_sha256":ref["session"]}
        elif action=="SETTLE":
            shape("capture_sha256","receipt_sha256","inactive_confirmed")
            bound("capture_sha256","CAPTURE");bound("receipt_sha256","receipt")
            m.require(prior=="CAPTURED" and e["inactive_confirmed"] is True,"PERSONAL_SETTLEMENT_ORDER")
            payload={"capture_sha256":synthetic["CAPTURE"],"receipt_sha256":ref["receipt"]}
        elif action=="REVIEW":
            shape("settlement_sha256","review","operator_review")
            bound("settlement_sha256","SETTLE")
            m.require(prior=="SETTLED","PERSONAL_REVIEW_ORDER")
            raw,review=tui.personal_capture_review(contract,contract_sha,slot,ref["capture"],e["review"])
            m.require(review["receipt_sha256"]==ref["receipt"] and
                      review["operator_review_sha256"]==m.digest(e["operator_review"]),
                      "PERSONAL_REVIEW_RECEIPT")
            try:
                if slot=="A":
                    quality=m.evaluate_personal_supplied(contract,contract_sha,gold,index,raw,review)
                else:
                    a=links["A"]
                    quality=m.evaluate_personal_supplied(contract,contract_sha,gold,index,a["raw"],a["review"],
                                                       raw_b=raw,review_b=review)
                passed=quality["a_supplied_checks_pass" if slot=="A" else "b_supplied_checks_pass"]
            except b.BatchError:
                quality={"status":"INVALID_OR_UNSCORABLE_RESPONSE","release":"HOLD"}
                passed=False
            ref.update(review=review,operator_review=e["operator_review"],quality=quality)
            payload={"settlement_sha256":synthetic["SETTLE"],"review_sha256":m.digest(review),
                     "quality_sha256":m.digest(quality),"passed":passed}
        else:
            shape("last_event_sha256","reason","inactive_confirmed")
            m.require(e["last_event_sha256"]==previous and e["inactive_confirmed"] is True and
                      isinstance(e["reason"],str) and 0<len(e["reason"].strip())<=1024 and
                      len(e["reason"])<=1024,"PERSONAL_FAILURE_ORDER")
            payload={"last_event_sha256":state["tip_sha256"],"failure_review_sha256":m.digest(e),
                     "inactive_confirmed":True}
        # Enforce existing order, global two-slot cap, distinct attempts,
        # sessions and receipts, no replay, via the existing reducer.
        projected.append(paired_event(contract,contract_sha,projected,slot,action,payload,domain="SYNTHETIC"))
        previous=m.digest(rec);ref[action]=previous
    state=paired_replay(contract,contract_sha,projected,domain="SYNTHETIC")
    recovery=paired_recovery_disposition(contract,contract_sha,projected,domain="SYNTHETIC")
    return {"schema":("wp5_personal_manual_rehearsal_v2" if schema==PERSONAL_PLAN_RECORD_SCHEMA
                      else "wp5_personal_manual_rehearsal_v1"),"states":state["states"],
            "links":links,"tip_sha256":previous,"consumed_slots":state["consumed_slots"],
            "event_count":len(records),"recovery_disposition":recovery["disposition"],
            "structural_rehearsal_only":True,"actual_settlement_verified":False,
            "refund_authorized":False,"replay_authorized":False,"authorized_submissions":0,
            "authorized_reservations":0,"live_execution_authorized":False,
            "model_requests":0,"provider_usage":"UNKNOWN","release":"HOLD"}



def personal_manual_records(root,contract,contract_sha,readiness,gold,index):
    """Read the versioned personal records in the existing exclusive journal.

    No second journal or budget. A foreign, empty or partial directory
    blocks; reading supplied records is not proof of actual execution.
    The caller holds the existing controller lock for real-root reads.
    """
    from . import av_speech as m
    folder=b.safe_path(root,PAIRED_V2)
    if not folder.exists():
        personal_manual_reduce(contract,contract_sha,readiness,gold,index,[])
        return []
    m.require(folder.is_dir(),"PERSONAL_JOURNAL_INVALID")
    names=sorted(x.name for x in folder.iterdir())
    m.require(0<len(names)<=16 and
              names==[f"personal-{i:03d}.json" for i in range(1,len(names)+1)],
              "PERSONAL_JOURNAL_PARTIAL_OR_FOREIGN")
    records=[]
    for name in names:
        raw=b.read_bytes(b.safe_path(root,PAIRED_V2/name),limit=64*1024**2)
        rec=b.parse_json(raw)
        m.require(raw==b.json_bytes(rec),"PERSONAL_RECORD_CANONICAL")
        records.append(rec)
    personal_manual_reduce(contract,contract_sha,readiness,gold,index,records)
    return records


def personal_manual_transition(contract,contract_sha,readiness,gold,index,records,
                               slot,action,evidence,expected_tip,*,record_schema=PERSONAL_RECORD_SCHEMA):
    """Validate the exact next immutable record without writing or dispatch.

    V2 explicitly selects planned input before intent and actual capture
    after it. V1 retains its original pre-observed-envelope semantics.
    """
    from . import av_speech as m
    before=personal_manual_reduce(contract,contract_sha,readiness,gold,index,records)
    m.require(expected_tip==before["tip_sha256"],"PERSONAL_STALE_TIP")
    rec={"schema":record_schema,"sequence":len(records)+1,
         "previous_sha256":expected_tip,"contract_sha256":contract_sha,
         "readiness_sha256":m.digest(readiness),"slot":slot,"action":action,"evidence":evidence}
    after=personal_manual_reduce(contract,contract_sha,readiness,gold,index,records+[rec])
    m.require(len(b.json_bytes(rec))<=64*1024**2,"PERSONAL_RECORD_SIZE")
    return rec,after


def personal_manual_append(root,av_root,source_root,job_id,contract_sha,
                           slot,action,evidence,expected_tip):
    """Prospective shared Writer; deliberately dormant pending real boundary.

    No caller flag opens the gate. Actual client-boundary integration and
    separate owner authority must precede any production mutation. The
    personal reducer remains structural, not an actual receipt authority.
    """
    from . import wp5_tui_launch as tui, wp5_release_acceptance as release, av_speech as m
    tui.require_personal_live_transport()
    with c.controller_lock(root) as root:
        contract,readiness,gold,index=release.personal_manual_context_locked(
            root,av_root,source_root,job_id,contract_sha,existing=True)
        records=personal_manual_records(root,contract,contract_sha,readiness,gold,index)
        rec,after=personal_manual_transition(contract,contract_sha,readiness,gold,index,
                                              records,slot,action,evidence,expected_tip)
        b.write_once(root,PAIRED_V2/f"personal-{rec['sequence']:03d}.json",b.json_bytes(rec))
        m.require(personal_manual_records(root,contract,contract_sha,readiness,gold,index)
                  ==records+[rec],"PERSONAL_JOURNAL_CHANGED")
        return {k:v for k,v in after.items() if k!="links"}
