"""Bounded Statusline sink and ACP v1 no-prompt artifact observer.

No AGY subprocess, settings mutation, authentication, provider calls or
transport dispatch. Supplied protocol artifacts are not trusted observations.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys
import uuid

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
    if type(slot) is not int or not 1 <= slot <= MAX_SLOTS:
        raise b.BatchError("WP5_STATUSLINE_SLOT_INVALID")
    root, cwd = isolated_workspace(root, workspace)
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



def isolated_workspace(root, workspace):
    root = b.safe_root(root)
    cwd = b.safe_path(root, workspace)
    if not cwd.is_dir():
        raise b.BatchError("WP5_STATUSLINE_WORKSPACE_REQUIRED")
    if any((parent / name).exists() or b._is_symlink_or_junction(parent / name)
           for parent in (cwd, *cwd.parents)
           for name in ("wp4-production", "wp4-transcripts", "phase2-batches", "wp4-controller")):
        raise b.BatchError("WP5_STATUSLINE_ISOLATED_ROOT_REQUIRED")
    return root, cwd


def capture_next(root, workspace, model, raw):
    """Cooperating callbacks append bounded immutable observations, no rollover."""
    root, cwd = isolated_workspace(root, workspace)
    obj = statusline_snapshot(raw, model, cwd)
    if obj["cwd_candidate_matches"] is not True:
        # A global callback could be invoked by an unrelated session.
        return {"status": "CALLBACK_WORKSPACE_MISMATCH_NO_WRITE", "model_requests": 0,
                "live_execution_authorized": False}
    folder = Path("wp5-statusline")
    lock = b.safe_path(root, folder / "callback.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    token = b.json_bytes({"schema": "wp5_statusline_callback_lock_v1", "token": uuid.uuid4().hex})
    try:
        with lock.open("xb") as f:
            f.write(token)
            f.flush()
            b.os.fsync(f.fileno())
    except FileExistsError:
        return {"status": "CALLBACK_BUSY_NO_WRITE", "model_requests": 0,
                "live_execution_authorized": False}
    try:
        existing = sorted(x.name for x in lock.parent.glob("*.json"))
        expected = [f"{i:02d}.json" for i in range(1, len(existing)+1)]
        if existing != expected or len(existing) > MAX_SLOTS:
            raise b.BatchError("WP5_STATUSLINE_SLOT_SEQUENCE_INVALID")
        if existing:
            last = review.strict_json(b.read_bytes(b.safe_path(root, folder / existing[-1])))
            if not isinstance(last, dict):
                raise b.BatchError("WP5_STATUSLINE_SLOT_INVALID")
            # Ignore changes in unused source fields; a different candidate is retained.
            if {k:v for k,v in last.items() if k != "source_sha256"} == {
                    k:v for k,v in obj.items() if k != "source_sha256"}:
                return {"status": "CANDIDATE_UNCHANGED", "model_requests": 0,
                        "live_execution_authorized": False}
        if len(existing) == MAX_SLOTS:
            return {"status": "CALLBACK_CAPACITY_REACHED", "model_requests": 0,
                    "live_execution_authorized": False}
        b.write_once(root, folder / f"{len(existing)+1:02d}.json", b.json_bytes(obj))
        return {"status": "CANDIDATE_CAPTURED", "model_requests": 0,
                "live_execution_authorized": False}
    finally:
        if not lock.is_file() or b.read_bytes(lock, 4096) != token:
            raise b.BatchError("WP5_STATUSLINE_LOCK_OWNERSHIP_LOST")
        lock.unlink()


def callback_draft(root, workspace, model):
    """Generate private, DISABLED settings fragment and bounded callback script.

    Never read or change actual AGY user settings. Installed CLI scoping and
    cmd /c quoting are not established; this is an inert draft.
    """
    root, cwd = isolated_workspace(root, workspace)
    review.model_plan(model, b.MODELS.get(model))
    repo = Path(__file__).resolve().parents[1]
    identity = {"workspace": cwd.relative_to(root).as_posix(), "model": model,
                "source_module_sha256": b.sha(Path(__file__))}
    key = b.digest(b.json_bytes(identity))
    prefix = Path("wp5-statusline-drafts") / key
    script = b.safe_path(root, prefix / "callback.py")
    executable = Path(sys.executable).resolve()
    # Restrict shell metacharacters in command paths; do not use arbitrary
    # operator shell fragments or substitute settings from the user's profile.
    if any(any(ch in str(path) for ch in '%!&|^<>"\r\n') for path in (executable, script)):
        raise b.BatchError("WP5_STATUSLINE_COMMAND_PATH_UNSAFE")
    body = ("import sys\n"
            f"sys.path.insert(0, {str(repo)!r})\n"
            "from ytresearch.wp5_structured_observer import capture_next\n"
            "try:\n"
            f"    result = capture_next({str(root)!r}, {identity['workspace']!r}, {model!r}, "
            "sys.stdin.buffer.read(131073))\n"
            "    print('WP5 ' + result['status'])\n"
            "except Exception:\n"
            "    print('WP5 CANDIDATE_UNKNOWN')\n")
    cmd = f'"{executable}" -I -B "{script}"'
    fragment = {"statusLine": {"type": "command", "command": cmd,
                               "enabled": False, "stack_with_default": True}}
    b.write_once(root, prefix / "callback.py", body.encode("utf-8"))
    b.write_once(root, prefix / "settings-draft.json", b.json_bytes(fragment))
    return {"status": "DISABLED_STATUSLINE_DRAFT_CREATED", "draft_sha256": key,
            "callback_sha256": b.digest(body.encode("utf-8")),
            "settings_sha256": b.digest(b.json_bytes(fragment)),
            "global_settings_touched": False, "installed_cli_scope_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def rpc_frame(obj):
    import json
    raw = json.dumps(obj, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")
    if len(raw) > review.MAX_ARTIFACT:
        raise b.BatchError("WP5_ACP_FRAME_LIMIT")
    return raw + b"\n"


def read_frame(raw):
    if (not isinstance(raw, bytes) or not raw.endswith(b"\n") or raw.count(b"\n") != 1
            or len(raw) > review.MAX_ARTIFACT + 1):
        raise b.BatchError("WP5_ACP_FRAME_INVALID")
    return review.strict_json(raw[:-1])


def synthetic_exchange(model, scenario="success"):
    """A fixed in-memory ACP v1 client/peer, never an external RPC transport."""
    review.model_plan(model, b.MODELS.get(model))
    allowed = ("success", "initialize_error", "version_mismatch", "session_error",
               "permission_request", "wrong_id", "malformed", "timeout")
    if scenario not in allowed:
        raise b.BatchError("WP5_ACP_FIXTURE_SCENARIO_INVALID")
    methods = []
    def peer(frame):
        request = read_frame(frame)
        method = request.get("method")
        if method not in ("initialize", "session/new") or len(methods) >= 2:
            raise b.BatchError("WP5_ACP_FIXTURE_METHOD_FORBIDDEN")
        methods.append(method)
        rid = request["id"]
        if method == "initialize":
            if request["params"]["protocolVersion"] != 1 or rid != 0:
                raise b.BatchError("WP5_ACP_FIXTURE_INIT_INVALID")
            if scenario == "timeout":
                raise TimeoutError
            if scenario == "malformed":
                return b"not-json\n"
            if scenario == "wrong_id":
                rid = 9
            if scenario == "initialize_error":
                return rpc_frame({"jsonrpc": "2.0", "id": rid, "error": {"code": -32603}})
            result = {"protocolVersion": 2 if scenario == "version_mismatch" else 1,
                      "agentCapabilities": {"promptCapabilities": {"image": True, "audio": True,
                                                                      "embeddedContext": True}}}
        else:
            if request["params"] != {"cwd": str(Path.cwd()), "mcpServers": []} or rid != 1:
                raise b.BatchError("WP5_ACP_FIXTURE_SESSION_INVALID")
            if scenario == "permission_request":
                return rpc_frame({"jsonrpc": "2.0", "id": rid, "method": "session/request_permission"})
            if scenario == "session_error":
                return rpc_frame({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000}})
            result = {"sessionId": "synthetic-session", "models": {"currentModelId": model}}
        return rpc_frame({"jsonrpc": "2.0", "id": rid, "result": result})
    try:
        first = read_frame(peer(rpc_frame({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                       "params": {"protocolVersion": 1, "clientCapabilities": {}}})))
        responses = [first]
        verdict = acp_review(b.json_bytes(responses), model)
        if verdict["phase"] == "INITIALIZED_CANDIDATE":
            second = read_frame(peer(rpc_frame({"jsonrpc": "2.0", "id": 1, "method": "session/new",
                             "params": {"cwd": str(Path.cwd()), "mcpServers": []}})))
            responses.append(second)
            verdict = acp_review(b.json_bytes(responses), model)
        status = verdict["phase"]
    except TimeoutError:
        status = "SYNTHETIC_TIMEOUT"
    except b.BatchError:
        status = "SYNTHETIC_PROTOCOL_BLOCKED"
    return {"status": status, "scenario": scenario, "synthetic_only": True,
            "methods": methods, "real_rpc_requests": 0, "native_mp4_support": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}
