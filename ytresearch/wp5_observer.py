"""WP5 no-submit Windows window/UIA capability observer.

This module does not launch AGY, focus windows, read clipboard contents,
type keys, or persist accessibility text. An explicit opt-in probe may
compare a bounded focused Edit TextPattern against the public prompt hash
inside the child process; only counts leave that process. Terminal host
identity and UIA patterns do NOT establish AGY input or attachment identity.
The opt-in probe also inspects bounded visible ranges of non-password text
providers. Only aggregate diagnostic candidate counts leave PowerShell.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
import re
import shutil
import subprocess

from . import research_batch as b

TITLE = re.compile(r"AGY_WP1_[0-9A-F]{12}")
MAX_NODES = 128
# Static script, no interpolation of operator-controlled values.
# Inputs are a validated integer HWND and optionally the fixed public prompt hash.
UIA_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$h = [IntPtr]::new([long]$env:WP5_OBSERVER_HWND)
$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
if ($null -eq $root) { throw 'UIA_ROOT_UNAVAILABLE' }
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$q = New-Object 'System.Collections.Generic.Queue[System.Windows.Automation.AutomationElement]'
$q.Enqueue($root)
$count = 0
$text = 0
$value = 0
$edit = 0
$limit = $false
$promptProbe = $env:WP5_OBSERVER_PROMPT_SHA -match '^[a-f0-9]{64}$'
$focusedCandidates = 0
$promptMatches = 0
$promptUnreadable = 0
$documentNodes = 0
$visibleNodes = 0
$visibleIncomplete = 0
$selectionNodes = 0
$fallbackNodes = 0
$unavailableNodes = 0
$effortNodes = 0
$modelLabelNodes = 0
$mediaLabelNodes = 0
$remainingVisibleChars = 32768
while ($q.Count -gt 0 -and $count -lt 128) {
    $node = $q.Dequeue()
    $count++
    $isEdit = $node.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit
    if ($isEdit) { $edit++ }
    $pattern = $null
    $hasText = $node.TryGetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern, [ref]$pattern)
    if ($hasText) { $text++ }
    if ($node.Current.ControlType -eq [System.Windows.Automation.ControlType]::Document) { $documentNodes++ }
    # Visible range is a provider claim; never infer that it is the input area.
    if ($promptProbe -and $hasText -and -not $node.Current.IsPassword -and -not $node.Current.IsOffscreen) {
        try {
            $selection = @($pattern.GetSelection())
            if ($selection.Count -gt 0) { $selectionNodes++ }
        } catch { }
        try {
            $ranges = @($pattern.GetVisibleRanges())
            $parts = New-Object 'System.Collections.Generic.List[string]'
            $complete = ($ranges.Count -gt 0 -and $ranges.Count -le 8)
            if ($complete) {
                foreach ($range in $ranges) {
                    $cap = [Math]::Min(4096, $remainingVisibleChars)
                    if ($cap -le 0) { $complete = $false; break }
                    $piece = $range.GetText($cap + 1)
                    if ($null -eq $piece -or $piece.Length -gt $cap) {
                        $complete = $false; break
                    }
                    $remainingVisibleChars -= $piece.Length
                    $parts.Add($piece)
                    $piece = $null
                }
            }
            if ($complete) {
                $visibleNodes++
                $visible = [string]::Join([Environment]::NewLine, $parts)
                if ($visible -match '(?is)\bUsing\s+.{0,120}Gemini\s+4\s+.{0,80}\binstead\b') { $fallbackNodes++ }
                if ($visible -match '(?i)\bno\s+longer\s+available\b') { $unavailableNodes++ }
                if ($visible -match '(?i)--effort\s+is\s+not\s+supported\b') { $effortNodes++ }
                if ($visible -match '(?i)\bGemini\s+(?:3\.8\s+Flash|4\s+(?:Neon|Carbon|Argon|Hydrogen))\s*(?:\W\s*)?(?:Medium|High)\b') { $modelLabelNodes++ }
                if ($visible -match '(?i)\b[0-9]{1,3}\s+media\s+attached\b') { $mediaLabelNodes++ }
                $visible = $null
            } else { $visibleIncomplete++ }
            $parts.Clear()
        } catch { $visibleIncomplete++ }
    }
    if ($promptProbe -and $isEdit -and $node.Current.HasKeyboardFocus -and -not $node.Current.IsPassword) {
        $focusedCandidates++
        if ($hasText) {
            try {
                $candidate = $pattern.DocumentRange.GetText(16385)
                if ($null -eq $candidate -or $candidate.Length -gt 16384) { $promptUnreadable++ }
                else {
                    $sha = [System.Security.Cryptography.SHA256]::Create()
                    try {
                        $digest = [BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($candidate))).Replace('-', '').ToLowerInvariant()
                        if ($digest -ceq $env:WP5_OBSERVER_PROMPT_SHA) { $promptMatches++ }
                    } finally { $sha.Dispose(); $candidate = $null }
                }
            } catch { $promptUnreadable++ }
        } else { $promptUnreadable++ }
    }
    $pattern = $null
    if ($node.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$pattern)) { $value++ }
    $child = $walker.GetFirstChild($node)
    while ($null -ne $child) {
        if (($q.Count + $count) -ge 128) { $limit = $true; break }
        $q.Enqueue($child)
        $child = $walker.GetNextSibling($child)
    }
}
$result = [ordered]@{nodes=$count; text_patterns=$text; value_patterns=$value; edit_nodes=$edit; truncated=($limit -or $q.Count -gt 0)}
if ($promptProbe) {
    $result['focused_edit_candidates'] = $focusedCandidates
    $result['exact_public_prompt_matches'] = $promptMatches
    $result['unreadable_prompt_candidates'] = $promptUnreadable
    $result['document_nodes'] = $documentNodes
    $result['visible_text_nodes'] = $visibleNodes
    $result['visible_incomplete_nodes'] = $visibleIncomplete
    $result['selection_range_nodes'] = $selectionNodes
    $result['visible_fallback_warning_nodes'] = $fallbackNodes
    $result['visible_unavailable_warning_nodes'] = $unavailableNodes
    $result['visible_effort_warning_nodes'] = $effortNodes
    $result['visible_model_label_nodes'] = $modelLabelNodes
    $result['visible_media_label_nodes'] = $mediaLabelNodes
}
$result | ConvertTo-Json -Compress
"""


