#!/usr/bin/env python3
"""Owner-gated W03 D/E/F transition. No provider or live activation."""
import base64, datetime, fcntl, getpass, grp, hashlib, http.client, importlib.util, json, os, pathlib, pwd, re, shutil, signal, socket, ssl, stat, subprocess, sys, tempfile, tomllib, warnings
P=pathlib.Path
ROOT=P('/srv/ytr'); ETC=P('/etc/ytr'); DATA=ROOT/'data'; REPORT=ROOT/'acceptance'
APP=ROOT/'app'; ENGINE=ROOT/'engine'; STAGE=ROOT/'v2-staging/ci502-1cd4f0f8832d'
OLD=ROOT/'v2-staging/ci496-70ac957d8249'; HISTORY=ROOT/'runtime-history/w08-closed'
CONF=ETC/'web.toml'; STATE=ETC/'installation.json'; CADDY=ETC/'Caddyfile'
DROP=P('/etc/systemd/system/ytr-web.service.d/90-w07-web-source.conf')
WORKER='ytr-web-worker.service'; WEB='ytr-web.service'; SOCK='ytr-web.socket'; PROXY='ytr-caddy.service'
PIN='73088adbd209d3356d87283a6afc6712c12e55d6'; TREE='ff0160c16be56b604d5724f28b903c27e1c98966'
OLD_PIN='07f849a22a0f657b5fb56cff38bc60c115220e1d'; OLD_TREE='0c1cc855c5ec8df6c72851b636748faf5bb74e69'
A_SHA='3261f98a2b3de2996bcfa0b58e0dff12c2634533922b403eb2597c8e06016406'
B_SHA='101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'
RESUME_SHA='c566436e7bf62bc3d65e3bb20deb0298bc357a3f9e5994389116daf4061a4046'
V1_SHA='073c6f9a2666bd7d244e6e7c498e48720644a6e8878f81f229b4fda1b43e6362'
DIAG_SHA='af4987ee3db4951b3aedb2fafaa5ad01a197f91fc5588b4cfd518491c1181c44'
C6=P('/tmp/ytr-v2-w03-resume-20261229T152351Z-1cd4f0f8832d.json')
C6_SHA='8b22c8c88e70d34e553c5dcf5d53435c8239934ffd85ce077a42e05702df0a7a'
PROBE_SHA='1f6d65175e82727c92bbcb66f5d81fa08a6606d4bc592543933e1c83c01ba7a9'
HERE=P(__file__).resolve().parent
ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C','HOME':'/nonexistent','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','PYTHONDONTWRITEBYTECODE':'1'}
OFF=dict(live_enabled=False,gate0_accepted=False,paid_credits_off_verified=False,exclusive_account_verified=False,quota_group='',acceptance_video_id='',max_duration_s=300,max_attempts=1,queue_limit=1,youtube_auth_mode='anonymous')

def need(ok,code):
    if not ok: raise ValueError(code)

def digest(p):
    with P(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def plain(p):
    p=P(p); s=p.lstat(); need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'FILE_IDENTITY'); return p

def checked(p,sha):
    p=plain(p); s=p.stat(); need(s.st_uid==0 and not s.st_mode&0o022 and digest(p)==sha,'DIGEST_MISMATCH'); return p

def load(p,sha,name):
    spec=importlib.util.spec_from_file_location(name,checked(p,sha)); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def sources():
    a=load(HERE/'ytr-v2-w03-a-readonly-v2.py',A_SHA,'_a'); checked(HERE/'ytr-w07-readonly-diagnostic-v1.py',B_SHA)
    v=load(OLD/'probe.py',V1_SHA,'_v'); d=load(OLD/'probe-init-e8d9e4f0e107.py',DIAG_SHA,'_d')
    r=load(HERE/'ytr-v2-w03-bc-resume-v1.py',RESUME_SHA,'_r'); return a,v,d,r

def run(*args,timeout=120,ok=True,env=ENV,cwd=None):
    cp=subprocess.run([str(x) for x in args],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout,check=False,cwd=cwd)
    if ok: need(cp.returncode==0,'COMMAND_FAILED_'+P(str(args[0])).name.upper().replace('-','_'))
    return cp

