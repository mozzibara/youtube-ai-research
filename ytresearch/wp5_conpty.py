"""WP5 synthetic ConPTY feasibility only. Never starts AGY or sends input.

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
CHILD = "import sys,time;sys.stdout.write('WP5_SYNTHETIC_CONPTY_OK\\n');sys.stdout.flush();time.sleep(0.2)"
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

    rin, win, rout, wout, pc = H(), H(), H(), H(), H()
    info = ProcInfo()
    attrs = None
    initialized = False
    reader = None
    collected = bytearray()
    state = {"truncated": False, "drained": False}
    completed = False
    code = D(259)

    def close_owned(handle):
        if handle.value:
            close(handle)
            handle.value = None

    def drain():
        buf = ct.create_string_buffer(4096)
        got = D()
        while True:
            if not read(rout, buf, len(buf), ct.byref(got), None):
                state["drained"] = ct.get_last_error() in (109, 232)
                break
            if got.value == 0:
                state["drained"] = True
                break
            remaining = MAX_BYTES - len(collected)
            collected.extend(buf.raw[:min(remaining, got.value)])
            if got.value > remaining:
                state["truncated"] = True

    try:
        if not pipe(ct.byref(rin), ct.byref(win), None, 0) or not pipe(ct.byref(rout), ct.byref(wout), None, 0):
            raise OSError("PIPE")
        if create_pc(Coord(80, 12), rin, wout, 0, ct.byref(pc)) != 0:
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
        completed = wait(info.hProcess, 8000) == 0 and bool(exit_code(info.hProcess, ct.byref(code)))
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
    return {"completed": completed and code.value == 0, "drained": state["drained"],
            "truncated": state["truncated"], "marker_observed": MARKER in data,
            "output_bytes": len(data), "output_sha256": hashlib.sha256(data).hexdigest()}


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
    booleans = ("completed", "drained", "truncated", "marker_observed")
    if (not isinstance(evidence, dict) or set(evidence) != {*booleans, "output_bytes", "output_sha256"}
            or any(type(evidence[k]) is not bool for k in booleans)
            or type(evidence["output_bytes"]) is not int
            or not 0 <= evidence["output_bytes"] <= MAX_BYTES
            or not isinstance(evidence["output_sha256"], str)
            or not re.fullmatch(r"[a-f0-9]{64}", evidence["output_sha256"])):
        return _result(UNKNOWN, "INVALID_WORKER_EVIDENCE")
    if (evidence["completed"] and evidence["drained"] and not evidence["truncated"]
            and evidence["marker_observed"] and evidence["output_bytes"] >= len(MARKER)):
        return _result(PASS, "FIXED_SYNTHETIC_CHILD_ONLY", evidence)
    return _result(UNKNOWN, "INCOMPLETE_SYNTHETIC_EVIDENCE", evidence)


if __name__ == "__main__":
    if sys.argv[1:] != ["--worker"] or os.name != "nt":
        raise SystemExit(2)
    try:
        evidence = _native_worker()
        # Fixed filename in the isolated parent-created worker directory.
        # ConPTY setup may alter stdout behavior; never depend on it for result IPC.
        with Path("result.json").open("xb") as f:
            f.write(json.dumps(evidence, ensure_ascii=True).encode("ascii"))
            f.flush()
            os.fsync(f.fileno())
    except (OSError, ValueError, AttributeError, TypeError):
        raise SystemExit(1)