def validate_target(hwnd, title):
    if (type(hwnd) is not int or not 0 < hwnd <= 2**63-1
            or not isinstance(title, str) or not TITLE.fullmatch(title)):
        raise b.BatchError("WP5_OBSERVER_TARGET_INVALID")


def window_state(hwnd, title):
    """Read-only Win32 terminal host identity, not the AGY child identity."""
    validate_target(hwnd, title)
    if os.name != "nt":
        raise b.BatchError("WP5_OBSERVER_WINDOWS_REQUIRED")
    user = ctypes.WinDLL("user32", use_last_error=True)
    for name, args, result in (
            ("IsWindow", [wintypes.HWND], wintypes.BOOL),
            ("IsWindowVisible", [wintypes.HWND], wintypes.BOOL),
            ("GetWindowTextW", [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int], ctypes.c_int),
            ("GetWindowThreadProcessId", [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
            ("GetForegroundWindow", [], wintypes.HWND)):
        fn = getattr(user, name)
        fn.argtypes, fn.restype = args, result
    if not user.IsWindow(hwnd) or not user.IsWindowVisible(hwnd):
        raise b.BatchError("WP5_OBSERVER_WINDOW_UNAVAILABLE")
    buf = ctypes.create_unicode_buffer(4096)
    n = user.GetWindowTextW(hwnd, buf, len(buf))
    if not 0 < n < len(buf)-1 or title not in buf.value:
        raise b.BatchError("WP5_OBSERVER_WINDOW_IDENTITY_CHANGED")
    pid = wintypes.DWORD()
    if not user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)) or not pid.value:
        raise b.BatchError("WP5_OBSERVER_WINDOW_PROCESS_UNKNOWN")
    identity = b.digest(b.json_bytes({"hwnd": hwnd, "pid": pid.value, "title": buf.value}))
    return {"terminal_window_identity_sha256": identity,
            "foreground_matches": user.GetForegroundWindow() == hwnd}


