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
CHILD = (
    "import hashlib,os,sys;"
    "print('WP5_SYNTHETIC_READY',flush=True);"
    "data=sys.stdin.readline().rstrip('\\r\\n');"
    "print('WP5_HASH_'+hashlib.sha256(data.encode('ascii')).hexdigest(),flush=True);"
    "print('WP5_PID_'+str(os.getpid())+'_END',flush=True);"
    "print('WP5_SYNTHETIC_CONPTY_OK',flush=True);"
    "ack=sys.stdin.readline().rstrip('\\r\\n');"
    "sys.exit(0 if data=='wp5-fixed-fixture' and ack=='wp5-fixed-ack' else 7)"
)
PASS = "SYNTHETIC_TRANSPORT_PASS"
UNKNOWN = "SYNTHETIC_TRANSPORT_UNKNOWN"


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


def _native_worker():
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

    def send_fixed(payload):
        # One bounded write. Never retry a partial or failed write.
        wire = payload + b"\r"
        got = D()
        buf = ct.create_string_buffer(wire)
        return bool(write(win, buf, len(wire), ct.byref(got), None)) and got.value == len(wire)

    def close_owned(handle):
        if handle.value:
            close(handle)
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
        command = ct.create_unicode_buffer(subprocess.list2cmdline([sys.executable, "-I", "-S", "-c", CHILD]))
        if not create(sys.executable, command, None, None, False, 0x00080000,
                      None, None, ct.byref(si), ct.byref(info)):
            raise OSError("CHILD_CREATE")
        close_owned(rin)
        close_owned(wout)
        # Do not let a short-lived child exit before its output is observed.
        # The fixed ACK is transport control, not a second submission.
        if ready.wait(4):
            input_written = send_fixed(FIXED_INPUT)
            if input_written and answer.wait(4):
                ack_written = send_fixed(FIXED_ACK)
        wait_result = wait(info.hProcess, 5000)
        completed = wait_result == 0 and bool(exit_code(info.hProcess, ct.byref(code)))
    finally:
        if info.hProcess and not completed:
            terminate(info.hProcess, 1)
            wait(info.hProcess, 2000)
        if initialized:
            del_attr(ct.cast(attrs, P))
        if info.hThread:
            close(info.hThread)
        if info.hProcess:
            close(info.hProcess)
        close_owned(rin)
        close_owned(wout)
        close_owned(win)
        if pc.value:
            close_pc(pc)
        if reader is not None:
            reader.join(4)
        if reader is None or not reader.is_alive():
            close_owned(rout)
    if reader is not None and reader.is_alive():
        raise OSError("DRAIN_TIMEOUT")
    data = bytes(collected)
    pid_marker = ("WP5_PID_" + str(info.dwProcessId) + "_END").encode("ascii")
    return {"completed": completed and code.value == 0, "drained": state["drained"],
            "truncated": state["truncated"], "marker_observed": MARKER in data,
            "output_bytes": len(data), "output_sha256": hashlib.sha256(data).hexdigest(),
            "ready_observed": READY in data, "input_written": input_written,
            "ack_written": ack_written, "input_hash_observed": INPUT_DIGEST in data,
            "pid_observed": bool(info.dwProcessId) and pid_marker in data,
            "wait_result": wait_result, "exit_code": code.value,
            "read_error": state["read_error"], "windows_build": sys.getwindowsversion().build}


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
    if evidence.get("read_error") not in (0, 109, 232):
        failures.append("UNEXPECTED_READ_ERROR")
    return failures


def _result(status, reason, evidence=None):
    return {"status": status, "reason": reason, "synthetic_only": True,
            "evidence": evidence, "agy_transport_verified": False,
            "current_input_identity": "UNKNOWN", "media_identity": "UNKNOWN",
            "live_execution_authorized": False, "model_requests": 0}


def smoke():
    """Bounded native probe; unsupported and incomplete evidence stays UNKNOWN."""
    if os.name != "nt":
        return _result(UNKNOWN, "WINDOWS_REQUIRED")
    phase = "WORKER_TEMP_SETUP_FAILED"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            phase = "WORKER_PROCESS_UNAVAILABLE"
            p = subprocess.run([sys.executable, "-I", "-S", str(Path(__file__).resolve()), "--worker"],
                               cwd=tmp, capture_output=True, timeout=25, check=False,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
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
                      "CHILD_CREATE", "DRAIN_TIMEOUT", "NATIVE_WORKER_FAILURE"):
            return _result(UNKNOWN, "NATIVE_" + reason)
        return _result(UNKNOWN, "INVALID_WORKER_EVIDENCE")
    booleans = ("completed", "drained", "truncated", "marker_observed",
                "ready_observed", "input_written", "ack_written", "input_hash_observed", "pid_observed")
    integers = ("wait_result", "exit_code", "read_error", "windows_build")
    if (not isinstance(evidence, dict) or set(evidence) != {*booleans, *integers, "output_bytes", "output_sha256"}
            or any(type(evidence[k]) is not int or not 0 <= evidence[k] <= 0xffffffff for k in integers)
            or any(type(evidence[k]) is not bool for k in booleans)
            or type(evidence["output_bytes"]) is not int
            or not 0 <= evidence["output_bytes"] <= MAX_BYTES
            or not isinstance(evidence["output_sha256"], str)
            or not re.fullmatch(r"[a-f0-9]{64}", evidence["output_sha256"])):
        return _result(UNKNOWN, "INVALID_WORKER_EVIDENCE")
    failures = evidence_failures(evidence)
    if not failures:
        return _result(PASS, "FIXED_SYNTHETIC_CHILD_ONLY", evidence)
    result = _result(UNKNOWN, "INCOMPLETE_SYNTHETIC_EVIDENCE", evidence)
    result["failed_predicates"] = failures
    return result


if __name__ == "__main__":
    if sys.argv[1:] != ["--worker"] or os.name != "nt":
        raise SystemExit(2)
    try:
        try:
            evidence = _native_worker()
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            code = str(exc)
            evidence = {"native_error": code if code in (
                "PIPE", "CONPTY", "ATTRIBUTE_SIZE", "ATTRIBUTE_INIT", "ATTRIBUTE_SET",
                "CHILD_CREATE", "DRAIN_TIMEOUT") else "NATIVE_WORKER_FAILURE"}
        # Fixed filename in the isolated parent-created worker directory.
        # ConPTY setup may alter stdout behavior; never depend on it for result IPC.
        with Path("result.json").open("xb") as f:
            f.write(json.dumps(evidence, ensure_ascii=True).encode("ascii"))
            f.flush()
            os.fsync(f.fileno())
    except (OSError, ValueError, AttributeError, TypeError):
        raise SystemExit(1)
