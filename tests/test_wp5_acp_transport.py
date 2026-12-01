"""Actual local stdio with fixed Python peer, never the installed AGY."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_acp_transport as t
from ytresearch import wp5_structured_observer as s

MODEL = "gemini-4-carbon-high"
PEER = r"""
import json, sys, time
scenario = sys.argv[1]
for n, method in enumerate(('initialize', 'session/new')):
    line = sys.stdin.readline()
    if not line:
        sys.exit(0)
    req = json.loads(line)
    assert req['method'] == method and req['id'] == n
    if scenario == 'timeout':
        time.sleep(30)
    if scenario == 'oversize':
        print('x'*140000, flush=True)
        break
    if scenario == 'malformed':
        print('not json', flush=True)
        break
    if scenario == 'eof':
        break
    if scenario == 'permission':
        print(json.dumps({'jsonrpc':'2.0','id':91,'method':'session/request_permission','params':{}}), flush=True)
        break
    if n == 0:
        result = {'protocolVersion': 2 if scenario == 'version' else 1,
                  'agentCapabilities': {'promptCapabilities': {'audio':True,'embeddedContext':True}}}
    else:
        assert req['params']['mcpServers'] == []
        if scenario in ('notify','wrong_session'):
            print(json.dumps({'jsonrpc':'2.0','method':'session/update','params':{
                'sessionId':'other' if scenario=='wrong_session' else 'fixture-session',
                'update':{'sessionUpdate':'available_commands_update','availableCommands':[]}}}),flush=True)
        result = {'sessionId':'fixture-session','configOptions':[
            {'type':'select','category':'model','currentValue':'gemini-4-carbon-high',
             'options':[{'value':'gemini-4-carbon-high'}]},
            {'type':'select','category':'thought_level','currentValue':'high','options':[{'value':'high'}]}]}
    print(json.dumps({'jsonrpc':'2.0','id': 99 if scenario=='wrong_id' else n,'result':result}),flush=True)
