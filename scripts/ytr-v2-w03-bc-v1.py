#!/usr/bin/env python3
"""CI496 staging and synthetic target validation. Never transition live runtime."""
import datetime, hashlib, json, os, pathlib, pwd, re, shutil, stat, subprocess, sys, time, uuid
P=pathlib.Path
PIN='717208b9ae189e40749a9dd058bc0797d73b4230'
TREE='f2b3d989b31b8dea359fc1b9f8b77f29465f77f7'
A_SHA='3261f98a2b3de2996bcfa0b58e0dff12c2634533922b403eb2597c8e06016406'
BASE_SHA='101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'
REPORT=P('/tmp/ytr-v2-w03-a-20261229T124648Z.json')
REPORT_SHA='5a78d24dbc15eaae1e36f75f9ccdda6420102d8d0dceaace368c30bc5e885f6c'
STAGING=P('/srv/ytr/v2-staging')
ENGINE='/srv/ytr/environments/engine/bin/python'
WEB='/srv/ytr/environments/web/bin/python'
REPO='https://github.com/mozzibara/youtube-ai-research.git'
COOKIE=b'# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSYNTHETIC\tfixture-value\n'
VID='Tst00000008'
ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','HOME':'/nonexistent','PYTHONDONTWRITEBYTECODE':'1'}

def need(ok,code):
    if not ok: raise ValueError(code)

def sha(p): return hashlib.sha256(P(p).read_bytes()).hexdigest()

def checked(p,digest):
    p=P(p); need(p.is_file() and not p.is_symlink() and sha(p)==digest,'SOURCE_DIGEST'); return p

def save(p,obj):
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f:
        json.dump(obj,f,ensure_ascii=True,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())

def run(args, *, timeout=120, check=True):
    r=subprocess.run([str(x) for x in args],env=ENV,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout,check=False)
    if check: need(r.returncode==0,'COMMAND_FAILED')
    return r

def output(args): return run(args).stdout.decode('utf-8','strict').strip()

def accepted(p):
    o=json.loads(P(p).read_bytes())
    need(o['schema']=='ytr_v2_w03_a_readonly_v2' and o['status']=='W03_A_COLLECTED_REVIEW_REQUIRED' and len(o['checks'])==17 and all(v is True for v in o['checks'].values()) and len(o['stable'])==5 and all(v is True for v in o['stable'].values()) and not o['errors'],'A_NOT_ACCEPTED')
    need((o['candidate_commit'],o['candidate_tree'])==(PIN,TREE) and o['transition_authorized'] is False,'A_PIN')
    return o

def parity(a,b):
    keys=('protected_before','db_before','ledger_before','existing_exports','app_git','engine_git','web_git','installation','dependencies')
    need(all(a[k]==b[k] for k in keys),'PROTECTED_DRIFT')
    for n in ('ytr-web.service','ytr-web.socket','ytr-web-worker.service','ytr-caddy.service','fail2ban.service'):
        for k in ('MainPID','InvocationID','NRestarts','ActiveState','unit_files','effective_properties_digest'):
            need(a['units_before'][n][k]==b['units_before'][n][k],'UNIT_DRIFT')
    need(a['worker_probe']==b['worker_probe'] and a['systemd_support']==b['systemd_support'],'WORKER_DRIFT')

# Reuse the exact accepted read-only A diagnostic and private mount contract.
SNAP=r'''set -euo pipefail
roots=(/srv/ytr /etc/ytr /var/lib/ytr /etc/systemd/system /etc/fail2ban)
if test -e /var/lib/ytr-caddy || test -L /var/lib/ytr-caddy; then roots+=(/var/lib/ytr-caddy); fi
python3 -I -B - "${roots[@]}" <<'CHECK'
import pathlib,re,sys
roots=[pathlib.Path(x) for x in sys.argv[1:]]
assert all(x.is_dir() and x.resolve()==x for x in roots)
for line in pathlib.Path('/proc/self/mountinfo').read_text().splitlines():
    p=pathlib.Path(re.sub(r'\\([0-7]{3})',lambda m:chr(int(m.group(1),8)),line.split()[4]))
    assert not any(p!=r and p.is_relative_to(r) for r in roots)
CHECK
for p in "${roots[@]}"; do mount -n --bind "$p" "$p"; mount -n -o remount,bind,ro "$p"; done
exec nice -n 10 python3 -I -B "$1" "$2"
'''
def snapshot(a):
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    p=P('/tmp')/('ytr-v2-w03-a-'+stamp+'.json')
    run(['unshare','--mount','--net','--propagation','private','--','bash','-c',SNAP,'snapshot',a,p],timeout=900)
    return accepted(p),{'path':str(p),'sha256':sha(p)}

