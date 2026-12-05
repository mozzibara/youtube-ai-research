"""Disabled termination-only hook draft and supplied-evidence reduction.

The documented PreInvocation payload has modelName and lastUserInput, but
no authenticated native MP4 hash or independently verified effort. Never
activate this draft automatically. Even a terminating callback is not a
proof that the installed agent will load or honor it.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys

from . import research_batch as b
from . import wp5_offline_review as review
from . import wp5_structured_observer as s


def terminate_response():
    return {"terminationBehavior": "terminate",
            "injectSteps": [{"errorMessage": {"userMessage": "WP5_DIAGNOSTIC_NO_GENERATION"}}]}


def _matches_path(value, cwd):
    return (isinstance(value, str) and 0 < len(value) <= 4096 and os.path.isabs(value)
            and os.path.normcase(os.path.normpath(value)) ==
            os.path.normcase(os.path.normpath(str(cwd))))


def record(root, workspace, model, raw):
    """Write at most one redacted observation; no trace path is ever opened."""
    root, cwd = s.isolated_workspace(root, workspace)
    review.model_plan(model, b.MODELS.get(model))
    obj = review.strict_json(raw)
    if not isinstance(obj, dict) or obj.get("hookEventName") != "PreInvocation":
        raise b.BatchError("WP5_PREINVOCATION_SHAPE_INVALID")
    paths = obj.get("workspacePaths")
    if (not _matches_path(obj.get("cwd"), cwd) or not isinstance(paths, list)
            or len(paths) != 1 or not _matches_path(paths[0], cwd)):
        raise b.BatchError("WP5_PREINVOCATION_SCOPE_MISMATCH")
    count = obj.get("invocationNum")
    sid = obj.get("conversationId")
    if (type(count) is not int or not 0 <= count <= 100000
            or not isinstance(sid, str) or not 0 < len(sid) <= 256):
        raise b.BatchError("WP5_PREINVOCATION_IDENTITY_INVALID")
    label = obj.get("modelName")
    state = "UNKNOWN"
    if isinstance(label, str) and (label in review.NAMES or label in review.NAMES.values()):
        state = ("LABEL_MATCH_CANDIDATE" if label in (model, review.NAMES[model])
                 else "LABEL_MISMATCH_CANDIDATE")
    text = obj.get("lastUserInput")
    result = {"schema": "wp5_preinvocation_candidate_v1", "requested_model": model,
              "model_label_state": state, "public_prompt_candidate_matches": text == b.PROMPT,
              "first_invocation_candidate": count == 0, "cwd_candidate_matches": True,
              "session_candidate_sha256": b.digest(sid.encode("utf-8")),
              "source_sha256": b.digest(raw), "termination_requested": True,
              "termination_honored": "UNKNOWN", "actual_model": "UNKNOWN",
              "actual_effort": "UNKNOWN", "media_identity": "UNKNOWN",
              "trusted_producer_verified": False, "live_execution_authorized": False,
              "model_requests": 0}
    b.write_once(root, "preinvocation-candidate.json", b.json_bytes(result))
    return result


def draft(root, workspace, model):
    """Emit a disabled hook fragment outside the agent workspace."""
    root, cwd = s.isolated_workspace(root, workspace)
    review.model_plan(model, b.MODELS.get(model))
    repo = Path(__file__).resolve().parents[1]
    identity = {"workspace": cwd.relative_to(root).as_posix(), "model": model,
                "source_module_sha256": b.sha(Path(__file__))}
    key = b.digest(b.json_bytes(identity))
    prefix = Path("wp5-preinvocation-drafts") / key
    script = b.safe_path(root, prefix / "guard.py")
    executable = Path(sys.executable).resolve()
    if any(any(ch in str(path) for ch in '%!&|^<>"\r\n') for path in (executable, script)):
        raise b.BatchError("WP5_PREINVOCATION_COMMAND_PATH_UNSAFE")
    # Constant terminate output is independent of parsing/recording success.
    # Import failures and malformed stdin cannot cause this script to emit allow.
    body = ("import sys\n"
            "try:\n"
            f"    sys.path.insert(0, {str(repo)!r})\n"
            "    from ytresearch.wp5_preinvoke_guard import record\n"
            f"    record({str(root)!r}, {identity['workspace']!r}, {model!r}, "
            "sys.stdin.buffer.read(131073))\n"
            "except Exception:\n"
            "    pass\n"
            "finally:\n"
            f"    sys.stdout.write({b.json_bytes(terminate_response()).decode('utf-8')!r})\n"
            "    sys.stdout.flush()\n")
    fragment = {"wp5-diagnostic-terminate-only": {"enabled": False, "PreInvocation": [
        {"type": "command", "command": f'"{executable}" -I -B "{script}"', "timeout": 5}]}}
    b.write_once(root, prefix / "guard.py", body.encode("utf-8"))
    b.write_once(root, prefix / "hooks-draft.json", b.json_bytes(fragment))
    return {"status": "DISABLED_TERMINATION_ONLY_HOOK_DRAFT_CREATED", "draft_sha256": key,
            "callback_sha256": b.digest(body.encode("utf-8")),
            "hooks_sha256": b.digest(b.json_bytes(fragment)),
            "hook_installed": False, "actual_cli_termination_verified": False,
            "global_settings_changed_by_script": False, "live_execution_authorized": False,
            "model_requests": 0}
