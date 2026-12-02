"""Disposable native ConPTY + existing append-only synthetic journal rehearsal.

No production root, arbitrary payload, AGY process, provider endpoint or live
approval is accepted. Native smoke starts a fixed Python child only. Its
handshake happens after a durable synthetic intent, not in a verified AGY
pre-reservation session. This module must never be used as a live adapter.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
import tempfile

from . import research_batch as b
from . import wp5_automation as a
from . import wp5_conpty as c

MAX_NATIVE_CHUNKS = 12
SCHEMA = "wp5_native_fixture_receipt_v1"


def _receipt_path(journal, index):
    return journal.base / "native-receipts" / f"{index:06d}.json"


def _intent_sha(journal, index):
    seq = (index-1)*len(a.STEPS) + a.STEPS.index("SUBMIT_INTENT") + 1
    raw = b.read_bytes(b.safe_path(journal.root, journal.base / "events" / f"{seq:06d}.json"))
    return b.digest(raw)


def _receipt(journal, index, scenario, report):
    return {"schema": SCHEMA, "chunk_index": index,
            "intent_sha256": _intent_sha(journal, index),
            "fixture_input_sha256": b.digest(c.FIXED_INPUT),
            "scenario": scenario, "report_sha256": b.digest(b.json_bytes(report)),
            "report": report, "synthetic_only": True, "live_execution_authorized": False}


def _seal_path(journal, index):
    return journal.base / "native-seals" / f"{index:06d}.json"


def _seal(journal, index, event_sha):
    receipt = b.read_bytes(b.safe_path(journal.root, _receipt_path(journal, index)))
    return {"schema": "wp5_native_settlement_seal_v1", "chunk_index": index,
            "receipt_sha256": b.digest(receipt), "settlement_sha256": event_sha,
            "synthetic_only": True, "live_execution_authorized": False}


def _review_seals(journal, state):
    folder = b.safe_path(journal.root, journal.base / "native-seals")
    paths = sorted(folder.iterdir()) if folder.exists() else []
    count = state["settled"]
    allowed = {count, count+1} if state["phase"] == "CAPTURED" else {count}
    if len(paths) not in allowed:
        raise b.BatchError("WP5_NATIVE_SEAL_COUNT_MISMATCH")
    for index, path in enumerate(paths, 1):
        if path.name != f"{index:06d}.json":
            raise b.BatchError("WP5_NATIVE_SEAL_SEQUENCE_MISMATCH")
        if index <= count:
            seq = index * len(a.STEPS)
            raw = b.read_bytes(b.safe_path(journal.root, journal.base / "events" / f"{seq:06d}.json"))
        else:
            evidence = {"fixture": True, "mode": "AUTO", "identity": a.fixture_identity(index)}
            raw = b.json_bytes(a.event_body(index, "SETTLED", state["previous_sha256"], evidence))
        expected = b.json_bytes(_seal(journal, index, b.digest(raw)))
        if b.read_bytes(b.safe_path(journal.root, _seal_path(journal, index))) != expected:
            raise b.BatchError("WP5_NATIVE_SETTLEMENT_SEAL_MISMATCH")


@contextmanager
def _exclusive_run(journal):
    # OS-held advisory lock. A crashed process releases it; the durable
    # journal still blocks any ambiguous/consumed attempt. Never unlink the
    # lock path while another process might have its handle open.
    path = b.safe_path(journal.root, journal.base / "native-run.lock")
    with path.open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise b.BatchError("WP5_NATIVE_JOURNAL_BUSY") from None
        try:
            yield
        finally:
            f.seek(0)
            if os.name == "nt":
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def _review_receipts(journal, state):
    folder = b.safe_path(journal.root, journal.base / "native-receipts")
    paths = sorted(folder.iterdir()) if folder.exists() else []
    count = state["settled"]
    if len(paths) not in ({count, count+1} if state["blocked"] else {count}):
        raise b.BatchError("WP5_NATIVE_RECEIPT_COUNT_MISMATCH")
    for index, path in enumerate(paths, 1):
        if path.name != f"{index:06d}.json":
            raise b.BatchError("WP5_NATIVE_RECEIPT_SEQUENCE_MISMATCH")
        raw = b.read_bytes(b.safe_path(journal.root, _receipt_path(journal, index)))
        value = b.parse_json(raw)
        if not isinstance(value, dict) or value.get("scenario") not in c.SCENARIOS:
            raise b.BatchError("WP5_NATIVE_RECEIPT_INVALID")
        report = value.get("report")
        expected = _receipt(journal, index, value["scenario"], report)
        if raw != b.json_bytes(expected) or value != expected:
            raise b.BatchError("WP5_NATIVE_RECEIPT_BINDING_MISMATCH")
        if index <= count and (value["scenario"] != "success" or not c.verified_success(report)):
            raise b.BatchError("WP5_NATIVE_SETTLEMENT_EVIDENCE_REQUIRED")
    if state["phase"] in ("SUBMISSION_OBSERVED", "CAPTURED") and len(paths) != count+1:
        raise b.BatchError("WP5_NATIVE_RECEIPT_COUNT_MISMATCH")
    _review_seals(journal, state)
    return len(paths)


def _run(journal, *, pause_after=None, fault_chunk=None, fault=None, interrupt_chunk=None, interrupt_stage=None):
    """Internal fixed rehearsal. Public entrypoint always uses a fresh temp root."""
    if type(journal) is not a.FixtureJournal or not 1 <= journal.count <= MAX_NATIVE_CHUNKS:
        raise b.BatchError("WP5_NATIVE_FIXTURE_SCOPE")
    # Revalidate the isolation fence even if the object predates a root change.
    journal = a.FixtureJournal(journal.root, journal.count)
    with _exclusive_run(journal):
        return _run_locked(journal, pause_after=pause_after, fault_chunk=fault_chunk,
                           fault=fault, interrupt_chunk=interrupt_chunk, interrupt_stage=interrupt_stage)


def _run_locked(journal, *, pause_after, fault_chunk, fault, interrupt_chunk, interrupt_stage):
    if interrupt_stage not in (None, "after_worker", "after_receipt", "after_seal") or (
            interrupt_stage is not None and interrupt_chunk is None):
        raise b.BatchError("WP5_NATIVE_INTERRUPT_SCOPE")
    if pause_after is not None and (type(pause_after) is not int or not 0 <= pause_after <= journal.count):
        raise b.BatchError("WP5_NATIVE_PAUSE_SCOPE")
    if (fault is None) != (fault_chunk is None) or (fault is not None and (
            fault not in c.FAULT_SCENARIOS or type(fault_chunk) is not int
            or not 1 <= fault_chunk <= journal.count)):
        raise b.BatchError("WP5_NATIVE_FAULT_SCOPE")
    if interrupt_chunk is not None and (type(interrupt_chunk) is not int
                                        or not 1 <= interrupt_chunk <= journal.count):
        raise b.BatchError("WP5_NATIVE_INTERRUPT_SCOPE")
    state = journal.scan()
    _review_receipts(journal, state)
    attempts = 0
    last = None
    status = "COMPLETE_SYNTHETIC_ONLY"
    if state["blocked"]:
        status = "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY"
    else:
        for index in range(state["settled"]+1, journal.count+1):
            if pause_after is not None and state["settled"] >= pause_after:
                status = "PAUSED_AT_SETTLEMENT"
                break
            identity = a.fixture_identity(index)
            for phase in a.STEPS:
                evidence = {"fixture": True, "mode": "AUTO", "identity": identity}
                if phase in ("READY_VERIFIED", "STAGED_VERIFIED", "SUBMIT_INTENT"):
                    evidence["observation"] = a.fixture_observation(identity, phase != "READY_VERIFIED")
                    if a.assess_observation(identity, evidence["observation"],
                                            staged=phase != "READY_VERIFIED") != "SYNTHETIC_MATCH_ONLY":
                        raise b.BatchError("WP5_NATIVE_FIXTURE_OBSERVATION")
                if phase == "SUBMISSION_OBSERVED":
                    # Only one fixed native attempt, after rereading durable intent.
                    if journal.scan() != state or state["phase"] != "SUBMIT_INTENT":
                        raise b.BatchError("WP5_NATIVE_INTENT_CHANGED")
                    if interrupt_chunk == index and interrupt_stage is None:
                        status = "STOPPED_CONSUMED_NO_REPLAY"
                        break
                    scenario = fault if index == fault_chunk else "success"
                    attempts += 1
                    last = c.smoke(scenario)
                    if interrupt_chunk == index and interrupt_stage == "after_worker":
                        status = "STOPPED_CONSUMED_NO_REPLAY"
                        break
                    b.write_once(journal.root, _receipt_path(journal, index),
                                 b.json_bytes(_receipt(journal, index, scenario, last)))
                    if interrupt_chunk == index and interrupt_stage == "after_receipt":
                        status = "STOPPED_CONSUMED_NO_REPLAY"
                        break
                    if scenario != "success" or not c.verified_success(last):
                        status = "STOPPED_CONSUMED_NO_REPLAY"
                        break
                if phase == "SETTLED":
                    raw = b.json_bytes(a.event_body(index, phase, state["previous_sha256"], evidence))
                    b.write_once(journal.root, _seal_path(journal, index),
                                 b.json_bytes(_seal(journal, index, b.digest(raw))))
                    if interrupt_chunk == index and interrupt_stage == "after_seal":
                        status = "STOPPED_CONSUMED_NO_REPLAY"
                        break
                state = journal.append(state, phase, evidence)
            if status != "COMPLETE_SYNTHETIC_ONLY":
                break
    final = journal.scan()
    if final != state:
        raise b.BatchError("WP5_NATIVE_JOURNAL_REPLAY_MISMATCH")
    receipts = _review_receipts(journal, final)
    return {"schema": "wp5_native_journal_rehearsal_v1", "status": status,
            "planned_chunks": journal.count, "settled": final["settled"],
            "reserved": final["reserved"], "remaining": final["remaining"],
            "blocking_phase": final["phase"], "native_attempts_this_run": attempts,
            "receipt_count": receipts, "last_report": last,
            "synthetic_only": True, "actual_approval_created": False,
            "actual_reservation_created": False, "production_ledger_modified": False,
            "native_mp4_delivery_verified": False, "provider_model_verified": False,
            "live_execution_authorized": False, "automatic_transport_fallback": False,
            "replay_authorized": False, "model_requests": 0}


def rehearse(chunks=3, *, fault=None, fault_chunk=None):
    """Run on a fresh disposable root only; never reopen a production root."""
    if type(chunks) is not int or not 1 <= chunks <= MAX_NATIVE_CHUNKS:
        raise ValueError("WP5_NATIVE_CHUNK_LIMIT")
    if (fault is None) != (fault_chunk is None) or (fault is not None and (
            fault not in c.FAULT_SCENARIOS or type(fault_chunk) is not int or not 1 <= fault_chunk <= chunks)):
        raise ValueError("WP5_NATIVE_FAULT_SCOPE")
    if os.name != "nt":
        return {"schema": "wp5_native_journal_rehearsal_v1", "status": "WINDOWS_REQUIRED",
                "synthetic_only": True, "live_execution_authorized": False, "model_requests": 0}
    with tempfile.TemporaryDirectory() as tmp:
        journal = a.FixtureJournal(Path(tmp), chunks)
        result = _run(journal, fault=fault, fault_chunk=fault_chunk)
        replay = _run(journal)
        if replay["native_attempts_this_run"] != 0:
            raise b.BatchError("WP5_NATIVE_REPLAY_FORBIDDEN")
        result["reopen_status"] = replay["status"]
        result["reopen_native_attempts"] = 0
        return result
