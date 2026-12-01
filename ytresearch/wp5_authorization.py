"""WP5 offline approval-generation preview. Never authorizes or dispatches AGY."""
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
    caps = c.policy(total, models)
    if (not isinstance(plans, list) or not 1 <= len(plans) <= 100
            or len(set(plans)) != len(plans) or mode not in MODES):
        raise b.BatchError("WP5_GENERATION_SCOPE_INVALID")
    for pid in plans:
        w.base_for(pid)
    with c.controller_lock(root) as root:
        old, old_sha = p.load_policy(root)
        inv = p.inventory(root, old, old_sha)
        if inv["blocked"] or inv["paused"]:
            raise b.BatchError("WP5_PREVIOUS_GENERATION_BLOCKED")
        if inv["pending"]:
            raise b.BatchError("WP5_PREVIOUS_GENERATION_PENDING_REQUIRES_CLOSE")
        if set(plans) & set(old["plans"]):
            raise b.BatchError("WP5_PREVIOUS_PLAN_REUSE_REQUIRES_REVIEW")
        # Reuse WP4 staging validation without replacing its sealed policy.
        candidate = p.policy_payload(plans, total, models, old["paired_batch"],
                                     old["pilot_batch"], old["allow_full_primary"])
        rows = [r for r in p.rows_for(root, candidate) if r["plan_id"] in plans]
        seen_source, seen_media = set(inv["sources"]), set(inv["media"])
        counts = {m: 0 for m in caps["model_caps"]}
        for row in rows:
            report = p.row_report(root, row)
            if report["claim_exists"] or report["status"] != "PENDING":
                raise b.BatchError("WP5_NEW_GENERATION_UNTRACKED_CLAIM")
            if row["source_key"] in seen_source or row["media_key"] in seen_media:
                raise b.BatchError("WP5_GENERATION_DUPLICATE_INPUT")
            seen_source.add(row["source_key"])
            seen_media.add(row["media_key"])
            counts[row["model"]] += 1
        if len(rows) > total or any(counts[m] > cap for m, cap in models.items()):
            raise b.BatchError("WP5_GENERATION_CAP_INSUFFICIENT")
        if not rows:
            raise b.BatchError("WP5_GENERATION_EMPTY")
        # Fingerprint the terminal legacy records themselves, not just counts.
        prior = []
        for row in inv["rows"]:
            if row["plan_id"] not in old["plans"]:
                continue
            records = {kind: p.optional(root, p.file_for(row, kind)) for kind in
                       ("reservations", "settlements", "reviews", "rate-pauses", "rate-resumes")}
            prior.append({"plan_id": row["plan_id"], "index": row["index"], "records": records})
        proposal = {"schema": "wp5_generation_preview_v1",
                    "previous_policy_sha256": old_sha,
                    "previous_history_sha256": b.digest(b.json_bytes(prior)),
                    "previous_consumed_or_reserved": inv["used"],
                    "previous_per_model": inv["consumed"],
                    "plans": sorted(plans), "bindings_sha256": p.binding_digest(rows, candidate),
                    "planned_new_calls": len(rows), "planned_per_model": counts,
                    "max_new_calls": total, "model_caps": caps["model_caps"],
                    "requested_mode": mode, "auto_capability_verified": False,
                    "allow_full_primary": old["allow_full_primary"],
                    "retry_slots_authorized": 0, "live_execution_authorized": False}
        return {"status": "PREVIEW_ONLY_NOT_AUTHORIZED", "proposal": proposal,
                "proposal_sha256": b.digest(b.json_bytes(proposal)),
                "reservation_created": False, "model_requests": 0}
