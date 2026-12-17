"""Opt-in final local capability probe; isolated synthetic media, no submit.

The only interactive action in the diagnostic is operator READY in the
controller. No Enter is sent to AGY by this module. The observer does not
establish provider-side non-use, actual attachment identity or readiness.
"""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import uuid

from . import research_batch as b
from . import wp5_observer as o

TRIAL = "wp5-probe-no-submit"
MARKER = Path("wp5-probe-scope.json")
CANDIDATE_MODELS = ("gemini-4-argon-high", "gemini-4-carbon-high", "gemini-4-neon-high")


def scope_marker(base, plan, model):
    obj = {"schema": "wp5_no_submit_probe_v1", "batch_id": base.name,
           "media_sha256": plan["media_sha256"], "no_submit": True}
    if model != b.LENGTH_MODEL:
        if model not in CANDIDATE_MODELS:
            raise b.BatchError("WP5_PROBE_MODEL_NOT_ALLOWED")
        obj.update(schema="wp5_no_submit_probe_v2", requested_model=model,
                   requested_effort=b.MODELS[model])
    return obj


def verify_scope(root, base, job, plan):
    root = b.safe_root(root)
    if any((p / "wp4-production").exists() or (p / "wp4-transcripts").exists()
           for p in (root, *root.parents)):
        raise b.BatchError("WP5_PROBE_ROOT_NOT_ISOLATED")
    obj = b.parse_json(b.read_bytes(b.safe_path(root, MARKER)))
    if (obj != scope_marker(base, plan, job["model"])
            or plan["trial"] != TRIAL or plan["jobs"] != [job]
            or job["effort"] != b.MODELS[job["model"]] or plan["reference_sha256"] is not None
            or plan["prompt_sha256"] != b.digest(b.PROMPT.encode("utf-8"))
            or b.safe_path(root, base / job["id"] / "claim.json").exists()):
        raise b.BatchError("WP5_PROBE_SCOPE_INVALID")
    return True


def prepare(parent, *, model=None):
    """Generate a local two-second test pattern, not a user video."""
    model = b.LENGTH_MODEL if model is None else model
    if model not in (b.LENGTH_MODEL, *CANDIDATE_MODELS):
        raise b.BatchError("WP5_PROBE_MODEL_NOT_ALLOWED")
    parent = b.safe_root(parent)
    if any((p / "wp4-production").exists() or (p / "wp4-transcripts").exists()
           or (p / "phase2-batches").exists() for p in (parent, *parent.parents)):
        raise b.BatchError("WP5_PROBE_ROOT_NOT_ISOLATED")
    root = parent / ("wp5-probe-" + uuid.uuid4().hex)
    root.mkdir(exist_ok=False)
    root = b.safe_root(root)
    media = root / "synthetic.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n",
                    "-f", "lavfi", "-i", "color=c=black:s=640x360:r=1:d=2",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=16000:duration=2",
                    "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ac", "1", "-ar", "16000", str(media)],
                   capture_output=True, timeout=60, check=True)
    bid = b.prepare(root, media.name, models=[model], trial=TRIAL)
    _, base, plan = b.load_plan(root, bid)
    b.write_once(root, MARKER, b.json_bytes(scope_marker(base, plan, model)))
    verify_scope(root, base, plan["jobs"][0], plan)
    return root, base, plan


def trace_summary(before):
    """Only new session shapes; no output content, no provider usage claim."""
    session = b.session_from_baseline(before)
    if session is None:
        return {"state": "NO_NEW_SESSION_OBSERVED", "user_rows": 0, "model_rows": 0}
    paths = b.scoped_session_candidates(session)
    shapes = [b.safe_trace_shape(b.read_bytes(path, b.MAX_LOG)) for path in paths]
    if not shapes:
        return {"state": "NO_TRACE_OBSERVED", "user_rows": None, "model_rows": None}
    users = sum(x["user_rows"] for x in shapes)
    models = sum(x["model_rows"] for x in shapes)
    if users or models:
        raise b.BatchError("WP5_PROBE_UNEXPECTED_SUBMISSION_EVIDENCE_NO_REPLAY")
    if any(x["invalid_rows"] for x in shapes):
        raise b.BatchError("WP5_PROBE_TRACE_SHAPE_UNKNOWN")
    return {"state": "NO_USER_OR_MODEL_ROWS_OBSERVED", "user_rows": users, "model_rows": models}


def operator_observation(answer):
    """Exact operator declarations are retained separately from automatic evidence."""
    names = ("requested_model_label_visible", "requested_effort_label_visible",
             "full_public_prompt_visible", "one_media_chip_visible", "blocking_dialog_visible")
    if not isinstance(answer, str) or not re.fullmatch(r"[YNU]{5}", answer.strip().upper()):
        return {"state": "UNAVAILABLE", "answers": dict.fromkeys(names, "U")}
    return {"state": "OPERATOR_DECLARATION_ONLY",
            "answers": dict(zip(names, answer.strip().upper()))}


