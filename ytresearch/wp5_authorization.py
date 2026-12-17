"""WP5 approval generation planning and explicit commit; never dispatches AGY."""
from __future__ import annotations

from . import production_controller as p
from . import research_batch as b
from . import transcript_controller as c
from . import transcript_workflow as w

MODES = ("MANUAL", "ASSISTED", "AUTO")


def preview(root, plans, total, models, mode="MANUAL"):
    """Propose a new approval after a settled legacy WP4 generation.

    This is not a new production policy or a migration. Existing records
    are not rewritten; only existing diagnostic reports may be created.
    No approval, reservation, live authorization or provider call is made.
    """
    with c.controller_lock(root) as root:
        return _preview_locked(root, plans, total, models, mode)


def _preview_locked(root, plans, total, models, mode):
    caps = c.policy(total, models)
    if (not isinstance(plans, list) or not 1 <= len(plans) <= 100
            or len(set(plans)) != len(plans) or mode not in MODES):
        raise b.BatchError("WP5_GENERATION_SCOPE_INVALID")
    for pid in plans:
        w.base_for(pid)
    old, old_sha = p.load_policy(root)
    inv = p.inventory(root, old, old_sha)
    if inv["blocked"] or inv["paused"]:
        raise b.BatchError("WP5_PREVIOUS_GENERATION_BLOCKED")
    if inv["pending"]:
        raise b.BatchError("WP5_PREVIOUS_GENERATION_PENDING_REQUIRES_CLOSE")
    chain = p.generation_chain(root)
    historical_plans = {pid for pol, _, _ in chain for pid in pol["plans"]}
    if set(plans) & historical_plans:
        raise b.BatchError("WP5_PREVIOUS_PLAN_REUSE_REQUIRES_REVIEW")
    # Reuse WP4 staging validation without replacing its sealed policy.
    candidate = p.policy_payload(plans, total, models, old["paired_batch"],
                                 old["pilot_batch"], old["allow_full_primary"])
    rows = [r for r in p.rows_for(root, candidate) if r["plan_id"] in plans]
    seen_source, seen_media = set(inv["sources"]), set(inv["media"])
    counts = {m: 0 for m in caps["model_caps"]}
    reused = {r["batch_id"] for r in inv["reused"]}
    new_calls = 0
    for row in rows:
        report = p.row_report(root, row)
        if report["claim_exists"] or report["status"] != "PENDING":
            raise b.BatchError("WP5_NEW_GENERATION_UNTRACKED_CLAIM")
        if row["batch_id"] in reused:
            continue
        new_calls += 1
        if row["source_key"] in seen_source or row["media_key"] in seen_media:
            raise b.BatchError("WP5_GENERATION_DUPLICATE_INPUT")
        seen_source.add(row["source_key"])
        seen_media.add(row["media_key"])
        counts[row["model"]] += 1
    if new_calls > total or any(counts[m] > cap for m, cap in models.items()):
        raise b.BatchError("WP5_GENERATION_CAP_INSUFFICIENT")
    if not rows:
        raise b.BatchError("WP5_GENERATION_EMPTY")
    if new_calls == 0:
        raise b.BatchError("WP5_ALL_INPUTS_REUSED_NO_APPROVAL_NEEDED")
    history = p.history_digest(root, inv["rows"], historical_plans)
    cumulative_models = {}
    for generation in inv["history"]:
        for model, count in generation["per_model"].items():
            cumulative_models[model] = cumulative_models.get(model, 0) + count
    proposal = {"schema": "wp5_generation_preview_v1",
                "previous_policy_sha256": old_sha,
                "previous_history_sha256": history,
                "previous_consumed_or_reserved": sum(cumulative_models.values()),
                "previous_per_model": cumulative_models,
                "plans": sorted(plans), "bindings_sha256": p.binding_digest(rows, candidate),
                "planned_new_calls": new_calls, "planned_per_model": counts,
                "reused_chunks": len(rows)-new_calls, "reuse_sha256": p.reuse_digest(root, rows, plans),
                "max_new_calls": total, "model_caps": caps["model_caps"],
                "requested_mode": mode, "auto_capability_verified": False,
                "allow_full_primary": old["allow_full_primary"],
                "retry_slots_authorized": 0, "live_execution_authorized": False}
    return {"status": "PREVIEW_ONLY_NOT_AUTHORIZED", "proposal": proposal,
            "proposal_sha256": b.digest(b.json_bytes(proposal)),
            "reservation_created": False, "model_requests": 0}


