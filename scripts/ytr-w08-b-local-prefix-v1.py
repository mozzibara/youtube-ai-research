#!/usr/bin/env python3
"""Inspect only the original pre-metadata methods in the Worker mount namespace."""
import hashlib, importlib.util, json, os, pathlib, pwd, re, subprocess, sys
P=pathlib.Path
D=P('/tmp/ytr-w07-recovery-v2.weEn9nvX/ytr-w07-readonly-diagnostic-v1.py')
A=P('/tmp/ytr-w08-a-v2-20261229T054122Z.json')
F=P('/tmp/ytr-w08-b-preplan-20261229T062620Z.json')
CHILD=r'''
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0,'/srv/ytr/app')
from ytresearch.web.config import load
from ytresearch.web.engine import Engine,normalize
out={'steps':[],'git_calls':[],'metadata_called':False}
def error(e):
    s=str(e)
    return {'type':type(e).__name__,'code':s if re.fullmatch(r'[A-Z0-9_]+',s) else None,'errno':getattr(e,'errno',None)}
def step(name,fn):
    start=time.monotonic()
    try:
        v=fn();out['steps'].append({'name':name,'pass':True,'ms':round((time.monotonic()-start)*1000,3)});return v
    except Exception as e:
        out['steps'].append({'name':name,'pass':False,'ms':round((time.monotonic()-start)*1000,3),'error':error(e)});raise
# No socket use, mutation or subprocess except exact local git inspection.
git=shutil.which('git')
allowed=[(git,'-C','/srv/ytr/engine',*x) for x in (('rev-parse','HEAD'),('rev-parse','HEAD^{tree}'),('status','--porcelain','--untracked-files=all'))]
real_run=subprocess.run
def guarded(args,*a,**kw):
    if tuple(args) not in allowed: raise RuntimeError('NON_GIT_CHILD_FORBIDDEN')
    label=('head','tree','status')[allowed.index(tuple(args))]
    try:
        r=real_run(args,*a,**kw);s=r.stderr.decode('utf-8','replace').lower()
        out['git_calls'].append({'step':label,'returncode':r.returncode,'stdout_empty':not r.stdout.strip(),'hints':[k for k,v in {'DUBIOUS_OWNERSHIP':'dubious ownership','READ_ONLY_FS':'read-only file system','PERMISSION':'permission denied','INDEX_LOCK':'index.lock','NOT_REPOSITORY':'not a git repository','ACCESS':'unable to access'}.items() if v in s]});return r
    except Exception as e:
        out['git_calls'].append({'step':label,'error':error(e)});raise
subprocess.run=guarded
def audit(event,args):
    if event.startswith('socket.') or event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.chmod','os.chown','os.link','os.symlink','os.system','os.exec'):
        raise RuntimeError('MUTATION_OR_NETWORK_FORBIDDEN')
    if event=='open' and len(args)>2 and isinstance(args[2],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
        raise RuntimeError('WRITE_FORBIDDEN')
    if event=='subprocess.Popen' and tuple(args[1]) not in allowed:
        raise RuntimeError('NON_GIT_CHILD_FORBIDDEN')
sys.addaudithook(audit)
try:
    cfg=step('load',load)
    e=Engine(cfg)
    video=cfg.acceptance_video_id
    url='https://www.youtube.com/watch?v='+video
    def url_check():
        if normalize(url)!=(video,url): raise ValueError('URL_CHANGED')
    step('normalize',url_check)
    prior=step('existing',lambda:e.existing(video))
    out['existing_match']=prior is not None
    if prior is not None: raise RuntimeError('UNEXPECTED_EXISTING_MATCH')
    step('require_live',cfg.require_live)
    step('low_resource_guard',e.low_resource_guard)
    step('pin',e.pin)
    out['status']='LOCAL_PREFIX_PASS_STOP_BEFORE_METADATA'
except Exception as e:
    out['status']='LOCAL_PREFIX_BLOCKED';out['error']=error(e)
print(json.dumps(out,ensure_ascii=True))
'''
def need(ok,code):
    if not ok: raise RuntimeError(code)
def fixed(p,h):
    need(p.is_file() and p.resolve()==p and p.stat().st_uid==0 and not p.stat().st_mode&0o077 and hashlib.sha256(p.read_bytes()).hexdigest()==h,'PINNED_EVIDENCE')
