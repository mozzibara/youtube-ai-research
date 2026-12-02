"""Real process interruption in disposable journal roots; fixed fixture only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_automation as a
from ytresearch import wp5_conpty as c
from ytresearch import wp5_native_rehearsal as n

# The child is a fixed test script, not a public adapter or user command.
CHILD = """
import os, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from ytresearch import wp5_automation as a, wp5_native_rehearsal as n, wp5_conpty as c
stage = sys.argv[2]
assert stage in ('before_worker', 'after_worker', 'after_receipt', 'after_seal')
root = Path.cwd()
journal = a.FixtureJournal(root, 2)
def checkpoint():
    with (root / 'crash-ready').open('xb') as f:
        f.write(b'READY')
        f.flush()
        os.fsync(f.fileno())
    time.sleep(60)
    raise RuntimeError('expected parent termination')
original_smoke = c.smoke
original_write = n.b.write_once
def smoke(scenario):
    if stage == 'before_worker':
        checkpoint()
    result = original_smoke(scenario)
    if not c.verified_success(result):
        raise RuntimeError('fixture failed')
    if stage == 'after_worker':
        checkpoint()
    return result
def write_once(root, rel, data):
    result = original_write(root, rel, data)
    parts = Path(rel).parts
    if ((stage == 'after_receipt' and 'native-receipts' in parts)
            or (stage == 'after_seal' and 'native-seals' in parts)):
        checkpoint()
    return result
c.smoke = smoke
n.b.write_once = write_once
n._run(journal)
raise RuntimeError('checkpoint missing')
"""


class NativeCrashTests(unittest.TestCase):
    def run_crash(self, stage, receipts, phase):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            journal = a.FixtureJournal(root, 2)
            proc = subprocess.Popen([sys.executable, "-I", "-c", CHILD,
                                     str(Path(__file__).resolve().parents[1]), stage],
                                    cwd=tmp, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    marker = root / "crash-ready"
                    if marker.is_file() and marker.read_bytes() == b"READY":
                        break
                    if proc.poll() is not None:
                        self.fail("fixed crash fixture exited before checkpoint")
                    time.sleep(.025)
                else:
                    self.fail("fixed crash fixture checkpoint timeout")
                with patch.object(c, "smoke", side_effect=AssertionError("dispatch forbidden")) as run:
                    with self.assertRaisesRegex(b.BatchError, "JOURNAL_BUSY"):
                        n._run(journal)
                    run.assert_not_called()
                self.assertIsNone(proc.poll())
                proc.kill()
                proc.wait(timeout=10)
                self.assertNotEqual(proc.returncode, 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)
            with patch.object(c, "smoke", side_effect=AssertionError("replay forbidden")) as run:
                reopened = n._run(journal)
                run.assert_not_called()
            self.assertEqual(reopened["status"], "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY")
            self.assertEqual((reopened["reserved"], reopened["settled"], reopened["remaining"],
                              reopened["receipt_count"], reopened["blocking_phase"],
                              reopened["native_attempts_this_run"]), (1, 0, 1, receipts, phase, 0))
            print("WP5_JOURNAL_CRASH_EVIDENCE=" + json.dumps({"stage": stage, "owned_process_exit_verified": True,
                  "contention_blocked": True, "reopen": reopened, "synthetic_only": True,
                  "live_execution_authorized": False, "model_requests": 0}, sort_keys=True), flush=True)

    def test_real_process_kill_before_worker(self):
        self.run_crash("before_worker", 0, "SUBMIT_INTENT")

    @unittest.skipUnless(os.name == "nt", "Windows native API only")
    def test_real_process_kill_after_native_boundaries(self):
        for stage, count, phase in (("after_worker", 0, "SUBMIT_INTENT"),
                                    ("after_receipt", 1, "SUBMIT_INTENT"),
                                    ("after_seal", 1, "CAPTURED")):
            with self.subTest(stage=stage):
                self.run_crash(stage, count, phase)
