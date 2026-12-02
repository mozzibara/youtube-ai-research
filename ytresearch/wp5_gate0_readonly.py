"""WP5 Gate 0 local read-only audit. No AGY execution, network, or ledger writes.

Run as a standalone script with trusted Python 3.12 -I -S -B.
The frozen source archive or directory is an input, not an executable.
Only the exact verified Python blobs are loaded in memory. Historical
report persistence is removed in this isolated reader, not in production.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes as w
import hashlib
import importlib.abc
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import zipfile

FROZEN = "9e289cf08fe0f3dda0beb01c60961d5ff18e5b86"
STATIC_REPORT_SHA = "2b58b5bb75a64c93fb58aad5294feefadc459dec010741e9c02527424c42c73e"
EXE_SHA = "eaec8e3fc809df032dd8c496a86f6d53351942ec6c5cb7215d04f2c72a85bff8"
# Canonical parsed-object fingerprints from the previously supplied reports,
# NOT raw byte digests or signatures. Local raw digests are reported separately.
HISTORICAL = {
    "r9": "40a59b325ee050042f7ecb0bfd3544ee431c0fc7fef98734fcabe0a80096281d",
    "acp": "143ff8f62066ec00c617e5f98c42746a41935e7190dfd9984b84a93c9b5614be",
    "stopped": "2f72104ca97504611a176caa2fc971b4b6dc0cfcf5e40cfd26c9f1a7e60fa059"
}
BLOBS = {
    "__init__.py": "f19f46bf12b0b4ac551b6cdc5e95a0f21d41e473",
    "__main__.py": "f895fd51ddd2c0fd0d46275ba1ad16efb99725de",
    "agent.py": "1c28e20f5815c3d42d45fb1070ed9e968049da36",
    "batch.py": "43e1ff81d1ccffa196e65c1dd0891b86271403b6",
    "batch_budget.py": "adf0372615bc0945f7d64b42e0787e3ad4da8e1d",
    "batch_checkpoint.py": "26421e2d381ba1f1c0742e7a966775dda8f18d16",
    "batch_plan.py": "bd82d0f557bb215acebdc180eb1ab9cafd1ea2ff",
    "batch_queue.py": "cadac58dfd94adbc89feeacfafe719e18a619957",
    "batch_stress.py": "2fadb9714544ca99f18f309c9100623f37ed9591",
    "batch_worker_contract.py": "d2486ae67c7918de2f5824d6efcf31b57fee8f35",
    "claim_adjudication.py": "552e2d9b20fa5d18211b42c20530086af5e0df05",
    "claim_remediation.py": "43fa07423138a8072243cad4166232869b2c17f8",
    "claim_review.py": "ab9ff044dd6879b9e2f1d7b47a18ac0c6449a45b",
    "collector.py": "ca303498db1f719d6e88919677e3df6addd5675a",
    "definitions.py": "724636cd52bd19459dc08e0115347112220ee6a7",
    "diagnostics.py": "28ecb12a70870d4c4b178555d2a188e78381bb57",
    "evidence_refs.py": "83c36fd54c398ece7436312b08f7a3c11336a337",
    "extraction_policy.py": "a1949b2e999a6013582db789855746ec2a1ee6b3",
    "manual_verbatim.py": "45bd7a938fac4ec1995204b3bd7c4fd167a92959",
    "multimodal.py": "b4a490b7fd7d681722a5abc337b992c0650146f2",
    "multimodal_quality.py": "198a28f5178eeb5b6f24f88426c9afe95601bc69",
    "normalization.py": "020a47b82222a9da19e967ef4fd46b7d614ccc6e",
    "phase5f_audit.py": "01041360bf237989a24237566d0541e33574684e",
    "phase5f_offline.py": "f31178998ba434d61713bf8214f2c058ec750ce1",
    "phase5f_recovery.py": "912ca8dbea33c5d53856745863ffeeebf4ec56db",
    "phase5f_staging.py": "06fac355fb2b24244fbc9d0700e17b6f0800efa9",
    "phase5f_validation.py": "aa73a104c6b689ea18870a1d916b7ed98ec36777",
    "pipeline.py": "3a371d77b3c84ca7889268c277c0e931ecbb3318",
    "production_controller.py": "f3b60d74ec9ef7fb7415fd4769a1f08fb1f4fdb6",
    "progress.py": "e0e291a67ba58d7f556f24b953841bf2a21099de",
    "quality_gate.py": "c4caed6b606fdbb6808989fcb1b493e23dc3fd61",
    "research_batch.py": "692469cb46acfb4004a09075632ad6ec6fdeb3de",
    "research_report.py": "72bbfd071f163d3b91230988e07e6ac5c0acd5aa",
    "research_runner.py": "947155d57beed134d4001ff745b0154a910672a5",
    "research_state.py": "de17868b4d3c7f231c39980ade3fc2327fc7de24",
    "review_attestation.py": "fd84bec54b23c62b074a7b81385e3d0a9bb60fac",
    "storage.py": "0e378d1ec6d812470058608a7067f35c85ed69a3",
    "timed_pilot.py": "bb5b37a10aa6f17ae0d16268910a2ee419799f8a",
    "timeline.py": "260ffd4a708c19293b3d441360f6c468d9c7d584",
    "transcript_controller.py": "3c5cc1798f8fdf1b1417cfa3d68f8cf1adad952d",
    "transcript_workflow.py": "f6caa9de4ff2dc58838e7bc2edf76a0084142a52",
    "video_evidence.py": "e9c1edafc5416cf23896cc611c15dccbb97be48c",
    "wp5_acp_selection.py": "412091b572d9704cf5bb49d6df425e26adc254ea",
    "wp5_acp_transport.py": "372af797b5d1c938a414a62ff2ad37e33180e727",
    "wp5_authorization.py": "78632942ee40b2f65f6ce1dd412126e83b3bfe2f",
    "wp5_automation.py": "432729ce91b90bc4f5aabf72c4879c45851b405f",
    "wp5_capability_probe.py": "c0677f9eab3f7363a09426c7dcc976cc6a8c5a3f",
    "wp5_ci_acceptance.py": "ebdb92003190087b2066040f1a07fe6d4aef4c0d",
    "wp5_cli.py": "ad23645f5742d3f0aeb6fedfcfa77a9897b3cd39",
    "wp5_conpty.py": "c6ec787aec8c6f154546fc0cfad495ad719d1ec4",
    "wp5_final_preflight.py": "233f30876e47a02147461dd3119d1c6f12964155",
    "wp5_lock_recovery.py": "252158e9b4ddba5e2416e6ddc9402f9087023e10",
    "wp5_native_rehearsal.py": "41e9fc65acee8bbf0cb9a22d1e02728065986484",
    "wp5_observation_contract.py": "ba9923d90fa7b3043111e08bdf12ab26b1aca887",
    "wp5_observer.py": "e27a28f0b6f856721e9701d7dac6c2c8dde72a89",
    "wp5_offline_review.py": "ea4cea358dec31ddd2dabeb7ff73f4d58c8d9aaa",
    "wp5_owned_job.py": "8513a9cfff0e0bb010330d913a4909f7d57b2ea4",
    "wp5_preinvoke_guard.py": "2a224f3848188d2152530c7cf8d163648490228b",
    "wp5_release_acceptance.py": "d04e82cf7210d5744fcfd0457d21dde91b6b8211",
    "wp5_static_media.py": "8834593b774163d78687678a56c2dbcd27a3cd09",
    "wp5_stopped_attempt.py": "e6ffc4f132f07eb9bb3b6e4761061bd2bce5fa53",
    "wp5_structured_observer.py": "a1e339e1bb0d6b763caf748210de4af5ace83ed9",
    "wp5_terminal_rehearsal.py": "cf1e3bc5356375a16f6abcf2a2aa2266a377a547",
    "wp5_transport_contract.py": "21be4b5a416739e4cc390b02ca2b94a5b1a3393d",
    "wp5_transport_rehearsal.py": "cee91adfe7cc7ca31e3495e13fc982ff97eb8049",
    "wp5_tui_launch.py": "4916081a9498e5d6fa86065f2f5d5577e60070e0",
    "wp5_v7_acceptance.py": "e49b2cdd62dd21c70f755968b8b299d0248aac27",
    "wp6_acquisition.py": "382db6c8a89527faabbe6915b73346afaa7068bc",
    "wp6_workspace.py": "9d91c33c0529c510802c4289cde062795ec99c0c"
}

class Blocked(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise Blocked(code)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_json(raw):
    def pairs(seq):
        result = {}
        for k, v in seq:
            need(k not in result, "DUPLICATE_JSON_KEY")
            result[k] = v
        return result
    def bad(_):
        raise Blocked("NONFINITE_JSON")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs,
                      parse_constant=bad)


def local_path(raw, *, directory=False):
    path = Path(raw)
    need(os.name == "nt" and path.is_absolute() and len(path.drive) == 2
         and path.drive[1] == ":" and ":" not in str(path)[2:]
         and ".." not in path.parts, "EXPLICIT_LOCAL_PATH_REQUIRED")
    fn = ctypes.WinDLL("kernel32").GetDriveTypeW
    fn.argtypes, fn.restype = [w.LPCWSTR], w.DWORD
    need(fn(path.anchor) == 3, "FIXED_DRIVE_REQUIRED")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        need(not part.is_symlink() and not getattr(info, "st_file_attributes", 0) & 0x400,
             "REPARSE_POINT_FORBIDDEN")
    need((path.is_dir() or path.is_file()) if directory is None else
         (path.is_dir() if directory else path.is_file()), "INPUT_TYPE_INVALID")
    return path.resolve(strict=True)


def bounded_read(path, limit=1024 * 1024):
    st = path.stat()
    need(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= limit, "INPUT_SIZE_INVALID")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    need(len(raw) == st.st_size and len(raw) <= limit, "INPUT_CHANGED")
    return raw


def audit_guard(event, args):
    # Defense in depth for trusted frozen Python, not an OS sandbox.
    if event == "open":
        _, mode, flags = args
        forbidden = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
        if (isinstance(flags, int) and flags & forbidden) or (
                isinstance(mode, str) and any(c in mode for c in "wax+")):
            raise Blocked("READONLY_WRITE_DENIED")
    if (event.startswith(("subprocess.", "socket.", "urllib.", "sqlite3.connect",
                          "os.exec", "os.spawn", "os.posix_spawn", "os.startfile",
                          "os.system", "winreg.", "shutil."))
            or event in {"os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod",
                         "os.chown", "os.link", "os.symlink", "os.truncate",
                         "os.utime", "os.kill", "os.killpg"}):
        raise Blocked("READONLY_EXTERNAL_OR_MUTATION_DENIED")


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def source_bytes(path):
    result = {}
    if path.is_dir():
        for name, expected in BLOBS.items():
            item = local_path(path / "ytresearch" / name)
            need(item.is_relative_to(path), "SOURCE_ESCAPE")
            raw = bounded_read(item, 2 * 1024 * 1024)
            need(git_blob(raw) == expected, "FROZEN_SOURCE_BLOB_MISMATCH")
            result[name] = raw
    else:
        need(path.stat().st_size <= 64 * 1024 * 1024, "SOURCE_ZIP_TOO_LARGE")
        with zipfile.ZipFile(path) as z:
            prefix = "youtube-ai-research-" + FROZEN + "/ytresearch/"
            names = z.namelist()
            need(len(names) <= 5000 and len(set(names)) == len(names), "SOURCE_ZIP_INVALID")
            for name, expected in BLOBS.items():
                info = z.getinfo(prefix + name)
                need(0 < info.file_size <= 2 * 1024 * 1024, "SOURCE_BLOB_SIZE_INVALID")
                raw = z.read(info)
                need(git_blob(raw) == expected, "FROZEN_SOURCE_BLOB_MISMATCH")
                result[name] = raw
    return result


def readonly_report_source(raw):
    # Frozen b.report validates receipt/response but writes a derived report.
    # Remove precisely the persistence statement in this private in-memory
    # reader; all verification predicates and live fences remain unchanged.
    marker = b'    write_once(root, base / "reports" / (digest(raw)[:24] + ".json"), raw)\n'
    start = b"\ndef report(root, bid):\n"
    end = b"\ndef claim(root, base, job):\n"
    need(raw.count(start) == raw.count(end) == 1,
         "FROZEN_REPORT_FUNCTION_BOUNDARY_CHANGED")
    before, tail = raw.split(start, 1)
    need(end in tail, "FROZEN_REPORT_FUNCTION_BOUNDARY_CHANGED")
    body, after = tail.split(end, 1)
    need(body.count(marker) == 1, "FROZEN_REPORT_PERSISTENCE_SITE_CHANGED")
    return before + start + body.replace(marker, b"", 1) + end + after


class FrozenLoader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, files):
        self.files = files

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "ytresearch":
            return importlib.util.spec_from_loader(fullname, self, is_package=True)
        if fullname.startswith("ytresearch."):
            name = fullname.split(".", 1)[1] + ".py"
            need(name in self.files, "UNPINNED_PROJECT_IMPORT")
            return importlib.util.spec_from_loader(fullname, self, is_package=False)
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        name = "__init__.py" if module.__name__ == "ytresearch" else module.__name__.split(".", 1)[1] + ".py"
        raw = self.files[name]
        if name == "research_batch.py":
            raw = readonly_report_source(raw)
        exec(compile(raw, "<frozen-" + name + ">", "exec"), module.__dict__)


def load_frozen(path):
    need(not any(k == "ytresearch" or k.startswith("ytresearch.") for k in sys.modules),
         "PROJECT_MODULE_ALREADY_LOADED")
    files = source_bytes(path)
    sys.meta_path.insert(0, FrozenLoader(files))
    return len(files)


def read_report(path, key):
    raw = bounded_read(path)
    obj = strict_json(raw)
    need(isinstance(obj, dict), "REPORT_OBJECT_REQUIRED")
    if key == "static":
        need(digest(raw) == STATIC_REPORT_SHA, "STATIC_REPORT_RAW_HASH_MISMATCH")
    else:
        need(digest(canonical(obj)) == HISTORICAL[key], "HISTORICAL_REPORT_CONTENT_MISMATCH")
    return obj, digest(raw)


def process_count():
    # Read process names only, not command lines, credentials or session logs.
    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD),
                    ("th32ProcessID", w.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                    ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", w.LONG),
                    ("dwFlags", w.DWORD), ("szExeFile", w.WCHAR * 260)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    snap = k.CreateToolhelp32Snapshot
    snap.argtypes, snap.restype = [w.DWORD, w.DWORD], w.HANDLE
    first, nxt, close = k.Process32FirstW, k.Process32NextW, k.CloseHandle
    for fn in (first, nxt):
        fn.argtypes, fn.restype = [w.HANDLE, ctypes.POINTER(Entry)], w.BOOL
    close.argtypes, close.restype = [w.HANDLE], w.BOOL
    h = snap(2, 0)
    need(h not in (None, 0, ctypes.c_void_p(-1).value), "PROCESS_SNAPSHOT_UNAVAILABLE")
    try:
        item = Entry()
        item.dwSize = ctypes.sizeof(item)
        need(first(h, ctypes.byref(item)), "PROCESS_ENUMERATION_FAILED")
        count = 0
        scanned = 0
        while True:
            scanned += 1
            need(scanned <= 10000, "PROCESS_ENUMERATION_LIMIT")
            count += item.szExeFile.casefold() in {"agy.exe", "antigravity.exe"}
            if not nxt(h, ctypes.byref(item)):
                need(ctypes.get_last_error() == 18, "PROCESS_ENUMERATION_INCOMPLETE")
                return count
    finally:
        close(h)


def observe_idle(root, b):
    for name in ("live-controller.lock", "wp5-lock-review.lock"):
        need(not b.safe_path(root, Path("phase2-batches") / name).exists(),
             "CONTROLLER_OR_REVIEW_LOCK_PRESENT")
    need(process_count() == 0, "NAMED_AGY_PROCESS_PRESENT")


def snapshot(root, p, b, expected):
    observe_idle(root, b)
    policy, sha = p.load_policy(root)
    inv = p.inventory(root, policy, sha)
    summary = p.summary(policy, sha, inv)
    need(summary == expected, "LEDGER_DIFFERS_FROM_REVIEWED_BASELINE")
    chain = p.generation_chain(root)
    plans = {pid for pol, _, _ in chain for pid in pol["plans"]}
    history_sha = p.history_digest(root, inv["rows"], plans)
    observe_idle(root, b)
    return inv, history_sha, plans


def stopped_check(root, p, b, inv, r9, old):
    after = r9["after"]
    body = dict(after)
    seal = body.pop("audit_sha256")
    need(b.digest(b.json_bytes(body)) == seal, "STOPPED_REVIEW_AUDIT_SEAL_MISMATCH")
    rows = [row for row in inv["rows"] if row["plan_id"] == after["plan_id"]
            and row["batch_id"] == after["batch_id"] and row["index"] == 1]
    need(len(rows) == 1, "STOPPED_ROW_MISSING")
    row = rows[0]
    folder = row["base"] / row["job"]["id"]
    for name, entry in old["artifact_inventory"].items():
        # All names are anchored to the previously supplied canonical report.
        need(Path(name).name == name and "/" not in name and "\\" not in name,
             "STOPPED_ARTIFACT_NAME_INVALID")
        path = b.safe_path(root, folder / name)
        need(path.exists() == entry["exists"], "STOPPED_ARTIFACT_PRESENCE_CHANGED")
        if entry["exists"]:
            raw = b.read_bytes(path)
            need(len(raw) == entry["bytes"] and b.digest(raw) == entry["sha256"],
                 "STOPPED_ARTIFACT_HASH_CHANGED")
    for name in ("wp5-post-close-recovery.json", "wp4-recovery-attestation.json"):
        need(not b.safe_path(root, folder / name).exists(), "STOPPED_RECOVERY_ARTIFACT_PRESENT")
    reservation = b.read_bytes(b.safe_path(root, p.file_for(row, "reservations")))
    need(b.digest(reservation) == after["reservation_sha256"], "STOPPED_RESERVATION_CHANGED")
    need(p.optional(root, p.file_for(row, "settlements")) is None
         and p.optional(root, p.file_for(row, "reviews")) is not None, "STOPPED_TERMINAL_STATE_CHANGED")
    start = p.read_run_start(root, after["run_id"])
    end = p.optional(root, p.control_path(after["run_id"], "end.json"))
    progress = p.optional(root, p.control_path(after["run_id"], "progress/0001.json"))
    for key, val in (("run_start_sha256", start), ("run_end_sha256", end),
                     ("run_progress_sha256", progress)):
        need(b.digest(b.json_bytes(val)) == after[key], "STOPPED_RUN_CONTROL_CHANGED")
    need(end["status"] == "STOPPED_OR_FAILED" and end["reserved"] == 1
         and end["settled"] == 0, "STOPPED_RUN_END_INVALID")
    return True


def candidate_counts(root, inv, plans, workflow):
    candidates = []
    states = {(s["plan_id"], s["chunk_index"]): s["state"] for s in inv["states"]}
    for row in inv["rows"]:
        if (states.get((row["plan_id"], row["index"])) != "PENDING"
                or row["plan_id"] in plans or row["source_key"] in inv["sources"]
                or row["media_key"] in inv["media"] or row["index"] != 1):
            continue
        _, _, plan = workflow.load(root, row["plan_id"])
        if (plan["model"] == "gemini-4-carbon-high" and plan["effort"] == "high"
                and plan["profile"] == "efficiency" and plan["duration_ms"] == 300000
                and plan["max_calls"] == 1 and len(plan["chunks"]) == 1):
            candidates.append((plan["source_assets_sha256"], row["batch_id"],
                               row["batch_plan"]["media_sha256"]))
    pair = any(all(x != y for x, y in zip(a, b))
               for i, a in enumerate(candidates) for b in candidates[i+1:])
    return {"eligible_already_staged": len(candidates), "distinct_pair_exists": pair,
            "new_plans_created": 0, "selection_frozen": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("source", "runtime", "exe", "static-report", "acp-report",
                 "r9-report", "stopped-report"):
        parser.add_argument("--" + flag, required=True)
    parser.add_argument("--confirmed-inactive", action="store_true")
    args = parser.parse_args(argv)
    result = {"schema": "wp5_gate0_readonly_v1", "status": "BLOCKED",
              "frozen_head": FROZEN, "frozen_ci": 303, "checks": {},
              "approved_new_model_calls": 0, "approved_new_agy_connections": 0,
              "approved_new_acp_connections": 0, "model_requests": 0,
              "agy_processes_started": 0, "acp_connections_opened": 0,
              "new_approvals_created": 0, "new_reservations_created": 0,
              "production_ledger_modified": False, "replay_authorized": False,
              "provider_usage": "UNKNOWN", "actual_provider_requests": None,
              "live_execution_authorized": False, "actual_transport": "BLOCKED",
              "release_ready": False, "release": "HOLD",
              "vendor_trust_attested": False, "gate1_authorized": False}
    checks = result["checks"]
    stage = "ENVIRONMENT"
    try:
        need(os.name == "nt" and sys.version_info[:2] == (3, 12)
             and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
             "WINDOWS_PYTHON_312_ISOLATED_NO_SITE_NO_BYTECODE_REQUIRED")
        need(args.confirmed_inactive, "OPERATOR_INACTIVE_CONFIRMATION_REQUIRED")
        sys.addaudithook(audit_guard)
        stage = "EXPLICIT_PATHS"
        src = local_path(args.source, directory=None)
        root = local_path(args.runtime, directory=True)
        exe = local_path(args.exe)
        inputs = {k: local_path(getattr(args, k + "_report")) for k in
                  ("static", "acp", "r9", "stopped")}
        need(all(not x.is_relative_to(root) for x in [src, exe, *inputs.values()]),
             "EXTERNAL_INPUT_INSIDE_RUNTIME")
        stage = "FROZEN_SOURCE"
        checks["frozen_source"] = {"verified_blobs": load_frozen(src),
                                   "commit": FROZEN, "ci_303_external_record": "PASS"}
        from ytresearch import research_batch as b, production_controller as p
        from ytresearch import transcript_workflow as workflow
        from ytresearch import wp5_static_media as static
        from ytresearch import wp5_final_preflight as preflight
        root = b.safe_root(root)
        stage = "HISTORICAL_REPORTS"
        reports = {}
        for key, path in inputs.items():
            obj, sha = read_report(path, key)
            reports[key] = obj
            checks[key + "_report"] = {"sha256": sha,
                "comparison": "EXACT_RAW_BYTES" if key == "static" else "CANONICAL_CONTENT_MATCH"}
        stage = "EXECUTABLE"
        pe = static.inspect_local_executable(str(exe))
        need(pe == reports["static"]["static"] and pe["sha256"] == EXE_SHA,
             "EXECUTABLE_CHANGED_SINCE_STATIC_REPORT")
        checks["executable"] = {"sha256": pe["sha256"], "historical_match": True,
                                "vendor_trust": "UNKNOWN_NO_INDEPENDENT_TRUST_ANCHOR"}
        stage = "HISTORICAL_ACP"
        acp = reports["acp"]["checks"]["acp_selection"]
        selected = preflight.selection_evidence(acp, "gemini-4-carbon-high")
        checks["historical_acp"] = {"status": selected["status"],
              "capabilities": selected["prompt_capabilities"],
              "current_session_verified": False, "effective_model": "UNKNOWN",
              "native_mp4_delivery": "UNKNOWN"}
        stage = "LEDGER"
        expected = reports["r9"]["ledger_after"]
        need(expected["cumulative_consumed_or_reserved"] == 2 and expected["remaining_calls"] == 0
             and expected["blocked_attempts"] == 0 and expected["global_rate_paused"] is False,
             "HISTORICAL_BUDGET_UNEXPECTED")
        inv, history, plans = snapshot(root, p, b, expected)
        stage = "STOPPED_ATTEMPT"
        stopped_check(root, p, b, inv, reports["r9"], reports["stopped"])
        checks["stopped_attempt"] = {"status": "REVIEWED_FAILURE_PRESERVED", "replay": False}
        stage = "CANDIDATE_INVENTORY"
        checks["candidates"] = candidate_counts(root, inv, plans, workflow)
        stage = "LEDGER_RECHECK"
        final_inv, final_history, final_plans = snapshot(root, p, b, expected)
        need(history == final_history and plans == final_plans,
             "LEDGER_CHANGED_DURING_READ")
        need(checks["candidates"] == candidate_counts(root, final_inv, final_plans, workflow),
             "CANDIDATE_INVENTORY_CHANGED")
        stopped_check(root, p, b, final_inv, reports["r9"], reports["stopped"])
        observe_idle(root, b)
        checks["ledger"] = {"state": "TWO_MATCHING_READONLY_VALIDATIONS",
             "history_sha256": history, "generation_count": expected["generation_count"],
             "active_consumed_or_reserved": expected["consumed_or_reserved"],
             "cumulative_consumed_or_reserved": expected["cumulative_consumed_or_reserved"],
             "remaining_calls": 0, "unresolved": 0, "approval_closed": expected["approval_closed"],
             "atomic_snapshot_verified": False}
        checks["idle"] = {"named_processes_observed": 0, "controller_locks_observed": 0,
                          "operator_confirmed_inactive": True, "provider_inactivity_verified": False}
        # A matching hash does not prove vendor provenance. Keep gate blocked
        # until independent trust evidence and a verified transport are reviewed.
        result["status"] = "LOCAL_CHECKS_COMPLETE_VENDOR_TRUST_UNVERIFIED"
    except Exception as exc:
        result["failed_stage"] = stage
        # No raw exception message: paths, response text and IDs stay local.
        result["failure_code"] = str(exc) if isinstance(exc, Blocked) else type(exc).__name__
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return 0 if result["status"] == "LOCAL_CHECKS_COMPLETE_VENDOR_TRUST_UNVERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
