#!/usr/bin/env python3
"""Approved W07 only. Separate Web pin; never invoke provider, Worker or installer CLI."""
import argparse, base64, datetime, fcntl, getpass, hashlib, http.client, importlib, importlib.metadata, importlib.util, json, os, pathlib, re, signal, ssl, subprocess, sys, time, warnings
P = pathlib.Path
ROOT = P('/srv/ytr')
PIN = '2f047e5029431da899947859e02b29b59d04b7c4'
TREE = 'a43410d2cedd0306152dc19a130c1616d593c9e1'
RELEASE = ROOT/'web-releases'/('ci479-'+PIN[:12])
CONTROL = ROOT/'web-releases'/'w07-v1-control'
GUARD = CONTROL/'guard.py'
ATTEMPT = CONTROL/'deployment-attempt.json'
DROP = P('/etc/systemd/system/ytr-web.service.d/90-w07-web-source.conf')
WEB = 'ytr-web.service'
PYTHON = ROOT/'environments/web/bin/python'
DIAG_SHA = '101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'
BASELINE_SHA = '9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a'
BASE = {}
IDENTITY = {}
WEB_UNIT_SHA = None
D = None
OUT = {}

def require(ok, code):
    if not ok: raise RuntimeError(code)

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def command(*args, cwd=None, timeout=120, env=None):
    r = subprocess.run([str(a) for a in args], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=timeout)
    require(r.returncode == 0, 'COMMAND_FAILED_'+P(args[0]).name.upper().replace('-','_'))
    return r.stdout.strip()

def safe_dir(p):
    if not p.exists(): p.mkdir(mode=0o755)
    require(p.resolve()==p and p.is_dir() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'UNSAFE_DIRECTORY')

def exclusive(p, data, mode):
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode),'wb') as f:
        f.write(data); f.flush(); os.fsync(f.fileno())

def guard_source():
    # Executed as ytr before Uvicorn; imports only, never create_app().
    return ('''import os, pathlib, subprocess, sys, importlib, importlib.metadata
if sys.flags.optimize: raise RuntimeError('OPTIMIZATION_FORBIDDEN')
p=pathlib.Path(%r)
assert pathlib.Path.cwd()==p and p.resolve()==p
for root, dirs, files in os.walk(p):
    for name in ['.']+dirs+files:
        x=pathlib.Path(root)/name; s=x.lstat()
        assert not x.is_symlink() and s.st_uid==0 and not s.st_mode&0o022
        assert not os.access(x,os.W_OK)
e={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
def git(*a):
    return subprocess.check_output(['/usr/bin/git','-c','safe.directory='+str(p),'-C',str(p),*a],env=e,text=True,timeout=30).strip()
assert git('rev-parse','HEAD')==%r and git('rev-parse','HEAD^{tree}')==%r
assert not git('status','--porcelain','--untracked-files=all','--ignored')
assert not os.environ.get('PYTHONPATH')
sys.path[0]=str(p)
for name,v in [('fastapi','0.128.2'),('uvicorn','0.48.0'),('jinja2','3.1.6')]:
    assert importlib.metadata.version(name)==v
    assert pathlib.Path(importlib.import_module(name).__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
for name in ('app','db','archive','engine','config'):
    m=importlib.import_module('ytresearch.web.'+name)
    assert pathlib.Path(m.__file__).resolve()==p/'ytresearch/web'/ (name+'.py')
for name,m in list(sys.modules.items()):
    if name=='ytresearch' or name.startswith('ytresearch.'):
        assert pathlib.Path(m.__file__).resolve().is_relative_to(p/'ytresearch')
print('W07_PIN_IMPORT_GUARD_PASS')
''' % (str(RELEASE),PIN,TREE)).encode()

def drop_source():
    return ('[Service]\nWorkingDirectory='+str(RELEASE)+'\nExecStartPre='+str(PYTHON)+' -B '+str(GUARD)+'\n').encode()

def own_drop():
    return DROP.is_file() and DROP.resolve()==DROP and DROP.stat().st_uid==0 and DROP.read_bytes()==drop_source()

def prop(name, key): return command('systemctl','show','-p',key,'--value',name)

