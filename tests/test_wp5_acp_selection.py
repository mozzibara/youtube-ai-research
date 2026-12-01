"""Fixed real Python stdio peer for ACP selectors; never AGY or generation."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import research_batch as b
from ytresearch import wp5_acp_transport as t
from ytresearch import wp5_acp_selection as a

MODEL = "gemini-4-carbon-high"
PEER = r"""
import json,sys,time
case=sys.argv[1]
sid='synthetic-session'
model='gemini-4-carbon' if case=='noop' else 'gemini-4-neon'
effort='high' if case=='noop' else 'medium'
mode='default'
def options():
    mods=['gemini-4-neon','gemini-4-carbon']
    if case=='unavailable': mods=['gemini-4-neon']
    if case=='ambiguous': mods+=['gemini-4-carbon-high']
    levels=['medium','high'] if model=='gemini-4-carbon' else ['medium']
    if case=='effort_unavailable' and model=='gemini-4-carbon': levels=['medium']
    return [
      {'id':'m','type':'select','category':'model','currentValue':model,'options':[{'value':v} for v in mods]},
      {'id':'e','type':'select','category':'thought_level','currentValue':effort,'options':[{'value':v} for v in levels]},
      {'id':'mode','type':'select','category':'mode','currentValue':mode,'options':[{'value':'default'},{'value':'auto'}]}]
for n,line in enumerate(sys.stdin):
    req=json.loads(line)
    assert n==req['id'] and n<=3
    method=req['method']
    if n==0:
        assert method=='initialize'
        result={'protocolVersion':1,'agentCapabilities':{'promptCapabilities':{'image':True,'audio':False}}}
    elif n==1:
        assert method=='session/new'
        result={'sessionId':sid,'configOptions':options()}
    else:
        assert method=='session/set_config_option'
        params=req['params']
        assert params['sessionId']==sid
        assert params['configId']==('m' if n==2 else 'e')
        assert params['value']==('gemini-4-carbon' if n==2 else 'high')
        if case=='timeout': time.sleep(30)
        if case=='permission':
            print(json.dumps({'jsonrpc':'2.0','id':99,'method':'session/request_permission','params':{}}),flush=True)
            break
        if case=='reject':
            print(json.dumps({'jsonrpc':'2.0','id':n,'error':{'code':-32602}}),flush=True)
            break
        if n==2 and case!='mismatch': model=params['value']
        if n==3: effort=params['value']
        if case=='unrelated': mode='auto'
        if case=='model_revert' and n==3: model='gemini-4-neon';effort='medium'
        result={'configOptions':options()}
        if case=='mode_notify':
            print(json.dumps({'jsonrpc':'2.0','method':'session/update','params':{
                'sessionId':sid,'update':{'sessionUpdate':'current_mode_update','currentModeId':'auto'}}}),flush=True)
        if case in ('notify','wrong_session','conflict'):
            update=options()
            if case=='conflict': update[2]['currentValue']='auto'
            print(json.dumps({'jsonrpc':'2.0','method':'session/update','params':{
                'sessionId':'other' if case=='wrong_session' else sid,
                'update':{'sessionUpdate':'config_option_update','configOptions':update}}}),flush=True)
    print(json.dumps({'jsonrpc':'2.0','id':n,'result':result}),flush=True)
