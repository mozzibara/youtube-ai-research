"""Bounded ACP stdio handshake and explicitly authorized session selectors.

Only initialize, session/new and at most two declared selector changes may
be sent. The server may use cached credentials/network and write its own logs.
No auth, tools, prompt, arbitrary command or provider-usage claim is implemented.
"""
from __future__ import annotations

import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading

from . import research_batch as b
from . import wp5_offline_review as review
from . import wp5_structured_observer as s

TIMEOUT = 25
MAX_NOTIFICATIONS = 16
SAFE_UPDATES = {"available_commands_update", "config_option_update",
                "current_mode_update", "session_info_update"}
HASH = re.compile(r"[a-f0-9]{64}")
PROBE_ID = re.compile(r"[a-f0-9]{16}")


def _select_values(option):
    choices = option.get("options")
    if not isinstance(choices, list) or not 1 <= len(choices) <= 128:
        return []
    if all(isinstance(x, dict) and "value" in x and "options" not in x for x in choices):
        flat = choices
    elif all(isinstance(x, dict) and "group" in x and "value" not in x
             and isinstance(x.get("options"), list) for x in choices):
        flat = [item for group in choices for item in group["options"]]
    else:
        return []
    if not 1 <= len(flat) <= 128 or any(
            not isinstance(x, dict) or not isinstance(x.get("value"), str)
            or not 0 < len(x["value"]) <= 256 or "options" in x for x in flat):
        return []
    values = [x["value"] for x in flat]
    return values if len(values) == len(set(values)) else []


def candidate_options(session, model):
    """Redacted standard selectors; no setter or account-availability assertion."""
    review.model_plan(model, b.MODELS.get(model))
    if not isinstance(session, dict):
        raise b.BatchError("WP5_ACP_SESSION_INVALID")
    options = session.get("configOptions")
    values, advertised = {}, {}
    for category in ("model", "thought_level"):
        matches = ([o for o in options if isinstance(o, dict) and o.get("category") == category]
                   if isinstance(options, list) and len(options) <= 64 else [])
        if len(matches) != 1 or matches[0].get("type") != "select":
            continue
        val = matches[0].get("currentValue")
        choices = _select_values(matches[0])
        if isinstance(val, str) and val in choices:
            values[category] = val
            advertised[category] = choices
    bases = {m[:-(len(b.MODELS[m])+1)] for m in review.NAMES}
    base = model[:-(len(b.MODELS[model])+1)]
    level = values.get("thought_level")
    effort_state = "UNKNOWN"
    allowed_levels = {"low", "medium", "high", "extra", "max"}
    if isinstance(level, str) and level.lower() in allowed_levels:
        effort_state = ("LABEL_MATCH_CANDIDATE" if level.lower() == b.MODELS[model]
                        else "LABEL_MISMATCH_CANDIDATE")
    current = values.get("model")
    model_state, form = "UNKNOWN", "UNKNOWN"
    if current in review.NAMES or current in review.NAMES.values():
        model_state = ("LABEL_MATCH_CANDIDATE" if current in (model, review.NAMES[model])
                       else "LABEL_MISMATCH_CANDIDATE")
        form = "VARIANT_LABEL_CANDIDATE"
    elif current in bases:
        form = "BASE_LABEL_CANDIDATE"
        if current != base:
            model_state = "LABEL_MISMATCH_CANDIDATE"
        elif effort_state == "LABEL_MATCH_CANDIDATE":
            model_state = "LABEL_MATCH_CANDIDATE"
        elif effort_state == "LABEL_MISMATCH_CANDIDATE":
            model_state = "LABEL_MISMATCH_CANDIDATE"
    legacy = session.get("models")
    if (isinstance(legacy, dict) and isinstance(legacy.get("currentModelId"), str)
            and legacy["currentModelId"] in review.NAMES):
        old = ("LABEL_MATCH_CANDIDATE" if legacy["currentModelId"] == model
               else "LABEL_MISMATCH_CANDIDATE")
        if model_state == "UNKNOWN" and not isinstance(options, list):
            model_state, form = old, "LEGACY_VARIANT_CANDIDATE"
        elif model_state != "UNKNOWN" and old != model_state:
            model_state = "CONFLICT"
    declared = advertised.get("model", [])
    known_current = next((m for m, label in review.NAMES.items() if current in (m, label)), None)
    if current in bases:
        known_current = current
    return {"model_label_state": model_state, "effort_label_state": effort_state,
            "current_known_model_candidate": known_current,
            "current_known_effort_candidate": level.lower() if isinstance(level, str) and level.lower() in allowed_levels else None,
            "model_label_form": form, "config_options_observed": isinstance(options, list),
            "declared_known_variant_candidates": sorted(m for m, label in review.NAMES.items()
                                                          if m in declared or label in declared),
            "declared_known_base_candidates": sorted(bases.intersection(declared)),
            "declared_effort_candidates": sorted({v.lower() for v in advertised.get("thought_level", [])
                                                   if v.lower() in allowed_levels}),
            "declared_options_are_account_availability_proof": False,
            "effective_model": "UNKNOWN", "effective_effort": "UNKNOWN"}