def commit(root, plans, total, models, proposal_sha256, *, actor, reason,
           confirmed=False, mode="MANUAL", release_scope=None, experiment_acknowledged=False):
    """Append a separately approved, exact manual execution scope.

    AUTO/ASSISTED approval remains unavailable. This operation never launches
    AGY. Actual run still requires the new policy SHA and --authorize-live.
    """
    if confirmed is not True:
        raise b.BatchError("WP5_GENERATION_EXPLICIT_APPROVAL_REQUIRED")
    if mode != "MANUAL":
        raise b.BatchError("WP5_AUTOMATION_CAPABILITY_UNVERIFIED")
    approval = c.review_digest(actor, reason)
    with c.controller_lock(root) as root:
        experimental = False
        if release_scope is not None:
            from . import wp5_release_acceptance as release
            release.verify_approval_locked(root, release_scope, plans, total, models, mode)
            experimental = release.is_experiment(release_scope["contract"])
        if experimental and experiment_acknowledged is not True:
            raise b.BatchError("WP5_RELEASE_EXPERIMENT_EXPLICIT_ACK_REQUIRED")
        if not experimental and experiment_acknowledged is not False:
            raise b.BatchError("WP5_RELEASE_EXPERIMENT_SCOPE_REQUIRED")
        proposal = _preview_locked(root, plans, total, models, mode)
        if experimental:
            proposal = release.bind_approval_proposal(proposal, release_scope)
        if proposal_sha256 != proposal["proposal_sha256"]:
            raise b.BatchError("WP5_GENERATION_PROPOSAL_CHANGED")
        if experimental:
            from . import wp5_observation_contract as observation
            observation.require_isolated_preparation()
        old, previous = p.load_policy(root)
        data = proposal["proposal"]
        chain = p.generation_chain(root)
        if len(chain) > 100:
            raise b.BatchError("WP5_GENERATION_LIMIT")
        policy = p.policy_payload(plans, total, models, old["paired_batch"],
                                  old["pilot_batch"], old["allow_full_primary"],
                                  data["bindings_sha256"])
        record = {"schema": p.GENERATION_SCHEMA, "generation": len(chain),
                  "previous_policy_sha256": previous,
                  "previous_history_sha256": data["previous_history_sha256"],
                  "policy": policy, "mode": mode, "approval_sha256": approval,
                  "proposal_sha256": proposal_sha256, "reuse_sha256": data["reuse_sha256"]}
        if release_scope is not None:
            record["release_contract_sha256"] = release_scope["contract_sha256"]
            record["release_slot"] = next(i for i, slot in enumerate(release_scope["contract"]["slots"], 1)
                                          if slot["plan_id"] == plans[0])
            if experimental:
                record[release.EXPERIMENT_FIELD] = True
        raw = b.json_bytes(record)
        path = b.safe_path(root, p.GENERATION_DIR / f"{len(chain):06d}.json")
        if path.exists():
            raise b.BatchError("WP5_GENERATION_ALREADY_EXISTS")
        b.write_once(root, p.GENERATION_DIR / path.name, raw)
        b.write_once(root, p.GENERATION_SEALS / path.name,
                     b.json_bytes({"generation_sha256": b.digest(raw)}))
        current, sha = p.load_policy(root, b.digest(raw))
        inv = p.inventory(root, current, sha)
        return {"status": "APPROVAL_SCOPE_RECORDED_NOT_DISPATCHED",
                "generation": len(chain), "policy": p.summary(current, sha, inv),
                "live_execution_authorized": False, "model_requests": 0}


def paired_proposal(contract, contract_sha, events, slot, readiness_sha, *, domain):
    """One purpose-bound slot proposal; this is never a real approval."""
    from . import av_speech as m
    state=p.paired_replay(contract,contract_sha,events,domain=domain)
    m.require(slot in ("A","B") and m.sha(readiness_sha) and state["states"][slot]=="NEW"
              and (slot=="A" and state["states"]["B"]=="NEW" or
                   slot=="B" and state["states"]["A"]=="REVIEW_PASS"),"APPROVAL_ORDER")
    payload={"schema":"wp5_paired_slot_proposal_v2","domain":domain,
             "contract_sha256":contract_sha,"slot":slot,
             "prompt_sha256":next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot),
             "history_sha256":contract["history_sha256"],"journal_tip_sha256":state["tip_sha256"],
             "readiness_sha256":readiness_sha,"max_new_slots":1,"mode":"MANUAL",
             "retry_slots":0,"authorized_submissions":0,"live_execution_authorized":False}
    return {"status":"PAIRED_SLOT_PROPOSAL_NOT_APPROVAL","proposal":payload,
            "proposal_sha256":m.digest(payload),"authorized_submissions":0,
            "live_execution_authorized":False}


def paired_production_proposal(contract,contract_sha,readiness_sha,tip,slot,prior_review,activation_sha):
    """Production-format proposal, not permission to write or submit."""
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.require(slot in ("A","B") and m.sha(readiness_sha) and m.sha(tip) and
              m.sha(activation_sha) and
              (prior_review is None if slot=="A" else m.sha(prior_review)),"PRODUCTION_PROPOSAL_SCOPE")
    return {"schema":"wp5_paired_production_proposal_v2","contract_sha256":contract_sha,
            "readiness_sha256":readiness_sha,"previous_sha256":tip,"slot":slot,
            "activation_sha256":activation_sha,
            "prompt_sha256":next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot),
            "history_sha256":contract["history_sha256"],"prior_review_sha256":prior_review,
            "max_new_slots":1,"retry_slots":0,"mode":"MANUAL",
            "production_activation_allowed":False,"authorized_submissions":0}


