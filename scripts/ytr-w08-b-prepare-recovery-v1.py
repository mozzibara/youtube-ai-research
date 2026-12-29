#!/usr/bin/env python3
"""Explicit one-shot preparation recovery of the existing failed slot, never AGY approval."""
import datetime, hashlib, importlib.util, json, os, pathlib, pwd, re, sqlite3, stat, sys, tomllib
P=pathlib.Path
D_PATH=P('/tmp/ytr-w07-recovery-v2.weEn9nvX/ytr-w07-readonly-diagnostic-v1.py')
PREFIX=P('/tmp/ytr-w08-b-local-prefix.YzYaVYTj/ytr-w08-b-local-prefix-v1.py')
A=P('/tmp/ytr-w08-a-v2-20261229T054122Z.json')
BASE=P('/tmp/ytr-w07-20261229T024336Z.json')
W07=P('/tmp/ytr-w07-recovery-v2-20261229T042043Z.json')
REPAIR=P('/tmp/ytr-w08-b-index-repair-20261229T070513Z.json')
INDEX=P('/srv/ytr/app/.git/worktrees/engine/index')
CONTROL=P('/srv/ytr/web-releases/w07-v1-control')
MARK=CONTROL/'w08-b-prepare-recovery-v1.attempt.json'
TABLES=('jobs','approvals','usage_snapshots','job_events','artifacts')
EVENT='OWNER_PREPARE_RECOVERY_V1'

