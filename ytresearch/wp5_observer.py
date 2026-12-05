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

import base64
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
DIFFERENTIAL_KEYS = ("visible_prompt_candidate_nodes", "visible_flash_medium_footer_nodes",
                     "visible_neon_high_footer_nodes", "visible_argon_high_footer_nodes",
                     "visible_carbon_high_footer_nodes")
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
$visiblePromptNodes = 0
$flashFooterNodes = 0
$neonFooterNodes = 0
$argonFooterNodes = 0
$carbonFooterNodes = 0
$compactPublicPrompt = ''
if ($promptProbe -and $env:WP5_OBSERVER_PUBLIC_PROMPT) {
    $compactPublicPrompt = [regex]::Replace($env:WP5_OBSERVER_PUBLIC_PROMPT, '\s+', '')
}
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
                if ($compactPublicPrompt.Length -gt 0 -and
                    [regex]::Replace($visible, '\s+', '').Contains($compactPublicPrompt)) { $visiblePromptNodes++ }
                # Footer-shaped labels, not CLI IDs or proof of selected model.
                if ($visible -match '(?im)^\s*Gemini\s+3\.8\s+Flash\s+\u00b7\s+medium\s*$') { $flashFooterNodes++ }
                if ($visible -match '(?im)^\s*Gemini\s+4\s+Neon\s+\u00b7\s+high\s*$') { $neonFooterNodes++ }
                if ($visible -match '(?im)^\s*Gemini\s+4\s+Argon\s+\u00b7\s+high\s*$') { $argonFooterNodes++ }
                if ($visible -match '(?im)^\s*Gemini\s+4\s+Carbon\s+\u00b7\s+high\s*$') { $carbonFooterNodes++ }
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
    $result['visible_prompt_candidate_nodes'] = $visiblePromptNodes
    $result['visible_flash_medium_footer_nodes'] = $flashFooterNodes
    $result['visible_neon_high_footer_nodes'] = $neonFooterNodes
    $result['visible_argon_high_footer_nodes'] = $argonFooterNodes
    $result['visible_carbon_high_footer_nodes'] = $carbonFooterNodes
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


def powershell_args(exe, script, *, sta=False):
    """Encode static source, avoiding Windows native argument quote loss."""
    flags = ["-STA"] if sta else []
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return [exe, "-NoLogo", "-NoProfile", "-NonInteractive", *flags, "-EncodedCommand", encoded]


def no_console_options():
    # The child must not acquire foreground by creating a console window.
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def uia_capabilities(hwnd, *, inspect_prompt=False, diagnostics=None):
    def finish(value, reason):
        if diagnostics is not None:
            diagnostics["reason"] = reason
        return value

    exe = shutil.which("powershell.exe")
    if not exe:
        return finish(None, "POWERSHELL_NOT_FOUND")
    env = dict(os.environ, WP5_OBSERVER_HWND=str(hwnd))
    env.pop("WP5_OBSERVER_PROMPT_SHA", None)
    env.pop("WP5_OBSERVER_PUBLIC_PROMPT", None)
    if inspect_prompt:
        env["WP5_OBSERVER_PROMPT_SHA"] = b.digest(b.PROMPT.encode("utf-8"))
        env["WP5_OBSERVER_PUBLIC_PROMPT"] = b.PROMPT
    try:
        proc = subprocess.run(powershell_args(exe, UIA_SCRIPT, sta=True),
                              env=env, capture_output=True, timeout=12, check=True,
                              **no_console_options())
    except subprocess.TimeoutExpired:
        return finish(None, "UIA_TIMEOUT")
    except subprocess.CalledProcessError:
        return finish(None, "UIA_PROCESS_NONZERO")
    except (OSError, ValueError, subprocess.SubprocessError):
        return finish(None, "UIA_PROCESS_UNAVAILABLE")
    if len(proc.stdout) > 8192:
        return finish(None, "UIA_OUTPUT_LIMIT")
    try:
        obj = json.loads(proc.stdout.decode("utf-8-sig"))
    except (ValueError, UnicodeError):
        return finish(None, "UIA_INVALID_JSON")
    names = ("nodes", "text_patterns", "value_patterns", "edit_nodes")
    if inspect_prompt:
        names += ("focused_edit_candidates", "exact_public_prompt_matches", "unreadable_prompt_candidates",
                  "document_nodes", "visible_text_nodes", "visible_incomplete_nodes",
                  "selection_range_nodes", "visible_fallback_warning_nodes",
                  "visible_unavailable_warning_nodes", "visible_effort_warning_nodes",
                  "visible_model_label_nodes", "visible_media_label_nodes",
                  *DIFFERENTIAL_KEYS)
    if (not isinstance(obj, dict) or set(obj) != {*names, "truncated"}
            or type(obj["truncated"]) is not bool
            or any(type(obj[k]) is not int or not 0 <= obj[k] <= MAX_NODES for k in names)
            or not obj["nodes"] or any(obj[k] > obj["nodes"] for k in names[1:])):
        return finish(None, "UIA_INVALID_COUNTS")
    if inspect_prompt and (obj["focused_edit_candidates"] > obj["edit_nodes"]
                           or obj["exact_public_prompt_matches"] + obj["unreadable_prompt_candidates"] > obj["focused_edit_candidates"]):
        return finish(None, "UIA_INVALID_PROMPT_COUNTS")
    if inspect_prompt and (
            obj["visible_text_nodes"] + obj["visible_incomplete_nodes"] > obj["text_patterns"]
            or obj["selection_range_nodes"] > obj["text_patterns"]
            or any(obj[k] > obj["visible_text_nodes"] for k in (
                "visible_fallback_warning_nodes", "visible_unavailable_warning_nodes",
                "visible_effort_warning_nodes", "visible_model_label_nodes", "visible_media_label_nodes",
                *DIFFERENTIAL_KEYS))):
        return finish(None, "UIA_INVALID_VISIBLE_COUNTS")
    return finish(obj, "UIA_COUNTS_OBSERVED")


