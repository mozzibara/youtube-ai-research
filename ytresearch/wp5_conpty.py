"""WP5 synthetic ConPTY feasibility only. Never starts AGY or sends non-fixture input.

The native smoke is isolated in a short-lived worker. It launches only the
current Python executable with a fixed synthetic payload, drains bounded
output on a separate thread and returns aggregate evidence. No raw terminal
contents leave the worker. This is not a production terminal transport.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

MAX_BYTES = 65536
MARKER = b"WP5_SYNTHETIC_CONPTY_OK"
READY = b"WP5_SYNTHETIC_READY"
FIXED_INPUT = b"wp5-fixed-fixture"
FIXED_ACK = b"wp5-fixed-ack"
INPUT_DIGEST = b"WP5_HASH_" + hashlib.sha256(FIXED_INPUT).hexdigest().encode("ascii")
# Stable, stage-specific exit codes from the fixed child only.
CHILD_EXIT_STAGES = {
    0: "COMPLETE",
    10: "OPEN_CONIN_FAILED", 11: "OPEN_CONOUT_FAILED",
    12: "INPUT_CONSOLE_MODE_FAILED", 13: "OUTPUT_CONSOLE_MODE_FAILED",
    14: "READY_WRITE_FAILED", 15: "INPUT_READ_FAILED", 16: "INPUT_MISMATCH",
    17: "RESPONSE_WRITE_FAILED", 18: "ACK_READ_FAILED", 19: "ACK_MISMATCH",
    20: "CONSOLE_HANDLE_CLOSE_FAILED", 21: "CHILD_API_UNAVAILABLE",
    22: "FIXTURE_NONZERO_EXIT",
}
PASS = "SYNTHETIC_TRANSPORT_PASS"
UNKNOWN = "SYNTHETIC_TRANSPORT_UNKNOWN"
FAULT_SCENARIOS = ("nonzero_exit", "timeout", "cancel_after_response", "partial_input", "wrong_input", "closed_input")
SCENARIOS = ("success", *FAULT_SCENARIOS)
CLEANUP_FLAGS = ("child_exit_verified", "reader_joined", "pseudoconsole_close_returned")
COUNTERS = ("input_write_attempts", "input_bytes_requested", "input_bytes_written", "ack_write_attempts", "handle_close_failures")


def render_fixture(raw, *, width=80, height=12):
    """Small ASCII VT fixture subset; unsupported input invalidates the frame."""
    if (not isinstance(raw, bytes) or len(raw) > MAX_BYTES
            or type(width) is not int or type(height) is not int
            or not 1 <= width <= 160 or not 1 <= height <= 60):
        return None
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        return None
    rows = [[" "] * width for _ in range(height)]
    x = y = pos = 0
    while pos < len(text):
        ch = text[pos]
        pos += 1
        if ch == "\x1b":
            match = re.match(r"\[([0-9;?]{0,32})([A-Za-z])", text[pos:])
            if not match:
                return None
            params, command = match.groups()
            pos += match.end()
            if command in ("h", "l") and params == "?25":
                continue
            if "?" in params:
                return None
            args = [int(p or "0") for p in params.split(";")]
            if command in ("H", "f") and len(args) <= 2:
                y = (args[0] or 1) - 1
                x = ((args[1] if len(args) == 2 else 1) or 1) - 1
                if not 0 <= x < width or not 0 <= y < height:
                    return None
            elif command == "J" and args == [2]:
                rows = [[" "] * width for _ in range(height)]
            elif command == "K" and args in ([0], [2]):
                start = x if args == [0] else 0
                rows[y][start:] = [" "] * (width - start)
            elif command == "m":
                continue
            else:
                return None
        elif ch == "\r":
            x = 0
        elif ch == "\n":
            y += 1
            if y >= height:
                return None
        elif ch == "\b":
            x = max(0, x - 1)
        elif " " <= ch <= "~" and x < width:
            rows[y][x] = ch
            x += 1
        else:
            return None
    return tuple("".join(row).rstrip() for row in rows)


def _fixture_exchange(read_line, write_line, pid, std_console_mask):
    """Fixed child protocol: no caller payload, no standard-stream dependency."""
    ready = READY.decode("ascii")
    if not write_line(ready + "\r\n"):
        return 14
    data = read_line()
    if data is None:
        return 15
    if data != FIXED_INPUT.decode("ascii"):
        return 16
    # Report the actual received bytes; no input echo counts as proof.
    digest = hashlib.sha256(data.encode("ascii")).hexdigest()
    response = ("WP5_HASH_" + digest + "\r\n"
                + "WP5_PID_" + str(pid) + "_END\r\n"
                + "WP5_STD_CONSOLE_" + str(std_console_mask) + "_END\r\n"
                + MARKER.decode("ascii") + "\r\n")
    if not write_line(response):
        return 17
    ack = read_line()
    if ack is None:
        return 18
    return 0 if ack == FIXED_ACK.decode("ascii") else 19


def _native_child(scenario="success"):
    """Open the attached console devices explicitly, not redirected stdio.

    Only the worker's fixed Python child uses this function. No file path,
    endpoint, external command, model, or input can be selected by the caller.
    """
    import ctypes as ct
    from ctypes import wintypes as w

    k = ct.WinDLL("kernel32", use_last_error=True)
    H, D, P = w.HANDLE, w.DWORD, ct.c_void_p

    def api(name, result, *args):
        f = getattr(k, name)
        f.restype, f.argtypes = result, args
        return f

    open_console = api("CreateFileW", H, w.LPCWSTR, D, D, P, D, D, H)
    close = api("CloseHandle", w.BOOL, H)
    get_mode = api("GetConsoleMode", w.BOOL, H, ct.POINTER(D))
    set_mode = api("SetConsoleMode", w.BOOL, H, D)
    get_std = api("GetStdHandle", H, D)
    read_console = api("ReadConsoleW", w.BOOL, H, P, D, ct.POINTER(D), P)
    write_console = api("WriteConsoleW", w.BOOL, H, w.LPCWSTR, D, ct.POINTER(D), P)
    invalid = ct.c_void_p(-1).value
    handles = []

    def device(name):
        # GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE,
        # OPEN_EXISTING; no inheritable security attributes.
        handle = open_console(name, 0xc0000000, 3, None, 3, 0, None)
        if handle in (None, 0, invalid):
            return None
        handles.append(handle)
        return handle

    def exchange():
        rin = device("CONIN$")
        if rin is None:
            return 10
        wout = device("CONOUT$")
        if wout is None:
            return 11
        mode = D()
        # Processed, line input; no echo or VT input. Explicitly verify mode.
        if not get_mode(rin, ct.byref(mode)) or not set_mode(rin, 3):
            return 12
        if not get_mode(rin, ct.byref(mode)) or mode.value != 3:
            return 12
        # Processed, wrap-at-EOL output; standard console screen semantics.
        if not get_mode(wout, ct.byref(mode)) or not set_mode(wout, 3):
            return 13
        if not get_mode(wout, ct.byref(mode)) or mode.value != 3:
            return 13
        # Diagnostic only: which of the original std handles were consoles?
        mask = 0
        for i, kind in enumerate((-10, -11, -12)):
            handle = get_std(kind & 0xffffffff)
            if handle not in (None, 0, invalid) and get_mode(handle, ct.byref(mode)):
                mask |= 1 << i

        def read_line():
            buf = ct.create_unicode_buffer(128)
            got = D()
            if not read_console(rin, buf, len(buf), ct.byref(got), None):
                return None
            if not 0 < got.value <= len(buf):
                return None
            text = buf[:got.value]
            # Require one complete ASCII line, no partial read or retry.
            if not text.endswith("\n") or not text.isascii():
                return None
            return text.rstrip("\r\n")

        def write_line(text):
            got = D()
            return bool(write_console(wout, text, len(text), ct.byref(got), None)) and got.value == len(text)

        return _fixture_exchange(read_line, write_line, os.getpid(), mask)

    try:
        code = exchange()
    finally:
        # Release both owned handles even if the first close fails.
        closed = [bool(close(handle)) for handle in reversed(handles)]
    if not all(closed):
        return 20
    return 22 if code == 0 and scenario == "nonzero_exit" else code


def _native_worker(scenario="success"):
    import ctypes as ct
    from ctypes import wintypes as w
    import threading

    k = ct.WinDLL("kernel32", use_last_error=True)
    H, D, P, S = w.HANDLE, w.DWORD, ct.c_void_p, ct.c_size_t

    class Coord(ct.Structure):
        _fields_ = [("X", ct.c_short), ("Y", ct.c_short)]

    class Startup(ct.Structure):
        _fields_ = [("cb", D), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR),
                    ("lpTitle", w.LPWSTR), ("dwX", D), ("dwY", D),
                    ("dwXSize", D), ("dwYSize", D), ("dwXCountChars", D),
                    ("dwYCountChars", D), ("dwFillAttribute", D), ("dwFlags", D),
                    ("wShowWindow", w.WORD), ("cbReserved2", w.WORD),
                    ("lpReserved2", P), ("hStdInput", H), ("hStdOutput", H), ("hStdError", H)]

    class StartupEx(ct.Structure):
        _fields_ = [("StartupInfo", Startup), ("lpAttributeList", P)]

    class ProcInfo(ct.Structure):
        _fields_ = [("hProcess", H), ("hThread", H), ("dwProcessId", D), ("dwThreadId", D)]

    def api(name, result, *args):
        f = getattr(k, name)
        f.restype, f.argtypes = result, args
        return f

    pipe = api("CreatePipe", w.BOOL, ct.POINTER(H), ct.POINTER(H), P, D)
    close = api("CloseHandle", w.BOOL, H)
    create_pc = api("CreatePseudoConsole", ct.c_long, Coord, H, H, D, ct.POINTER(H))
    close_pc = api("ClosePseudoConsole", None, H)
    init_attr = api("InitializeProcThreadAttributeList", w.BOOL, P, D, D, ct.POINTER(S))
    set_attr = api("UpdateProcThreadAttribute", w.BOOL, P, D, S, P, S, P, P)
    del_attr = api("DeleteProcThreadAttributeList", None, P)
    create = api("CreateProcessW", w.BOOL, w.LPCWSTR, w.LPWSTR, P, P, w.BOOL,
                 D, P, w.LPCWSTR, ct.POINTER(StartupEx), ct.POINTER(ProcInfo))
    wait = api("WaitForSingleObject", D, H, D)
    exit_code = api("GetExitCodeProcess", w.BOOL, H, ct.POINTER(D))
    terminate = api("TerminateProcess", w.BOOL, H, D)
    read = api("ReadFile", w.BOOL, H, P, D, ct.POINTER(D), P)

    write = api("WriteFile", w.BOOL, H, P, D, ct.POINTER(D), P)

    rin, win, rout, wout, pc = H(), H(), H(), H(), H()
    info = ProcInfo()
    attrs = None
    initialized = False
    reader = None
    collected = bytearray()
    state = {"truncated": False, "drained": False, "read_error": 0}
    ready, answer = threading.Event(), threading.Event()
    completed = False
    code = D(259)
    wait_result = None
    input_written = ack_written = False
    child_exit_verified = pc_closed = False
    termination_requested = termination_succeeded = False
    close_failures = 0
    input_attempts = input_requested = input_bytes = ack_attempts = 0
    input_error = None

    def send_fixed(payload, *, ack=False, prefix_only=False):
        # One bounded write. Never retry a partial or failed write.
        nonlocal input_attempts, input_requested, input_bytes, ack_attempts, input_error
        wire = payload + b"\r"
        # The partial-input fixture deliberately writes a prefix to the real
        # pipe. It does NOT claim Windows returned a short WriteFile count.
        sent = wire[:3] if prefix_only else wire
        if ack:
            ack_attempts += 1
        else:
            input_attempts += 1
            input_requested = len(wire)
        got = D()
        buf = ct.create_string_buffer(sent)
        ct.set_last_error(0)
        ok = bool(write(win, buf, len(sent), ct.byref(got), None))
        error = 0 if ok else ct.get_last_error()
        if not ack:
            input_bytes = got.value
            input_error = error
        return ok and got.value == len(wire)

    def close_raw(handle):
        nonlocal close_failures
        if handle and not close(handle):
            close_failures += 1

    def close_owned(handle):
        if handle.value:
            close_raw(handle)
            handle.value = None

    def drain():
        buf = ct.create_string_buffer(4096)
        got = D()
        while True:
            if not read(rout, buf, len(buf), ct.byref(got), None):
                state["read_error"] = ct.get_last_error()
                state["drained"] = state["read_error"] in (109, 232)
                break
            if got.value == 0:
                state["drained"] = True
                break
            remaining = MAX_BYTES - len(collected)
            collected.extend(buf.raw[:min(remaining, got.value)])
            if got.value > remaining:
                state["truncated"] = True
            if READY in collected:
                ready.set()
            if MARKER in collected and INPUT_DIGEST in collected:
                answer.set()

    try:
        if not pipe(ct.byref(rin), ct.byref(win), None, 0) or not pipe(ct.byref(rout), ct.byref(wout), None, 0):
            raise OSError("PIPE")
        if create_pc(Coord(120, 12), rin, wout, 0, ct.byref(pc)) != 0:
            raise OSError("CONPTY")
        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        size = S()
        init_attr(None, 1, 0, ct.byref(size))
        if not 0 < size.value <= MAX_BYTES:
            raise OSError("ATTRIBUTE_SIZE")
        attrs = ct.create_string_buffer(size.value)
        ptr = ct.cast(attrs, P)
        if not init_attr(ptr, 1, 0, ct.byref(size)):
            raise OSError("ATTRIBUTE_INIT")
        initialized = True
        if not set_attr(ptr, 0, 0x00020016, pc, ct.sizeof(H), None, None):
            raise OSError("ATTRIBUTE_SET")
        si = StartupEx()
        si.StartupInfo.cb = ct.sizeof(StartupEx)
        si.lpAttributeList = ptr
        # Use the real interpreter, not a venv redirector that could spawn a
        # second process and invalidate the CreateProcess/PID binding.
        executable = sys._base_executable
        command = ct.create_unicode_buffer(subprocess.list2cmdline(
            [executable, "-I", "-S", str(Path(__file__).resolve()), "--fixture-child",
             "success" if scenario == "job_watchdog" else scenario]))
        if not create(executable, command, None, None, False, 0x00080000,
                      None, None, ct.byref(si), ct.byref(info)):
            raise OSError("CHILD_CREATE")
        close_owned(rin)
        close_owned(wout)
        if scenario == "job_watchdog":
            # Fixed lifecycle fixture only; parent holds the containing Job.
            with Path("child.pid").open("xb") as f:
                f.write(str(info.dwProcessId).encode("ascii"))
                f.flush()
                os.fsync(f.fileno())
            threading.Event().wait(60)
        # Do not let a short-lived child exit before its output is observed.
        # The fixed ACK is transport control, not a second submission.
        if ready.wait(4) and scenario == "closed_input":
            # Close the actual owned pseudoconsole after the fixed child is
            # terminated. Keep the original input writer open for exactly
            # one real WriteFile; never substitute a different pipe.
            termination_requested = True
            termination_succeeded = bool(terminate(info.hProcess, 1))
            if not termination_succeeded or wait(info.hProcess, 2000) != 0:
                raise OSError("CLOSED_INPUT_CHILD_EXIT")
            close_pc(pc)
            pc.value = None
            pc_closed = True
            reader.join(4)
            if reader.is_alive() or not state["drained"]:
                raise OSError("DRAIN_TIMEOUT")
            input_written = send_fixed(FIXED_INPUT)
        elif ready.is_set():
            payload = b"wp5-wrong-fixture" if scenario == "wrong_input" else FIXED_INPUT
            input_written = send_fixed(payload, prefix_only=scenario == "partial_input")
            if input_written and scenario != "wrong_input" and answer.wait(4):
                if scenario not in ("timeout", "cancel_after_response"):
                    ack_written = send_fixed(FIXED_ACK, ack=True)
        delay = 0 if scenario == "cancel_after_response" else (
            1000 if scenario in ("timeout", "partial_input") else 5000)
        wait_result = wait(info.hProcess, delay)
        completed = wait_result == 0 and bool(exit_code(info.hProcess, ct.byref(code)))
    finally:
        if info.hProcess:
            if not completed:
                termination_requested = True
                termination_succeeded = bool(terminate(info.hProcess, 1))
            child_exit_verified = (wait(info.hProcess, 2000) == 0
                                   and bool(exit_code(info.hProcess, ct.byref(code)))
                                   and code.value != 259)
        if initialized:
            del_attr(ct.cast(attrs, P))
        close_raw(info.hThread)
        close_raw(info.hProcess)
        close_owned(rin)
        close_owned(wout)
        close_owned(win)
        if pc.value:
            close_pc(pc)
            pc_closed = True
        if reader is not None:
            reader.join(4)
        if reader is None or not reader.is_alive():
            close_owned(rout)
    if reader is not None and reader.is_alive():
        raise OSError("DRAIN_TIMEOUT")
    data = bytes(collected)
    pid_marker = ("WP5_PID_" + str(info.dwProcessId) + "_END").encode("ascii")
    masks = set(re.findall(rb"WP5_STD_CONSOLE_([0-7])_END", data))
    std_console_mask = int(next(iter(masks))) if len(masks) == 1 else None
    return {"completed": completed and code.value == 0, "drained": state["drained"],
            "truncated": state["truncated"], "marker_observed": MARKER in data,
            "output_bytes": len(data), "output_sha256": hashlib.sha256(data).hexdigest(),
            "ready_observed": READY in data, "input_written": input_written,
            "ack_written": ack_written, "input_hash_observed": INPUT_DIGEST in data,
            "pid_observed": bool(info.dwProcessId) and pid_marker in data,
            "wait_result": wait_result, "exit_code": code.value,
            "read_error": state["read_error"], "windows_build": sys.getwindowsversion().build,
            "std_console_mask": std_console_mask,
            "child_exit_verified": child_exit_verified,
            "reader_joined": reader is not None and not reader.is_alive(),
            "pseudoconsole_close_returned": pc_closed,
            "termination_requested": termination_requested,
            "termination_succeeded": termination_succeeded,
            "handle_close_failures": close_failures,
            "input_write_attempts": input_attempts, "input_bytes_requested": input_requested,
            "input_bytes_written": input_bytes, "ack_write_attempts": ack_attempts,
            **({"closed_input_write_error": input_error} if scenario == "closed_input" else {})}


def evidence_failures(evidence):
    """Only bounded, fixed diagnostic codes; no terminal content."""
    failures = []
    for key in ("completed", "drained", "marker_observed", "ready_observed",
                "input_written", "ack_written", "input_hash_observed", "pid_observed"):
        if evidence.get(key) is not True:
            failures.append(key.upper() + "_NOT_VERIFIED")
    if evidence.get("truncated") is not False:
        failures.append("OUTPUT_TRUNCATED_OR_UNKNOWN")
    size = evidence.get("output_bytes")
    if type(size) is not int or size < len(MARKER):
        failures.append("OUTPUT_TOO_SHORT")
    if evidence.get("wait_result") != 0:
        failures.append("CHILD_WAIT_NOT_SIGNALED")
    if evidence.get("exit_code") != 0:
        failures.append("CHILD_EXIT_NONZERO_OR_UNKNOWN")
    mask = evidence.get("std_console_mask")
    if type(mask) is not int or not 0 <= mask <= 7:
        failures.append("STD_CONSOLE_DIAGNOSTIC_NOT_OBSERVED")
    if evidence.get("read_error") not in (0, 109, 232):
        failures.append("UNEXPECTED_READ_ERROR")
    for key in CLEANUP_FLAGS:
        if evidence.get(key) is not True:
            failures.append(key.upper() + "_NOT_VERIFIED")
    if evidence.get("handle_close_failures") != 0:
        failures.append("HANDLE_CLOSE_FAILED_OR_UNKNOWN")
    if (evidence.get("termination_requested") is not False
            or evidence.get("termination_succeeded") is not False):
        failures.append("UNEXPECTED_TERMINATION")
    if (evidence.get("input_write_attempts") != 1 or evidence.get("ack_write_attempts") != 1
            or evidence.get("input_bytes_requested") != len(FIXED_INPUT)+1
            or evidence.get("input_bytes_written") != len(FIXED_INPUT)+1):
        failures.append("WRITE_COUNTS_NOT_VERIFIED")
    return failures


def valid_evidence(evidence):
    """Strict current worker schema; legacy aggregate reports are not current proof."""
    booleans = ("completed", "drained", "truncated", "marker_observed",
                "ready_observed", "input_written", "ack_written", "input_hash_observed", "pid_observed",
                *CLEANUP_FLAGS, "termination_requested", "termination_succeeded")
    integers = ("wait_result", "exit_code", "read_error", "windows_build", *COUNTERS)
    keys = {*booleans, *integers, "output_bytes", "output_sha256", "std_console_mask"}
    return (isinstance(evidence, dict)
            and (set(evidence) == keys or (set(evidence) == keys | {"closed_input_write_error"}
                 and type(evidence["closed_input_write_error"]) is int
                 and 0 <= evidence["closed_input_write_error"] <= 0xffffffff))
            and (evidence["std_console_mask"] is None or
                 (type(evidence["std_console_mask"]) is int and 0 <= evidence["std_console_mask"] <= 7))
            and all(type(evidence[k]) is int and 0 <= evidence[k] <= 0xffffffff for k in integers)
            and all(type(evidence[k]) is bool for k in booleans)
            and type(evidence["output_bytes"]) is int and 0 <= evidence["output_bytes"] <= MAX_BYTES
            and isinstance(evidence["output_sha256"], str)
            and re.fullmatch(r"[a-f0-9]{64}", evidence["output_sha256"]) is not None)


def fault_verified(scenario, e):
    """A deliberate native fault is not a successful transport."""
    if scenario not in FAULT_SCENARIOS or not valid_evidence(e):
        return False
    if ("closed_input_write_error" in e) != (scenario == "closed_input"):
        return False
    common = (e["ready_observed"] and e["drained"] and not e["truncated"]
              and not e["completed"] and all(e[k] for k in CLEANUP_FLAGS)
              and e["handle_close_failures"] == 0 and e["read_error"] in (0, 109, 232)
              and e["input_write_attempts"] == 1 and e["output_bytes"] >= len(READY))
    if not common:
        return False
    response = (e["marker_observed"] and e["input_hash_observed"] and e["pid_observed"]
                and e["std_console_mask"] is not None)
    no_response = not (e["marker_observed"] or e["input_hash_observed"] or e["pid_observed"])
    terminated = (e["wait_result"] == 258 and e["termination_requested"]
                  and e["termination_succeeded"] and e["exit_code"] == 1)
    no_term = (e["wait_result"] == 0 and not e["termination_requested"] and not e["termination_succeeded"])
    full = (e["input_written"] and e["input_bytes_written"] == e["input_bytes_requested"] == len(FIXED_INPUT)+1)
    no_ack = not e["ack_written"] and e["ack_write_attempts"] == 0
    if scenario == "closed_input":
        return (not e["input_written"] and e["input_bytes_written"] == 0
                and e["input_bytes_requested"] == len(FIXED_INPUT)+1
                and e["closed_input_write_error"] in (109, 232)
                and no_response and no_ack and e["wait_result"] == 0
                and e["termination_requested"] and e["termination_succeeded"] and e["exit_code"] == 1)
    if scenario == "nonzero_exit":
        return (full and response and e["ack_written"] and e["ack_write_attempts"] == 1
                and no_term and e["exit_code"] == 22)
    if scenario in ("timeout", "cancel_after_response"):
        return full and response and no_ack and terminated
    if scenario == "partial_input":
        return (not e["input_written"] and e["input_bytes_written"] == 3
                and e["input_bytes_requested"] == len(FIXED_INPUT)+1
                and no_response and no_ack and terminated)
    return (e["input_written"] and e["input_bytes_written"] == e["input_bytes_requested"] == len(b"wp5-wrong-fixture")+1
            and no_response and no_ack and no_term and e["exit_code"] == 16)


def verified_success(report):
    """Structural synthetic report validation, never actual authority."""
    return (isinstance(report, dict) and report.get("status") == PASS
            and report.get("reason") == "FIXED_SYNTHETIC_CHILD_ONLY"
            and report.get("scenario", "success") == "success"
            and report.get("synthetic_only") is True
            and report.get("agy_transport_verified") is False
            and report.get("live_execution_authorized") is False
            and type(report.get("model_requests")) is int and report["model_requests"] == 0
            and valid_evidence(report.get("evidence"))
            and "closed_input_write_error" not in report["evidence"]
            and not evidence_failures(report["evidence"]))


def _result(status, reason, evidence=None):
    return {"status": status, "reason": reason, "synthetic_only": True,
            "evidence": evidence, "agy_transport_verified": False,
            "current_input_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}


def smoke(scenario="success"):
    """Bounded native probe; fixed allowlisted scenarios only."""
    if scenario not in SCENARIOS:
        raise ValueError("INVALID_NATIVE_FIXTURE_SCENARIO")
    if os.name != "nt":
        return _result(UNKNOWN, "WINDOWS_REQUIRED")
    from .wp5_owned_job import run_worker
    phase = "WORKER_TEMP_SETUP_FAILED"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            phase = "WORKER_PROCESS_UNAVAILABLE"
            p = run_worker(cwd=tmp, scenario=scenario)
            if p.returncode:
                return _result(UNKNOWN, "WORKER_NONZERO_EXIT")
            phase = "WORKER_RESULT_READ_FAILED"
            result_file = Path(tmp) / "result.json"
            if not result_file.is_file():
                return _result(UNKNOWN, "WORKER_RESULT_MISSING")
            with result_file.open("rb") as f:
                raw = f.read(2049)
            phase = "WORKER_TEMP_CLEANUP_FAILED"
    except subprocess.TimeoutExpired:
        return _result(UNKNOWN, "WORKER_TIMEOUT")
    except (OSError, ValueError, subprocess.SubprocessError):
        return _result(UNKNOWN, phase)
    if len(raw) > 2048:
        return _result(UNKNOWN, "WORKER_OUTPUT_LIMIT")
    try:
        evidence = json.loads(raw)
    except (ValueError, UnicodeError):
        return _result(UNKNOWN, "WORKER_INVALID_JSON")
    if isinstance(evidence, dict) and set(evidence) == {"native_error"}:
        reason = evidence["native_error"]
        if reason in ("PIPE", "CONPTY", "ATTRIBUTE_SIZE", "ATTRIBUTE_INIT", "ATTRIBUTE_SET",
                      "CHILD_CREATE", "CLOSED_INPUT_CHILD_EXIT", "DRAIN_TIMEOUT", "NATIVE_WORKER_FAILURE"):
            return _result(UNKNOWN, "NATIVE_" + reason)
        return _result(UNKNOWN, "INVALID_WORKER_EVIDENCE")
    if not valid_evidence(evidence):
        return _result(UNKNOWN, "INVALID_WORKER_EVIDENCE")
    failures = evidence_failures(evidence)
    result = (_result(PASS, "FIXED_SYNTHETIC_CHILD_ONLY", evidence) if not failures and scenario == "success"
              else _result(UNKNOWN, "INCOMPLETE_SYNTHETIC_EVIDENCE", evidence))
    result["scenario"] = scenario
    if scenario != "success":
        result["fault_verified"] = fault_verified(scenario, evidence)
    result["child_exit_stage"] = CHILD_EXIT_STAGES.get(evidence["exit_code"], "UNCLASSIFIED")
    if failures:
        result["failed_predicates"] = failures
    return result


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--fixture-child" and args[1] in SCENARIOS and os.name == "nt":
        try:
            raise SystemExit(_native_child(args[1]))
        except (OSError, ValueError, AttributeError, TypeError):
            raise SystemExit(21)
    if os.name != "nt" or not (args == ["--worker"] or
            (len(args) == 2 and args[0] == "--worker" and args[1] in (*FAULT_SCENARIOS, "job_watchdog"))):
        raise SystemExit(2)
    try:
        try:
            evidence = _native_worker(args[1] if len(args) == 2 else "success")
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            code = str(exc)
            evidence = {"native_error": code if code in (
                "PIPE", "CONPTY", "ATTRIBUTE_SIZE", "ATTRIBUTE_INIT", "ATTRIBUTE_SET",
                "CHILD_CREATE", "CLOSED_INPUT_CHILD_EXIT", "DRAIN_TIMEOUT") else "NATIVE_WORKER_FAILURE"}
        # Fixed filename in the isolated parent-created worker directory.
        # ConPTY setup may alter stdout behavior; never depend on it for result IPC.
        with Path("result.json").open("xb") as f:
            f.write(json.dumps(evidence, ensure_ascii=True).encode("ascii"))
            f.flush()
            os.fsync(f.fileno())
    except (OSError, ValueError, AttributeError, TypeError):
        raise SystemExit(1)
