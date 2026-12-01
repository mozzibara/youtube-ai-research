"""WP4 offline-only controller rehearsal and shared request-count ledger.

No AGY dispatch, GUI launch, network, or live authorization is exposed.
Synthetic captures are deliberately NOT accepted as live transcript evidence.
"""
from __future__ import annotations

from contextlib import contextmanager
import argparse
import json
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import time

from . import research_batch as b
from . import transcript_workflow as w
from .batch_worker_contract import offline_external_call_guard

SCHEMA = "wp4_shared_request_ledger_v1"
MODE = "OFFLINE_REHEARSAL_ONLY"
BASE = Path("wp4-controller")
MAX_TOTAL = 10000
FIXTURES = ("fixture-a", "fixture-b", "fixture-c")
OUTCOMES = ("SUCCESS", "INVALID", "TIMEOUT", "RATE_LIMIT")
BLOCKING = ("RESERVED", "UNKNOWN", "INVALID", "RATE_LIMITED")
RESPONSE = b.json_bytes({"transcript": "synthetic offline fixture only",
                         "status": "COMPLETE", "uncertainties": []})
INVALID_RESPONSE = b"synthetic invalid response"


def policy(total, models):
    if type(total) is not int or not 1 <= total <= MAX_TOTAL:
        raise b.BatchError("WP4_SHARED_TOTAL_INVALID")
    if (not isinstance(models, dict) or not models or not set(models) <= set(w.MODELS)
            or any(type(n) is not int or not 1 <= n <= total for n in models.values())):
        raise b.BatchError("WP4_SHARED_MODEL_CAP_INVALID")
    return {"schema": SCHEMA, "mode": MODE, "total_calls": total,
            "model_caps": dict(models), "live_execution_authorized": False}


def db_path(root):
    path = b.safe_path(root, BASE / "ledger.sqlite3")
    for suffix in ("-journal", "-wal", "-shm"):
        b.safe_path(root, BASE / ("ledger.sqlite3" + suffix))
    return path


def connect(root):
    path = db_path(root)
    if not path.is_file():
        raise b.BatchError("WP4_SHARED_LEDGER_MISSING_NO_RESET")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=10,
                         isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        if db.execute("PRAGMA journal_mode").fetchone()[0].lower() != "delete":
            raise b.BatchError("WP4_SHARED_JOURNAL_MODE_INVALID")
        return db
    except BaseException:
        db.close()
        raise


