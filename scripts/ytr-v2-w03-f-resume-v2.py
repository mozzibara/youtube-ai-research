#!/usr/bin/env python3
"""F-only V2: reviewed autosave rebase and bounded HTTPS readiness."""
import base64, datetime, fcntl, getpass, hashlib, http.client, importlib.util, json, os, pathlib, re, signal, socket, ssl, stat, sys, time, tomllib, warnings
P=pathlib.Path
HERE=P(__file__).resolve().parent
V1_SHA='6548a1d0b4d5045e3d0af9c52b30b4f22eec557bfcef36ef1c273d00185bc7fc'
FAILED_SHA='c68a493eb7439050bd4eeedc1e3fa691e78b943b4d1c6301fc0eef11f6cb8420'
OLD_TLS_SHA='1227adbfdcd96831678ed6a75fdd57b3c9f4805db60d2e1be8793df58233966b'
NEW_TLS_SHA='33f2872f153cfb41c4c86d5f2861622006a5afe692d0e99d7570990eb826d8d8'
SUCCESS='V2_W03_F_RESUME_V2_COLLECTED_REVIEW_REQUIRED'


def need(ok,code):
    if not ok: raise ValueError(code)


def load():
    p=HERE/'ytr-v2-w03-f-resume-v1.py'; s=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o022 and hashlib.sha256(p.read_bytes()).hexdigest()==V1_SHA,'F_V1_SOURCE')
    spec=importlib.util.spec_from_file_location('_f_v1',p); f=importlib.util.module_from_spec(spec); spec.loader.exec_module(f); return f


def prior_contract(f,h,m):
    need(m['schema']=='ytr_w03_f_resume_v1' and (m['candidate_commit'],m['candidate_tree'])==(h.PIN,h.TREE) and m['original_manifest_sha256']==f.MANIFEST_SHA and m['before_sha256']==f.BEFORE_SHA,'PRIOR_F_BINDING')
    need(m['status']=='W03_F_RESUME_BLOCKED_REVIEW_REQUIRED' and m['checks']=={} and m['steps']==['F_RESUME_INTENT','F_INGRESS_INTENT','STOPPED_REVIEW_NO_RETRY'] and m['errors']==[{'type':'ConnectionRefusedError','code':'REVIEW_REQUIRED'}],'PRIOR_F_SCOPE')
    need(m['failure_ingress_stopped'] is True and m['failure_live_off_verified'] is True and m['live_execution_authorized'] is False and all(type(m[k]) is int and m[k]==0 for k in f.ZERO),'PRIOR_F_STATE')
    need(m['tls_review']==dict(autosave_matches_fenced_config=True,adapted_delta_bytes=156,saved_bytes=1512,historical_file_level_parity_proven=False),'PRIOR_F_TLS')


def aggregate(meta,root):
    # Original inventory ordering is retained in the JSON object.
    h=hashlib.sha256(); size=0
    for name,row in meta.items():
        need(isinstance(row,list) and len(row)==11 and row[:2]==[str(root),name] and all(type(x) is int for x in row[2:]),'PRIOR_TLS_ROW')
        need(stat.S_ISREG(row[2]) or stat.S_ISDIR(row[2]),'PRIOR_TLS_TYPE')
        if stat.S_ISREG(row[2]): size+=row[5]
        h.update(json.dumps(row[:8],ensure_ascii=True,separators=(',',':')).encode()+b'\n')
    return dict(entries=len(meta),regular_bytes=size,inventory_sha256=h.hexdigest(),content_hashed=False)


def preflight(f,h):
    prior=h.HISTORY/'f-resume-v1'; m=json.loads(h.checked(prior/'recovery-manifest.json',FAILED_SHA).read_bytes()); prior_contract(f,h,m)
    path=h.plain(prior/'tls-stopped.json'); s=path.stat(); need(s.st_uid==0 and not s.st_mode&0o077,'PRIOR_TLS_IDENTITY'); raw=path.read_bytes(); old=json.loads(raw)
    expected=dict(f.TLS_STOPPED,inventory_sha256=OLD_TLS_SHA); current=dict(expected,inventory_sha256=NEW_TLS_SHA)
    need(aggregate(old,f.TLS_ROOT)==expected,'PRIOR_TLS_AGGREGATE')
    f.stopped(h); meta,total=f.tls_inventory(f.TLS_ROOT); need(total==current,'CURRENT_TLS_AGGREGATE'); f.tls_parity(old,meta)
    need(old[f.AUTO]!=meta[f.AUTO],'EXPECTED_AUTOSAVE_DRIFT')
    # Only this checked V1 instance is rebased; source and prior evidence stay immutable.
    f.TLS_STOPPED=current; ctx=f.preflight(h); need(ctx[9]==meta and f.tls_inventory(f.TLS_ROOT)==(meta,total),'CURRENT_TLS_UNSTABLE')
    need(path.read_bytes()==raw,'PRIOR_TLS_CHANGED'); return ctx,hashlib.sha256(raw).hexdigest()