def _receive(stream, rid, notifications, *, selector_session=None, config_updates=None):
    while True:
        raw = stream.readline(review.MAX_ARTIFACT + 2)
        if not raw:
            raise b.BatchError("WP5_ACP_EOF")
        obj = s.read_frame(raw)
        if isinstance(obj, dict) and "method" in obj:
            # No server request is answered, including permission and file RPC.
            if ((rid != 1 and not (rid in (2, 3) and selector_session is not None))
                    or set(obj) != {"jsonrpc", "method", "params"}
                    or obj.get("jsonrpc") != "2.0" or obj["method"] != "session/update"
                    or len(notifications) >= MAX_NOTIFICATIONS):
                raise b.BatchError("WP5_ACP_UNEXPECTED_MESSAGE")
            params = obj["params"]
            if not isinstance(params, dict) or not isinstance(params.get("update"), dict):
                raise b.BatchError("WP5_ACP_UNEXPECTED_MESSAGE")
            sid = params.get("sessionId")
            kind = params["update"].get("sessionUpdate")
            if (not isinstance(sid, str) or not 0 < len(sid) <= 256
                    or not isinstance(kind, str) or kind not in SAFE_UPDATES):
                raise b.BatchError("WP5_ACP_UNEXPECTED_MESSAGE")
            if selector_session is not None and sid != selector_session:
                raise b.BatchError("WP5_ACP_NOTIFICATION_SCOPE_MISMATCH")
            if config_updates is not None and kind == "current_mode_update":
                raise b.BatchError("WP5_ACP_CONFIG_UNRELATED_CHANGE")
            if config_updates is not None and kind == "config_option_update":
                config_updates.append(params["update"].get("configOptions"))
            notifications.append((b.digest(sid.encode("utf-8")), kind))
            continue
        s._response(obj, rid)
        return obj


