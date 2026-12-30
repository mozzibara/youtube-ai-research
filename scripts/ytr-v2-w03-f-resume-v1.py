#!/usr/bin/env python3
"""F-only recovery; never run D/E, Worker, providers, or mutate research data."""
import base64, datetime, fcntl, getpass, grp, hashlib, importlib.util, json, os, pathlib, pwd, re, signal, socket, stat, sys, tomllib, warnings
P = pathlib.Path
HERE = P(__file__).resolve().parent
V1_SHA = '4e8f1b1810a271efe239fa2781f52f7985893126c6fd1cfa7050424c883fbb8a'
MANIFEST_SHA = 'fd073e2faac0009adb4d60675a5b6747286721c7fdbff699784445117672d716'
BEFORE_SHA = '4d28dd5fbd03c78082865b37566d3ef24b0cc040fc9066a7a312b6928d0bbc0a'
DB_SHA = 'cb886a0ff8ebf73ad3b3835e3d7c4d8b157753ce3761b25c604c1adc6b36fa32'
REVIEW_SHA = 'abefdb4dd8ec38384e0b1d38764e66ce595f01de3f1388a89b20ae6760c68112'
TLS_ROOT = P('/var/lib/ytr-caddy')
AUTO = 'caddy/autosave.json'
TLS_OLD = dict(entries=16,regular_bytes=6939,inventory_sha256='3899ea8e2c2e024b9f9aaae6eadc4369f153baecda484b2155424a0325498df1',content_hashed=False)
TLS_STOPPED = dict(entries=16,regular_bytes=7095,inventory_sha256='1227adbfdcd96831678ed6a75fdd57b3c9f4805db60d2e1be8793df58233966b',content_hashed=False)
ZERO = ('provider_requests','agy_executions','usage_queries','actual_video_downloads','real_credentials')
KEYS = ('db','db_sha256','ledger','exports','research','history','control','reports','dependencies')


def need(ok,code):
    if not ok: raise ValueError(code)


def digest(p):
    with P(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def load():
    p=HERE/'ytr-v2-w03-def-v1.py'; s=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o022 and digest(p)==V1_SHA,'DEF_SOURCE')
    spec=importlib.util.spec_from_file_location('_def_v1',p); h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h); return h


def compact(obj):
    # Match Go compact JSON size for this ASCII configuration; escape HTML like encoding/json.
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e').replace('\u2028','\\u2028').replace('\u2029','\\u2029').encode()