def out(*args,**kw): return run(*args,**kw).stdout.decode('utf-8','strict').strip()

def git(p,*args): return out('git','-C',p,'-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false',*args)

def tree(p,pin,tid):
    need(P(p).resolve()==P(p) and git(p,'rev-parse','HEAD')==pin and git(p,'rev-parse','HEAD^{tree}')==tid and not git(p,'status','--porcelain','--untracked-files=all'),'TREE_DRIFT')

def syncdir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)

def atomic(p,raw,mode=0o600,uid=0,gid=0):
    p=P(p); need(p.parent.resolve()==p.parent and not p.is_symlink(),'WRITE_PATH')
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.w03-')
    try:
        with os.fdopen(fd,'wb') as f: f.write(raw); f.flush(); os.fchown(f.fileno(),uid,gid); os.fchmod(f.fileno(),mode); os.fsync(f.fileno())
        os.replace(tmp,p); syncdir(p.parent)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def replace(p,raw):
    s=plain(p).stat(); atomic(p,raw,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)

def jbytes(o): return (json.dumps(o,ensure_ascii=True,indent=2)+'\n').encode()

def config_off(c):
    c=dict(c); c.update(OFF); return c

def toml(c):
    need(all(re.fullmatch(r'[a-zA-Z0-9_]+',k) and type(v) in (bool,str,int) for k,v in c.items()),'CONFIG_TYPE')
    raw=('\n'.join(k+' = '+json.dumps(v,ensure_ascii=True) for k,v in c.items())+'\n').encode()
    need(tomllib.loads(raw.decode())==c,'CONFIG_ROUNDTRIP'); return raw

def fence(raw):
    anchor=b'    reverse_proxy unix//run/ytr-web.sock {'
    need(raw.count(anchor)==1 and b'@w03_read' not in raw and b'@w03_write' not in raw,'CADDY_ANCHOR')
    return raw.replace(anchor,b'    @w03_read method GET HEAD\n    @w03_write {\n        not method GET HEAD\n    }\n    respond @w03_write 405\n    reverse_proxy @w03_read unix//run/ytr-web.sock {')

def fence_adapted(doc):
    found=[]
    def walk(x,match=None):
        if isinstance(x,dict):
            match=x.get('match',match)
            if x.get('handler')=='reverse_proxy': found.append(match)
            for k,v in x.items():
                if k!='match': walk(v,match)
        elif isinstance(x,list):
            for v in x: walk(v,match)
    walk(doc)
    return len(found)==1 and found[0] in ([{'method':['GET','HEAD']}],[{'method':['HEAD','GET']}])

def copy_repo(src,dst,pin,tid):
    tree(src,pin,tid); dst.mkdir(mode=0o755)
    git(dst,'init','-q'); git(dst,'-c','protocol.file.allow=always','-c','protocol.ext.allow=never','-c','fetch.fsckObjects=true','fetch','--no-tags','--depth=1','--no-recurse-submodules','--no-auto-gc',src.as_uri(),pin)
    git(dst,'checkout','--detach',pin); tree(dst,pin,tid)
    need(not (dst/'.git/objects/info/alternates').exists(),'ALTERNATE_DEPENDENCY')
    git(dst,'fsck','--full','--no-reflogs')
    for p in (dst/'.git/objects').rglob('*'):
        if p.is_file(): need(p.stat().st_nlink==1 and not p.is_symlink(),'OBJECT_LINK')

def move(src,dst):
    need(src.exists() and src.resolve()==src and not dst.exists() and not dst.is_symlink() and dst.parent.resolve()==dst.parent,'MOVE_IDENTITY')
    need(src.stat().st_dev==dst.parent.stat().st_dev,'CROSS_FS_MOVE'); os.rename(src,dst); syncdir(src.parent); syncdir(dst.parent)

