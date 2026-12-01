"""Initial unified WP5 CLI: offline diagnostics, history and approval preview.

There is intentionally no run, resume or automatic input command
until the production execution contracts are integrated and validated.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys

from . import production_controller as p
from . import research_batch as b
from . import transcript_controller as c
from . import transcript_workflow as w
from . import wp5_authorization as g
from . import wp5_automation as a
from . import wp5_observer as observer


def add_parser(commands):
    cmd = commands.add_parser("transcribe", help="WP5 initial offline transcription commands")
    sub = cmd.add_subparsers(dest="wp5_operation", required=True)
    sub.add_parser("doctor")
    observe = sub.add_parser("observe", help="read-only existing AGY terminal capability check")
    observe.add_argument("--hwnd", type=int, required=True)
    observe.add_argument("--window-token", required=True)
    fixture = sub.add_parser("validate")
    fixture.add_argument("--chunks", type=int, default=12)
    for name in ("history", "status", "preview", "approve", "export", "prepare", "pause", "recover", "review", "resume-rate"):
        op = sub.add_parser(name)
        op.add_argument("--root", dest="wp5_root", required=True)
        if name == "pause":
            op.add_argument("--run-id", required=True)
        if name in ("recover", "review", "resume-rate"):
            op.add_argument("--actor", required=True)
            op.add_argument("--reason", required=True)
        if name in ("recover", "review"):
            op.add_argument("--chunk", required=True, type=int)
        if name == "recover":
            op.add_argument("--operator-closed", action="store_true", required=True)
        if name == "review":
            op.add_argument("--confirmed-inactive", action="store_true", required=True)
            op.add_argument("--rate-after", type=int)
        if name in ("status", "export", "recover", "review"):
            op.add_argument("--plan", required=True)
        if name in ("preview", "approve"):
            op.add_argument("--plan", action="append", required=True)
            op.add_argument("--max-total-calls", type=int, required=True)
            op.add_argument("--model-cap", action="append", required=True)
            op.add_argument("--mode", choices=g.MODES, default="MANUAL")
        if name == "approve":
            op.add_argument("--proposal-sha256", required=True)
            op.add_argument("--actor", required=True)
            op.add_argument("--reason", required=True)
            op.add_argument("--confirm-approval", action="store_true", required=True)
        if name == "prepare":
            op.add_argument("--source-root", required=True)
            op.add_argument("--manifest", required=True)
            op.add_argument("--profile", choices=tuple(w.PROFILES), default="efficiency")
            op.add_argument("--model", choices=w.MODELS, default=b.LENGTH_MODEL)
            op.add_argument("--max-calls", type=int, required=True)


def doctor():
    """Existence checks only; do not launch AGY or access GUI."""
    return {"mode": "LOCAL_DISCOVERY_ONLY", "windows": b.is_windows(),
            "agy_found": bool(shutil.which("agy") or shutil.which("agy.cmd")),
            "ffmpeg_found": bool(shutil.which("ffmpeg")),
            "ffprobe_found": bool(shutil.which("ffprobe")),
            "terminal_found": bool(shutil.which("wt.exe")),
            "gui_dependency_found": importlib.util.find_spec("pyautogui") is not None,
            "clipboard_dependency_found": importlib.util.find_spec("pyperclip") is not None,
            "agy_version_verified": False, "actual_ui_observation": "UNKNOWN",
            "auto_capability_verified": False, "live_execution_authorized": False,
            "model_requests": 0}


def dispatch(args):
    try:
        if args.wp5_operation == "doctor":
            result = doctor()
        elif args.wp5_operation == "observe":
            result = observer.observe(args.hwnd, args.window_token)
        elif args.wp5_operation == "validate":
            result = a.validate(args.chunks)
        elif args.wp5_operation == "history":
            result = p.inspect(args.wp5_root)
        elif args.wp5_operation == "status":
            result = w.status(args.wp5_root, args.plan)
        elif args.wp5_operation == "preview":
            result = g.preview(args.wp5_root, args.plan, args.max_total_calls,
                               c.model_caps(args.model_cap), args.mode)
        elif args.wp5_operation == "approve":
            result = g.commit(args.wp5_root, args.plan, args.max_total_calls,
                              c.model_caps(args.model_cap), args.proposal_sha256,
                              actor=args.actor, reason=args.reason, confirmed=args.confirm_approval,
                              mode=args.mode)
        elif args.wp5_operation == "prepare":
            root = b.safe_root(args.wp5_root)
            with c.controller_lock(root):
                plan = w.plan_run(root, args.source_root, args.manifest, args.profile, args.model, args.max_calls)
                result = {"plan": plan, "stage": w.stage(root, plan["plan_id"], args.source_root, args.manifest),
                          "model_requests": 0, "live_execution_authorized": False}
        elif args.wp5_operation == "pause":
            result = p.pause_request(args.wp5_root, args.run_id)
        elif args.wp5_operation == "recover":
            result = p.recover(args.wp5_root, args.plan, args.chunk, actor=args.actor,
                               reason=args.reason, operator_closed=args.operator_closed)
        elif args.wp5_operation == "review":
            result = p.review(args.wp5_root, args.plan, args.chunk, actor=args.actor,
                              reason=args.reason, confirmed_inactive=args.confirmed_inactive,
                              rate_after=args.rate_after)
        elif args.wp5_operation == "resume-rate":
            result = p.resume_rate(args.wp5_root, actor=args.actor, reason=args.reason)
        elif args.wp5_operation == "export":
            result = w.export(args.wp5_root, args.plan)
        else:
            raise b.BatchError("WP5_OFFLINE_OPERATION_REQUIRED")
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError) as exc:
        print("WP5_OFFLINE_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1