def initialize(root, total, models):
    root = b.safe_root(root)
    frozen = policy(total, models)
    raw = b.json_bytes(frozen)
    marker = b.safe_path(root, BASE / "policy.json")
    marker.parent.mkdir(parents=True, exist_ok=True)
    lock = b.safe_path(root, BASE / "initialize.lock")
    with lock.open("xb") as handle:
        handle.write(b"WP4_OFFLINE_INITIALIZE\n")
    try:
        path = db_path(root)
        if marker.exists() or path.exists():
            if not marker.is_file() or not path.is_file():
                raise b.BatchError("WP4_SHARED_INITIALIZATION_INCOMPLETE_NO_RESET")
            if b.read_bytes(marker) != raw:
                raise b.BatchError("WP4_SHARED_POLICY_FROZEN")
            return budget_status(root)
        # Marker first: an interrupted creation or deleted DB cannot silently
        # restore an empty budget. No automatic repair or reset.
        b.write_once(root, BASE / "policy.json", raw)
        with path.open("xb"):
            pass
        db = connect(root)
        try:
            db.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE policy (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                                 sha TEXT NOT NULL, body BLOB NOT NULL);
            CREATE TABLE pause (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                                active INTEGER NOT NULL CHECK(active IN (0,1)),
                                not_before INTEGER NOT NULL);
            INSERT INTO pause VALUES (1,0,0);
            CREATE TABLE attempts (
                plan_id TEXT NOT NULL, chunk_index INTEGER NOT NULL CHECK(chunk_index>0),
                batch_id TEXT NOT NULL UNIQUE, model TEXT NOT NULL,
                source_key TEXT NOT NULL UNIQUE, media_key TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN
                    ('RESERVED','CAPTURED','UNKNOWN','INVALID','RATE_LIMITED','REVIEWED_FAILURE')),
                response_sha TEXT, review_sha TEXT,
                PRIMARY KEY(plan_id,chunk_index));
            CREATE TABLE events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL,
                plan_id TEXT, chunk_index INTEGER, evidence_sha TEXT);
            """)
            db.execute("INSERT INTO policy VALUES (1,?,?)", (b.digest(raw), raw))
            db.execute("PRAGMA user_version=1")
            db.execute("COMMIT")
        finally:
            db.close()
        return budget_status(root)
    finally:
        lock.unlink()


def frozen_policy(root, db):
    raw = b.read_bytes(b.safe_path(root, BASE / "policy.json"))
    stored = db.execute("SELECT sha,body FROM policy WHERE singleton=1").fetchone()
    obj = b.parse_json(raw)
    if (stored is None or stored["sha"] != b.digest(raw) or stored["body"] != raw
            or db.execute("PRAGMA user_version").fetchone()[0] != 1
            or obj != policy(obj["total_calls"], obj["model_caps"])):
        raise b.BatchError("WP4_SHARED_POLICY_MISMATCH")
    return obj


@contextmanager
def transaction(root):
    root = b.safe_root(root)
    db = connect(root)
    try:
        db.execute("BEGIN IMMEDIATE")
        frozen = frozen_policy(root, db)
        yield root, db, frozen
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    finally:
        db.close()


def snapshot(db, frozen):
    totals = {m: 0 for m in frozen["model_caps"]}
    states = {}
    for row in db.execute("SELECT model,state,COUNT(*) AS n FROM attempts GROUP BY model,state"):
        if row["model"] not in totals:
            raise b.BatchError("WP4_SHARED_UNAUTHORIZED_LEDGER_MODEL")
        totals[row["model"]] += row["n"]
        states[row["state"]] = states.get(row["state"], 0) + row["n"]
    used = sum(totals.values())
    if used > frozen["total_calls"] or any(totals[m] > n for m, n in frozen["model_caps"].items()):
        raise b.BatchError("WP4_SHARED_LEDGER_OVER_CAP")
    paused = db.execute("SELECT active,not_before FROM pause WHERE singleton=1").fetchone()
    if paused is None:
        raise b.BatchError("WP4_SHARED_PAUSE_STATE_MISSING")
    return {"mode": MODE, "policy_sha256": b.digest(b.json_bytes(frozen)),
            "max_calls": frozen["total_calls"], "consumed_or_reserved_calls": used,
            "remaining_calls": frozen["total_calls"] - used,
            "per_model": {m: {"cap": cap, "consumed_or_reserved": totals[m],
                              "remaining": cap - totals[m]} for m, cap in frozen["model_caps"].items()},
            "states": states, "blocking_attempts": sum(states.get(s, 0) for s in BLOCKING),
            "paused": bool(paused["active"]), "retry_not_before_epoch": paused["not_before"],
            "live_execution_authorized": False, "actual_provider_usage_known": False,
            "model_requests": 0}


def budget_status(root):
    with transaction(root) as (_, db, frozen):
        return snapshot(db, frozen)


def fixture_assets(name):
    if name not in FIXTURES:
        raise b.BatchError("WP4_SYNTHETIC_FIXTURE_REQUIRED")
    return b.digest(b.json_bytes({"wp4_offline_fixture": name}))


def fixture_media(name, window):
    fixture_assets(name)
    return b"WP4_OFFLINE_SYNTHETIC_BYTES\n" + b.json_bytes({"fixture": name, "window": window})


def fixture_plan(root, name, duration, profile, model, max_calls):
    """Build a disposable non-media fixture without bypassing real media validation."""
    root = b.safe_root(root)
    plan = w.make_plan(fixture_assets(name), duration, duration, profile, model, max_calls)
    pid = w.plan_id(plan)
    base = w.base_for(pid)
    for window in plan["chunks"]:
        folder = w.chunk_folder(base, window)
        raw = fixture_media(name, window)
        media_sha = b.digest(raw)
        b.write_once(root, folder / "sample.mp4", raw)
        b.write_once(root, folder / "clip.json", b.json_bytes({
            "plan_id": pid, "window": window, "media_sha256": media_sha}))
        # Explicit synthetic plan construction only, not b.prepare on fake MP4.
        batch_plan = {"schema": b.SCHEMA, "trial": w.trial_for(pid, window["index"]),
                      "media_sha256": media_sha,
                      "media": {"duration_seconds": (window["end_ms"] - window["start_ms"]) / 1000,
                                "bytes": len(raw)},
                      "prompt_sha256": b.digest(b.PROMPT.encode("utf-8")),
                      "reference_sha256": None, "reference_kind": "UNVERIFIED",
                      "jobs": [{"id": "j01", "model": model, "effort": b.MODELS[model]}]}
        bid = b.batch_id(batch_plan)
        batch_base = Path("phase2-batches") / bid
        b.write_once(root, batch_base / "j01/media/sample.mp4", raw)
        b.write_once(root, batch_base / "prompt.txt", b.PROMPT.encode("utf-8"))
        b.write_once(root, batch_base / "plan.json", b.json_bytes(batch_plan))
        b.write_once(root, folder / "binding.json", b.json_bytes({
            "plan_id": pid, "window": window, "batch_id": bid, "media_sha256": media_sha}))
    b.write_once(root, base / "plan.json", b.json_bytes(plan))
    return pid


def request_keys(plan, window, media_sha):
    identity = {"model": plan["model"], "prompt_sha256": plan["prompt_sha256"]}
    return (b.digest(b.json_bytes({**identity, "source": plan["source_assets_sha256"],
                                  "start_ms": window["start_ms"], "end_ms": window["end_ms"]})),
            b.digest(b.json_bytes({**identity, "media": media_sha})))


def fixture_bindings(root, pid):
    """Revalidate *all* fixture bytes before any possible reservation."""
    root, base, plan = w.load(root, pid)
    names = [name for name in FIXTURES if fixture_assets(name) == plan["source_assets_sha256"]]
    if len(names) != 1:
        raise b.BatchError("WP4_SYNTHETIC_FIXTURE_REQUIRED")
    rows = []
    for window in plan["chunks"]:
        bound = w.read_binding(root, base, pid, plan, window)
        if bound is None:
            raise b.BatchError("WP4_CONTROLLER_ALL_CHUNKS_REQUIRED")
        record, batch_base, batch_plan = bound
        raw = fixture_media(names[0], window)
        if (record["media_sha256"] != b.digest(raw)
                or batch_plan["media"]["bytes"] != len(raw)):
            raise b.BatchError("WP4_SYNTHETIC_FIXTURE_REQUIRED")
        model = plan["model"]
        # Both source-window and byte-identical input identities are checked.
        # Changing a plan-local cap cannot create a second request slot.
        source_key, media_key = request_keys(plan, window, record["media_sha256"])
        rows.append({"plan_id": pid, "chunk_index": window["index"], "batch_id": record["batch_id"],
                     "model": model, "source_key": source_key, "media_key": media_key,
                     "base": batch_base, "job": batch_plan["jobs"][0]})
    return plan, rows


def attempt(db, row):
    old = db.execute("SELECT * FROM attempts WHERE plan_id=? AND chunk_index=?",
                     (row["plan_id"], row["chunk_index"])).fetchone()
    if old is not None and any(old[k] != row[k] for k in
                               ("batch_id", "model", "source_key", "media_key")):
        raise b.BatchError("WP4_SHARED_ATTEMPT_IDENTITY_CHANGED")
    return old


def archive_state(root, row):
    """Existing claim and receipt checks; synthetic captures never count as live."""
    folder = row["base"] / row["job"]["id"]
    claim = b.safe_path(root, folder / "claim.json")
    if claim.exists() and b.parse_json(b.read_bytes(claim)) != {
            "job": row["job"], "reservation": "POSSIBLE_SUBMISSION"}:
        raise b.BatchError("WP4_CONTROLLER_CLAIM_INVALID")
    report = b.report(root, row["batch_id"])["jobs"][0]
    raw_path = b.safe_path(root, folder / "response.txt")
    if report["status"] == "PENDING" and raw_path.exists():
        raise b.BatchError("WP4_CONTROLLER_ORPHAN_RESPONSE")
    if report["status"] in ("CAPTURED", "INVALID_CAPTURE"):
        raw = b.read_bytes(raw_path)
        expected = RESPONSE if report["status"] == "CAPTURED" else INVALID_RESPONSE
        if raw != expected or report["capture_source"] != "DIRECT_TUI_CLIPBOARD":
            raise b.BatchError("WP4_CONTROLLER_SYNTHETIC_CAPTURE_MISMATCH")
        if raw == RESPONSE:
            b.validate_response(raw)
        return report["status"], b.digest(raw)
    return report["status"], None


def verify_row(root, row, old):
    state, sha = archive_state(root, row)
    if old is None:
        if state != "PENDING":
            raise b.BatchError("WP4_CONTROLLER_UNTRACKED_CLAIM")
    elif old["state"] == "CAPTURED":
        if state != "CAPTURED" or sha != old["response_sha"]:
            raise b.BatchError("WP4_CONTROLLER_SETTLED_ARCHIVE_CHANGED")
    elif old["state"] == "INVALID":
        if state != "INVALID_CAPTURE" or sha != old["response_sha"]:
            raise b.BatchError("WP4_CONTROLLER_SETTLED_ARCHIVE_CHANGED")
    elif old["state"] in ("UNKNOWN", "RATE_LIMITED"):
        if state == "PENDING":
            raise b.BatchError("WP4_CONTROLLER_UNSETTLED_CLAIM_CHANGED")
    elif old["state"] == "REVIEWED_FAILURE":
        if (state == "CAPTURED" or (old["response_sha"] is not None and sha != old["response_sha"])
                or (old["response_sha"] is None and state == "INVALID_CAPTURE")):
            raise b.BatchError("WP4_CONTROLLER_REVIEWED_ARCHIVE_CHANGED")
    return state, sha


def audit_fixture_root(root, db):
    """Check every staged fixture plan and all ledger attempts, not just the target."""
    folder = b.safe_path(root, Path("wp4-transcripts"))
    if not folder.is_dir():
        raise b.BatchError("WP4_CONTROLLER_FIXTURE_ROOT_REQUIRED")
    plans = sorted(p.name for p in folder.iterdir())
    if len(plans) > 100 or any(not re.fullmatch(r"wp4-[a-f0-9]{64}", p) for p in plans):
        raise b.BatchError("WP4_CONTROLLER_FIXTURE_ROOT_INVALID")
    seen = set()
    for pid in plans:
        _, rows = fixture_bindings(root, pid)
        for row in rows:
            old = attempt(db, row)
            verify_row(root, row, old)
            if old is not None:
                seen.add((pid, row["chunk_index"]))
    recorded = {(r["plan_id"], r["chunk_index"]) for r in
                db.execute("SELECT plan_id,chunk_index FROM attempts")}
    if seen != recorded:
        raise b.BatchError("WP4_CONTROLLER_LEDGER_ARCHIVE_MISMATCH")


@contextmanager
def controller_lock(root):
    root = b.safe_root(root)
    lock = b.safe_path(root, Path("phase2-batches") / "live-controller.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    recovery_guard = b.safe_path(root, Path("phase2-batches") / "wp5-lock-review.lock")
    if recovery_guard.exists():
        raise b.BatchError("WP5_LOCK_REVIEW_ACTIVE")
    # An opaque ownership token prevents a cooperative controller from
    # deleting another controller's replacement lock during cleanup.
    import uuid
    owner = b.json_bytes({"schema": "wp5_controller_lock_v1",
                          "pid": b.os.getpid(), "token": uuid.uuid4().hex})
    with lock.open("xb") as handle:
        handle.write(owner)
        handle.flush()
        b.os.fsync(handle.fileno())
    try:
        if recovery_guard.exists():
            raise b.BatchError("WP5_LOCK_REVIEW_ACTIVE")
        yield root
    finally:
        if not lock.is_file() or b.read_bytes(lock) != owner:
            raise b.BatchError("WP5_CONTROLLER_LOCK_OWNERSHIP_LOST")
        lock.unlink()


def record_event(db, action, row=None, sha=None):
    db.execute("INSERT INTO events(action,plan_id,chunk_index,evidence_sha) VALUES (?,?,?,?)",
               (action, row["plan_id"] if row else None, row["chunk_index"] if row else None, sha))


def reserve_next(root, pid):
    # Only fixture plans can enter the reservation path. No driver injection
    # or public live adapter. The shared writer lock serializes all plans.
    with transaction(root) as (root, db, frozen):
        plan, rows = fixture_bindings(root, pid)
        audit_fixture_root(root, db)
        state = snapshot(db, frozen)
        pending = []
        for row in rows:
            old = attempt(db, row)
            verify_row(root, row, old)
            if old is None:
                pending.append(row)
        if state["paused"]:
            raise b.BatchError("WP4_SHARED_RATE_PAUSED")
        if state["blocking_attempts"]:
            raise b.BatchError("WP4_SHARED_UNRESOLVED_ATTEMPT")
        if not pending:
            return None
        row = pending[0]
        if row["model"] not in state["per_model"]:
            raise b.BatchError("WP4_SHARED_MODEL_UNAUTHORIZED")
        if state["remaining_calls"] == 0:
            raise b.BatchError("WP4_SHARED_GLOBAL_CAP")
        if state["per_model"][row["model"]]["remaining"] == 0:
            raise b.BatchError("WP4_SHARED_MODEL_CAP")
        if len(rows) - len(pending) >= min(plan["max_calls"], plan["primary_call_slots"]):
            raise b.BatchError("WP4_CONTROLLER_PLAN_CAP")
        if db.execute("SELECT 1 FROM attempts WHERE source_key=? OR media_key=? OR batch_id=?",
                      (row["source_key"], row["media_key"], row["batch_id"])).fetchone():
            raise b.BatchError("WP4_SHARED_DUPLICATE_INPUT")
        db.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,'RESERVED',NULL,NULL)",
                   tuple(row[k] for k in ("plan_id", "chunk_index", "batch_id", "model",
                                          "source_key", "media_key")))
        record_event(db, "RESERVE", row)
        # Transaction commits before caller can create a per-chunk claim.
        return row


def settle_archive(root, pid, index):
    """Recover a committed synthetic capture; never invoke or release a slot."""
    with controller_lock(root) as root:
        return _settle_archive(root, pid, index)


def _settle_archive(root, pid, index):
    with transaction(root) as (root, db, frozen):
        _, rows = fixture_bindings(root, pid)
        row = next((r for r in rows if r["chunk_index"] == index), None)
        if row is None:
            raise b.BatchError("WP4_CONTROLLER_CHUNK_UNKNOWN")
        old = attempt(db, row)
        if old is None:
            raise b.BatchError("WP4_CONTROLLER_RESERVATION_REQUIRED")
        state, sha = verify_row(root, row, old)
        if old["state"] in ("CAPTURED", "INVALID"):
            return old["state"]
        if old["state"] not in ("RESERVED", "UNKNOWN"):
            raise b.BatchError("WP4_CONTROLLER_REVIEW_REQUIRED")
        if state not in ("CAPTURED", "INVALID_CAPTURE"):
            raise b.BatchError("WP4_CONTROLLER_NO_RECOVERABLE_RECEIPT")
        result = "CAPTURED" if state == "CAPTURED" else "INVALID"
        db.execute("UPDATE attempts SET state=?,response_sha=? WHERE plan_id=? AND chunk_index=?",
                   (result, sha, pid, index))
        record_event(db, "SETTLE_" + result, row, sha)
        return result


def epoch(now=None):
    value = int(time.time()) if now is None else now
    if type(value) is not int or not 0 <= value <= 2**62:
        raise b.BatchError("WP4_CONTROLLER_TIME_INVALID")
    return value


def finish_failure(root, row, kind, *, now=None, retry_after=60):
    if kind not in ("TIMEOUT", "RATE_LIMIT"):
        raise b.BatchError("WP4_CONTROLLER_FAILURE_INVALID")
    if type(retry_after) is not int or not 0 <= retry_after <= 86400:
        raise b.BatchError("WP4_CONTROLLER_COOLDOWN_INVALID")
    current = epoch(now)
    with transaction(root) as (root, db, frozen):
        _, rows = fixture_bindings(root, row["plan_id"])
        if row not in rows:
            raise b.BatchError("WP4_CONTROLLER_ATTEMPT_BINDING_MISMATCH")
        old = attempt(db, row)
        if old is None or old["state"] != "RESERVED":
            raise b.BatchError("WP4_CONTROLLER_RESERVATION_REQUIRED")
        state, _ = archive_state(root, row)
        if state != "BLOCKED_UNSETTLED_CLAIM":
            raise b.BatchError("WP4_CONTROLLER_UNSETTLED_CLAIM_REQUIRED")
        terminal = "UNKNOWN" if kind == "TIMEOUT" else "RATE_LIMITED"
        db.execute("UPDATE attempts SET state=? WHERE plan_id=? AND chunk_index=?",
                   (terminal, row["plan_id"], row["chunk_index"]))
        if kind == "RATE_LIMIT":
            db.execute("UPDATE pause SET active=1,not_before=MAX(not_before,?) WHERE singleton=1",
                       (current + retry_after,))
        record_event(db, terminal, row)
        return terminal


def review_digest(actor, reason):
    if (not isinstance(actor, str) or not actor.strip() or len(actor) > 128
            or not isinstance(reason, str) or not 25 <= len(reason.strip()) <= 1024):
        raise b.BatchError("WP4_CONTROLLER_REVIEW_ATTESTATION_REQUIRED")
    return b.digest(b.json_bytes({"actor": actor, "reason": reason}))


def review_failure(root, pid, index, *, actor, reason, confirmed_inactive):
    """Synthetic-only acknowledgment; never refund or retry the attempt."""
    if confirmed_inactive is not True:
        raise b.BatchError("WP4_CONTROLLER_INACTIVE_CONFIRMATION_REQUIRED")
    proof = review_digest(actor, reason)
    with controller_lock(root), transaction(root) as (root, db, frozen):
        audit_fixture_root(root, db)
        _, rows = fixture_bindings(root, pid)
        row = next((r for r in rows if r["chunk_index"] == index), None)
        if row is None:
            raise b.BatchError("WP4_CONTROLLER_CHUNK_UNKNOWN")
        old = attempt(db, row)
        if old is None or old["state"] not in BLOCKING:
            raise b.BatchError("WP4_CONTROLLER_REVIEW_STATE_INVALID")
        state, sha = verify_row(root, row, old)
        if state == "CAPTURED" or (state == "INVALID_CAPTURE" and old["state"] != "INVALID"):
            raise b.BatchError("WP4_CONTROLLER_RECOVER_RECEIPT_FIRST")
        db.execute("UPDATE attempts SET state='REVIEWED_FAILURE',review_sha=? WHERE plan_id=? AND chunk_index=?",
                   (proof, pid, index))
        record_event(db, "REVIEW_" + old["state"], row, proof)
        return snapshot(db, frozen)


def resume_rate(root, *, actor, reason, now=None):
    proof = review_digest(actor, reason)
    current = epoch(now)
    with controller_lock(root), transaction(root) as (root, db, frozen):
        audit_fixture_root(root, db)
        state = snapshot(db, frozen)
        if not state["paused"] or current < state["retry_not_before_epoch"]:
            raise b.BatchError("WP4_SHARED_COOLDOWN_OR_PAUSE_REQUIRED")
        if state["blocking_attempts"]:
            raise b.BatchError("WP4_SHARED_UNRESOLVED_ATTEMPT")
        db.execute("UPDATE pause SET active=0 WHERE singleton=1")
        record_event(db, "RESUME", sha=proof)
        return snapshot(db, frozen)


def run_rehearsal(root, pid, max_new_calls, *, outcomes=None, now=None, fault=None):
    """Sequential synthetic driver. No live evidence or provider requests.

    All supplied outcomes are fixed codes, not executable callbacks.
    The guard is the existing instrumented Python guard, not an OS sandbox.
    """
    if type(max_new_calls) is not int or not 0 <= max_new_calls <= w.MAX_CHUNKS:
        raise b.BatchError("WP4_CONTROLLER_NEW_CALL_LIMIT_INVALID")
    choices = ["SUCCESS"] * max_new_calls if outcomes is None else list(outcomes)
    if len(choices) != max_new_calls or any(x not in OUTCOMES for x in choices):
        raise b.BatchError("WP4_CONTROLLER_OUTCOMES_INVALID")
    if fault not in (None, "AFTER_RESERVE", "AFTER_CAPTURE"):
        raise b.BatchError("WP4_CONTROLLER_FAULT_INVALID")
    root = b.safe_root(root)
    fixture_bindings(root, pid)
    # Share the existing per-runtime live-controller lock. No GUI or AGY
    # subprocess is launched; no other cooperative worker overlaps.
    results = []
    with controller_lock(root), offline_external_call_guard() as guard:
        for outcome in choices:
            row = reserve_next(root, pid)
            if row is None:
                break
            if fault == "AFTER_RESERVE":
                raise b.BatchError("WP4_INJECTED_AFTER_RESERVE")
            b.claim(root, row["base"], row["job"])
            if outcome in ("TIMEOUT", "RATE_LIMIT"):
                result = finish_failure(root, row, outcome, now=now)
            else:
                # DIRECT_TUI_CLIPBOARD is intentionally not a verified live
                # source. The existing production export refuses it.
                b.capture(root, row["base"], row["job"],
                          RESPONSE if outcome == "SUCCESS" else INVALID_RESPONSE, 0,
                          source="DIRECT_TUI_CLIPBOARD")
                if fault == "AFTER_CAPTURE":
                    raise b.BatchError("WP4_INJECTED_AFTER_CAPTURE")
                result = _settle_archive(root, pid, row["chunk_index"])
            results.append({"chunk_index": row["chunk_index"], "state": result})
            if result != "CAPTURED":
                break
        if guard.blocked_unauthorized_attempts:
            raise b.BatchError("WP4_CONTROLLER_EXTERNAL_ATTEMPT")
    return {"mode": MODE, "plan_id": pid, "simulated_attempts": results,
            "budget": budget_status(root), "model_requests": 0,
            "live_execution_authorized": False, "production_transcript_approved": False}


def validate():
    """Disposable synthetic CI/CLI scenario, independent of private data."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        initialize(root, 3, {b.LENGTH_MODEL: 3})
        a = fixture_plan(root, "fixture-a", 600000, "efficiency", b.LENGTH_MODEL, 2)
        z = fixture_plan(root, "fixture-b", 300000, "efficiency", b.LENGTH_MODEL, 1)
        first = run_rehearsal(root, a, 1)
        second = run_rehearsal(root, z, 1)
        third = run_rehearsal(root, a, 1)
        final = budget_status(root)
        if ([x["state"] for report in (first, second, third)
             for x in report["simulated_attempts"]] != ["CAPTURED"] * 3
                or final["remaining_calls"] != 0 or final["states"] != {"CAPTURED": 3}):
            raise b.BatchError("WP4_CONTROLLER_PREFLIGHT_FAILED")
        return {"status": "PASS", "budget": final, "model_requests": 0,
                "live_execution_authorized": False}


