#!/usr/bin/env python3
"""One metadata-only observation, never a preparation retry or AGY request."""
import datetime, hashlib, importlib.util, json, math, os, pathlib, pwd, re, signal, sqlite3, stat, subprocess, sys, tempfile, time, tomllib
P=pathlib.Path
CONTROL=P('/srv/ytr/web-releases/w07-v1-control')
MARK=CONTROL/'w08-b-metadata-diagnostic-v1.attempt.json'
D_PATH=P('/tmp/ytr-w07-recovery-v2.weEn9nvX/ytr-w07-readonly-diagnostic-v1.py')
PREFIX=P('/tmp/ytr-w08-b-local-prefix.YzYaVYTj/ytr-w08-b-local-prefix-v1.py')
A=P('/tmp/ytr-w08-a-v2-20261229T054122Z.json')
BASE=P('/tmp/ytr-w07-20261229T024336Z.json')
W07=P('/tmp/ytr-w07-recovery-v2-20261229T042043Z.json')
REPAIR=P('/tmp/ytr-w08-b-index-repair-20261229T070513Z.json')
REC=P('/tmp/ytr-w08-b-prepare-recovery-20261229T072240Z.json')
FAIL=P('/tmp/ytr-w08-b-second-failure-20261229T073110Z.json')
INDEX=P('/srv/ytr/app/.git/worktrees/engine/index')
PYTHON='/srv/ytr/environments/engine/bin/python'
ENGINE='/srv/ytr/engine'
MAX_STDOUT=16*1024*1024
MAX_STDERR=1024*1024
OPTIONS=('-I','-B','-m','yt_dlp','--ignore-config','--no-cache-dir','--no-playlist','--skip-download','--dump-single-json','--no-warnings','--socket-timeout','30')
PATTERNS={
 'BOT_OR_LOGIN_REQUIRED':('confirm you','not a bot','sign in','login required','cookies-from-browser'),
 'VIDEO_UNAVAILABLE_OR_PRIVATE':('video unavailable','private video','this video is unavailable','removed by the uploader'),
 'REGION_OR_AGE_RESTRICTED':('not available in your country','age-restricted','age restriction'),
 'HTTP_OR_NETWORK':('http error','timed out','connection reset','temporary failure','unable to download','connection refused','certificate verify failed','name resolution'),
 'JS_OR_CHALLENGE':('javascript runtime','challenge solving','signature extraction','nsig','po token'),
 'FORMAT_UNAVAILABLE':('requested format is not available',),
 'PYTHON_MODULE_OR_IMPORT':('no module named','importerror','modulenotfounderror'),
 'PERMISSION':('permission denied','read-only file system'),
 'NAMESPACE_OR_LAUNCH':('nsenter:','setpriv:'),
 'OTHER_ERROR_TEXT':('error:', 'fatal:')}
def need(ok,code):
    if not ok: raise RuntimeError(code)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def fixed(p,h):
    need(p.resolve()==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o077 and sha(p)==h,'PINNED_EVIDENCE')
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def record(p,obj):
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f:
        json.dump(obj,f,indent=2,ensure_ascii=True);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)
def reserve(p,obj):
    need(not p.exists() and not p.is_symlink(),'DIAGNOSTIC_ALREADY_RESERVED')
    record(p,obj)
def metadata_args(video):
    need(bool(re.fullmatch(r'[A-Za-z0-9_-]{11}',video)),'VIDEO_ID_INVALID')
    return [PYTHON,*OPTIONS,'https://www.youtube.com/watch?v='+video]