def run(parent, *, confirmed_no_submit=False, inspect_prompt=False, compare_stages=False,
        diagnostic_model=None, operator_review=False):
    if confirmed_no_submit is not True:
        raise b.BatchError("WP5_PROBE_EXPLICIT_NO_SUBMIT_CONFIRMATION_REQUIRED")
    if not b.is_windows():
        raise b.BatchError("WP5_PROBE_WINDOWS_REQUIRED")
    if compare_stages and not inspect_prompt:
        raise b.BatchError("WP5_PROBE_COMPARE_REQUIRES_PROMPT_INSPECTION")
    if diagnostic_model is not None and (not compare_stages or diagnostic_model not in CANDIDATE_MODELS):
        raise b.BatchError("WP5_PROBE_MODEL_NOT_ALLOWED")
    if operator_review and not compare_stages:
        raise b.BatchError("WP5_PROBE_SCOPE_INVALID")
    help_evidence = None
    if compare_stages:
        _, _, help_evidence = b.context_cli_preflight(return_help_evidence=True)
    else:
        b.context_cli_preflight()
    pg, clipboard = b.gui_context()
    if compare_stages:
        from tools.agy_media_probe import windows
        if any(re.search(r"AGY_(?:WP1|MEDIA)_[0-9A-F]+", title) for _, title, _ in windows(pg)):
            raise b.BatchError("WP5_PROBE_EXISTING_MANAGED_WINDOW")
    root, base, plan = (prepare(parent, model=diagnostic_model) if diagnostic_model is not None
                        else prepare(parent))
    job = plan["jobs"][0]
    before = b.persist_session_baseline(root, base / job["id"])
    observations = {}

    def phase(name, hwnd, title):
        from tools.agy_media_probe import windows
        managed = [(h, t) for h, t, _ in windows(pg)
                   if re.search(r"AGY_(?:WP1|MEDIA)_[0-9A-F]+", t)]
        if managed != [(hwnd, title)]:
            raise b.BatchError("WP5_PROBE_MANAGED_WINDOW_AMBIGUOUS")
        result = o.observe(hwnd, title, inspect_prompt=True)
        process = o.process_candidates(title)
        later = o.window_state(hwnd, title)
        if result["terminal_window_identity_sha256"] != later["terminal_window_identity_sha256"]:
            raise b.BatchError("WP5_OBSERVER_WINDOW_IDENTITY_CHANGED")
        result["foreground_stable_during_probe"] = (result["foreground_stable_during_probe"]
                                                      and later["foreground_matches"])
        result["process_candidates"] = process
        b.write_once(root, Path(name + "-observation.json"), b.json_bytes(result))
        observations[name] = result
        if process is not None and (process["launcher_candidates"] > 1
                                    or process["named_agy_processes"] > 1):
            raise b.BatchError("WP5_PROBE_MULTIPLE_PROCESS_CANDIDATES")
        return result

    options = {"diagnostic_ready_observer": lambda h, t: phase("ready", h, t)} if compare_stages else {}
    hwnd, title = b.stage_window(root, base, job, plan, pg, clipboard,
                                 return_identity=True, diagnostic_only=True, **options)
    # The existing staging path uses clipboard and file-drop only.
    # No Enter, focus change or further paste is performed here.
    observed = None
    operator = None
    try:
        observed = (phase("staged", hwnd, title) if compare_stages else
                    o.observe(hwnd, title, inspect_prompt=inspect_prompt))
        if operator_review:
            print("Inspect the staged AGY window without typing or clicking its input.")
            print("Return to THIS controller. Enter exactly five Y/N/U letters in order:")
            print("1 requested model label 2 requested effort label 3 full prompt")
            print("4 exactly one media chip 5 blocking dialog visible. U=unknown.")
            print("Never press Enter in the AGY window. This is only an operator declaration.", flush=True)
            operator = operator_observation(input("Controller observation [e.g. UUUUU]: "))
            b.write_once(root, Path("operator-observation.json"), b.json_bytes(operator))
    finally:
        close = b.close_pilot_window(pg, hwnd, title)
        if close not in ("CLOSED", "ALREADY_CLOSED"):
            raise b.BatchError("WP5_PROBE_MANUAL_CLOSE_REQUIRED")
    traces = trace_summary(before)
    report = {"schema": "wp5_no_submit_capability_report_v1",
              "status": "CAPABILITY_PROBE_COMPLETE_NOT_AUTOMATION_APPROVAL",
              "observation": observed, "trace_summary": traces,
              "requested_model": job["model"], "requested_effort": job["effort"],
              "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN",
              "model_availability": "UNKNOWN",
              "window_close_status": close, "script_submitted_model_requests": 0,
              "provider_usage_verified": False, "model_requests": None,
              "auto_capability_verified": False, "assisted_capability_verified": False,
              "live_execution_authorized": False}
    if compare_stages:
        report.update(diagnostic_id=root.name, model_help_evidence=help_evidence,
                      ready_observation=observations["ready"],
                      stage_comparison=o.compare_stages(observations["ready"], observed))
    if operator_review:
        report["operator_observation"] = operator
    b.write_once(root, Path("capability-report.json"), b.json_bytes(report))
    return report