def archive_pair(app,engine,history,pin,tid):
    tree(app,pin,tid); tree(engine,pin,tid)
    idx=P(git(engine,'rev-parse','--path-format=absolute','--git-path','index'))
    need(idx.parent.parent==app/'.git/worktrees' and idx.resolve()==idx,'OLD_INDEX_PATH')
    shutil.copytree(idx.parent,history/'linked-metadata',symlinks=False); shutil.copy2(plain(engine/'.git'),history/'engine.git.original')
    move(app,history/'app'); move(engine,history/'engine')
    git(history/'app','worktree','repair',str(history/'engine'))
    tree(history/'app',pin,tid); tree(history/'engine',pin,tid)
    need(P(git(history/'engine','rev-parse','--path-format=absolute','--git-path','index')).parent.parent==history/'app/.git/worktrees','ARCHIVED_LINK')

def install_engine(app,engine,gid):
    git(app,'worktree','add','--detach',str(engine),PIN); tree(engine,PIN,TREE)
    idx=plain(P(git(engine,'rev-parse','--path-format=absolute','--git-path','index')))
    need(idx.parent.parent==app/'.git/worktrees' and idx.stat().st_uid==0,'NEW_INDEX_PATH')
    os.chown(idx,0,gid); os.chmod(idx,0o640)

def units_off():
    for n in (PROXY,SOCK,WEB,WORKER): need(out('systemctl','show','-p','ActiveState','--value',n)=='inactive','UNIT_NOT_INACTIVE')

def disabled(n): return out('systemctl','is-enabled',n,ok=False) in ('disabled','masked','masked-runtime')

def stop_ingress():
    for n in (PROXY,SOCK): run('systemctl','disable','--now',n,timeout=60)
    run('systemctl','stop',WEB,timeout=60)
    for n in (PROXY,SOCK,WEB): need(out('systemctl','show','-p','ActiveState','--value',n)=='inactive','INGRESS_NOT_STOPPED')

def stage_evidence(a,v,d,r):
    r.verify_old(v,d); r.verify_new(v,STAGE/'app'); r.verify_new(v,STAGE/'engine'); checked(STAGE/'probe.py',PROBE_SHA)
    need(not (STAGE/'synthetic.cookies').exists() and not (STAGE/'synthetic.cookies').is_symlink(),'SYNTHETIC_CREDENTIAL_REMAINS')
    c=json.loads(checked(C6,C6_SHA).read_bytes()); need(c['scope']=='CI502_STAGING_SYNTHETIC_ONLY' and (c['candidate_commit'],c['candidate_tree'],c['staging'])==(PIN,TREE,str(STAGE)) and c['status']=='W03_BC_RESUME_COLLECTED_REVIEW_REQUIRED','C6_IDENTITY')
    need(set(c['checks'])=={'preflight','staging','engine','web','kill','staging_final','preserved'} and all(x is True for x in c['checks'].values()) and not c['errors'],'C6_CHECKS')
    need(all(c[k]==0 for k in ('provider_requests','actual_video_downloads','agy_executions','usage_queries','real_credentials')) and c['transition_authorized'] is False,'C6_SCOPE')
    need(r.child_pass('engine',c['engine']) and r.child_pass('web',c['web']) and all(c['kill'][k] is True for k in ('forced_sigkill','private_jar_absent_after','unit_inactive')),'C6_CHILD')
    need(all(v.inactive(n) for n in c['units']),'C6_UNIT_REMAINS')
    return [v.accepted(checked(P(c[k]['path']),c[k]['sha256'])) for k in ('preflight','postflight')]

def preflight(a,v,d,r):
    old=v.accepted(checked(v.REPORT,v.REPORT_SHA)); prior=stage_evidence(a,v,d,r)
    fresh,ref=v.snapshot(HERE/'ytr-v2-w03-a-readonly-v2.py'); v.parity(old,fresh)
    for x in prior: v.parity(x,fresh)
    need(not HISTORY.exists() and not HISTORY.is_symlink(),'TRANSITION_ALREADY_EXISTS')
    need(fresh['installation']['runtime'].get('live_enabled') is True,'OLD_LIVE_STATE')
    for n in (PROXY,SOCK,WORKER): need(out('systemctl','is-enabled',n)=='enabled','UNIT_ENABLE_DRIFT')
    need(digest(plain(DROP))=='2202b4ef8abc302f3c1416e40caec079d1a8aada9ff49005111443968ca3212b','W07_DROPIN_DRIFT')
    for n in (WORKER,WEB,SOCK,PROXY):
        path=P('/etc/systemd/system')/n; need(plain(path).read_bytes()==plain(STAGE/'app/scripts'/n).read_bytes(),'BASE_UNIT_DRIFT')
    need(not (ETC/'credentials').exists() and not (ETC/'credentials').is_symlink(),'CREDENTIAL_PATH_PRESENT')
    return fresh,ref

