#!/usr/bin/env python3
"""W07-B discovery only. No product imports, network calls, service changes or provider execution."""
import argparse, collections, datetime, hashlib, json, os, pathlib, platform, re, shutil, sqlite3, stat, subprocess, sys, tomllib, shlex
P=pathlib.Path
ROOT=P('/srv/ytr'); ETC=P('/etc/ytr'); DATA=ROOT/'data'; REPORT=ROOT/'acceptance'
PIN='07f849a22a0f657b5fb56cff38bc60c115220e1d'; TREE='0c1cc855c5ec8df6c72851b636748faf5bb74e69'
ZIP='a0e776f7dce02cf63c725469a9397c8a3e26ffb8814ae95a02856ff6dea4fdba'; MANIFEST='33125b675485ef9d989cdf16d0ff826c0384b2b40c10eeeb0de5c3644e5821ce'
UNITS=('ytr-web.service','ytr-web.socket','ytr-web-worker.service','ytr-caddy.service','fail2ban.service')
STATES={'QUEUED_PREPARE','PREPARING','WAITING_APPROVAL','QUEUED_RUN','RUNNING_AGY','EXPORTING','PACKAGING','REVIEW_REQUIRED','BLOCKED','CANCELLED'}
OPEN=STATES-{'REVIEW_REQUIRED','BLOCKED','CANCELLED'}
TABLES={'jobs':['id','video_id','url','state','created_at','updated_at','ytr_job_id','plan','plan_sha256','result','error','current_chunk','attempts','frames'], 'approvals':['job_id','plan_sha256','indices','attempt_limit','approved_at'], 'usage_snapshots':['id','job_id','phase','captured_at','normalized_json'], 'job_events':['id','job_id','stage','event_code','created_at'], 'artifacts':['job_id','export_id','manifest_sha256','zip_sha256','size_bytes']}
HEX40=re.compile(r'[0-9a-f]{40}\Z'); HEX64=re.compile(r'[0-9a-f]{64}\Z'); VID=re.compile(r'[A-Za-z0-9_-]{11}\Z')
EXPECTED_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, video_id TEXT NOT NULL UNIQUE, url TEXT NOT NULL,
 state TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 ytr_job_id TEXT, plan TEXT, plan_sha256 TEXT, result TEXT, error TEXT,
 current_chunk INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
 frames INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS approvals(
 job_id TEXT PRIMARY KEY REFERENCES jobs(id), plan_sha256 TEXT NOT NULL,
 indices TEXT NOT NULL, attempt_limit INTEGER NOT NULL, approved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usage_snapshots(
 id INTEGER PRIMARY KEY, job_id TEXT REFERENCES jobs(id), phase TEXT NOT NULL,
 captured_at TEXT NOT NULL, normalized_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS job_events(
 id INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id),
 stage TEXT NOT NULL, event_code TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS artifacts(
 job_id TEXT PRIMARY KEY REFERENCES jobs(id), export_id TEXT NOT NULL,
 manifest_sha256 TEXT NOT NULL, zip_sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL);
"""
errors=[]
def require(v,code):
    if not v: raise ValueError(code)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
def jd(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
def plain(p):
    p=P(p); require(p.is_absolute() and p.resolve()==p,'UNEXPECTED_LINK_OR_PATH'); require(p.is_file() and not p.is_symlink(),'NOT_REGULAR_FILE'); return p
def meta(p):
    p=plain(p); s=p.stat(); return {'sha256':digest(p),'size':s.st_size,'mode':oct(stat.S_IMODE(s.st_mode)),'uid':s.st_uid,'gid':s.st_gid}
def optional(p): return meta(p) if p.exists() or p.is_symlink() else None
def obj(p):
    p=plain(p); require(p.stat().st_size<=16*1024*1024,'JSON_TOO_LARGE'); return json.loads(p.read_bytes())
def cmd(*args):
    env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','LC_ALL':'C','GIT_TERMINAL_PROMPT':'0'}
    r=subprocess.run(args,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=60)
    require(r.returncode==0,'COMMAND_FAILED'); return r.stdout.strip()
def safe_enum(v,allowed): return v if v in allowed else 'UNKNOWN'
def section(name,fn,out):
    try: out[name]=fn()
    except Exception as exc:
        # Never serialize raw exceptions, paths or command output.
        errors.append({'section':name,'type':type(exc).__name__}); out[name]={'status':'UNAVAILABLE_OR_UNEXPECTED'}
def resources():
    m={a.split(':')[0]:int(a.split()[1])*1024 for a in P('/proc/meminfo').read_text().splitlines() if a.startswith(('MemTotal:','MemAvailable:','SwapTotal:','SwapFree:'))}
    o=platform.freedesktop_os_release(); free=shutil.disk_usage(ROOT).free
    return {'os':o.get('ID'),'version':o.get('VERSION_ID'),'machine':platform.machine(),'cpu':os.cpu_count(),'python':platform.python_version(),'mem':m,'disk_free':free,'swappiness':int(P('/proc/sys/vm/swappiness').read_text()),'cgroup_v2':P('/sys/fs/cgroup/cgroup.controllers').is_file(),'floor_pass':o.get('ID')=='ubuntu' and o.get('VERSION_ID')=='24.04' and platform.machine()=='x86_64' and (os.cpu_count() or 0)>=2 and m['MemTotal']>=int(1.5*1024**3) and m['SwapTotal']>=4*1024**3-1024**2 and free>=20*1024**3 and P('/sys/fs/cgroup/cgroup.controllers').is_file()}
def git_info(p):
    require(p.resolve()==p and p.is_dir(),'GIT_PATH_UNEXPECTED')
    commit=cmd('git','-c',f'safe.directory={p}','-C',str(p),'rev-parse','HEAD'); tree=cmd('git','-c',f'safe.directory={p}','-C',str(p),'rev-parse','HEAD^{tree}')
    require(HEX40.fullmatch(commit) and HEX40.fullmatch(tree),'GIT_ID_INVALID')
    clean=not cmd('git','-c',f'safe.directory={p}','-C',str(p),'status','--porcelain','--untracked-files=all')
    return {'commit':commit,'tree':tree,'clean':clean,'expected':(commit,tree)==(PIN,TREE)}
def install():
    st=obj(ETC/'installation.json'); c=tomllib.loads(plain(ETC/'web.toml').read_text())
    expected={'data':str(DATA),'engine':str(ROOT/'engine'),'python':str(ROOT/'environments/engine/bin/python')}
    runtime={k:c.get(k) for k in ('live_enabled','gate0_accepted','paid_credits_off_verified','exclusive_account_verified') if type(c.get(k)) is bool}
    runtime.update({k:c.get(k) for k in ('max_duration_s','max_attempts','queue_limit') if type(c.get(k)) is int})
    runtime['low_memory']=c.get('runtime_profile')=='low_memory_v1'; runtime['export_only']=c.get('media_retention')=='export_only'; runtime['public_domain']=c.get('access_mode')=='public_domain'; runtime['quota_group_set']=bool(c.get('quota_group'))
    ap=P(st.get('agy_path','')); allowed=(P('/var/lib/ytr/.local/bin/agy'),P('/usr/local/bin/agy'),P('/var/lib/ytr/.agy/bin/agy'))
    ag={'path_expected':ap in allowed,'config_matches_installation':str(ap)==c.get('agy'),'installed_version':None,'sha_matches_installation':False}
    if ap.is_absolute() and ap.name=='agy' and (ap.is_relative_to('/var/lib/ytr') or ap.is_relative_to('/usr/local/bin')):
        if ap.is_file():
            ag['sha256']=digest(ap); ag['sha_matches_installation']=ag['sha256']==st.get('agy_sha256')
    v=st.get('agy_version',''); ag['installed_version']=v if isinstance(v,str) and re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][a-zA-Z0-9.]+)?',v) else None
    dv=st.get('deno_version',''); deno={'recorded_version':dv if isinstance(dv,str) and re.fullmatch(r'deno \d+\.\d+\.\d+(?: \([a-zA-Z0-9 ._+-]+\))?',dv) else None}
    for p in (P('/var/lib/ytr/.deno/bin/deno'),P('/var/lib/ytr/.local/bin/deno'),P('/usr/local/bin/deno')):
        if p.is_file(): deno['binary_sha256']=digest(p); break
    return {'installation_schema_ok':st.get('schema')=='ytr_vps_install_v1','installation_pin_ok':(st.get('web_pin'),st.get('web_tree'))==(PIN,TREE),'config_engine_pin_ok':(c.get('engine_pin'),c.get('engine_tree'))==(PIN,TREE),'paths_match_official':{k:c.get(k)==v for k,v in expected.items()},'runtime':runtime,'agy':ag,'deno':deno,'slot_config_present':bool(c.get('acceptance_video_id')),'domain_matches':c.get('origin')=='https://'+str(st.get('domain','')),'owner_matches':c.get('owner')==st.get('owner')}
def units():
    props=['LoadState','ActiveState','SubState','MainPID','InvocationID','NRestarts','WorkingDirectory','ExecStart','FragmentPath','DropInPaths','ControlGroup','Requires','Wants','BindsTo','PartOf','ConsistsOf','BoundBy','RequiredBy','PropagatesStopTo','StopPropagatedFrom','Triggers','TriggeredBy','User','Group','Environment','EnvironmentFiles','ReadWritePaths','ProtectSystem','ProtectHome']
    out={}
    for name in UNITS:
        raw=cmd('systemctl','show',name,*[f'--property={p}' for p in props]); d=dict(x.split('=',1) for x in raw.splitlines() if '=' in x)
        # Only return known-safe unit names, numeric state and exact path-match flags.
        safe={k:d.get(k) for k in ('LoadState','ActiveState','SubState') if re.fullmatch(r'[a-z-]+',d.get(k,''))}
        for k in ('MainPID','NRestarts'): safe[k]=int(d[k]) if d.get(k,'').isdigit() else None
        inv=d.get('InvocationID',''); safe['InvocationID']=inv if re.fullmatch(r'[0-9a-f]{32}',inv) else None
        safe['cwd_official']=d.get('WorkingDirectory')==str(ROOT/'app')
        safe['exec_expected_python']=str(ROOT/'environments/web/bin/python') in d.get('ExecStart','')
        mod='ytresearch.web.app:create_app' if name=='ytr-web.service' else 'ytresearch.web.worker'
        safe['exec_expected_module']=mod in d.get('ExecStart','')
        safe['execstart_digest']=jd(d.get('ExecStart','')); safe['effective_properties_digest']=jd({k:d.get(k) for k in props if k not in ('MainPID','InvocationID','NRestarts','ActiveState','SubState')})
        safe['user_ytr']=d.get('User')=='ytr'; safe['group_ytr']=d.get('Group')=='ytr'
        safe['unit_dependencies']={k:[v for v in d.get(k,'').split() if re.fullmatch(r'[a-zA-Z0-9_.@\\-]+\.(service|socket|target|mount|slice|path|timer)',v)] for k in ('Requires','Wants','BindsTo','PartOf','ConsistsOf','BoundBy','RequiredBy','PropagatesStopTo','StopPropagatedFrom','Triggers','TriggeredBy')}
        paths=[d.get('FragmentPath','')]+d.get('DropInPaths','').split(); safe['unit_files']=[]
        for x in paths:
            if not x: continue
            p=P(x); require(p.is_absolute() and p.is_relative_to('/etc/systemd') or p.is_relative_to('/usr/lib/systemd') or p.is_relative_to('/lib/systemd') or p.is_relative_to('/run/systemd'),'UNIT_PATH_UNEXPECTED')
            if p.is_file(): safe['unit_files'].append({'path':str(p),'sha256':digest(p)})
        safe['dropin_count']=len(d.get('DropInPaths','').split())
        env=dict(x.split('=',1) for x in shlex.split(d.get('Environment','')) if '=' in x)
        if name in ('ytr-web.service','ytr-web-worker.service'):
            safe['environment_matches']={k:env.get(k)==v for k,v in {'YTR_WEB_CONFIG':'/etc/ytr/web.toml','PYTHONDONTWRITEBYTECODE':'1','AGY_CLI_DISABLE_AUTO_UPDATE':'true','GIT_CONFIG_COUNT':'2','GIT_CONFIG_KEY_0':'safe.directory','GIT_CONFIG_VALUE_0':'/srv/ytr/app','GIT_CONFIG_KEY_1':'safe.directory','GIT_CONFIG_VALUE_1':'/srv/ytr/engine'}.items()}
            safe['pythonpath_unset']=not env.get('PYTHONPATH'); safe['proxy_env_expected']='/etc/ytr/proxy.env' in d.get('EnvironmentFiles','') if name=='ytr-web.service' else not bool(d.get('EnvironmentFiles'))
        pid=safe['MainPID'] or 0
        if pid:
            proc=P('/proc')/str(pid)
            try:
                argv=(proc/'cmdline').read_bytes().split(b'\0'); safe['process_argv0_expected']=bool(argv and argv[0]==str(ROOT/'environments/web/bin/python').encode()); safe['process_module_expected']=mod.encode() in argv; safe['process_cwd_official']=(proc/'cwd').resolve()==ROOT/'app'; safe['process_exe_sha256']=digest(proc/'exe')
                # Do not read /proc/<pid>/environ or return raw arguments.
            except (OSError,ValueError): safe['process_observation']='UNAVAILABLE_OR_CHANGED'
        cg=d.get('ControlGroup',''); base=P('/sys/fs/cgroup')/cg.lstrip('/')
        if cg.startswith('/') and base.resolve().is_relative_to('/sys/fs/cgroup'):
            obs={}
            for k in ('memory.current','memory.peak','memory.swap.current','memory.events','memory.max','memory.swap.max','cgroup.procs'):
                p=base/k
                if p.is_file():
                    val=p.read_text().strip(); obs[k]=len(val.splitlines()) if k=='cgroup.procs' else val if re.fullmatch(r'[a-z0-9_ \n]+',val) else 'UNKNOWN'
            safe['cgroup']=obs
        out[name]=safe
    sock=P('/run/ytr-web.sock'); out['socket']= {'exists':sock.exists(),'is_socket':stat.S_ISSOCK(sock.stat().st_mode),'mode':oct(stat.S_IMODE(sock.stat().st_mode))} if sock.exists() else {'exists':False}
    return out
def db_snapshot(full=False):
    p=plain(DATA/'web.sqlite3')
    # Avoid creation of a missing WAL/SHM sidecar by a read-only connection.
    with p.open('rb') as f: header=f.read(100)
    require(len(header)==100 and header.startswith(b'SQLite format 3\x00'),'DB_HEADER_INVALID')
    if header[18:20]==b'\x02\x02':
        require(all(P(str(p)+suffix).is_file() and not P(str(p)+suffix).is_symlink() for suffix in ('-wal','-shm')),'WAL_SIDECAR_MISSING')
    c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=5,isolation_level=None); c.row_factory=sqlite3.Row
    try:
        c.execute('PRAGMA query_only=ON'); c.execute('BEGIN'); schema=[list(r) for r in c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name")]
        with sqlite3.connect(':memory:') as expected:
            expected.executescript(EXPECTED_SCHEMA)
            expected_rows=[list(r) for r in expected.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name")]
        shapes={t:[r['name'] for r in c.execute(f'PRAGMA table_info({t})')] for t in TABLES}
        counts={}; hashes={}
        for t,cols in TABLES.items():
            require(shapes[t]==cols,'SCHEMA_COLUMN_MISMATCH'); count=c.execute(f'SELECT count(*) FROM {t}').fetchone()[0]; require(count<=100000,'TABLE_LIMIT_EXCEEDED'); h=hashlib.sha256()
            for row in c.execute(f'SELECT * FROM {t} ORDER BY {cols[0]}'):
                h.update(json.dumps(list(row),separators=(',',':'),ensure_ascii=True).encode());h.update(b'\n')
            counts[t]=count; hashes[t]=h.hexdigest()
        rows=[dict(r) for r in c.execute('SELECT id,video_id,state,ytr_job_id,attempts,frames,result,error FROM jobs')]
        activation=obj(REPORT/'activation.json') if (REPORT/'activation.json').exists() else {}; slot=activation.get('video_id'); sr=[r for r in rows if slot and r['video_id']==slot]
        state_counts=dict(collections.Counter(safe_enum(r['state'],STATES) for r in rows)); slot_rows=[{'state':safe_enum(r['state'],STATES),'attempts':r['attempts'],'frames':r['frames'],'result_present':r['result'] is not None,'approval_exists':bool(c.execute('SELECT 1 FROM approvals WHERE job_id=?',(r['id'],)).fetchone())} for r in sr]
        holds=sum(r['state']=='REVIEW_REQUIRED' and (r['error']=='INTERRUPTED_NO_REPLAY' or (r['error']=='OPERATION_STOPPED_NO_RETRY' and r['attempts']>0)) for r in rows)
        result={'schema_sha256':jd(schema),'schema_exact_match':schema==expected_rows,'table_columns_match':True,'table_names_match':{x[1] for x in schema if x[0]=='table'}==set(TABLES),'table_counts':counts,'table_row_sha256':hashes,'state_counts':state_counts,'open_jobs':sum(r['state'] in OPEN for r in rows),'unknown_states':state_counts.get('UNKNOWN',0),'hold_jobs':holds,'program_attempts':sum(r['attempts'] for r in rows),'frames':sum(r['frames'] for r in rows),'slot_rows':slot_rows,'foreign_key_violations':len(c.execute('PRAGMA foreign_key_check').fetchall()),'quick_check_ok':c.execute('PRAGMA quick_check(1)').fetchone()[0]=='ok','journal_mode':c.execute('PRAGMA journal_mode').fetchone()[0]}
        return (result,rows) if full else result
    finally: c.close()
def evidence():
    st=obj(ETC/'installation.json'); c=tomllib.loads(plain(ETC/'web.toml').read_text()); out={}
    for name in ('preflight.json','activation.json','activation-runtime.json','operation.json','web-packages.txt','engine-packages.txt'):
        out[name]=optional(REPORT/name)
    pre=obj(REPORT/'preflight.json') if out['preflight.json'] else {}; act=obj(REPORT/'activation.json') if out['activation.json'] else {}; rt=obj(REPORT/'activation-runtime.json') if out['activation-runtime.json'] else {}; op=obj(REPORT/'operation.json') if out['operation.json'] else {}
    out['bindings']={'preflight_pin_tree_match':(pre.get('web_pin'),pre.get('web_tree'))==(PIN,TREE),'preflight_domain_match':bool(pre) and pre.get('domain')==st.get('domain'),'preflight_low_memory_attested':pre.get('low_memory_offline_attested') is True,'historical_preflight_hash_match':bool(out['preflight.json']) and out['preflight.json']['sha256']=='b029ecd89dbbd06e51a05319bea7ebae4ac2143c96d4ff626228ec2a9c58e839','activation_pin_match':act.get('web_pin')==PIN,'activation_slot_matches_config':bool(act) and act.get('video_id')==c.get('acceptance_video_id') and bool(VID.fullmatch(str(act.get('video_id','')))),'activation_max_one':act.get('max_program_attempts')==1,'activation_separate_approval':act.get('separate_web_approval_required') is True,'activation_worker_invocation_match':bool(rt.get('invocation_id')) and rt.get('invocation_id')==cmd('systemctl','show','-p','InvocationID','--value','ytr-web-worker.service'),'operation_exists':bool(op),'operation_pin_match':op.get('web_pin')==PIN if op else None}
    return out
def ledgers():
    base=DATA/'local/av-manual'; require(base.is_dir() and base.resolve()==base,'LEDGER_ROOT_UNEXPECTED'); act=obj(REPORT/'activation.json') if (REPORT/'activation.json').exists() else {}; slot=act.get('video_id'); counts=collections.Counter(); slot_counts=collections.Counter(); records=[]; folders=list(base.iterdir()); require(len(folders)<=10000,'LEDGER_LIMIT')
    for job in sorted(folders):
        require(job.is_dir() and not job.is_symlink() and HEX64.fullmatch(job.name),'UNKNOWN_JOB_PATH'); j=plain(job/'job.json'); doc=obj(j); require(digest(j)==job.name,'JOB_HASH_MISMATCH'); is_slot=bool(slot) and doc.get('source',{}).get('video_id')==slot
        counts['jobs']+=1; slot_counts['jobs']+=int(is_slot); records.append([job.name,'job.json',digest(j)])
        for n in ('chunks.json','retention-ownership.json','retention-intent.json','retention-result.json','paused'):
            p=job/n
            if p.exists() or p.is_symlink(): records.append([job.name,n,meta(p)['sha256']])
        acp=job/'acp'
        if not acp.exists(): continue
        require(acp.is_dir() and not acp.is_symlink(),'ACP_DIR_INVALID'); attempts=list(acp.iterdir()); require(len(attempts)<=10000,'ACP_LIMIT')
        for folder in sorted(attempts):
            require(folder.is_dir() and not folder.is_symlink() and re.fullmatch(r'\d{4}',folder.name),'ACP_ATTEMPT_INVALID'); counts['attempt_dirs']+=1; slot_counts['attempt_dirs']+=int(is_slot)
            records.append([job.name,folder.name,'directory'])
            for n in ('attempt.json','session.json','send.json','sent.json','capture.json'):
                p=folder/n
                if p.exists() or p.is_symlink():
                    records.append([job.name,folder.name,n,meta(p)['sha256']]); counts[n]+=1; slot_counts[n]+=int(is_slot)
    acqroot=DATA/'source/av-acq'
    if acqroot.exists():
        require(acqroot.is_dir() and acqroot.resolve()==acqroot,'ACQUISITION_PATH_INVALID')
        acquisitions=list(acqroot.iterdir()); require(len(acquisitions)<=10000,'ACQUISITION_LIMIT')
        for acq in sorted(acquisitions):
            require(acq.is_dir() and not acq.is_symlink() and HEX64.fullmatch(acq.name),'ACQUISITION_ID_INVALID')
            counts['acquisition_dirs']+=1
            for n in ('plan.json','receipt.json'):
                f=acq/n
                if f.exists() or f.is_symlink():
                    h=meta(f)['sha256']; records.append(['acquisition',acq.name,n,h]); counts['acquisition_'+n]+=1
                    if n=='plan.json': require(h==acq.name,'ACQUISITION_PLAN_HASH_MISMATCH')
            if (acq/'recovery').exists(): counts['acquisition_recovery_dirs']+=1
    return {'counts':dict(counts),'slot_counts':dict(slot_counts),'evidence_set_sha256':jd(records)}
def exports(rows):
    results=[]
    for r in rows:
        if not r['result']: continue
        objr=json.loads(r['result']); e=objr['export']; key=r['ytr_job_id']; eid=e['export_id']; require(HEX64.fullmatch(key) and re.fullmatch(r'[0-9a-f]{20}',eid),'EXPORT_ID_INVALID')
        manifest=plain(DATA/'local/av-manual'/key/'exports'/eid/'manifest.json'); m=obj(manifest); z=plain(DATA/'archives'/(eid+'.zip')); zh=digest(z); mh=digest(manifest)
        entries=m['artifacts']; require(isinstance(entries,dict) and len(entries)<=10000,'MANIFEST_LIMIT')
        names=set()
        for n,a in entries.items():
            rp=pathlib.PurePosixPath(n); require(not rp.is_absolute() and rp.as_posix()==n and rp.parts and all(x not in ('.','..') for x in rp.parts) and '\\' not in n and ':' not in n and n.casefold() not in names and n!='manifest.json','ARTIFACT_PATH_INVALID'); names.add(n.casefold())
            f=plain(manifest.parent/n); require(f.stat().st_size==a['size_bytes'] and digest(f)==a['sha256'],'ARTIFACT_CHANGED')
        results.append({'registered_artifact_hashes_match':True,'zip_sha256':zh,'manifest_sha256':mh,'bytes':z.stat().st_size,'db_binding_ok':zh==e['zip_sha256'] and mh==e['manifest_sha256'] and z.stat().st_size==e['size_bytes'],'artifact_count':len(m['artifacts']),'png_count':sum(n.startswith('images/') and n.endswith('.png') for n in entries),'historical_match':zh==ZIP and mh==MANIFEST and z.stat().st_size==103890957})
    return results
def files():
    out={}
    for p in (ETC/'installation.json',ETC/'web.toml',ETC/'proxy.env',ETC/'Caddyfile',ROOT/'app/scripts/ytr-vps-admin.py',ROOT/'environments/web/pyvenv.cfg',ROOT/'environments/engine/pyvenv.cfg',P('/etc/fail2ban/jail.d/ytr-http-auth.conf'),P('/etc/fail2ban/filter.d/ytr-http-auth.conf')):
        # Return metadata only; no config contents.
        out[str(p)]=optional(p)
    return out
def process_counts():
    counts=collections.Counter()
    for p in P('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            name=(p/'comm').read_text().strip(); exe=(p/'exe').resolve().name
            for kind in ('agy','ffmpeg','ffprobe','yt-dlp','deno'):
                if name==kind or exe==kind: counts[kind]+=1
        except (OSError,ValueError): pass
    return dict(counts)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args(); require(os.geteuid()==0,'ROOT_REQUIRED')
    target=P(args.output).absolute(); require(target.parent.resolve()==target.parent and target.parent.is_dir(),'OUTPUT_PARENT_UNEXPECTED'); require(target.parent==P('/tmp') and re.fullmatch(r'ytr-w07-[a-zA-Z0-9_.-]+\.json',target.name),'OUTPUT_MUST_BE_W07_TMP_JSON')
    # Exclusive creation only after read-only observations; no overwrite.
    out={'schema':'ytr_w07_readonly_diagnostic_v1','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'READ_ONLY_DISCOVERY_NOT_DEPLOYMENT_APPROVAL','provider_calls':0,'service_changes':0}
    section('resources',resources,out); section('app_git',lambda:git_info(ROOT/'app'),out);section('engine_git',lambda:git_info(ROOT/'engine'),out);section('installation',install,out);section('units_before',units,out);section('protected_files',files,out);section('operational_evidence',evidence,out);section('process_counts_before',process_counts,out)
    rows=[]
    try: out['db_before'],rows=db_snapshot(True)
    except Exception as exc: errors.append({'section':'db_before','type':type(exc).__name__})
    section('ledger_before',ledgers,out)
    if 'db_before' in out: section('existing_exports',lambda:exports(rows),out)
    section('ledger_after',ledgers,out);section('db_after',db_snapshot,out);section('units_after',units,out);section('process_counts_after',process_counts,out)
    out['db_snapshot_stable']='db_before' in out and out['db_before']==out.get('db_after'); out['ledger_snapshot_stable']='ledger_before' in out and 'counts' in out['ledger_before'] and out['ledger_before']==out.get('ledger_after')
    try:
        a=out['units_before']['ytr-web-worker.service']; b=out['units_after']['ytr-web-worker.service']; out['worker_identity_stable']=bool(a.get('MainPID') and a.get('InvocationID')) and all(a.get(k)==b.get(k) for k in ('MainPID','InvocationID','NRestarts'))
    except (KeyError,TypeError): out['worker_identity_stable']=False
    out['errors']=errors; out['status']='DISCOVERY_COLLECTED_REVIEW_REQUIRED' if not errors else 'DISCOVERY_PARTIAL_BLOCKED'; out['deployment_authorized']=False
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f: json.dump(out,f,indent=2,ensure_ascii=True); f.write('\n')
    print(out['status']); print('RESULT_SHA256='+digest(target)); print('RESULT='+str(target)); return 2 if errors else 0
if __name__=='__main__':
    try: sys.exit(main())
    except Exception as exc: print('DIAGNOSTIC_BLOCKED:'+type(exc).__name__,file=sys.stderr);sys.exit(2)