def properties(h,unit,timeout):
    keys=('ActiveState','SubState','MainPID','InvocationID','NRestarts','Result')
    raw=h.out('systemctl','show',unit,*['--property='+k for k in keys],timeout=timeout)
    return dict(x.split('=',1) for x in raw.splitlines() if '=' in x)


def listener_owned(raw,pid):
    rows=raw.splitlines()
    if not rows: return False
    for row in rows:
        pids={int(x) for x in re.findall(r'\bpid=(\d+)\b',row)}
        need(pids=={pid},'FOREIGN_443_LISTENER')
    return True


def probe(domain,timeout,port=443):
    # TLS hostname and CA checks retained; no credential or mutation.
    deadline=time.monotonic()+timeout
    def remaining():
        left=deadline-time.monotonic(); need(left>0,'READINESS_TIMEOUT'); return left
    class Loopback(http.client.HTTPSConnection):
        def connect(self):
            raw=socket.create_connection(('127.0.0.1',port),timeout=remaining())
            try:
                raw.settimeout(remaining()); self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
            except BaseException: raw.close(); raise
    conn=Loopback(domain,timeout=timeout,context=ssl.create_default_context())
    try:
        conn.connect(); conn.sock.settimeout(remaining()); conn.request('GET','/api/v1/health'); conn.sock.settimeout(remaining()); response=conn.getresponse(); need(response.status==401,'READINESS_HTTP_STATUS')
    finally: conn.close()


def wait_ready(observe,attempt,trace,seconds=30,interval=.25):
    start=time.monotonic(); deadline=start+seconds; identity=None
    trace.update(polls=0,refusals=0,listener_missing=0,stage='UNIT_STATE')
    try:
        while True:
            left=deadline-time.monotonic(); need(left>0,'READINESS_TIMEOUT')
            trace['polls']+=1; trace['stage']='UNIT_STATE'; current,listen=observe(deadline)
            if identity is None: identity=current
            need(current==identity,'READINESS_IDENTITY_DRIFT')
            trace['stage']='LISTENER'
            if not listen: trace['listener_missing']+=1
            else:
                trace['stage']='HTTPS_401'; left=deadline-time.monotonic(); need(left>0,'READINESS_TIMEOUT')
                try: attempt(left)
                except ConnectionRefusedError: trace['refusals']+=1
                else:
                    need(time.monotonic()<=deadline,'READINESS_TIMEOUT'); trace['stage']='READY'; return identity
            time.sleep(max(0,min(interval,deadline-time.monotonic())))
    finally: trace['elapsed_ms']=round((time.monotonic()-start)*1000,3)


def observe(h,deadline):
    def remaining():
        left=deadline-time.monotonic(); need(left>0,'READINESS_TIMEOUT'); return min(5,left)
    # Each subprocess is bounded independently by remaining deadline.
    proxy=properties(h,h.PROXY,remaining()); sock=properties(h,h.SOCK,remaining()); worker=properties(h,h.WORKER,remaining())
    need(proxy.get('ActiveState')=='active' and proxy.get('SubState')=='running' and proxy.get('Result')=='success' and proxy.get('NRestarts')=='0','CADDY_NOT_RUNNING')
    need(sock.get('ActiveState')=='active' and worker.get('ActiveState')=='inactive' and worker.get('MainPID')=='0','READINESS_UNIT_STATE')
    need(h.out('systemctl','is-enabled',h.WORKER,timeout=remaining(),ok=False) in ('disabled','masked','masked-runtime'),'WORKER_ENABLED')
    pid=int(proxy['MainPID']); inv=proxy.get('InvocationID',''); need(pid>0 and re.fullmatch(r'[0-9a-f]{32}',inv),'CADDY_IDENTITY')
    listen=listener_owned(h.out('ss','-ltnpH','sport = :443',timeout=remaining()),pid); return (pid,inv),listen