def need(ok,code):
    if not ok: raise RuntimeError(code)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def jd(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
def fixed(p,h):
    need(p.resolve()==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o077 and sha(p)==h,'PINNED_EVIDENCE')
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read_tables(c):
    return {t:[list(r) for r in c.execute('SELECT * FROM '+t+' ORDER BY '+('job_id' if t in ('approvals','artifacts') else 'id'))] for t in TABLES}
def rows_hash(rows):
    return hashlib.sha256(b''.join(json.dumps(r,separators=(',',':'),ensure_ascii=True).encode()+b'\n' for r in rows)).hexdigest()
def schema_hash(c):
    return jd([list(r) for r in c.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name')])
def record(p,obj):
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f:
        json.dump(obj,f,indent=2,ensure_ascii=True);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)

def recover(db,expected,video,mark,precommit=lambda:None,receipt=None):
    """Lock, verify exact DB, reserve durable attempt, mutate only one row + one event."""
    need(not mark.exists() and not mark.is_symlink(),'RECOVERY_ALREADY_RESERVED')
    c=sqlite3.connect(db.as_uri()+'?mode=rw',uri=True,timeout=10,isolation_level=None)
    c.row_factory=sqlite3.Row
    committed=False
    try:
        c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA synchronous=FULL');c.execute('BEGIN IMMEDIATE')
        need(c.execute('PRAGMA journal_mode').fetchone()[0]=='delete','JOURNAL_MODE_CHANGED')
        need(schema_hash(c)==expected['schema_sha256'],'SCHEMA_CHANGED')
        before=read_tables(c)
        need({k:len(v) for k,v in before.items()}==expected['table_counts'] and {k:rows_hash(v) for k,v in before.items()}==expected['table_row_sha256'],'DB_CHANGED')
        need(not c.execute('PRAGMA foreign_key_check').fetchall() and c.execute('PRAGMA quick_check(1)').fetchone()[0]=='ok','DB_INTEGRITY')
        alljobs=[dict(r) for r in c.execute('SELECT * FROM jobs ORDER BY id')]
        matches=[r for r in alljobs if r['video_id']==video]
        need(len(matches)==1,'SLOT_ROW_COUNT');job=matches[0];key=job['id']
        need(job['url']=='https://www.youtube.com/watch?v='+video and job['state']=='BLOCKED' and job['error']=='OPERATION_STOPPED_NO_RETRY' and job['attempts']==job['frames']==0 and all(job[k] is None for k in ('ytr_job_id','plan','plan_sha256','result','current_chunk')),'FAILED_ROW_CHANGED')
        need(len(alljobs)==2 and all(r['state']=='REVIEW_REQUIRED' and r['error']!='INTERRUPTED_NO_REPLAY' and r['attempts']==r['frames']==0 for r in alljobs if r['id']!=key),'OTHER_JOB_UNSAFE')
        need(not before['approvals'] and not any(r[0]==key for r in before['artifacts']),'APPROVAL_OR_ARTIFACT_EXISTS')
        events=[dict(r) for r in c.execute('SELECT * FROM job_events WHERE job_id=? ORDER BY id',(key,))]
        need([(r['stage'],r['event_code']) for r in events]==[('QUEUED_PREPARE','SUBMITTED'),('PREPARING','CLAIMED'),('BLOCKED','STATE_UPDATED')],'FAILURE_EVENTS_CHANGED')
        precommit()
        stamp=now()
        record(mark,{'scope':'YTR-W08-B-PREPARE-RECOVERY-V1','reserved_at':stamp,'failed_job':job,'failed_events':events,'database_before':expected,'note':'Reservation is consumed even if transaction fails. Do not repeat.'})
        if receipt is not None: receipt['attempt_marker_created']=True
        n=c.execute("UPDATE jobs SET state='QUEUED_PREPARE',error=NULL,updated_at=? WHERE id=? AND state='BLOCKED' AND error='OPERATION_STOPPED_NO_RETRY' AND attempts=0 AND frames=0",(stamp,key)).rowcount
        need(n==1,'STATE_CHANGED')
        c.execute('INSERT INTO job_events(job_id,stage,event_code,created_at) VALUES(?,?,?,?)',(key,'QUEUED_PREPARE',EVENT,stamp))
        after=read_tables(c)
        need(all(after[t]==before[t] for t in ('approvals','usage_snapshots','artifacts')) and after['job_events'][:-1]==before['job_events'] and len(after['job_events'])==len(before['job_events'])+1,'OTHER_ROWS_CHANGED')
        actual=[dict(r) for r in c.execute('SELECT * FROM jobs ORDER BY id')]
        wanted=[dict(r,state='QUEUED_PREPARE',error=None,updated_at=stamp) if r['id']==key else r for r in alljobs]
        need(actual==wanted and after['job_events'][-1][1:]==[key,'QUEUED_PREPARE',EVENT,stamp],'UNEXPECTED_MUTATION')
        need(not c.execute('PRAGMA foreign_key_check').fetchall(),'FOREIGN_KEYS')
        result={'failed_job_sha256':jd(job),'failed_events_sha256':jd(events),'queued_job_sha256':jd(next(r for r in actual if r['id']==key)),'committed_table_counts':{k:len(v) for k,v in after.items()},'committed_table_row_sha256':{k:rows_hash(v) for k,v in after.items()},'historical_rows_preserved':True,'failed_events_preserved':True,'queued_state':'QUEUED_PREPARE','recovery_event':EVENT,'committed_at_utc':stamp}
        if receipt is not None: receipt['commit_attempted']=True
        c.commit();committed=True
        if receipt is not None: receipt['commit_returned_success']=True
        return result
    except BaseException:
        if not committed: c.rollback()
        raise
    finally: c.close()

def main(out):
    need(os.geteuid()==0,'ROOT_REQUIRED')
    need(os.readlink('/proc/self/ns/net')!=os.readlink('/proc/1/ns/net'),'NETWORK_ISOLATION_REQUIRED')
    os.environ['GIT_OPTIONAL_LOCKS']='0'
    for p,h in ((D_PATH,'101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'),(PREFIX,'a9372dab3a6195e02abfd6636b5a8fb4d45a2d392a8962bffa69ef47dadb90a8'),(A,'bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3'),(BASE,'9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a'),(W07,'5357921903c4813f286ede7a4a7a535b9c514246148343d8b9b228d6270973df'),(REPAIR,'48a9a29420b0f2a619840850b8c9b3483e5d8d02d7a517adb60fc868d29aac64')): fixed(p,h)
    D=load('recovery_diag',D_PATH);PF=load('recovery_prefix',PREFIX)
    a=D.obj(A);base=D.obj(BASE);w07=D.obj(W07);repair=D.obj(REPAIR)
    need(repair['status']=='W08_B_INDEX_PERMISSION_REPAIR_PASS_BLOCKED_JOB_PRESERVED' and repair['index_content_identical'] and repair['protected_snapshot_identical'] and repair['blocked_job_preserved'] and repair['program_attempts']==repair['prompt_frames']==0,'REPAIR_BINDING')
    need(CONTROL.resolve()==CONTROL and CONTROL.is_dir() and CONTROL.stat().st_uid==0 and not CONTROL.stat().st_mode&0o022,'MARKER_PARENT_UNSAFE')
    need(not MARK.exists() and not MARK.is_symlink(),'RECOVERY_ALREADY_RESERVED')
    def index_check():
        s=INDEX.lstat(); old=repair['index_after']
        need(INDEX.resolve()==INDEX and stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_nlink,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(old['dev'],old['ino'],old['size'],old['mtime_ns'],1,0,pwd.getpwnam('ytr').pw_gid,0o640) and sha(INDEX)==old['sha256'],'INDEX_CHANGED')
    expected=dict(a['database'],table_counts=dict(a['database']['table_counts'],jobs=2,job_events=7),table_row_sha256=dict(a['database']['table_row_sha256'],jobs='6a881e1d921ebb30e26f2d491ca3162237a94f54cde758ac66f43cfa6046fbb4',job_events='334f89330dabfaefcb22556e3d40f4c6217f66cfbb26785aa6e2b1c73ce99409'),state_counts={'REVIEW_REQUIRED':1,'BLOCKED':1},slot_rows=[{'state':'BLOCKED','attempts':0,'frames':0,'result_present':False,'approval_exists':False}])
    need(jd(expected)==repair['db_sha256']=='a7a8306d566454b43bb884e63b9aeb576a4990a835207a812da8d51036d7a60e','DB_EVIDENCE_BINDING')
    db,rows=D.db_snapshot(True);need(db==expected,'DB_CHANGED')
    need(D.exports(rows)==a['historical_exports'] and D.ledgers()==a['ledger'] and not D.process_counts(),'LEDGER_EXPORT_PROCESS_CHANGED')
    need(D.files()==base['protected_files'] and D.evidence()==base['operational_evidence'] and D.install()==base['installation'],'PROTECTED_ASSET_CHANGED')
    for name in ('app','engine'): need(D.git_info(D.ROOT/name)==base[name+'_git'],'APP_ENGINE_PIN_CHANGED')
    web=D.git_info(P('/srv/ytr/web-releases/ci479-2f047e502943'))
    need(web['clean'] and (web['commit'],web['tree'])==('2f047e5029431da899947859e02b29b59d04b7c4','a43410d2cedd0306152dc19a130c1616d593c9e1'),'WEB_PIN_CHANGED')
    def units_check():
        units=D.units(); old=w07['after']['units']
        for name in ('ytr-web.service','ytr-web-worker.service','ytr-web.socket','ytr-caddy.service','fail2ban.service'):
            u=units[name];v=old[name]
            need(all(u.get(k)==v.get(k) for k in ('MainPID','InvocationID','NRestarts','ActiveState','SubState','unit_files','dropin_count','process_exe_sha256')) and {k:sorted(x) for k,x in u['unit_dependencies'].items()}=={k:sorted(x) for k,x in v['unit_dependencies'].items()},'SERVICE_CHANGED')
        w=units['ytr-web-worker.service'];need(all(w.get(k)==repair['worker'].get(k) for k in ('MainPID','InvocationID','NRestarts','effective_properties_digest','execstart_digest')),'WORKER_CHANGED')
    index_check();units_check()
    cfg=tomllib.loads(D.plain(D.ETC/'web.toml').read_text());video=D.obj(D.REPORT/'activation.json')['video_id']
    need(D.VID.fullmatch(video) and cfg['acceptance_video_id']==video and cfg['live_enabled'] is True and cfg['max_attempts']==1 and cfg['max_duration_s']==300 and cfg['media_retention']=='export_only','SLOT_CONFIG_CHANGED')
    pr={};PF.main(pr);p=pr['probe'];need(pr['status']=='COLLECTED_REVIEW_REQUIRED' and pr['probe_exit_code']==0 and pr['database_and_ledger_stable'] and p['status']=='LOCAL_PREFIX_PASS_STOP_BEFORE_METADATA' and p['metadata_called'] is False and all(s['pass'] for s in p['steps']) and [(x['step'],x['returncode']) for x in p['git_calls']]==[('head',0),('tree',0),('status',0)] and p['git_calls'][-1]['stdout_empty'],'PREFIX_NOT_PASS')
    out['prefix']=p
    def final_guard():
        index_check();units_check();need(D.ledgers()==a['ledger'] and not D.process_counts() and D.files()==base['protected_files'] and D.evidence()==base['operational_evidence'],'FINAL_GUARD_CHANGED')
    # No post-commit parity check: the unchanged Worker may claim immediately.
    out['transaction']=recover(D.plain(D.DATA/'web.sqlite3'),expected,video,MARK,final_guard,out)
    out['status']='W08_B_PREPARE_RECOVERY_QUEUED_ONCE'

if __name__=='__main__':
    target=P(sys.argv[1]);need(target.parent==P('/tmp') and re.fullmatch(r'ytr-w08-b-prepare-recovery-[0-9]{8}T[0-9]{6}Z[.]json',target.name),'OUTPUT_PATH')
    out={'schema':'ytr_w08_b_prepare_recovery_v1','scope':'EXISTING_SLOT_PREPARE_ONLY','timestamp_utc':now(),'provider_calls_by_launcher':0,'metadata_requests_by_launcher':0,'new_jobs_by_launcher':0,'new_approvals_by_launcher':0,'agy_authorized':False,'worker_restart_commands':0,'attempt_marker_created':False,'commit_attempted':False,'commit_returned_success':False}
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f:
        try: main(out)
        except BaseException as exc:
            s=str(exc);out.update(status='BLOCKED_OR_COMMIT_UNCERTAIN_REVIEW_REQUIRED',error=s if re.fullmatch(r'[A-Z0-9_]+',s) else type(exc).__name__)
        json.dump(out,f,indent=2,ensure_ascii=True);f.write('\n');f.flush();os.fsync(f.fileno())
    print(out['status']);sys.exit(0 if out['status']=='W08_B_PREPARE_RECOVERY_QUEUED_ONCE' else 2)
