"""Aggregate offline evidence only; never an operational approval or release gate."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile

from . import wp5_conpty as c
from . import wp5_owned_job as j
from . import wp5_native_rehearsal as n
from . import wp5_automation as a
from . import wp5_static_media as static


def _job_ok(report, scenario):
    return (isinstance(report, dict) and report.get("schema") == "wp5_owned_job_fixture_v1"
            and report.get("scenario") == scenario and report.get("synthetic_only") is True
            and all(report.get(k) is True for k in ("worker_job_member", "child_job_member",
                    "job_limit_readback", "worker_exit_verified", "child_exit_verified", "job_close_returned"))
            and report.get("worker_force_terminated") is (scenario == "force_worker")
            and report.get("watchdog_timeout_observed") is (scenario == "watchdog")
            and type(report.get("parent_already_in_job")) is bool
            and type(report.get("handle_close_failures")) is int and report["handle_close_failures"] == 0
            and report.get("console_server_cleanup_verified") is False
            and report.get("live_execution_authorized") is False
            and type(report.get("model_requests")) is int and report["model_requests"] == 0)


def _pipe_ok(report):
    return (isinstance(report, dict) and report.get("schema") == "wp5_broken_pipe_fixture_v1"
            and report.get("synthetic_only") is True and report.get("write_ok") is False
            and all(type(report.get(k)) is int for k in ("write_error", "requested", "written", "attempts", "model_requests"))
            and report["write_error"] in j.PIPE_CLOSURE_ERRORS
            and report.get("write_error_name") == j.PIPE_CLOSURE_ERRORS[report["write_error"]]
            and report["requested"] == len(b"wp5-fixed-pipe")
            and report["written"] == 0 and report["attempts"] == 1 and report["model_requests"] == 0
            and report.get("handle_cleanup_verified") is True and report.get("live_execution_authorized") is False)


def _journal_ok(journal):
    if not isinstance(journal, dict):
        return False
    first, second, reopen = (journal.get(k) for k in ("first", "second", "reopen"))
    if not all(isinstance(e, dict) for e in (first, second, reopen)):
        return False
    if not all(e.get("schema") == "wp5_native_journal_rehearsal_v1"
               and e.get("synthetic_only") is True
               and e.get("live_execution_authorized") is False
               and e.get("replay_authorized") is False
               and all(e.get(k) is False for k in ("actual_approval_created", "actual_reservation_created",
                       "production_ledger_modified", "native_mp4_delivery_verified",
                       "provider_model_verified", "automatic_transport_fallback"))
               and type(e.get("model_requests")) is int and e["model_requests"] == 0
               and all(type(e.get(k)) is int for k in ("planned_chunks", "reserved", "settled",
                      "remaining", "native_attempts_this_run", "receipt_count"))
               for e in (first, second, reopen)):
        return False
    return (first["planned_chunks"] == second["planned_chunks"] == reopen["planned_chunks"] == 6
            and first["status"] == "PAUSED_AT_SETTLEMENT"
            and (first["reserved"], first["settled"], first["remaining"], first["receipt_count"],
                 first["native_attempts_this_run"]) == (2, 2, 4, 2, 2)
            and c.verified_success(first.get("last_report"))
            and second["status"] == "STOPPED_CONSUMED_NO_REPLAY"
            and (second["reserved"], second["settled"], second["remaining"], second["receipt_count"],
                 second["native_attempts_this_run"]) == (5, 4, 1, 5, 3)
            and second.get("blocking_phase") == reopen.get("blocking_phase") == "SUBMIT_INTENT"
            and isinstance(second.get("last_report"), dict)
            and c.fault_verified("nonzero_exit", second["last_report"].get("evidence"))
            and reopen["status"] == "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY"
            and (reopen["reserved"], reopen["settled"], reopen["remaining"], reopen["receipt_count"],
                 reopen["native_attempts_this_run"]) == (5, 4, 1, 5, 0))


def summarize(native=None, jobs=None, pipe=None, journal=None, static_report=None):
    # Pure reducer validates structural synthetic evidence only. It cannot
    # authenticate CI, a user-supplied report, current executable or provider.
    jobs = jobs if isinstance(jobs, dict) else {}
    lifecycle = all(_job_ok(jobs.get(s), s) for s in ("force_worker", "watchdog"))
    success = c.verified_success(native)
    journal_ok = _journal_ok(journal)
    return {"schema": "wp5_v7_offline_acceptance_v1",
            "OFFLINE_IMPLEMENTATION_COMPLETE": "UNKNOWN",
            "OFFLINE_REGRESSION_VERIFIED": "UNKNOWN",
            "SYNTHETIC_NATIVE_TRANSPORT_VERIFIED": "STRUCTURAL_PASS_ONLY" if success else "UNKNOWN",
            "OWNED_PROCESS_LIFECYCLE_VERIFIED": "STRUCTURAL_PASS_ONLY" if lifecycle else "UNKNOWN",
            "NATIVE_JOURNAL_VERIFIED": "STRUCTURAL_PASS_ONLY" if journal_ok else "UNKNOWN",
            "OS_BROKEN_PIPE_VERIFIED": "STRUCTURAL_PASS_ONLY" if _pipe_ok(pipe) else "UNKNOWN",
            "ACTUAL_AGY_TRANSPORT_VERIFIED": "UNKNOWN",
            "NATIVE_MP4_DELIVERY_VERIFIED": "UNKNOWN",
            "PROVIDER_MODEL_VERIFIED": "UNKNOWN", "EFFECTIVE_EFFORT_VERIFIED": "UNKNOWN",
            "LIVE_EXECUTION_AUTHORIZED": False, "RELEASE_READY": False,
            "release": "HOLD", "actual_transport": "BLOCKED",
            "model_requests": 0, "provider_usage": "UNKNOWN",
            "evidence_origin": "LOCAL_FIXED_FIXTURES_NOT_ATTESTED_CI",
            "evidence": {"native": native, "jobs": jobs, "pipe": pipe,
                         "journal": journal, "static": static_report}}


def collect(exe=None):
    if os.name != "nt":
        return summarize()
    native = c.smoke()
    jobs = {s: j.lifecycle_probe(s) for s in ("force_worker", "watchdog")}
    pipe = j.broken_pipe_probe()
    with tempfile.TemporaryDirectory() as tmp:
        journal = a.FixtureJournal(Path(tmp), 6)
        first = n._run(journal, pause_after=2)
        second = n._run(journal, fault="nonzero_exit", fault_chunk=5)
        reopen = n._run(journal)
    report = static.inspect_local_executable(exe) if exe else None
    return summarize(native, jobs, pipe, {"first": first, "second": second, "reopen": reopen}, report)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--static-exe")
    args = p.parse_args(argv)
    try:
        result = collect(args.static_exe)
    except (OSError, ValueError, RuntimeError, a.b.BatchError):
        result = summarize()
        result["collection"] = "BLOCKED_OR_INCOMPLETE"
        print(json.dumps(result, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
