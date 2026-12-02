"""Read-only static executable evidence. No AGY execution, network or credentials."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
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


def _inspect(path):
    """Internal parser; CLI restricts input to an explicitly named local PE."""
    digest = hashlib.sha256()
    matches = {s: False for s in NEEDLES}
    with path.open("rb") as f:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or not 64 <= before.st_size <= MAX_SIZE:
            raise ValueError("STATIC_FILE_SIZE_OR_TYPE")
        header = f.read(64)
        if header[:2] != b"MZ":
            raise ValueError("STATIC_NOT_PE")
        pe_offset = struct.unpack_from("<I", header, 60)[0]
        if not 64 <= pe_offset <= min(before.st_size - 26, 1024 * 1024):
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
        if not flags & 2 or flags & 0x2000 or opt_size < 2 or pe_offset + 24 + opt_size > before.st_size:
            raise ValueError("STATIC_NOT_EXECUTABLE")
        f.seek(0)
        tail = b""
        total = 0
        while True:
            raw = f.read(1024 * 1024)
            if not raw:
                break
            total += len(raw)
            if total > before.st_size:
                raise ValueError("STATIC_FILE_CHANGED")
            digest.update(raw)
            data = tail + raw
            for s in NEEDLES:
                if not matches[s]:
                    matches[s] = s.encode("ascii") in data or s.encode("utf-16-le") in data
            tail = data[-OVERLAP:]
        if total != before.st_size or _metadata(os.fstat(f.fileno())) != _metadata(before):
            raise ValueError("STATIC_FILE_CHANGED")
    if _metadata(path.stat()) != _metadata(before):
        raise ValueError("STATIC_PATH_CHANGED")
    return {"schema": "wp5_static_pe_evidence_v1", "status": "STATIC_PE_INSPECTED",
            "sha256": digest.hexdigest(), "bytes": total, "machine": machine,
            "optional_header_magic": magic, "fixed_literal_presence": matches,
            "agy_identity_attested": False, "native_mp4_delivery_verified": False,
            "provider_model_verified": False, "effective_effort_verified": False,
            "live_execution_authorized": False, "model_requests": 0}


def inspect_local_executable(filename):
    # No environment discovery, recursion, UNC shares, mapped network drive,
    # links, alternate data streams, or automatic configuration inspection.
    if os.name != "nt":
        raise ValueError("STATIC_WINDOWS_REQUIRED")
    path = Path(filename)
    if (not path.is_absolute() or len(path.drive) != 2 or path.drive[1] != ":"
            or path.name.lower() != "agy.exe" or ":" in str(path)[2:]
            or ".." in path.parts):
        raise ValueError("STATIC_EXPLICIT_LOCAL_AGY_EXE_REQUIRED")
    get_drive_type = ctypes.WinDLL("kernel32").GetDriveTypeW
    get_drive_type.argtypes = [ctypes.c_wchar_p]
    get_drive_type.restype = ctypes.c_uint
    if get_drive_type(path.anchor) != 3:  # DRIVE_FIXED only
        raise ValueError("STATIC_FIXED_DRIVE_REQUIRED")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if getattr(info, "st_file_attributes", 0) & 0x400 or part.is_symlink():
            raise ValueError("STATIC_REPARSE_POINT")
    return _inspect(path)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe", required=True)
    args = p.parse_args(argv)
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
