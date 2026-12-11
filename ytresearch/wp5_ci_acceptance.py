"""Fixed CI suite evidence aggregator; never attests a provider or authorizes live work."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from . import wp5_conpty as c
from . import wp5_v7_acceptance as a

SINGLE = ("WP5_CONPTY_SYNTHETIC_EVIDENCE", "WP5_NATIVE_JOURNAL_FIRST",
          "WP5_NATIVE_JOURNAL_FINAL", "WP5_NATIVE_JOURNAL_REOPEN",
          "WP5_BROKEN_PIPE_EVIDENCE", "WP5_NATIVE_LEDGER_EVIDENCE",
          "WP5_JOB_DENIED_EVIDENCE", "WP5_PARENT_HANDLE_EVIDENCE")
MULTIPLE = ("WP5_CONPTY_FAULT_EVIDENCE", "WP5_OWNED_JOB_EVIDENCE",
            "WP5_JOURNAL_CRASH_EVIDENCE")
HEX = re.compile(r"[0-9a-f]{40}")
MAX_REPORT = 65536


def _safe(e):
    return (isinstance(e, dict) and e.get("synthetic_only") is True
            and e.get("live_execution_authorized") is False
            and type(e.get("model_requests")) is int and e["model_requests"] == 0)


def _fault(scenario, report):
    return (_safe(report) and report.get("scenario") == scenario
            and report.get("status") == c.UNKNOWN
            and report.get("fault_verified") is True
            and report.get("agy_transport_verified") is False
            and c.fault_verified(scenario, report.get("evidence")))


def _exact_map(items, key, expected):
    if (not isinstance(items, list) or len(items) != len(expected)
            or any(not isinstance(e, dict) or not isinstance(e.get(key), str) for e in items)):
        return {}
    result = {e[key]: e for e in items}
    return result if set(result) == set(expected) else {}


def _crashes_ok(items, windows):
    expected = {"before_worker": (0, "SUBMIT_INTENT")}
    if windows:
        expected.update(after_worker=(0, "SUBMIT_INTENT"), after_receipt=(1, "SUBMIT_INTENT"),
                        after_seal=(1, "CAPTURED"))
    found = _exact_map(items, "stage", expected)
    if not found:
        return False
    for stage, (count, phase) in expected.items():
        e = found[stage]
        v = e.get("reopen")
        if (not _safe(e) or not _safe(v) or e.get("owned_process_exit_verified") is not True
                or e.get("contention_blocked") is not True
                or v.get("status") != "BLOCKED_EXISTING_ATTEMPT_NO_REPLAY"
                or v.get("replay_authorized") is not False
                or v.get("blocking_phase") != phase
                or any(type(v.get(k)) is not int or v[k] != value for k, value in
                       {"reserved": 1, "settled": 0, "remaining": 1,
                        "receipt_count": count, "native_attempts_this_run": 0}.items())):
            return False
    return True


def _ledger_ok(e):
    return (_safe(e) and all(type(e.get(k)) is int and e[k] == value for k, value in
            {"native_attempts": 2, "consumed_or_reserved": 2, "remaining": 1,
             "reopen_native_attempts": 0}.items())
            and c.verified_success(e.get("first")) and _fault("nonzero_exit", e.get("second")))


def _handles_ok(e):
    if not _safe(e) or e.get("scope") != "CURRENT_PARENT_ONLY":
        return False
    before, samples, delta = e.get("before"), e.get("samples"), e.get("delta")
    return (type(before) is int and before >= 0 and isinstance(samples, list)
            and len(samples) == 8 and all(type(x) is int and x >= 0 for x in samples)
            and type(delta) is int and delta == samples[-1] - before
            and max(samples) - before <= 2)


def reduce_evidence(records, *, windows):
    def one(key):
        rows = records.get(key, [])
        return rows[0] if isinstance(rows, list) and len(rows) == 1 else None
    jobs = _exact_map(records.get("WP5_OWNED_JOB_EVIDENCE"), "scenario", ("force_worker", "watchdog"))
    journal = {"first": one("WP5_NATIVE_JOURNAL_FIRST"),
               "second": one("WP5_NATIVE_JOURNAL_FINAL"), "reopen": one("WP5_NATIVE_JOURNAL_REOPEN")}
    report = a.summarize(one("WP5_CONPTY_SYNTHETIC_EVIDENCE"), jobs,
                         one("WP5_BROKEN_PIPE_EVIDENCE"), journal)
    faults = _exact_map(records.get("WP5_CONPTY_FAULT_EVIDENCE"), "scenario", c.FAULT_SCENARIOS)
    denied = one("WP5_JOB_DENIED_EVIDENCE")
    checks = {"journal_process_kill": _crashes_ok(records.get("WP5_JOURNAL_CRASH_EVIDENCE"), windows)}
    if windows:
        checks.update(
            native_success=report["SYNTHETIC_NATIVE_TRANSPORT_VERIFIED"] == "STRUCTURAL_PASS_ONLY",
            job_lifecycle=report["OWNED_PROCESS_LIFECYCLE_VERIFIED"] == "STRUCTURAL_PASS_ONLY",
            anonymous_pipe=report["OS_BROKEN_PIPE_VERIFIED"] == "STRUCTURAL_PASS_ONLY",
            native_journal=report["NATIVE_JOURNAL_VERIFIED"] == "STRUCTURAL_PASS_ONLY",
            native_faults=bool(faults) and all(_fault(s, e.get("report")) for s, e in faults.items()),
            disposable_production_ledger=_ledger_ok(one("WP5_NATIVE_LEDGER_EVIDENCE")),
            job_attribute_failure=_safe(denied) and denied.get("scenario") == "injected_job_attribute_failure"
                and type(denied.get("create_or_resume_calls")) is int and denied["create_or_resume_calls"] == 0,
            bounded_parent_handles=_handles_ok(one("WP5_PARENT_HANDLE_EVIDENCE")))
    report.update(schema="wp5_v9_ci_acceptance_v1", evidence_origin="CI_JOB_LOG_STRUCTURAL_EVIDENCE",
                  platform="Windows" if windows else "Linux", checks=checks,
                  required_platform_evidence_complete=all(checks.values()),
                  OFFLINE_IMPLEMENTATION_COMPLETE="REQUIRED_SCOPE_IMPLEMENTED_UNVERIFIED",
                  offline_scope_exit="PENDING_EXACT_FULL_CI",
                  bounded_limitations=["OS_GENERATED_SHORT_WRITE", "GLOBAL_KERNEL_CLEANUP",
                      "LONG_DURATION_NATIVE_STRESS", "EXTERNAL_TAMPER_PROOF_SEAL"],
                  live_blockers=["CURRENT_EXECUTABLE_AND_LEDGER", "SAME_SESSION_ISOLATION",
                      "NATIVE_MP4_PROVIDER_DELIVERY", "TRUSTED_MODEL_AND_EFFORT_NO_FALLBACK",
                      "ACTUAL_DURABLE_DISPATCH_SETTLEMENT", "FIDELITY_EXPORT_REVIEW", "EXPLICIT_APPROVAL"],
                  OS_GENERATED_SHORT_WRITE="UNKNOWN",
                  GLOBAL_KERNEL_CLEANUP="UNKNOWN",
                  EXTERNAL_TAMPER_PROOF_SEAL="UNKNOWN",
                  STATIC_AGY_BINARY_INSPECTION="NOT_PERFORMED",
                  evidence=records)
    return report


def _context():
    # These values bind this report to the workflow context, not a signature.
    head = os.environ.get("WP5_CI_HEAD", "")
    checkout = os.environ.get("GITHUB_SHA", "")
    run = os.environ.get("GITHUB_RUN_ID", "")
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    if (os.environ.get("GITHUB_ACTIONS") != "true" or not HEX.fullmatch(head)
            or not HEX.fullmatch(checkout) or not run.isdecimal() or not attempt.isdecimal()):
        raise ValueError("WP5_CI_CONTEXT_REQUIRED")
    actual = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, check=True,
                            text=True, timeout=10).stdout.strip()
    if actual != checkout:
        raise ValueError("WP5_CI_CHECKOUT_MISMATCH")
    return {"head_sha": head, "checkout_sha": checkout, "run_id": run, "run_attempt": attempt}


def run():
    context = _context()
    records = {}
    totals = None
    outcome = None
    invalid = False
    # No caller command, endpoint, runtime or environment-derived executable.
    with subprocess.Popen([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace", bufsize=1) as child:
        for raw in child.stdout:
            print(raw, end="", flush=True)
            line = raw.strip()
            # unittest -v writes the test name without a newline on stderr;
            # merged stdout may start the first evidence record on that line.
            marker = re.search(r"(?:^| )(" + "|".join((*SINGLE, *MULTIPLE)) + r")=", line)
            if marker:
                key, payload = marker[1], line[marker.end():]
                try:
                    if len(payload) > MAX_REPORT:
                        raise ValueError("report limit")
                    value = json.loads(payload)
                    if not isinstance(value, dict):
                        raise ValueError("report type")
                    bucket = records.setdefault(key, [])
                    if len(bucket) >= 16:
                        raise ValueError("report count")
                    bucket.append(value)
                except (ValueError, UnicodeError):
                    invalid = True
            match = re.fullmatch(r"Ran (\d+) tests in ([0-9.]+)s", line)
            if match:
                totals = {"tests": int(match[1]), "seconds": float(match[2])}
            if totals is not None:
                match = re.fullmatch(r"OK(?: \(skipped=(\d+)\))?", line)
                if match:
                    outcome = {"skipped": int(match[1] or 0), "failed": 0, "errors": 0}
        rc = child.wait()
    report = reduce_evidence(records, windows=os.name == "nt")
    # Full CI conclusion is separately checked from GitHub Actions metadata.
    suite_ok = (rc == 0 and totals is not None and outcome is not None
                and totals["tests"] > outcome["skipped"] and not invalid)
    report["ci_context"] = context
    report["unit_suite"] = ({**totals, **outcome,
                             "passed": totals["tests"] - outcome["skipped"]} if suite_ok else None)
    report["OFFLINE_REGRESSION_VERIFIED"] = "UNIT_SUITE_PASS_ONLY" if suite_ok else "FAILED_OR_UNKNOWN"
    report["FULL_WORKFLOW_CONCLUSION"] = "VERIFY_EXTERNALLY"
    report["PUBLIC_SOURCE_AUDIT"] = "VERIFY_EXTERNALLY"
    report["required_platform_evidence_complete"] &= not invalid
    raw = json.dumps(report, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    print("WP5_OFFLINE_ACCEPTANCE_SHA256=" + hashlib.sha256(raw.encode("ascii")).hexdigest(), flush=True)
    print("WP5_OFFLINE_ACCEPTANCE=" + raw, flush=True)
    return 0 if suite_ok and report["required_platform_evidence_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(run())