def git(root,*args): return output(['git','-C',root,'-c','core.hooksPath=/dev/null',*args])

def verify_tree(root):
    need(git(root,'rev-parse','HEAD')==PIN and git(root,'rev-parse','HEAD^{tree}')==TREE and not git(root,'status','--porcelain','--untracked-files=all'),'STAGING_PIN')

def stage_repo(root,gid):
    app=root/'app'; engine=root/'engine'
    git(root,'init','-q',str(app))
    git(app,'-c','protocol.file.allow=never','-c','protocol.ext.allow=never','fetch','--no-tags','--depth=1',REPO,PIN)
    git(app,'checkout','--detach',PIN); git(app,'worktree','add','--detach',str(engine),PIN)
    verify_tree(app); verify_tree(engine)
    index=P(git(engine,'rev-parse','--path-format=absolute','--git-path','index'))
    st=index.lstat()
    need(index.parent.parent==app/'.git/worktrees' and index.resolve()==index and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1,'STAGING_INDEX')
    os.chown(index,0,gid); os.chmod(index,0o640)
    return index

def unit_args(root,name,mode,python,wait=True):
    need(re.fullmatch(r'ytr-w03bc-[0-9a-f]{12}-(engine|web|kill)\.service',name) is not None,'UNIT_NAME')
    work=root/'work'
    args=['systemd-run','--quiet','--collect','--unit='+name]
    if wait: args+=['--wait','--pipe']
    props=['User=ytr','Group=ytr','PrivateNetwork=yes','RestrictAddressFamilies=AF_UNIX','PrivateTmp=yes','ProtectSystem=strict','ProtectHome=yes','NoNewPrivileges=yes','KillMode=control-group','UMask=0077','RuntimeMaxSec=300s','TimeoutStopSec=10s','MemoryMax=512M','TasksMax=64','ReadWritePaths='+str(work),'InaccessiblePaths=/srv/ytr/data /srv/ytr/acceptance /srv/ytr/app /srv/ytr/engine /srv/ytr/web-releases /etc/ytr /var/lib/ytr /run/systemd/private /run/dbus/system_bus_socket','LoadCredential=ytr-youtube-cookies:'+str(root/'synthetic.cookies')]
    for p in props: args+=['--property='+p]
    env={'HOME':str(work),'TMPDIR':'/tmp','PATH':str(root/'bin')+':/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_CONFIG_COUNT':'2','GIT_CONFIG_KEY_0':'safe.directory','GIT_CONFIG_VALUE_0':str(root/'app'),'GIT_CONFIG_KEY_1':'safe.directory','GIT_CONFIG_VALUE_1':str(root/'engine'),'PYTHONDONTWRITEBYTECODE':'1','LC_ALL':'C'}
    args+=['--setenv='+k+'='+v for k,v in env.items()]
    return args+['--working-directory='+str(work),python,'-I','-B',str(root/'probe.py'),'--child',mode,str(root)]

def inactive(name):
    r=run(['systemctl','show','-p','ActiveState','-p','MainPID','-p','LoadState',name],check=False)
    p=dict(x.split('=',1) for x in r.stdout.decode('ascii','replace').splitlines() if '=' in x)
    return p.get('LoadState')=='not-found' or (p.get('ActiveState') in ('inactive','failed') and p.get('MainPID')=='0')

def stop_test(name):
    if not inactive(name): run(['systemctl','stop',name],timeout=30,check=False)
    need(inactive(name),'TEST_UNIT_REMAINS')

