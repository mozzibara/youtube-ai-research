#!/usr/bin/env python3
"""W03-A local inventory only; run in private net/mount namespaces with RO assets."""
import collections, datetime, hashlib, importlib.util, json, os, pathlib, pwd, re, shutil, stat, subprocess, sys
P=pathlib.Path
BASE_SHA='101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04'
CANDIDATE='717208b9ae189e40749a9dd058bc0797d73b4230'
CANDIDATE_TREE='f2b3d989b31b8dea359fc1b9f8b77f29465f77f7'
WEB_PIN='2f047e5029431da899947859e02b29b59d04b7c4'
WEB_TREE='a43410d2cedd0306152dc19a130c1616d593c9e1'
OLD_DB='e46fb64b0d6dd1054dec6eb4b5234bccbf6200ab39e4ae37e3ef619581cdd038'
OLD_LEDGER='343fc2a9dc83ef900a719eb18e468da56069c8bf3d52230fe8f13e9f6dd12148'
OLD_INDEX='768c207961f86a0fceed51dfbf101c70d618133649a71d2a0348fb005c131e94'
OLD_PROTECTED={
'/etc/ytr/installation.json':'dba0b82d787929ede904aa3ae399f08b1af25649ba38bcb8df79bfd4d3a23524',
'/etc/ytr/web.toml':'2ed4f7f42890545f7c09551c45444197c686f3b147628cb082d050ea9124a817',
'/etc/ytr/proxy.env':'74fd861e004da542a80f857d80bca1f47ad5dffd4efe87bcb8bb1853bd08dbc1',
'/etc/ytr/Caddyfile':'5c53492faa1f31a04a1eb5a3330a8fcb4f170243a7c116ec8744f1d51fe28992',
'/srv/ytr/app/scripts/ytr-vps-admin.py':'611b29787088022e045c2ab4fbc1a27c1bb60116f9443ed7b187517283b90054'}
PATH='/var/lib/ytr/.local/bin:/var/lib/ytr/.deno/bin:/usr/local/bin:/usr/bin:/bin'
ROOT=P('/srv/ytr'); ETC=P('/etc/ytr'); HOME=P('/var/lib/ytr'); DATA=ROOT/'data'
RO=(ROOT,ETC,HOME,P('/etc/systemd/system'),P('/etc/fail2ban'))
WEB_RELEASE=ROOT/'web-releases/ci479-2f047e502943'
CONTROL=ROOT/'web-releases/w07-v1-control'
REPORT=ROOT/'acceptance'
MAX_FILES=50000; MAX_BYTES=8*1024**3
OLD_REPORTS={
'ytr-w07-20261229T024336Z.json':'9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a',
'ytr-w07-recovery-v2-20261229T042043Z.json':'5357921903c4813f286ede7a4a7a535b9c514246148343d8b9b228d6270973df',
'ytr-w08-a-20261229T052449Z.json':'883d98c3dbfc11f772ec5ac52d1ae33a735bb0b4cbbf8f3e0ab6fd67814a0ada',
'ytr-w08-a-db-drift-20261229T052801Z.json':'c6c5c9e82364f834edff788e15dc67bf4fa4544292056f24699e1a833a534e0e',
'ytr-w08-a-v2-20261229T054122Z.json':'bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3',
'ytr-w08-b-preplan-20261229T062620Z.json':'79ce2762b41ad36265101d7fe0abc7149f51d29f5a2c1dea05e04a554d3a5452',
'ytr-w08-b-local-prefix-20261229T064229Z.json':'4a43810bb9b1ff53ae046d13810fba99750223a702649f3129bd7993fcb2395a',
'ytr-w08-b-index-repair-20261229T070513Z.json':'48a9a29420b0f2a619840850b8c9b3483e5d8d02d7a517adb60fc868d29aac64',
'ytr-w08-b-prepare-recovery-20261229T072240Z.json':'d65424c02fa6cec0458a3feb8c60388171433018d03aa5147e5f14abc74d9733',
'ytr-w08-b-second-failure-20261229T073110Z.json':'efe6052004052af1c7b1ecb4bc305361a8703f5cf3df3567024d45954ed162dc',
'ytr-w08-b-metadata-diagnostic-20261229T074945Z.json':'30dd2e72733a4847ba8cbad87090a25e50d82c680861d2ff27a14c492eb60ceb'}