"""


class SelectionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()

    def run_peer(self, case):
        return t._run_process([sys.executable,"-I","-S","-c",PEER,case],self.root,MODEL,True,
                              timeout=1 if case=="timeout" else 8,configure=True)

    def test_same_session_model_then_effort_and_full_readback(self):
        for case in ("success","notify","noop"):
            with self.subTest(case=case):
                report=self.run_peer(case)
                self.assertEqual(report["status"],"EXCHANGE_COMPLETE")
                sel=report["exchange"]["selection"]
                self.assertEqual(sel["status"],"SAME_SESSION_CONFIG_READBACK_MATCH_CANDIDATE")
                self.assertEqual(sel["changed_categories"],[] if case=="noop" else ["model","thought_level"])
                self.assertEqual(sel["final_candidates"]["current_known_model_candidate"],"gemini-4-carbon")
                self.assertEqual(sel["final_candidates"]["current_known_effort_candidate"],"high")
                self.assertEqual(sel["final_candidates"]["effective_model"],"UNKNOWN")
                self.assertFalse(report["generation_prompt_sent"])
                self.assertFalse(report["live_execution_authorized"])
                self.assertTrue(report["owned_child_stopped"])

    def test_fail_closed_no_fallback_or_prompt(self):
        for case in ("unavailable","ambiguous","effort_unavailable","mismatch","reject","unrelated",
                     "model_revert","permission","wrong_session","conflict","mode_notify","timeout"):
            with self.subTest(case=case):
                report=self.run_peer(case)
                self.assertNotEqual(report["status"],"EXCHANGE_COMPLETE")
                self.assertTrue(report["owned_child_stopped"])
                self.assertTrue(set(report["attempted_methods"]) <= {"initialize","session/new","session/set_config_option"})
                self.assertLessEqual(report["attempted_methods"].count("session/set_config_option"),2)
                self.assertFalse(report["generation_prompt_sent"])
                self.assertEqual(report["model_requests"],0)
                if case in ("unavailable","ambiguous"):
                    self.assertEqual(report["attempted_methods"],["initialize","session/new"])

    def test_duplicate_ids_and_unknown_selectors_rejected(self):
        entry={"id":"m","type":"select","category":"model","currentValue":"gemini-4-carbon",
               "options":[{"value":"gemini-4-carbon"}]}
        effort={"id":"e","type":"select","category":"thought_level","currentValue":"high",
                "options":[{"value":"high"}]}
        for opts in ([entry], [entry, {**effort,"id":"m"}], [entry,effort,{**entry,"id":"m2"}],
                     [entry,{**effort,"options":[{"value":"high"},{"value":"high"}]}]):
            with self.assertRaises(b.BatchError):
                a.snapshot(opts)

    def test_selection_probe_requires_explicit_confirmation_and_binary_pin(self):
        native=self.root / ("agy.exe" if t.os.name=="nt" else "agy")
        native.write_bytes(b"synthetic executable")
        with patch.object(t.shutil,"which",return_value=str(native)), patch.object(
                t,"_run_process",side_effect=AssertionError("external connection")) as run:
            with self.assertRaisesRegex(b.BatchError,"SELECTION_CONFIRMATION"):
                t.probe(self.root,"a"*16,MODEL,confirmed=True,create_session=True,configure=True)
            with self.assertRaisesRegex(b.BatchError,"EXECUTABLE_CHANGED"):
                t.probe(self.root,"a"*16,MODEL,confirmed=True,create_session=True,configure=True,
                        confirmed_selection=True,expected_executable_sha256="a"*64)
            run.assert_not_called()
            self.assertFalse((self.root / ("acp-select-"+"a"*16)).exists())

    def test_selection_probe_intent_is_one_shot(self):
        native=self.root / ("agy.exe" if t.os.name=="nt" else "agy")
        native.write_bytes(b"synthetic executable")
        args=dict(confirmed=True,create_session=True,configure=True,confirmed_selection=True,
                  expected_executable_sha256=b.sha(native))
        with patch.object(t.shutil,"which",return_value=str(native)), patch.object(
                t,"_run_process",side_effect=OSError("fixture")) as run:
            report=t.probe(self.root,"a"*16,MODEL,**args)
            self.assertEqual(report["status"],"WP5_ACP_PROCESS_FAILED_NO_REPLAY")
            self.assertTrue(report["selection_requested"])
            self.assertTrue(run.call_args.kwargs["configure"])
            with self.assertRaises(FileExistsError):
                t.probe(self.root,"a"*16,MODEL,**args)
            run.assert_called_once()
