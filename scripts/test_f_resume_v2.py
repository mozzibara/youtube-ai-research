import contextlib, hashlib, importlib.util, io, json, pathlib, socket, ssl, subprocess, tempfile, threading, time, types, unittest, os
from unittest.mock import Mock, patch
P=pathlib.Path
spec=importlib.util.spec_from_file_location('v2',P(__file__).with_name('ytr-v2-w03-f-resume-v2.py')); v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)

class Ready(unittest.TestCase):
    def test_listener_owner(self):
        self.assertFalse(v.listener_owned('',12)); self.assertTrue(v.listener_owned('LISTEN 0 128 *:443 *:* users:(("caddy",pid=12,fd=4))',12))
        for raw in ('LISTEN *:443','LISTEN pid=13','LISTEN pid=12,pid=13'):
            with self.assertRaisesRegex(ValueError,'FOREIGN_443_LISTENER'): v.listener_owned(raw,12)
    def test_refusal_then_ready(self):
        trace={}; probe=Mock(side_effect=[ConnectionRefusedError(),None]); self.assertEqual(v.wait_ready(lambda d:((1,'id'),True),probe,trace,1,.001),(1,'id')); self.assertEqual(trace['refusals'],1); self.assertEqual(trace['stage'],'READY')
    def test_absent_listener_then_ready(self):
        trace={}; obs=Mock(side_effect=[((1,'id'),False),((1,'id'),True)]); p=Mock(); v.wait_ready(obs,p,trace,1,.001); self.assertEqual(trace['listener_missing'],1); p.assert_called_once()
    def test_timeout(self):
        trace={}; p=Mock(side_effect=ConnectionRefusedError()); start=time.monotonic()
        with self.assertRaisesRegex(ValueError,'READINESS_TIMEOUT'): v.wait_ready(lambda d:((1,'id'),True),p,trace,.035,.005)
        self.assertLess(time.monotonic()-start,.3); self.assertGreater(trace['refusals'],0)
    def test_tls_or_http_error_no_retry(self):
        for error in (ssl.SSLCertVerificationError('fixture'),ValueError('READINESS_HTTP_STATUS'),TimeoutError()):
            p=Mock(side_effect=error); trace={}
            with self.assertRaises(type(error)): v.wait_ready(lambda d:((1,'id'),True),p,trace,1,.001)
            p.assert_called_once(); self.assertEqual(trace['refusals'],0)
    def test_unit_error_no_probe(self):
        p=Mock()
        with self.assertRaisesRegex(ValueError,'CADDY_NOT_RUNNING'): v.wait_ready(Mock(side_effect=ValueError('CADDY_NOT_RUNNING')),p,{},1,.001)
        p.assert_not_called()
    def test_identity_change(self):
        obs=Mock(side_effect=[((1,'a'),False),((2,'b'),True)])
        with self.assertRaisesRegex(ValueError,'READINESS_IDENTITY_DRIFT'): v.wait_ready(obs,Mock(),{},1,.001)
    def test_observe_unit_and_listener(self):
        h=Mock(); h.PROXY='proxy'; h.SOCK='sock'; h.WORKER='worker'; inv='a'*32
        props=[{'ActiveState':'active','SubState':'running','Result':'success','NRestarts':'0','MainPID':'12','InvocationID':inv},{'ActiveState':'active'},{'ActiveState':'inactive','MainPID':'0'}]
        h.out.side_effect=['disabled','LISTEN pid=12']
        with patch.object(v,'properties',side_effect=props):self.assertEqual(v.observe(h,time.monotonic()+1),((12,inv),True))
        props[0]['NRestarts']='1'
        with patch.object(v,'properties',side_effect=props),self.assertRaisesRegex(ValueError,'CADDY_NOT_RUNNING'):v.observe(h,time.monotonic()+1)
    def test_observe_expired_deadline(self):
        h=Mock()
        with self.assertRaisesRegex(ValueError,'READINESS_TIMEOUT'):v.observe(h,time.monotonic()-1)
        h.out.assert_not_called()
    def test_real_delayed_tls_listener(self):
        # Real localhost TLS server with a temporary trusted certificate; no external traffic.
        with tempfile.TemporaryDirectory() as t:
            cert=P(t)/'cert.pem'; key=P(t)/'key.pem'
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost'],check=True,capture_output=True)
            server=socket.socket(); server.bind(('127.0.0.1',0)); port=server.getsockname()[1]; server.settimeout(3); errors=[]; received=[]
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(cert,key)
            def serve():
                try:
                    time.sleep(.15); server.listen(1); conn,_=server.accept()
                    with ctx.wrap_socket(conn,server_side=True) as tls:
                        received.append(tls.recv(8192)); tls.sendall(b'HTTP/1.1 401 Unauthorized\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
                except BaseException as e: errors.append(e)
                finally: server.close()
            thread=threading.Thread(target=serve); thread.start(); trace={}
            try:
                with patch.dict(os.environ,{'SSL_CERT_FILE':str(cert)}):
                    v.wait_ready(lambda d:((1,'id'),True),lambda left:v.probe('localhost',left,port),trace,2,.02)
            finally: thread.join(4)
            self.assertFalse(errors); self.assertGreater(trace['refusals'],0); self.assertIn(b'GET /api/v1/health',received[0]); self.assertEqual(trace['stage'],'READY'); self.assertGreaterEqual(trace['elapsed_ms'],100)

class Binding(unittest.TestCase):
    def test_aggregate(self):
        with tempfile.TemporaryDirectory() as t:
            f=v.load(); p=P(t); (p/'caddy').mkdir();(p/'caddy/autosave.json').write_text('{}');meta,total=f.tls_inventory(p);self.assertEqual(v.aggregate(meta,p),total)
            bad={k:list(x) for k,x in meta.items()};bad[f.AUTO][5]+=1; self.assertNotEqual(v.aggregate(bad,p),total)
    def test_prior_failure_contract(self):
        f=v.load(); h=types.SimpleNamespace(PIN='p',TREE='t'); m=dict(schema='ytr_w03_f_resume_v1',candidate_commit='p',candidate_tree='t',original_manifest_sha256=f.MANIFEST_SHA,before_sha256=f.BEFORE_SHA,status='W03_F_RESUME_BLOCKED_REVIEW_REQUIRED',checks={},steps=['F_RESUME_INTENT','F_INGRESS_INTENT','STOPPED_REVIEW_NO_RETRY'],errors=[{'type':'ConnectionRefusedError','code':'REVIEW_REQUIRED'}],failure_ingress_stopped=True,failure_live_off_verified=True,live_execution_authorized=False,tls_review=dict(autosave_matches_fenced_config=True,adapted_delta_bytes=156,saved_bytes=1512,historical_file_level_parity_proven=False),**dict.fromkeys(f.ZERO,0));v.prior_contract(f,h,m)
        for change in ({'agy_executions':1},{'checks':{'F10':True}},{'errors':[]},{'failure_ingress_stopped':False},{'tls_review':{}}):
            with self.assertRaises(ValueError):v.prior_contract(f,h,dict(m,**change))
    def test_preflight_rebase_preserves_prior(self):
        with tempfile.TemporaryDirectory() as t:
            f=v.load(); root=P(t)/'tls';root.mkdir();(root/'caddy').mkdir();p=root/f.AUTO;p.write_text('{}');old,oldtotal=f.tls_inventory(root);os.utime(p,ns=(p.stat().st_atime_ns,p.stat().st_mtime_ns+1000000));new,newtotal=f.tls_inventory(root)
            hist=P(t)/'hist';prior=hist/'f-resume-v1';prior.mkdir(parents=True);m=prior/'recovery-manifest.json';m.write_text('{}');path=prior/'tls-stopped.json';path.write_text(json.dumps(old));path.chmod(0o600);original=path.read_bytes();h=Mock();h.HISTORY=hist;h.checked.return_value=m;h.plain.return_value=path;ctx=(None,)*9+(new,{})
            f.TLS_ROOT=root;f.TLS_STOPPED=oldtotal
            with patch.object(v,'OLD_TLS_SHA',oldtotal['inventory_sha256']),patch.object(v,'NEW_TLS_SHA',newtotal['inventory_sha256']),patch.object(v,'prior_contract'),patch.object(f,'stopped'),patch.object(f,'preflight',return_value=ctx):
                self.assertEqual(v.preflight(f,h),(ctx,hashlib.sha256(original).hexdigest()));self.assertEqual(f.TLS_STOPPED,newtotal);self.assertEqual(path.read_bytes(),original)
                (root/'caddy/extra').write_text('x')
                with self.assertRaisesRegex(ValueError,'CURRENT_TLS_AGGREGATE'):v.preflight(f,h)
    def test_mode_rejects_d_e(self):
        with patch.object(v.sys,'argv',['v','--apply-live-off']),patch.object(v.os,'geteuid',return_value=0),patch.object(v,'load') as load:
            with self.assertRaisesRegex(ValueError,'EXPLICIT_SCOPE'):v.main()
            load.assert_not_called()
    def test_plan_no_resume(self):
        with tempfile.TemporaryDirectory() as t,patch.object(v.sys,'argv',['v','--plan']),patch.object(v.os,'geteuid',return_value=0),patch.object(v,'load') as load,patch.object(v,'preflight',return_value=([{}],'sha')),patch.object(v,'resume') as resume,contextlib.redirect_stdout(io.StringIO()):
            load.return_value.load.return_value.HISTORY=P(t); self.assertEqual(v.main(),0);resume.assert_not_called();self.assertEqual(list(P(t).iterdir()),[])

class Flow(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=P(self.t.name);self.j=self.root/'f-resume-v2';self.j.mkdir();self.f=v.load();f=self.f;self.h=Mock();h=self.h;h.PIN='p';h.TREE='t';h.HISTORY=self.root;h.CONF=self.root/'conf';h.STATE=self.root/'state';h.WORKER='worker';h.WEB='web';h.SOCK='socket';h.PROXY='caddy';h.CONF.write_text('live_enabled = false\n');self.cfg={'live_enabled':False};self.state={'domain':'fixture.invalid','owner':'fixture'};h.STATE.write_text(json.dumps(self.state));h.atomic.side_effect=lambda p,b:p.write_bytes(b);h.jbytes.side_effect=lambda x:json.dumps(x).encode();h.out.side_effect=lambda *a,**k:'inactive' if 'ActiveState' in a else '';h.disabled.return_value=True
        self.meta={f.AUTO:['root',f.AUTO,1,1,1,7,0,1]};self.total={'entries':1};self.before={k:1 for k in f.KEYS};self.before['tls_metadata']=0;self.before['exports']=[];self.final=dict(self.before,config={'pin':'p','tree':'t','off':True},tls_metadata=self.total);h.snapshot.return_value=self.final;self.ctx=(None,None,None,None,{},self.before,self.cfg,self.state,{},self.meta,{'saved_bytes':7})
        for obj,k,value in [(f,'stopped',None),(f,'tls_inventory',(self.meta,self.total)),(f,'saved_config',7),(f,'bindings',None),(f,'live_checks',None),(v,'wait_ready',(1,'id')),(v,'observe',((1,'id'),True))]:
            q=patch.object(obj,k,return_value=value);q.start();self.addCleanup(q.stop)
    def run_f(self):
        with contextlib.redirect_stdout(io.StringIO()):rc=v.resume(self.f,self.h,self.ctx,'a'*64,'fixture',self.j)
        return rc,json.loads((self.j/'recovery-manifest.json').read_bytes())
    def test_success(self):
        rc,o=self.run_f();self.assertEqual(rc,0);self.assertEqual(set(o['checks']),{f'F{i:02d}' for i in range(1,13)});self.assertEqual(o['status'],v.SUCCESS);self.assertIn('INGRESS_READY',o['steps']);self.assertEqual([c.args for c in self.h.run.call_args_list],[('systemctl','enable','--now','socket'),('systemctl','enable','--now','caddy')]);self.h.transition.assert_not_called();self.h.replace.assert_not_called()
    def test_readiness_failure_no_web(self):
        v.wait_ready.side_effect=ValueError('READINESS_TIMEOUT');rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['errors'][0]['stage'],'READINESS');self.h.web_accept.assert_not_called();self.assertTrue(o['failure_ingress_stopped']);self.assertEqual([c.args for c in self.h.run.call_args_list][-3:],[('systemctl','disable','--now','caddy'),('systemctl','disable','--now','socket'),('systemctl','stop','web')])
    def test_web_stage_failure(self):
        self.h.request.side_effect=ConnectionRefusedError();self.h.web_accept.side_effect=lambda *args:self.h.request('fixture','fixture','/api/v1/health',401);rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['web_stage'],'AUTH_REQUIRED');self.assertEqual(o['errors'][0]['code'],'CONNECTION_REFUSED');self.h.web_accept.assert_called_once()
    def test_preservation_failure(self):
        self.h.snapshot.return_value=dict(self.final,db=9);rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['preservation_differences'],['db']);self.assertTrue((self.j/'observed.json').exists());self.assertNotIn('F07',o['checks'])
    def test_final_identity_change(self):
        v.observe.return_value=((2,'other'),True);rc,o=self.run_f();self.assertEqual(rc,2);self.assertEqual(o['errors'][0]['code'],'CADDY_IDENTITY_DRIFT');self.assertNotIn('F11',o['checks'])
    def test_pre_start_drift(self):
        self.f.tls_inventory.return_value=({},self.total);rc,o=self.run_f();self.assertEqual(rc,2);self.h.run.assert_not_called()

if __name__=='__main__':unittest.main()
