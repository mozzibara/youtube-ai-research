"""Read-only static executable evidence. No AGY execution, network or credentials."""
from __future__ import annotations

import argparse
import ctypes
from contextlib import contextmanager
import hashlib
import json
import ntpath
import os
from pathlib import Path
import stat
import struct

MAX_SIZE = 512 * 1024 * 1024
NEEDLES = ("video/mp4", "audio/mp4", "audio/wav", "embeddedContext",
           "resource_link", "session/prompt", "videoMetadata", "inlineData")
OVERLAP = max(len(s.encode("utf-16-le")) for s in NEEDLES) - 1


def _metadata(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


@contextmanager
def _open_read(path):
    """On Windows deny write/delete sharing and open the final entry itself."""
    if os.name != "nt":
        with path.open("rb") as f:
            yield f
        return
    import msvcrt
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    create = k.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p,
                       w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    close = k.CloseHandle
    close.argtypes, close.restype = [w.HANDLE], w.BOOL
    handle = create(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle in (None, 0, ctypes.c_void_p(-1).value):
        raise OSError("STATIC_READ_HANDLE_UNAVAILABLE")
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        close(handle)
        raise
    try:
        f = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with f:
        yield f


def _identity(f):
    """Use identical handle APIs for both observations; never stat vs fstat."""
    if os.name != "nt":
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("STATIC_FILE_SIZE_OR_TYPE")
        return st.st_size, _metadata(st)
    import msvcrt
    from ctypes import wintypes as w
    class Info(ctypes.Structure):
        _fields_ = [("attributes", w.DWORD), ("created", w.FILETIME),
                    ("accessed", w.FILETIME), ("written", w.FILETIME),
                    ("volume", w.DWORD), ("size_high", w.DWORD),
                    ("size_low", w.DWORD), ("links", w.DWORD),
                    ("index_high", w.DWORD), ("index_low", w.DWORD)]
    class FileId(ctypes.Structure):
        _fields_ = [("volume", ctypes.c_ulonglong), ("id", ctypes.c_ubyte * 16)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    query = k.GetFileInformationByHandle
    query.argtypes, query.restype = [w.HANDLE, ctypes.POINTER(Info)], w.BOOL
    query_id = k.GetFileInformationByHandleEx
    query_id.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    query_id.restype = w.BOOL
    file_type = k.GetFileType
    file_type.argtypes, file_type.restype = [w.HANDLE], w.DWORD
    handle = msvcrt.get_osfhandle(f.fileno())
    info, identity = Info(), FileId()
    if (file_type(handle) != 1 or not query(handle, ctypes.byref(info))
            or info.attributes & (0x10 | 0x400)
            or not query_id(handle, 18, ctypes.byref(identity), ctypes.sizeof(identity))
            or not any(identity.id)):
        raise ValueError("STATIC_HANDLE_IDENTITY_UNAVAILABLE")
    size = (info.size_high << 32) | info.size_low
    return size, (identity.volume, bytes(identity.id), size,
                  info.written.dwHighDateTime, info.written.dwLowDateTime,
                  info.created.dwHighDateTime, info.created.dwLowDateTime,
                  info.attributes)


def _validate_local_path(path):
    if (not path.is_absolute() or len(path.drive) != 2 or path.drive[1] != ":"
            or path.name.lower() != "agy.exe" or ":" in str(path)[2:]
            or ".." in path.parts):
        raise ValueError("STATIC_EXPLICIT_LOCAL_AGY_EXE_REQUIRED")
    get_drive_type = ctypes.WinDLL("kernel32").GetDriveTypeW
    get_drive_type.argtypes = [ctypes.c_wchar_p]
    get_drive_type.restype = ctypes.c_uint
    if get_drive_type(path.anchor) != 3:
        raise ValueError("STATIC_FIXED_DRIVE_REQUIRED")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if getattr(info, "st_file_attributes", 0) & 0x400 or part.is_symlink():
            raise ValueError("STATIC_REPARSE_POINT")


def _long_local_path(path):
    # Resolve only Windows name spelling (including existing 8.3 aliases),
    # not symlink targets. Both original and expanded paths are validated.
    from ctypes import wintypes as w
    _validate_local_path(path)
    fn = ctypes.WinDLL("kernel32", use_last_error=True).GetLongPathNameW
    fn.argtypes = [w.LPCWSTR, w.LPWSTR, w.DWORD]
    fn.restype = w.DWORD
    buf = ctypes.create_unicode_buffer(32768)
    size = fn(str(path), buf, len(buf))
    if not 0 < size < len(buf):
        raise ValueError("STATIC_LONG_PATH_UNAVAILABLE")
    long_path = Path(buf.value)
    _validate_local_path(long_path)
    if ntpath.normcase(long_path.drive) != ntpath.normcase(path.drive):
        raise ValueError("STATIC_LONG_PATH_DRIVE_CHANGED")
    return long_path


def _require_normalized_path_match(final, expected):
    # Handle result must be a local DOS path with the documented extended
    # prefix. Never accept UNC, device paths or an unrelated final target.
    if not final.startswith("\\\\?\\"):
        raise ValueError("STATIC_RESOLVED_PATH_PREFIX")
    actual = final[4:]
    drive, rest = ntpath.splitdrive(actual)
    if (len(drive) != 2 or drive[1] != ":" or not drive[0].isascii()
            or not drive[0].isalpha() or not rest.startswith("\\")
            or ":" in rest or ntpath.basename(actual).lower() != "agy.exe"):
        raise ValueError("STATIC_RESOLVED_PATH_NOT_LOCAL_AGY")
    if ntpath.normcase(actual) != ntpath.normcase(str(expected)):
        raise ValueError("STATIC_RESOLVED_PATH_MISMATCH")


def _check_resolved_handle_path(f, path):
    # Reject a changed ancestor resolving to a different path or network
    # target. This is a bounded local check, not an adversarial filesystem sandbox.
    import msvcrt
    from ctypes import wintypes as w
    fn = ctypes.WinDLL("kernel32", use_last_error=True).GetFinalPathNameByHandleW
    fn.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD]
    fn.restype = w.DWORD
    buf = ctypes.create_unicode_buffer(32768)
    size = fn(msvcrt.get_osfhandle(f.fileno()), buf, len(buf), 0)
    if not 0 < size < len(buf):
        raise ValueError("STATIC_RESOLVED_PATH_UNAVAILABLE")
    # Compare the handle's normalized name to the independently expanded
    # requested name, not to the potentially abbreviated input spelling.
    expected = _long_local_path(path)
    _require_normalized_path_match(buf.value, expected)
    _validate_local_path(Path(buf.value[4:]))


def _inspect(path, *, strict_local=False):
    """Internal parser; CLI restricts input to an explicitly named local PE."""
    digest = hashlib.sha256()
    matches = {s: False for s in NEEDLES}
    with _open_read(path) as f:
        if strict_local:
            _check_resolved_handle_path(f, path)
        size, before = _identity(f)
        if not 64 <= size <= MAX_SIZE:
            raise ValueError("STATIC_FILE_SIZE_OR_TYPE")
        header = f.read(64)
        if header[:2] != b"MZ":
            raise ValueError("STATIC_NOT_PE")
        pe_offset = struct.unpack_from("<I", header, 60)[0]
        if not 64 <= pe_offset <= min(size - 26, 1024 * 1024):
            raise ValueError("STATIC_PE_OFFSET")
        f.seek(pe_offset)
        pe = f.read(26)
        if pe[:4] != b"PE\0\0" or len(pe) != 26:
            raise ValueError("STATIC_NOT_PE")
        machine = struct.unpack_from("<H", pe, 4)[0]
        opt_size, flags = struct.unpack_from("<HH", pe, 20)
        magic = struct.unpack_from("<H", pe, 24)[0]
        if (machine, magic) not in ((0x14c, 0x10b), (0x8664, 0x20b), (0xaa64, 0x20b)):
            raise ValueError("STATIC_PE_ARCH")
        if not flags & 2 or flags & 0x2000 or opt_size < 2 or pe_offset + 24 + opt_size > size:
            raise ValueError("STATIC_NOT_EXECUTABLE")
        f.seek(0)
        tail = b""
        total = 0
        while True:
            raw = f.read(1024 * 1024)
            if not raw:
                break
            total += len(raw)
            if total > size:
                raise ValueError("STATIC_FILE_CHANGED")
            digest.update(raw)
            data = tail + raw
            for s in NEEDLES:
                if not matches[s]:
                    matches[s] = s.encode("ascii") in data or s.encode("utf-16-le") in data
            tail = data[-OVERLAP:]
        if total != size or _identity(f) != (size, before):
            raise ValueError("STATIC_FILE_CHANGED")
        # Reopen while the first handle still denies write/delete on Windows.
        if strict_local:
            _validate_local_path(path)
        with _open_read(path) as reopened:
            if strict_local:
                _check_resolved_handle_path(reopened, path)
            if _identity(reopened) != (size, before):
                raise ValueError("STATIC_PATH_CHANGED")
    return {"schema": "wp5_static_pe_evidence_v1", "status": "STATIC_PE_INSPECTED",
            "sha256": digest.hexdigest(), "bytes": total, "machine": machine,
            "optional_header_magic": magic, "fixed_literal_presence": matches,
            "identity_check": "WINDOWS_NATIVE_FILE_ID_128" if os.name == "nt" else "POSIX_HANDLE_STAT",
            "write_delete_sharing_denied": os.name == "nt",
            "agy_identity_attested": False, "native_mp4_delivery_verified": False,
            "provider_model_verified": False, "effective_effort_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def inspect_local_executable(filename):
    # No environment discovery, recursion, UNC shares, mapped network drive,
    # links, alternate data streams, or automatic configuration inspection.
    if os.name != "nt":
        raise ValueError("STATIC_WINDOWS_REQUIRED")
    path = Path(filename)
    _validate_local_path(path)
    return _inspect(path, strict_local=True)


HISTORICAL_AGY_SHA256 = "eaec8e3fc809df032dd8c496a86f6d53351942ec6c5cb7215d04f2c72a85bff8"


def prepare(exe):
    """Standalone zero-connection operator preparation; stdout only."""
    report = {"schema": "wp5_v9_readonly_operator_preparation_v1",
              "status": "STATIC_CHECK_BLOCKED", "python_version": list(__import__("sys").version_info[:3]),
              "actual_agy_transport_verified": False, "native_mp4_delivery_verified": False,
              "provider_model_verified": False, "effective_effort_verified": False,
              "current_ledger_rechecked": False, "historical_evidence_revalidated": False,
              "actual_provider_requests": None, "provider_usage": "UNKNOWN",
              "approved_new_model_calls": 0, "approved_new_agy_connections": 0,
              "approved_new_acp_connections": 0, "model_requests": 0,
              "agy_processes_started": 0, "acp_connections_opened": 0,
              "new_approvals_created": 0, "new_reservations_created": 0,
              "production_ledger_modified": False, "replay_authorized": False,
              "automatic_model_fallback": False, "automatic_transport_fallback": False,
              "live_execution_authorized": False, "release_ready": False, "release": "HOLD",
              "actual_transport": "BLOCKED",
              "next_required_evidence": [
                  "EXACT_HEAD_FULL_CI_SUCCESS", "CURRENT_TRUSTED_EXECUTABLE_IDENTITY",
                  "CURRENT_LEDGER_READONLY_VALIDATION", "EXPLICIT_NEW_CONNECTION_APPROVAL",
                  "SAME_SESSION_ISOLATED_PROMPT_AND_NATIVE_MP4",
                  "TRUSTED_PROVIDER_MODEL_AND_EFFECTIVE_EFFORT_NO_FALLBACK",
                  "DURABLE_INTENT_RESERVATION_AND_ONE_DISPATCH", "CORRELATED_RESPONSE_SETTLEMENT",
                  "OWNED_RESOURCE_CLEANUP", "HUMAN_FIDELITY_AND_EXPORT_REVIEW",
                  "SEPARATE_LIVE_APPROVAL"]}
    try:
        static = inspect_local_executable(exe)
    except (OSError, ValueError, struct.error):
        return {**report, "static": None, "historical_sha256_match": "UNKNOWN"}
    return {**report, "status": "STATIC_PREPARATION_COMPLETE_LIVE_BLOCKED", "static": static,
            "historical_sha256_match": static["sha256"] == HISTORICAL_AGY_SHA256,
            "historical_sha256_is_current_trust_anchor": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe", required=True)
    p.add_argument("--prepare", action="store_true", help="stdout-only operator readiness report")
    args = p.parse_args(argv)
    if args.prepare:
        result = prepare(args.exe)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] == "STATIC_PREPARATION_COMPLETE_LIVE_BLOCKED" else 1
    try:
        result = inspect_local_executable(args.exe)
    except (OSError, ValueError, struct.error):
        result = {"schema": "wp5_static_pe_evidence_v1", "status": "BLOCKED",
                  "native_mp4_delivery_verified": False, "live_execution_authorized": False,
                  "model_requests": 0}
        print(json.dumps(result, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