def inspect(mode):
    a,v,d,r=sources(); a.isolation(); b=a.load_base()
    b.REPORT=REPORT if mode=='--inspect-old' else HISTORY/'acceptance'
    db,rows=a.db(b,True); ledger=b.ledgers(); exports=b.exports(rows)
    need(db['quick_check_ok'] and db['foreign_key_violations']==0 and db['schema_exact_match'] and all(db[k]==0 for k in ('open_jobs','unknown_states','hold_jobs')),'DB_NOT_IDLE')
    need(not a.process_counts(),'PROVIDER_PROCESS_PRESENT')
    a.inventory((b.REPORT,)); control=a.inventory((a.CONTROL,)); research=a.inventory((DATA/'local',DATA/'source',DATA/'archives'))
    # Normalize moved directory by comparing per-file bytes and metadata relative to its root.
    hist=[]
    for p in sorted(b.REPORT.rglob('*')):
        st=p.lstat(); hist.append([str(p.relative_to(b.REPORT)),st.st_mode,st.st_uid,st.st_gid,st.st_size,st.st_mtime_ns,digest(p) if p.is_file() else None])
    x={'db':db,'db_sha256':digest(DATA/'web.sqlite3'),'ledger':ledger,'exports':exports,'research':research,'history':b.jd(hist),'control':control,'reports':a.old_reports(),'dependencies':a.environment(),'units':b.units(),'resources':b.resources(),'protected':b.files(),'tls_metadata':a.inventory((P('/var/lib/ytr-caddy'),),content=False)}
    if mode=='--inspect-new':
        user=pwd.getpwnam('ytr'); net=P('/proc/self/ns/net').stat().st_ino
        args=['/usr/bin/setpriv','--reuid',str(user.pw_uid),'--regid',str(user.pw_gid),'--init-groups','--no-new-privs','--',ROOT/'environments/web/bin/python','-I','-B','-c',a.CHILD,str(user.pw_uid),str(user.pw_gid),json.dumps(sorted(os.getgrouplist('ytr',user.pw_gid))),PIN,TREE,str(net)]
        x['index']=json.loads(out(*args,timeout=100)); idx=x['index']['index']
        need(x['index']['supplementary_groups_match'] and all(x['index'][k]['match'] for k in ('head','tree','status')) and all(idx[k] for k in ('root_owned','single_link','regular','group_ytr','readable')) and not idx['writable'] and idx['mode']=='0o640','YTR_INDEX')
        mem=x['resources']['mem']; need(x['resources']['floor_pass'] and mem['MemAvailable']>=256*1024**2 and mem['SwapFree']>=1024**3 and min(shutil.disk_usage(p).free for p in (DATA,DATA/'local',DATA/'source',DATA/'archives'))>=20*1024**3,'RESOURCE_FLOOR')
        imports=json.loads(out(*args[:8],ROOT/'environments/web/bin/python','-B','-c',"import importlib.util,json;print(json.dumps({n:importlib.util.find_spec(n).origin for n in ('ytresearch.web.app','ytresearch.web.worker')}))",cwd=APP)); need(imports=={n:str(APP/(n.replace('.','/')+'.py')) for n in ('ytresearch.web.app','ytresearch.web.worker')},'IMPORT_BINDING')
        x['config']=json.loads(out(*args[:8],ROOT/'environments/web/bin/python','-I','-B','-c',"import sys,json;sys.path.insert(0,'/srv/ytr/app');from ytresearch.web.config import load;c=load('/etc/ytr/web.toml');print(json.dumps({'pin':c.execution_pin,'tree':c.execution_tree,'off':not c.live_enabled}))"))
    print(json.dumps(x,ensure_ascii=True)); return 0