def resume(f,h,ctx,prior_sha,token,directory):
    a,v,d,r,m,before,cfg,state,new,meta,review=ctx; journal=directory/'recovery-manifest.json'
    o=dict(schema='ytr_w03_f_resume_v2',candidate_commit=h.PIN,candidate_tree=h.TREE,original_manifest_sha256=f.MANIFEST_SHA,prior_f_manifest_sha256=FAILED_SHA,prior_tls_stopped_sha256=prior_sha,before_sha256=f.BEFORE_SHA,checks={},steps=[],errors=[],tls_review=review,live_execution_authorized=False,**dict.fromkeys(f.ZERO,0)); started=False; stage='PRE_START'
    def mark(s): o['steps'].append(s); h.atomic(journal,h.jbytes(o))
    def check(*names):
        for n in names: o['checks'][n]=True; mark(n)
    def binding_prior():
        h.checked(h.HISTORY/'f-resume-v1/recovery-manifest.json',FAILED_SHA); h.checked(h.HISTORY/'f-resume-v1/tls-stopped.json',prior_sha)
    try:
        mark('F_RESUME_INTENT'); f.stopped(h); binding_prior()
        h.atomic(directory/'tls-stopped.json',h.jbytes(meta)); need(f.tls_inventory(f.TLS_ROOT)[0]==meta and f.saved_config(f.TLS_ROOT,new)==review['saved_bytes'],'TLS_CHANGED_BEFORE_START')
        need(tomllib.loads(h.CONF.read_text())==cfg and json.loads(h.STATE.read_bytes())==state,'CONFIG_CHANGED_BEFORE_START')
        stage='INGRESS_START'; mark('F_INGRESS_INTENT'); started=True; since=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S.%f UTC')
        h.run('systemctl','enable','--now',h.SOCK,timeout=60); h.run('systemctl','enable','--now',h.PROXY,timeout=60)
        stage='READINESS'; o['readiness']={}; ident=wait_ready(lambda deadline:observe(h,deadline),lambda left:probe(state['domain'],left),o['readiness']); mark('INGRESS_READY')
        stage='WEB_ACCEPT'; original=h.request
        def tracked(domain,token,path,status,method='GET',zip_binding=None):
            # Fixed labels only; no URL, password, response or job ID in evidence.
            o['web_stage']={401:'AUTH_REQUIRED',405:'METHOD_FENCE'}.get(status,'ZIP' if zip_binding else 'HEALTH' if path=='/api/v1/health' else 'HISTORY' if '?' in path else 'RESULT')
            return original(domain,token,path,status,method,zip_binding)
        h.request=tracked
        try: h.web_accept(state['domain'],token,before['exports'])
        finally: h.request=original
        check('F10'); stage='PRESERVATION'
        final=h.snapshot(v,'--inspect-new'); h.atomic(directory/'observed.json',h.jbytes(final)); o['preservation_differences']=[k for k in f.KEYS if before[k]!=final[k]]; f.preservation(h,before,final); check('F07','F08')
        stage='BINDINGS'; f.bindings(h,a,v,d,r,m,before); check('F01','F02','F03'); need(final['config']=={'pin':h.PIN,'tree':h.TREE,'off':True},'NEW_CONFIG'); check('F05','F06')
        stage='LIVE_CHECKS'; f.live_checks(h,final,state['domain']); check('F04','F09')
        stage='TLS_FINAL'; after,total=f.tls_inventory(f.TLS_ROOT); h.atomic(directory/'tls-active.json',h.jbytes(after)); need(total==final['tls_metadata'],'TLS_SNAPSHOT_DRIFT'); o['autosave_metadata_changed']=f.tls_parity(meta,after); need(f.saved_config(f.TLS_ROOT,new)==review['saved_bytes'] and f.tls_inventory(f.TLS_ROOT)==(after,total),'TLS_FINAL_UNSTABLE')
        stage='FINAL_GATES'; need(not h.out('journalctl','--since',since,'--priority=0..3','--no-pager','--quiet','-u',h.WEB,'-u',h.WORKER,'-u',h.PROXY,'-u',h.SOCK),'JOURNAL_ERROR'); need(observe(h,time.monotonic()+10)==(ident,True),'CADDY_IDENTITY_DRIFT'); need(tomllib.loads(h.CONF.read_text())==cfg,'FINAL_LIVE_OFF'); check('F11')
        binding_prior(); h.checked(h.HISTORY/'transition-manifest.json',f.MANIFEST_SHA); h.checked(h.HISTORY/'evidence/before.json',f.BEFORE_SHA); h.checked(h.HISTORY/'evidence/web.sqlite3',f.DB_SHA)
        h.atomic(directory/'after.json',h.jbytes(final)); o['evidence']={n:f.digest(directory/n) for n in ('after.json','observed.json','tls-stopped.json','tls-active.json')}; o['tls_after']=total; check('F12'); need(set(o['checks'])=={f'F{i:02d}' for i in range(1,13)},'F_CHECK_SET'); o['status']=SUCCESS; mark('F_COMPLETE')
    except BaseException as e:
        code=str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,120}',str(e)) else 'CONNECTION_REFUSED' if isinstance(e,ConnectionRefusedError) else 'TLS_VALIDATION' if isinstance(e,ssl.SSLError) else 'REVIEW_REQUIRED'
        o['errors'].append(dict(stage=stage,type=type(e).__name__,code=code))
        if started:
            # Diagnostic collection must not obstruct ingress shutdown.
            try:
                o['failure_units']={u:properties(h,u,3) for u in (h.PROXY,h.SOCK,h.WEB,h.WORKER)}; mark('FAILURE_OBSERVED')
            except BaseException: pass
            for unit in (h.PROXY,h.SOCK):
                try: h.run('systemctl','disable','--now',unit,timeout=60)
                except BaseException: pass
            try: h.run('systemctl','stop',h.WEB,timeout=60)
            except BaseException: pass
            try: f.stopped(h); o['failure_ingress_stopped']=True
            except BaseException: o['failure_ingress_stopped']=False
            try: o['failure_live_off_verified']=tomllib.loads(h.CONF.read_text())==cfg and h.disabled(h.WORKER) and h.out('systemctl','show','-p','ActiveState','--value',h.WORKER)=='inactive'
            except BaseException: o['failure_live_off_verified']=False
        o['status']='W03_F_RESUME_V2_BLOCKED_REVIEW_REQUIRED'; mark('STOPPED_REVIEW_NO_RETRY')
    print('RESULT='+str(journal)); print('SHA256='+f.digest(journal)); print(json.dumps(o,indent=2)); return 0 if o['status']==SUCCESS else 2


