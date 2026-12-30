#!/usr/bin/env python3
"""Bounded reviewed identity rebase for W03 D/E/F; no historical rewrite."""
import copy, datetime, hashlib, importlib.util, json, os, pathlib, re, stat, sys
P = pathlib.Path
HERE = P(__file__).resolve().parent
V1_SHA = '4e8f1b1810a271efe239fa2781f52f7985893126c6fd1cfa7050424c883fbb8a'
REVIEW = P('/tmp/ytr-v2-w03-a-20261230T001108_748598Z.json')
REVIEW_SHA = 'abefdb4dd8ec38384e0b1d38764e66ce595f01de3f1388a89b20ae6760c68112'
UNITS = ('ytr-web.service','ytr-web.socket','ytr-web-worker.service','ytr-caddy.service','fail2ban.service')
WORKER = UNITS[2]
REVIEWED = dict(zip(UNITS, (
    (35187,'1ccd3b0678be41ce847013f6a62b660c','5f70c7604646ffa1db257a50169258e9829ed2657f2f9f72c54a72a02409bcec'),
    (None,'f964a9a2fa2f48b785b5980517d6d54c','44720d682ee9b66a638aa9dd5f6f2d15695f26361d5ea2ae43a796ecf3c22dde'),
    (35152,'58451a3802b646bd8c7b91a929695d57','9c8003f45c510e89c2fc0c360bdd2aedfc1004c27c5c4e206a25e41b4e53e8ce'),
    (14596,'d0e67bcf199845a9a8ee00e0daa660ea','408225506204e6ba1300182fafbeb45813e0efa86c9b8c321ab9a0cea9a65ad1'),
    (35179,'6b090f30d26647f2a0a9303e8a985364','c989eee188317a3a6d77e92ec6f6abf943e1c48d5cd480b1ce19fdd676defc43'),
)))
FAILED = {'historical_worker_identity_match','historical_w08_binding'}
STABLE = {'db','ledger','protected','processes','unit_identity'}
STATIC = ('db_before','ledger_before','existing_exports','app_git','engine_git','web_git','installation','dependencies','systemd_support')
BINDING = 'activation_worker_invocation_match'
DYNAMIC = {'MainPID','InvocationID','execstart_digest','effective_properties_digest','unit_dependencies','cgroup'}

def need(ok, code):
    if not ok: raise ValueError(code)

def checked(path, sha):
    p=P(path); st=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o022,'SOURCE_IDENTITY')
    need(hashlib.sha256(p.read_bytes()).hexdigest()==sha,'SOURCE_DIGEST'); return p

def load(path,sha):
    spec=importlib.util.spec_from_file_location('_def_v1',checked(path,sha)); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def validate(o, check_keys):
    need(o['schema']=='ytr_v2_w03_a_readonly_v2' and o['scope']=='LOCAL_READONLY_NOT_TRANSITION' and o['status']=='W03_A_PARTIAL_OR_DRIFT_REVIEW_REQUIRED','REBASE_REPORT_SCOPE')
    need((o['candidate_commit'],o['candidate_tree'])==('717208b9ae189e40749a9dd058bc0797d73b4230','f2b3d989b31b8dea359fc1b9f8b77f29465f77f7'),'REBASE_REPORT_PIN')
    need(set(o['checks'])==check_keys and len(check_keys)==17 and all(type(x) is bool for x in o['checks'].values()) and {k for k,x in o['checks'].items() if not x}==FAILED,'REBASE_CHECKS')
    need(set(o['stable'])==STABLE and all(x is True for x in o['stable'].values()) and o['errors']==[],'REBASE_STABILITY')
    need(o['transition_authorized'] is False and all(type(o[k]) is int and o[k]==0 for k in ('provider_requests_by_launcher','service_changes_by_launcher','db_writes_by_launcher','real_credential_operations')),'REBASE_SCOPE')
    need(o['processes_before']==o['processes_after']=={},'REBASE_PROVIDER_PROCESS')
    need(o['protected_before']==o['protected_after'] and o['db_before']==o['db_after'] and o['ledger_before']==o['ledger_after'],'REBASE_INTERNAL_PARITY')
    for name in UNITS:
        u=o['units_before'][name]; after=o['units_after'][name]
        need((u['MainPID'],u['InvocationID'],u['effective_properties_digest'])==REVIEWED[name],'REVIEWED_UNIT_CHANGED')
        need(all(u.get(k)==after.get(k) for k in ('MainPID','InvocationID','NRestarts','ActiveState','SubState','unit_files','effective_properties_digest')),'REBASE_UNIT_UNSTABLE')
        need(u['ActiveState']=='active' and u['LoadState']=='loaded','REBASE_UNIT_INACTIVE')
    w=o['units_before'][WORKER]; need(w['SubState']=='running' and w['cgroup']['cgroup.procs']==1 and o['units_after'][WORKER]['cgroup']['cgroup.procs']==1 and o['worker_probe']['pid']==w['MainPID'],'REBASE_WORKER_IDLE')

