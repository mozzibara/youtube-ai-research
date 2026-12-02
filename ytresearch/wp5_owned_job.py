"""Fixed Windows fixture process ownership. No arbitrary executable or payload."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as w
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

H, D, P, S = w.HANDLE, w.DWORD, ct.c_void_p, ct.c_size_t
KILL_ON_CLOSE = 0x2000
JOB_LIST = 0x0002000D
SUSPENDED = 4
EXTENDED = 0x00080000
NO_WINDOW = 0x08000000
WAIT_TIMEOUT = 258
PIPE_CLOSURE_ERRORS = {109: "ERROR_BROKEN_PIPE", 232: "ERROR_NO_DATA"}


class Basic(ct.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ct.c_longlong),
                ("PerJobUserTimeLimit", ct.c_longlong), ("LimitFlags", D),
                ("MinimumWorkingSetSize", S), ("MaximumWorkingSetSize", S),
                ("ActiveProcessLimit", D), ("Affinity", S),
                ("PriorityClass", D), ("SchedulingClass", D)]


class IO(ct.Structure):
    _fields_ = [(name, ct.c_ulonglong) for name in
                ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                 "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class Extended(ct.Structure):
    _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO),
                ("ProcessMemoryLimit", S), ("JobMemoryLimit", S),
                ("PeakProcessMemoryUsed", S), ("PeakJobMemoryUsed", S)]


class Startup(ct.Structure):
    _fields_ = [("cb", D), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR),
                ("lpTitle", w.LPWSTR), ("dwX", D), ("dwY", D), ("dwXSize", D),
                ("dwYSize", D), ("dwXCountChars", D), ("dwYCountChars", D),
                ("dwFillAttribute", D), ("dwFlags", D), ("wShowWindow", w.WORD),
                ("cbReserved2", w.WORD), ("lpReserved2", P),
                ("hStdInput", H), ("hStdOutput", H), ("hStdError", H)]


class StartupEx(ct.Structure):
    _fields_ = [("StartupInfo", Startup), ("lpAttributeList", P)]


class ProcInfo(ct.Structure):
    _fields_ = [("hProcess", H), ("hThread", H), ("dwProcessId", D), ("dwThreadId", D)]


def _apis():
    k = ct.WinDLL("kernel32", use_last_error=True)
    def api(name, result, *args):
        f = getattr(k, name)
        f.restype, f.argtypes = result, args
        return f
    return api


def _run(cwd, scenario, *, probe=None):
    from . import wp5_conpty as c
    if os.name != "nt":
        raise OSError("WINDOWS_REQUIRED")
    if probe not in (None, "force_worker", "watchdog"):
        raise ValueError("INVALID_JOB_PROBE")
    if scenario not in c.SCENARIOS or (probe is not None and scenario != "success"):
        raise ValueError("INVALID_JOB_FIXTURE")
    api = _apis()
    create_job = api("CreateJobObjectW", H, P, w.LPCWSTR)
    set_job = api("SetInformationJobObject", w.BOOL, H, ct.c_int, P, D)
    query_job = api("QueryInformationJobObject", w.BOOL, H, ct.c_int, P, D, ct.POINTER(D))
    in_job = api("IsProcessInJob", w.BOOL, H, H, ct.POINTER(w.BOOL))
    current = api("GetCurrentProcess", H)
    init = api("InitializeProcThreadAttributeList", w.BOOL, P, D, D, ct.POINTER(S))
    update = api("UpdateProcThreadAttribute", w.BOOL, P, D, S, P, S, P, P)
    delete = api("DeleteProcThreadAttributeList", None, P)
    create = api("CreateProcessW", w.BOOL, w.LPCWSTR, w.LPWSTR, P, P, w.BOOL,
                 D, P, w.LPCWSTR, ct.POINTER(StartupEx), ct.POINTER(ProcInfo))
    resume = api("ResumeThread", D, H)
    wait = api("WaitForSingleObject", D, H, D)
    terminate = api("TerminateProcess", w.BOOL, H, D)
    terminate_job = api("TerminateJobObject", w.BOOL, H, D)
    exit_code = api("GetExitCodeProcess", w.BOOL, H, ct.POINTER(D))
    open_process = api("OpenProcess", H, D, w.BOOL, D)
    close = api("CloseHandle", w.BOOL, H)
    job = create_job(None, None)  # unnamed and non-inheritable
    if not job:
        raise OSError("JOB_CREATE")
    info, child, ptr, initialized = ProcInfo(), None, None, False
    evidence = {"worker_job_member": False, "child_job_member": False,
                "job_limit_readback": False, "worker_exit_verified": False,
                "child_exit_verified": False, "job_close_returned": False,
                "parent_already_in_job": None, "worker_force_terminated": False,
                "watchdog_timeout_observed": False, "handle_close_failures": 0}
    timed_out = False
    code = D()
    try:
        parent_member = w.BOOL()
        if not in_job(current(), None, ct.byref(parent_member)):
            raise OSError("PARENT_JOB_QUERY")
        evidence["parent_already_in_job"] = bool(parent_member.value)
        limits = Extended()
        limits.BasicLimitInformation.LimitFlags = KILL_ON_CLOSE
        readback = Extended()
        if (not set_job(job, 9, ct.byref(limits), ct.sizeof(limits))
                or not query_job(job, 9, ct.byref(readback), ct.sizeof(readback), None)
                or readback.BasicLimitInformation.LimitFlags != KILL_ON_CLOSE):
            raise OSError("JOB_LIMIT")
        evidence["job_limit_readback"] = True
        size = S()
        init(None, 1, 0, ct.byref(size))
        if not 0 < size.value <= 65536:
            raise OSError("JOB_ATTRIBUTE_SIZE")
        attrs = ct.create_string_buffer(size.value)
        ptr = ct.cast(attrs, P)
        if not init(ptr, 1, 0, ct.byref(size)):
            raise OSError("JOB_ATTRIBUTE_INIT")
        initialized = True
        jobs = (H * 1)(job)
        if not update(ptr, 0, JOB_LIST, ct.cast(jobs, P), ct.sizeof(jobs), None, None):
            raise OSError("JOB_ATTRIBUTE_SET")
        si = StartupEx()
        si.StartupInfo.cb = ct.sizeof(si)
        si.lpAttributeList = ptr
        executable = sys._base_executable
        args = [executable, "-I", "-S", str(Path(c.__file__).resolve()), "--worker"]
        if probe is not None:
            args.append("job_watchdog")
        elif scenario != "success":
            args.append(scenario)
        command = ct.create_unicode_buffer(subprocess.list2cmdline(args))
        # Creation-time job assignment, no breakaway and no inheritance of
        # our Job handle. Do not fall back to launching an uncontained worker.
        if not create(executable, command, None, None, False,
                      EXTENDED | SUSPENDED | NO_WINDOW, None, str(cwd),
                      ct.byref(si), ct.byref(info)):
            raise OSError("JOB_WORKER_CREATE")
        member = w.BOOL()
        if not in_job(info.hProcess, job, ct.byref(member)) or not member.value:
            # Still suspended; terminate only our newly created process.
            terminate(info.hProcess, 1)
            raise OSError("JOB_MEMBERSHIP")
        evidence["worker_job_member"] = True
        if resume(info.hThread) != 1:
            raise OSError("JOB_WORKER_RESUME")
        if probe is None:
            outcome = wait(info.hProcess, 25000)
            timed_out = outcome == WAIT_TIMEOUT
            if not timed_out and (outcome != 0 or not exit_code(info.hProcess, ct.byref(code))):
                raise OSError("JOB_WORKER_WAIT")
        else:
            # The same actual ConPTY worker creates a fixed child, then waits.
            # Open its process handle before cancellation and check job
            # membership. Never terminate a process selected by PID alone.
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                try:
                    raw = (Path(cwd) / "child.pid").read_bytes()
                    if 0 < len(raw) <= 10 and raw.isdigit():
                        child = open_process(0x00101000, False, int(raw))
                        if child:
                            break
                except FileNotFoundError:
                    pass
                if wait(info.hProcess, 0) != WAIT_TIMEOUT:
                    break
                time.sleep(0.025)
            member = w.BOOL()
            if (not child or not in_job(child, job, ct.byref(member)) or not member.value
                    or wait(child, 0) != WAIT_TIMEOUT):
                raise OSError("JOB_CHILD_NOT_OBSERVED")
            evidence["child_job_member"] = True
            if probe == "force_worker":
                if not terminate(info.hProcess, 23) or wait(info.hProcess, 5000) != 0:
                    raise OSError("JOB_FORCE_WORKER")
                evidence["worker_force_terminated"] = True
            else:
                if wait(info.hProcess, 250) != WAIT_TIMEOUT:
                    raise OSError("JOB_WATCHDOG_EXPECTED_TIMEOUT")
                evidence["watchdog_timeout_observed"] = True
    finally:
        if initialized:
            delete(ptr)
        # Closing the only owned Job handle kills remaining members. Check
        # independently retained process handles after closure.
        evidence["job_close_returned"] = bool(close(job))
        if not evidence["job_close_returned"]:
            terminate_job(job, 1)
            close(job)
        if info.hProcess:
            evidence["worker_exit_verified"] = wait(info.hProcess, 5000) == 0
        if child:
            evidence["child_exit_verified"] = wait(child, 5000) == 0
        for handle in (child, info.hThread, info.hProcess):
            if handle and not close(handle):
                evidence["handle_close_failures"] += 1
        if (not evidence["job_close_returned"] or evidence["handle_close_failures"]
                or (info.hProcess and not evidence["worker_exit_verified"])
                or (child and not evidence["child_exit_verified"])):
            raise OSError("JOB_CLEANUP_UNVERIFIED")
    if timed_out:
        raise subprocess.TimeoutExpired("fixed-worker", 25)
    if probe is not None:
        return evidence
    return SimpleNamespace(returncode=code.value)


def run_worker(*, cwd, scenario):
    return _run(cwd, scenario)


def lifecycle_probe(probe):
    if probe not in ("force_worker", "watchdog"):
        raise ValueError("INVALID_JOB_PROBE")
    with tempfile.TemporaryDirectory() as tmp:
        return {"schema": "wp5_owned_job_fixture_v1", "scenario": probe,
                "synthetic_only": True, "live_execution_authorized": False,
                "model_requests": 0, "console_server_cleanup_verified": False,
                **_run(tmp, "success", probe=probe)}


def broken_pipe_probe():
    """Real anonymous-pipe error; not an AGY/ConPTY endpoint."""
    if os.name != "nt":
        raise OSError("WINDOWS_REQUIRED")
    api = _apis()
    pipe = api("CreatePipe", w.BOOL, ct.POINTER(H), ct.POINTER(H), P, D)
    close = api("CloseHandle", w.BOOL, H)
    write = api("WriteFile", w.BOOL, H, P, D, ct.POINTER(D), P)
    reader, writer = H(), H()
    if not pipe(ct.byref(reader), ct.byref(writer), None, 0):
        raise OSError("FIXTURE_PIPE_CREATE")
    try:
        if not close(reader):
            raise OSError("FIXTURE_PIPE_CLOSE")
        reader = H()
        payload = b"wp5-fixed-pipe"
        got = D()
        ct.set_last_error(0)
        ok = bool(write(writer, ct.create_string_buffer(payload), len(payload), ct.byref(got), None))
        error = 0 if ok else ct.get_last_error()
    finally:
        results = [bool(close(handle)) for handle in (reader, writer) if handle]
        if not all(results):
            raise OSError("FIXTURE_PIPE_CLEANUP")
    return {"schema": "wp5_broken_pipe_fixture_v1", "synthetic_only": True,
            "write_ok": ok, "write_error": error, "write_error_name": PIPE_CLOSURE_ERRORS.get(error, "UNCLASSIFIED"),
            "requested": len(payload),
            "written": got.value, "attempts": 1, "handle_cleanup_verified": True,
            "live_execution_authorized": False, "model_requests": 0}


def current_handle_count():
    """Count only the current parent process handles, not global kernel resources."""
    if os.name != "nt":
        raise OSError("WINDOWS_REQUIRED")
    api = _apis()
    current = api("GetCurrentProcess", H)
    count = api("GetProcessHandleCount", w.BOOL, H, ct.POINTER(D))
    value = D()
    if not count(current(), ct.byref(value)):
        raise OSError("PARENT_HANDLE_COUNT")
    return value.value