def main():
    need(os.geteuid()==0 and sys.argv[1:] in (['--plan'],['--resume-f-live-off']),'EXPLICIT_SCOPE'); f=load(); h=f.load(); directory=h.HISTORY/'f-resume-v2'; need(not directory.exists() and not directory.is_symlink(),'F_V2_ALREADY_EXISTS')
    if sys.argv[1]=='--plan':
        ctx,sha=preflight(f,h); print(json.dumps(dict(status='W03_F_RESUME_V2_PLAN_READY_REVIEW_REQUIRED',tls_review=ctx[-1],prior_tls_stopped_sha256=sha,recovery_authorized=False),indent=2)); return 0
    lock=os.open('/run/lock/ytr-w03-def.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600); fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    def interrupt(*_): raise InterruptedError('SIGNAL')
    signal.signal(signal.SIGTERM,interrupt); warnings.simplefilter('error',getpass.GetPassWarning)
    with open('/dev/tty','r') as inp,open('/dev/tty','w') as tty:
        tty.write('Type W03-F-V2-CI502-LIVE-OFF to authorize F only: '); tty.flush(); need(inp.readline().strip()=='W03-F-V2-CI502-LIVE-OFF','OWNER_CANCELLED'); password=getpass.getpass('Existing Web password: ',stream=tty)
    ctx,sha=preflight(f,h); token=base64.b64encode((ctx[7]['owner']+':'+password).encode()).decode(); del password
    directory.mkdir(mode=0o700); h.syncdir(directory.parent); return resume(f,h,ctx,sha,token,directory)


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        code=str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,120}',str(e)) else 'REVIEW_REQUIRED'; print('W03_F_RESUME_V2_BLOCKED:'+type(e).__name__+':'+code,file=sys.stderr); sys.exit(2)