def require(ok,code):
    if not ok: raise ValueError(code)

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def load_base():
    p=P(__file__).resolve().with_name('ytr-w07-readonly-diagnostic-v1.py')
    require(p.is_file() and not p.is_symlink() and sha(p)==BASE_SHA,'BASE_INTEGRITY')
    spec=importlib.util.spec_from_file_location('w07_base',p); d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d); return d

def ro(p): return bool(os.statvfs(p).f_flag & os.ST_RDONLY)

def isolation():
    require(os.geteuid()==0,'ROOT_REQUIRED')
    require(P('/proc/self/ns/net').stat().st_ino!=P('/proc/1/ns/net').stat().st_ino,'NETWORK_NAMESPACE_REQUIRED')
    require(P('/proc/self/ns/mnt').stat().st_ino!=P('/proc/1/ns/mnt').stat().st_ino,'MOUNT_NAMESPACE_REQUIRED')
    paths=RO+(DATA,DATA/'local',DATA/'source',DATA/'archives',ROOT/'app',ROOT/'engine',ROOT/'environments',REPORT,CONTROL,WEB_RELEASE)
    require(all(p.is_dir() and p.resolve()==p and ro(p) for p in paths),'READONLY_MOUNTS_REQUIRED')
    tls=P('/var/lib/ytr-caddy')
    require(not tls.exists() or (tls.is_dir() and tls.resolve()==tls and ro(tls)),'TLS_READONLY_MOUNT_REQUIRED')
    return True

def walk_error(exc): raise exc

