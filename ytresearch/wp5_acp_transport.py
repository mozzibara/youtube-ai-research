"""Real bounded ACP stdio handshake; no generation or settings mutation.

Only initialize and optionally session/new may be sent. The installed server
may use cached credentials/network and write its own logs. No authentication,
tools, prompt, arbitrary command, or provider-usage claim is implemented.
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


def candidate_options(session, model):
    """Read only exact standard selectors; never set an option or assume support."""
    review.model_plan(model, b.MODELS.get(model))
    options = session.get("configOptions")
    values = {}
    for category in ("model", "thought_level"):
        matches = ([o for o in options if isinstance(o, dict) and o.get("category") == category]
                   if isinstance(options, list) and len(options) <= 64 else [])
        if len(matches) != 1 or matches[0].get("type") != "select":
            continue
        val = matches[0].get("currentValue")
        choices = matches[0].get("options")
        if (isinstance(val, str) and isinstance(choices, list) and len(choices) <= 128
                and sum(isinstance(x, dict) and x.get("value") == val for x in choices) == 1):
            values[category] = val
    current = values.get("model")
    model_state = "UNKNOWN"
    if current in review.NAMES or current in review.NAMES.values():
        model_state = ("LABEL_MATCH_CANDIDATE" if current in (model, review.NAMES[model])
                       else "LABEL_MISMATCH_CANDIDATE")
    level = values.get("thought_level")
    effort_state = "UNKNOWN"
    if isinstance(level, str) and level.lower() in {"low", "medium", "high", "extra", "max"}:
        effort_state = ("LABEL_MATCH_CANDIDATE" if level.lower() == b.MODELS[model]
                        else "LABEL_MISMATCH_CANDIDATE")
    legacy = session.get("models")
    if isinstance(legacy, dict) and legacy.get("currentModelId") in review.NAMES:
        old = ("LABEL_MATCH_CANDIDATE" if legacy["currentModelId"] == model
               else "LABEL_MISMATCH_CANDIDATE")
        if model_state == "UNKNOWN" and not isinstance(options, list):
            model_state = old
        elif model_state != "UNKNOWN" and old != model_state:
            model_state = "CONFLICT"
    return {"model_label_state": model_state, "effort_label_state": effort_state,
            "config_options_observed": isinstance(options, list),
            "effective_model": "UNKNOWN", "effective_effort": "UNKNOWN"}


def _receive(stream, rid, notifications):
    while True:
        raw = stream.readline(review.MAX_ARTIFACT + 2)
        if not raw:
            raise b.BatchError("WP5_ACP_EOF")
        obj = s.read_frame(raw)
        if isinstance(obj, dict) and "method" in obj:
            # No server request is answered, including permission and file RPC.
            if (rid != 1 or set(obj) != {"jsonrpc", "method", "params"}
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
            notifications.append((b.digest(sid.encode("utf-8")), kind))
            continue
        s._response(obj, rid)
        return obj


def _exchange(proc, cwd, model, create_session, methods):
    """All sends are constructed internally; caller cannot supply RPC content."""
    responses = []
    notifications = []
    def request(rid, method, params):
        expected = ("initialize", "session/new")
        if rid != len(methods) or method != expected[rid]:
            raise b.BatchError("WP5_ACP_METHOD_FORBIDDEN")
        frame = s.rpc_frame({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        methods.append(method)  # attempted, not proof of complete write
        proc.stdin.write(frame)
        proc.stdin.flush()
        responses.append(_receive(proc.stdout, rid, notifications))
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
    return {"protocol": verdict, "session_options": options,
            "metadata_notifications": len(notifications),
            "metadata_notification_types": sorted({kind for _, kind in notifications})}


def _run_process(command, cwd, model, create_session, *, timeout=TIMEOUT):
    """Internal transport shared by fixed real and fixed synthetic entrypoints."""
    result = queue.Queue(maxsize=1)
    methods = []
    env = dict(os.environ, AGY_CLI_DISABLE_AUTO_UPDATE="true")
    proc = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env, shell=False)
    def worker():
        try:
            result.put(("EXCHANGE_COMPLETE", _exchange(proc, cwd, model, create_session, methods)))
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
            proc.stdin.close()
            proc.stdout.close()
    return {"status": state if stopped and not thread.is_alive() else "WP5_ACP_CLEANUP_UNKNOWN",
            "exchange": evidence, "attempted_methods": list(methods),
            "owned_child_stopped": stopped, "reader_finished": not thread.is_alive(),
            "descendant_cleanup_verified": False, "generation_prompt_sent": False,
            "script_submitted_model_requests": 0, "provider_usage_verified": False,
            "native_mp4_support": "UNKNOWN", "live_execution_authorized": False,
            "model_requests": 0}


def probe(parent, probe_id, model, *, confirmed=False, create_session=False):
    """One explicitly approved no-prompt connection, in a new empty workspace."""
    if confirmed is not True or type(create_session) is not bool:
        raise b.BatchError("WP5_ACP_EXPLICIT_CONNECTION_CONFIRMATION_REQUIRED")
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
    folder = b.safe_path(parent, "acp-" + probe_id)
    folder.mkdir(exist_ok=False)  # exclusive; never reopen a previous attempt
    cwd = folder / "workspace"
    cwd.mkdir(exist_ok=False)
    _, cwd = s.isolated_workspace(folder, "workspace")
    intent = {"schema": "wp5_acp_probe_intent_v1", "probe_id": probe_id,
              "requested_model": model, "create_session": create_session,
              "executable_sha256": b.sha(executable), "no_prompt": True}
    b.write_once(folder, "intent.json", b.json_bytes(intent))
    try:
        # No permission skipping in a metadata-only connection. No auth or model flags.
        out = _run_process([str(executable), "acp", "--sandbox"], cwd, model, create_session)
    except (OSError, subprocess.SubprocessError):
        out = {"status": "WP5_ACP_PROCESS_FAILED_NO_REPLAY", "exchange": None,
               "attempted_methods": [], "owned_child_stopped": False, "reader_finished": False,
               "generation_prompt_sent": False, "script_submitted_model_requests": 0,
               "provider_usage_verified": False, "native_mp4_support": "UNKNOWN",
               "live_execution_authorized": False, "model_requests": 0}
    report = {**out, "schema": "wp5_acp_probe_report_v1", "probe_id": probe_id,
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
    return {"status": "CORRELATED_CANDIDATES_ONLY" if same else "UNRELATED_OR_UNKNOWN",
            "same_session_candidate": bool(same), "model_label_agreement_candidate": bool(match),
            "acp_report_sha256": b.digest(raw), "statusline_slot_sha256": b.digest(candidate_raw),
            "effective_model": "UNKNOWN", "effective_effort": "UNKNOWN",
            "current_input_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}
