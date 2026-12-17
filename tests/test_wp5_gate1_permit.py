"""Test-only one-use permit rehearsal. No real adapter or external forwarding.

Only the tests create disposable SQLite state. A second table represents the
fake provider. Its entries are counted without a uniqueness constraint so a
duplicate forward attempt cannot be masked by the fake sink.
"""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


def _sha(value):
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def _request(slot):
    return {"route": "synthetic-generation", "slot": slot, "generation": 1,
            "contract": _sha("fixture-contract"), "model": "gemini-4-carbon",
            "effort": "high", "prompt": _sha(f"fixture-prompt-{slot}"),
            "media": _sha(f"fixture-media-{slot}"),
            "session": _sha(f"fixture-session-{slot}"),
            "permit": _sha(f"fixture-permit-{slot}")}


def _open(path):
    # Never create/reset a database during recovery. Tests own the fixture.
    con = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=15)
    con.execute("PRAGMA synchronous=FULL")
    return con


def _initialize(path):
    # Exclusive creation; a consumed fixture may never be reset in place.
    with path.open("xb"):
        pass
    con = _open(path)
    try:
        con.execute("CREATE TABLE slots (id INTEGER PRIMARY KEY CHECK(id IN (1,2)), "
                    "consumed INTEGER NOT NULL CHECK(consumed IN (0,1)))")
        con.executemany("INSERT INTO slots VALUES (?,0)", [(1,), (2,)])
        con.execute("CREATE TABLE fake_forwards (slot INTEGER NOT NULL)")
        con.commit()
    finally:
        con.close()


def _consume(path, request, now=0):
    # The identities and time are fixed synthetic approval inputs, not a live
    # auth protocol. No actual reservation, credentials or runtime are used.
    if not isinstance(request, dict) or type(request.get("slot")) is not int:
        return False
    slot = request["slot"]
    if (slot not in (1, 2) or type(request.get("generation")) is not int
            or request != _request(slot) or type(now) is not int or not 0 <= now < 10):
        return False
    con = _open(path)
    try:
        con.execute("BEGIN IMMEDIATE")
        changed = con.execute("UPDATE slots SET consumed=1 WHERE id=? AND consumed=0",
                              (slot,)).rowcount
        con.commit()  # Must succeed before the fake forward; never refund.
        return changed == 1
    finally:
        con.close()


def _dispatch(path, request, *, now=0, fault=None):
    if not _consume(path, request, now):
        return False
    if fault == "crash_before":
        os._exit(37)  # Only invoked by the test-owned isolated child.
    if fault == "stop_before":
        raise TimeoutError("fixture consumed before fake forward")
    con = _open(path)
    try:
        con.execute("INSERT INTO fake_forwards VALUES (?)", (request["slot"],))
        con.commit()
    finally:
        con.close()
    if fault == "crash_after":
        os._exit(37)
    if fault == "timeout":
        raise TimeoutError("fixture response unavailable")
    if fault == "disconnect":
        raise ConnectionError("fixture response disconnected")
    return True


def _counts(path):
    con = _open(path)
    try:
        return (con.execute("SELECT SUM(consumed) FROM slots").fetchone()[0],
                con.execute("SELECT COUNT(*) FROM fake_forwards").fetchone()[0])
    finally:
        con.close()


class Gate1SyntheticPermitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "fixture.sqlite"
        _initialize(self.path)

    def test_two_slots_no_retry_or_refund(self):
        self.assertTrue(_dispatch(self.path, _request(1)))
        self.assertFalse(_dispatch(self.path, _request(1)))
        self.assertTrue(_dispatch(self.path, _request(2)))
        self.assertFalse(_dispatch(self.path, _request(2)))
        self.assertFalse(_dispatch(self.path, _request(3)))
        self.assertEqual(_counts(self.path), (2, 2))
        with self.assertRaises(FileExistsError):
            _initialize(self.path)
        self.assertEqual(_counts(self.path), (2, 2))

    def test_invalid_identity_expiry_and_route(self):
        for key in _request(1):
            for value in (None, "different", True):
                with self.subTest(key=key, value=value):
                    request = {**_request(1), key: value}
                    self.assertFalse(_dispatch(self.path, request))
        self.assertFalse(_dispatch(self.path, {**_request(1), "extra": True}))
        self.assertFalse(_dispatch(self.path, _request(1), now=10))
        self.assertFalse(_dispatch(self.path, _request(1), now=-1))
        self.assertEqual(_counts(self.path), (0, 0))

    def test_ten_concurrent_requests(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            results = list(pool.map(lambda _: _dispatch(self.path, _request(1)), range(10)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(_counts(self.path), (1, 1))

    def test_timeout_disconnect_and_reopen(self):
        for slot, fault, error in ((1, "timeout", TimeoutError),
                                   (2, "disconnect", ConnectionError)):
            with self.assertRaises(error):
                _dispatch(self.path, _request(slot), fault=fault)
            self.assertFalse(_dispatch(self.path, _request(slot)))
        self.assertEqual(_counts(self.path), (2, 2))

    def test_consumed_before_forward_no_replay(self):
        with self.assertRaises(TimeoutError):
            _dispatch(self.path, _request(1), fault="stop_before")
        self.assertFalse(_dispatch(self.path, _request(1)))
        self.assertEqual(_counts(self.path), (1, 0))

    def test_process_crash_before_and_after_forward(self):
        child = ("import importlib.util,sys; from pathlib import Path; "
                 "s=importlib.util.spec_from_file_location('fixture',sys.argv[1]); "
                 "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                 "m._dispatch(Path(sys.argv[2]),m._request(int(sys.argv[3])),fault=sys.argv[4])")
        for slot, fault in ((1, "crash_before"), (2, "crash_after")):
            proc = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", child,
                                   str(Path(__file__).resolve()), str(self.path), str(slot), fault],
                                  capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 37, proc.stderr)
            self.assertFalse(_dispatch(self.path, _request(slot)))
        self.assertEqual(_counts(self.path), (2, 1))

    def test_missing_state_fails_closed(self):
        missing = Path(self.tmp.name) / "missing.sqlite"
        with self.assertRaises(sqlite3.OperationalError):
            _dispatch(missing, _request(1))
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