def inventory(roots,*,content=True):
    # Stable aggregate only; never return private paths or filenames.
    h=hashlib.sha256(); n=0; size=0
    for base in roots:
        require(base.is_dir() and base.resolve()==base,'INVENTORY_ROOT_INVALID')
        for parent,dirs,files in os.walk(base,followlinks=False,onerror=walk_error):
            dirs.sort(); files.sort()
            for name in dirs+files:
                p=P(parent)/name; s=p.lstat(); n+=1
                require(n<=MAX_FILES,'INVENTORY_FILE_LIMIT')
                require(not stat.S_ISLNK(s.st_mode),'INVENTORY_LINK_REVIEW')
                require(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode),'INVENTORY_SPECIAL_FILE')
                rec=[str(base),p.relative_to(base).as_posix(),s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_nlink]
                if stat.S_ISREG(s.st_mode):
                    size+=s.st_size; require(size<=MAX_BYTES,'INVENTORY_BYTE_LIMIT')
                    if content: rec.append(sha(p))
                    t=p.lstat(); require((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns),'INVENTORY_CHANGED')
                h.update(json.dumps(rec,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
    return {'entries':n,'regular_bytes':size,'inventory_sha256':h.hexdigest(),'content_hashed':content}

def db(d,full=False):
    p=d.plain(DATA/'web.sqlite3')
    with p.open('rb') as f: header=f.read(100)
    require(header[:16]==b'SQLite format 3\x00' and header[18:20]==b'\x01\x01','ROLLBACK_JOURNAL_DB_REQUIRED')
    require(not any(P(str(p)+s).exists() or P(str(p)+s).is_symlink() for s in ('-wal','-shm','-journal')),'DB_SIDECAR_REVIEW')
    before=(sha(p),p.stat().st_mtime_ns,p.stat().st_size)
    result=d.db_snapshot(full)
    require(before==(sha(p),p.stat().st_mtime_ns,p.stat().st_size),'DB_FILE_CHANGED')
    return result

def old_reports():
    out={}
    for name,expected in OLD_REPORTS.items():
        p=P('/tmp')/name
        if not p.exists() and not p.is_symlink(): out[name]='MISSING'; continue
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_size>16*1024**2: out[name]='UNEXPECTED'; continue
        out[name]='MATCH' if sha(p)==expected else 'HASH_MISMATCH'
    return out

def process_counts():
    counts=collections.Counter()
    for p in P('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            names={(p/'comm').read_text().strip(),(p/'exe').resolve().name}
            args=(p/'cmdline').read_bytes().split(b'\0',4) if any(x.startswith(('python','yt-dlp','agy','deno','ffmpeg','ffprobe')) for x in names) else []
            for name in ('agy','ffmpeg','ffprobe','yt-dlp','deno'):
                if name in names or (args and P(os.fsdecode(args[0])).name==name): counts[name]+=1
            if b'-m' in args and b'yt_dlp' in args: counts['python_yt_dlp']+=1
        except (OSError,ValueError): pass
    return dict(counts)

def call(args,env=None,timeout=40):
    r=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,env=env,timeout=timeout,check=False,cwd='/tmp')
    require(len(r.stdout)<=4*1024**2 and len(r.stderr)<=4*1024**2,'OUTPUT_LIMIT')
    return r

def version(r,pattern):
    if r.returncode: return None
    m=re.search(pattern,r.stdout.decode('utf-8','replace'))
    return m.group(1) if m else None

PKG=r'''import importlib.metadata as m,json,sys,re
out={"python":".".join(map(str,sys.version_info[:3])),"packages":{}}
for n in ("yt-dlp","yt-dlp-ejs","av","Pillow","fastapi","uvicorn","jinja2","pip"):
    try:
        v=m.version(n); out["packages"][n]=v if re.fullmatch(r"[A-Za-z0-9.+!_-]{1,80}",v) else None
    except m.PackageNotFoundError: out["packages"][n]=None
print(json.dumps(out))'''

def environment():
    u=pwd.getpwnam('ytr'); env={'PATH':PATH,'HOME':str(HOME),'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1','PIP_CONFIG_FILE':'/dev/null','PIP_NO_CACHE_DIR':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1','AGY_CLI_DISABLE_AUTO_UPDATE':'true','GIT_OPTIONAL_LOCKS':'0'}
    pre=['/usr/bin/setpriv','--reuid',str(u.pw_uid),'--regid',str(u.pw_gid),'--init-groups','--no-new-privs','--']
    out={}
    for name in ('engine','web'):
        py=str(ROOT/'environments'/name/'bin/python'); r=call(pre+[py,'-I','-B','-c',PKG],env)
        require(r.returncode==0,'PACKAGE_INVENTORY_FAILED'); out[name]=json.loads(r.stdout)
        out[name]['pip_check_pass']=call(pre+[py,'-I','-B','-m','pip','--isolated','--disable-pip-version-check','--no-cache-dir','check'],env,60).returncode==0
    deno=shutil.which('deno',path=PATH); ff=shutil.which('ffmpeg',path=PATH)
    out['deno']={'on_worker_path':bool(deno),'version':version(call(pre+[deno,'--version'],env),r'^deno ([0-9]+\.[0-9]+\.[0-9]+)') if deno else None}
    out['ffmpeg']={'on_worker_path':bool(ff),'version':version(call(pre+[ff,'-version'],env),r'^ffmpeg version ([A-Za-z0-9.+:~_-]{1,100})') if ff else None}
    if ff:
        r=call(pre+[ff,'-hide_banner','-encoders'],env); s=r.stdout.decode('utf-8','replace'); out['ffmpeg']['encoders']={k:r.returncode==0 and bool(re.search(r'^\s*[A-Z.]{6}\s+'+k+r'\s',s,re.M)) for k in ('libx264','aac','png')}
    return out

CHILD=r'''import hashlib,json,os,pathlib,stat,subprocess,sys
P=pathlib.Path; root=P('/srv/ytr'); eng=root/'engine'; out={}
assert P('/proc/self/ns/net').stat().st_ino==int(sys.argv[6])
assert all(os.statvfs(p).f_flag&os.ST_RDONLY for p in (root/'app',eng,root/'environments'))
assert os.getuid()==int(sys.argv[1]) and os.getgid()==int(sys.argv[2])
out['supplementary_groups_match']=sorted(os.getgroups())==json.loads(sys.argv[3])
base=['/usr/bin/git','--no-optional-locks','-c','safe.directory='+str(eng),'-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','core.hooksPath=/dev/null','-C',str(eng)]
def g(*args):
    r=subprocess.run(base+list(args),stdin=subprocess.DEVNULL,capture_output=True,timeout=25,check=False)
    return r.returncode,r.stdout.decode('utf-8','strict').strip()
rc,s=g('rev-parse','--path-format=absolute','--git-path','index'); assert rc==0
p=P(s); assert p.is_absolute() and p.parent.parent==root/'app/.git/worktrees' and p.name=='index' and p.resolve()==p
st=p.lstat(); out['index']={'root_owned':st.st_uid==0,'single_link':st.st_nlink==1,'regular':stat.S_ISREG(st.st_mode),'mode':oct(stat.S_IMODE(st.st_mode)),'group_ytr':st.st_gid==os.getgid(),'readable':os.access(p,os.R_OK),'writable':os.access(p,os.W_OK)}
if out['index']['readable'] and out['index']['regular'] and st.st_size<=16*1024**2:
    out['index']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
for label,args in [('head',('rev-parse','HEAD')),('tree',('rev-parse','HEAD^{tree}')),('status',('status','--porcelain','--untracked-files=all'))]:
    rc,s=g(*args); out[label]={'returncode':rc,'match':rc==0 and (s==sys.argv[4] if label=='head' else s==sys.argv[5] if label=='tree' else not s)}
print(json.dumps(out))'''

def worker_probe(d,units):
    pid=units['ytr-web-worker.service']['MainPID']; require(type(pid)==int and pid>1,'WORKER_NOT_RUNNING_REVIEW')
    p=P('/proc')/str(pid); st=dict(x.split(':',1) for x in (p/'status').read_text().splitlines() if ':' in x)
    u=pwd.getpwnam('ytr'); require(set(map(int,st['Uid'].split()))=={u.pw_uid} and set(map(int,st['Gid'].split()))=={u.pw_gid},'WORKER_IDENTITY_CHANGED')
    groups=sorted(map(int,st['Groups'].split())); env={'PATH':PATH,'HOME':str(HOME),'LC_ALL':'C','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','PYTHONDONTWRITEBYTECODE':'1'}
    # PID 1 namespace dereference can be denied after dropping UID.
    # Bind the already isolated namespace inode while still privileged.
    net=P('/proc/self/ns/net').stat().st_ino
    require(net!=P('/proc/1/ns/net').stat().st_ino,'NETWORK_NAMESPACE_REQUIRED')
    args=['/usr/bin/nsenter','--target',str(pid),'--mount','--','/usr/bin/setpriv','--reuid',str(u.pw_uid),'--regid',str(u.pw_gid),'--init-groups','--no-new-privs','--',str(ROOT/'environments/web/bin/python'),'-I','-B','-c',CHILD,str(u.pw_uid),str(u.pw_gid),json.dumps(groups),d.PIN,d.TREE,str(net)]
    r=call(args,env,100)
    if r.returncode!=0:
        stderr=r.stderr[:65536]
        hints=[label for token,label in ((b'PermissionError','PERMISSION'),(b'Permission denied','PERMISSION'),(b'AssertionError','ASSERTION'),(b'nsenter:','NSENTER'),(b'setpriv:','SETPRIV'),(b'TimeoutExpired','TIMEOUT')) if token in stderr]
        return {'pid':pid,'probe_returncode':r.returncode,'probe_error_hints':sorted(set(hints)),'worker_uid_gid_match':False}
    out=json.loads(r.stdout); out['pid']=pid; out['worker_uid_gid_match']=True; out['probe_returncode']=0
    return out

def credential_count(raw):
    # busctl's typed a(ss) array: count, not a formatted truthy string.
    m=re.match(r'^a\(ss\)\s+(\d+)(?:\s|$)',raw.strip())
    return int(m.group(1)) if m else None

def systemd_support(d):
    s=d.cmd('systemctl','--version'); v=re.match(r'systemd (\d+)',s)
    raw=d.cmd('systemctl','show','--all','ytr-web-worker.service','-p','LoadCredential','-p','PrivateTmp','-p','ProtectSystem','-p','KillMode','-p','UnitFileState','-p','Environment')
    prop=dict(x.split('=',1) for x in raw.splitlines() if '=' in x)
    # Query only credential reference arrays, not credential contents or SetCredential.
    # Never emit raw D-Bus output, names or paths.
    prefix=['busctl','--system','get-property','org.freedesktop.systemd1','/org/freedesktop/systemd1/unit/ytr_2dweb_2dworker_2eservice','org.freedesktop.systemd1.Service']
    counts={}
    for name in ('LoadCredential','LoadCredentialEncrypted'):
        try: counts[name]=credential_count(d.cmd(*prefix,name))
        except Exception: counts[name]=None
    configured=any(n>0 for n in counts.values() if n is not None) if all(n is not None for n in counts.values()) else None
    return {'version':int(v.group(1)) if v else None,'loadcredential_property_present':'LoadCredential' in prop,'configured_credential_present':configured,'credential_reference_counts':counts,'private_tmp':prop.get('PrivateTmp') in ('yes','true'),'protect_system_strict':prop.get('ProtectSystem')=='strict','kill_control_group':prop.get('KillMode')=='control-group','actual_delivery_tested':False,'expected_worker_path':('PATH='+PATH) in prop.get('Environment','').split()}

def git_info(d,p):
    require(p.is_dir() and p.resolve()==p and ro(p),'GIT_ROOT_NOT_READONLY')
    env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','LC_ALL':'C'}
    base=['/usr/bin/git','--no-optional-locks','-c','safe.directory='+str(p),'-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','core.hooksPath=/dev/null','-C',str(p)]
    def g(*args):
        r=call(base+list(args),env,60); require(r.returncode==0,'GIT_CHECK_FAILED'); return r.stdout.decode('utf-8','strict').strip()
    head=g('rev-parse','HEAD'); tree=g('rev-parse','HEAD^{tree}'); require(d.HEX40.fullmatch(head) and d.HEX40.fullmatch(tree),'GIT_ID_INVALID')
    return {'commit':head,'tree':tree,'clean':not g('status','--porcelain','--untracked-files=all'),'expected':(head,tree)==(d.PIN,d.TREE)}

def protected(d):
    # TLS private keys and account home are not read or hashed.
    return {'files':d.files(),'evidence':d.evidence(),'db_file_sha256':sha(d.plain(DATA/'web.sqlite3')),'research':inventory((DATA/'local',DATA/'source',DATA/'archives')),'acceptance':inventory((REPORT,CONTROL)),'old_reports':old_reports(),'firewall_config':d.optional(P('/etc/nftables.conf')),'credential_directory_present':(ETC/'credentials').exists() or (ETC/'credentials').is_symlink(),'tls_metadata':inventory((P('/var/lib/ytr-caddy'),),content=False) if P('/var/lib/ytr-caddy').is_dir() else None}

def collect(d):
    errors=[]; o={'schema':'ytr_v2_w03_a_readonly_v2','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'LOCAL_READONLY_NOT_TRANSITION','candidate_commit':CANDIDATE,'candidate_tree':CANDIDATE_TREE,'provider_requests_by_launcher':0,'service_changes_by_launcher':0,'db_writes_by_launcher':0,'real_credential_operations':0,'transition_authorized':False}
    def get(k,f):
        try: o[k]=f(); return o[k]
        except Exception as e:
            errors.append({'section':k,'type':type(e).__name__}); return None
    get('resources',d.resources); get('filesystem_free',lambda:{k:shutil.disk_usage(p).free for k,p in [('data',DATA),('local',DATA/'local'),('source',DATA/'source'),('archives',DATA/'archives')]})
    get('app_git',lambda:git_info(d,ROOT/'app')); get('engine_git',lambda:git_info(d,ROOT/'engine')); get('web_git',lambda:git_info(d,WEB_RELEASE));
    if 'web_git' in o: o['web_git']['expected']=(o['web_git'].get('commit'),o['web_git'].get('tree'))==(WEB_PIN,WEB_TREE)
    get('installation',d.install)
    get('units_before',d.units); get('processes_before',process_counts)
    get('protected_before',lambda:protected(d)); before=get('db_before',lambda:db(d,True))
    if before: o['db_before'],rows=before; get('existing_exports',lambda:d.exports(rows))
    get('ledger_before',d.ledgers); get('dependencies',environment); get('systemd_support',lambda:systemd_support(d))
    if o.get('units_before'): get('worker_probe',lambda:worker_probe(d,o['units_before']))
    get('ledger_after',d.ledgers); get('db_after',lambda:db(d)); get('protected_after',lambda:protected(d)); get('units_after',d.units); get('processes_after',process_counts)
    o['stable']={k:o.get(k+'_before') is not None and o.get(k+'_before')==o.get(k+'_after') for k in ('db','ledger','protected','processes')}
    u=o.get('units_before',{}); v=o.get('units_after',{})
    o['stable']['unit_identity']=bool(u and v) and all(all(u.get(n,{}).get(k)==v.get(n,{}).get(k) for k in ('MainPID','InvocationID','NRestarts','ActiveState','unit_files','effective_properties_digest')) for n in d.UNITS)
    a=o.get('db_after',{}); res=o.get('resources',{}); mem=res.get('mem',{}); w=o.get('worker_probe',{}); idx=w.get('index',{}); deps=o.get('dependencies',{}); sysd=o.get('systemd_support',{})
    oldp=o.get('protected_after',{}); evidence=oldp.get('evidence',{}); bindings=evidence.get('bindings',{}); worker=u.get('ytr-web-worker.service',{}); web=u.get('ytr-web.service',{}); cg=worker.get('cgroup',{}); events=dict(x.split() for x in cg.get('memory.events','').splitlines() if len(x.split())==2);
    o['checks']={
      'old_runtime_pins':all(o.get(k,{}).get('expected') and o[k].get('clean') for k in ('app_git','engine_git')) and (o.get('web_git',{}).get('commit'),o.get('web_git',{}).get('tree'),o.get('web_git',{}).get('clean'))==(WEB_PIN,WEB_TREE,True),
      'installation_binding':all(o.get('installation',{}).get(k) is True for k in ('installation_schema_ok','installation_pin_ok','config_engine_pin_ok','domain_matches','owner_matches')),
      'historical_protected_files_match':all((oldp.get('files',{}).get(k) or {}).get('sha256')==v for k,v in OLD_PROTECTED.items()),
      'historical_worker_identity_match':worker.get('MainPID')==14651 and worker.get('InvocationID')=='66c0ef54ebc546c38438706390ace207' and worker.get('NRestarts')==0,
      'historical_web_dropin_match':any(x.get('path')=='/etc/systemd/system/ytr-web.service.d/90-w07-web-source.conf' and x.get('sha256')=='2202b4ef8abc302f3c1416e40caec079d1a8aada9ff49005111443968ca3212b' for x in web.get('unit_files',[])),
      'historical_w08_binding':all(bindings.get(k) is True for k in ('preflight_pin_tree_match','historical_preflight_hash_match','activation_pin_match','activation_slot_matches_config','activation_max_one','activation_separate_approval','activation_worker_invocation_match')) and not bindings.get('operation_exists') and (evidence.get('activation.json') or {}).get('sha256')=='c661ad65075b177c3be9892f3b0350586687c25b3b5c4d63a30947e3614c9b4d' and (evidence.get('activation-runtime.json') or {}).get('sha256')=='1eeb5c76bc471a80275ed13e85f2e7075b77ca569eaf2b8a008c5b47312fef42',
      'historical_db_match':bool(a) and d.jd(a)==OLD_DB,'historical_ledger_match':o.get('ledger_after',{}).get('evidence_set_sha256')==OLD_LEDGER,
      'db_integrity':bool(a.get('schema_exact_match') and a.get('table_names_match') and a.get('quick_check_ok') and a.get('foreign_key_violations')==0 and all(a.get(k)==0 for k in ('open_jobs','hold_jobs','unknown_states'))),
      'export_integrity':bool(o.get('existing_exports')) and all(x.get('db_binding_ok') and x.get('registered_artifact_hashes_match') for x in o['existing_exports']),
      'resources':bool(res.get('floor_pass') and mem.get('MemAvailable',0)>=256*1024**2 and mem.get('SwapFree',0)>=1024**3 and res.get('python','').startswith('3.12.') and o.get('filesystem_free') and min(o['filesystem_free'].values())>=20*1024**3),
      'worker_index':bool(w.get('worker_uid_gid_match') and w.get('supplementary_groups_match') and all(idx.get(k) for k in ('root_owned','single_link','regular','group_ytr','readable')) and idx.get('sha256')==OLD_INDEX and idx.get('mode')=='0o640' and idx.get('writable') is False and all(w.get(k,{}).get('match') for k in ('head','tree','status'))),
      'no_observed_provider_children':o.get('processes_before')=={} and o.get('processes_after')=={} and u.get('ytr-web-worker.service',{}).get('cgroup',{}).get('cgroup.procs')==1 and v.get('ytr-web-worker.service',{}).get('cgroup',{}).get('cgroup.procs')==1,
      'worker_oom_counters_zero':events.get('oom')=='0' and events.get('oom_kill')=='0' and events.get('oom_group_kill','0')=='0',
      'dependencies_inventory':bool(all(deps.get(n,{}).get('python','').startswith('3.12.') for n in ('engine','web')) and all(deps.get('web',{}).get('packages',{}).get(k) for k in ('fastapi','uvicorn','jinja2')) and deps.get('engine',{}).get('pip_check_pass') and deps.get('web',{}).get('pip_check_pass') and all(deps.get('engine',{}).get('packages',{}).get(k) for k in ('yt-dlp','yt-dlp-ejs','av','Pillow')) and deps.get('deno',{}).get('version') and deps.get('ffmpeg',{}).get('version') and all(deps.get('ffmpeg',{}).get('encoders',{}).get(k) for k in ('libx264','aac','png'))),
      'credential_support_indicated':bool(sysd.get('version',0) and sysd['version']>=247 and sysd.get('expected_worker_path') and sysd.get('loadcredential_property_present') and sysd.get('configured_credential_present') is False and o.get('protected_after',{}).get('credential_directory_present') is False),
      'old_reports_available':all(s=='MATCH' for s in o.get('protected_after',{}).get('old_reports',{}).values()) and bool(o.get('protected_after',{}).get('old_reports'))}
    o['errors']=errors; o['limitations']=['ACTUAL_SYSTEMD_CREDENTIAL_DELIVERY_NOT_TESTED','PACKAGE_PROVIDER_COMPATIBILITY_NOT_PROVEN','HOST_ACTIVE_FIREWALL_RULES_NOT_QUERIED','TLS_PRIVATE_KEY_CONTENT_NOT_READ','PROCESS_COUNTS_ARE_OBSERVATIONS_NOT_PROVIDER_BILLING']
    o['status']='W03_A_COLLECTED_REVIEW_REQUIRED' if not errors and all(o['stable'].values()) and all(o['checks'].values()) else 'W03_A_PARTIAL_OR_DRIFT_REVIEW_REQUIRED'
    return o

def main():
    require(len(sys.argv)==2,'OUTPUT_REQUIRED'); target=P(sys.argv[1]); require(target.parent==P('/tmp') and re.fullmatch(r'ytr-v2-w03-a-[0-9T_Z-]+\.json',target.name),'OUTPUT_INVALID')
    isolation(); d=load_base(); o=collect(d)
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f: json.dump(o,f,indent=2,ensure_ascii=True); f.write('\n')
    print(o['status']); return 0 if o['status']=='W03_A_COLLECTED_REVIEW_REQUIRED' else 2
if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e: print('W03_A_BLOCKED:'+type(e).__name__,file=sys.stderr); sys.exit(2)
