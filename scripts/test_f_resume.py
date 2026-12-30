import contextlib, hashlib, importlib.util, io, json, pathlib, tempfile, types, unittest
from unittest.mock import patch, Mock
P=pathlib.Path
spec=importlib.util.spec_from_file_location('f',P(__file__).with_name('ytr-v2-w03-f-resume-v1.py')); f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)

class TLS(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.root=P(self.t.name); (self.root/'caddy').mkdir(); self.p=self.root/f.AUTO
        self.old={'a':'a'}; self.new={'a':'a','b':'b'*149}; self.p.write_bytes(f.compact(self.new)); self.p.chmod(0o600); (self.root/'caddy/cert').write_text('fixture')
    def test_go_size(self):
        self.assertEqual(f.compact({'a':'<>&'}),b'{"a":"\\u003c\\u003e\\u0026"}')
    def test_attribute(self):
        delta=len(f.compact(self.new))-len(f.compact(self.old)); self.assertEqual(delta,156)
        x=f.attribute(self.old,self.new,f.saved_config(self.root,self.new)); self.assertEqual(x['adapted_delta_bytes'],156); self.assertFalse(x['historical_file_level_parity_proven'])
    def test_bad_delta(self):
        with self.assertRaisesRegex(ValueError,'AUTOSAVE_SIZE_DELTA_UNEXPLAINED'): f.attribute(self.old,self.new,99)
    def test_saved_mismatch(self):
        with self.assertRaisesRegex(ValueError,'AUTOSAVE_CONFIG_MISMATCH'): f.saved_config(self.root,self.old)
    def test_saved_permissions(self):
        self.p.chmod(0o644)
        with self.assertRaisesRegex(ValueError,'AUTOSAVE_IDENTITY'): f.saved_config(self.root,self.new)
    def test_metadata_only(self):
        a,total=f.tls_inventory(self.root); self.assertEqual(total['entries'],3); self.assertFalse(total['content_hashed']); self.assertEqual(total['regular_bytes'],self.p.stat().st_size+7)
    def test_autosave_only(self):
        a,_=f.tls_inventory(self.root); b={k:list(v) for k,v in a.items()}; b[f.AUTO][6]+=1; self.assertTrue(f.tls_parity(a,b)); self.assertFalse(f.tls_parity(a,a))
    def test_other_metadata_rejected(self):
        a,_=f.tls_inventory(self.root); b={k:list(v) for k,v in a.items()}; b['caddy/cert'][6]+=1
        with self.assertRaisesRegex(ValueError,'TLS_NON_AUTOSAVE_DRIFT'): f.tls_parity(a,b)
    def test_added_entry_rejected(self):
        a,_=f.tls_inventory(self.root)
        with self.assertRaisesRegex(ValueError,'TLS_ENTRY_SET_DRIFT'): f.tls_parity(a,dict(a,extra=[]))
    def test_auto_size_or_mode_rejected(self):
        a,_=f.tls_inventory(self.root)
        for i in (2,3,4,5,7):
            b={k:list(v) for k,v in a.items()}; b[f.AUTO][i]+=1
            with self.assertRaisesRegex(ValueError,'AUTOSAVE_METADATA_DRIFT'): f.tls_parity(a,b)
    def test_inode_ctime_drift_rejected(self):
        a,_=f.tls_inventory(self.root); b={k:list(v) for k,v in a.items()}; b['caddy/cert'][10]+=1
        with self.assertRaisesRegex(ValueError,'TLS_NON_AUTOSAVE_DRIFT'): f.tls_parity(a,b)
    def test_symlink_rejected(self):
        (self.root/'link').symlink_to(self.p)
        with self.assertRaisesRegex(ValueError,'TLS_FILE_TYPE'): f.tls_inventory(self.root)

class Contracts(unittest.TestCase):
    def test_preservation_each_key(self):
        h=types.SimpleNamespace(parity=Mock()); a={k:1 for k in f.KEYS}; a['tls_metadata']=2; b=dict(a,tls_metadata=3); f.preservation(h,a,b); self.assertEqual(h.parity.call_args.args[1],a); self.assertEqual(b['tls_metadata'],3)
        for k in f.KEYS:
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,'PRESERVATION_'+k.upper()): f.preservation(h,a,dict(b,**{k:9}))
    def test_protected_gate_retained(self):
        h=types.SimpleNamespace(parity=Mock(side_effect=ValueError('PROTECTED_DRIFT'))); a={k:1 for k in f.KEYS};a['tls_metadata']=0
        with self.assertRaisesRegex(ValueError,'PROTECTED_DRIFT'): f.preservation(h,a,a)
    def test_manifest_exact_failure(self):
        h=types.SimpleNamespace(PIN='p',TREE='t'); m=dict(schema='ytr_w03_def_transition_v1',candidate_commit='p',candidate_tree='t',checks={'D':True,'E':True},status='W03_DEF_BLOCKED_REVIEW_REQUIRED',steps=['E_COMPLETE','F_INGRESS_INTENT','STOPPED_REVIEW_NO_RETRY'],errors=[{'phase':'F','type':'ValueError','code':'PRESERVATION_DRIFT'}],failure_ingress_stopped=True,failure_live_off_verified=True,worker_stop_verified=True,ingress_stop_attempted=True,live_execution_authorized=False,**dict.fromkeys(f.ZERO,0)); f.manifest_contract(h,m)
        for change in ({'checks':{'D':True}},{'provider_requests':1},{'failure_live_off_verified':False},{'errors':[]}):
            with self.assertRaises(ValueError): f.manifest_contract(h,dict(m,**change))
    def test_plan_does_not_resume_or_create_journal(self):
        with tempfile.TemporaryDirectory() as t:
            h=types.SimpleNamespace(HISTORY=P(t))
            with patch.object(f.sys,'argv',['f','--plan']),patch.object(f.os,'geteuid',return_value=0),patch.object(f,'load',return_value=h),patch.object(f,'preflight',return_value=({'delta':156},)) as pre,patch.object(f,'resume') as resume,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(f.main(),0); pre.assert_called_once_with(h);resume.assert_not_called();self.assertEqual(list(P(t).iterdir()),[])
    def test_scope_no_apply_or_worker(self):
        for mode in ('--apply-live-off','--activate','--inspect-new'):
            with patch.object(f.sys,'argv',['f',mode]),patch.object(f.os,'geteuid',return_value=0),patch.object(f,'load') as load:
                with self.assertRaisesRegex(ValueError,'EXPLICIT_SCOPE'): f.main()
                load.assert_not_called()

