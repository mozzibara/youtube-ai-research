"""Fixed in-memory ACP lifecycle rehearsal. No real RPC, process or ledger.

The peer is not injectable; the only prompt frame contains fixed synthetic
bytes, never production data. This rehearses ordering, identity and capture,
not provider media support or a production submission grant.
"""
from __future__ import annotations

import base64
from pathlib import Path
from collections import deque
from threading import Lock

from . import research_batch as b
from . import wp5_acp_transport as t
from . import wp5_structured_observer as s
from . import wp5_transport_contract as contract

MODEL = contract.MODEL
SID = "synthetic-wp5-t-session"
URI = "file:///synthetic-fixture/sample.mp4"
MEDIA = b"synthetic binary fixture, not an MP4 file"
PROMPT = "Synthetic transmission fixture only."
ANSWER = b.json_bytes({"transcript": "synthetic response", "uncertainties": [], "status": "COMPLETE"})
SCENARIOS = ("success", "no_embedded_context", "model_mismatch", "session_changed",
             "config_changed", "input_changed", "approval_denied", "wrong_approval",
             "lock_lost", "cancel_before_reserve", "cancel_after_reserve",
             "timeout", "malformed", "wrong_session", "wrong_id", "permission",
             "noncomplete", "trailing_frame", "duplicate_message", "peer_media_mismatch")


class _Peer:
    def __init__(self, scenario):
        self.scenario = scenario
        self.sid = SID
        self.model = "gemini-4-neon"
        self.effort = "medium"
        self.queue = deque()
        self.stdin = self.stdout = self
        self.metadata = []
        self.turns = 0

    def options(self):
        return [
            {"id": "m", "category": "model", "type": "select", "currentValue": self.model,
             "options": [{"value": x} for x in ("gemini-4-neon", "gemini-4-carbon")]},
            {"id": "e", "category": "thought_level", "type": "select", "currentValue": self.effort,
             "options": [{"value": x} for x in ("medium", "high")]},
        ]

    def write(self, raw):
        req = s.read_frame(raw)
        method, rid, params = req["method"], req["id"], req["params"]
        if rid != len(self.metadata):
            raise b.BatchError("WP5_FIXTURE_ORDER")
        if rid == 0 and method == "initialize" and params == {"protocolVersion": 1, "clientCapabilities": {}}:
            result = {"protocolVersion": 1, "agentCapabilities": {"promptCapabilities": {
                "image": True, "audio": False, "embeddedContext": self.scenario != "no_embedded_context"}}}
        elif rid == 1 and method == "session/new" and params == {"cwd": str(Path.cwd()), "mcpServers": []}:
            result = {"sessionId": self.sid, "configOptions": self.options()}
        elif rid in (2, 3) and method == "session/set_config_option":
            expected = {"sessionId": self.sid, "configId": "m" if rid == 2 else "e",
                        "value": "gemini-4-carbon" if rid == 2 else "high"}
            if params != expected:
                raise b.BatchError("WP5_FIXTURE_SELECTOR_SCOPE")
            if rid == 2 and self.scenario != "model_mismatch":
                self.model = params["value"]
            if rid == 3:
                self.effort = params["value"]
            result = {"configOptions": self.options()}
        else:
            raise b.BatchError("WP5_FIXTURE_METADATA_ONLY")
        self.metadata.append(method)
        self.queue.append(s.rpc_frame({"jsonrpc": "2.0", "id": rid, "result": result}))
        return len(raw)

    def flush(self):
        pass

    def readline(self, limit):
        return self.queue.popleft() if self.queue else b""

    def turn(self, raw, rid):
        """Only the fixed fixture can be sent to this in-memory peer."""
        self.turns += 1
        req = s.read_frame(raw)
        params = req.get("params")
        if (self.turns != 1 or req.get("method") != "session/prompt"
                or req.get("id") != rid or params != _params(self.sid)
                or self.model != "gemini-4-carbon" or self.effort != "high"):
            raise b.BatchError("WP5_FIXTURE_TURN_SCOPE")
        block = params["prompt"][1]["resource"]
        decoded = base64.b64decode(block["blob"], validate=True)
        if decoded != MEDIA or self.scenario == "peer_media_mismatch":
            raise b.BatchError("WP5_FIXTURE_MEDIA_MISMATCH")
        if self.scenario == "timeout":
            raise TimeoutError
        if self.scenario == "malformed":
            return b"not-json\n"
        sid = "other-session" if self.scenario == "wrong_session" else self.sid
        end = {"jsonrpc": "2.0", "id": rid + int(self.scenario == "wrong_id"),
               "result": {"stopReason": "max_tokens" if self.scenario == "noncomplete" else "end_turn"}}
        def chunk(text, mid):
            return {"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": sid,
                    "update": {"sessionUpdate": "agent_message_chunk", "messageId": mid,
                               "content": {"type": "text", "text": text}}}}
        text = ANSWER.decode("utf-8")
        frames = [chunk(text[:20], "fixture-answer"),
                  chunk(text[20:], "other" if self.scenario == "duplicate_message" else "fixture-answer"), end]
        if self.scenario == "permission":
            frames.insert(0, {"jsonrpc": "2.0", "id": 80, "method": "session/request_permission", "params": {}})
        if self.scenario == "trailing_frame":
            frames.append(end)
        return b"".join(s.rpc_frame(frame) for frame in frames)