def validate_paired_production_consent(proposal,consent):
    """Check exact consent bytes; not an authentication or authority claim."""
    from . import av_speech as m
    m.fields(consent,("proposal_sha256","actor","reason","confirmation"),"PRODUCTION_CONSENT_FIELDS")
    m.require(consent["proposal_sha256"]==m.digest(proposal) and
              consent["confirmation"]=="APPROVE ONE "+proposal["slot"],"PRODUCTION_CONSENT_CHANGED")
    c.review_digest(consent["actor"],consent["reason"])


def paired_manual_intent(contract,contract_sha,slot,stage_sha,observation,attempt,confirmation):
    """Build one manual intent payload, never send input or authorize dispatch."""
    from . import av_speech as m, wp5_tui_launch as tui
    tui.validate_paired_stage(contract,contract_sha,slot,observation)
    m.require(m.sha(stage_sha) and m.sha(attempt) and
              confirmation=="SUBMIT ONE "+slot,"PRODUCTION_MANUAL_INTENT")
    return {"stage_sha256":stage_sha,"attempt_sha256":attempt,
            "session_sha256":observation["session_sha256"],
            "stage_evidence_sha256":observation["stage_evidence_sha256"],
            "manual_confirmation":confirmation}


def paired_consent_payload(contract, contract_sha, events, slot, readiness_sha,
                           proposal_sha, *, actor, reason, confirmed, domain):
    """Build a consent-bound rehearsal payload; no persistent approval."""
    from . import av_speech as m
    m.require(domain=="SYNTHETIC","PRODUCTION_CONSENT_NOT_ENABLED")
    m.require(confirmed is True,"EXPLICIT_SLOT_CONSENT_REQUIRED")
    proposal=paired_proposal(contract,contract_sha,events,slot,readiness_sha,domain=domain)
    m.require(proposal["proposal_sha256"]==proposal_sha,"SLOT_PROPOSAL_CHANGED")
    review=c.review_digest(actor,reason)
    state=p.paired_replay(contract,contract_sha,events,domain=domain)
    return {"proposal_sha256":proposal_sha,
            "consent_sha256":m.digest({"proposal_sha256":proposal_sha,"review_sha256":review,
                                        "domain":domain,"slot":slot}),
            "prior_review_sha256":None if slot=="A" else state["refs"]["A"]["REVIEW"]}


def personal_manual_proposal(contract,contract_sha,readiness):
    """A-only candidate proposal, not consent or reservation.

    B proposal and live intent require a canonical settled A review and
    the actual shared writer; no caller-supplied PASS opens that boundary.
    """
    from . import av_speech as m
    m.validate(contract,contract_sha)
    m.require(isinstance(readiness,dict) and
              readiness.get("schema")=="wp5_personal_manual_readiness_v1" and
              readiness.get("contract_sha256")==contract_sha and
              readiness.get("history_sha256")==contract["history_sha256"] and
              m.sha(readiness.get("architecture_contract_sha256")) and
              readiness.get("status")=="PERSONAL_MANUAL_PREPARED_NOT_AUTHORIZED" and
              readiness.get("actual_authority_verified") is False and
              readiness.get("live_execution_authorized") is False and
              readiness.get("authorized_submissions")==0 and
              readiness.get("authorized_reservations")==0,"PERSONAL_PROPOSAL_SCOPE")
    return _personal_manual_proposal(contract,contract_sha,readiness,"A",contract_sha,None)


def _personal_manual_proposal(contract,contract_sha,readiness,slot,tip,prior_review):
    from . import av_speech as m
    m.require(slot in ("A","B") and m.sha(tip) and
              (prior_review is None if slot=="A" else m.sha(prior_review)),
              "PERSONAL_PROPOSAL_ORDER")
    return {"schema":"wp5_personal_manual_proposal_v1","slot":slot,
            "contract_sha256":contract_sha,"readiness_sha256":m.digest(readiness),
            "previous_sha256":tip,"prior_review_sha256":prior_review,
            "prompt_sha256":next(x["prompt_sha256"] for x in contract["slots"] if x["id"]==slot),
            "history_sha256":contract["history_sha256"],
            "budget_unit":"PROJECT_AGY_ATTEMPT_SLOT","max_new_slots":1,
            "retry_slots":0,"mode":"MANUAL","confirmation_required":"APPROVE ONE "+slot,
            "status":"CANDIDATE_NOT_APPROVAL","authorized_submissions":0,
            "authorized_reservations":0,"live_execution_authorized":False,"release":"HOLD"}
