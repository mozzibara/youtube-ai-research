"""Offline WP5 observation and submission contract; no GUI/provider adapter.

Only deterministic synthetic rehearsal is exposed. Nothing here can press
a key, launch AGY, create a production claim or grant live authorization.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import tempfile
import sys

from . import research_batch as b
from . import transcript_workflow as w

SCHEMA = "wp5_offline_submission_events_v1"
STEPS = ("RESERVED", "READY_VERIFIED", "STAGED_VERIFIED", "SUBMIT_INTENT",
         "SUBMISSION_OBSERVED", "CAPTURED", "SETTLED")
MODES = ("MANUAL", "ASSISTED", "AUTO")
SHA = re.compile(r"[a-f0-9]{64}")


def exact_identity(identity):
    if (not isinstance(identity, dict) or set(identity) !=
            {"window_token", "process_token", "model", "effort", "prompt_sha256", "media_sha256"}
            or identity["model"] not in w.MODELS
            or identity["effort"] != b.MODELS[identity["model"]]
            or any(not isinstance(identity[k], str) or not SHA.fullmatch(identity[k])
                   for k in ("window_token", "process_token", "prompt_sha256", "media_sha256"))):
        raise b.BatchError("WP5_OBSERVATION_IDENTITY_INVALID")
    return identity


def assess_observation(identity, observation, *, staged):
    """Pure fail-closed predicate. A real trusted observation adapter is pending.

    No inference from clipboard contents, elapsed time or window title alone.
    A caller-supplied dictionary is not evidence of a real observation.
    """
    exact_identity(identity)
    if type(staged) is not bool or not isinstance(observation, dict):
        return "UNKNOWN"
    # Negative diagnostics can veto a synthetic match; their absence is not
    # evidence of real model availability. Preserve the v1 fixture journal.
    for warning in ("fallback_warning", "model_unavailable_warning", "effort_unsupported_warning"):
        if warning in observation:
            if observation[warning] is None:
                return "UNKNOWN"
            if observation[warning] is not False:
                return "MISMATCH"
    expected = {"window_token": identity["window_token"], "process_token": identity["process_token"],
                "model": identity["model"], "effort": identity["effort"],
                "ready": True, "foreground_matches": True, "blocking_dialog": False,
                "prior_submission": False}
    if staged:
        expected.update(prompt_sha256=identity["prompt_sha256"], media_sha256=identity["media_sha256"],
                        attachment_count=1)
    else:
        expected.update(input_empty=True, attachment_count=0)
    for key, value in expected.items():
        actual = observation.get(key)
        if actual is None:
            return "UNKNOWN"
        if type(actual) is not type(value) or actual != value:
            return "MISMATCH"
    return "SYNTHETIC_MATCH_ONLY"


def fixture_identity(index):
    return {"window_token": b.digest(f"window:{index}".encode()),
            "process_token": b.digest(f"process:{index}".encode()),
            "model": b.LENGTH_MODEL, "effort": b.MODELS[b.LENGTH_MODEL],
            "prompt_sha256": b.digest(b.PROMPT.encode()),
            "media_sha256": b.digest(f"synthetic-media:{index}".encode())}


def fixture_observation(identity, staged):
    result = {k: identity[k] for k in ("window_token", "process_token", "model", "effort")}
    result.update(ready=True, foreground_matches=True, blocking_dialog=False, prior_submission=False,
                  attachment_count=1 if staged else 0)
    if staged:
        result.update(prompt_sha256=identity["prompt_sha256"], media_sha256=identity["media_sha256"])
    else:
        result["input_empty"] = True
    return result


def event_body(index, phase, previous_sha, evidence):
    if type(index) is not int or not 1 <= index <= w.MAX_CHUNKS or phase not in STEPS:
        raise b.BatchError("WP5_EVENT_INVALID")
    if not isinstance(previous_sha, str) or not SHA.fullmatch(previous_sha):
        raise b.BatchError("WP5_EVENT_HASH_INVALID")
    if not isinstance(evidence, dict) or evidence.get("mode") not in MODES:
        raise b.BatchError("WP5_EVENT_EVIDENCE_INVALID")
    expected = {"fixture": True, "mode": evidence["mode"], "identity": fixture_identity(index)}
    if phase in ("READY_VERIFIED", "STAGED_VERIFIED", "SUBMIT_INTENT"):
        expected["observation"] = fixture_observation(expected["identity"], phase != "READY_VERIFIED")
    if b.json_bytes(evidence) != b.json_bytes(expected):
        raise b.BatchError("WP5_EVENT_EVIDENCE_INVALID")
    return {"schema": SCHEMA, "chunk_index": index, "phase": phase,
            "previous_sha256": previous_sha, "evidence_sha256": b.digest(b.json_bytes(evidence)),
            "evidence": evidence,
            "synthetic": True, "live_execution_authorized": False}


class FixtureJournal:
    """Append-only synthetic event chain with exclusive creation.

    Each instance is rooted at a disposable rehearsal directory. A record
    after SUBMIT_INTENT, even without SUBMISSION_OBSERVED, consumes the
    reservation and forbids replay. No production receipt is created.
    """
    def __init__(self, root, count):
        if type(count) is not int or not 1 <= count <= w.MAX_CHUNKS:
            raise b.BatchError("WP5_REHEARSAL_COUNT_INVALID")
        self.root = b.safe_root(root)
        if any((parent / name).exists() or b._is_symlink_or_junction(parent / name)
               for parent in (self.root, *self.root.parents)
               for name in ("wp4-production", "wp4-transcripts", "phase2-batches", "wp4-controller")):
            raise b.BatchError("WP5_FIXTURE_ROOT_MUST_BE_ISOLATED")
        self.count = count
        self.base = Path("wp5-offline-fixture")
        self.seed = b.digest(b.json_bytes({"schema": SCHEMA, "count": count}))
        self.marker = {"schema": SCHEMA, "count": count, "synthetic": True}
        b.write_once(self.root, self.base / "fixture.json", b.json_bytes(self.marker))

    def scan(self):
        marker = b.parse_json(b.read_bytes(b.safe_path(self.root, self.base / "fixture.json")))
        if marker != self.marker:
            raise b.BatchError("WP5_FIXTURE_MARKER_MISMATCH")
        directory = b.safe_path(self.root, self.base / "events")
        paths = sorted(directory.iterdir()) if directory.exists() else []
        if len(paths) > self.count * len(STEPS):
            raise b.BatchError("WP5_EVENT_LIMIT")
        previous = self.seed
        chunk_mode = None
        for i, path in enumerate(paths):
            if path.name != f"{i+1:06d}.json":
                raise b.BatchError("WP5_EVENT_SEQUENCE_GAP")
            raw = b.read_bytes(b.safe_path(self.root, self.base / "events" / path.name))
            obj = b.parse_json(raw)
            index, step = divmod(i, len(STEPS))
            if not isinstance(obj, dict):
                raise b.BatchError("WP5_EVENT_CHAIN_MISMATCH")
            expected = event_body(index + 1, STEPS[step], previous, obj.get("evidence"))
            if obj != expected or raw != b.json_bytes(expected):
                raise b.BatchError("WP5_EVENT_CHAIN_MISMATCH")
            if step == 0:
                chunk_mode = obj["evidence"]["mode"]
            elif obj["evidence"]["mode"] != chunk_mode:
                raise b.BatchError("WP5_EVENT_MODE_CHANGED_WITHIN_CHUNK")
            previous = b.digest(raw)
        finished, offset = divmod(len(paths), len(STEPS))
        return {"events": len(paths), "previous_sha256": previous, "settled": finished,
                "active_chunk": finished + 1 if offset else None,
                "phase": STEPS[offset-1] if offset else None,
                "reserved": finished + bool(offset),
                "remaining": self.count - finished - bool(offset),
                "blocked": bool(offset)}

    def append(self, state, phase, evidence):
        seq = state["events"]
        index, step = divmod(seq, len(STEPS))
        if index >= self.count or STEPS[step] != phase:
            raise b.BatchError("WP5_EVENT_TRANSITION_INVALID")
        obj = event_body(index + 1, phase, state["previous_sha256"], evidence)
        raw = b.json_bytes(obj)
        path = b.safe_path(self.root, self.base / "events" / f"{seq+1:06d}.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(raw)
            f.flush()
            b.os.fsync(f.fileno())
        complete = step == len(STEPS)-1
        return {"events": seq+1, "previous_sha256": b.digest(raw),
                "settled": index+1 if complete else index,
                "active_chunk": None if complete else index+1,
                "phase": None if complete else phase,
                "reserved": index+1, "remaining": self.count-index-1, "blocked": not complete}


class SyntheticSubmissionTransport:
    """A real in-memory dispatch boundary, never a GUI or provider adapter."""
    def __init__(self):
        self.dispatched = set()

    def send_once(self, journal, state, index, identity, observed, *, ambiguous=False):
        # Require the already-persisted canonical SUBMIT_INTENT and a fresh
        # matching input observation immediately before the simulated action.
        if state["phase"] != "SUBMIT_INTENT" or state["active_chunk"] != index:
            raise b.BatchError("WP5_SYNTHETIC_SUBMIT_INTENT_REQUIRED")
        path = b.safe_path(journal.root, journal.base / "events" / f'{state["events"]:06d}.json')
        raw = b.read_bytes(path)
        obj = b.parse_json(raw)
        expected = event_body(index, "SUBMIT_INTENT", obj.get("previous_sha256"), obj.get("evidence"))
        if (b.digest(raw) != state["previous_sha256"] or raw != b.json_bytes(expected)
                or obj["phase"] != "SUBMIT_INTENT" or obj["chunk_index"] != index
                or obj["evidence"]["identity"] != identity):
            raise b.BatchError("WP5_SYNTHETIC_SUBMIT_INTENT_CHANGED")
        verdict = assess_observation(identity, observed, staged=True)
        if verdict != "SYNTHETIC_MATCH_ONLY":
            return "BLOCKED_OBSERVATION_" + verdict
        if index in self.dispatched:
            raise b.BatchError("WP5_SYNTHETIC_DUPLICATE_DISPATCH")
        self.dispatched.add(index)
        return "SUBMISSION_UNKNOWN" if ambiguous else "SUBMISSION_OBSERVED"


def run_fixture(journal, *, mode="AUTO", pause_after=None, fail_at=None, observation_fault=None,
                dispatch_fault=None):
    """Simulate a sequential run only. No arbitrary callback or live adapter."""
    if mode not in MODES:
        raise b.BatchError("WP5_MODE_INVALID")
    if pause_after is not None and (type(pause_after) is not int or not 0 <= pause_after <= journal.count):
        raise b.BatchError("WP5_PAUSE_SCOPE_INVALID")
    if fail_at is not None and (not isinstance(fail_at, tuple) or len(fail_at) != 2
                              or type(fail_at[0]) is not int or not 1 <= fail_at[0] <= journal.count
                              or fail_at[1] not in STEPS):
        raise b.BatchError("WP5_FAILURE_INJECTION_INVALID")
    if observation_fault not in (None, "FOCUS", "MEDIA", "PROMPT", "UNKNOWN",
                                 "MODEL", "EFFORT", "MODEL_UNKNOWN", "FALLBACK",
                                 "MODEL_UNAVAILABLE", "EFFORT_UNSUPPORTED"):
        raise b.BatchError("WP5_OBSERVATION_FAULT_INVALID")
    if dispatch_fault not in (None, "AFTER_INTENT_FOCUS", "AFTER_INTENT_PROCESS",
                              "AFTER_INTENT_UNKNOWN", "AFTER_INTENT_MODEL",
                              "AFTER_INTENT_EFFORT", "AFTER_INTENT_FALLBACK",
                              "AFTER_INTENT_WINDOW", "AFTER_INTENT_PROMPT", "AFTER_INTENT_MEDIA",
                              "AFTER_INTENT_DIALOG", "AFTER_INTENT_PRIOR_SUBMISSION",
                              "AMBIGUOUS_SUBMISSION"):
        raise b.BatchError("WP5_DISPATCH_FAULT_INVALID")
    state = journal.scan()
    transport = SyntheticSubmissionTransport()
    observed_submissions = 0
    actions = 0
    result = "COMPLETE"
    if state["blocked"]:
        result = "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY"
    else:
        for index in range(state["settled"]+1, journal.count+1):
            if pause_after is not None and state["settled"] >= pause_after:
                result = "PAUSED_AT_SETTLEMENT"
                break
            identity = fixture_identity(index)
            for phase in STEPS:
                evidence = {"fixture": True, "mode": mode, "identity": identity}
                if phase in ("READY_VERIFIED", "STAGED_VERIFIED", "SUBMIT_INTENT"):
                    staged = phase != "READY_VERIFIED"
                    observed = fixture_observation(identity, staged)
                    if phase == "SUBMIT_INTENT" and observation_fault:
                        if observation_fault == "FOCUS":
                            observed["foreground_matches"] = False
                        elif observation_fault == "MEDIA":
                            observed["attachment_count"] = 2
                        elif observation_fault == "PROMPT":
                            observed["prompt_sha256"] = "0"*64
                        elif observation_fault == "MODEL":
                            observed["model"] = "different-model"
                        elif observation_fault == "EFFORT":
                            observed["effort"] = "different-effort"
                        elif observation_fault == "MODEL_UNKNOWN":
                            observed.pop("model")
                        elif observation_fault == "FALLBACK":
                            observed["fallback_warning"] = True
                        elif observation_fault == "MODEL_UNAVAILABLE":
                            observed["model_unavailable_warning"] = True
                        elif observation_fault == "EFFORT_UNSUPPORTED":
                            observed["effort_unsupported_warning"] = True
                        else:
                            observed.pop("ready")
                    verdict = assess_observation(identity, observed, staged=staged)
                    if verdict != "SYNTHETIC_MATCH_ONLY":
                        result = "BLOCKED_OBSERVATION_" + verdict
                        break
                    evidence["observation"] = observed
                if phase == "SUBMISSION_OBSERVED":
                    # A separate fresh observation after durable intent.
                    fresh = fixture_observation(identity, True)
                    if dispatch_fault == "AFTER_INTENT_FOCUS":
                        fresh["foreground_matches"] = False
                    elif dispatch_fault == "AFTER_INTENT_PROCESS":
                        fresh["process_token"] = "0"*64
                    elif dispatch_fault == "AFTER_INTENT_UNKNOWN":
                        fresh.pop("attachment_count")
                    elif dispatch_fault == "AFTER_INTENT_MODEL":
                        fresh["model"] = "different-model"
                    elif dispatch_fault == "AFTER_INTENT_EFFORT":
                        fresh["effort"] = "different-effort"
                    elif dispatch_fault == "AFTER_INTENT_FALLBACK":
                        fresh["fallback_warning"] = True
                    elif dispatch_fault == "AFTER_INTENT_WINDOW":
                        fresh["window_token"] = "0"*64
                    elif dispatch_fault == "AFTER_INTENT_PROMPT":
                        fresh["prompt_sha256"] = "0"*64
                    elif dispatch_fault == "AFTER_INTENT_MEDIA":
                        fresh["media_sha256"] = "0"*64
                    elif dispatch_fault == "AFTER_INTENT_DIALOG":
                        fresh["blocking_dialog"] = True
                    elif dispatch_fault == "AFTER_INTENT_PRIOR_SUBMISSION":
                        fresh["prior_submission"] = True
                    verdict = transport.send_once(journal, state, index, identity, fresh,
                                                  ambiguous=dispatch_fault == "AMBIGUOUS_SUBMISSION")
                    if verdict != "SUBMISSION_OBSERVED":
                        result = verdict
                        break
                    observed_submissions += 1
                state = journal.append(state, phase, evidence)
                if phase == "READY_VERIFIED" and mode == "MANUAL":
                    actions += 1
                if phase == "SUBMISSION_OBSERVED":
                    actions += int(mode != "AUTO")
                if fail_at == (index, phase):
                    result = "INJECTED_INTERRUPTION"
                    break
            if result != "COMPLETE":
                break
    # Replay from persisted bytes, not only in-memory state.
    final = journal.scan()
    if final != state:
        raise b.BatchError("WP5_FIXTURE_REPLAY_MISMATCH")
    return {"mode": mode, "status": result, "planned_chunks": journal.count,
            "settled_chunks": final["settled"], "reserved": final["reserved"],
            "remaining": final["remaining"], "blocking_phase": final["phase"],
            "simulated_submissions_this_run": len(transport.dispatched),
            "simulated_observed_submissions": observed_submissions,
            "simulated_operator_actions": actions,
            "provider_usage_verified": False, "model_requests": 0,
            "live_execution_authorized": False, "synthetic_only": True}


def validate(count):
    with tempfile.TemporaryDirectory() as tmp:
        return run_fixture(FixtureJournal(Path(tmp), count))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate",))
    parser.add_argument("--chunks", type=int, default=12)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(validate(args.chunks), indent=2, ensure_ascii=True))
        return 0
    except (b.BatchError, b.VerbatimError, OSError, ValueError, TypeError, KeyError) as exc:
        print("WP5_OFFLINE_BLOCKED:" + b.public_error_code(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
