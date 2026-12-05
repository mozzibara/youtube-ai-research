"""Fixed in-memory owned terminal rehearsal. No process, OS input or real ledger."""
from __future__ import annotations

import hashlib
import json
from threading import Lock

INPUT = b"WP5 fixed terminal submission"
RESPONSE = b"WP5 fixed synthetic terminal response"
SCENARIOS = (
    "success", "prepare_failure", "session_changed", "process_changed",
    "input_changed", "approval_denied", "approval_wrong", "lock_lost",
    "cancel_before_reserve", "cancel_after_reserve", "reservation_wrong",
    "partial_write", "write_error", "timeout", "nonzero_exit",
    "wrong_response", "wrong_session", "truncated", "drain_failure",
    "cleanup_failure", "duplicate_submit",
)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _seal(obj):
    return _sha(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("ascii"))


class _Stopped(RuntimeError):
    pass


class _Fixture:
    """Only fixed bytes and synthetic identities. No injectable external endpoint."""

    def __init__(self, scenario):
        self.scenario = scenario
        self.session = "fixed-terminal-session"
        self.process = "fixed-terminal-process"
        self.input = INPUT
        self.lock = Lock()
        self.owned = True
        self.state = "NEW"
        self.path = [self.state]
        self.binding = self.approval = self.reservation = self.response = None
        self.reserved = self.attempts = self.writes = self.settled = 0
        self.error = None

    def _move(self, state):
        self.state = state
        self.path.append(state)

    def _stop(self, reason):
        self.error = reason
        self._move("STOPPED_CONSUMED_NO_REPLAY" if self.reserved else "STOPPED_BEFORE_RESERVATION")
        raise _Stopped(reason)

    def _identity(self):
        return _seal({"session": self.session, "process": self.process,
                      "input_sha256": _sha(self.input), "fixture_only": True,
                      "executable_sha256": _sha(b"fixed terminal fixture")})

    def _require(self, state):
        if self.state != state:
            raise _Stopped("STATE_NO_REPLAY")
        if not self.owned or (self.binding is not None and self.binding != self._identity()):
            self._stop("OWNERSHIP_OR_BINDING_CHANGED")

    def prepare(self):
        with self.lock:
            self._require("NEW")
            if self.scenario == "prepare_failure":
                self._stop("PREPARATION_UNVERIFIED")
            self.binding = self._identity()
            self._move("PREPARED_INPUT_LOCKED")
            return self.binding

    def approve(self, binding, confirmed):
        with self.lock:
            self._require("PREPARED_INPUT_LOCKED")
            if confirmed is not True or binding != self.binding:
                self._stop("APPROVAL_REQUIRED")
            self.approval = _seal({"binding": binding, "synthetic_slots": 1})
            self._move("SYNTHETIC_APPROVED")
            return self.approval

    def reserve(self, approval):
        with self.lock:
            self._require("SYNTHETIC_APPROVED")
            if approval != self.approval or self.reserved:
                self._stop("APPROVAL_BINDING_MISMATCH")
            self.reservation = _seal({"binding": self.binding, "approval": approval, "slot": 1})
            self.reserved = 1
            self._move("SYNTHETIC_RESERVED")
            return self.reservation

    def cancel(self):
        with self.lock:
            if self.state not in ("PREPARED_INPUT_LOCKED", "SYNTHETIC_APPROVED", "SYNTHETIC_RESERVED"):
                raise _Stopped("STATE_NO_REPLAY")
            self._stop("CANCELLED")

    def _write(self, wire):
        # Called only after synthetic consumption. Never invokes OS I/O.
        self.writes += 1
        if wire != INPUT or self.writes != 1:
            raise _Stopped("FIXTURE_WIRE_MISMATCH")
        if self.scenario == "write_error":
            raise _Stopped("WRITE_ERROR")
        return len(wire) - int(self.scenario == "partial_write")

    def submit(self, reservation):
        with self.lock:
            self._require("SYNTHETIC_RESERVED")
            if reservation != self.reservation or self.attempts:
                self._stop("RESERVATION_BINDING_MISMATCH")
            # Real integration must persist this transition before its first
            # possible submission byte. This rehearsal has no durable store.
            self.attempts = 1
            self._move("SYNTHETIC_ATTEMPT_CONSUMED")
            try:
                if self._write(self.input) != len(INPUT):
                    raise _Stopped("PARTIAL_WRITE")
                faults = {"timeout": "TIMEOUT", "nonzero_exit": "NONZERO_EXIT",
                          "wrong_session": "RESPONSE_SESSION_MISMATCH",
                          "truncated": "OUTPUT_TRUNCATED", "drain_failure": "DRAIN_UNVERIFIED",
                          "cleanup_failure": "CLEANUP_UNVERIFIED"}
                if self.scenario in faults:
                    raise _Stopped(faults[self.scenario])
                data = b"wrong" if self.scenario == "wrong_response" else RESPONSE
                if data != RESPONSE:
                    raise _Stopped("RESPONSE_MISMATCH")
            except _Stopped as exc:
                self._stop(str(exc))
            self.response = _sha(data)
            self.settled = 1
            self._move("SYNTHETIC_SETTLED")

    def report(self):
        return {"schema": "wp5_terminal_rehearsal_v1", "scenario": self.scenario,
                "state": self.state, "state_path": list(self.path), "error": self.error,
                "binding_sha256": self.binding, "approval_sha256": self.approval,
                "reservation_sha256": self.reservation, "response_sha256": self.response,
                "synthetic_reserved": self.reserved, "synthetic_attempts": self.attempts,
                "synthetic_writes": self.writes, "synthetic_settled": self.settled,
                "synthetic_only": True, "native_conpty_exercised": False,
                "actual_approval_created": False, "actual_reservation_created": False,
                "native_mp4_delivery_verified": False, "provider_model_verified": False,
                "live_execution_authorized": False, "automatic_transport_fallback": False,
                "replay_authorized": False, "model_requests": 0}


def rehearse(scenario="success"):
    if scenario not in SCENARIOS:
        raise ValueError("INVALID_TERMINAL_FIXTURE_SCENARIO")
    run = _Fixture(scenario)
    try:
        binding = run.prepare()
        if scenario == "session_changed":
            run.session = "different"
        if scenario == "process_changed":
            run.process = "different"
        if scenario == "input_changed":
            run.input = b"different fixture"
        if scenario == "cancel_before_reserve":
            run.cancel()
        approval = run.approve(binding, scenario != "approval_denied")
        if scenario == "approval_wrong":
            approval = "0"*64
        if scenario == "lock_lost":
            run.owned = False
        reservation = run.reserve(approval)
        if scenario == "cancel_after_reserve":
            run.cancel()
        if scenario == "reservation_wrong":
            reservation = "0"*64
        run.submit(reservation)
        if scenario == "duplicate_submit":
            try:
                run.submit(reservation)
            except _Stopped:
                pass
    except _Stopped:
        pass
    return run.report()