def _send_metadata(proc, methods, rid, method, params, *, cwd=None, session_id=None,
                   selector=None):
    """One bounded metadata-only send; never send prompt, auth, tool or arbitrary RPC.

    Selectors must already have been validated against the same-session option
    snapshot by the caller. A short write burns the attempt and is not retried.
    """
    if type(rid) is not int or rid != len(methods) or not isinstance(params, dict):
        raise b.BatchError("WP5_ACP_METHOD_FORBIDDEN")
    valid = False
    if rid == 0 and method == "initialize":
        valid = methods == [] and params == {"protocolVersion": 1, "clientCapabilities": {}}
    elif rid == 1 and method == "session/new":
        valid = (methods == ["initialize"] and cwd is not None
                 and params == {"cwd": str(cwd), "mcpServers": []})
    elif rid in (2, 3) and method == "session/set_config_option":
        valid = (methods == ["initialize", "session/new"] + ["session/set_config_option"]*(rid-2)
                 and isinstance(session_id, str) and 0 < len(session_id) <= 256
                 and isinstance(selector, tuple) and len(selector) == 2
                 and all(isinstance(x, str) and 0 < len(x) <= 128 for x in selector)
                 and params == {"sessionId": session_id, "configId": selector[0], "value": selector[1]})
    if not valid:
        raise b.BatchError("WP5_ACP_METHOD_FORBIDDEN")
    frame = s.rpc_frame({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
    methods.append(method)
    written = proc.stdin.write(frame)
    if type(written) is not int or written != len(frame):
        raise b.BatchError("WP5_ACP_METADATA_SHORT_WRITE_NO_REPLAY")
    proc.stdin.flush()


def _exchange(proc, cwd, model, create_session, methods, *, configure=False):
    """All sends are constructed internally; caller cannot supply RPC content."""
    responses = []
    notifications = []
    config_updates = []
    def request(rid, method, params):
        expected = ("initialize", "session/new")
        if rid != len(methods) or method != expected[rid]:
            raise b.BatchError("WP5_ACP_METHOD_FORBIDDEN")
        _send_metadata(proc, methods, rid, method, params, cwd=cwd)
        responses.append(_receive(proc.stdout, rid, notifications,
                                  config_updates=config_updates if configure else None))
        return s.acp_review(b.json_bytes(responses), model)
    verdict = request(0, "initialize", {"protocolVersion": 1, "clientCapabilities": {}})
    options = {"model_label_state": "UNKNOWN", "effort_label_state": "UNKNOWN",
               "config_options_observed": False, "effective_model": "UNKNOWN",
               "effective_effort": "UNKNOWN"}
    if verdict["phase"] == "INITIALIZED_CANDIDATE" and create_session:
        verdict = request(1, "session/new", {"cwd": str(cwd), "mcpServers": []})
        session = s._response(responses[1], 1)
        if session is not None:
            options = candidate_options(session, model)
        if any(sid != verdict["session_candidate_sha256"] for sid, _ in notifications):
            raise b.BatchError("WP5_ACP_NOTIFICATION_SCOPE_MISMATCH")
        if any(kind == "config_option_update" for _, kind in notifications):
            # The initial response alone cannot establish the latest options.
            options.update(model_label_state="UNKNOWN", effort_label_state="UNKNOWN", model_label_form="UNKNOWN",
                           declared_known_variant_candidates=[], declared_known_base_candidates=[],
                           declared_effort_candidates=[], current_known_model_candidate=None,
                           current_known_effort_candidate=None)
    selection = None
    if configure:
        if not create_session or verdict["phase"] != "SESSION_CANDIDATE":
            raise b.BatchError("WP5_ACP_SELECTION_SESSION_REQUIRED")
        from . import wp5_acp_selection as selector
        selection = selector.select(proc, session, model, methods, notifications, config_updates)
        options = selection["final_candidates"]
    return {"protocol": verdict, "session_options": options,
            "selection": selection,
            "metadata_notifications": len(notifications),
            "metadata_notification_types": sorted({kind for _, kind in notifications}),
            "observation_scope": "THROUGH_MATCHED_RESPONSE_ONLY"}


def _run_process(command, cwd, model, create_session, *, timeout=TIMEOUT, configure=False):
    """Internal transport shared by fixed real and fixed synthetic entrypoints."""
    result = queue.Queue(maxsize=1)
    methods = []
    env = dict(os.environ, AGY_CLI_DISABLE_AUTO_UPDATE="true")
    proc = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env, shell=False)
    def worker():
        try:
            result.put(("EXCHANGE_COMPLETE", _exchange(proc, cwd, model, create_session, methods,
                                                       configure=configure)))
        except b.BatchError as exc:
            result.put((b.public_error_code(exc), None))
        except (OSError, ValueError, UnicodeError, TypeError, KeyError, RecursionError):
            result.put(("WP5_ACP_IO_OR_PARSE_FAILED", None))
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    stopped = False
    try:
        try:
            state, evidence = result.get(timeout=timeout)
        except queue.Empty:
            state, evidence = "WP5_ACP_TIMEOUT_NO_REPLAY", None
    finally:
        # Only stop the exact child launched here, never enumerate/kill other AGY.
        try:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=3)
            stopped = True
        except (OSError, subprocess.SubprocessError):
            pass
        thread.join(timeout=2)
        if not thread.is_alive():
            try:
                proc.stdin.close()
                proc.stdout.close()
            except OSError:
                stopped = False
    return {"status": state if stopped and not thread.is_alive() else "WP5_ACP_CLEANUP_UNKNOWN",
            "exchange": evidence, "attempted_methods": list(methods),
            "owned_child_stopped": stopped, "reader_finished": not thread.is_alive(),
            "descendant_cleanup_verified": False, "generation_prompt_sent": False,
            "script_submitted_model_requests": 0, "provider_usage_verified": False,
            "native_mp4_support": "UNKNOWN", "live_execution_authorized": False,
            "model_requests": 0}