def tls_inventory(root):
    root=P(root); need(root.is_dir() and root.resolve()==root,'TLS_ROOT')
    out={}; h=hashlib.sha256(); size=0
    def err(e): raise e
    for parent,dirs,files in os.walk(root,followlinks=False,onerror=err):
        dirs.sort(); files.sort()
        for name in dirs+files:
            p=P(parent)/name; s=p.lstat(); rel=p.relative_to(root).as_posix()
            need(not stat.S_ISLNK(s.st_mode) and (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)),'TLS_FILE_TYPE')
            need(len(out)<50000,'TLS_FILE_LIMIT')
            if stat.S_ISREG(s.st_mode): size+=s.st_size; need(size<=8*1024**3,'TLS_BYTE_LIMIT')
            row=[str(root),rel,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_nlink]
            out[rel]=row+[s.st_dev,s.st_ino,s.st_ctime_ns]
            h.update(json.dumps(row,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
    return out,dict(entries=len(out),regular_bytes=size,inventory_sha256=h.hexdigest(),content_hashed=False)


def saved_config(root, expected):
    p=P(root)/AUTO; s=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not s.st_mode&0o077 and s.st_size<=1024*1024,'AUTOSAVE_IDENTITY')
    raw=p.read_bytes(); t=p.lstat()
    need((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns),'AUTOSAVE_RACE')
    need(json.loads(raw)==expected,'AUTOSAVE_CONFIG_MISMATCH')
    return len(raw)


def attribute(old,new,saved_size):
    delta=len(compact(new))-len(compact(old))
    need(old!=new and delta==TLS_STOPPED['regular_bytes']-TLS_OLD['regular_bytes'] and saved_size==len(compact(new)),'AUTOSAVE_SIZE_DELTA_UNEXPLAINED')
    return dict(autosave_matches_fenced_config=True,adapted_delta_bytes=delta,saved_bytes=saved_size,historical_file_level_parity_proven=False)


def tls_parity(old,new):
    need(set(old)==set(new) and AUTO in old,'TLS_ENTRY_SET_DRIFT')
    need(all(old[k]==new[k] for k in old if k!=AUTO),'TLS_NON_AUTOSAVE_DRIFT')
    a,b=old[AUTO],new[AUTO]
    need(a[:5]==b[:5] and a[5]==b[5] and a[7]==b[7],'AUTOSAVE_METADATA_DRIFT')
    return a!=b


def preservation(h,before,current):
    for k in KEYS: need(before[k]==current[k],'PRESERVATION_'+k.upper())
    # Reuse original non-TLS protected/report gates, without mutating either report.
    h.parity(before,dict(current,tls_metadata=before['tls_metadata']))


def stopped(h):
    h.units_off(); need(h.disabled(h.WORKER) and h.disabled(h.SOCK) and h.disabled(h.PROXY),'STOPPED_UNIT_ENABLE_STATE')


def bindings(h,a,v,d,r,m,before):
    hist=h.HISTORY; backup=hist/'configuration'
    for name,entry in m['backup'].items(): h.checked(backup/name,entry['sha256'])
    h.checked(backup/'90-w07-web-source.conf.original',m['backup']['90-w07-web-source.conf']['sha256'])
    h.checked(hist/'evidence/web.sqlite3',DB_SHA)
    for k in ('preflight','last_preflight'):
        ref=m[k]; need(ref['reviewed_rebase_sha256']==REVIEW_SHA,'REBASE_BINDING'); h.checked(P(ref['path']),ref['sha256'])
    last=json.loads(P(m['last_preflight']['path']).read_bytes())
    for k,source in [('db','db_before'),('ledger','ledger_before'),('exports','existing_exports')]: need(before[k]==last[source],'BEFORE_BINDING_'+k.upper())
    need(before['db_sha256']==last['protected_before']['db_file_sha256']==DB_SHA and before['research']==last['protected_before']['research'] and before['tls_metadata']==TLS_OLD,'BEFORE_BINDING')
    cfg=h.config_off(tomllib.loads((backup/'web.toml').read_text())); cfg.update(engine_pin=h.PIN,engine_tree=h.TREE)
    state=json.loads((backup/'installation.json').read_bytes()); state.update(web_pin=h.PIN,web_tree=h.TREE,ci_run='52542581517',live_execution_authorized=False)
    raw=h.fence((backup/'Caddyfile').read_bytes())
    need(tomllib.loads(h.plain(h.CONF).read_text())==cfg and json.loads(h.plain(h.STATE).read_bytes())==state and h.plain(h.CADDY).read_bytes()==raw and h.plain(hist/'candidate.Caddyfile').read_bytes()==raw,'FINAL_BINDING')
    for p in (h.CONF,h.STATE,h.CADDY):
        s=p.stat(); ent=m['backup'][p.name]; need((stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)==(ent['mode'],ent['uid'],ent['gid']),'CONFIG_METADATA')
    need(not h.DROP.exists() and not h.DROP.is_symlink() and h.REPORT.is_dir() and not any(h.REPORT.iterdir()) and not (h.ETC/'credentials').exists() and not (h.ETC/'credentials').is_symlink(),'OLD_SLOT_OR_CREDENTIAL')
    for path,pin,tree in ((h.APP,h.PIN,h.TREE),(h.ENGINE,h.PIN,h.TREE),(hist/'app',h.OLD_PIN,h.OLD_TREE),(hist/'engine',h.OLD_PIN,h.OLD_TREE),(a.WEB_RELEASE,a.WEB_PIN,a.WEB_TREE)): h.tree(path,pin,tree)
    need(not (h.APP/'.git/objects/info/alternates').exists() and not (h.APP/'.git/objects/info/alternates').is_symlink(),'APP_ALTERNATES')
    archived_index=P(h.git(hist/'engine','rev-parse','--path-format=absolute','--git-path','index'))
    need(archived_index.parent.parent==hist/'app/.git/worktrees' and h.digest(h.plain(hist/'linked-metadata/index'))==a.OLD_INDEX,'ARCHIVED_INDEX_BINDING')
    h.stage_evidence(a,v,d,r)
    for n in (h.WORKER,h.WEB,h.SOCK,h.PROXY):
        need(h.plain(P('/etc/systemd/system')/n).read_bytes()==h.plain(h.APP/'scripts'/n).read_bytes(),'BASE_UNIT_DRIFT')
        need(not h.out('systemctl','show','-p','DropInPaths','--value',n) and h.out('systemctl','show','-p','NeedDaemonReload','--value',n)=='no','UNIT_OVERRIDE_OR_RELOAD')
    need(not h.out('systemctl','show','-p','ExecStartPre','--value',h.WEB) and not h.out('systemctl','show','-p','TriggeredBy','--value',h.WORKER),'OLD_GUARD_OR_WORKER_TRIGGER')
    for n in (h.WORKER,h.WEB): need(h.out('systemctl','show','-p','WorkingDirectory','--value',n)==str(h.APP),'UNIT_CWD')
    return cfg,state


def adapt(h,path):
    # Adapter only, not validate/run/ACME; private network, output held in memory.
    return json.loads(h.out('unshare','--net','--','caddy','adapt','--config',path,'--adapter','caddyfile',timeout=60))


def manifest_contract(h,m):
    need(m['schema']=='ytr_w03_def_transition_v1' and (m['candidate_commit'],m['candidate_tree'])==(h.PIN,h.TREE) and m['checks']=={'D':True,'E':True} and m['status']=='W03_DEF_BLOCKED_REVIEW_REQUIRED' and m['steps'][-1]=='STOPPED_REVIEW_NO_RETRY' and 'E_COMPLETE' in m['steps'] and 'F_INGRESS_INTENT' in m['steps'],'FAILED_MANIFEST_SCOPE')
    need(m['errors']==[{'phase':'F','type':'ValueError','code':'PRESERVATION_DRIFT'}] and all(m[k] is True for k in ('failure_ingress_stopped','failure_live_off_verified','worker_stop_verified','ingress_stop_attempted')) and all(type(m[k]) is int and m[k]==0 for k in ZERO) and m['live_execution_authorized'] is False,'FAILED_MANIFEST_STATE')


def preflight(h):
    hist=h.HISTORY; m=json.loads(h.checked(hist/'transition-manifest.json',MANIFEST_SHA).read_bytes()); manifest_contract(h,m)
    before=json.loads(h.checked(hist/'evidence/before.json',BEFORE_SHA).read_bytes()); stopped(h)
    a,v,d,r=h.sources(); cfg,state=bindings(h,a,v,d,r,m,before)
    current=h.snapshot(v,'--inspect-new'); preservation(h,before,current)
    need(current['config']=={'pin':h.PIN,'tree':h.TREE,'off':True} and current['tls_metadata']==TLS_STOPPED,'STOPPED_BASELINE_DRIFT')
    old=adapt(h,hist/'configuration/Caddyfile'); new=adapt(h,h.CADDY)
    need(h.fence_adapted(new),'CADDY_METHOD_FENCE')
    meta,total=tls_inventory(TLS_ROOT); need(total==TLS_STOPPED,'TLS_BASELINE_DRIFT')
    review=attribute(old,new,saved_config(TLS_ROOT,new)); need(tls_inventory(TLS_ROOT)==(meta,total),'TLS_BASELINE_UNSTABLE')
    stopped(h); return (a,v,d,r,m,before,cfg,state,new,meta,review)


def live_checks(h,final,domain):
    u=final['units']; w=u[h.WORKER]; web=u[h.WEB]
    need(w['ActiveState']=='inactive' and w['MainPID']==0 and h.disabled(h.WORKER),'WORKER_ACTIVE')
    need(web['ActiveState']=='active' and all(web[k] for k in ('process_cwd_official','process_module_expected','process_argv0_expected','user_ytr','group_ytr','pythonpath_unset','proxy_env_expected')) and all(web['environment_matches'].values()),'WEB_PROCESS')
    pid=web['MainPID']; user=pwd.getpwnam('ytr'); ps=dict(x.split(':',1) for x in (P('/proc')/str(pid)/'status').read_text().splitlines() if ':' in x)
    need(set(map(int,ps['Uid'].split()))=={user.pw_uid} and set(map(int,ps['Gid'].split()))=={user.pw_gid},'WEB_UID')
    s=P('/run/ytr-web.sock').lstat(); need(stat.S_ISSOCK(s.st_mode) and stat.S_IMODE(s.st_mode)==0o660 and s.st_uid==user.pw_uid and s.st_gid==grp.getgrnam('caddy').gr_gid,'SOCKET_OWNER')
    need(u[h.PROXY]['ActiveState']==u[h.SOCK]['ActiveState']==u['fail2ban.service']['ActiveState']=='active' and u['socket']['is_socket'] and u['socket']['mode']=='0o660' and all(h.out('systemctl','is-enabled',n)=='enabled' for n in (h.PROXY,h.SOCK)),'INGRESS_STATE')
    listeners=h.out('ss','-ltnpH'); need(not re.search(r'\bpid='+str(pid)+r'\b',listeners) and not h.out('ss','-ltnH','sport = :8000'),'BACKEND_TCP_LISTENER')
    h.run('fail2ban-client','status','ytr-http-auth')
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
        conn.settimeout(15); conn.connect('/run/ytr-web.sock'); conn.sendall(('GET /api/v1/health HTTP/1.1\r\nHost: '+domain+'\r\nConnection: close\r\n\r\n').encode()); need(b' 403 ' in conn.recv(4096).split(b'\r\n',1)[0],'DIRECT_SOCKET_AUTH')


def resume(h,ctx,token,journal_dir):
    a,v,d,r,m,before,cfg,state,new,meta,review=ctx
    journal=journal_dir/'recovery-manifest.json'; o={'schema':'ytr_w03_f_resume_v1','candidate_commit':h.PIN,'candidate_tree':h.TREE,'original_manifest_sha256':MANIFEST_SHA,'before_sha256':BEFORE_SHA,'checks':{},'steps':[],'errors':[],'tls_review':review,'live_execution_authorized':False,**dict.fromkeys(ZERO,0)}
    started=False
    def mark(step): o['steps'].append(step); h.atomic(journal,h.jbytes(o))
    def check(name): o['checks'][name]=True; mark(name)
    try:
        mark('F_RESUME_INTENT'); stopped(h)
        h.atomic(journal_dir/'tls-stopped.json',h.jbytes(meta))
        need(tls_inventory(TLS_ROOT)[0]==meta and saved_config(TLS_ROOT,new)==review['saved_bytes'],'TLS_CHANGED_BEFORE_START')
        need(tomllib.loads(h.CONF.read_text())==cfg and json.loads(h.STATE.read_bytes())==state,'CONFIG_CHANGED_BEFORE_START')
        mark('F_INGRESS_INTENT'); started=True
        since=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        h.run('systemctl','enable','--now',h.SOCK,timeout=60); h.run('systemctl','enable','--now',h.PROXY,timeout=60)
        h.web_accept(state['domain'],token,before['exports']); check('F10')
        final=h.snapshot(v,'--inspect-new'); h.atomic(journal_dir/'observed.json',h.jbytes(final))
        o['preservation_differences']=[k for k in KEYS if before[k]!=final[k]]; preservation(h,before,final)
        check('F07'); check('F08')
        bindings(h,a,v,d,r,m,before); check('F01'); check('F02'); check('F03')
        need(final['config']=={'pin':h.PIN,'tree':h.TREE,'off':True},'NEW_CONFIG'); check('F05'); check('F06')
        live_checks(h,final,state['domain']); check('F04'); check('F09')
        after,total=tls_inventory(TLS_ROOT); h.atomic(journal_dir/'tls-active.json',h.jbytes(after)); need(total==final['tls_metadata'],'TLS_SNAPSHOT_DRIFT')
        o['tls_changed_entry_count']=sum(meta.get(k)!=after.get(k) for k in set(meta)|set(after))
        o['autosave_metadata_changed']=tls_parity(meta,after); need(saved_config(TLS_ROOT,new)==review['saved_bytes'] and tls_inventory(TLS_ROOT)==(after,total),'TLS_FINAL_UNSTABLE')
        need(not h.out('journalctl','--since',since,'--priority=0..3','--no-pager','--quiet','-u',h.WEB,'-u',h.WORKER,'-u',h.PROXY,'-u',h.SOCK),'JOURNAL_ERROR')
        need(h.disabled(h.WORKER) and h.out('systemctl','show','-p','ActiveState','--value',h.WORKER)=='inactive' and tomllib.loads(h.CONF.read_text())==cfg,'FINAL_LIVE_OFF')
        check('F11')
        h.checked(h.HISTORY/'transition-manifest.json',MANIFEST_SHA); h.checked(h.HISTORY/'evidence/before.json',BEFORE_SHA); h.checked(h.HISTORY/'evidence/web.sqlite3',DB_SHA)
        h.atomic(journal_dir/'after.json',h.jbytes(final)); o['evidence']={'after.json':digest(journal_dir/'after.json'),'original_manifest':MANIFEST_SHA,'before.json':BEFORE_SHA,'db_backup':DB_SHA,'tls_before':TLS_STOPPED,'tls_after':total,**{n:digest(journal_dir/n) for n in ('tls-stopped.json','tls-active.json','observed.json')}}; check('F12')
        need(set(o['checks'])=={f'F{i:02d}' for i in range(1,13)},'F_CHECK_SET')
        o['status']='V2_W03_F_RESUME_COLLECTED_REVIEW_REQUIRED'; mark('F_COMPLETE')
    except BaseException as e:
        code=str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,120}',str(e)) else 'REVIEW_REQUIRED'
        o['errors'].append({'type':type(e).__name__,'code':code})
        if started:
            for unit in (h.PROXY,h.SOCK):
                try: h.run('systemctl','disable','--now',unit,timeout=60)
                except BaseException: pass
            try: h.run('systemctl','stop',h.WEB,timeout=60)
            except BaseException: pass
            try: stopped(h); o['failure_ingress_stopped']=True
            except BaseException: o['failure_ingress_stopped']=False
            try: o['failure_live_off_verified']=tomllib.loads(h.CONF.read_text())==cfg and h.disabled(h.WORKER) and h.out('systemctl','show','-p','ActiveState','--value',h.WORKER)=='inactive'
            except BaseException: o['failure_live_off_verified']=False
        o['status']='W03_F_RESUME_BLOCKED_REVIEW_REQUIRED'; mark('STOPPED_REVIEW_NO_RETRY')
    print('RESULT='+str(journal)); print('SHA256='+digest(journal)); print(json.dumps(o,indent=2)); return 0 if o['status']=='V2_W03_F_RESUME_COLLECTED_REVIEW_REQUIRED' else 2