def snapshot(v,mode):
    shell=v.SNAP.replace('"$1" "$2"','"$@"'); need(shell!=v.SNAP,'SNAP_ANCHOR')
    return json.loads(out('unshare','--mount','--net','--propagation','private','--','bash','-c',shell,'snapshot',P(__file__).resolve(),mode,timeout=900))

def parity(before,after):
    keys=('db','db_sha256','ledger','exports','research','history','control','reports','dependencies','tls_metadata')
    need(all(before[k]==after[k] for k in keys),'PRESERVATION_DRIFT')
    for p,x in before['protected'].items():
        if p not in (str(CONF),str(STATE),str(CADDY),str(APP/'scripts/ytr-vps-admin.py')): need(x==after['protected'][p],'PROTECTED_DRIFT')
    need(all(x=='MATCH' for x in after['reports'].values()),'REPORT_DRIFT')

class LoopbackHTTPS(http.client.HTTPSConnection):
    def connect(self):
        raw=socket.create_connection(('127.0.0.1',443),timeout=20)
        try: self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except BaseException: raw.close(); raise

def request(domain,token,path,status,method='GET',zip_binding=None):
    c=LoopbackHTTPS(domain,timeout=60,context=ssl.create_default_context())
    try:
        c.request(method,path,headers={'Authorization':'Basic '+token} if token else {})
        r=c.getresponse(); need(r.status==status,'HTTPS_STATUS')
        if zip_binding:
            h=hashlib.sha256(); n=0
            while block:=r.read(1024*1024): h.update(block); n+=len(block); need(n<=zip_binding['bytes'],'ZIP_SIZE')
            need(n==zip_binding['bytes'] and h.hexdigest()==zip_binding['zip_sha256'],'ZIP_CHANGED'); return True
        raw=r.read(1024*1024+1); need(len(raw)<=1024*1024,'HTTP_BODY_LIMIT'); return raw
    finally: c.close()

def web_accept(domain,token,expected_exports):
    request(domain,None,'/api/v1/health',401)
    health=json.loads(request(domain,token,'/api/v1/health',200)); need(health['live_config_enabled'] is False,'LIVE_ENABLED')
    request(domain,token,'/api/v1/health',405,'POST')
    rows=json.loads(request(domain,token,'/api/v1/jobs?limit=100',200)); need(isinstance(rows,list) and len(rows)==2,'WEB_HISTORY')
    exports=[j for j in rows if j.get('result')]; need(len(exports)==len(expected_exports)==1,'WEB_EXPORT_COUNT')
    j=exports[0]; need(re.fullmatch(r'[0-9a-f-]{36}',j['id']) is not None,'JOB_ID')
    prefix='/api/v1/jobs/'+j['id']; result=json.loads(request(domain,token,prefix+'/result',200)); need(result==j['result'],'WEB_RESULT')
    request(domain,token,prefix+'/download',200,zip_binding=expected_exports[0]); return True

