"""Initial unified WP5 CLI: offline diagnostics, history and approval preview.

There is intentionally no run, approve, resume or automatic input command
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


def add_parser(commands):
    cmd = commands.add_parser("transcribe", help="WP5 initial offline transcription commands")
    sub = cmd.add_subparsers(dest="wp5_operation", required=True)
    sub.add_parser("doctor")
    fixture = sub.add_parser("validate")
    fixture.add_argument("--chunks", type=int, default=12)
    for name in ("history", "status", "preview"):
        op = sub.add_parser(name)
        op.add_argument("--root", dest="wp5_root", required=True)
        if name == "status":
            op.add_argument("--plan", required=True)
        if name == "preview":
            op.add_argument("--plan", action="append", required=True)
            op.add_argument("--max-total-calls", type=int, required=True)
            op.add_argument("--model-cap", action="append", required=True)
            op.add_argument("--mode", choices=g.MODES, default="MANUAL")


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
        elif args.wp5_operation == "validate":
            result = a.validate(args.chunks)
        elif args.wp5_operation == "history":
            result = p.inspect(args.wp5_root)
        elif args.wp5_operation == "status":
            result = w.status(args.wp5_root, args.plan)
        elif args.wp5_operation == "preview":
            result = g.preview(args.wp5_root, args.plan, args.max_total_calls,
                               c.model_caps(args.model_cap), args.mode)
        else:
            raise b.BatchError("WP5_OFFLINE_OPERATION_REQUIRED")
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError) as exc:
        print("WP5_OFFLINE_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1