def archive_preview(root, pid, total, models, max_new_calls):
    """Projection over all WP4 plans in one real archive root.

    No shared production reservation is created. Existing report functions
    may write immutable diagnostic reports. This is a preflight snapshot,
    not authority to start a model request.
    """
    root = b.safe_root(root)
    w.base_for(pid)
    caps = policy(total, models)
    if type(max_new_calls) is not int or not 0 <= max_new_calls <= w.MAX_CHUNKS:
        raise b.BatchError("WP4_CONTROLLER_NEW_CALL_LIMIT_INVALID")
    if b.safe_path(root, Path("wp4-production")).exists():
        raise b.BatchError("WP4_USE_PRODUCTION_CONTROLLER")
    if b.safe_path(root, BASE / "policy.json").exists() or db_path(root).exists():
        raise b.BatchError("WP4_REHEARSAL_LEDGER_NOT_PRODUCTION_AUTHORITY")
    folder = b.safe_path(root, Path("wp4-transcripts"))
    plans = sorted(p.name for p in folder.iterdir())
    if pid not in plans or len(plans) > 100 or any(not re.fullmatch(r"wp4-[a-f0-9]{64}", p) for p in plans):
        raise b.BatchError("WP4_ARCHIVE_PLAN_SCOPE_INVALID")
    used = {m: 0 for m in caps["model_caps"]}
    reserved_sources, reserved_media, reserved_batches = set(), set(), set()
    blocked = []
    target_pending = []
    target_staged = False
    target_plan = None
    target_reserved = 0
    duplicate_reserved = False
    with controller_lock(root):
        for current in plans:
            _, base, plan = w.load(root, current)
            summary = w.status(root, current)
            if current == pid:
                target_plan = plan
                target_staged = summary["staged_chunks"] == summary["planned_chunks"]
                target_reserved = summary["reserved_primary_calls"]
            for window, row in zip(plan["chunks"], summary["chunks"]):
                if row["batch_id"] is None:
                    continue
                bound = w.read_binding(root, base, current, plan, window)
                if bound is None or bound[0]["batch_id"] != row["batch_id"]:
                    raise b.BatchError("WP4_ARCHIVE_BINDING_CHANGED")
                source_key, media_key = request_keys(plan, window, bound[0]["media_sha256"])
                if row["reserved"]:
                    if plan["model"] not in used:
                        raise b.BatchError("WP4_ARCHIVE_RESERVED_MODEL_OUTSIDE_POLICY")
                    used[plan["model"]] += 1
                    duplicate_reserved |= (source_key in reserved_sources or media_key in reserved_media
                                           or row["batch_id"] in reserved_batches)
                    reserved_sources.add(source_key)
                    reserved_media.add(media_key)
                    reserved_batches.add(row["batch_id"])
                if row["state"] in ("BLOCKED_UNSETTLED_CLAIM", "INVALID_CAPTURE"):
                    blocked.append({"plan_id": current, "chunk_index": window["index"],
                                    "state": row["state"]})
                if current == pid and row["state"] == "PENDING":
                    target_pending.append((window, row, source_key, media_key))
    count = sum(used.values())
    if count > total or any(used[m] > n for m, n in models.items()):
        raise b.BatchError("WP4_ARCHIVE_EXISTING_CLAIMS_EXCEED_CAP")
    if target_plan["model"] not in used:
        raise b.BatchError("WP4_ARCHIVE_TARGET_MODEL_UNAUTHORIZED")
    remaining = min(total - count, models[target_plan["model"]] - used[target_plan["model"]],
                    target_plan["primary_call_slots"] - target_reserved,
                    target_plan["max_calls"] - target_reserved)
    proposals, duplicates = [], []
    action = "NO_PENDING_PRIMARY_CALLS"
    if duplicate_reserved:
        action = "DUPLICATE_EXISTING_RESERVATIONS_REVIEW_REQUIRED"
    elif blocked:
        action = "RECOVER_OR_REVIEW_EXISTING_CLAIM_FIRST"
    elif not target_staged:
        action = "STAGE_ALL_CHUNKS_FIRST"
    elif target_pending and max_new_calls:
        if min(max_new_calls, len(target_pending)) > remaining:
            action = "SHARED_BUDGET_INSUFFICIENT"
        else:
            for window, row, source_key, media_key in target_pending[:max_new_calls]:
                if (source_key in reserved_sources or media_key in reserved_media
                        or row["batch_id"] in reserved_batches):
                    duplicates.append(window["index"])
                else:
                    proposals.append({"chunk_index": window["index"], "batch_id": row["batch_id"],
                                      "start_ms": window["start_ms"], "end_ms": window["end_ms"]})
                    reserved_sources.add(source_key)
                    reserved_media.add(media_key)
                    reserved_batches.add(row["batch_id"])
            if duplicates:
                action, proposals = "DUPLICATE_INPUT_REVIEW_REQUIRED", []
            else:
                action = "AWAIT_SEPARATE_LIVE_AUTHORIZATION"
    elif target_pending:
        action = "NO_NEW_CALLS_REQUESTED"
    return {"mode": "ARCHIVE_ONLY_BUDGET_PROJECTION", "plan_id": pid,
            "scope": "ALL_WP4_PLANS_IN_THIS_ROOT_NOT_ALL_PROVIDER_USAGE",
            "plan_count": len(plans), "observed_reserved_claims": count,
            "remaining_total_calls": total - count,
            "per_model": {m: {"cap": models[m], "observed_reserved_claims": used[m],
                              "remaining": models[m] - used[m]} for m in models},
            "target_remaining_primary_slots": remaining, "next_action": action,
            "blocking_chunks": blocked, "duplicate_target_chunks": duplicates,
            "proposed_batches": proposals, "reservation_created": False,
            "provider_usage_verified": False, "live_execution_authorized": False,
            "model_requests": 0}


def model_caps(values):
    result = {}
    for value in values:
        model, sep, amount = value.partition("=")
        if not sep or model in result or not amount.isascii() or not amount.isdecimal():
            raise b.BatchError("WP4_SHARED_MODEL_CAP_INVALID")
        result[model] = int(amount)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    preview = sub.add_parser("preview")
    preview.add_argument("--root", required=True)
    preview.add_argument("--plan", required=True)
    preview.add_argument("--max-total-calls", type=int, required=True)
    preview.add_argument("--model-cap", action="append", required=True)
    preview.add_argument("--max-new-calls", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        result = (validate() if args.command == "validate" else
                  archive_preview(args.root, args.plan, args.max_total_calls,
                                  model_caps(args.model_cap), args.max_new_calls))
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError,
            sqlite3.Error) as exc:
        print("WP4_CONTROLLER_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
