"""Pinned no-submit Carbon TUI launch candidate (not verified model evidence)."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil

from . import research_batch as b

MODEL = "gemini-4-carbon-high"


def resolve(expected_sha256):
    """No process is launched. Accept one native executable; never a wrapper."""
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_sha256):
        raise b.BatchError("WP5_TUI_NATIVE_SHA_REQUIRED")
    found = shutil.which("agy")
    if not found:
        raise b.BatchError("WP5_TUI_NATIVE_EXECUTABLE_REQUIRED")
    exe = Path(found).resolve()
    if not exe.is_file() or exe.name.lower() != ("agy.exe" if os.name == "nt" else "agy"):
        raise b.BatchError("WP5_TUI_NATIVE_EXECUTABLE_REQUIRED")
    if b.sha(exe) != expected_sha256:
        raise b.BatchError("WP5_TUI_EXECUTABLE_CHANGED")
    return exe


def candidate(job, expected_sha256):
    if job != {"id": "j01", "model": MODEL, "effort": "high"}:
        raise b.BatchError("WP5_TUI_CARBON_HIGH_CANDIDATE_REQUIRED")
    executable = resolve(expected_sha256)
    argv = ["--model", "gemini-4-carbon", "--effort", "high",
            "--dangerously-skip-permissions", "--sandbox"]
    return executable, argv, {"schema": "wp5_tui_launch_candidate_v1",
        "requested_model": MODEL, "requested_effort": "high", "native_executable_sha256": expected_sha256,
        "arguments": argv, "selection_candidate_only": True,
        "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN", "native_mp4_support": "UNKNOWN",
        "live_execution_authorized": False, "model_requests": 0}


def staged_candidate(observation):
    """Strict positive UI candidates only; no authority or media byte inference."""
    data = observation.get("uia") if isinstance(observation, dict) else None
    process = observation.get("process_candidates") if isinstance(observation, dict) else None
    valid = (isinstance(data, dict) and isinstance(process, dict)
             and observation.get("foreground_stable_during_probe") is True
             and observation.get("exact_public_prompt_candidate_observed") is True
             and observation.get("model_warning_candidate_observed") is False
             and data.get("truncated") is False and data.get("visible_incomplete_nodes") == 0
             and type(data.get("visible_carbon_high_footer_nodes")) is int
             and data["visible_carbon_high_footer_nodes"] == 1
             and all(type(data.get(k)) is int and data[k] == 0 for k in
                     ("visible_flash_medium_footer_nodes", "visible_neon_high_footer_nodes",
                      "visible_argon_high_footer_nodes", "visible_fallback_warning_nodes",
                      "visible_unavailable_warning_nodes", "visible_effort_warning_nodes"))
             and type(data.get("visible_media_label_nodes")) is int and data["visible_media_label_nodes"] == 1
             and process.get("truncated") is False
             and all(type(process.get(k)) is int and process[k] == 1 for k in
                     ("launcher_candidates", "named_agy_descendants", "named_agy_processes"))
             and all(isinstance(process.get(k), str) and re.fullmatch(r"[a-f0-9]{64}", process[k]) for k in
                     ("launcher_candidate_sha256", "named_child_candidate_sha256"))
             and isinstance(observation.get("terminal_window_identity_sha256"), str)
             and re.fullmatch(r"[a-f0-9]{64}", observation["terminal_window_identity_sha256"]) is not None)
    return {"status": "TUI_STAGED_LABELS_CANDIDATE_ONLY" if valid else "TUI_STAGED_UNKNOWN_OR_MISMATCH",
            "observation_sha256": b.digest(b.json_bytes(observation)),
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN", "actual_prompt_identity": "UNKNOWN",
            "actual_media_identity": "UNKNOWN", "attachment_identity_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def observe_staged_candidate(hwnd, title):
    from . import wp5_observer as o
    first = o.observe(hwnd, title, inspect_prompt=True)
    process = o.process_candidates(title)
    after = o.window_state(hwnd, title)
    if first["terminal_window_identity_sha256"] != after["terminal_window_identity_sha256"]:
        raise b.BatchError("WP5_OBSERVER_WINDOW_IDENTITY_CHANGED")
    first["foreground_stable_during_probe"] = first["foreground_stable_during_probe"] and after["foreground_matches"]
    first["process_candidates"] = process
    return staged_candidate(first)
