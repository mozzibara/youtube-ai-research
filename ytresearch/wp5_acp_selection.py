"""Conservative ACP model/effort setters, never generation.

Uses only exact values advertised by the same empty session. Full setter
responses are the readback; no invented get RPC, retries, fallback, or
mode changes. All evidence remains a candidate, not provider model proof.
"""
from __future__ import annotations

import re

from . import research_batch as b
from . import wp5_offline_review as review
from . import wp5_structured_observer as s
from . import wp5_acp_transport as t

TOKEN = re.compile(r"[A-Za-z0-9_.:-]{1,128}")


def snapshot(options):
    if not isinstance(options, list) or not 1 <= len(options) <= 64:
        raise b.BatchError("WP5_ACP_CONFIG_OPTIONS_INVALID")
    ids, selectors, others = set(), {}, {}
    for item in options:
        if not isinstance(item, dict):
            raise b.BatchError("WP5_ACP_CONFIG_OPTIONS_INVALID")
        key = item.get("id")
        if not isinstance(key, str) or not TOKEN.fullmatch(key) or key in ids:
            raise b.BatchError("WP5_ACP_CONFIG_ID_INVALID")
        ids.add(key)
        category = item.get("category")
        if category in ("model", "thought_level"):
            if category in selectors or item.get("type") != "select":
                raise b.BatchError("WP5_ACP_CONFIG_SELECTOR_AMBIGUOUS")
            values = t._select_values(item)
            current = item.get("currentValue")
            if (not values or not isinstance(current, str) or current not in values
                    or any(not TOKEN.fullmatch(value) for value in values)):
                raise b.BatchError("WP5_ACP_CONFIG_VALUES_INVALID")
            selectors[category] = (key, current, values)
        else:
            # Observe other settings only. No mode/permission mutations.
            if item.get("type") != "select":
                raise b.BatchError("WP5_ACP_CONFIG_OTHER_TYPE_UNSUPPORTED")
            current = item.get("currentValue")
            choices = t._select_values(item)
            if not isinstance(current, str) or current not in choices:
                raise b.BatchError("WP5_ACP_CONFIG_VALUES_INVALID")
            others[key] = (category, current)
    if set(selectors) != {"model", "thought_level"}:
        raise b.BatchError("WP5_ACP_CONFIG_SELECTORS_REQUIRED")
    return selectors, others


def targets(selectors, model):
    review.model_plan(model, b.MODELS.get(model))
    base = model[:-(len(b.MODELS[model])+1)]
    _, _, choices = selectors["model"]
    matches = [value for value in choices if value in (base, model)]
    if len(matches) != 1:
        raise b.BatchError("WP5_ACP_MODEL_TARGET_UNAVAILABLE_OR_AMBIGUOUS")
    return matches[0]


def effort_target(selectors, model):
    _, _, choices = selectors["thought_level"]
    matches = [value for value in choices if value.lower() == b.MODELS[model]]
    if len(matches) != 1:
        raise b.BatchError("WP5_ACP_EFFORT_TARGET_UNAVAILABLE_OR_AMBIGUOUS")
    return matches[0]


def select(proc, session, model, methods, notifications, initial_updates):
    sid = session.get("sessionId")
    if not isinstance(sid, str) or not 0 < len(sid) <= 256 or methods != ["initialize", "session/new"]:
        raise b.BatchError("WP5_ACP_SELECTION_SESSION_INVALID")
    options = session.get("configOptions")
    selectors, others = snapshot(options)
    if any(snapshot(update) != (selectors, others) for update in initial_updates):
        raise b.BatchError("WP5_ACP_CONFIG_UPDATE_CONFLICT")
    initial = t.candidate_options(session, model)
    model_target = targets(selectors, model)
    changed = []
    hashes = [b.digest(b.json_bytes(options))]

    def set_value(category, value):
        nonlocal options, selectors
        key, current, choices = selectors[category]
        if value == current:
            return
        if value not in choices or category in changed or len(changed) >= 2:
            raise b.BatchError("WP5_ACP_CONFIG_CHANGE_FORBIDDEN")
        rid = len(methods)
        if rid not in (2, 3):
            raise b.BatchError("WP5_ACP_CONFIG_CHANGE_FORBIDDEN")
        frame = s.rpc_frame({"jsonrpc": "2.0", "id": rid, "method": "session/set_config_option",
                            "params": {"sessionId": sid, "configId": key, "value": value}})
        methods.append("session/set_config_option")
        proc.stdin.write(frame)
        proc.stdin.flush()
        updates = []
        response = t._receive(proc.stdout, rid, notifications,
                              selector_session=sid, config_updates=updates)
        result = s._response(response, rid)
        if result is None or ("sessionId" in result and result["sessionId"] != sid):
            raise b.BatchError("WP5_ACP_CONFIG_SET_REJECTED_NO_RETRY")
        updated = result.get("configOptions")
        next_selectors, next_others = snapshot(updated)
        if next_others != others or any(next_selectors[k][0] != selectors[k][0] for k in selectors):
            raise b.BatchError("WP5_ACP_CONFIG_UNRELATED_CHANGE")
        if next_selectors[category][1] != value:
            raise b.BatchError("WP5_ACP_CONFIG_READBACK_MISMATCH")
        if any(snapshot(update) != (next_selectors, next_others) for update in updates):
            raise b.BatchError("WP5_ACP_CONFIG_UPDATE_CONFLICT")
        selectors, options = next_selectors, updated
        changed.append(category)
        hashes.append(b.digest(b.json_bytes(options)))

    set_value("model", model_target)
    # Model changes may alter effort choices. Only use the new full response.
    if selectors["model"][1] != model_target:
        raise b.BatchError("WP5_ACP_CONFIG_READBACK_MISMATCH")
    effort = effort_target(selectors, model)
    set_value("thought_level", effort)
    if selectors["model"][1] != model_target or selectors["thought_level"][1] != effort:
        raise b.BatchError("WP5_ACP_CONFIG_READBACK_MISMATCH")
    final = t.candidate_options({"configOptions": options}, model)
    if final["model_label_state"] != "LABEL_MATCH_CANDIDATE" or final["effort_label_state"] != "LABEL_MATCH_CANDIDATE":
        raise b.BatchError("WP5_ACP_CONFIG_READBACK_MISMATCH")
    return {"status": "SAME_SESSION_CONFIG_READBACK_MATCH_CANDIDATE",
            "initial_candidates": initial, "final_candidates": final,
            "changed_categories": changed, "config_snapshot_sha256": hashes,
            "session_candidate_sha256": b.digest(sid.encode("utf-8")),
            "readback_scope": "THROUGH_MATCHED_RESPONSE_ONLY",
            "provider_model_verified": False, "native_mp4_support": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}