# Wait for client shutdown, never send generation content.
sys.stdin.read()
"""


class ACPTransportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def run_peer(self, scenario, *, session=True, timeout=8):
        return t._run_process([sys.executable, "-I", "-S", "-c", PEER, scenario],
                              self.root, MODEL, session, timeout=timeout)

    def test_real_pipes_fixed_peer_initialize_and_session(self):
        for create_session in (False, True):
            report = self.run_peer("notify", session=create_session)
            self.assertEqual(report["status"], "EXCHANGE_COMPLETE")
            self.assertEqual(report["attempted_methods"],
                             ["initialize", "session/new"] if create_session else ["initialize"])
            self.assertTrue(report["owned_child_stopped"])
            self.assertTrue(report["reader_finished"])
            self.assertFalse(report["generation_prompt_sent"])
            self.assertFalse(report["live_execution_authorized"])
            self.assertEqual(report["native_mp4_support"], "UNKNOWN")
            if create_session:
                self.assertEqual(report["exchange"]["metadata_notifications"], 1)
                self.assertEqual(report["exchange"]["session_options"]["model_label_state"],
                                 "LABEL_MATCH_CANDIDATE")
                self.assertEqual(report["exchange"]["session_options"]["effort_label_state"],
                                 "LABEL_MATCH_CANDIDATE")

    def test_transport_faults_never_send_prompt_or_retry(self):
        for scenario in ("oversize", "malformed", "eof", "permission", "wrong_id", "wrong_session", "timeout"):
            with self.subTest(scenario=scenario):
                report = self.run_peer(scenario, timeout=1 if scenario == "timeout" else 8)
                self.assertNotEqual(report["status"], "EXCHANGE_COMPLETE")
                self.assertTrue(report["owned_child_stopped"])
                self.assertFalse(report["live_execution_authorized"])
                self.assertTrue(set(report["attempted_methods"]) <= {"initialize", "session/new"})
                self.assertEqual(len(report["attempted_methods"]), len(set(report["attempted_methods"])))
                self.assertEqual(report["model_requests"], 0)
        version = self.run_peer("version")
        self.assertEqual(version["attempted_methods"], ["initialize"])
        self.assertEqual(version["exchange"]["protocol"]["phase"], "UNSUPPORTED_PROTOCOL")

    def test_probe_confirmation_scope_and_no_replay(self):
        with patch.object(t.subprocess, "Popen", side_effect=AssertionError("no real process")):
            with self.assertRaisesRegex(b.BatchError, "CONFIRMATION"):
                t.probe(self.root, "a"*16, MODEL)
            with self.assertRaisesRegex(b.BatchError, "PROBE_ID"):
                t.probe(self.root, "../escape", MODEL, confirmed=True)
            (self.root / "wp4-production").mkdir()
            with self.assertRaisesRegex(b.BatchError, "ISOLATED"):
                t.probe(self.root, "a"*16, MODEL, confirmed=True)
            (self.root / "wp4-production").rmdir()
            native = self.root / ("agy.exe" if t.os.name == "nt" else "agy")
            native.write_bytes(b"fixture executable")
            with patch.object(t.shutil, "which", return_value=str(native)), patch.object(
                    t, "_run_process", side_effect=OSError("fixture")) as run:
                report = t.probe(self.root, "a"*16, MODEL, confirmed=True)
                self.assertEqual(report["status"], "WP5_ACP_PROCESS_FAILED_NO_REPLAY")
                self.assertEqual(run.call_args.args[0], [str(native), "acp", "--sandbox"])
                with self.assertRaises(FileExistsError):
                    t.probe(self.root, "a"*16, MODEL, confirmed=True)
                run.assert_called_once()
                self.assertTrue((self.root / ("acp-"+"a"*16) / "intent.json").exists())

    def test_statusline_correlation_never_promotes_candidate(self):
        cwd = self.root / "workspace"
        cwd.mkdir()
        sid = "fixture-session"
        intent = {"schema":"wp5_acp_probe_intent_v1","probe_id":"a"*16,
                  "requested_model":MODEL,"no_prompt":True}
        b.write_once(self.root, "intent.json", b.json_bytes(intent))
        report = {"schema":"wp5_acp_probe_report_v1","probe_id":"a"*16,"requested_model":MODEL,
                  "intent_sha256":b.digest(b.json_bytes(intent)), "status":"EXCHANGE_COMPLETE",
                  "live_execution_authorized":False,"generation_prompt_sent":False,
                  "exchange":{"protocol":{"phase":"SESSION_CANDIDATE",
                              "session_candidate_sha256":b.digest(sid.encode())},
                              "session_options":{"model_label_state":"LABEL_MATCH_CANDIDATE"}}}
        b.write_once(self.root, "report.json", b.json_bytes(report))
        obj = {"version":"1.5.16","cwd":str(cwd),"session_id":sid,"conversation_id":sid,
               "model":{"id":MODEL,"display_name":"Gemini 4 Carbon (High)","effort":"high"}}
        s.capture(self.root, "workspace", 1, MODEL, b.json_bytes(obj))
        result = t.correlate(self.root, 1)
        self.assertTrue(result["same_session_candidate"])
        self.assertTrue(result["model_label_agreement_candidate"])
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual(result["effective_model"], "UNKNOWN")
        s.capture(self.root, "workspace", 2, MODEL, b.json_bytes({**obj,"session_id":"wrong","conversation_id":"wrong"}))
        self.assertFalse(t.correlate(self.root, 2)["same_session_candidate"])

    def test_candidate_options_conflict_and_unknown(self):
        self.assertEqual(t.candidate_options({}, MODEL)["model_label_state"], "UNKNOWN")
        opts = [{"category":"model","type":"select","currentValue":MODEL,"options":[{"value":MODEL}]}]
        self.assertEqual(t.candidate_options({"configOptions":opts,"models":{"currentModelId":"gemini-4-neon-high"}},
                                             MODEL)["model_label_state"], "CONFLICT")
        self.assertEqual(t.candidate_options({"configOptions":opts+opts}, MODEL)["model_label_state"], "UNKNOWN")

    def test_supplied_turn_review_preserves_exact_chunks_and_blocks_ambiguity(self):
        sid = "fixture-session"
        sha = b.digest(sid.encode())
        answer = b'{"transcript":"alpha","uncertainties":[],"status":"COMPLETE"}'
        def update(text, *, kind="agent_message_chunk", mid="msg", session=sid):
            return {"jsonrpc":"2.0","method":"session/update","params":{"sessionId":session,
                    "update":{"sessionUpdate":kind,"messageId":mid,"content":{"type":"text","text":text}}}}
        end = {"jsonrpc":"2.0","id":2,"result":{"stopReason":"end_turn"}}
        parts = [update("ignored",kind="agent_thought_chunk"),
                 update(answer[:20].decode()),update(answer[20:].decode()),end]
        def wire(rows):
            return b"".join(s.rpc_frame(row) for row in rows)
        joined, report = t.review_turn(wire(parts), sha, 2)
        self.assertEqual(joined, answer)
        self.assertEqual(report["response_sha256"], b.digest(answer))
        self.assertEqual(report["thought_chunks_ignored"], 1)
        self.assertNotIn("alpha", json.dumps(report))
        self.assertFalse(report["settlement_created"])
        for rows in (parts[:-1], parts+[end], parts[:-1]+[{**end,"id":3}],
                     parts[:-1]+[{**end,"result":{"stopReason":"max_tokens"}}],
                     [update(answer.decode(),session="wrong"),end],
                     [update("x",kind="tool_call"),end],
                     [update(answer[:20].decode()),update(answer[20:].decode(),mid="other"),end],
                     [{"jsonrpc":"2.0","id":3,"method":"session/request_permission"},end]):
            with self.subTest(rows=len(rows)), self.assertRaises(b.BatchError):
                t.review_turn(wire(rows),sha,2)

    def test_grouped_base_and_effort_selectors_are_candidates_only(self):
        base = "gemini-4-carbon"
        choices = [{"group":"fixture","options":[{"value":base},{"value":"gemini-4-neon-high"}]}]
        opts = [{"category":"model","type":"select","currentValue":base,"options":choices},
                {"category":"thought_level","type":"select","currentValue":"High",
                 "options":[{"value":"High"},{"value":"Medium"}]}]
        result = t.candidate_options({"configOptions":opts},MODEL)
        self.assertEqual(result["model_label_state"],"LABEL_MATCH_CANDIDATE")
        self.assertEqual(result["declared_known_base_candidates"],[base])
        self.assertEqual(result["declared_known_variant_candidates"],["gemini-4-neon-high"])
        self.assertEqual(result["declared_effort_candidates"],["high","medium"])
        self.assertFalse(result["declared_options_are_account_availability_proof"])
        self.assertEqual(result["effective_model"],"UNKNOWN")
        self.assertEqual(t.candidate_options({"configOptions":opts[:1]},MODEL)["model_label_state"],"UNKNOWN")
        wrong = [opts[0],{**opts[1],"currentValue":"Medium"}]
        self.assertEqual(t.candidate_options({"configOptions":wrong},MODEL)["effort_label_state"],
                         "LABEL_MISMATCH_CANDIDATE")

    def test_cli_requires_explicit_confirmation(self):
        from ytresearch import wp5_cli
        parser = argparse.ArgumentParser()
        wp5_cli.add_parser(parser.add_subparsers())
        with patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(["transcribe","acp-probe","--diagnostic-parent","fixture",
                               "--probe-id","a"*16,"--model",MODEL])


if __name__ == "__main__":
    unittest.main()