class Resume(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p=P(self.t.name); self.j=self.p/'journal'; self.j.mkdir(); self.h=Mock(); h=self.h
        h.PIN='p'; h.TREE='t'; h.HISTORY=self.p; h.CONF=self.p/'conf'; h.STATE=self.p/'state'; h.WORKER='worker'; h.WEB='web'; h.SOCK='socket'; h.PROXY='caddy';h.CONF.write_text('live_enabled = false\n');self.cfg={'live_enabled':False};self.state={'domain':'example.invalid','owner':'fixture'};h.STATE.write_text(json.dumps(self.state));h.atomic.side_effect=lambda p,b:p.write_bytes(b);h.jbytes.side_effect=lambda x:json.dumps(x).encode();h.out.side_effect=lambda *a,**k:'inactive' if 'ActiveState' in a else '';h.disabled.return_value=True
        self.meta={f.AUTO:['root',f.AUTO,1,1,1,7,0,1]};self.total={'entries':1};self.before={k:1 for k in f.KEYS};self.before['tls_metadata']=0;self.before['exports']=[];self.final=dict(self.before,config={'pin':'p','tree':'t','off':True},tls_metadata=self.total);h.snapshot.return_value=self.final
        self.ctx=(None,None,None,None,{},self.before,self.cfg,self.state,{},self.meta,{'saved_bytes':7})
        for k,value in [('stopped',None),('tls_inventory',(self.meta,self.total)),('saved_config',7),('bindings',None),('live_checks',None)]:
            q=patch.object(f,k,return_value=value);q.start();self.addCleanup(q.stop)
    def run_f(self):
        with contextlib.redirect_stdout(io.StringIO()): rc=f.resume(self.h,self.ctx,'fixture',self.j)
        return rc,json.loads((self.j/'recovery-manifest.json').read_bytes())
    def test_success_12_individual_checks(self):
        rc,o=self.run_f();self.assertEqual(rc,0);self.assertEqual(set(o['checks']),{f'F{i:02d}' for i in range(1,13)});self.assertTrue((self.j/'observed.json').exists());self.assertEqual([c.args for c in self.h.run.call_args_list],[('systemctl','enable','--now','socket'),('systemctl','enable','--now','caddy')]);self.h.transition.assert_not_called();self.h.replace.assert_not_called()
    def test_web_failure_stops_only_ingress(self):
        self.h.web_accept.side_effect=ValueError('HTTPS_STATUS');rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['errors'][0]['code'],'HTTPS_STATUS');self.assertTrue(o['failure_ingress_stopped']);self.assertTrue(o['failure_live_off_verified']);self.assertEqual([c.args for c in self.h.run.call_args_list][-3:],[('systemctl','disable','--now','caddy'),('systemctl','disable','--now','socket'),('systemctl','stop','web')]);self.h.replace.assert_not_called()
    def test_non_tls_failure_persists_evidence(self):
        self.h.snapshot.return_value=dict(self.final,db=9);rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['preservation_differences'],['db']);self.assertTrue((self.j/'observed.json').exists());self.assertNotIn('F07',o['checks'])
    def test_pre_start_drift_no_service_change(self):
        f.tls_inventory.return_value=({},self.total);rc,o=self.run_f();self.assertEqual(rc,2);self.h.run.assert_not_called();self.assertEqual(o['errors'][0]['code'],'TLS_CHANGED_BEFORE_START')
    def test_tls_drift_blocks(self):
        other=dict(self.meta,extra=[]); f.tls_inventory.side_effect=[(self.meta,self.total),(other,self.total)];rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['errors'][0]['code'],'TLS_ENTRY_SET_DRIFT');self.assertTrue((self.j/'tls-active.json').exists());self.assertNotIn('F11',o['checks'])
    def test_partial_stop_failure_attempts_all(self):
        self.h.web_accept.side_effect=ValueError('HTTPS_STATUS');self.h.run.side_effect=lambda *a,**k: (_ for _ in ()).throw(ValueError('STOP_FAIL')) if a==('systemctl','disable','--now','caddy') else None
        rc,o=self.run_f();self.assertEqual(rc,2);self.assertIn(('systemctl','stop','web'),[c.args for c in self.h.run.call_args_list])

if __name__=='__main__': unittest.main()