def _params(sid):
    return {"sessionId": sid, "prompt": [{"type": "text", "text": PROMPT},
            {"type": "resource", "resource": {"uri": URI, "mimeType": "video/mp4",
                                             "blob": base64.b64encode(MEDIA).decode("ascii")}}]}


class _FixtureRun:
    """A locked single-slot synthetic state machine; no real dispatcher API."""
    def __init__(self, scenario):
        if scenario not in SCENARIOS:
            raise b.BatchError("WP5_FIXTURE_SCENARIO_INVALID")
        self.scenario = scenario
        self.peer = _Peer(scenario)
        self.lock = Lock()
        self.state = "NEW"
        self.history = ["NEW"]
        self.binding = self.binding_sha = self.approval_sha = self.reservation_sha = None
        self.reserved = self.attempts = self.settled = 0
        self.response = None
        self.media = MEDIA
        self.lock_held_candidate = True
        self.methods = []

    def _move(self, state):
        self.state = state
        self.history.append(state)

    def _stop(self, code):
        self._move("STOPPED_CONSUMED_NO_REPLAY" if self.reserved else "STOPPED_BEFORE_RESERVATION")
        raise b.BatchError(code)

    def _identity(self):
        return {"schema": "wp5_synthetic_transport_binding_v1", "synthetic_only": True,
                "session_sha256": b.digest(self.peer.sid.encode("utf-8")),
                "selector_sha256": b.digest(b.json_bytes(self.peer.options())),
                "model": MODEL, "effort": "high", "prompt_sha256": b.digest(PROMPT.encode("utf-8")),
                "media_sha256": b.digest(self.media), "media_bytes": len(self.media),
                "fixture_executable_sha256": b.digest(b"fixed synthetic peer only")}

    def _check(self, required_state):
        if self.state != required_state:
            raise b.BatchError("WP5_FIXTURE_STATE_NO_REPLAY")
        if not self.lock_held_candidate or self.binding != self._identity() or self.binding_sha != b.digest(b.json_bytes(self.binding)):
            self._stop("WP5_FIXTURE_BINDING_OR_LOCK_CHANGED")

    def prepare(self):
        with self.lock:
            if self.state != "NEW":
                raise b.BatchError("WP5_FIXTURE_STATE_NO_REPLAY")
            try:
                ex = t._exchange(self.peer, Path.cwd(), MODEL, True, self.methods, configure=True)
            except (b.BatchError, ValueError, OSError):
                self._stop("WP5_FIXTURE_PREPARATION_FAILED")
            sel = ex["selection"]
            if (sel["session_candidate_sha256"] != b.digest(self.peer.sid.encode("utf-8"))
                    or sel["config_snapshot_sha256"][-1] != b.digest(b.json_bytes(self.peer.options()))
                    or not ex["protocol"]["prompt_capabilities"]["embeddedContext"]):
                self._stop("WP5_FIXTURE_MEDIA_OR_SESSION_CANDIDATE_UNAVAILABLE")
            self.binding = self._identity()
            self.binding_sha = b.digest(b.json_bytes(self.binding))
            self._move("PREPARED_NO_PROMPT")
            return self.binding_sha

    def approve(self, binding_sha, *, confirmed=False):
        with self.lock:
            self._check("PREPARED_NO_PROMPT")
            if confirmed is not True or binding_sha != self.binding_sha:
                self._stop("WP5_FIXTURE_APPROVAL_REQUIRED")
            self.approval_sha = b.digest(b.json_bytes({"binding_sha256": self.binding_sha,
                                                     "synthetic_approval": True, "max_slots": 1}))
            self._move("SYNTHETIC_APPROVED")
            return self.approval_sha

    def reserve(self, approval_sha):
        with self.lock:
            self._check("SYNTHETIC_APPROVED")
            if approval_sha != self.approval_sha or self.reserved:
                self._stop("WP5_FIXTURE_RESERVATION_SCOPE")
            self.reservation_sha = b.digest(b.json_bytes({"approval_sha256": self.approval_sha,
                                                         "binding_sha256": self.binding_sha, "slot": 1}))
            self.reserved = 1
            self._move("SYNTHETIC_RESERVED")
            return self.reservation_sha

    def cancel(self):
        with self.lock:
            if self.state not in ("PREPARED_NO_PROMPT", "SYNTHETIC_APPROVED", "SYNTHETIC_RESERVED"):
                raise b.BatchError("WP5_FIXTURE_STATE_NO_REPLAY")
            self._stop("WP5_FIXTURE_CANCELLED")

    def submit(self, reservation_sha):
        with self.lock:
            self._check("SYNTHETIC_RESERVED")
            if reservation_sha != self.reservation_sha or self.attempts:
                self._stop("WP5_FIXTURE_RESERVATION_SCOPE")
            rid = len(self.methods)
            frame = s.rpc_frame({"jsonrpc": "2.0", "id": rid, "method": "session/prompt",
                                 "params": _params(self.peer.sid)})
            # The attempt is consumed before even the synthetic peer sees it.
            self.attempts = 1
            self._move("SYNTHETIC_ATTEMPT_CONSUMED")
            try:
                wire = self.peer.turn(frame, rid)
                joined, verdict = t.review_turn(wire, self.binding["session_sha256"], rid)
                if verdict["response_self_report"] != "COMPLETE" or joined != ANSWER:
                    raise b.BatchError("WP5_FIXTURE_RESPONSE_MISMATCH")
            except (b.BatchError, ValueError, TimeoutError, OSError):
                self._stop("WP5_FIXTURE_TURN_FAILED")
            self.response = verdict["response_sha256"]
            self.settled = 1
            self._move("SYNTHETIC_SETTLED")

    def report(self, error=None):
        return {"schema": "wp5_transport_rehearsal_v1", "scenario": self.scenario,
                "state": self.state, "state_path": list(self.history), "error_code": error,
                "synthetic_only": True, "metadata_methods": list(self.methods),
                "binding_sha256": self.binding_sha, "synthetic_approval_sha256": self.approval_sha,
                "synthetic_reservation_sha256": self.reservation_sha,
                "synthetic_reserved": self.reserved, "synthetic_prompt_attempts": self.attempts,
                "synthetic_peer_turns": self.peer.turns, "synthetic_settled": self.settled,
                "synthetic_response_sha256": self.response, "actual_rpc_requests": 0,
                "actual_approval_created": False, "actual_reservation_created": False,
                "native_mp4_delivery_verified": False, "provider_model_verified": False,
                "automatic_transport_fallback": False, "replay_authorized": False,
                "live_execution_authorized": False, "model_requests": 0}


def rehearse(scenario="success"):
    run = _FixtureRun(scenario)
    error = None
    try:
        binding = run.prepare()
        if scenario == "session_changed":
            run.peer.sid = "different-session"
        if scenario == "config_changed":
            run.peer.model = "gemini-4-neon"
        if scenario == "input_changed":
            run.media = b"changed fixture bytes"
        if scenario == "cancel_before_reserve":
            run.cancel()
        approval = run.approve(binding, confirmed=scenario != "approval_denied")
        if scenario == "wrong_approval":
            approval = "0"*64
        if scenario == "lock_lost":
            run.lock_held_candidate = False
        reservation = run.reserve(approval)
        if scenario == "cancel_after_reserve":
            run.cancel()
        run.submit(reservation)
    except b.BatchError as exc:
        error = b.public_error_code(exc)
    return run.report(error)