def classify(rc,raw,stderr,video,limit,stdout_bytes=None,timed_out=False):
    text=stderr.decode('utf-8','replace').lower()
    hints=[k for k,v in PATTERNS.items() if any(x in text for x in v)]
    result={'returncode':rc,'error_hints':hints,'stdout_bytes':len(raw) if stdout_bytes is None else stdout_bytes,'raw_output_returned':False}
    if timed_out: result['status']='METADATA_TIMEOUT';return result
    if rc!=0: result['status']='ENGINE_COMMAND_FAILED';return result
    if result['stdout_bytes']>MAX_STDOUT: result['status']='ENGINE_COMMAND_FAILED_STDOUT_LIMIT';return result
    try: doc=json.loads(raw.decode('utf-8','strict'))
    except (ValueError,UnicodeError): result['status']='METADATA_JSON_INVALID';return result
    if not isinstance(doc,dict): result['status']='METADATA_OBJECT_INVALID';return result
    d=doc.get('duration'); valid=type(d) in (int,float) and (type(d) is int or math.isfinite(d))
    live=doc.get('live_status'); typ=doc.get('_type','video'); ext=doc.get('extractor_key')
    checks={'id_matches':doc.get('id')==video,'extractor_youtube':ext=='Youtube','not_live':live=='not_live','type_video':typ=='video','duration_numeric_finite':valid,'duration_positive':valid and d>0,'duration_within_limit':valid and 0<d<=limit}
    result.update(duration_s=d if valid and abs(d)<=10**12 else None,max_duration_s=limit,extractor_key='Youtube' if ext=='Youtube' else 'OTHER_OR_MISSING',live_status=live if live in ('not_live','is_live','is_upcoming','was_live','post_live') else 'OTHER_OR_MISSING',metadata_type=typ if typ in ('video','playlist','multi_video','url','url_transparent') else 'OTHER_OR_MISSING',checks=checks,failed_checks=[k for k,v in checks.items() if not v],status='METADATA_CONTRACT_PASS' if all(checks.values()) else 'VIDEO_METADATA_BLOCKED')
    return result

def query(cmd,env,video,limit):
    # Same yt-dlp argv and cwd as Engine.invoke; only diagnostic capture and owned-process timeout differ.
    start=time.monotonic();timeout=False
    with tempfile.TemporaryFile() as stdout,tempfile.TemporaryFile() as stderr:
        p=subprocess.Popen(cmd,cwd=ENGINE,env=env,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,start_new_session=True)
        try: p.wait(timeout=90)
        except subprocess.TimeoutExpired:
            timeout=True
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait(timeout=10)
        finally:
            if p.poll() is None:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                p.wait(timeout=10)
        residual=False
        try: os.killpg(p.pid,0);residual=True
        except ProcessLookupError: pass
        stdout.seek(0,os.SEEK_END);n=stdout.tell();stdout.seek(0)
        stderr.seek(0,os.SEEK_END);m=stderr.tell();stderr.seek(0)
        raw=stdout.read(MAX_STDOUT+1);err=stderr.read(MAX_STDERR)
        result=classify(p.returncode,raw,err,video,limit,n,timeout)
        result.update(elapsed_s=round(time.monotonic()-start,6),stderr_bytes=m,stderr_scan_truncated=m>MAX_STDERR,owned_process_group_remaining=residual)
        return result