def kill_test(root,name):
    try:
        run(unit_args(root,name,'kill',ENGINE,False))
        ready=root/'work/kill-ready.json'
        for _ in range(100):
            if ready.exists(): break
            time.sleep(.1)
        need(ready.is_file(),'KILL_READY')
        d=json.loads(ready.read_bytes()); pid=d['pid']; jar=P(d['jar'])
        need(type(pid) is int and pid>1 and jar.parent.parent==P('/tmp') and jar.parent.name.startswith('ytr-auth-') and jar.name=='session.txt','KILL_BINDING')
        need(output(['systemctl','show','-p','MainPID','--value',name])==str(pid),'KILL_PID')
        backing=list(P('/tmp').glob('systemd-private-*-'+name+'-*/tmp'))
        need(len(backing)==1,'PRIVATE_TMP_BACKING')
        actual=backing[0]/jar.relative_to('/tmp')
        need(actual.is_file() and actual.read_bytes()==COOKIE,'KILL_JAR_PRESENT')
        run(['systemctl','kill','--kill-whom=all','--signal=SIGKILL',name])
        for _ in range(100):
            if inactive(name) and not actual.exists(): break
            time.sleep(.1)
        need(inactive(name) and not actual.exists(),'KILL_CLEANUP')
        return {'forced_sigkill':True,'private_jar_absent_after':True,'unit_inactive':True}
    finally: stop_test(name)