def main(out):
    need(os.geteuid()==0,'ROOT_REQUIRED')
    for p,h in ((D,'101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'),(A,'bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3'),(F,'79ce2762b41ad36265101d7fe0abc7149f51d29f5a2c1dea05e04a554d3a5452')): fixed(p,h)
    spec=importlib.util.spec_from_file_location('diag',D);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
    a=d.obj(A);f=d.obj(F)
    need(f['status']=='COLLECTED_REVIEW_REQUIRED' and f['prepare_elapsed_s']==0.013918 and f['canonical_url_match'],'PREPLAN_EVIDENCE')
    db=d.db_snapshot();expected=dict(a['database']['table_row_sha256'],jobs='6a881e1d921ebb30e26f2d491ca3162237a94f54cde758ac66f43cfa6046fbb4',job_events='334f89330dabfaefcb22556e3d40f4c6217f66cfbb26785aa6e2b1c73ce99409')
    need(db['table_row_sha256']==expected and db['slot_rows']==[{'state':'BLOCKED','attempts':0,'frames':0,'result_present':False,'approval_exists':False}] and db['open_jobs']==0,'DB_CHANGED')
    need(d.ledgers()==a['ledger'] and not d.process_counts(),'LEDGER_OR_PROCESS_CHANGED')
    before=d.units()['ytr-web-worker.service'];pid=before['MainPID'];need(pid==f['worker']['MainPID'] and before['InvocationID']==f['worker']['InvocationID'] and before['NRestarts']==0 and before['ActiveState']=='active','WORKER_CHANGED')
    for p in (d.ROOT/'app',d.ROOT/'engine'): need(d.git_info(p)['expected'] and d.git_info(p)['clean'],'PIN_CHANGED')
    user=pwd.getpwnam('ytr')
    env=['HOME=/var/lib/ytr','PATH=/var/lib/ytr/.local/bin:/var/lib/ytr/.deno/bin:/usr/local/bin:/usr/bin:/bin','YTR_WEB_CONFIG=/etc/ytr/web.toml','PYTHONDONTWRITEBYTECODE=1','AGY_CLI_DISABLE_AUTO_UPDATE=true','GIT_OPTIONAL_LOCKS=0','GIT_TERMINAL_PROMPT=0','GIT_CONFIG_COUNT=2','GIT_CONFIG_KEY_0=safe.directory','GIT_CONFIG_VALUE_0=/srv/ytr/app','GIT_CONFIG_KEY_1=safe.directory','GIT_CONFIG_VALUE_1=/srv/ytr/engine']
    cmd=['/usr/bin/nsenter','--target',str(pid),'--mount','--','/usr/bin/setpriv','--reuid='+str(user.pw_uid),'--regid='+str(user.pw_gid),'--init-groups','--no-new-privs','/usr/bin/env','-i',*env,'/srv/ytr/environments/web/bin/python','-I','-B','-c',CHILD]
    r=subprocess.run(cmd,cwd='/srv/ytr/app',stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=150,check=False)
    out['probe_exit_code']=r.returncode
    if r.returncode==0: out['probe']=json.loads(r.stdout)
    else: out['probe']={'status':'PROBE_PROCESS_FAILED','stderr_returned':False}
    after=d.units()['ytr-web-worker.service']
    need(all(after[k]==before[k] for k in ('MainPID','InvocationID','NRestarts','unit_files')) and d.db_snapshot()==db and d.ledgers()==a['ledger'] and not d.process_counts(),'CONCURRENT_CHANGE')
    out['database_and_ledger_stable']=True;out['status']='COLLECTED_REVIEW_REQUIRED'
if __name__=='__main__':
    target=P(sys.argv[1]);need(target.parent==P('/tmp') and re.fullmatch(r'ytr-w08-b-local-prefix-[0-9]{8}T[0-9]{6}Z[.]json',target.name),'OUTPUT_PATH')
    out={'schema':'ytr_w08_b_local_prefix_v1','scope':'READ_ONLY_CURRENT_WORKER_MOUNT_NAMESPACE','provider_calls':0,'metadata_requests':0,'new_downloads':0,'service_changes':0,'submission_authorized':False};rc=0
    try: main(out)
    except Exception as e:
        out.update(status='BLOCKED_REVIEW_REQUIRED',error=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]+',str(e)) else type(e).__name__);rc=2
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as handle:handle.write(json.dumps(out,indent=2,ensure_ascii=True)+'\n')
    print(out['status']);sys.exit(rc)