def observe(hwnd, title, *, inspect_prompt=False):
    validate_target(hwnd, title)
    before = window_state(hwnd, title)
    diagnostics = {}
    capabilities = uia_capabilities(hwnd, inspect_prompt=inspect_prompt, diagnostics=diagnostics)
    after = window_state(hwnd, title)
    if before["terminal_window_identity_sha256"] != after["terminal_window_identity_sha256"]:
        raise b.BatchError("WP5_OBSERVER_WINDOW_IDENTITY_CHANGED")
    return {"status": "OBSERVATION_CAPABILITIES_ONLY", **after,
            "foreground_stable_during_probe": before["foreground_matches"] and after["foreground_matches"],
            "uia": capabilities, "uia_available": capabilities is not None,
            "uia_diagnostic_reason": diagnostics.get("reason", "UIA_REASON_UNAVAILABLE"),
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



# A bounded read-only candidate census. Command lines never leave PowerShell.
PROCESS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$token = $env:WP5_OBSERVER_WINDOW_TOKEN
if ($token -cnotmatch '^AGY_WP1_[0-9A-F]{12}$') { throw 'WP5_PROCESS_SCOPE_INVALID' }
$rows = @(Get-CimInstance -ClassName Win32_Process -Property Name,ProcessId,ParentProcessId,CreationDate |
    Select-Object -First 4097)
$shells = @(Get-CimInstance -ClassName Win32_Process -Filter "Name = 'powershell.exe'" -Property ProcessId,CreationDate,CommandLine |
    Select-Object -First 129)
$truncated = ($rows.Count -gt 4096 -or $shells.Count -gt 128)
$candidates = @()
if (-not $truncated) {
    $needle = '(?i)(?:^|\s)-File\s+(?:"[^"]*[\\/]' + [regex]::Escape($token) +
        '\.ps1"|[^\s"]*[\\/]' + [regex]::Escape($token) + '\.ps1)(?:\s|$)'
    $candidates = @($shells | Where-Object { $_.CommandLine -match $needle })
}
function TokenHash($row) {
    if ($null -eq $row.CreationDate) { return $null }
    $bytes = [System.Text.Encoding]::UTF8.GetBytes(([string]$row.ProcessId) + ':' +
        ([datetime]$row.CreationDate).ToUniversalTime().Ticks)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}
$desc = @()
$launcherHash = $null
if ($candidates.Count -eq 1) {
    $launcher = $candidates[0]
    $same = @($rows | Where-Object { $_.ProcessId -eq $launcher.ProcessId -and
        $_.CreationDate -eq $launcher.CreationDate })
    if ($same.Count -eq 1 -and $null -ne $launcher.CreationDate) {
        $launcherHash = TokenHash $launcher
        $seen = @{}
        $seen[[string]$launcher.ProcessId] = $true
        $queue = New-Object 'System.Collections.Generic.Queue[object]'
        $queue.Enqueue($launcher)
        while ($queue.Count -gt 0 -and $desc.Count -lt 128) {
            $parent = $queue.Dequeue()
            foreach ($row in $rows) {
                if ($row.ParentProcessId -eq $parent.ProcessId -and
                    -not $seen.ContainsKey([string]$row.ProcessId) -and
                    $null -ne $row.CreationDate -and $row.CreationDate -ge $parent.CreationDate) {
                    $seen[[string]$row.ProcessId] = $true
                    $desc += $row
                    if ($desc.Count -ge 128) { $truncated = $true; break }
                    $queue.Enqueue($row)
                }
            }
        }
    }
}
$named = @($rows | Where-Object { $_.Name -ieq 'agy.exe' })
$namedDesc = @($desc | Where-Object { $_.Name -ieq 'agy.exe' })
$childHash = $null
if (-not $truncated -and $namedDesc.Count -eq 1) { $childHash = TokenHash $namedDesc[0] }
if ($truncated) { $launcherHash = $null; $childHash = $null }
[ordered]@{truncated=$truncated; launcher_candidates=$candidates.Count; descendants=$desc.Count;
    named_agy_processes=$named.Count; named_agy_descendants=$namedDesc.Count;
    launcher_candidate_sha256=$launcherHash; named_child_candidate_sha256=$childHash} |
    ConvertTo-Json -Compress
"""


def process_candidates(title):
    if not isinstance(title, str) or not TITLE.fullmatch(title):
        raise b.BatchError("WP5_OBSERVER_TARGET_INVALID")
    exe = shutil.which("powershell.exe")
    if not exe:
        return None
    try:
        proc = subprocess.run(powershell_args(exe, PROCESS_SCRIPT),
                              env=dict(os.environ, WP5_OBSERVER_WINDOW_TOKEN=title),
                              capture_output=True, timeout=15, check=True,
                              **no_console_options())
        if len(proc.stdout) > 4096:
            return None
        obj = json.loads(proc.stdout.decode("utf-8-sig"))
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
        return None
    limits = {"launcher_candidates": 128, "descendants": 128,
              "named_agy_processes": 4097, "named_agy_descendants": 128}
    hashes = ("launcher_candidate_sha256", "named_child_candidate_sha256")
    if (not isinstance(obj, dict) or set(obj) != {*limits, *hashes, "truncated"}
            or type(obj["truncated"]) is not bool
            or any(type(obj[k]) is not int or not 0 <= obj[k] <= limit for k, limit in limits.items())
            or any(obj[k] is not None and (not isinstance(obj[k], str)
                or not re.fullmatch(r"[a-f0-9]{64}", obj[k])) for k in hashes)
            or obj["named_agy_descendants"] > min(obj["descendants"], obj["named_agy_processes"])
            or (obj["launcher_candidate_sha256"] is not None and obj["launcher_candidates"] != 1)
            or (obj["named_child_candidate_sha256"] is not None and
                (obj["named_agy_descendants"] != 1 or obj["launcher_candidate_sha256"] is None))
            or (obj["truncated"] and any(obj[k] is not None for k in hashes))):
        return None
    return obj


def compare_stages(before, after):
    """Differential capability evidence, never a verified submission input."""
    def usable(obs):
        if not isinstance(obs, dict) or obs.get("foreground_stable_during_probe") is not True:
            return False
        uia = obs.get("uia")
        return (isinstance(uia, dict) and uia.get("truncated") is False
                and uia.get("visible_incomplete_nodes") == 0
                and type(uia.get("visible_text_nodes")) is int and uia["visible_text_nodes"] > 0)
    same_window = (isinstance(before, dict) and isinstance(after, dict)
                   and isinstance(before.get("terminal_window_identity_sha256"), str)
                   and bool(re.fullmatch(r"[a-f0-9]{64}", before["terminal_window_identity_sha256"]))
                   and before["terminal_window_identity_sha256"] == after.get("terminal_window_identity_sha256"))
    keys = (*DIFFERENTIAL_KEYS, "visible_media_label_nodes",
            "visible_fallback_warning_nodes", "visible_unavailable_warning_nodes",
            "visible_effort_warning_nodes")
    p1 = before.get("process_candidates") if isinstance(before, dict) else None
    p2 = after.get("process_candidates") if isinstance(after, dict) else None
    same_launcher = (isinstance(p1, dict) and isinstance(p2, dict)
                     and p1.get("truncated") is False and p2.get("truncated") is False
                     and type(p1.get("launcher_candidates")) is type(p2.get("launcher_candidates")) is int
                     and p1.get("launcher_candidates") == p2.get("launcher_candidates") == 1
                     and isinstance(p1.get("launcher_candidate_sha256"), str)
                     and bool(re.fullmatch(r"[a-f0-9]{64}", p1["launcher_candidate_sha256"]))
                     and p1["launcher_candidate_sha256"] == p2.get("launcher_candidate_sha256"))
    same_named_child = (same_launcher
                        and type(p1.get("named_agy_descendants")) is type(p2.get("named_agy_descendants")) is int
                        and p1.get("named_agy_descendants") == p2.get("named_agy_descendants") == 1
                        and isinstance(p1.get("named_child_candidate_sha256"), str)
                        and bool(re.fullmatch(r"[a-f0-9]{64}", p1["named_child_candidate_sha256"]))
                        and p1["named_child_candidate_sha256"] == p2.get("named_child_candidate_sha256"))
    delta = None
    if same_window and usable(before) and usable(after):
        first, second = before["uia"], after["uia"]
        if all(type(x.get(k)) is int and 0 <= x[k] <= MAX_NODES for x in (first, second) for k in keys):
            delta = {k: second[k] - first[k] for k in keys}
    return {"status": "DIFFERENTIAL_CANDIDATES_ONLY" if delta is not None else "OBSERVATION_UNKNOWN",
            "same_window_candidate": bool(same_window), "same_launcher_candidate": bool(same_launcher),
            "same_named_agy_child_candidate": bool(same_named_child),
            "visible_candidate_deltas": delta, "current_input_identity": "UNKNOWN",
            "actual_model": "UNKNOWN", "actual_effort": "UNKNOWN", "media_identity": "UNKNOWN",
            "agy_child_identity": "UNKNOWN", "live_execution_authorized": False}