def static_unit(u): return {k:v for k,v in u.items() if k not in DYNAMIC}
def deps(u): return {k:sorted(set(v)) for k,v in u['unit_dependencies'].items()}
def limits(u): return {k:u.get('cgroup',{}).get(k) for k in ('memory.max','memory.swap.max','cgroup.procs')}

def historical_parity(old,new):
    need(all(old[k]==new[k] for k in STATIC),'REBASE_STATIC_DRIFT')
    a,b=(copy.deepcopy(x['protected_before']) for x in (old,new))
    need(a['evidence']['bindings'].pop(BINDING) is True and b['evidence']['bindings'].pop(BINDING) is False,'REBASE_W08_BINDING')
    need(a==b,'REBASE_PROTECTED_DRIFT')
    a,b=(dict(x['worker_probe']) for x in (old,new)); a.pop('pid'); b.pop('pid'); need(a==b,'REBASE_WORKER_PROBE_DRIFT')
    for name in UNITS:
        a,b=(x['units_before'][name] for x in (old,new))
        need(static_unit(a)==static_unit(b) and deps(a)==deps(b) and limits(a)==limits(b),'REBASE_UNIT_STATIC_DRIFT')
    need(old['units_before']['socket']==new['units_before']['socket'],'REBASE_SOCKET_DRIFT')

def strict_current(v,review,fresh):
    v.parity(review,fresh)
    for name in UNITS:
        a,b=(x['units_before'][name] for x in (review,fresh))
        need({k:x for k,x in a.items() if k!='cgroup'}=={k:x for k,x in b.items() if k!='cgroup'} and limits(a)==limits(b),'REVIEWED_UNIT_CHANGED')
    need(review['units_before']['socket']==fresh['units_before']['socket'],'REBASE_SOCKET_DRIFT')

def bind(h):
    original=h.preflight
    def preflight(a,v,d,r):
        old=v.accepted(h.checked(v.REPORT,v.REPORT_SHA)); keys=set(old['checks'])
        review=json.loads(checked(REVIEW,REVIEW_SHA).read_bytes()); validate(review,keys); historical_parity(old,review)
        def snapshot(path):
            stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
            p=P('/tmp')/('ytr-v2-w03-a-'+stamp+'.json')
            cp=v.run(['unshare','--mount','--net','--propagation','private','--','bash','-c',v.SNAP,'snapshot',path,p],timeout=900,check=False)
            need(cp.returncode==2,'REBASE_A_RETURN_CODE')
            sha=v.sha(p); fresh=json.loads(h.checked(p,sha).read_bytes()); validate(fresh,keys); strict_current(v,review,fresh)
            return fresh,{'path':str(p),'sha256':sha,'reviewed_rebase_sha256':REVIEW_SHA}
        class HistoricalView:
            def __getattr__(self,name): return getattr(v,name)
            def snapshot(self,path): return snapshot(path)
            def parity(self,old,fresh): historical_parity(old,fresh)
        fresh,ref=original(a,HistoricalView(),d,r)
        # Only after successful preflight; v.parity remains the original exact
        # fresh-to-fresh comparator used just before any service changes.
        v.snapshot=snapshot
        return fresh,ref
    h.preflight=preflight
    return h

def main():
    need(os.geteuid()==0 and sys.argv[1:] in (['--plan'],['--apply-live-off']),'EXPLICIT_SCOPE')
    h=bind(load(HERE/'ytr-v2-w03-def-v1.py',V1_SHA))
    return h.main(sys.argv[1])

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        code=str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}',str(e)) else 'REVIEW_REQUIRED'
        print('W03_DEF_REBASE_BLOCKED:'+type(e).__name__+':'+code,file=sys.stderr); sys.exit(2)