def probe(parent, probe_id, model, *, confirmed=False, create_session=False,
          configure=False, confirmed_selection=False, expected_executable_sha256=None):
    """One explicitly approved no-prompt connection, in a new empty workspace."""
    if confirmed is not True or type(create_session) is not bool:
        raise b.BatchError("WP5_ACP_EXPLICIT_CONNECTION_CONFIRMATION_REQUIRED")
    if (type(configure) is not bool or (configure and (create_session is not True
            or confirmed_selection is not True or not isinstance(expected_executable_sha256, str)
            or not HASH.fullmatch(expected_executable_sha256)))):
        raise b.BatchError("WP5_ACP_SELECTION_CONFIRMATION_REQUIRED")
    if not isinstance(probe_id, str) or not PROBE_ID.fullmatch(probe_id):
        raise b.BatchError("WP5_ACP_PROBE_ID_INVALID")
    review.model_plan(model, b.MODELS.get(model))
    parent = b.safe_root(parent)
    # Check production ancestry before any new directory is made.
    if any((p / name).exists() or b._is_symlink_or_junction(p / name)
           for p in (parent, *parent.parents)
           for name in ("wp4-production", "wp4-transcripts", "phase2-batches", "wp4-controller")):
        raise b.BatchError("WP5_ACP_ISOLATED_ROOT_REQUIRED")
    exe = shutil.which("agy")
    if not exe:
        raise b.BatchError("WP5_ACP_NATIVE_EXECUTABLE_REQUIRED")
    executable = Path(exe).resolve()
    if (not executable.is_file() or
            executable.name.lower() != ("agy.exe" if os.name == "nt" else "agy")):
        raise b.BatchError("WP5_ACP_NATIVE_EXECUTABLE_REQUIRED")
    executable_hash = b.sha(executable)
    if configure and executable_hash != expected_executable_sha256:
        raise b.BatchError("WP5_ACP_EXECUTABLE_CHANGED_NO_CONNECTION")
    folder = b.safe_path(parent, ("acp-select-" if configure else "acp-") + probe_id)
    folder.mkdir(exist_ok=False)  # exclusive; never reopen a previous attempt
    cwd = folder / "workspace"
    cwd.mkdir(exist_ok=False)
    _, cwd = s.isolated_workspace(folder, "workspace")
    intent = {"schema": "wp5_acp_probe_intent_v1", "probe_id": probe_id,
              "requested_model": model, "create_session": create_session,
              "executable_sha256": executable_hash, "no_prompt": True}
    if configure:
        intent["selection_confirmed"] = True
        intent["selection_scope"] = "NEW_EMPTY_SESSION_MODEL_AND_THOUGHT_LEVEL_ONLY"
    b.write_once(folder, "intent.json", b.json_bytes(intent))
    try:
        # No permission skipping in a metadata-only connection. No auth or model flags.
        if configure:
            if b.sha(executable) != executable_hash:
                raise b.BatchError("WP5_ACP_EXECUTABLE_CHANGED_NO_CONNECTION")
            out = _run_process([str(executable), "acp", "--sandbox"], cwd, model, create_session,
                               configure=True)
        else:
            out = _run_process([str(executable), "acp", "--sandbox"], cwd, model, create_session)
    except (OSError, subprocess.SubprocessError):
        out = {"status": "WP5_ACP_PROCESS_FAILED_NO_REPLAY", "exchange": None,
               "attempted_methods": [], "owned_child_stopped": False, "reader_finished": False,
               "generation_prompt_sent": False, "script_submitted_model_requests": 0,
               "provider_usage_verified": False, "native_mp4_support": "UNKNOWN",
               "live_execution_authorized": False, "model_requests": 0}
    report = {**out, "schema": "wp5_acp_probe_report_v1", "probe_id": probe_id,
              "selection_requested": configure, "agent_owned_persistence_verified": False,
              "requested_model": model, "intent_sha256": b.digest(b.json_bytes(intent)),
              "synthetic_only": False, "global_settings_changed_by_script": False,
              "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
              "prompt_identity": "UNKNOWN", "media_identity": "UNKNOWN"}
    b.write_once(folder, "report.json", b.json_bytes(report))
    return report


