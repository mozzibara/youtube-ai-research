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
