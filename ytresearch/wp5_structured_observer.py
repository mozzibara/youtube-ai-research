"""Bounded Statusline sink and ACP v1 no-prompt artifact observer.

No AGY subprocess, settings mutation, authentication, provider calls or
transport dispatch. Supplied protocol artifacts are not trusted observations.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

from . import research_batch as b
from . import wp5_offline_review as review

MAX_SLOTS = 64
STATES = {"idle", "working", "tool_use", "reviewing", "authenticating", "initializing", "error"}


def statusline_snapshot(raw, model, expected_cwd):
    verdict = review.statusline_candidate(raw, model, b.MODELS.get(model))
    obj = review.strict_json(raw)
    cwd = obj.get("cwd")
    # Compare strings after normalization; do not inspect a supplied external path.
    import os
    match = (isinstance(cwd, str) and len(cwd) <= 4096
             and os.path.isabs(cwd)
             and os.path.normcase(os.path.normpath(cwd)) ==
                 os.path.normcase(os.path.normpath(str(expected_cwd))))
    session = obj.get("session_id")
    conversation = obj.get("conversation_id")
    session_sha = None
    if (isinstance(session, str) and 0 < len(session) <= 256
            and session == conversation):
        session_sha = b.digest(session.encode("utf-8"))
    state = obj.get("agent_state")
    return {"schema": "wp5_statusline_candidate_v1", **verdict,
            "cwd_candidate_matches": bool(match),
            "session_candidate_sha256": session_sha,
            "agent_state_candidate": state if isinstance(state, str) and state in STATES else "UNKNOWN",
            "requested_model": model, "source_sha256": b.digest(raw),
            "trusted_producer_verified": False, "current_input_identity": "UNKNOWN",
            "attachment_identity": "UNKNOWN"}


def capture(root, workspace, slot, model, raw):
    root = b.safe_root(root)
    if type(slot) is not int or not 1 <= slot <= MAX_SLOTS:
        raise b.BatchError("WP5_STATUSLINE_SLOT_INVALID")
    if any(b.safe_path(root, Path(name)).exists() for name in
           ("wp4-production", "wp4-transcripts", "phase2-batches", "wp4-controller")):
        raise b.BatchError("WP5_STATUSLINE_ISOLATED_ROOT_REQUIRED")
    cwd = b.safe_path(root, workspace)
    if not cwd.is_dir():
        raise b.BatchError("WP5_STATUSLINE_WORKSPACE_REQUIRED")
    obj = statusline_snapshot(raw, model, cwd)
    # Each explicitly selected slot is immutable. No raw input or private paths saved.
    b.write_once(root, Path("wp5-statusline") / f"{slot:02d}.json", b.json_bytes(obj))
    return obj


def capture_stdin(root, workspace, slot, model):
    raw = sys.stdin.buffer.read(review.MAX_ARTIFACT + 1)
    return capture(root, workspace, slot, model, raw)


def _response(obj, request_id):
    if (not isinstance(obj, dict) or obj.get("jsonrpc") != "2.0"
            or type(obj.get("id")) is not int or obj["id"] != request_id
            or set(obj) not in ({"jsonrpc", "id", "result"}, {"jsonrpc", "id", "error"})):
        raise b.BatchError("WP5_ACP_RESPONSE_INVALID")
    if "error" in obj:
        err = obj["error"]
        if not isinstance(err, dict) or type(err.get("code")) is not int:
            raise b.BatchError("WP5_ACP_RESPONSE_INVALID")
        return None
    if not isinstance(obj["result"], dict):
        raise b.BatchError("WP5_ACP_RESPONSE_INVALID")
    return obj["result"]


def acp_review(raw, model):
    """Review a fixed 2-stage supplied exchange, never issue RPC requests.

    The fixture contains only initialize and optional session/new response.
    Unexpected server requests, notifications or prompt traffic fail closed.
    """
    review.model_plan(model, b.MODELS.get(model))
    obj = review.strict_json(raw)
    if not isinstance(obj, list) or not 1 <= len(obj) <= 2:
        raise b.BatchError("WP5_ACP_EXCHANGE_INVALID")
    init = _response(obj[0], 0)
    session = None
    caps = {k: False for k in ("image", "audio", "embeddedContext")}
    phase = "INITIALIZE_ERROR"
    version = False
    model_state = "UNKNOWN"
    session_sha = None
    if init is not None:
        version = type(init.get("protocolVersion")) is int and init["protocolVersion"] == 1
        phase = "UNSUPPORTED_PROTOCOL" if not version else "INITIALIZED_CANDIDATE"
        agent = init.get("agentCapabilities", {})
        if not isinstance(agent, dict) or not isinstance(agent.get("promptCapabilities", {}), dict):
            raise b.BatchError("WP5_ACP_CAPABILITIES_INVALID")
        for k in caps:
            val = agent.get("promptCapabilities", {}).get(k, False)
            if type(val) is not bool:
                raise b.BatchError("WP5_ACP_CAPABILITIES_INVALID")
            caps[k] = val
        if version and len(obj) == 2:
            session = _response(obj[1], 1)
            phase = "SESSION_ERROR" if session is None else "SESSION_CANDIDATE"
            if session is not None:
                sid = session.get("sessionId")
                if not isinstance(sid, str) or not 0 < len(sid) <= 256:
                    raise b.BatchError("WP5_ACP_SESSION_INVALID")
                session_sha = b.digest(sid.encode("utf-8"))
                # Older/unstable models extension is only a label candidate.
                models = session.get("models")
                if isinstance(models, dict):
                    mid = models.get("currentModelId")
                    if isinstance(mid, str) and mid in review.NAMES:
                        model_state = "LABEL_MATCH_CANDIDATE" if mid == model else "LABEL_MISMATCH_CANDIDATE"
    if len(obj) == 2 and not version:
        raise b.BatchError("WP5_ACP_UNEXPECTED_SESSION_RESPONSE")
    return {"schema": "wp5_acp_candidate_v1", "source": "SUPPLIED_ACP_RESPONSES_UNAUTHENTICATED",
            "phase": phase, "protocol_v1_candidate": version, "prompt_capabilities": caps,
            "session_candidate_sha256": session_sha, "model_label_state": model_state,
            "native_mp4_support": "UNKNOWN", "effective_model": "UNKNOWN",
            "effective_effort": "UNKNOWN", "prompt_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "source_sha256": b.digest(raw), "trusted_producer_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def compare_candidates(before, after):
    """Only continuity of candidate IDs; never infer prompt/media or live readiness."""
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise b.BatchError("WP5_STRUCTURED_OBSERVATION_INVALID")
    sid = before.get("session_candidate_sha256")
    same = (isinstance(sid, str) and re.fullmatch(r"[a-f0-9]{64}", sid) is not None
            and before.get("schema") == after.get("schema") == "wp5_statusline_candidate_v1"
            and sid == after.get("session_candidate_sha256")
            and before.get("cwd_candidate_matches") is True and after.get("cwd_candidate_matches") is True)
    return {"same_session_candidate": bool(same),
            "model_mismatch_candidate": any(x.get("model_label_state") == "LABEL_MISMATCH_CANDIDATE"
                                            for x in (before, after)),
            "actual_model": "UNKNOWN", "current_input_identity": "UNKNOWN",
            "media_identity": "UNKNOWN", "live_execution_authorized": False, "model_requests": 0}