def correlate(root, slot):
    """Join only explicit same-probe Statusline candidates, never authorize live."""
    root, _ = s.isolated_workspace(root, "workspace")
    if type(slot) is not int or not 1 <= slot <= s.MAX_SLOTS:
        raise b.BatchError("WP5_STATUSLINE_SLOT_INVALID")
    raw = b.read_bytes(b.safe_path(root, "report.json"), review.MAX_ARTIFACT)
    report = review.strict_json(raw)
    intent_raw = b.read_bytes(b.safe_path(root, "intent.json"), review.MAX_ARTIFACT)
    intent = review.strict_json(intent_raw)
    if (not isinstance(report, dict) or not isinstance(intent, dict)
            or report.get("schema") != "wp5_acp_probe_report_v1"
            or intent.get("schema") != "wp5_acp_probe_intent_v1"
            or intent.get("no_prompt") is not True
            or report.get("intent_sha256") != b.digest(intent_raw)
            or report.get("probe_id") != intent.get("probe_id")
            or report.get("requested_model") != intent.get("requested_model")
            or report.get("status") != "EXCHANGE_COMPLETE"
            or report.get("live_execution_authorized") is not False
            or report.get("generation_prompt_sent") is not False):
        raise b.BatchError("WP5_ACP_PROBE_EVIDENCE_INVALID")
    exchange = report.get("exchange")
    if not isinstance(exchange, dict) or not isinstance(exchange.get("protocol"), dict):
        raise b.BatchError("WP5_ACP_PROBE_EVIDENCE_INVALID")
    protocol = exchange["protocol"]
    candidate_raw = b.read_bytes(b.safe_path(root, Path("wp5-statusline") / f"{slot:02d}.json"))
    candidate = review.strict_json(candidate_raw)
    if not isinstance(candidate, dict) or candidate.get("schema") != "wp5_statusline_candidate_v1":
        raise b.BatchError("WP5_STATUSLINE_SLOT_INVALID")
    sid = protocol.get("session_candidate_sha256")
    same = (isinstance(sid, str) and HASH.fullmatch(sid) is not None
            and protocol.get("phase") == "SESSION_CANDIDATE"
            and candidate.get("session_candidate_sha256") == sid
            and candidate.get("cwd_candidate_matches") is True
            and candidate.get("requested_model") == report["requested_model"]
            and candidate.get("version_matches") is True
            and candidate.get("live_execution_authorized") is False)
    opts = exchange.get("session_options", {})
    state = opts.get("model_label_state") if isinstance(opts, dict) else None
    label = candidate.get("model_label_state")
    match = same and state == label == "LABEL_MATCH_CANDIDATE"
    effort = same and isinstance(opts, dict) and opts.get("effort_label_state") == "LABEL_MATCH_CANDIDATE" and label == "LABEL_MATCH_CANDIDATE"
    return {"status": "CORRELATED_CANDIDATES_ONLY" if same else "UNRELATED_OR_UNKNOWN",
            "same_session_candidate": bool(same), "model_label_agreement_candidate": bool(match),
            "effort_label_agreement_candidate": bool(effort),
            "acp_report_sha256": b.digest(raw), "statusline_slot_sha256": b.digest(candidate_raw),
            "effective_model": "UNKNOWN", "effective_effort": "UNKNOWN",
            "current_input_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}


MAX_TURN_BYTES = 4 * 1024 * 1024
MAX_TURN_FRAMES = 4096


def review_turn(raw, session_sha256, request_id):
    """Validate supplied private ACP turn bytes, not an execution/settlement API.

    Original bytes are not mutated. Output is (exact joined response, redacted
    summary). A valid terminal frame and JSON only prove structural consistency.
    Tool activity, multiple message identities, unknown updates, and incomplete
    terminal reasons are intentionally blocked rather than repaired.
    """
    if (not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_TURN_BYTES
            or not raw.endswith(b"\n") or raw.count(b"\n") > MAX_TURN_FRAMES
            or not isinstance(session_sha256, str) or not HASH.fullmatch(session_sha256)
            or type(request_id) is not int or not 2 <= request_id <= 64):
        raise b.BatchError("WP5_ACP_TURN_SCOPE_INVALID")
    chunks = []
    message_id = None
    message_id_seen = False
    thoughts = 0
    size = 0
    terminal = False
    frames = raw.split(b"\n")[:-1]
    for frame in frames:
        if terminal:
            raise b.BatchError("WP5_ACP_TURN_TRAILING_FRAME")
        obj = s.read_frame(frame + b"\n")
        if not isinstance(obj, dict):
            raise b.BatchError("WP5_ACP_TURN_INVALID")
        if "method" not in obj:
            result = s._response(obj, request_id)
            if result is None or result.get("stopReason") != "end_turn":
                raise b.BatchError("WP5_ACP_TURN_NONCOMPLETE_NO_RETRY")
            terminal = True
            continue
        if (set(obj) != {"jsonrpc", "method", "params"} or obj["jsonrpc"] != "2.0"
                or obj["method"] != "session/update" or not isinstance(obj["params"], dict)):
            raise b.BatchError("WP5_ACP_TURN_UNEXPECTED_RPC")
        params = obj["params"]
        sid = params.get("sessionId")
        update = params.get("update")
        if (not isinstance(sid, str) or not 0 < len(sid) <= 256
                or b.digest(sid.encode("utf-8")) != session_sha256
                or not isinstance(update, dict)):
            raise b.BatchError("WP5_ACP_TURN_SESSION_MISMATCH")
        kind = update.get("sessionUpdate")
        if kind == "usage_update":
            # Usage notifications are not proof of actual billed requests.
            continue
        if kind not in ("agent_message_chunk", "agent_thought_chunk"):
            raise b.BatchError("WP5_ACP_TURN_UNEXPECTED_UPDATE")
        content = update.get("content")
        if (not isinstance(content, dict) or content.get("type") != "text"
                or not isinstance(content.get("text"), str)):
            raise b.BatchError("WP5_ACP_TURN_CONTENT_INVALID")
        if kind == "agent_thought_chunk":
            thoughts += 1
            continue  # Never append reasoning to transcription.
        mid = update.get("messageId")
        if mid is not None and (not isinstance(mid, str) or not 0 < len(mid) <= 256):
            raise b.BatchError("WP5_ACP_TURN_MESSAGE_ID_INVALID")
        if message_id_seen and mid != message_id:
            raise b.BatchError("WP5_ACP_TURN_MULTIPLE_MESSAGE_IDENTITIES")
        message_id, message_id_seen = mid, True
        text = content["text"].encode("utf-8")
        size += len(text)
        if size > b.MAX_TEXT:
            raise b.BatchError("WP5_ACP_TURN_TEXT_LIMIT")
        chunks.append(text)
    if not terminal or not chunks:
        raise b.BatchError("WP5_ACP_TURN_INCOMPLETE_NO_RETRY")
    joined = b"".join(chunks)
    obj = b.validate_response(joined)
    return joined, {"status": "SUPPLIED_TURN_STRUCTURALLY_VALID",
                    "wire_sha256": b.digest(raw), "response_sha256": b.digest(joined),
                    "frames": len(frames), "message_chunks": len(chunks),
                    "thought_chunks_ignored": thoughts, "terminal_reason": "end_turn",
                    "response_self_report": obj["status"],
                    "session_candidate_sha256": session_sha256,
                    "provider_usage_verified": False, "source_faithfulness_verified": False,
                    "effective_model": "UNKNOWN", "media_identity": "UNKNOWN",
                    "settlement_created": False, "live_execution_authorized": False,
                    "model_requests": 0}