def child(mode,root):
    import socket
    need(root.parent==STAGING and re.fullmatch(r'ci496-[0-9a-f]{12}',root.name) and root.resolve()==root,'CHILD_ROOT')
    from unittest.mock import patch,Mock
    user=pwd.getpwnam('ytr'); need(os.geteuid()==user.pw_uid and os.getegid()==user.pw_gid,'CHILD_UID')
    try: s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    except OSError: pass
    else: s.close(); raise ValueError('NETWORK_SOCKET_ALLOWED')
    # The systemd sandbox hides production paths and all real credentials.
    for p in ('/srv/ytr/data','/etc/ytr','/var/lib/ytr','/srv/ytr/acceptance'):
        need(not os.access(p,os.R_OK|os.X_OK),'PRODUCTION_PATH_VISIBLE')
    def audit(event,args):
        if event=='subprocess.Popen':
            exe,argv,cwd,env=args
            need(isinstance(argv,(list,tuple)) and str(exe) in ('/usr/bin/git','/bin/git','/usr/bin/ffmpeg','/bin/ffmpeg',ENGINE,WEB,sys.executable),'CHILD_EXEC_FORBIDDEN')
            need(not any(x in ('yt_dlp','agy','--agy-auto','--run-local') for x in argv),'PROVIDER_EXEC_FORBIDDEN')
        if event in ('os.system','os.exec','os.posix_spawn','os.fork','os.forkpty'):
            raise ValueError('CHILD_EXEC_FORBIDDEN')
    sys.addaudithook(audit)
    work=root/'work'; sys.path.insert(0,str(root/'app'))
    from ytresearch import av_acquire as a, research_batch as b
    from ytresearch.web.config import Config
    from ytresearch.web.engine import Engine
    from ytresearch.web import media_retention as retention
    cred=P(os.environ['CREDENTIALS_DIRECTORY'])/'ytr-youtube-cookies'
    need(a.read_service_credential()==COOKIE and not os.access(cred,os.W_OK),'CREDENTIAL_DELIVERY')
    data=work/'data'
    cfg=Config(data,root/'engine',P(ENGINE),root/'bin/agy','owner','https://ytr.example.com',runtime_profile='low_memory_v1',media_retention='export_only',engine_pin=PIN,engine_tree=TREE,max_duration_s=300,max_attempts=1,queue_limit=1,access_mode='public_domain')
    if mode=='kill':
        with a.youtube_auth_session('owner_cookie') as jar:
            save(work/'kill-ready.json',{'pid':os.getpid(),'jar':jar}); time.sleep(120)
        raise ValueError('KILL_NOT_RECEIVED')
    if mode=='engine':
        import av, PIL
        from ytresearch import av_product as product
        for p in (cfg.root,cfg.source,cfg.archives): p.mkdir(parents=True)
        old_acq,old_jobs=retention.before_prepare(cfg,VID)
        fixture=work/'fixture.mp4'; real=subprocess.run
        real(['/usr/bin/ffmpeg','-hide_banner','-loglevel','error','-nostdin','-f','lavfi','-i','testsrc2=size=160x120:rate=5:duration=2','-f','lavfi','-i','sine=frequency=440:sample_rate=16000:duration=2','-c:v','libx264','-threads:v','2','-pix_fmt','yuv420p','-c:a','aac',str(fixture)],check=True,capture_output=True,timeout=60)
        key=a.plan(cfg.source,VID,max_height=1080,max_bytes=512*1024**2)['acquisition_key']; retention.check_new_acquisition(cfg,key,old_acq)
        with a.youtube_auth_session('owner_cookie') as jar:
            need(P(jar).read_bytes()==COOKIE and P(jar).stat().st_mode&0o777==0o600,'JAR')
            def fake(cmd,**kw):
                need(cmd[cmd.index('--cookies')+1]==jar and cmd[cmd.index('--retries')+1]=='0','AUTH_ARGV')
                return real([sys.executable,'-I','-B','-c',"import shutil,sys;shutil.copyfile(sys.argv[1],'source.mp4');print(sys.argv[2]);print('2');print('fixture-value',file=sys.stderr)",str(fixture),VID],**kw)
            with patch.dict(os.environ,{a.AUTH_PATH_ENV:jar}),patch.object(a.subprocess,'run',side_effect=fake) as call:
                receipt=a.acquire(cfg.source,key,confirmed=True); need(call.call_count==1,'SYNTHETIC_CALL_COUNT')
            need(receipt['status']=='ACQUISITION_RECEIPT_SEALED','RECEIPT')
        need(not P(jar).exists() and a.read_service_credential()==COOKIE,'NORMAL_CLEANUP')
        try:
            with a.youtube_auth_session('owner_cookie') as jar: raise RuntimeError('fixture')
        except RuntimeError: pass
        need(not P(jar).exists(),'EXCEPTION_CLEANUP')
        base=cfg.source/a.BASE/key
        need((base/'download-stderr.txt').read_bytes()==b'YOUTUBE_METADATA_COMMAND_FAILED\n','SANITIZED_LOG')
        doc=a.resolve(cfg.source,key,video=VID)
        with patch.dict(os.environ,{'YTR_ENGINE_PROFILE':'low_memory_v1'}): prepared=product.manual_prepare(cfg.root,cfg.source,doc)
        need(prepared['model_requests']==0 and prepared['live_execution_authorized'] is False and len(prepared['chunks'])==1 and prepared['chunks'][0]['state']=='MISSING','CHUNK')
        # Re-run exact frozen failure-path tests in this real engine venv.
        import io, unittest
        sys.path.insert(0,str(root/'app/tests'))
        import test_web_url_lifecycle as suite
        names=('test_auth_failure_is_sanitized_and_no_replay','test_timeout_retains_intent','test_missing_credential_no_download')
        tests=unittest.TestSuite(suite.AuthenticatedDownloadTests(n) for n in names)
        tested=unittest.TextTestRunner(stream=io.StringIO(),verbosity=0).run(tests)
        need(tested.wasSuccessful() and tested.testsRun==3 and not tested.skipped,'FAILURE_PATH_REGRESSION')
        save(work/'synthetic-job.json',{'key':prepared['job_id']})
        result={'credential_delivery':True,'credential_readonly':True,'normal_cleanup':True,'exception_cleanup':True,'receipt':True,'chunk':True,'duration_ms':prepared['duration_ms'],'media_bytes':prepared['chunks'][0]['media_size_bytes'],'wire_upper_bytes':prepared['chunks'][0]['acp_request_upper_bytes'],'synthetic_network_downloader_replaced':True,'failure_path_tests_passed':3}
    elif mode=='web':
        import fastapi,uvicorn,jinja2
        from ytresearch.web.db import Store
        from ytresearch.web.worker import Worker
        engine=Engine(cfg); engine.pin()
        key=json.loads((work/'synthetic-job.json').read_bytes())['key']; plan=engine.plan(key,VID)
        retention.register(cfg,plan,set(),set())
        need(plan['indices']==[1] and plan['chunks'][0]['media_size_bytes']<=14800000 and plan['chunks'][0]['acp_request_upper_bytes']<=20000000,'PLAN')
        store=Store(cfg.db); job,_=store.submit(VID,'synthetic',1); adapter=Mock(); adapter.prepare.return_value={'plan':plan,'plan_sha256':b.digest(b.json_bytes(plan))}
        worker=Worker(cfg,store,adapter,query=lambda *_: (_ for _ in ()).throw(ValueError('USAGE_FORBIDDEN')))
        need(worker.once(),'WORKER_PREPARE'); row=store.get(job['id'])
        need(row['state']=='WAITING_APPROVAL' and row['attempts']==row['frames']==0 and not worker.once(),'DB_APPROVAL_GATE')
        adapter.run.assert_not_called()
        result={'pin':True,'plan':True,'ownership':True,'temporary_db_waiting_approval':True,'attempts':0,'frames':0}
    else: raise ValueError('CHILD_MODE')
    print(json.dumps(result,sort_keys=True))

