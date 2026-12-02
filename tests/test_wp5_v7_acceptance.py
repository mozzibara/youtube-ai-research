import hashlib
import os
from pathlib import Path
import struct
import tempfile
import unittest

from ytresearch import wp5_static_media as s
from ytresearch import wp5_v7_acceptance as a


class StaticTests(unittest.TestCase):
    def test_fixed_literal_only_no_delivery_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agy.exe"
            raw = bytearray(1024 * 1024 + 128)
            raw[:2] = b"MZ"
            struct.pack_into("<I", raw, 60, 64)
            raw[64:68] = b"PE\0\0"
            struct.pack_into("<H", raw, 68, 0x8664)
            struct.pack_into("<HHH", raw, 84, 2, 2, 0x20b)
            raw[1024*1024-3:1024*1024+6] = b"video/mp4"
            path.write_bytes(raw)
            e = s._inspect(path)
            self.assertEqual(e["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertTrue(e["fixed_literal_presence"]["video/mp4"])
            self.assertFalse(e["fixed_literal_presence"]["audio/wav"])
            self.assertFalse(e["native_mp4_delivery_verified"])
            self.assertFalse(e["agy_identity_attested"])
            self.assertNotIn(str(path), str(e))
            path.write_bytes(b"x"*64)
            with self.assertRaisesRegex(ValueError, "NOT_PE"):
                s._inspect(path)

    def test_identity_mismatch_is_not_ignored(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agy.exe"
            raw = bytearray(128)
            raw[:2] = b"MZ"
            struct.pack_into("<I", raw, 60, 64)
            raw[64:68] = b"PE\0\0"
            struct.pack_into("<H", raw, 68, 0x8664)
            struct.pack_into("<HHH", raw, 84, 2, 2, 0x20b)
            path.write_bytes(raw)
            with patch.object(s, "_identity", side_effect=[(128, "a"), (128, "a"), (128, "b")]):
                with self.assertRaisesRegex(ValueError, "STATIC_PATH_CHANGED"):
                    s._inspect(path)
            with patch.object(s, "_identity", side_effect=[(128, "a"), (128, "b")]):
                with self.assertRaisesRegex(ValueError, "STATIC_FILE_CHANGED"):
                    s._inspect(path)

    def test_normalized_path_comparison_remains_fail_closed(self):
        expected = r"C:\Users\RunnerAdmin\AppData\Local\Temp\fixture\agy.exe"
        s._require_normalized_path_match(
            r"\\?\C:\USERS\RunnerAdmin\AppData\Local\Temp\fixture\agy.exe", expected)
        for invalid in (r"C:\Users\RunnerAdmin\AppData\Local\Temp\fixture\agy.exe",
                        r"\\?\UNC\server\share\agy.exe",
                        r"\\?\GLOBALROOT\Device\HarddiskVolume1\agy.exe",
                        r"\\?\D:\Users\RunnerAdmin\AppData\Local\Temp\fixture\agy.exe",
                        r"\\?\C:\Users\RunnerAdmin\AppData\Local\Temp\other\agy.exe",
                        r"\\?\C:\Users\RunnerAdmin\AppData\Local\Temp\fixture\agy.exe:stream",
                        r"\\?\C:\Users\RUNNER~1\AppData\Local\Temp\fixture\agy.exe"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                s._require_normalized_path_match(invalid, expected)

    @unittest.skipUnless(os.name == "nt", "Windows native file handle only")
    def test_native_identity_and_denied_write_sharing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agy.exe"
            raw = bytearray(128)
            raw[:2] = b"MZ"
            struct.pack_into("<I", raw, 60, 64)
            raw[64:68] = b"PE\0\0"
            struct.pack_into("<H", raw, 68, 0x8664)
            struct.pack_into("<HHH", raw, 84, 2, 2, 0x20b)
            path.write_bytes(raw)
            with s._open_read(path) as first, s._open_read(path) as second:
                self.assertEqual(s._identity(first), s._identity(second))
                with self.assertRaises(OSError):
                    with path.open("r+b"):
                        pass
            result = s.inspect_local_executable(str(path))
            self.assertEqual(result["identity_check"], "WINDOWS_NATIVE_FILE_ID_128")
            self.assertTrue(result["write_delete_sharing_denied"])
            self.assertFalse(result["agy_identity_attested"])
            # Exercise the same real fixture through a short alias if this
            # volume exposes one; the canonical input is always tested.
            import ctypes
            from ctypes import wintypes as w
            short = ctypes.WinDLL("kernel32", use_last_error=True).GetShortPathNameW
            short.argtypes = [w.LPCWSTR, w.LPWSTR, w.DWORD]
            short.restype = w.DWORD
            buf = ctypes.create_unicode_buffer(32768)
            size = short(str(path), buf, len(buf))
            if 0 < size < len(buf) and buf.value.casefold() != str(path).casefold():
                self.assertEqual(s.inspect_local_executable(buf.value)["sha256"], result["sha256"])

    def test_preparation_does_not_authorize_or_attest_historical_hash(self):
        from unittest.mock import patch
        with patch.object(s, "inspect_local_executable", return_value={"sha256": s.HISTORICAL_AGY_SHA256}):
            result = s.prepare("unused")
        self.assertTrue(result["historical_sha256_match"])
        self.assertFalse(result["historical_sha256_is_current_trust_anchor"])
        self.assertFalse(result["live_execution_authorized"])
        self.assertFalse(result["current_ledger_rechecked"])
        self.assertFalse(result["release_ready"])
        self.assertEqual(result["approved_new_model_calls"], 0)
        self.assertIsNone(result["actual_provider_requests"])
        with patch.object(s, "inspect_local_executable", side_effect=OSError("private")):
            blocked = s.prepare("unused")
        self.assertEqual(blocked["status"], "STATIC_CHECK_BLOCKED")
        self.assertNotIn("private", str(blocked))

    def test_platform_scope(self):
        if os.name != "nt":
            with self.assertRaisesRegex(ValueError, "WINDOWS_REQUIRED"):
                s.inspect_local_executable("agy.exe")
        else:
            with self.assertRaisesRegex(ValueError, "EXPLICIT_LOCAL"):
                s.inspect_local_executable("agy.exe")


class AcceptanceTests(unittest.TestCase):
    def test_aggregate_never_promotes_live_or_ci(self):
        e = a.summarize(native={"status": "SYNTHETIC_TRANSPORT_PASS"},
                        jobs={"force_worker": {"child_exit_verified": True}},
                        pipe={"write_error": 109},
                        static_report={"native_mp4_delivery_verified": True})
        for key in ("OFFLINE_IMPLEMENTATION_COMPLETE", "OFFLINE_REGRESSION_VERIFIED",
                    "SYNTHETIC_NATIVE_TRANSPORT_VERIFIED", "OWNED_PROCESS_LIFECYCLE_VERIFIED",
                    "ACTUAL_AGY_TRANSPORT_VERIFIED", "NATIVE_MP4_DELIVERY_VERIFIED",
                    "PROVIDER_MODEL_VERIFIED", "EFFECTIVE_EFFORT_VERIFIED"):
            self.assertEqual(e[key], "UNKNOWN")
        self.assertFalse(e["LIVE_EXECUTION_AUTHORIZED"])
        self.assertFalse(e["RELEASE_READY"])
        self.assertEqual(e["release"], "HOLD")
        self.assertEqual(e["provider_usage"], "UNKNOWN")

    def test_pipe_strict_predicate(self):
        good = {"schema": "wp5_broken_pipe_fixture_v1", "synthetic_only": True,
                "write_ok": False, "write_error": 109, "write_error_name": "ERROR_BROKEN_PIPE",
                "requested": len(b"wp5-fixed-pipe"),
                "written": 0, "attempts": 1, "model_requests": 0,
                "handle_cleanup_verified": True, "live_execution_authorized": False}
        self.assertTrue(a._pipe_ok(good))
        self.assertTrue(a._pipe_ok({**good, "write_error": 232, "write_error_name": "ERROR_NO_DATA"}))
        self.assertFalse(a._pipe_ok({**good, "write_error": 232}))
        for error in (0, 5, 6, 995, True):
            self.assertFalse(a._pipe_ok({**good, "write_error": error, "write_error_name": "UNCLASSIFIED"}))
        self.assertFalse(a._pipe_ok({**good, "attempts": True}))
        self.assertFalse(a._pipe_ok({**good, "written": 1}))
        self.assertEqual(a.summarize(pipe=good)["OS_BROKEN_PIPE_VERIFIED"], "STRUCTURAL_PASS_ONLY")