def uia_capabilities(hwnd, *, inspect_prompt=False):
    exe = shutil.which("powershell.exe")
    if not exe:
        return None
    env = dict(os.environ, WP5_OBSERVER_HWND=str(hwnd))
    env.pop("WP5_OBSERVER_PROMPT_SHA", None)
    if inspect_prompt:
        env["WP5_OBSERVER_PROMPT_SHA"] = b.digest(b.PROMPT.encode("utf-8"))
    try:
        proc = subprocess.run([exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", UIA_SCRIPT],
                              env=env, capture_output=True, timeout=12, check=True)
        if len(proc.stdout) > 8192:
            return None
        obj = json.loads(proc.stdout.decode("utf-8-sig"))
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
        return None
    names = ("nodes", "text_patterns", "value_patterns", "edit_nodes")
    if inspect_prompt:
        names += ("focused_edit_candidates", "exact_public_prompt_matches", "unreadable_prompt_candidates",
                  "document_nodes", "visible_text_nodes", "visible_incomplete_nodes",
                  "selection_range_nodes", "visible_fallback_warning_nodes",
                  "visible_unavailable_warning_nodes", "visible_effort_warning_nodes",
                  "visible_model_label_nodes", "visible_media_label_nodes")
    if (not isinstance(obj, dict) or set(obj) != {*names, "truncated"}
            or type(obj["truncated"]) is not bool
            or any(type(obj[k]) is not int or not 0 <= obj[k] <= MAX_NODES for k in names)
            or not obj["nodes"] or any(obj[k] > obj["nodes"] for k in names[1:])):
        return None
    if inspect_prompt and (obj["focused_edit_candidates"] > obj["edit_nodes"]
                           or obj["exact_public_prompt_matches"] + obj["unreadable_prompt_candidates"] > obj["focused_edit_candidates"]):
        return None
    if inspect_prompt and (
            obj["visible_text_nodes"] + obj["visible_incomplete_nodes"] > obj["text_patterns"]
            or obj["selection_range_nodes"] > obj["text_patterns"]
            or any(obj[k] > obj["visible_text_nodes"] for k in (
                "visible_fallback_warning_nodes", "visible_unavailable_warning_nodes",
                "visible_effort_warning_nodes", "visible_model_label_nodes", "visible_media_label_nodes"))):
        return None
    return obj


def observe(hwnd, title, *, inspect_prompt=False):
    validate_target(hwnd, title)
    before = window_state(hwnd, title)
    capabilities = uia_capabilities(hwnd, inspect_prompt=True) if inspect_prompt else uia_capabilities(hwnd)
    after = window_state(hwnd, title)
    if before["terminal_window_identity_sha256"] != after["terminal_window_identity_sha256"]:
        raise b.BatchError("WP5_OBSERVER_WINDOW_IDENTITY_CHANGED")
    return {"status": "OBSERVATION_CAPABILITIES_ONLY", **after,
            "foreground_stable_during_probe": before["foreground_matches"] and after["foreground_matches"],
            "uia": capabilities, "uia_available": capabilities is not None,
            "prompt_candidate_probe_requested": bool(inspect_prompt),
            "exact_public_prompt_candidate_observed": bool(inspect_prompt and capabilities is not None
                and capabilities.get("exact_public_prompt_matches") == 1
                and capabilities.get("focused_edit_candidates") == 1
                and not capabilities["truncated"] and before["foreground_matches"] and after["foreground_matches"]),
            "visible_range_probe_requested": bool(inspect_prompt),
            "visible_text_is_current_input_proof": False,
            "model_warning_candidate_observed": bool(inspect_prompt and capabilities is not None
                and any(capabilities.get(k, 0) for k in (
                    "visible_fallback_warning_nodes", "visible_unavailable_warning_nodes",
                    "visible_effort_warning_nodes"))),
            "agy_child_identity": "UNKNOWN", "model": "UNKNOWN", "effort": "UNKNOWN",
            "readiness": "UNKNOWN", "prompt_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "attachment_count": None, "prior_submission": "UNKNOWN",
            "auto_capability_verified": False, "assisted_capability_verified": False,
            "live_execution_authorized": False, "model_requests": 0}

