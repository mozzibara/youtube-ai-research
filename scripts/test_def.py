import importlib.util, json, os, pathlib, tempfile, subprocess, unittest
from unittest.mock import patch
P=pathlib.Path
spec=importlib.util.spec_from_file_location('h',P(__file__).with_name('ytr-v2-w03-def-v1.py')); h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)

def git(p,*args): return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.DEVNULL,text=True).strip()
def repo(p):
    p.mkdir(); git(p,'init','-q'); git(p,'config','user.name','fixture'); git(p,'config','user.email','fixture@example.invalid'); (p/'sample').write_text('one'); git(p,'add','sample'); git(p,'commit','-qm','one'); return git(p,'rev-parse','HEAD'),git(p,'rev-parse','HEAD^{tree}')
def inv(p):
    return {str(x.relative_to(p)):(x.stat().st_mode,x.stat().st_uid,x.stat().st_gid,h.digest(x)) for x in p.rglob('*') if x.is_file()}
class Test(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p=P(self.t.name)
    def test_local_copy_shallow_alternate(self):
        orig=self.p/'orig'; pin,tid=repo(orig); stage=self.p/'stage'; stage.mkdir();git(stage,'init','-q');(stage/'.git/objects/info/alternates').write_text(str(orig/'.git/objects')+'\n');(stage/'.git/shallow').write_text(pin+'\n');git(stage,'checkout','--detach',pin); before=inv(orig),inv(stage)
        dst=self.p/'dest'; h.copy_repo(stage,dst,pin,tid); self.assertEqual(before,(inv(orig),inv(stage))); self.assertFalse((dst/'.git/objects/info/alternates').exists()); orig.rename(self.p/'hidden1');stage.rename(self.p/'hidden2');h.tree(dst,pin,tid);h.git(dst,'fsck','--full','--no-reflogs')
    def test_bad_tree(self):
        p=self.p/'src';pin,tid=repo(p);dst=self.p/'dest';self.assertRaisesRegex(ValueError,'TREE_DRIFT',h.copy_repo,p,dst,pin,'0'*40);self.assertFalse(dst.exists())
    def test_move_repair(self):
        app=self.p/'app';engine=self.p/'engine';pin,tid=repo(app);git(app,'worktree','add','--detach',str(engine),pin); hist=self.p/'history';hist.mkdir(); oldmeta=(engine/'.git').read_bytes(); idx=P(git(engine,'rev-parse','--path-format=absolute','--git-path','index'));oldidx=h.digest(idx)
        h.archive_pair(app,engine,hist,pin,tid);self.assertEqual((hist/'engine.git.original').read_bytes(),oldmeta);self.assertEqual(h.digest(hist/'linked-metadata/index'),oldidx);h.tree(hist/'app',pin,tid);h.tree(hist/'engine',pin,tid)
        h.move(hist/'app',app);h.move(hist/'engine',engine);h.git(app,'worktree','repair',str(engine));h.tree(app,pin,tid);h.tree(engine,pin,tid)
    def test_new_index(self):
        app=self.p/'app';pin,tid=repo(app);engine=self.p/'engine'
        with patch.object(h,'PIN',pin),patch.object(h,'TREE',tid): h.install_engine(app,engine,65534)
        idx=P(git(engine,'rev-parse','--path-format=absolute','--git-path','index'));self.assertEqual(idx.stat().st_mode&0o777,0o640);self.assertEqual(idx.stat().st_gid,65534)
    def test_config(self):
        c={'live_enabled':True,'gate0_accepted':True,'acceptance_video_id':'history','engine_pin':'old','owner':'owner','origin':'https://example.com'};n=h.config_off(c);self.assertTrue(c['live_enabled']);self.assertFalse(n['live_enabled']);self.assertEqual(n['acceptance_video_id'],'');self.assertEqual(n['engine_pin'],'old');self.assertEqual(h.tomllib.loads(h.toml(n).decode()),n)
    def test_fence(self):
        raw=b'site {\n    reverse_proxy unix//run/ytr-web.sock {\n        header_up X-Key fixture\n    }\n}\n'; changed=h.fence(raw);self.assertIn(b'reverse_proxy @w03_read unix//run/ytr-web.sock',changed);self.assertIn(b'header_up X-Key fixture',changed);self.assertRaises(ValueError,h.fence,changed)
        ok={'routes':[{'match':[{'method':['GET','HEAD']}],'handle':[{'handler':'reverse_proxy'}]}]};self.assertTrue(h.fence_adapted(ok));self.assertFalse(h.fence_adapted({'routes':[{'handle':[{'handler':'reverse_proxy'}]}]}));self.assertFalse(h.fence_adapted({'routes':ok['routes']*2}))
    def test_replace(self):
        p=self.p/'config';p.write_bytes(b'old');p.chmod(0o640);h.replace(p,b'new');self.assertEqual(p.read_bytes(),b'new');self.assertEqual(p.stat().st_mode&0o777,0o640);q=self.p/'link';q.symlink_to(p);self.assertRaises(ValueError,h.replace,q,b'bad')
    def test_parity(self):
        keys=('db','db_sha256','ledger','exports','research','history','control','reports','dependencies','tls_metadata');a={k:1 for k in keys};a['reports']={'x':'MATCH'};a['protected']={'/other':'x',str(h.CONF):'old'};b=dict(a,protected={'/other':'x',str(h.CONF):'new'});h.parity(a,b);self.assertRaises(ValueError,h.parity,a,dict(b,db=2));self.assertRaises(ValueError,h.parity,a,dict(b,protected={'/other':'changed'}))
    def test_ingress_order(self):
        calls=[]
        with patch.object(h,'run',side_effect=lambda *a,**k:calls.append(a)),patch.object(h,'out',return_value='inactive'): h.stop_ingress()
        self.assertEqual(calls,[('systemctl','disable','--now',h.PROXY),('systemctl','disable','--now',h.SOCK),('systemctl','stop',h.WEB)])
    def test_web_get_only(self):
        calls=[];j={'id':'a'*8+'-'+'a'*4+'-'+'a'*4+'-'+'a'*4+'-'+'a'*12,'result':{'export':1}}
        def req(domain,token,path,status,method='GET',zip_binding=None):
            calls.append((path,method,status));return json.dumps({'live_config_enabled':False} if path.endswith('/health') else [j,{'result':None}] if '?limit' in path else j['result']).encode()
        with patch.object(h,'request',side_effect=req): self.assertTrue(h.web_accept('example.com','opaque',[{}]))
        self.assertEqual([x for x in calls if x[1]!='GET'],[('/api/v1/health','POST',405)])
    def test_scope(self):
        self.assertRaisesRegex(ValueError,'EXPLICIT_SCOPE',h.main,'--activate')
    def test_readonly_plan(self):
        with patch.object(h,'sources',return_value=(None,None,None,None)),patch.object(h,'preflight',return_value=({},{})),patch.object(h,'run') as run: self.assertEqual(h.main('--plan'),0);run.assert_not_called()

class Orchestration(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p=P(self.t.name); self.calls=[]
        self.paths={n:self.p/n.lower() for n in ('APP','ENGINE','REPORT','CONF','STATE','CADDY','DROP')}; self.paths['HISTORY']=self.p/'runtime-history/w08-closed'
        for n in ('APP','ENGINE','REPORT'): self.paths[n].mkdir()
        for n in ('CONF','STATE','CADDY','DROP'): self.paths[n].write_text('fixture')
        self.paths['CONF'].write_bytes(h.toml({'live_enabled':True}))
        self.paths['CADDY'].write_bytes(b'    reverse_proxy unix//run/ytr-web.sock {')
        self.patches=patch.multiple(h,**self.paths);self.patches.start();self.addCleanup(self.patches.stop)
        self.fresh={'db_before':{},'protected_before':{'db_file_sha256':'hash','research':{}},'ledger_before':{},'existing_exports':[],'units_before':{h.WORKER:{'MainPID':100,'InvocationID':'id'}}}
        self.before={'db':{},'db_sha256':'hash','ledger':{},'research':{},'exports':[],'units':{h.WORKER:{'MainPID':100,'InvocationID':'id','cgroup':{'cgroup.procs':1}}}}
        from types import SimpleNamespace
        self.v=SimpleNamespace(snapshot=lambda p:(self.fresh,{}),parity=lambda *a:None)
    def run_transition(self): return h.transition(None,self.v,None,None,self.fresh,{}, {'live_enabled':True},{},'example.com','token')
    def test_prepare_failure_never_stops(self):
        with patch.object(h,'copy_repo',side_effect=ValueError('TREE_DRIFT')),patch.object(h,'stop_ingress') as stop:
            self.assertEqual(self.run_transition(),2);stop.assert_not_called()
        o=json.loads((h.HISTORY/'transition-manifest.json').read_bytes());self.assertEqual(o['errors'][0]['phase'],'prepare');self.assertFalse(o['ingress_stop_attempted'])
    def test_idle_failure_never_stops_worker(self):
        with patch.object(h,'copy_repo'),patch.object(h,'out',return_value=json.dumps({'routes':[{'match':[{'method':['GET','HEAD']}],'handle':[{'handler':'reverse_proxy'}]}]})),patch.object(h,'stop_ingress') as stop,patch.object(h,'snapshot',return_value=dict(self.before,db={'drift':True})),patch.object(h,'run') as run:
            self.assertEqual(self.run_transition(),2);self.assertEqual(stop.call_count,2);run.assert_not_called()
        o=json.loads((h.HISTORY/'transition-manifest.json').read_bytes());self.assertEqual(o['errors'][0]['code'],'FINAL_IDLE_DRIFT');self.assertFalse(o['worker_stop_verified']);self.assertTrue(o['failure_ingress_stopped'])
    def test_after_worker_stop_failure_keeps_live_off(self):
        def output(*a,**k):
            if a[0]=='caddy': return json.dumps({'routes':[{'match':[{'method':['GET','HEAD']}],'handle':[{'handler':'reverse_proxy'}]}]})
            if a[1]=='is-enabled': return 'disabled'
            return 'inactive'
        def snapshot(*a):
            if len(self.calls): raise ValueError('TEST_AFTER_STOP')
            return self.before
        with patch.object(h,'copy_repo'),patch.object(h,'out',side_effect=output),patch.object(h,'stop_ingress') as stop,patch.object(h,'snapshot',side_effect=snapshot),patch.object(h,'run',side_effect=lambda *a,**kw:self.calls.append(a)):
            self.assertEqual(self.run_transition(),2);self.assertEqual(stop.call_count,2)
        o=json.loads((h.HISTORY/'transition-manifest.json').read_bytes());self.assertTrue(o['worker_stop_verified']);self.assertTrue(o['failure_live_off_verified']);self.assertFalse(h.tomllib.loads(h.CONF.read_text())['live_enabled']);self.assertEqual(self.calls,[('systemctl','disable','--now',h.WORKER)])

if __name__=='__main__':unittest.main()