def main(out):
    need(os.geteuid()==0,'ROOT_REQUIRED')
    need(os.readlink('/proc/self/ns/net')!=os.readlink('/proc/1/ns/net'),'OUTER_NETWORK_ISOLATION_REQUIRED')
    os.environ['GIT_OPTIONAL_LOCKS']='0'
    for p,h in ((D_PATH,'101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'),(PREFIX,'a9372dab3a6195e02abfd6636b5a8fb4d45a2d392a8962bffa69ef47dadb90a8'),(A,'bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3'),(BASE,'9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a'),(W07,'5357921903c4813f286ede7a4a7a535b9c514246148343d8b9b228d6270973df'),(REPAIR,'48a9a29420b0f2a619840850b8c9b3483e5d8d02d7a517adb60fc868d29aac64'),(REC,'d65424c02fa6cec0458a3feb8c60388171433018d03aa5147e5f14abc74d9733'),(FAIL,'efe6052004052af1c7b1ecb4bc305361a8703f5cf3df3567024d45954ed162dc')): fixed(p,h)
    D=load('metadata_diag',D_PATH);PF=load('metadata_prefix',PREFIX)
    a,base,w07,repair,rec,fail=map(D.obj,(A,BASE,W07,REPAIR,REC,FAIL))
    expected=fail['database']
    need(fail['scope']=='READ_ONLY_SECOND_FAILURE' and fail['database_stable'] and fail['first_eight_events_preserved'] and fail['second_prepare_elapsed_s']==2.471982 and not fail['acquisitions'] and fail['ledger']==a['ledger'],'SECOND_FAILURE_BINDING')
    need(expected['table_counts']=={'jobs':2,'approvals':0,'usage_snapshots':8,'job_events':10,'artifacts':1} and expected['program_attempts']==expected['frames']==expected['open_jobs']==expected['hold_jobs']==0 and expected['schema_exact_match'] and expected['quick_check_ok'],'DB_BINDING')
    need(CONTROL.resolve()==CONTROL and CONTROL.is_dir() and CONTROL.stat().st_uid==0 and not CONTROL.stat().st_mode&0o022,'MARKER_PARENT_UNSAFE')
    need(not MARK.exists() and not MARK.is_symlink(),'DIAGNOSTIC_ALREADY_RESERVED')
    recovery_mark=CONTROL/'w08-b-prepare-recovery-v1.attempt.json'
    need(recovery_mark.resolve()==recovery_mark and recovery_mark.is_file() and recovery_mark.stat().st_uid==0 and not recovery_mark.stat().st_mode&0o077,'RECOVERY_MARK_MISSING')
    rm=D.obj(recovery_mark);need(rm['scope']=='YTR-W08-B-PREPARE-RECOVERY-V1' and D.jd(rm['failed_job'])==rec['transaction']['failed_job_sha256'] and D.jd(rm['failed_events'])==rec['transaction']['failed_events_sha256'],'RECOVERY_MARK_BINDING')
    cfg=tomllib.loads(D.plain(D.ETC/'web.toml').read_text());video=D.obj(D.REPORT/'activation.json')['video_id']
    need(cfg['acceptance_video_id']==video and cfg['python']==PYTHON and cfg['engine']==ENGINE and cfg['runtime_profile']=='low_memory_v1' and cfg['max_attempts']==1 and cfg['max_duration_s']==300 and cfg['live_enabled'] is True,'CONFIG_BINDING')
    args=metadata_args(video)
    def snapshot():
        db,rows=D.db_snapshot(True);need(db==expected,'DB_CHANGED')
        need(D.ledgers()==a['ledger'] and D.exports(rows)==a['historical_exports'] and not D.process_counts(),'LEDGER_EXPORT_PROCESS_CHANGED')
        need(D.files()==base['protected_files'] and D.evidence()==base['operational_evidence'] and D.install()==base['installation'],'PROTECTED_ASSET_CHANGED')
        for name in ('app','engine'): need(D.git_info(D.ROOT/name)==base[name+'_git'],'PIN_CHANGED')
        web=D.git_info(P('/srv/ytr/web-releases/ci479-2f047e502943'));need(web['clean'] and (web['commit'],web['tree'])==('2f047e5029431da899947859e02b29b59d04b7c4','a43410d2cedd0306152dc19a130c1616d593c9e1'),'WEB_PIN_CHANGED')
        s=INDEX.lstat();i=repair['index_after'];need(INDEX.resolve()==INDEX and stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_nlink,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(i['dev'],i['ino'],i['size'],i['mtime_ns'],1,0,i['gid'],0o640) and sha(INDEX)==i['sha256'],'INDEX_CHANGED')
        units=D.units();ident={}
        for name in ('ytr-web.service','ytr-web-worker.service','ytr-web.socket','ytr-caddy.service','fail2ban.service'):
            u=units[name];old=w07['after']['units'][name];keys=('MainPID','InvocationID','NRestarts','ActiveState','SubState','unit_files','dropin_count','process_exe_sha256')
            need(all(u.get(k)==old.get(k) for k in keys) and {k:sorted(v) for k,v in u['unit_dependencies'].items()}=={k:sorted(v) for k,v in old['unit_dependencies'].items()},'SERVICE_CHANGED')
            ident[name]={k:u.get(k) for k in (*keys,'effective_properties_digest','execstart_digest')}
        w=ident['ytr-web-worker.service'];need(w==repair['worker'],'WORKER_CHANGED')
        return {'units':ident,'socket':units['socket'],'db_sha256':D.jd(db),'ledger':a['ledger'],'recovery_marker_sha256':sha(recovery_mark)}
    before=snapshot();pid=before['units']['ytr-web-worker.service']['MainPID'];proc=P('/proc')/str(pid);u=pwd.getpwnam('ytr')
    status=dict(x.split(':',1) for x in (proc/'status').read_text().splitlines() if ':' in x)
    need(all(int(x)==u.pw_uid for x in status['Uid'].split()) and all(int(x)==u.pw_gid for x in status['Gid'].split()),'WORKER_UID_GID')
    groups=[int(x) for x in status['Groups'].split()]
    rawenv=dict(x.split(b'=',1) for x in (proc/'environ').read_bytes().split(b'\0') if b'=' in x)
    env={os.fsdecode(k):os.fsdecode(v) for k,v in rawenv.items()}
    need(env.get('HOME')=='/var/lib/ytr' and env.get('YTR_WEB_CONFIG')=='/etc/ytr/web.toml' and env.get('GIT_CONFIG_COUNT')=='2' and not any(k.startswith(('LD_','DYLD_')) for k in env) and not env.get('PYTHONPATH'),'WORKER_ENV_UNEXPECTED')
    # Root namespace tools see only the same fixed service environment, never a shell.
    enter=['/usr/bin/nsenter','--target',str(pid),'--mount']
    drop=['/usr/bin/setpriv','--reuid='+str(u.pw_uid),'--regid='+str(u.pw_gid),*(['--groups='+','.join(map(str,groups))] if groups else ['--clear-groups']),'--no-new-privs','--']
    pr=subprocess.run(enter+['--']+drop+['/srv/ytr/environments/web/bin/python','-I','-B','-c',PF.CHILD],cwd='/srv/ytr/app',env=env,capture_output=True,timeout=150,check=False)
    need(pr.returncode==0,'PREFIX_UNAVAILABLE');p=json.loads(pr.stdout)
    need(p['status']=='LOCAL_PREFIX_PASS_STOP_BEFORE_METADATA' and not p['metadata_called'] and not p['existing_match'] and all(x['pass'] for x in p['steps']) and [(x['step'],x['returncode']) for x in p['git_calls']]==[('head',0),('tree',0),('status',0)] and p['git_calls'][-1]['stdout_empty'],'PREFIX_NOT_PASS')
    out['prefix']=p
    need(snapshot()==before,'PRE_QUERY_CHANGED')
    # Bind reservation to the exact failed slot without publishing its URL or identifier.
    reserve(MARK,{'scope':'YTR-W08-B-METADATA-DIAGNOSTIC-V1','reserved_at':now(),'db_sha256':before['db_sha256'],'video_id_sha256':hashlib.sha256(video.encode()).hexdigest(),'max_invocations':1,'note':'Consumed on reservation; no retry even if launch fails.'})
    out['attempt_marker_created']=True
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',AGY_CLI_DISABLE_AUTO_UPDATE='true',GIT_OPTIONAL_LOCKS='0',YTR_ENGINE_PROFILE='low_memory_v1')
    # Only this fixed child enters the Worker network namespace. No prepare/CLI/AGY call.
    out['metadata_launch_attempted']=True
    try:
        out['metadata']=query(enter+['--net','--wdns='+ENGINE,'--']+drop+args,env,video,300)
    finally:
        out['protected_snapshot_identical']=snapshot()==before
        need(out['protected_snapshot_identical'],'POST_QUERY_CHANGED')
    need(not out['metadata']['owned_process_group_remaining'],'DIAGNOSTIC_CHILD_REMAINS')
    out['status']='W08_B_METADATA_DIAGNOSTIC_COLLECTED_REVIEW_REQUIRED'

if __name__=='__main__':
    target=P(sys.argv[1]);need(target.parent==P('/tmp') and re.fullmatch(r'ytr-w08-b-metadata-diagnostic-[0-9]{8}T[0-9]{6}Z[.]json',target.name),'OUTPUT_PATH')
    out={'schema':'ytr_w08_b_metadata_diagnostic_v1','timestamp_utc':now(),'scope':'EXISTING_SLOT_METADATA_ONLY','attempt_marker_created':False,'metadata_launch_attempted':False,'agy_authorized':False,'prepare_retry_authorized':False,'database_writes_by_launcher':0,'service_changes_by_launcher':0}
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f:
        try: main(out)
        except BaseException as exc:
            s=str(exc);out.update(status='BLOCKED_REVIEW_REQUIRED',error=s if re.fullmatch(r'[A-Z0-9_]+',s) else type(exc).__name__)
        json.dump(out,f,indent=2,ensure_ascii=True);f.write('\n');f.flush();os.fsync(f.fileno())
    print(out['status']);sys.exit(0 if out['status']=='W08_B_METADATA_DIAGNOSTIC_COLLECTED_REVIEW_REQUIRED' else 2)