def main():
    need(os.geteuid()==0 and sys.argv[1:]==['--stage-synthetic-only'],'EXPLICIT_SCOPE')
    here=P(__file__).resolve().parent
    a=checked(here/'ytr-v2-w03-a-readonly-v2.py',A_SHA); checked(here/'ytr-w07-readonly-diagnostic-v1.py',BASE_SHA)
    old=accepted(checked(REPORT,REPORT_SHA))
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'); token=uuid.uuid4().hex[:12]
    result=P('/tmp')/('ytr-v2-w03-bc-'+stamp+'-'+token+'.json')
    o={'schema':'ytr_v2_w03_bc_v1','candidate_commit':PIN,'candidate_tree':TREE,'scope':'STAGING_SYNTHETIC_ONLY','checks':{},'errors':[],'provider_requests':0,'actual_video_downloads':0,'agy_executions':0,'usage_queries':0,'real_credentials':0,'transition_authorized':False}
    before=None; root=None; units=[]; phase='preflight'
    try:
        before,o['preflight']=snapshot(a); parity(old,before); o['checks']['preflight']=True
        phase='staging'; os.umask(0o022)
        STAGING.mkdir(mode=0o755,exist_ok=True); st=STAGING.lstat(); need(STAGING.resolve()==STAGING and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,'STAGING_ROOT')
        root=STAGING/('ci496-'+token); root.mkdir(mode=0o755); o['staging']=str(root)
        user=pwd.getpwnam('ytr'); index=stage_repo(root,user.pw_gid)
        work=root/'work'; work.mkdir(mode=0o700); os.chown(work,user.pw_uid,user.pw_gid)
        (root/'bin').mkdir(); stub=root/'bin/agy'; stub.write_text('#!/bin/sh\nexit 99\n'); stub.chmod(0o755)
        shutil.copyfile(__file__,root/'probe.py'); (root/'probe.py').chmod(0o644)
        os.umask(0o077); (root/'synthetic.cookies').write_bytes(COOKIE); o['checks']['staging']=True
        for mode,python in (('engine',ENGINE),('web',WEB),('kill',ENGINE)):
            phase=mode; name='ytr-w03bc-'+token+'-'+mode+'.service'; units.append(name)
            if mode=='kill': o[mode]=kill_test(root,name)
            else:
                try: o[mode]=json.loads(run(unit_args(root,name,mode,python),timeout=330).stdout)
                finally: stop_test(name)
            o['checks'][mode]=True
        phase='staging_final'; verify_tree(root/'app'); verify_tree(root/'engine'); o['checks']['staging_final']=True
    except Exception as e: o['errors'].append({'phase':phase,'type':type(e).__name__,'code':str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z_]+',str(e)) else 'REVIEW_REQUIRED'})
    finally:
        for name in units:
            try: stop_test(name)
            except Exception: o['errors'].append({'phase':'unit_cleanup','type':'ValueError'})
        if root is not None:
            p=root/'synthetic.cookies'
            if p.is_file() and not p.is_symlink(): p.unlink()
        try:
            after,o['postflight']=snapshot(a); parity(old,after)
            if before: parity(before,after)
            o['checks']['preserved']=True
        except Exception as e: o['errors'].append({'phase':'postflight','type':type(e).__name__})
        o['status']='W03_BC_COLLECTED_REVIEW_REQUIRED' if not o['errors'] and len(o['checks'])==7 and all(o['checks'].values()) else 'W03_BC_BLOCKED_REVIEW_REQUIRED'
        save(result,o); print('RESULT='+str(result)); print('SHA256='+sha(result)); print(json.dumps(o,indent=2)); return 0 if not o['errors'] and o['status'].startswith('W03_BC_COLLECTED') else 2

if __name__=='__main__':
    try:
        if len(sys.argv)==4 and sys.argv[1]=='--child': child(sys.argv[2],P(sys.argv[3]))
        else: sys.exit(main())
    except Exception as e:
        print('W03_BC_BLOCKED:'+type(e).__name__,file=sys.stderr); sys.exit(2)
