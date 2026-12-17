"""Explicit stale-lock review for local Windows WP5 controller locks.

Never kill a process, infer provider cancellation, refund a reservation,
remove a claim, or start a model. Legacy opaque locks remain manual review.
The recovery guard serializes cooperating controllers only.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import uuid

from . import research_batch as b
from . import transcript_controller as c

LOCK = Path("phase2-batches/live-controller.lock")
GUARD = Path("phase2-batches/wp5-lock-review.lock")
ARCHIVE = Path("wp4-production/lock-reviews")


def owner_record(raw):
    obj = b.parse_json(raw)
    if (not isinstance(obj, dict) or set(obj) != {"schema", "pid", "token"}
            or obj["schema"] != "wp5_controller_lock_v1"
            or type(obj["pid"]) is not int or not 0 < obj["pid"] <= 0xffffffff
            or not isinstance(obj["token"], str) or not re.fullmatch(r"[a-f0-9]{32}", obj["token"])
            or raw != b.json_bytes(obj)):
        raise b.BatchError("WP5_STALE_LOCK_OWNER_UNVERIFIED")
    return obj


def process_state(pid):
    # A reused PID or access-denied process is treated as active/unknown.
    if os.name != "nt" or type(pid) is not int or not 0 < pid <= 0xffffffff:
        return "UNKNOWN"
    if pid == os.getpid():
        return "RUNNING"
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return "NOT_RUNNING" if ctypes.get_last_error() == 87 else "UNKNOWN"
    try:
        result = kernel.WaitForSingleObject(handle, 0)
        return {0: "NOT_RUNNING", 258: "RUNNING"}.get(result, "UNKNOWN")
    finally:
        kernel.CloseHandle(handle)


def inspect(root):
    root = b.safe_root(root)
    path = b.safe_path(root, LOCK)
    guard = b.safe_path(root, GUARD)
    result = {"lock_present": path.exists(), "review_guard_present": guard.exists(),
              "owner_process_state": "UNKNOWN", "release_eligible": False,
              "provider_cancellation": False, "model_requests": 0}
    if path.exists():
        raw = b.read_bytes(path, 4096)
        result["lock_sha256"] = b.digest(raw)
        try:
            owner = owner_record(raw)
        except (b.BatchError, ValueError, TypeError, UnicodeError):
            return result
        state = process_state(owner["pid"])
        result["owner_process_state"] = state
        result["release_eligible"] = state == "NOT_RUNNING" and not guard.exists()
    return result


def release(root, expected_sha, *, actor, reason, local_owner_confirmed=False,
            sessions_inactive_confirmed=False):
    if local_owner_confirmed is not True or sessions_inactive_confirmed is not True:
        raise b.BatchError("WP5_STALE_LOCK_OPERATOR_ATTESTATION_REQUIRED")
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_sha):
        raise b.BatchError("WP5_STALE_LOCK_SHA_REQUIRED")
    proof = c.review_digest(actor, reason)
    root = b.safe_root(root)
    if not b.safe_path(root, Path("wp4-production/policy.json")).is_file():
        raise b.BatchError("WP5_STALE_LOCK_PRODUCTION_ROOT_REQUIRED")
    guard = b.safe_path(root, GUARD)
    path = b.safe_path(root, LOCK)
    token = b.json_bytes({"schema": "wp5_lock_review_guard_v1", "token": uuid.uuid4().hex})
    with guard.open("xb") as handle:
        handle.write(token)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        raw = b.read_bytes(path, 4096)
        if b.digest(raw) != expected_sha:
            raise b.BatchError("WP5_STALE_LOCK_CHANGED")
        owner = owner_record(raw)
        if process_state(owner["pid"]) != "NOT_RUNNING":
            raise b.BatchError("WP5_STALE_LOCK_OWNER_NOT_PROVEN_INACTIVE")
        rec = {"schema": "wp5_stale_lock_release_v1", "lock_sha256": expected_sha,
               "review_sha256": proof, "local_owner_confirmed": True,
               "sessions_inactive_confirmed": True, "owner_process_state": "NOT_RUNNING",
               "provider_cancellation": False}
        b.write_once(root, ARCHIVE / expected_sha / "original-lock.json", raw)
        b.write_once(root, ARCHIVE / expected_sha / "review.json", b.json_bytes(rec))
        if b.read_bytes(path, 4096) != raw or process_state(owner["pid"]) != "NOT_RUNNING":
            raise b.BatchError("WP5_STALE_LOCK_CHANGED")
        if b.read_bytes(guard, 4096) != token:
            raise b.BatchError("WP5_LOCK_REVIEW_OWNERSHIP_LOST")
        path.unlink()
        return {"status": "STALE_LOCK_RELEASED_REVIEW_REQUIRED", "lock_sha256": expected_sha,
                "reservations_changed": False, "provider_cancellation": False,
                "live_execution_authorized": False, "model_requests": 0}
    finally:
        if not guard.is_file() or b.read_bytes(guard, 4096) != token:
            raise b.BatchError("WP5_LOCK_REVIEW_OWNERSHIP_LOST")
        guard.unlink()
