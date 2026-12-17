"""Unified WP5 CLI; live MANUAL dispatch is quarantined pending model evidence.

Read-only diagnostics never launch AGY except explicitly confirmed metadata,
no-submit GUI or ACP connection probes. AUTO and ASSISTED remain unavailable.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import subprocess

from . import production_controller as p
from . import research_batch as b
from . import transcript_controller as c
from . import transcript_workflow as w
from . import wp5_authorization as g
from . import wp5_automation as a
from . import wp5_observer as observer
from . import wp5_lock_recovery as locks
from . import wp5_capability_probe as probe
from . import wp5_conpty as conpty
from . import wp5_offline_review as offline_review
from . import wp6_workspace as workspace
from . import wp5_structured_observer as structured
from . import wp6_acquisition as acquisition
from . import wp5_acp_transport as acp_transport
from . import wp5_final_preflight as final_preflight
from . import wp5_release_acceptance as release
from . import wp5_preinvoke_guard as preinvoke
from . import wp5_observation_contract as observation_contract
from . import wp5_stopped_attempt as stopped_attempt
from . import wp5_transport_contract as transport_contract
from . import wp5_transport_rehearsal as transport_rehearsal
from . import wp5_native_rehearsal as native_rehearsal


def add_parser(commands):
    cmd = commands.add_parser("transcribe", help="WP5 initial offline transcription commands")
    sub = cmd.add_subparsers(dest="wp5_operation", required=True)
    health = sub.add_parser("doctor")
    health.add_argument("--check-agy-cli", action="store_true")
    observe = sub.add_parser("observe", help="read-only existing AGY terminal capability check")
    observe.add_argument("--hwnd", type=int, required=True)
    observe.add_argument("--window-token", required=True)
    observe.add_argument("--inspect-prompt", action="store_true")
    diagnostic = sub.add_parser("probe", help="isolated no-submit AGY capability diagnostic")
    diagnostic.add_argument("--diagnostic-parent", required=True)
    diagnostic.add_argument("--confirm-no-submit", action="store_true", required=True)
    diagnostic.add_argument("--inspect-prompt", action="store_true")
    combined = sub.add_parser("verify-local", help="single isolated Windows differential no-submit check")
    combined.add_argument("--root", dest="wp5_root", required=True)
    combined.add_argument("--plan", required=True)
    combined.add_argument("--diagnostic-parent", required=True)
    combined.add_argument("--confirm-no-submit", action="store_true", required=True)
    combined.add_argument("--diagnostic-model", choices=probe.CANDIDATE_MODELS)
    combined.add_argument("--operator-review", action="store_true")
    combined.add_argument("--include-conpty", action="store_true")
    review = sub.add_parser("offline-review", help="review supplied evidence without starting AGY")
    review.add_argument("--report")
    review.add_argument("--catalog")
    review.add_argument("--statusline")
    review.add_argument("--model", choices=tuple(offline_review.NAMES))
    statusline = sub.add_parser("statusline-capture", help="bounded stdin candidate sink, no AGY launch")
    statusline.add_argument("--diagnostic-root", required=True)
    statusline.add_argument("--workspace", required=True)
    statusline.add_argument("--slot", type=int, required=True)
    statusline.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    acp = sub.add_parser("acp-review", help="review supplied ACP v1 initialization/session responses")
    acp.add_argument("--artifact", required=True)
    acp.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    draft = sub.add_parser("statusline-draft")
    draft.add_argument("--diagnostic-root", required=True)
    draft.add_argument("--workspace", required=True)
    draft.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    fixture_acp = sub.add_parser("acp-fixture")
    fixture_acp.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    fixture_acp.add_argument("--scenario", default="success")
    handshake = sub.add_parser("acp-probe", help="explicit no-prompt ACP connection; may use cached credentials")
    handshake.add_argument("--diagnostic-parent", required=True)
    handshake.add_argument("--probe-id", required=True)
    handshake.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    handshake.add_argument("--confirm-connect-no-prompt", action="store_true", required=True)
    handshake.add_argument("--create-session", action="store_true")
    selector = sub.add_parser("acp-select-probe", help="explicit empty-session model/effort selection, no prompt")
    selector.add_argument("--diagnostic-parent", required=True)
    selector.add_argument("--probe-id", required=True)
    selector.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    selector.add_argument("--expected-executable-sha256", required=True)
    selector.add_argument("--confirm-select-no-prompt", action="store_true", required=True)
    final = sub.add_parser("final-no-submit-preflight", help="historical input and supplied selector evidence; no dispatch")
    final.add_argument("--root", dest="wp5_root", required=True)
    final.add_argument("--plan", required=True)
    final.add_argument("--chunk", type=int, required=True)
    final.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    final.add_argument("--selection-report", required=True)
    preparation = sub.add_parser("release-observation-preflight", help="offline candidate fusion; no launch or authority")
    preparation.add_argument("--root", dest="wp5_root", required=True)
    preparation.add_argument("--plan", required=True)
    preparation.add_argument("--chunk", type=int, default=1)
    preparation.add_argument("--acp-report")
    preparation.add_argument("--conpty-report")
    preparation.add_argument("--uia-observation")
    transport = sub.add_parser("transport-preflight", help="read-only exact input and historical ACP evidence review")
    transport.add_argument("--root", dest="wp5_root", required=True)
    transport.add_argument("--plan", required=True)
    transport.add_argument("--expected-executable-sha256", required=True)
    transport.add_argument("--selection-report")
    transport.add_argument("--selection-report-sha256")
    transport.add_argument("--conpty-report")
    transport.add_argument("--uia-observation")
    rehearsal = sub.add_parser("transport-rehearsal", help="fixed in-memory synthetic peer only")
    rehearsal.add_argument("--scenario", choices=transport_rehearsal.SCENARIOS, default="success")
    native = sub.add_parser("native-rehearsal", help="fixed Python child and disposable synthetic journal only")
    native.add_argument("--chunks", type=int, default=3)
    native.add_argument("--fault", choices=conpty.FAULT_SCENARIOS)
    native.add_argument("--fault-chunk", type=int)
    for name in ("release-stopped-audit", "release-stopped-review"):
        op = sub.add_parser(name, help="preserve stopped experiment; no replay or refund")
        op.add_argument("--root", dest="wp5_root", required=True)
        op.add_argument("--contract", required=True)
        op.add_argument("--contract-sha256", required=True)
        op.add_argument("--run-id", required=True)
        if name == "release-stopped-review":
            op.add_argument("--audit-sha256", required=True)
            op.add_argument("--actor", required=True)
            op.add_argument("--reason", required=True)
            op.add_argument("--confirm-inactive", action="store_true", required=True)
    clone = sub.add_parser("release-stage-exact", help="reuse exact historical 300s media in NEW Carbon plan")
    clone.add_argument("--root", dest="wp5_root", required=True)
    clone.add_argument("--historical-plan", required=True)
    clone.add_argument("--expected-media-sha256", required=True)
    release_preview = sub.add_parser("release-preview", help="one/two 300s acceptance slots, no approval")
    release_preview.add_argument("--root", dest="wp5_root", required=True)
    release_preview.add_argument("--plan", action="append", required=True)
    release_preview.add_argument("--expected-executable-sha256", required=True)
    release_preview.add_argument("--experimental-one-shot", action="store_true",
                                 help="one exact historical clone; unverified provider/media experiment only")
    release_audit = sub.add_parser("release-audit", help="read-only bounded release verdict")
    release_audit.add_argument("--root", dest="wp5_root", required=True)
    release_audit.add_argument("--contract", required=True)
    release_audit.add_argument("--contract-sha256", required=True)
    release_audit.add_argument("--reviews")
    release_audit.add_argument("--bundles")
    for name in ("release-approval-preview", "release-approve", "release-run-step"):
        step = sub.add_parser(name, help="bounded manual release contract; existing live fence remains mandatory")
        step.add_argument("--root", dest="wp5_root", required=True)
        step.add_argument("--plan", required=True)
        step.add_argument("--contract", required=True)
        step.add_argument("--contract-sha256", required=True)
        step.add_argument("--reviews")
        step.add_argument("--bundles")
        if name in ("release-approve", "release-run-step"):
            step.add_argument("--acknowledge-unverified-provider-media", action="store_true",
                              help="explicit one-shot experimental risk consent; not provider proof")
        if name == "release-approve":
            step.add_argument("--proposal-sha256", required=True)
            step.add_argument("--actor", required=True)
            step.add_argument("--reason", required=True)
            step.add_argument("--confirm-approval", action="store_true", required=True)
        if name == "release-run-step":
            step.add_argument("--policy-sha256", required=True)
            step.add_argument("--authorize-live", action="store_true", required=True)
    join = sub.add_parser("acp-correlate", help="compare same-probe Statusline candidates only")
    join.add_argument("--diagnostic-root", required=True)
    join.add_argument("--slot", type=int, required=True)
    turn = sub.add_parser("acp-turn-review", help="read-only supplied ACP turn structural validation")
    turn.add_argument("--artifact", required=True)
    turn.add_argument("--session-sha256", required=True)
    turn.add_argument("--request-id", type=int, required=True)
    hook = sub.add_parser("preinvoke-draft", help="disabled termination-only hook fragment, never install")
    hook.add_argument("--diagnostic-root", required=True)
    hook.add_argument("--workspace", required=True)
    hook.add_argument("--model", choices=tuple(offline_review.NAMES), required=True)
    download_plan = sub.add_parser("workspace-acquisition-plan")
    download_plan.add_argument("--root", dest="wp5_root", required=True)
    download_plan.add_argument("--video", required=True)
    download = sub.add_parser("workspace-acquire", help="explicit non-model network download")
    download.add_argument("--root", dest="wp5_root", required=True)
    download.add_argument("--acquisition-sha256", required=True)
    download.add_argument("--confirm-download", action="store_true")
    product = sub.add_parser("workspace-plan", help="offline local/cached input and physical plan")
    product.add_argument("--root", dest="wp5_root", required=True)
    product.add_argument("--source-root", required=True)
    inputs = product.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--video", help="YouTube ID or URL, cached manifest required")
    inputs.add_argument("--local-media", help="relative MP4 within private source root")
    product.add_argument("--manifest")
    product.add_argument("--use-cache", action="store_true")
    product.add_argument("--profile", choices=tuple(w.PROFILES), default="efficiency")
    product.add_argument("--model", choices=w.MODELS, default=b.LENGTH_MODEL)
    product.add_argument("--max-calls", type=int)
    product.add_argument("--stage-media", action="store_true")
    for name in ("workspace-status", "workspace-export", "workspace-batch-status"):
        op = sub.add_parser(name)
        op.add_argument("--root", dest="wp5_root", required=True)
        if name == "workspace-batch-status":
            op.add_argument("--plan", action="append", required=True)
        else:
            op.add_argument("--plan", required=True)
    for name in ("workspace-verify-export", "workspace-progress", "workspace-queue", "workspace-queue-status"):
        op = sub.add_parser(name)
        op.add_argument("--root", dest="wp5_root", required=True)
        if name == "workspace-verify-export":
            op.add_argument("--plan", required=True)
            op.add_argument("--bundle-sha256", required=True)
        elif name == "workspace-progress":
            op.add_argument("--run-id", required=True)
        elif name == "workspace-queue":
            op.add_argument("--plan", action="append", required=True)
        else:
            op.add_argument("--queue-sha256", required=True)
    fixture = sub.add_parser("validate")
    fixture.add_argument("--chunks", type=int, default=12)
    for name in ("history", "status", "preview", "approve", "export", "prepare", "pause", "recover", "review", "resume-rate", "run", "resume", "acceptance", "stop", "lock-status", "lock-release", "close-approval", "reuse"):
        op = sub.add_parser(name)
        op.add_argument("--root", dest="wp5_root", required=True)
        if name in ("pause", "stop"):
            op.add_argument("--run-id", required=True)
        if name == "close-approval":
            op.add_argument("--policy-sha256", required=True)
            op.add_argument("--actor", required=True)
            op.add_argument("--reason", required=True)
            op.add_argument("--confirm-close", action="store_true", required=True)
        if name == "lock-release":
            op.add_argument("--lock-sha256", required=True)
            op.add_argument("--actor", required=True)
            op.add_argument("--reason", required=True)
            op.add_argument("--local-owner-confirmed", action="store_true", required=True)
            op.add_argument("--sessions-inactive-confirmed", action="store_true", required=True)
        if name in ("recover", "review", "resume-rate"):
            op.add_argument("--actor", required=True)
            op.add_argument("--reason", required=True)
        if name in ("recover", "review"):
            op.add_argument("--chunk", required=True, type=int)
        if name == "recover":
            op.add_argument("--operator-closed", action="store_true", required=True)
            op.add_argument("--same-session-confirmed", action="store_true")
        if name == "review":
            op.add_argument("--confirmed-inactive", action="store_true", required=True)
            op.add_argument("--rate-after", type=int)
        if name in ("run", "resume"):
            op.add_argument("--policy-sha256", required=True)
            op.add_argument("--max-new-calls", type=int, required=True)
            op.add_argument("--mode", choices=("MANUAL",), required=True)
            op.add_argument("--authorize-live", action="store_true", required=True)
        if name == "acceptance":
            op.add_argument("--chunks", type=int, default=12)
            op.add_argument("--check-agy-cli", action="store_true")
            op.add_argument("--hwnd", type=int)
            op.add_argument("--window-token")
            op.add_argument("--inspect-prompt", action="store_true")
        if name in ("status", "export", "recover", "review", "run", "resume", "acceptance", "reuse"):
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


def doctor(check_agy_cli=False):
    """Default discovery only; optional bounded version/help checks, no model."""
    help_evidence = None
    if check_agy_cli:
        _, _, help_evidence = b.context_cli_preflight(return_help_evidence=True)
    return {"mode": "LOCAL_DISCOVERY_ONLY", "windows": b.is_windows(),
            "agy_found": bool(shutil.which("agy") or shutil.which("agy.cmd")),
            "ffmpeg_found": bool(shutil.which("ffmpeg")),
            "ffprobe_found": bool(shutil.which("ffprobe")),
            "terminal_found": bool(shutil.which("wt.exe")),
            "gui_dependency_found": importlib.util.find_spec("pyautogui") is not None,
            "clipboard_dependency_found": importlib.util.find_spec("pyperclip") is not None,
            "agy_version_verified": bool(check_agy_cli), "actual_ui_observation": "UNKNOWN",
            "live_model_gate": "BLOCKED_NO_TRUSTED_MODEL_EVIDENCE",
            "model_availability": "UNKNOWN", "model_help_evidence": help_evidence,
            "auto_capability_verified": False, "live_execution_authorized": False,
            "model_requests": 0}


def acceptance(root, pid, chunks, *, check_agy_cli=False, hwnd=None,
               window_token=None, inspect_prompt=False):
    """No-call local archive compatibility and isolated rehearsal check.

    Not a WP5 live/GUI acceptance result. No approval or reservation is created.
    """
    if (hwnd is None) != (window_token is None) or (inspect_prompt and hwnd is None):
        raise b.BatchError("WP5_ACCEPTANCE_OBSERVER_SCOPE_REQUIRED")
    history = p.inspect(root)
    workflow = w.status(root, pid)
    if (history["blocked_attempts"] or history["global_rate_paused"]
            or not workflow["all_chunks_complete_self_report"]):
        raise b.BatchError("WP5_ACCEPTANCE_ARCHIVE_NOT_SETTLED")
    rehearsal = a.validate(chunks)
    if (rehearsal["status"] != "COMPLETE" or rehearsal["settled_chunks"] != chunks
            or rehearsal["model_requests"] != 0):
        raise b.BatchError("WP5_ACCEPTANCE_REHEARSAL_FAILED")
    observed = observer.observe(hwnd, window_token, inspect_prompt=inspect_prompt) if hwnd is not None else None
    return {"status": "LOCAL_ARCHIVE_AND_REHEARSAL_PASS", "history": history,
            "archive": workflow, "rehearsal": rehearsal, "environment": doctor(check_agy_cli),
            "window_capability_observation": observed,
            "actual_ui_observation": "UNKNOWN", "auto_capability_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def verify_local(root, pid, parent, *, confirmed_no_submit=False, diagnostic_model=None,
                 operator_review=False, include_conpty=False):
    """One new diagnostic window, no approval, no model submission."""
    if confirmed_no_submit is not True:
        raise b.BatchError("WP5_PROBE_EXPLICIT_NO_SUBMIT_CONFIRMATION_REQUIRED")
    root = b.safe_root(root)
    parent = b.safe_root(parent)
    if root == parent or root in parent.parents or parent in root.parents:
        raise b.BatchError("WP5_PROBE_ROOT_NOT_ISOLATED")
    history = p.inspect(root)
    workflow = w.status(root, pid)
    if (history["blocked_attempts"] or history["global_rate_paused"]
            or not workflow["all_chunks_complete_self_report"]):
        raise b.BatchError("WP5_ACCEPTANCE_ARCHIVE_NOT_SETTLED")
    # Existing immutable reports may be materialized by inspect/status;
    # no approval, claim, reservation or response is changed.
    options = {}
    if diagnostic_model is not None:
        options["diagnostic_model"] = diagnostic_model
    if operator_review:
        options["operator_review"] = True
    native = None
    try:
        if include_conpty:
            native = conpty.smoke()
        report = probe.run(parent, confirmed_no_submit=True, inspect_prompt=True,
                           compare_stages=True, **options)
    finally:
        if p.inspect(root) != history or w.status(root, pid) != workflow:
            raise b.BatchError("WP5_LOCAL_HISTORY_CHANGED")
    diagnostic_id = report.get("diagnostic_id")
    if not isinstance(diagnostic_id, str) or not re.fullmatch(r"wp5-probe-[a-f0-9]{32}", diagnostic_id):
        raise b.BatchError("WP5_PROBE_SCOPE_INVALID")
    result = {"status": "LOCAL_DIFFERENTIAL_DIAGNOSTIC_COMPLETE_NOT_LIVE_APPROVAL",
              "production_history_unchanged": True, "history_sha256": b.digest(b.json_bytes(history)),
              "archive_status_sha256": b.digest(b.json_bytes(workflow)),
              "consumed_or_reserved": history["consumed_or_reserved"],
              "cumulative_consumed_or_reserved": history["cumulative_consumed_or_reserved"],
              "remaining_calls": history["remaining_calls"],
              "diagnostic": report, "new_approval_created": False,
              "script_submitted_model_requests": 0, "provider_usage_verified": False,
              "model_requests": None, "auto_capability_verified": False,
              "assisted_capability_verified": False, "live_execution_authorized": False}
    if include_conpty:
        result["conpty_synthetic_transport"] = native
    b.write_once(parent, Path(diagnostic_id) / "combined-verification.json", b.json_bytes(result))
    return result


def dispatch(args):
    try:
        if args.wp5_operation == "doctor":
            result = doctor(args.check_agy_cli)
        elif args.wp5_operation == "observe":
            result = observer.observe(args.hwnd, args.window_token, inspect_prompt=args.inspect_prompt)
        elif args.wp5_operation == "probe":
            result = probe.run(args.diagnostic_parent, confirmed_no_submit=args.confirm_no_submit,
                               inspect_prompt=args.inspect_prompt)
        elif args.wp5_operation == "verify-local":
            result = verify_local(args.wp5_root, args.plan, args.diagnostic_parent,
                                  confirmed_no_submit=args.confirm_no_submit,
                                  diagnostic_model=args.diagnostic_model,
                                  operator_review=args.operator_review,
                                  include_conpty=args.include_conpty)
        elif args.wp5_operation == "offline-review":
            result = offline_review.review(report=args.report, catalog=args.catalog,
                                           statusline=args.statusline, model=args.model)
        elif args.wp5_operation == "statusline-capture":
            result = structured.capture_stdin(args.diagnostic_root, args.workspace, args.slot, args.model)
        elif args.wp5_operation == "acp-review":
            result = structured.acp_review(offline_review.read_artifact(args.artifact), args.model)
        elif args.wp5_operation == "statusline-draft":
            result = structured.callback_draft(args.diagnostic_root, args.workspace, args.model)
        elif args.wp5_operation == "acp-fixture":
            result = structured.synthetic_exchange(args.model, args.scenario)
        elif args.wp5_operation == "acp-probe":
            result = acp_transport.probe(args.diagnostic_parent, args.probe_id, args.model,
                                         confirmed=args.confirm_connect_no_prompt, create_session=args.create_session)
        elif args.wp5_operation == "acp-select-probe":
            result = acp_transport.probe(args.diagnostic_parent, args.probe_id, args.model,
                                         confirmed=args.confirm_select_no_prompt, create_session=True,
                                         configure=True, confirmed_selection=args.confirm_select_no_prompt,
                                         expected_executable_sha256=args.expected_executable_sha256)
        elif args.wp5_operation == "final-no-submit-preflight":
            result = final_preflight.assess(args.wp5_root, args.plan, args.chunk, args.model,
                                            offline_review.strict_json(offline_review.read_artifact(args.selection_report)))
        elif args.wp5_operation == "release-observation-preflight":
            def candidate_file(path):
                return offline_review.strict_json(offline_review.read_artifact(path)) if path else None
            result = observation_contract.prepare(args.wp5_root, args.plan, args.chunk,
                                                  acp_report=candidate_file(args.acp_report),
                                                  conpty_report=candidate_file(args.conpty_report),
                                                  uia_observation=candidate_file(args.uia_observation))
        elif args.wp5_operation == "transport-preflight":
            def artifact(path):
                return offline_review.read_artifact(path) if path else None
            def candidate(path):
                return offline_review.strict_json(artifact(path)) if path else None
            result = transport_contract.preflight(args.wp5_root, args.plan, args.expected_executable_sha256,
                                                  selection_raw=artifact(args.selection_report),
                                                  selection_sha=args.selection_report_sha256,
                                                  conpty_report=candidate(args.conpty_report),
                                                  uia_observation=candidate(args.uia_observation))
        elif args.wp5_operation == "transport-rehearsal":
            result = transport_rehearsal.rehearse(args.scenario)
        elif args.wp5_operation == "native-rehearsal":
            result = native_rehearsal.rehearse(args.chunks, fault=args.fault, fault_chunk=args.fault_chunk)
        elif args.wp5_operation in ("release-stopped-audit", "release-stopped-review"):
            contract = offline_review.strict_json(offline_review.read_artifact(args.contract))
            if args.wp5_operation == "release-stopped-audit":
                result = stopped_attempt.audit(args.wp5_root, contract, args.contract_sha256, args.run_id)
            else:
                result = stopped_attempt.review(args.wp5_root, contract, args.contract_sha256, args.run_id,
                                                args.audit_sha256, actor=args.actor, reason=args.reason,
                                                confirmed_inactive=args.confirm_inactive)
        elif args.wp5_operation == "release-stage-exact":
            result = release.clone_300s(args.wp5_root, args.historical_plan, args.expected_media_sha256)
        elif args.wp5_operation == "release-preview":
            result = release.preview(args.wp5_root, args.plan, args.expected_executable_sha256,
                                     experimental_one_shot=args.experimental_one_shot)
        elif args.wp5_operation == "release-audit":
            def supplied(path):
                return offline_review.strict_json(offline_review.read_artifact(path)) if path else None
            result = release.audit(args.wp5_root, supplied(args.contract), args.contract_sha256,
                                   reviews=supplied(args.reviews), bundles=supplied(args.bundles))
        elif args.wp5_operation in ("release-approval-preview", "release-approve", "release-run-step"):
            def read_supplied(path):
                return offline_review.strict_json(offline_review.read_artifact(path))
            scope = {"contract": read_supplied(args.contract), "contract_sha256": args.contract_sha256,
                     "reviews": read_supplied(args.reviews) if args.reviews else [],
                     "bundles": read_supplied(args.bundles) if args.bundles else {}}
            if args.wp5_operation == "release-approval-preview":
                result = release.approval_preview(args.wp5_root, scope, args.plan)
            elif args.wp5_operation == "release-approve":
                result = g.commit(args.wp5_root, [args.plan], 1, {release.MODEL: 1}, args.proposal_sha256,
                                  actor=args.actor, reason=args.reason, confirmed=args.confirm_approval,
                                  release_scope=scope,
                                  experiment_acknowledged=args.acknowledge_unverified_provider_media)
            else:
                result = p.run(args.wp5_root, args.plan, args.policy_sha256, 1,
                               authorized=args.authorize_live, release_scope=scope,
                               experiment_acknowledged=args.acknowledge_unverified_provider_media)
        elif args.wp5_operation == "acp-correlate":
            result = acp_transport.correlate(args.diagnostic_root, args.slot)
        elif args.wp5_operation == "acp-turn-review":
            _, result = acp_transport.review_turn(b.read_bytes(Path(args.artifact), acp_transport.MAX_TURN_BYTES),
                                                  args.session_sha256, args.request_id)
        elif args.wp5_operation == "preinvoke-draft":
            result = preinvoke.draft(args.diagnostic_root, args.workspace, args.model)
        elif args.wp5_operation == "workspace-acquisition-plan":
            result = acquisition.plan(args.wp5_root, args.video)
        elif args.wp5_operation == "workspace-acquire":
            result = acquisition.acquire(args.wp5_root, args.acquisition_sha256, confirmed=args.confirm_download)
        elif args.wp5_operation == "workspace-plan":
            result = workspace.prepare(args.wp5_root, args.source_root, video=args.video,
                                       local_media=args.local_media, manifest=args.manifest,
                                       profile=args.profile, model=args.model, max_calls=args.max_calls,
                                       stage_media=args.stage_media, use_cache=args.use_cache)
        elif args.wp5_operation == "workspace-status":
            result = workspace.status(args.wp5_root, args.plan)
        elif args.wp5_operation == "workspace-batch-status":
            result = workspace.batch_status(args.wp5_root, args.plan)
        elif args.wp5_operation == "workspace-export":
            result = workspace.export(args.wp5_root, args.plan)
        elif args.wp5_operation == "workspace-verify-export":
            result = workspace.verify_export(args.wp5_root, args.plan, args.bundle_sha256)
        elif args.wp5_operation == "workspace-progress":
            result = workspace.progress(args.wp5_root, args.run_id)
        elif args.wp5_operation == "workspace-queue":
            result = workspace.queue_plan(args.wp5_root, args.plan)
        elif args.wp5_operation == "workspace-queue-status":
            result = workspace.queue_status(args.wp5_root, args.queue_sha256)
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
                result = {"plan": plan, "stage": w.stage(root, plan["plan_id"], args.source_root, args.manifest, controller_locked=True),
                          "model_requests": 0, "live_execution_authorized": False}
        elif args.wp5_operation == "reuse":
            result = p.reuse_completed(args.wp5_root, args.plan)
        elif args.wp5_operation == "close-approval":
            result = p.close_approval(args.wp5_root, args.policy_sha256, actor=args.actor,
                                      reason=args.reason, confirmed=args.confirm_close)
        elif args.wp5_operation == "pause":
            result = p.pause_request(args.wp5_root, args.run_id)
        elif args.wp5_operation == "stop":
            result = p.emergency_request(args.wp5_root, args.run_id)
        elif args.wp5_operation == "lock-status":
            result = locks.inspect(args.wp5_root)
        elif args.wp5_operation == "lock-release":
            result = locks.release(args.wp5_root, args.lock_sha256, actor=args.actor,
                                   reason=args.reason, local_owner_confirmed=args.local_owner_confirmed,
                                   sessions_inactive_confirmed=args.sessions_inactive_confirmed)
        elif args.wp5_operation == "acceptance":
            result = acceptance(args.wp5_root, args.plan, args.chunks, check_agy_cli=args.check_agy_cli,
                                hwnd=args.hwnd, window_token=args.window_token,
                                inspect_prompt=args.inspect_prompt)
        elif args.wp5_operation in ("run", "resume"):
            result = p.run(args.wp5_root, args.plan, args.policy_sha256,
                           args.max_new_calls, authorized=args.authorize_live)
        elif args.wp5_operation == "recover":
            result = p.recover(args.wp5_root, args.plan, args.chunk, actor=args.actor,
                               reason=args.reason, operator_closed=args.operator_closed,
                               same_session_confirmed=args.same_session_confirmed)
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
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError,
            subprocess.SubprocessError) as exc:
        print("WP5_OFFLINE_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1