def web_check(u, candidate):
    w=u[WEB]; path=RELEASE if candidate else ROOT/'app'
    require(w['ActiveState']=='active' and w['SubState']=='running' and w['MainPID'] and w['InvocationID'],'WEB_NOT_RUNNING')
    require(prop(WEB,'WorkingDirectory')==str(path) and (P('/proc')/str(w['MainPID'])/'cwd').resolve()==path,'WEB_CWD_MISMATCH')
    argv=(P('/proc')/str(w['MainPID'])/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')
    require(argv==[str(PYTHON).encode(),b'-B',b'-m',b'uvicorn',b'ytresearch.web.app:create_app',b'--factory',b'--fd',b'3',b'--no-proxy-headers',b'--no-access-log'],'WEB_ARGV_MISMATCH')
    require(w['unit_files'][0]['sha256']==WEB_UNIT_SHA and w['dropin_count']==int(candidate),'WEB_UNIT_CHANGED')
    require(all(w['environment_matches'].values()) and w['pythonpath_unset'] and w['proxy_env_expected'] and w['user_ytr'] and w['group_ytr'],'WEB_ENV_CHANGED')
    require(not any(w['unit_dependencies'][k] for k in ('PartOf','ConsistsOf','BoundBy','BindsTo','RequiredBy','PropagatesStopTo','StopPropagatedFrom')),'WEB_STOP_PROPAGATION')
    require(not candidate or (own_drop() and w['NRestarts']==0),'CANDIDATE_RESTART_OR_DROPIN')
    require(candidate or not DROP.exists(),'UNEXPECTED_DROPIN')
    ev=dict(s.split() for s in w['cgroup']['memory.events'].splitlines())
    require(all(ev.get(k)=='0' for k in ('oom','oom_kill','oom_group_kill')) and w['cgroup']['cgroup.procs']==1,'WEB_OOM_OR_PROCESS_COUNT')
    if candidate:
        require(GUARD.read_bytes()==guard_source() and str(GUARD) in prop(WEB,'ExecStartPre'),'GUARD_BINDING_MISMATCH')
    return w['InvocationID']

def snapshot():
    r=D.resources(); require(r['floor_pass'] and r['swappiness']==20,'RESOURCE_FLOOR')
    u=D.units(); require(u['socket']=={'exists':True,'is_socket':True,'mode':'0o660'},'SOCKET_CHANGED')
    for name,(inv,eff,pid) in IDENTITY.items():
        x=u[name]
        require((x['InvocationID'],x['effective_properties_digest'],x['MainPID'])==(inv,eff,pid) and x['ActiveState']=='active' and x['NRestarts'] in (0,None) and x['dropin_count']==0,'PROTECTED_UNIT_CHANGED')
    for name in (WEB,*IDENTITY):
        if name==WEB: continue  # rollback can observe failed Web
        ev=dict(s.split() for s in u[name]['cgroup']['memory.events'].splitlines())
        require(all(ev.get(k)=='0' for k in ('oom','oom_kill','oom_group_kill')),'PROTECTED_OOM')
    require(not D.process_counts(),'PROVIDER_OR_MEDIA_PROCESS_PRESENT')
    db,rows=D.db_snapshot(True)
    v={'app_git':D.git_info(ROOT/'app'),'engine_git':D.git_info(ROOT/'engine'),'installation':D.install(),'protected_files':D.files(),'operational_evidence':D.evidence(),'db':db,'ledger':D.ledgers(),'exports':D.exports(rows)}
    hashes={k:D.jd(x) for k,x in v.items()}
    require(hashes==BASE,'PROTECTED_SNAPSHOT_CHANGED')
    require(len(rows)==1 and not db['slot_rows'] and not db['open_jobs'] and not db['hold_jobs'],'SLOT_OR_QUEUE_CHANGED')
    return {'hashes':hashes,'db':db,'ledger':v['ledger'],'exports':v['exports'],'units':u,'resources':r},rows[0]

def bind_baseline(path):
    global BASE, IDENTITY, WEB_UNIT_SHA
    require(path.resolve()==path and path.is_file() and path.stat().st_uid==0 and not path.stat().st_mode&0o077,'BASELINE_FILE_UNSAFE')
    require(sha(path)==BASELINE_SHA,'BASELINE_SHA_MISMATCH')
    b=D.obj(path)
    require(b['status']=='DISCOVERY_COLLECTED_REVIEW_REQUIRED' and not b['errors'] and b['db_snapshot_stable'] and b['ledger_snapshot_stable'] and b['worker_identity_stable'],'BASELINE_UNACCEPTED')
    BASE={k:D.jd(b[src]) for k,src in [('app_git','app_git'),('engine_git','engine_git'),('installation','installation'),('protected_files','protected_files'),('operational_evidence','operational_evidence'),('db','db_before'),('ledger','ledger_before'),('exports','existing_exports')]}
    IDENTITY={n:(b['units_before'][n]['InvocationID'],b['units_before'][n]['effective_properties_digest'],b['units_before'][n]['MainPID']) for n in ('ytr-web-worker.service','ytr-web.socket','ytr-caddy.service','fail2ban.service')}
    WEB_UNIT_SHA=b['units_before'][WEB]['unit_files'][0]['sha256']

def prepare():
    safe_dir(RELEASE.parent); safe_dir(CONTROL)
    if not RELEASE.exists():
        safe_dir(RELEASE)
        e={'PATH':'/usr/bin:/bin','HOME':'/root','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0'}
        command('git','init','-q',RELEASE,env=e)
        command('git','-C',RELEASE,'fetch','--no-tags','--depth=1','https://github.com/mozzibara/youtube-ai-research.git',PIN,env=e,timeout=300)
        command('git','-C',RELEASE,'-c','core.hooksPath=/dev/null','checkout','--detach',PIN,env=e)
    require((RELEASE/'requirements-web.txt').read_bytes()==(ROOT/'app/requirements-web.txt').read_bytes(),'REQUIREMENTS_CHANGED')
    if not GUARD.exists(): exclusive(GUARD,guard_source(),0o644)
    require(GUARD.resolve()==GUARD and GUARD.stat().st_uid==0 and not GUARD.stat().st_mode&0o022 and GUARD.read_bytes()==guard_source(),'GUARD_CHANGED')
    command('runuser','-u','ytr','--','env','-i','HOME=/var/lib/ytr','PATH=/var/lib/ytr/.local/bin:/var/lib/ytr/.deno/bin:/usr/local/bin:/usr/bin:/bin','PYTHONDONTWRITEBYTECODE=1','AGY_CLI_DISABLE_AUTO_UPDATE=true','YTR_WEB_CONFIG=/etc/ytr/web.toml',PYTHON,'-B',GUARD,cwd=RELEASE,timeout=120)

def get(host,auth,path,stream=False):
    c=http.client.HTTPSConnection(host,443,context=ssl.create_default_context(),timeout=120)
    try:
        c.request('GET',path,headers={'Authorization':auth,'Accept-Encoding':'identity'})
        r=c.getresponse(); require(r.status==200,'HTTPS_STATUS_'+str(r.status))
        for name,value in (('Cache-Control','no-store'),('X-Content-Type-Options','nosniff')):
            values=[v.strip() for k,v in r.getheaders() if k.lower()==name.lower()]
            require(bool(values) and all(v==value for v in values),'SECURITY_HEADERS_CHANGED')
        require('max-age=31536000' in r.getheader('Strict-Transport-Security',''),'HSTS_CHANGED')
        csp=r.getheader('Content-Security-Policy','')
        require(all(x in csp for x in ("default-src 'self'","script-src 'self'","style-src 'self'","object-src 'none'","frame-ancestors 'none'","base-uri 'none'","form-action 'self'")),'CSP_MISMATCH')
        if stream:
            h=hashlib.sha256(); n=0
            while block:=r.read(1024*1024):
                n+=len(block); require(n<=103890957,'ZIP_TOO_LARGE'); h.update(block)
            return n,h.hexdigest()
        b=r.read(16*1024*1024+1); require(len(b)<=16*1024*1024,'HTTP_BODY_TOO_LARGE'); return b
    finally: c.close()

def health(host,auth,candidate=False):
    h=json.loads(get(host,auth,'/api/v1/health'))
    require(h['status']=='OBSERVED_CONFIG_ONLY' and h['live_config_enabled'] is True and h['operator_gate0_attestation'] is True,'HEALTH_CONTRACT')
    if candidate:
        l=h['limits']; require(l['runtime_profile']=='low_memory_v1' and l['max_attempts']==1 and l['max_duration_s']==300 and l['queue_limit']==1 and l['max_height']==1080 and l['source_limit_bytes']==512*1024**2 and l['media_retention']=='export_only' and l['ocr'] is False and l['asr'] is False,'HEALTH_LIMITS')

def smoke(host,auth,row):
    health(host,auth,True); key=row['id']; require(re.fullmatch(r'[a-zA-Z0-9_-]{1,128}',key),'JOB_KEY_INVALID'); prefix='/api/v1/jobs/'+key
    for path in ('/','/jobs','/jobs/'+key): require(b'YTR Studio' in get(host,auth,path),'NEW_TEMPLATE_NOT_SERVED')
    for name in ('app.css','app.js','fonts/PretendardVariable.woff2'):
        require(hashlib.sha256(get(host,auth,'/static/'+name)).hexdigest()==sha(RELEASE/'ytresearch/web/static'/name),'STATIC_HASH_MISMATCH')
    jobs=json.loads(get(host,auth,'/api/v1/jobs?state=REVIEW_REQUIRED&sort=created_asc'))
    require(len(jobs)==1 and jobs[0]['id']==key and jobs[0]['state']=='REVIEW_REQUIRED','HISTORY_FILTER')
    require(json.loads(get(host,auth,prefix+'/result'))==json.loads(row['result']),'RESULT_CHANGED')
    require(len(json.loads(get(host,auth,prefix+'/events')))==4,'EVENT_COUNT')
    get(host,auth,'/api/v1/usage')
    a=json.loads(get(host,auth,prefix+'/artifacts')); require(a['manifest_sha256']==D.MANIFEST and a['artifact_count']==156 and len(a['items'])==157,'ARTIFACT_INDEX')
    for item in (next(x for x in a['items'] if x['name']=='transcript.txt'),next(x for x in a['items'] if x['name'].startswith('images/') and x['name'].endswith('.png') and x['preview_supported'])):
        i=item['artifact_id']; require(re.fullmatch(r'[0-9a-f]+',i),'ARTIFACT_ID'); b=get(host,auth,prefix+'/artifacts/'+i); require(len(b)==item['size_bytes'] and hashlib.sha256(b).hexdigest()==item['sha256'],'PREVIEW_HASH')
    require(get(host,auth,prefix+'/download',stream=True)==(103890957,D.ZIP),'HTTPS_ZIP_HASH')
    return ['health','three_pages','css_js_font','history_filter','result','events','cached_usage','artifact_index','text_png_preview','full_zip_sha256','https_csp_headers']

def switch():
    exclusive(ATTEMPT,(json.dumps({'web_pin':PIN,'web_tree':TREE,'approved_scope':'W07_WEB_ONLY'})+'\n').encode(),0o600)
    safe_dir(DROP.parent); require(not any(DROP.parent.iterdir()),'DROPIN_DIRECTORY_NOT_EMPTY')
    exclusive(DROP,drop_source(),0o644)
    command('systemctl','daemon-reload'); require(prop(WEB,'WorkingDirectory')==str(RELEASE),'EFFECTIVE_CWD_NOT_SWITCHED')
    command('systemctl','restart',WEB)

def rollback():
    require(ATTEMPT.is_file() and ATTEMPT.resolve()==ATTEMPT and ATTEMPT.stat().st_uid==0 and json.loads(ATTEMPT.read_text())=={'web_pin':PIN,'web_tree':TREE,'approved_scope':'W07_WEB_ONLY'},'ROLLBACK_ATTEMPT_NOT_OWNED')
    if own_drop():
        DROP.unlink()
    else:
        require(not DROP.exists() and not DROP.is_symlink() and DROP.parent.is_dir() and not any(DROP.parent.iterdir()),'ROLLBACK_NOT_OWNED')
    command('systemctl','daemon-reload'); require(prop(WEB,'WorkingDirectory')==str(ROOT/'app'),'ROLLBACK_CWD_MISMATCH')
    command('systemctl','restart',WEB)

def wait_web(candidate):
    for _ in range(30):
        if prop(WEB,'ActiveState')=='active' and prop(WEB,'SubState')=='running':
            time.sleep(1); return web_check(D.units(),candidate)
        time.sleep(1)
    raise RuntimeError('WEB_START_TIMEOUT')

def execute(mode,host,auth):
    before,row=snapshot(); OUT['before']=before
    if mode=='rollback':
        if not own_drop() and not DROP.exists() and not DROP.is_symlink() and prop(WEB,'WorkingDirectory')==str(ROOT/'app'):
            try:
                web_check(before['units'],False); health(host,auth); OUT['after'],_=snapshot(); return 'ORIGINAL_WEB_ALREADY_VERIFIED'
            except Exception: pass
        rollback(); wait_web(False); health(host,auth); OUT['after'],_=snapshot(); return 'ROLLBACK_VERIFIED'
    require(not ATTEMPT.exists() and not ATTEMPT.is_symlink(),'DEPLOYMENT_ATTEMPT_ALREADY_CONSUMED')
    old=web_check(before['units'],False); health(host,auth)
    prepare(); OUT['candidate_preflight']='PASS'
    OUT['pre_switch'],_=snapshot(); require(web_check(OUT['pre_switch']['units'],False)==old,'OLD_WEB_CHANGED')
    try:
        switch(); new=wait_web(True); require(new!=old,'WEB_INVOCATION_NOT_CHANGED')
        OUT['http_checks']=smoke(host,auth,row)
        OUT['after'],_=snapshot(); require(web_check(OUT['after']['units'],True)==new,'NEW_WEB_CHANGED')
        return 'W07_WEB_DEPLOYED_SERVER_CHECKS_PASS_BROWSER_PENDING'
    except BaseException as exc:
        OUT['deployment_error']=error_code(exc)
        if own_drop():
            OUT['rollback_attempted']=True
            try:
                rollback(); wait_web(False); health(host,auth); OUT['rollback_after'],_=snapshot(); OUT['rollback_verified']=True
            except BaseException as rollback_exc:
                OUT['rollback_error']=error_code(rollback_exc)
        raise

def error_code(exc):
    return str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[A-Z0-9_]+',str(exc)) else type(exc).__name__

def main():
    global D
    p=argparse.ArgumentParser(); p.add_argument('--diagnostic',required=True); p.add_argument('--baseline',required=True); p.add_argument('--mode',choices=('deploy','rollback'),default='deploy'); p.add_argument('--output',required=True); a=p.parse_args()
    require(os.geteuid()==0,'ROOT_REQUIRED'); os.umask(0o022)
    diag=P(a.diagnostic).resolve(); require(sha(diag)==DIAG_SHA,'DIAGNOSTIC_HASH_MISMATCH')
    spec=importlib.util.spec_from_file_location('w07diag',diag); D=importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    bind_baseline(P(a.baseline))
    target=P(a.output); require(target.parent==P('/tmp') and re.fullmatch(r'ytr-w07-[a-zA-Z0-9_.-]+\.json',target.name),'OUTPUT_PATH')
    require(not target.exists() and not target.is_symlink(),'OUTPUT_EXISTS')
    lock=P('/run/lock/ytr-w07-web-deployment-v1.lock'); fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600); fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    OUT.update(schema='ytr_w07_web_deployment_v1',mode=a.mode,web_pin=PIN,web_tree=TREE,timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_sha256=BASELINE_SHA,provider_calls=0,worker_restart_commands=0,release='HOLD',browser_acceptance='PENDING')
    def interrupt(sig,frame): raise InterruptedError('INTERRUPTED')
    for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT): signal.signal(sig,interrupt)
    try:
        with open('/dev/tty','w') as tty:
            tty.write('Close other YTR sessions; no Submit/Approve/Refresh until completion. Type W07-'+a.mode.upper()+': '); tty.flush()
        with open('/dev/tty','r') as tty:
            require(tty.readline().strip()=='W07-'+a.mode.upper(),'OWNER_CONFIRMATION_REQUIRED')
        st=D.obj(D.ETC/'installation.json')
        with warnings.catch_warnings():
            warnings.simplefilter('error',getpass.GetPassWarning); password=getpass.getpass('Existing YTR Web password (not stored): ')
        auth='Basic '+base64.b64encode((st['owner']+':'+password).encode()).decode(); del password
        OUT['status']=execute(a.mode,st['domain'],auth); rc=0
    except BaseException as exc:
        OUT['status']='FAILED_ROLLBACK_VERIFIED' if OUT.get('rollback_verified') else 'BLOCKED_OR_REVIEW_REQUIRED'
        OUT['error']=error_code(exc); rc=2
    OUT['owned_dropin_present']=own_drop()
    exclusive(target,(json.dumps(OUT,indent=2,ensure_ascii=True)+'\n').encode(),0o600)
    print(OUT['status']); print('RESULT_SHA256='+sha(target)); print('RESULT='+str(target)); return rc

if __name__=='__main__':
    sys.exit(main())
