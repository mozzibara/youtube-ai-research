"""Offline ACP transport contract regression; no real agent/network."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_acp_transport as t
from ytresearch import wp5_observation_contract as o
from ytresearch import wp5_transport_contract as contract
from ytresearch import wp5_transport_rehearsal as r
from ytresearch import wp5_cli
from ytresearch.batch_worker_contract import offline_external_call_guard


class TransportContractTests(unittest.TestCase):
    def test_metadata_writer_forbids_generation_auth_and_arbitrary_rpc(self):
        proc=SimpleNamespace(stdin=io.BytesIO())
        methods=[]
        for method in ("session/prompt", "authenticate", "session/request_permission",
                       "fs/read_text_file", "session/load", "session/cancel"):
            with self.assertRaisesRegex(b.BatchError,"METHOD_FORBIDDEN"):
                t._send_metadata(proc,methods,0,method,{})
        self.assertEqual(methods,[])
        self.assertEqual(proc.stdin.getvalue(),b"")
        t._send_metadata(proc,methods,0,"initialize",{"protocolVersion":1,"clientCapabilities":{}})
        with self.assertRaisesRegex(b.BatchError,"METHOD_FORBIDDEN"):
            t._send_metadata(proc,methods,1,"session/new",{"cwd":"fixture","mcpServers":[{}]},cwd="fixture")
        self.assertEqual(methods,["initialize"])

    def test_short_write_counts_attempt_without_retry(self):
        class Short:
            def write(self,raw):
                return len(raw)-1
            def flush(self):
                raise AssertionError("must stop")
        proc=SimpleNamespace(stdin=Short())
        methods=[]
        with self.assertRaisesRegex(b.BatchError,"SHORT_WRITE_NO_REPLAY"):
            t._send_metadata(proc,methods,0,"initialize",{"protocolVersion":1,"clientCapabilities":{}})
        self.assertEqual(methods,["initialize"])
        with self.assertRaisesRegex(b.BatchError,"METHOD_FORBIDDEN"):
            t._send_metadata(proc,methods,0,"initialize",{"protocolVersion":1,"clientCapabilities":{}})

    def test_media_contract_does_not_equate_blob_with_native_video(self):
        for size,expected in ((1,4),(2,4),(3,4),(4,8),(b.MAX_MEDIA,4*((b.MAX_MEDIA+2)//3))):
            result=contract.media_contract(size,{"image":True,"audio":False,"embeddedContext":True})
            self.assertEqual(result["base64_payload_bytes_estimate"],expected)
            self.assertTrue(result["embedded_resource_blob_candidate"])
            self.assertFalse(result["native_mp4_delivery_verified"])
            self.assertFalse(result["actual_payload_constructed"])
            self.assertFalse(result["image_or_audio_substitution_allowed"])
        self.assertFalse(contract.media_contract(1,None)["embedded_resource_blob_candidate"])
        for size in (0,True,-1,b.MAX_MEDIA+1):
            with self.assertRaises(b.BatchError):
                contract.media_contract(size,None)
        with self.assertRaises(b.BatchError):
            contract.media_contract(1,{"image":True,"audio":False,"embeddedContext":1})

    def test_fixed_peer_success_without_real_rpc_or_authority(self):
        with offline_external_call_guard():
            out=r.rehearse()
        self.assertEqual(out["state"],"SYNTHETIC_SETTLED")
        self.assertEqual(out["metadata_methods"],["initialize","session/new"]+["session/set_config_option"]*2)
        self.assertEqual(out["synthetic_prompt_attempts"],1)
        self.assertEqual(out["synthetic_peer_turns"],1)
        self.assertEqual(out["synthetic_settled"],1)
        self.assertEqual(out["synthetic_response_sha256"],b.digest(r.ANSWER))
        self.assertEqual(out["model_requests"],0)
        self.assertFalse(out["live_execution_authorized"])
        self.assertFalse(out["native_mp4_delivery_verified"])
        with self.assertRaisesRegex(b.BatchError,"ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED"):
            o.require_isolated_preparation()

    def test_all_pre_reservation_faults_create_no_attempt(self):
        cases=("no_embedded_context","model_mismatch","session_changed","config_changed",
               "input_changed","approval_denied","wrong_approval","lock_lost","cancel_before_reserve")
        with offline_external_call_guard():
            for scenario in cases:
                with self.subTest(scenario=scenario):
                    out=r.rehearse(scenario)
                    self.assertEqual(out["state"],"STOPPED_BEFORE_RESERVATION")
                    self.assertEqual(out["synthetic_reserved"],0)
                    self.assertEqual(out["synthetic_prompt_attempts"],0)
                    self.assertEqual(out["synthetic_peer_turns"],0)
                    self.assertFalse(out["automatic_transport_fallback"])

    def test_all_post_reservation_faults_burn_slot_no_retry(self):
        cases=("cancel_after_reserve","timeout","malformed","wrong_session","wrong_id",
               "permission","noncomplete","trailing_frame","duplicate_message","peer_media_mismatch")
        with offline_external_call_guard():
            for scenario in cases:
                with self.subTest(scenario=scenario):
                    out=r.rehearse(scenario)
                    self.assertEqual(out["state"],"STOPPED_CONSUMED_NO_REPLAY")
                    self.assertEqual(out["synthetic_reserved"],1)
                    self.assertEqual(out["synthetic_prompt_attempts"],int(scenario!="cancel_after_reserve"))
                    self.assertEqual(out["synthetic_settled"],0)
                    self.assertFalse(out["replay_authorized"])
                    self.assertEqual(out["actual_rpc_requests"],0)

    def test_mutation_after_reservation_burns_slot_without_peer_call(self):
        with offline_external_call_guard():
            run=r._FixtureRun("success")
            binding=run.prepare()
            reservation=run.reserve(run.approve(binding,confirmed=True))
            run.media=b"changed fixture"
            with self.assertRaisesRegex(b.BatchError,"BINDING_OR_LOCK_CHANGED"):
                run.submit(reservation)
            self.assertEqual(run.state,"STOPPED_CONSUMED_NO_REPLAY")
            self.assertEqual(run.reserved,1)
            self.assertEqual(run.attempts,0)
            with self.assertRaisesRegex(b.BatchError,"STATE_NO_REPLAY"):
                run.submit(reservation)
            self.assertEqual(run.peer.turns,0)

    def test_concurrent_submit_consumes_exactly_once(self):
        with offline_external_call_guard():
            run=r._FixtureRun("success")
            reservation=run.reserve(run.approve(run.prepare(),confirmed=True))
            def attempt(_):
                try:
                    run.submit(reservation)
                    return True
                except b.BatchError:
                    return False
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(sum(pool.map(attempt,range(12))),1)
            self.assertEqual(run.attempts,1)
            self.assertEqual(run.peer.turns,1)
            self.assertEqual(run.settled,1)

    def test_cli_fixed_rehearsal_and_explicit_preflight_parameters(self):
        parser=argparse.ArgumentParser()
        wp5_cli.add_parser(parser.add_subparsers())
        args=parser.parse_args(["transcribe","transport-rehearsal","--scenario","timeout"])
        self.assertEqual(args.scenario,"timeout")
        with patch("sys.stderr",io.StringIO()),self.assertRaises(SystemExit):
            parser.parse_args(["transcribe","transport-preflight","--root","fixture","--plan","fixture"])