def main(mode):
    need(os.geteuid()==0 and mode in ('--plan','--apply-live-off'),'EXPLICIT_SCOPE')
    os.umask(0o022)
    if mode=='--apply-live-off':
        lock=os.open('/run/lock/ytr-w03-def.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def interrupt(*_): raise InterruptedError('SIGNAL')
        signal.signal(signal.SIGTERM,interrupt)
    a,v,d,r=sources(); fresh,ref=preflight(a,v,d,r)
    if mode=='--plan': print(json.dumps({'status':'W03_DEF_PLAN_READY_REVIEW_REQUIRED','preflight':ref,'transition_authorized':False,'provider_requests':0,'agy_executions':0},indent=2)); return 0
    warnings.simplefilter('error',getpass.GetPassWarning)
    with open('/dev/tty','r') as inp, open('/dev/tty','w') as tty:
        tty.write('Type W03-DEF-CI502-LIVE-OFF to authorize one transition: '); tty.flush(); need(inp.readline().strip()=='W03-DEF-CI502-LIVE-OFF','OWNER_CANCELLED')
        password=getpass.getpass('Existing Web password: ',stream=tty)
    conf=tomllib.loads(plain(CONF).read_text()); need(all(conf.get(k)==x for k,x in {'data':str(DATA),'engine':str(ENGINE),'runtime_profile':'low_memory_v1','media_retention':'export_only','access_mode':'public_domain'}.items()),'OLD_CONFIG'); st=json.loads(plain(STATE).read_bytes()); domain=st['domain']; token=base64.b64encode((st['owner']+':'+password).encode()).decode(); del password
    need(json.loads(request(domain,token,'/api/v1/health',200))['live_config_enabled'] is True,'OLD_LIVE_STATE')
    return transition(a,v,d,r,fresh,ref,conf,st,domain,token)

def transition(a,v,d,r,fresh,ref,conf,st,domain,token):
    parent=HISTORY.parent; parent.mkdir(mode=0o700,exist_ok=True); need(parent.resolve()==parent and parent.stat().st_uid==0 and not parent.stat().st_mode&0o077,'HISTORY_PARENT')
    need(all(p.stat().st_dev==parent.stat().st_dev for p in (APP,ENGINE,REPORT)),'CROSS_FS_MOVE'); HISTORY.mkdir(mode=0o700); syncdir(parent)
    journal=HISTORY/'transition-manifest.json'; o={'schema':'ytr_w03_def_transition_v1','candidate_commit':PIN,'candidate_tree':TREE,'preflight':ref,'checks':{},'steps':[],'errors':[],'provider_requests':0,'agy_executions':0,'usage_queries':0,'actual_video_downloads':0,'real_credentials':0,'live_execution_authorized':False}
    def mark(step): o['steps'].append(step); atomic(journal,jbytes(o))
    phase='prepare'; stopped=False; worker_stopped=False
    try:
        mark('PREPARE_INTENT'); backup=HISTORY/'configuration'; backup.mkdir(mode=0o700)
        o['backup']={}
        for p in (CONF,STATE,CADDY,DROP):
            st0=plain(p).stat(); shutil.copy2(p,backup/p.name); need(digest(p)==digest(backup/p.name),'BACKUP_DIGEST')
            o['backup'][p.name]={'sha256':digest(p),'mode':stat.S_IMODE(st0.st_mode),'uid':st0.st_uid,'gid':st0.st_gid}
        copy_repo(STAGE/'app',HISTORY/'prepared-app',PIN,TREE)
        # Check target Caddy adapter before touching live services. Do not emit secret config.
        raw=fence(CADDY.read_bytes()); candidate=HISTORY/'candidate.Caddyfile'; atomic(candidate,raw)
        adapted=json.loads(out('caddy','adapt','--config',candidate,'--adapter','caddyfile')); need(fence_adapted(adapted),'CADDY_METHOD_FENCE')
        fresh2,ref2=v.snapshot(HERE/'ytr-v2-w03-a-readonly-v2.py'); v.parity(fresh,fresh2); o['last_preflight']=ref2
        mark('PREPARED'); phase='D'; mark('D_STOP_INGRESS_INTENT'); stopped=True; stop_ingress()
        before=snapshot(v,'--inspect-old'); need(before['db']==fresh['db_before'] and before['db_sha256']==fresh['protected_before']['db_file_sha256'] and before['ledger']==fresh['ledger_before'] and before['research']==fresh['protected_before']['research'] and before['exports']==fresh['existing_exports'],'FINAL_IDLE_DRIFT')
        need(before['units'][WORKER]['InvocationID']==fresh['units_before'][WORKER]['InvocationID'] and before['units'][WORKER]['MainPID']==fresh['units_before'][WORKER]['MainPID'] and before['units'][WORKER]['cgroup'].get('cgroup.procs')==1,'WORKER_NOT_IDLE')
        mark('D_STOP_WORKER_INTENT'); run('systemctl','disable','--now',WORKER,timeout=60); need(disabled(WORKER) and out('systemctl','show','-p','ActiveState','--value',WORKER)=='inactive','WORKER_ENABLED'); worker_stopped=True; units_off()
        replace(CONF,toml(config_off(conf))); mark('D_LIVE_OFF'); before=snapshot(v,'--inspect-old'); need(before['db']==fresh['db_before'] and before['db_sha256']==fresh['protected_before']['db_file_sha256'],'DB_AFTER_STOP_DRIFT')
        evidence=HISTORY/'evidence'; evidence.mkdir(mode=0o700); atomic(evidence/'before.json',jbytes(before)); shutil.copy2(plain(DATA/'web.sqlite3'),evidence/'web.sqlite3'); need(digest(evidence/'web.sqlite3')==before['db_sha256'],'DB_BACKUP_DIGEST')
        mark('D_ARCHIVE_ACCEPTANCE_INTENT'); move(REPORT,HISTORY/'acceptance'); REPORT.mkdir(mode=0o700); o['checks']['D']=True; mark('D_COMPLETE')
        phase='E'; mark('E_ARCHIVE_INTENT'); archive_pair(APP,ENGINE,HISTORY,OLD_PIN,OLD_TREE); mark('E_ARCHIVED')
        mark('E_PROMOTE_INTENT'); move(HISTORY/'prepared-app',APP); install_engine(APP,ENGINE,pwd.getpwnam('ytr').pw_gid); tree(APP,PIN,TREE); mark('E_CODE_BOUND')
        mark('E_CONFIG_INTENT'); cfg=config_off(conf); cfg.update(engine_pin=PIN,engine_tree=TREE); replace(CONF,toml(cfg)); st.update(web_pin=PIN,web_tree=TREE,ci_run='52542581517',live_execution_authorized=False); replace(STATE,jbytes(st))
        mark('E_INGRESS_CONFIG_INTENT'); archive=backup/'90-w07-web-source.conf.original'; shutil.copy2(plain(DROP),archive); need(digest(DROP)==digest(archive)==digest(backup/DROP.name),'DROPIN_CHANGED'); DROP.unlink(); syncdir(DROP.parent); replace(CADDY,raw); run('systemctl','daemon-reload'); units_off(); need(disabled(WORKER),'WORKER_ENABLED')
        run('runuser','-u','caddy','--','caddy','validate','--config',CADDY,'--adapter','caddyfile',timeout=60)
        need(out('systemctl','show','-p','WorkingDirectory','--value',WEB)==str(APP) and out('systemctl','show','-p','WorkingDirectory','--value',WORKER)==str(APP),'UNIT_CWD')
        need(not out('systemctl','show','-p','DropInPaths','--value',WEB) and not out('systemctl','show','-p','DropInPaths','--value',WORKER),'UNEXPECTED_OVERRIDE')
        need(not out('systemctl','show','-p','ExecStartPre','--value',WEB),'OLD_GUARD_ACTIVE')
        after=snapshot(v,'--inspect-new'); parity(before,after); need(after['config']=={'pin':PIN,'tree':TREE,'off':True},'NEW_CONFIG'); o['checks']['E']=True; mark('E_COMPLETE')
        phase='F'; mark('F_INGRESS_INTENT'); run('systemctl','enable','--now',SOCK,timeout=60); run('systemctl','enable','--now',PROXY,timeout=60)
        web_accept(domain,token,before['exports']); final=snapshot(v,'--inspect-new'); parity(before,final)
        tree(APP,PIN,TREE); tree(ENGINE,PIN,TREE); tree(HISTORY/'app',OLD_PIN,OLD_TREE); tree(HISTORY/'engine',OLD_PIN,OLD_TREE); tree(a.WEB_RELEASE,a.WEB_PIN,a.WEB_TREE); stage_evidence(a,v,d,r)
        u=final['units']; need(u[WEB]['process_cwd_official'] and u[WEB]['process_module_expected'] and u[WEB]['process_argv0_expected'] and u[WEB]['ActiveState']=='active' and u[WEB]['user_ytr'] and u[WEB]['group_ytr'] and all(u[WEB]['environment_matches'].values()) and u[WEB]['pythonpath_unset'] and u[WEB]['proxy_env_expected'],'WEB_PROCESS')
        need(u[WORKER]['ActiveState']=='inactive' and u[WORKER]['MainPID']==0 and disabled(WORKER),'WORKER_ACTIVE')
        pid=u[WEB]['MainPID']; user=pwd.getpwnam('ytr'); ps=dict(x.split(':',1) for x in (P('/proc')/str(pid)/'status').read_text().splitlines() if ':' in x); need(set(map(int,ps['Uid'].split()))=={user.pw_uid} and set(map(int,ps['Gid'].split()))=={user.pw_gid},'WEB_UID')
        sock=P('/run/ytr-web.sock').stat(); need(sock.st_uid==user.pw_uid and sock.st_gid==grp.getgrnam('caddy').gr_gid,'SOCKET_OWNER')
        need(u[PROXY]['ActiveState']=='active' and u[SOCK]['ActiveState']=='active' and u['socket']['is_socket'] and u['socket']['mode']=='0o660' and not out('ss','-ltnH','sport = :8000'),'SOCKET_CONTRACT'); run('fail2ban-client','status','ytr-http-auth')
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
            conn.settimeout(15); conn.connect('/run/ytr-web.sock'); conn.sendall(('GET /api/v1/health HTTP/1.1\r\nHost: '+domain+'\r\nConnection: close\r\n\r\n').encode()); need(b' 403 ' in conn.recv(4096).split(b'\r\n',1)[0],'DIRECT_SOCKET_AUTH')
        need(all(not (REPORT/n).exists() for n in ('activation.json','activation-runtime.json','operation.json','preflight.json')),'OLD_SLOT_REUSED')
        need(tomllib.loads(CONF.read_text())==cfg and json.loads(STATE.read_bytes())==st and CADDY.read_bytes()==raw,'FINAL_BINDING')
        for n in (WORKER,WEB,SOCK,PROXY): need(plain(P('/etc/systemd/system')/n).read_bytes()==plain(APP/'scripts'/n).read_bytes(),'FINAL_UNIT_DRIFT')
        need(not (ETC/'credentials').exists() and not (ETC/'credentials').is_symlink(),'CREDENTIAL_PATH_PRESENT')
        atomic(evidence/'after.json',jbytes(final)); o['evidence']={n:digest(evidence/n) for n in ('before.json','after.json','web.sqlite3')}; need(o['evidence']['web.sqlite3']==before['db_sha256'],'BACKUP_DRIFT'); o['checks'].update({f'F{i:02d}':True for i in range(1,13)}); o['checks']['F']=True; o['status']='V2_W03_TARGET_OFFLINE_COLLECTED_REVIEW_REQUIRED'; mark('F_COMPLETE')
    except BaseException as e:
        code=str(e) if isinstance(e,ValueError) else ''; o['errors'].append({'phase':phase,'type':type(e).__name__,'code':code if re.fullmatch(r'[A-Z0-9_]+',code) else 'REVIEW_REQUIRED'})
        if stopped:
            try: stop_ingress(); o['failure_ingress_stopped']=True
            except BaseException: o['errors'].append({'phase':'failure_ingress','code':'REVIEW_REQUIRED'})
            if worker_stopped:
                try: need(disabled(WORKER) and out('systemctl','show','-p','ActiveState','--value',WORKER)=='inactive','WORKER_STATE'); replace(CONF,toml(config_off(tomllib.loads(CONF.read_text())))); o['failure_live_off_verified']=True
                except BaseException: o['errors'].append({'phase':'failure_live_off','code':'REVIEW_REQUIRED'})
        o['worker_stop_verified']=worker_stopped; o['ingress_stop_attempted']=stopped; o['status']='W03_DEF_BLOCKED_REVIEW_REQUIRED'; mark('STOPPED_REVIEW_NO_RETRY')
    finally:
        del token
    print('RESULT='+str(journal)); print('SHA256='+digest(journal)); print(json.dumps(o,indent=2)); return 0 if o.get('status')=='V2_W03_TARGET_OFFLINE_COLLECTED_REVIEW_REQUIRED' else 2

if __name__=='__main__':
    try:
        need(len(sys.argv)==2,'EXPLICIT_SCOPE'); mode=sys.argv[1]
        sys.exit(inspect(mode) if mode in ('--inspect-old','--inspect-new') else main(mode))
    except Exception as e:
        print('W03_DEF_BLOCKED:'+type(e).__name__,file=sys.stderr); sys.exit(2)
