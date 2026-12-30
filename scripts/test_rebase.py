import copy, importlib.util, pathlib, tempfile, unittest
from types import SimpleNamespace
from unittest.mock import patch
P=pathlib.Path
spec=importlib.util.spec_from_file_location('r',P(__file__).with_name('ytr-v2-w03-def-rebase-v1.py')); r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
KEYS=r.FAILED|{f'check{i}' for i in range(15)}

def reports():
    old={'schema':'ytr_v2_w03_a_readonly_v2','scope':'LOCAL_READONLY_NOT_TRANSITION','status':'W03_A_COLLECTED_REVIEW_REQUIRED','candidate_commit':'717208b9ae189e40749a9dd058bc0797d73b4230','candidate_tree':'f2b3d989b31b8dea359fc1b9f8b77f29465f77f7','checks':dict.fromkeys(KEYS,True),'stable':dict.fromkeys(r.STABLE,True),'errors':[],'transition_authorized':False,'provider_requests_by_launcher':0,'service_changes_by_launcher':0,'db_writes_by_launcher':0,'real_credential_operations':0,'processes_before':{},'processes_after':{}}
    old.update({k:{'fixture':True} for k in r.STATIC})
    old['protected_before']={'evidence':{'bindings':{r.BINDING:True,'operation_exists':False},'activation-runtime.json':{'sha256':'old'}},'research':{'digest':'same'}}
    old['worker_probe']={'pid':14651,'index':{'mode':'0o640','writable':False}}
    units={n:dict(MainPID=100+i if i!=1 else None,InvocationID='old'+str(i),effective_properties_digest='old',execstart_digest='old',ActiveState='active',SubState='running',LoadState='loaded',NRestarts=0 if i!=1 else None,unit_dependencies={'Wants':['b.service','a.service']},unit_files=[{'sha256':'same'}],cgroup={'cgroup.procs':1 if i!=1 else 0,'memory.max':'max','memory.swap.max':'max','memory.current':'old'}) for i,n in enumerate(r.UNITS)}
    units[r.WORKER]['MainPID']=14651; units['socket']={'mode':'0o660'}; old['units_before']=units
    new=copy.deepcopy(old); new['status']='W03_A_PARTIAL_OR_DRIFT_REVIEW_REQUIRED'; new['checks'].update(dict.fromkeys(r.FAILED,False)); new['protected_before']['evidence']['bindings'][r.BINDING]=False; new['worker_probe']['pid']=r.REVIEWED[r.WORKER][0]
    for name,(pid,inv,digest) in r.REVIEWED.items():
        new['units_before'][name].update(MainPID=pid,InvocationID=inv,effective_properties_digest=digest,execstart_digest='new',unit_dependencies={'Wants':['a.service','b.service']}); new['units_before'][name]['cgroup']['memory.current']='new'
    for o in (old,new):
        for k in ('db','ledger','protected','units'): o[k+'_after']=copy.deepcopy(o[k+'_before'])
    return old,new

class Rebase(unittest.TestCase):
    def setUp(self): self.old,self.new=reports()
    def test_reviewed_identity(self): r.validate(self.new,KEYS); r.historical_parity(self.old,self.new)
    def test_extra_failed_check(self): self.new['checks']['check0']=False; self.assertRaisesRegex(ValueError,'REBASE_CHECKS',r.validate,self.new,KEYS)
    def test_unstable(self): self.new['stable']['unit_identity']=False; self.assertRaisesRegex(ValueError,'REBASE_STABILITY',r.validate,self.new,KEYS)
    def test_unknown_identity(self): self.new['units_before'][r.WORKER]['MainPID']=2; self.assertRaisesRegex(ValueError,'REVIEWED_UNIT_CHANGED',r.validate,self.new,KEYS)
    def test_unknown_digest(self): self.new['units_before'][r.UNITS[3]]['effective_properties_digest']='unknown'; self.assertRaisesRegex(ValueError,'REVIEWED_UNIT_CHANGED',r.validate,self.new,KEYS)
    def test_protected_drift(self): self.new['protected_before']['evidence']['activation-runtime.json']['sha256']='changed'; self.assertRaisesRegex(ValueError,'REBASE_PROTECTED_DRIFT',r.historical_parity,self.old,self.new)
    def test_static_drift(self): self.new['db_before']={'changed':True}; self.assertRaisesRegex(ValueError,'REBASE_STATIC_DRIFT',r.historical_parity,self.old,self.new)
    def test_dependency_drift(self): self.new['units_before'][r.UNITS[0]]['unit_dependencies']['Wants'].append('bad.service'); self.assertRaisesRegex(ValueError,'REBASE_UNIT_STATIC_DRIFT',r.historical_parity,self.old,self.new)
    def test_unit_file_drift(self): self.new['units_before'][r.UNITS[0]]['unit_files'][0]['sha256']='changed'; self.assertRaisesRegex(ValueError,'REBASE_UNIT_STATIC_DRIFT',r.historical_parity,self.old,self.new)
    def test_cgroup_limit_drift(self): self.new['units_before'][r.WORKER]['cgroup']['memory.max']='1'; self.assertRaisesRegex(ValueError,'REBASE_UNIT_STATIC_DRIFT',r.historical_parity,self.old,self.new)
    def test_no_historical_rewrite(self): a,b=copy.deepcopy(self.old),copy.deepcopy(self.new); r.historical_parity(self.old,self.new); self.assertEqual((a,b),(self.old,self.new))
    def test_strict_current_comparator(self):
        called=[]; v=SimpleNamespace(parity=lambda a,b:called.append((a,b))); r.strict_current(v,self.new,copy.deepcopy(self.new)); self.assertEqual(len(called),1)
        changed=copy.deepcopy(self.new); changed['units_before'][r.UNITS[0]]['InvocationID']='different'; self.assertRaisesRegex(ValueError,'REVIEWED_UNIT_CHANGED',r.strict_current,v,self.new,changed)
    def test_provider_guard(self): self.new['processes_before']={'agy':1}; self.assertRaisesRegex(ValueError,'REBASE_PROVIDER_PROCESS',r.validate,self.new,KEYS)
    def test_same_run_binding(self):
        import json
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            p=P(tmp)/'review.json'; p.write_text(json.dumps(self.new)); fresh=p
            v=SimpleNamespace(REPORT=p,REPORT_SHA='sha',accepted=lambda p:self.old,SNAP='fixture',run=lambda *a,**k:SimpleNamespace(returncode=2),sha=lambda p:'fresh_sha',parity=Mock())
            def orig(a,proxy,d,x):
                report,ref=proxy.snapshot(p); proxy.parity(self.old,report); return report,ref
            h=SimpleNamespace(preflight=orig,checked=lambda p,s:fresh)
            strict=v.parity
            with patch.object(r,'checked',return_value=p):
                r.bind(h); report,ref=h.preflight(None,v,None,None); self.assertEqual(report,self.new); self.assertIs(v.parity,strict); self.assertEqual(ref['reviewed_rebase_sha256'],r.REVIEW_SHA); v.snapshot(p)
            self.assertEqual(strict.call_count,2)
    def test_scope(self):
        with patch.object(r.sys,'argv',['x','--activate']): self.assertRaisesRegex(ValueError,'EXPLICIT_SCOPE',r.main)
if __name__=='__main__': unittest.main()
