"""WP4 production contract tests with mocked TUI and synthetic local bytes only."""
import json
import os
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import ExitStack

from ytresearch import research_batch as b
from ytresearch import transcript_workflow as w
from ytresearch import production_controller as p
from ytresearch import transcript_controller as c
from ytresearch.batch_worker_contract import offline_external_call_guard

MODEL = b.LENGTH_MODEL
PAIRED = "batch-" + "a"*24
PILOT = "batch-" + "b"*24
REASON = "Synthetic test: prior window inactive and original records inspected."
RAW = b.json_bytes({"transcript": "synthetic test", "uncertainties": [], "status": "COMPLETE"})


def trace(raw=RAW):
    user = {"type": "USER_INPUT", "source": "USER_EXPLICIT", "status": "DONE",
            "content": b.PROMPT, "media": [{}]}
    model = {"type": "PLANNER_RESPONSE", "source": "MODEL", "status": "DONE",
             "content": raw.decode("utf-8")}
    return b"\n".join(json.dumps(x).encode("utf-8") for x in (user, model))


class ProductionControllerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.proof = patch.object(b, "validate_live_proofs", return_value={}).start()
        self.addCleanup(patch.stopall)

    def plan(self, name="A", n=2, cap=None):
        plan = w.make_plan(b.digest(name.encode()), n*300000, n*300000,
                           "efficiency", MODEL, cap or n)
        pid = w.plan_id(plan)
        base = w.base_for(pid)
        for window in plan["chunks"]:
            folder = w.chunk_folder(base, window)
            raw = b"synthetic production test clip " + name.encode() + b.json_bytes(window)
            sha = b.digest(raw)
            b.write_once(self.root, folder / "sample.mp4", raw)
            b.write_once(self.root, folder / "clip.json", b.json_bytes({
                "plan_id": pid, "window": window, "media_sha256": sha}))
            with patch.object(b, "check_media", return_value={"duration_seconds": 300.0, "bytes": len(raw)}):
                bid = b.prepare(self.root, folder / "sample.mp4", models=[MODEL],
                                trial=w.trial_for(pid, window["index"]))
            b.write_once(self.root, folder / "binding.json", b.json_bytes({
                "plan_id": pid, "window": window, "batch_id": bid, "media_sha256": sha}))
        b.write_once(self.root, base / "plan.json", b.json_bytes(plan))
        return pid

    def configure(self, plans, cap=3, allow_full_primary=False):
        return p.configure(self.root, plans, cap, {MODEL: cap}, PAIRED, PILOT,
                           allow_full_primary=allow_full_primary)["policy_sha256"]

    def row(self, pid, index=1):
        policy, sha = p.load_policy(self.root)
        return next(r for r in p.rows_for(self.root, policy)
                    if r["plan_id"] == pid and r["index"] == index)

    def stage(self, root, base, job, plan, pg, clipboard, **kwargs):
        # No GUI: exercise the same persisted authorization gate before the
        # synthetic transport returns a window handle.
        b.require_wp4_dispatch(root, base, plan, job, kwargs["wp4_permit"])
        return 1, "synthetic"

    def execute(self, pid, sha, count=1, *, close="CLOSED", fail=None, authorized=True, pause_after=None, response_pair=None, emergency_after=None):
        with ExitStack() as stack:
            stack.enter_context(offline_external_call_guard())
            # Synthetic transport only; the real model gate remains closed.
            stack.enter_context(patch.object(b, "require_live_model_verification"))
            stack.enter_context(patch.object(b, "is_windows", return_value=True))
            stack.enter_context(patch.object(b, "context_cli_preflight", return_value=("fixture", {})))
            stack.enter_context(patch.object(b, "gui_context", return_value=(object(), object())))
            stack.enter_context(patch.object(b, "persist_session_baseline", return_value=(Path("fixture"), set()),
                                             side_effect=fail if fail == OSError else None))
            stages = 0
            def stage(*args, **kwargs):
                nonlocal stages
                result = self.stage(*args, **kwargs)
                stages += 1
                if stages in (pause_after, emergency_after):
                    active = [x for x in (self.root / p.RUN_CONTROL).iterdir()
                              if not (x / "end.json").exists()]
                    self.assertEqual(len(active), 1)
                    if stages == emergency_after:
                        response = p.emergency_request(self.root, active[0].name)
                        self.assertEqual(response["status"], "EMERGENCY_REQUEST_RECORDED_NOT_ACKNOWLEDGED")
                    else:
                        response = p.pause_request(self.root, active[0].name)
                        self.assertEqual(response["status"], "PAUSE_REQUEST_RECORDED_NOT_ACKNOWLEDGED")
                return result
            staged = stack.enter_context(patch.object(b, "stage_window", side_effect=stage))
            stack.enter_context(patch.object(b, "wait_live_pair", return_value=response_pair if response_pair is not None else (trace(), RAW, trace()),
                                             side_effect=b.BatchError("LIVE_CAPTURE_TIMEOUT_NO_RETRY")
                                             if fail == "timeout" else None))
            stack.enter_context(patch.object(b, "close_pilot_window", return_value=close))
            result = p.run(self.root, pid, sha, count, authorized=authorized)
            return result, staged.call_count

    def test_live_model_quarantine_precedes_reservation_and_gui(self):
        pid = self.plan()
        sha = self.configure([pid])
        before = p.inspect(self.root)
        with offline_external_call_guard(), patch.object(b, "is_windows", return_value=True), \
                patch.object(b, "gui_context") as gui, patch.object(b, "live_job") as job:
            with self.assertRaisesRegex(b.BatchError, "WP5_LIVE_MODEL_KNOWN_FALLBACK_RISK"):
                p.run(self.root, pid, sha, 1, authorized=True)
            gui.assert_not_called()
            job.assert_not_called()
        self.assertEqual(before, p.inspect(self.root))
        self.assertFalse((self.root / p.RUN_CONTROL).exists())

    def test_full_controller_shared_cap_and_existing_capture_reuse(self):
        a, z = self.plan(), self.plan("B")
        sha = self.configure([a, z], cap=3)
        r, count = self.execute(a, sha)
        self.assertEqual(count, 1)
        self.assertEqual(r["new_reserved_attempts"], 1)
        self.assertIsNone(r["model_requests"])
        self.assertEqual(self.execute(z, sha)[1], 1)
        self.assertEqual(self.execute(a, sha)[1], 1)
        self.assertEqual(p.inspect(self.root)["remaining_calls"], 0)
        with self.assertRaisesRegex(b.BatchError, "BUDGET_INSUFFICIENT"):
            self.execute(z, sha)
        self.assertTrue(w.status(self.root, a)["all_chunks_complete_self_report"])
        self.assertEqual(self.execute(a, sha)[1], 0)

    def test_explicit_authorization_sha_and_legacy_bypass(self):
        a = self.plan()
        sha = self.configure([a])
        row = self.row(a)
        with patch.object(b, "gui_context", side_effect=AssertionError("GUI forbidden")):
            with self.assertRaisesRegex(b.BatchError, "EXPLICIT_AUTHORIZATION"):
                p.run(self.root, a, sha, 1)
            with self.assertRaisesRegex(b.BatchError, "POLICY_SHA_REQUIRED"):
                p.run(self.root, a, None, 1, authorized=True)
            with self.assertRaisesRegex(b.BatchError, "POLICY_CHANGED"):
                p.run(self.root, a, "0"*64, 1, authorized=True)
            with self.assertRaisesRegex(b.BatchError, "MANAGED_DISPATCH_REQUIRED"):
                b.stage_only(self.root, row["batch_id"])
            with self.assertRaisesRegex(b.BatchError, "MANAGED_DISPATCH_REQUIRED"):
                b.live_job(self.root, row["base"], row["batch_plan"], row["job"], None, None)
            with self.assertRaisesRegex(b.BatchError, "LEGACY_DISPATCH_FORBIDDEN"):
                b.require_wp4_dispatch(self.root, Path("legacy"), {"trial": "legacy"})
        self.assertEqual(p.inspect(self.root)["consumed_or_reserved"], 0)

    def test_unclosed_window_preserves_traces_and_recovers_without_call(self):
        a = self.plan()
        sha = self.configure([a])
        with self.assertRaisesRegex(b.BatchError, "WINDOW_CLOSE_CONFIRMATION"):
            self.execute(a, sha, close="UNKNOWN")
        row = self.row(a)
        folder = self.root / row["base"] / "j01"
        self.assertTrue((folder / "live-session.snapshot").exists())
        self.assertFalse((folder / "receipt.json").exists())
        self.assertEqual(p.inspect(self.root)["blocked_attempts"], 1)
        with self.assertRaisesRegex(b.BatchError, "RECOVERY_REQUIRED"):
            self.execute(a, sha)
        with patch.object(b, "live_job", side_effect=AssertionError("no live call")):
            report = p.recover(self.root, a, 1, actor="test", reason=REASON, operator_closed=True)
        self.assertEqual(report["blocked_attempts"], 0)
        self.assertEqual(report["consumed_or_reserved"], 1)
        self.assertEqual(w.status(self.root, a)["chunks"][0]["state"], "CAPTURED_COMPLETE_SELF_REPORT")
        self.assertEqual(self.execute(a, sha)[1], 1)

    def test_reservation_without_claim_consumes_slot(self):
        a = self.plan()
        sha = self.configure([a])
        with self.assertRaises(OSError):
            self.execute(a, sha, fail=OSError)
        row = self.row(a)
        self.assertFalse((self.root / row["base"] / "j01/claim.json").exists())
        self.assertEqual(p.inspect(self.root)["consumed_or_reserved"], 1)
        p.review(self.root, a, 1, actor="test", reason=REASON, confirmed_inactive=True)
        status = w.status(self.root, a)
        self.assertEqual(status["chunks"][0]["state"], "REVIEWED_FAILURE_NO_RETRY")
        self.assertEqual(status["reserved_primary_calls"], 1)
        with self.assertRaisesRegex(b.BatchError, "USE_PRODUCTION_CONTROLLER"):
            w.schedule(self.root, a, 1)
        self.assertEqual(self.execute(a, sha)[1], 1)
        self.assertEqual(p.inspect(self.root)["consumed_or_reserved"], 2)

    def test_timeout_manual_rate_pause_and_resume_no_refund(self):
        a, z = self.plan(), self.plan("B")
        sha = self.configure([a, z])
        with self.assertRaisesRegex(b.BatchError, "TIMEOUT"):
            self.execute(a, sha, fail="timeout")
        with self.assertRaisesRegex(b.BatchError, "RECOVERY_REQUIRED"):
            self.execute(z, sha)
        with patch.object(p.time, "time", return_value=100):
            p.review(self.root, a, 1, actor="test", reason=REASON,
                     confirmed_inactive=True, rate_after=60)
        self.assertTrue(p.inspect(self.root)["global_rate_paused"])
        with patch.object(p.time, "time", return_value=159):
            with self.assertRaisesRegex(b.BatchError, "RATE_COOLDOWN"):
                p.resume_rate(self.root, actor="test", reason=REASON)
        with patch.object(p.time, "time", return_value=160):
            self.assertFalse(p.resume_rate(self.root, actor="test", reason=REASON)["global_rate_paused"])
        self.assertEqual(p.inspect(self.root)["consumed_or_reserved"], 1)
        self.assertEqual(self.execute(z, sha)[1], 1)

    def test_cross_plan_duplicate_and_untracked_claim(self):
        a, z = self.plan(cap=2), self.plan(cap=3)
        sha = self.configure([a, z], cap=4)
        self.execute(a, sha)
        with self.assertRaisesRegex(b.BatchError, "DUPLICATE_INPUT"):
            self.execute(z, sha)
        row = self.row(z)
        b.claim(self.root, row["base"], row["job"])
        with self.assertRaisesRegex(b.BatchError, "UNTRACKED_CLAIM"):
            p.inspect(self.root)

    def test_policy_and_settlement_tamper_fail_closed(self):
        a = self.plan()
        sha = self.configure([a])
        self.execute(a, sha)
        with self.assertRaisesRegex(b.BatchError, "POLICY_CHANGED"):
            self.configure([a], cap=4)
        row = self.row(a)
        path = self.root / p.file_for(row, "settlements")
        path.write_bytes(b.json_bytes({"reservation_sha256": "0"*64, "response_sha256": "0"*64}))
        with self.assertRaisesRegex(b.BatchError, "SETTLEMENT_INVALID"):
            p.inspect(self.root)

    def test_orphan_response_before_claim_blocks_dispatch(self):
        a = self.plan()
        sha = self.configure([a])
        row = self.row(a)
        b.write_once(self.root, row["base"] / "j01/response.txt", RAW)
        with self.assertRaisesRegex(b.BatchError, "ORPHAN_CAPTURE_WITHOUT_CLAIM"):
            self.execute(a, sha)
        self.assertFalse((self.root / p.file_for(row, "reservations")).exists())

    def test_production_pair_must_agree_on_user_media_envelope(self):
        a = self.plan()
        sha = self.configure([a])
        raw = trace()
        lines = raw.splitlines()
        changed = json.loads(lines[0])
        changed["media"] = [{"id": "other-synthetic-media"}]
        alias = json.dumps(changed).encode() + b"\n" + lines[1]
        self.assertFalse(p.matching_user_envelopes(raw, alias))
        # Both responses are independently valid and have the same output.
        self.assertEqual(b.session_log_candidate(alias, live=True), RAW)
        self.execute(a, sha)
        row = self.row(a)
        folder = self.root / row["base"] / "j01"
        (folder / "live-session-alias.snapshot").write_bytes(alias)
        evidence = b.parse_json((folder / "live-pilot.json").read_bytes())
        evidence["alias_sha256"] = b.digest(alias)
        (folder / "live-pilot.json").write_bytes(b.json_bytes(evidence))
        with self.assertRaisesRegex(b.BatchError, "PRODUCTION_INPUT_EVIDENCE_MISMATCH"):
            p.inspect(self.root)

    def test_generation_preview_preserves_exhausted_policy(self):
        from ytresearch import wp5_authorization as g
        a, z = self.plan(n=1), self.plan("B", n=2)
        sha = self.configure([a], cap=1)
        self.execute(a, sha)
        before = (self.root / p.BASE / "policy.json").read_bytes()
        seal = (self.root / p.BASE / "policy-seal.json").read_bytes()
        result = g.preview(self.root, [z], 2, {MODEL: 2}, mode="AUTO")
        self.assertEqual(result, g.preview(self.root, [z], 2, {MODEL: 2}, mode="AUTO"))
        self.assertEqual(result["proposal"]["previous_policy_sha256"], sha)
        self.assertEqual(result["proposal"]["previous_consumed_or_reserved"], 1)
        self.assertEqual(result["proposal"]["planned_new_calls"], 2)
        self.assertFalse(result["proposal"]["live_execution_authorized"])
        self.assertFalse(result["reservation_created"])
        self.assertEqual((self.root / p.BASE / "policy.json").read_bytes(), before)
        self.assertEqual((self.root / p.BASE / "policy-seal.json").read_bytes(), seal)
        self.assertEqual(p.inspect(self.root)["remaining_calls"], 0)
        with self.assertRaisesRegex(b.BatchError, "GENERATION_CAP_INSUFFICIENT"):
            g.preview(self.root, [z], 1, {MODEL: 1})

    def test_generation_preview_blocks_pending_unknown_and_duplicate(self):
        from ytresearch import wp5_authorization as g
        a, z = self.plan(n=1), self.plan("B", n=1)
        sha = self.configure([a], cap=1)
        with self.assertRaisesRegex(b.BatchError, "PREVIOUS_GENERATION_PENDING"):
            g.preview(self.root, [z], 1, {MODEL: 1})
        with self.assertRaises(OSError):
            self.execute(a, sha, fail=OSError)
        with self.assertRaisesRegex(b.BatchError, "PREVIOUS_GENERATION_BLOCKED"):
            g.preview(self.root, [z], 1, {MODEL: 1})
        p.review(self.root, a, 1, actor="test", reason=REASON, confirmed_inactive=True)
        duplicate = self.plan(n=1, cap=2)
        with self.assertRaisesRegex(b.BatchError, "GENERATION_DUPLICATE_INPUT"):
            g.preview(self.root, [duplicate], 1, {MODEL: 1})
        result = g.preview(self.root, [z], 1, {MODEL: 1})
        self.assertEqual(result["proposal"]["previous_consumed_or_reserved"], 1)

    def test_committed_generations_preserve_prior_authorizations_and_counts(self):
        from ytresearch import wp5_authorization as g
        a, z, q = self.plan(n=1), self.plan("B", n=2), self.plan("C", n=1)
        first = self.configure([a], cap=1)
        self.execute(a, first)
        legacy = (self.root / p.BASE / "policy.json").read_bytes()
        seal = (self.root / p.BASE / "policy-seal.json").read_bytes()
        second_preview = g.preview(self.root, [z], 2, {MODEL: 2})
        digest = second_preview["proposal_sha256"]
        with self.assertRaisesRegex(b.BatchError, "EXPLICIT_APPROVAL_REQUIRED"):
            g.commit(self.root, [z], 2, {MODEL: 2}, digest, actor="test", reason=REASON)
        with self.assertRaisesRegex(b.BatchError, "AUTOMATION_CAPABILITY_UNVERIFIED"):
            g.commit(self.root, [z], 2, {MODEL: 2}, digest, actor="test",
                     reason=REASON, confirmed=True, mode="AUTO")
        with self.assertRaisesRegex(b.BatchError, "PROPOSAL_CHANGED"):
            g.commit(self.root, [z], 2, {MODEL: 2}, "0"*64, actor="test",
                     reason=REASON, confirmed=True)
        r = g.commit(self.root, [z], 2, {MODEL: 2}, digest, actor="test",
                     reason=REASON, confirmed=True)
        second = r["policy"]["policy_sha256"]
        self.assertEqual(r["policy"]["generation_count"], 2)
        self.assertEqual(r["policy"]["cumulative_consumed_or_reserved"], 1)
        self.assertEqual(r["policy"]["remaining_calls"], 2)
        self.assertEqual(r["model_requests"], 0)
        self.assertFalse(r["live_execution_authorized"])
        with self.assertRaisesRegex(b.BatchError, "POLICY_CHANGED"):
            self.execute(a, first)
        self.execute(z, second, 2)
        self.assertEqual(p.inspect(self.root)["cumulative_consumed_or_reserved"], 3)
        third_preview = g.preview(self.root, [q], 1, {MODEL: 1})
        self.assertEqual(third_preview["proposal"]["previous_consumed_or_reserved"], 3)
        r = g.commit(self.root, [q], 1, {MODEL: 1}, third_preview["proposal_sha256"],
                     actor="test", reason=REASON, confirmed=True)
        self.execute(q, r["policy"]["policy_sha256"])
        summary = p.inspect(self.root)
        self.assertEqual(summary["generation_count"], 3)
        self.assertEqual(summary["cumulative_consumed_or_reserved"], 4)
        self.assertEqual(summary["remaining_calls"], 0)
        self.assertEqual((self.root / p.BASE / "policy.json").read_bytes(), legacy)
        self.assertEqual((self.root / p.BASE / "policy-seal.json").read_bytes(), seal)
        self.assertTrue(w.status(self.root, a)["all_chunks_complete_self_report"])
        with self.assertRaisesRegex(b.BatchError, "PREVIOUS_PLAN_REUSE"):
            g.preview(self.root, [a], 1, {MODEL: 1})
        # Removing the newest generation after dispatch must not allow replay.
        (self.root / p.GENERATION_DIR / "000002.json").unlink()
        with self.assertRaisesRegex(b.BatchError, "GENERATION_SEAL_SET_MISMATCH"):
            p.inspect(self.root)
        # Even coordinated suffix deletion cannot hide the remaining claims.
        (self.root / p.GENERATION_SEALS / "000002.json").unlink()
        with self.assertRaisesRegex(b.BatchError, "RESERVATION_IDENTITY_MISMATCH"):
            p.inspect(self.root)

    def test_generation_checks_prior_history_and_interrupted_generation(self):
        from ytresearch import wp5_authorization as g
        a, z, q = self.plan(n=1), self.plan("B", n=1), self.plan("C", n=1)
        first = self.configure([a], cap=1)
        with self.assertRaises(OSError):
            self.execute(a, first, fail=OSError)
        p.review(self.root, a, 1, actor="test", reason=REASON, confirmed_inactive=True)
        old_row = self.row(a)
        preview = g.preview(self.root, [z], 1, {MODEL: 1})
        second = g.commit(self.root, [z], 1, {MODEL: 1}, preview["proposal_sha256"],
                          actor="test", reason=REASON, confirmed=True)["policy"]["policy_sha256"]
        with self.assertRaises(OSError):
            self.execute(z, second, fail=OSError)
        with self.assertRaisesRegex(b.BatchError, "PREVIOUS_GENERATION_BLOCKED"):
            g.preview(self.root, [q], 1, {MODEL: 1})
        path = self.root / p.file_for(old_row, "reviews")
        review = b.parse_json(path.read_bytes())
        review["review_sha256"] = "0"*64
        path.write_bytes(b.json_bytes(review))
        with self.assertRaisesRegex(b.BatchError, "GENERATION_HISTORY_CHANGED"):
            p.inspect(self.root)

    def test_production_pause_preserves_current_settlement_and_resumes_pending(self):
        a = self.plan(n=3)
        sha = self.configure([a], cap=3)
        r, calls = self.execute(a, sha, count=3, pause_after=1)
        self.assertEqual(calls, 1)
        self.assertEqual(r["status"], "PAUSED_AT_SETTLEMENT_BOUNDARY")
        self.assertEqual(r["consumed_or_reserved"], 1)
        self.assertEqual(r["remaining_calls"], 2)
        self.assertEqual(r["blocked_attempts"], 0)
        self.assertEqual(r["new_reserved_attempts"], 1)
        with self.assertRaisesRegex(b.BatchError, "RUN_LOCK_CHANGED"):
            p.pause_request(self.root, r["run_id"])
        resumed, calls = self.execute(a, sha, count=3)
        self.assertEqual(calls, 2)
        self.assertEqual(resumed["remaining_calls"], 0)
        self.assertEqual(resumed["status"], "CAPTURED_REQUESTED_SCOPE")
        self.assertNotEqual(resumed["run_id"], r["run_id"])
        self.assertTrue(w.status(self.root, a)["all_chunks_complete_self_report"])

    def test_lock_owner_change_is_not_removed(self):
        lock = self.root / "phase2-batches/live-controller.lock"
        with self.assertRaisesRegex(b.BatchError, "LOCK_OWNERSHIP_LOST"):
            with c.controller_lock(self.root):
                lock.write_bytes(b"changed owner")
        self.assertEqual(lock.read_bytes(), b"changed owner")

    def test_manual_submit_intent_is_exclusive_and_settlement_pinned(self):
        a = self.plan(n=1)
        sha = self.configure([a], cap=1)
        self.execute(a, sha)
        row = self.row(a)
        intent = self.root / p.manual_intent_path(row)
        raw = intent.read_bytes()
        record = b.parse_json(raw)
        self.assertFalse(record["automatic_submission"])
        self.assertFalse(record["provider_submission_verified"])
        self.assertTrue(record["operator_verification_required"])
        settled = b.parse_json((self.root / p.file_for(row, "settlements")).read_bytes())
        self.assertEqual(settled["manual_submission_intent_sha256"], b.digest(raw))
        self.assertEqual(settled["live_evidence_sha256"],
                         b.sha(self.root / row["base"] / "j01/live-pilot.json"))
        intent.unlink()
        with self.assertRaisesRegex(b.BatchError, "MANUAL_INTENT_MISSING"):
            p.inspect(self.root)
        intent.write_bytes(raw)
        self.assertEqual(p.inspect(self.root)["remaining_calls"], 0)

    def test_manual_intent_exists_before_response_wait(self):
        a = self.plan(n=1)
        sha = self.configure([a], cap=1)
        with self.assertRaisesRegex(b.BatchError, "TIMEOUT"):
            self.execute(a, sha, fail="timeout")
        row = self.row(a)
        intent = self.root / p.manual_intent_path(row)
        self.assertTrue(intent.exists())
        self.assertFalse((self.root / row["base"] / "j01/receipt.json").exists())
        self.assertEqual(p.inspect(self.root)["blocked_attempts"], 1)
        with self.assertRaisesRegex(b.BatchError, "RECOVERY_REQUIRED"):
            self.execute(a, sha)
        self.assertEqual(p.inspect(self.root)["consumed_or_reserved"], 1)

    def test_local_acceptance_reuses_archive_without_live_dispatch(self):
        from ytresearch import wp5_cli as cli
        a = self.plan(n=1)
        sha = self.configure([a], cap=1)
        self.execute(a, sha)
        with patch.object(b, "live_job", side_effect=AssertionError("live call forbidden")), \
                offline_external_call_guard():
            result = cli.acceptance(self.root, a, 2)
        self.assertEqual(result["status"], "LOCAL_ARCHIVE_AND_REHEARSAL_PASS")
        self.assertEqual(result["history"]["cumulative_consumed_or_reserved"], 1)
        self.assertEqual(result["rehearsal"]["settled_chunks"], 2)
        self.assertEqual(result["model_requests"], 0)
        self.assertFalse(result["auto_capability_verified"])
        self.assertFalse(result["live_execution_authorized"])

    def test_full_primary_close_failure_recovers_preserved_stability_proof(self):
        a = self.plan(n=1)
        sha = self.configure([a], cap=1, allow_full_primary=True)
        raw = b.json_bytes({"transcript": "synthetic " * 100, "uncertainties": [], "status": "COMPLETE"})
        body = raw.decode("utf-8")
        # Preserve a substantial common prefix but truncate a string before
        # an invalid JSON suffix. The degraded alias is never repaired.
        malformed = body[:200] + '"BROKEN}'
        full, alias = trace(raw), trace(malformed.encode())
        self.assertEqual(b.full_primary_candidate(full, alias), raw)
        with self.assertRaisesRegex(b.BatchError, "WINDOW_CLOSE_CONFIRMATION"):
            self.execute(a, sha, close="UNKNOWN", response_pair=(full, raw, alias))
        row = self.row(a)
        folder = self.root / row["base"] / "j01"
        self.assertFalse((folder / "live-pilot.json").exists())
        proof = b.parse_json((folder / "wp5-trace-pair-evidence.json").read_bytes())
        self.assertEqual(proof["capture_source"], b.FULL_PRIMARY_SOURCE)
        self.assertEqual(proof["completion_evidence"], "FULL_PRIMARY_MALFORMED_ALIAS_STABLE_30S")
        with patch.object(b, "live_job", side_effect=AssertionError("no live call")):
            result = p.recover(self.root, a, 1, actor="test", reason=REASON, operator_closed=True)
        self.assertEqual(result["remaining_calls"], 0)
        self.assertEqual(result["blocked_attempts"], 0)
        self.assertEqual(w.status(self.root, a)["chunks"][0]["capture_source"], b.FULL_PRIMARY_SOURCE)

    def test_trace_pair_proof_tamper_blocks_settled_archive(self):
        a = self.plan(n=1)
        sha = self.configure([a], cap=1)
        self.execute(a, sha)
        row = self.row(a)
        folder = self.root / row["base"] / "j01"
        proof = folder / "wp5-trace-pair-evidence.json"
        original = proof.read_bytes()
        record = b.parse_json(original)
        record["response_sha256"] = "0"*64
        proof.write_bytes(b.json_bytes(record))
        with self.assertRaisesRegex(b.BatchError, "SAVED_TRACE_PAIR_PROOF_INVALID"):
            p.inspect(self.root)
        proof.write_bytes(original)
        proof.unlink()
        with self.assertRaisesRegex(b.BatchError, "TRACE_PAIR_PROOF_MISSING"):
            p.inspect(self.root)

    def test_emergency_checkpoint_preserves_reservation_and_blocks_followup(self):
        a = self.plan(n=3)
        sha = self.configure([a], cap=3)
        with self.assertRaisesRegex(b.BatchError, "EMERGENCY_STOP_NO_REPLAY"):
            self.execute(a, sha, count=3, emergency_after=1)
        row = self.row(a)
        self.assertTrue((self.root / row["base"] / "j01/claim.json").exists())
        self.assertFalse((self.root / p.manual_intent_path(row)).exists())
        result = p.inspect(self.root)
        self.assertEqual(result["consumed_or_reserved"], 1)
        self.assertEqual(result["blocked_attempts"], 1)
        self.assertEqual(result["remaining_calls"], 2)
        with self.assertRaisesRegex(b.BatchError, "RECOVERY_REQUIRED"):
            self.execute(a, sha, count=3)
        p.review(self.root, a, 1, actor="test", reason=REASON, confirmed_inactive=True)
        self.assertEqual(self.execute(a, sha, count=3)[1], 2)
        self.assertEqual(p.inspect(self.root)["remaining_calls"], 0)

    def test_stale_lock_release_requires_exact_owner_and_explicit_attestations(self):
        from ytresearch import wp5_lock_recovery as locks
        a = self.plan(n=1)
        self.configure([a], cap=1)
        path = self.root / locks.LOCK
        raw = b.json_bytes({"schema": "wp5_controller_lock_v1",
                            "pid": 1234, "token": "a"*32})
        path.write_bytes(raw)
        sha = b.digest(raw)
        kwargs = {"actor": "test", "reason": REASON, "local_owner_confirmed": True,
                  "sessions_inactive_confirmed": True}
        with patch.object(locks, "process_state", return_value="RUNNING"):
            self.assertFalse(locks.inspect(self.root)["release_eligible"])
            with self.assertRaisesRegex(b.BatchError, "OWNER_NOT_PROVEN_INACTIVE"):
                locks.release(self.root, sha, **kwargs)
        with patch.object(locks, "process_state", return_value="UNKNOWN"):
            with self.assertRaisesRegex(b.BatchError, "OWNER_NOT_PROVEN_INACTIVE"):
                locks.release(self.root, sha, **kwargs)
        with patch.object(locks, "process_state", return_value="NOT_RUNNING"):
            self.assertTrue(locks.inspect(self.root)["release_eligible"])
            with self.assertRaisesRegex(b.BatchError, "OPERATOR_ATTESTATION_REQUIRED"):
                locks.release(self.root, sha, **{**kwargs, "sessions_inactive_confirmed": False})
            with self.assertRaisesRegex(b.BatchError, "LOCK_CHANGED"):
                locks.release(self.root, "0"*64, **kwargs)
            with offline_external_call_guard():
                result = locks.release(self.root, sha, **kwargs)
        self.assertFalse(path.exists())
        self.assertFalse((self.root / locks.GUARD).exists())
        self.assertEqual((self.root / locks.ARCHIVE / sha / "original-lock.json").read_bytes(), raw)
        self.assertFalse(result["reservations_changed"])
        self.assertEqual(p.inspect(self.root)["consumed_or_reserved"], 0)

    def test_stale_lock_review_guard_blocks_controller(self):
        from ytresearch import wp5_lock_recovery as locks
        a = self.plan(n=1)
        self.configure([a], cap=1)
        guard = self.root / locks.GUARD
        guard.write_bytes(b"existing review")
        with self.assertRaisesRegex(b.BatchError, "LOCK_REVIEW_ACTIVE"):
            p.inspect(self.root)
        self.assertEqual(guard.read_bytes(), b"existing review")
        self.assertFalse((self.root / locks.LOCK).exists())

    def test_timeout_original_session_recovery_requires_attested_matching_pair(self):
        a = self.plan(n=1)
        sha = self.configure([a], cap=1)
        with self.assertRaisesRegex(b.BatchError, "TIMEOUT"):
            self.execute(a, sha, fail="timeout")
        row = self.row(a)
        folder = self.root / row["base"] / "j01"
        baseline = b.json_bytes({"schema": "wp1_session_baseline_v1", "directory_names": ["old-fixture"]})
        b.write_once(self.root, row["base"] / "j01/session-baseline.json", baseline)
        brain = self.root / "fixture-brain"
        session = brain / "new-fixture"
        kw = {"actor": "test", "reason": REASON, "operator_closed": True}
        with self.assertRaisesRegex(b.BatchError, "SAME_SESSION_ATTESTATION_REQUIRED"):
            p.recover(self.root, a, 1, **kw)
        with patch.object(b, "brain_root", return_value=brain), \
                patch.object(b, "session_from_baseline", return_value=session), \
                patch.object(b, "read_agreeing_pair", return_value=(None, {})), \
                patch.object(b, "live_job", side_effect=AssertionError("no live call")):
            with self.assertRaisesRegex(b.BatchError, "SESSION_PAIR_NOT_AGREEING"):
                p.recover(self.root, a, 1, same_session_confirmed=True, **kw)
        self.assertFalse((folder / "live-session.snapshot").exists())
        with patch.object(b, "brain_root", return_value=brain), \
                patch.object(b, "session_from_baseline", return_value=session), \
                patch.object(b, "read_agreeing_pair", return_value=((trace(), RAW, trace()), {})), \
                patch.object(b, "live_job", side_effect=AssertionError("no live call")):
            result = p.recover(self.root, a, 1, same_session_confirmed=True, **kw)
        self.assertEqual(result["blocked_attempts"], 0)
        self.assertEqual(result["remaining_calls"], 0)
        self.assertEqual(w.status(self.root, a)["chunks"][0]["capture_source"], "SESSION_TRACE_RECOVERY")
        self.assertTrue((folder / "wp5-post-close-recovery.json").exists())
        (folder / "wp5-post-close-recovery.json").unlink()
        with self.assertRaisesRegex(b.BatchError, "SETTLEMENT_INVALID"):
            p.inspect(self.root)

    def test_twelve_chunk_production_rehearsal_pause_resume_and_no_repeat(self):
        a = self.plan(n=12)
        sha = self.configure([a], cap=12)
        first, calls = self.execute(a, sha, count=12, pause_after=6)
        from ytresearch import wp6_workspace as workspace
        progress = workspace.progress(self.root, first["run_id"])
        self.assertEqual(progress["observed_reserved_boundaries"], 6)
        self.assertEqual(progress["observed_settled_boundaries"], 6)
        self.assertEqual(progress["progress_records"], 12)
        self.assertEqual(calls, 6)
        self.assertEqual(first["status"], "PAUSED_AT_SETTLEMENT_BOUNDARY")
        self.assertEqual(first["remaining_calls"], 6)
        self.assertEqual(first["blocked_attempts"], 0)
        second, calls = self.execute(a, sha, count=12)
        self.assertEqual(calls, 6)
        self.assertEqual(second["remaining_calls"], 0)
        self.assertEqual(second["cumulative_consumed_or_reserved"], 12)
        self.assertEqual(self.execute(a, sha, count=12)[1], 0)
        status = w.status(self.root, a)
        self.assertEqual(status["captured_span_ms"], 3600000)
        self.assertTrue(status["all_chunks_complete_self_report"])
        self.assertEqual(status["missing_or_noncomplete_span_ms"], 0)
        result = w.export(self.root, a)
        self.assertTrue(result["review_required"])
        self.assertEqual(result["model_requests"], 0)

    def test_closed_scope_retires_unstarted_budget_and_allows_new_generation(self):
        from ytresearch import wp5_authorization as g
        first, second = self.plan(n=3), self.plan("B", n=1)
        sha = self.configure([first], cap=3)
        self.execute(first, sha)
        with self.assertRaisesRegex(b.BatchError, "CLOSURE_CONFIRMATION_REQUIRED"):
            p.close_approval(self.root, sha, actor="test", reason=REASON)
        closed = p.close_approval(self.root, sha, actor="test", reason=REASON, confirmed=True)
        self.assertEqual(closed["consumed_or_reserved"], 1)
        self.assertEqual(closed["remaining_calls"], 0)
        self.assertEqual(closed["revoked_unused_calls"], 2)
        self.assertTrue(closed["approval_closed"])
        with self.assertRaisesRegex(b.BatchError, "APPROVAL_CLOSED"):
            self.execute(first, sha)
        status = w.status(self.root, first)
        self.assertEqual(status["chunks"][1]["state"], "CLOSED_UNSTARTED")
        self.assertEqual(status["missing_or_noncomplete_span_ms"], 600000)
        proposal = g.preview(self.root, [second], 1, {MODEL: 1})
        next_sha = g.commit(self.root, [second], 1, {MODEL: 1}, proposal["proposal_sha256"],
                            actor="test", reason=REASON, confirmed=True)["policy"]["policy_sha256"]
        self.execute(second, next_sha)
        self.assertEqual(p.inspect(self.root)["cumulative_consumed_or_reserved"], 2)
        (self.root / p.CLOSURE_SEALS / (sha + ".json")).unlink()
        with self.assertRaisesRegex(b.BatchError, "CLOSURE_SEAL_MISMATCH"):
            p.inspect(self.root)

    def test_closure_refuses_unresolved_attempt(self):
        pid = self.plan(n=2)
        sha = self.configure([pid], cap=2)
        with self.assertRaisesRegex(b.BatchError, "TIMEOUT"):
            self.execute(pid, sha, fail="timeout")
        with self.assertRaisesRegex(b.BatchError, "CLOSURE_UNRESOLVED_ATTEMPT"):
            p.close_approval(self.root, sha, actor="test", reason=REASON, confirmed=True)

    def test_exact_capture_reuse_excludes_calls_and_pins_provenance(self):
        from ytresearch import wp5_authorization as g
        first = self.plan(n=1)
        sha = self.configure([first], cap=1)
        self.execute(first, sha)
        # Distinct plan with the same first source window/media; only chunk 2 is new.
        target = self.plan(n=2)
        link = p.reuse_completed(self.root, target)
        self.assertEqual(link["reused_chunks"], 1)
        self.assertEqual(link["remaining_unstarted_chunks"], 1)
        self.assertEqual(p.reuse_completed(self.root, target)["new_reused_chunks"], 0)
        status = w.status(self.root, target)
        self.assertEqual(status["reserved_primary_calls"], 0)
        self.assertEqual(status["reused_chunks"], 1)
        self.assertEqual(status["chunks"][0]["state"], "CAPTURED_REUSED_COMPLETE_SELF_REPORT")
        row = self.row(target)
        self.assertFalse((self.root / row["base"] / "j01/claim.json").exists())
        proposal = g.preview(self.root, [target], 1, {MODEL: 1})
        self.assertEqual(proposal["proposal"]["planned_new_calls"], 1)
        self.assertEqual(proposal["proposal"]["reused_chunks"], 1)
        new = g.commit(self.root, [target], 1, {MODEL: 1}, proposal["proposal_sha256"],
                       actor="test", reason=REASON, confirmed=True)["policy"]["policy_sha256"]
        self.assertEqual(self.execute(target, new, count=2)[1], 1)
        result = w.status(self.root, target)
        self.assertTrue(result["all_chunks_complete_self_report"])
        self.assertEqual(result["reserved_primary_calls"], 1)
        self.assertEqual(result["reused_chunks"], 1)
        self.assertEqual(p.inspect(self.root)["cumulative_consumed_or_reserved"], 2)
        self.assertTrue(w.export(self.root, target)["review_required"])
        (self.root / p.file_for(row, "reuses")).unlink()
        with self.assertRaisesRegex(b.BatchError, "GENERATION_REUSE_CHANGED"):
            p.inspect(self.root)

    def test_all_reused_plan_needs_no_new_approval(self):
        from ytresearch import wp5_authorization as g
        first, target = self.plan(n=1), self.plan(n=1, cap=2)
        sha = self.configure([first], cap=1)
        self.execute(first, sha)
        self.assertEqual(p.reuse_completed(self.root, target)["reused_chunks"], 1)
        self.assertTrue(w.status(self.root, target)["all_chunks_complete_self_report"])
        with self.assertRaisesRegex(b.BatchError, "ALL_INPUTS_REUSED_NO_APPROVAL_NEEDED"):
            g.preview(self.root, [target], 1, {MODEL: 1})
        self.assertEqual(p.inspect(self.root)["cumulative_consumed_or_reserved"], 1)

    def test_policy_freezes_binding_digest(self):
        a = self.plan()
        self.configure([a])
        row = self.row(a)
        # A new valid batch for the same source window with different bytes.
        folder = w.base_for(a) / "chunks/0001"
        changed = b"changed synthetic staged clip"
        media_sha = b.digest(changed)
        (self.root / folder / "sample.mp4").write_bytes(changed)
        window = w.load(self.root, a)[2]["chunks"][0]
        (self.root / folder / "clip.json").write_bytes(b.json_bytes({
            "plan_id": a, "window": window, "media_sha256": media_sha}))
        with patch.object(b, "check_media", return_value={"duration_seconds": 300.0, "bytes": len(changed)}):
            bid = b.prepare(self.root, folder / "sample.mp4", models=[MODEL], trial=w.trial_for(a, 1))
        (self.root / folder / "binding.json").write_bytes(b.json_bytes({
            "plan_id": a, "window": window, "batch_id": bid, "media_sha256": media_sha}))
        with self.assertRaisesRegex(b.BatchError, "APPROVED_BINDINGS_CHANGED"):
            p.inspect(self.root)

    def test_owned_terminal_fixture_with_real_disposable_ledger(self):
        # Existing production controller is exercised with its ordinary test
        # transport guard. No production adapter or gate is changed.
        from ytresearch import wp5_terminal_rehearsal as terminal
        pid = self.plan(n=3)
        sha = self.configure([pid], cap=3)
        original_stage = self.stage
        seen = []
        def fixed_stage(*args, **kwargs):
            result = original_stage(*args, **kwargs)
            idx = len(seen)+1
            evidence = terminal.rehearse("success" if idx == 1 else "partial_write")
            seen.append(evidence)
            if evidence["state"] != "SYNTHETIC_SETTLED":
                raise b.BatchError("WP5_FIXTURE_TERMINAL_FAILED_NO_REPLAY")
            return result
        with patch.object(self, "stage", side_effect=fixed_stage):
            with self.assertRaisesRegex(b.BatchError, "WP5_FIXTURE_TERMINAL_FAILED_NO_REPLAY"):
                self.execute(pid, sha, count=3)
        status = p.inspect(self.root)
        self.assertEqual(len(seen), 2)
        self.assertEqual(status["cumulative_consumed_or_reserved"], 2)
        self.assertEqual(status["remaining_calls"], 1)
        self.assertEqual(seen[1]["synthetic_writes"], 1)
        with patch.object(self, "stage", side_effect=AssertionError("replay forbidden")):
            with self.assertRaises(b.BatchError):
                self.execute(pid, sha, count=1)
        self.assertEqual(p.inspect(self.root)["cumulative_consumed_or_reserved"], 2)

    @unittest.skipUnless(os.name == "nt", "Windows native API only")
    def test_owned_native_fixture_with_real_disposable_ledger(self):
        # The existing test transport and external-call guard stay in place.
        # Only c.smoke's fixed, job-contained Python fixture is executed.
        from ytresearch import wp5_conpty as native
        pid = self.plan(n=3)
        sha = self.configure([pid], cap=3)
        original_stage = self.stage
        seen = []
        def fixed_stage(*args, **kwargs):
            result = original_stage(*args, **kwargs)
            idx = len(seen)+1
            evidence = native.smoke("success" if idx == 1 else "nonzero_exit")
            seen.append(evidence)
            if not native.verified_success(evidence):
                raise b.BatchError("WP5_FIXED_NATIVE_LEDGER_FAILURE")
            return result
        with patch.object(self, "stage", side_effect=fixed_stage):
            with self.assertRaisesRegex(b.BatchError, "WP5_FIXED_NATIVE_LEDGER_FAILURE"):
                self.execute(pid, sha, count=3)
        status = p.inspect(self.root)
        self.assertEqual(len(seen), 2)
        self.assertTrue(native.verified_success(seen[0]))
        self.assertTrue(seen[1].get("fault_verified"))
        self.assertEqual(status["cumulative_consumed_or_reserved"], 2)
        self.assertEqual(status["remaining_calls"], 1)
        with patch.object(self, "stage", side_effect=AssertionError("replay forbidden")):
            with self.assertRaises(b.BatchError):
                self.execute(pid, sha, count=1)
        self.assertEqual(p.inspect(self.root)["cumulative_consumed_or_reserved"], 2)
        print("WP5_NATIVE_LEDGER_EVIDENCE=" + json.dumps({"native_attempts": len(seen),
              "consumed_or_reserved": 2, "remaining": 1, "reopen_native_attempts": 0,
              "first": seen[0], "second": seen[1], "synthetic_only": True,
              "live_execution_authorized": False, "model_requests": 0}, sort_keys=True), flush=True)

    def test_hour_long_planning_without_provider(self):
        for profile, count in (("efficiency", 12), ("quality", 30)):
            plan = w.make_plan("a"*64, 3600000, 3600000, profile, MODEL, count)
            self.assertEqual(len(plan["chunks"]), count)
            self.assertEqual(plan["chunks"][-1]["end_ms"], 3600000)
        self.assertEqual(len(w.windows(86400000, "quality")), 720)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_multichunk_real_synthetic_mp4_to_export(self):
        source = self.root / "source.mp4"
        subprocess.run([shutil.which("ffmpeg"), "-nostdin", "-v", "error",
                        "-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=5.2",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=5.2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        "-shortest", str(source)], capture_output=True, check=True, timeout=30)
        # Use the real single-input manifest validator, not a mocked source context.
        b.write_once(self.root, Path("data") / "fixture_manifest.json", b.json_bytes({
            "schema_version": "verbatim_single_v1", "video_id": "00000000001",
            "assets": {"primary_video": {"path": "source.mp4",
                "sha256": b.sha(source), "size_bytes": source.stat().st_size}}}))
        # Short test-only profile exercises real FFmpeg segmentation and
        # existing capture/settlement/export end-to-end without any provider.
        with patch.dict(w.PROFILES, {"efficiency": 2000}):
            prepared = p.prepare(self.root, self.root, "data/fixture_manifest.json",
                                 "efficiency", MODEL, 3, {MODEL: 3}, PAIRED, PILOT)
            pid = prepared["plan_id"]
            self.assertEqual(prepared["generated_clips"], 3)
            self.assertFalse(prepared["live_execution_authorized"])
            sha = prepared["policy"]["policy_sha256"]
            result, calls = self.execute(pid, sha, 3)
            self.assertEqual(calls, 3)
            self.assertEqual(result["remaining_calls"], 0)
            exported = w.export(self.root, pid)
            self.assertEqual(exported["missing_or_noncomplete_span_ms"], 0)
            self.assertTrue(exported["review_required"])

    def test_rehearsal_fixture_refused_and_seal_missing_blocks(self):
        fake = c.fixture_plan(self.root, "fixture-a", 300000, "efficiency", MODEL, 1)
        with self.assertRaisesRegex(b.BatchError, "SYNTHETIC_INPUT_FORBIDDEN"):
            self.configure([fake])
        a = self.plan()
        # Keep synthetic fixtures isolated from the production root.
        import shutil
        shutil.rmtree(self.root / w.base_for(fake))
        sha = self.configure([a])
        (self.root / p.BASE / "policy-seal.json").unlink()
        with self.assertRaises(b.BatchError):
            self.configure([a])
        with self.assertRaises(b.BatchError):
            self.execute(a, sha)


if __name__ == "__main__":
    unittest.main()