def main():
    need(os.geteuid()==0 and sys.argv[1:] in (['--plan'],['--resume-f-live-off']),'EXPLICIT_SCOPE')
    h=load(); mode=sys.argv[1]; journal_dir=h.HISTORY/'f-resume-v1'
    need(not journal_dir.exists() and not journal_dir.is_symlink(),'F_RESUME_ALREADY_EXISTS')
    if mode=='--resume-f-live-off':
        lock=os.open('/run/lock/ytr-w03-def.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600); fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def interrupt(*_): raise InterruptedError('SIGNAL')
        signal.signal(signal.SIGTERM,interrupt)
    if mode=='--plan':
        ctx=preflight(h); print(json.dumps({'status':'W03_F_RESUME_PLAN_READY_REVIEW_REQUIRED','tls_review':ctx[-1],'recovery_authorized':False},indent=2)); return 0
    warnings.simplefilter('error',getpass.GetPassWarning)
    with open('/dev/tty','r') as inp,open('/dev/tty','w') as tty:
        tty.write('Type W03-F-CI502-LIVE-OFF to authorize F only: '); tty.flush(); need(inp.readline().strip()=='W03-F-CI502-LIVE-OFF','OWNER_CANCELLED')
        password=getpass.getpass('Existing Web password: ',stream=tty)
    # One complete preflight after owner confirmation, immediately before start.
    ctx=preflight(h); token=base64.b64encode((ctx[7]['owner']+':'+password).encode()).decode(); del password
    journal_dir.mkdir(mode=0o700); h.syncdir(journal_dir.parent)
    return resume(h,ctx,token,journal_dir)


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        code=str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,120}',str(e)) else 'REVIEW_REQUIRED'
        print('W03_F_RESUME_BLOCKED:'+type(e).__name__+':'+code,file=sys.stderr); sys.exit(2)
