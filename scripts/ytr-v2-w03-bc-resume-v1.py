#!/usr/bin/env python3
"""CI502 bounded synthetic resume; preserve CI496 and production."""
import datetime, hashlib, importlib.util, json, os, pathlib, pwd, re, stat, sys, uuid
P = pathlib.Path
STAGING = P('/srv/ytr/v2-staging')
OLD = STAGING/'ci496-70ac957d8249'
PIN = '73088adbd209d3356d87283a6afc6712c12e55d6'
TREE = 'ff0160c16be56b604d5724f28b903c27e1c98966'
V1_SHA = '073c6f9a2666bd7d244e6e7c498e48720644a6e8878f81f229b4fda1b43e6362'
DIAG_SHA = 'af4987ee3db4951b3aedb2fafaa5ad01a197f91fc5588b4cfd518491c1181c44'
EVIDENCE = {
    'ytr-v2-w03-credential-20261229T142831Z-e8d9e4f0e107.json': '34ae076a38870c4876af5ea68eba48dcae165503f1a1dd25359411c90dcfd73c',
    'ytr-v2-w03-a-20261229T142831_746620Z.json': '4273e6da9b6fa7b07177759eb1d952c2af86c108df4c1a89e37a31c94c752121',
    'ytr-v2-w03-a-20261229T142838_407581Z.json': 'b4554a51bdd856963cf298c944cdb122638fa72bcfcdeb16d1ea52731c6696a9',
}


def need(ok, code):
    if not ok:
        raise ValueError(code)


def load(path, sha, name):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1
         and not st.st_mode & 0o022 and hashlib.sha256(path.read_bytes()).hexdigest() == sha, 'SOURCE_DIGEST')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_old(v, d):
    d.verify_existing(v)
    for name, sha in EVIDENCE.items():
        d.checked(P('/tmp')/name, sha)
    need(v.inactive('ytr-w03bc-e8d9e4f0e107-engine.service'), 'UNIT_NOT_INACTIVE')
    objects = OLD/'app/.git/objects'
    d.owned_dir(OLD/'app/.git', 0)
    d.owned_dir(objects, 0)
    need(not (objects/'info/alternates').exists() and not (objects/'info/alternates').is_symlink(), 'OLD_ALTERNATES')
    return objects


def verify_new(v, path):
    need(v.git(path, 'rev-parse', 'HEAD') == PIN and v.git(path, 'rev-parse', 'HEAD^{tree}') == TREE
         and not v.git(path, 'status', '--porcelain', '--untracked-files=all'), 'CORRECTED_PIN')


def stage(v, root, objects, gid):
    # Own Git metadata; the frozen CI496 object store is only an alternate.
    app, engine = root/'app', root/'engine'
    v.git(root, 'init', '-q', str(app))
    alt = app/'.git/objects/info/alternates'
    alt.write_text(str(objects)+'\n', encoding='ascii')
    shallow = OLD/'app/.git/shallow'
    if shallow.exists() or shallow.is_symlink():
        st = shallow.lstat()
        raw = shallow.read_bytes() if stat.S_ISREG(st.st_mode) else b''
        need(st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o022 and raw
             and all(re.fullmatch(rb'[0-9a-f]{40}', x) for x in raw.splitlines()), 'OLD_SHALLOW')
        (app/'.git/shallow').write_bytes(raw)
    v.git(app, 'update-ref', 'refs/ytr/reuse-base', v.PIN)
    exists = v.run(['git','-C',app,'cat-file','-e',PIN+'^{commit}'], check=False).returncode == 0
    if not exists:
        v.git(app, '-c', 'protocol.file.allow=never', '-c', 'protocol.ext.allow=never',
              '-c', 'fetch.fsckObjects=true', 'fetch', '--no-tags', '--depth=1', '--no-recurse-submodules',
              '--no-auto-gc', v.REPO, PIN)
    need(v.git(app, 'rev-parse', PIN+'^{tree}') == TREE, 'CORRECTED_TREE')
    v.git(app, 'checkout', '--detach', PIN)
    v.git(app, 'worktree', 'add', '--detach', str(engine), PIN)
    verify_new(v, app); verify_new(v, engine)
    index = P(v.git(engine, 'rev-parse', '--path-format=absolute', '--git-path', 'index'))
    st = index.lstat()
    need(index.parent.parent == app/'.git/worktrees' and index.resolve() == index
         and stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1, 'STAGING_INDEX')
    os.chown(index, 0, gid); os.chmod(index, 0o640)
    return {'old_objects_alternate': True, 'candidate_present_locally': exists, 'github_fetch_performed': not exists,
            'app_engine_verified': True, 'index_mode': '0640'}


CHILD_TAIL = r'''
if __name__ == '__main__':
    import contextlib, io
    try:
        need(len(sys.argv)==4 and sys.argv[1]=='--child' and sys.argv[2] in ('engine','web','kill'),'EXPLICIT_SCOPE')
        print('YTR_W03_RESUME_ENTERED',flush=True)
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf): child(sys.argv[2],P(sys.argv[3]))
        print('YTR_W03_RESUME_JSON='+json.dumps(json.loads(buf.getvalue()),sort_keys=True),flush=True)
    except (Exception,SystemExit) as e:
        code=str(e) if isinstance(e,ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}',str(e)) else 'REVIEW_REQUIRED'
        kind=type(e).__name__
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',kind): kind='OTHER'
        line=None
        tb=e.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_name=='child': line=tb.tb_lineno
            tb=tb.tb_next
        print('YTR_W03_RESUME_ERROR='+json.dumps({'type':kind,'code':code,'child_line':line},sort_keys=True),flush=True)
        sys.exit(2)
'''


def probe_source(raw, old_pin, old_tree):
    need(hashlib.sha256(raw).hexdigest() == V1_SHA, 'SOURCE_DIGEST')
    s = raw.decode('utf-8')
    need(s.count('\ndef main():') == 1, 'PROBE_ANCHOR')
    s = s.split('\ndef main():', 1)[0]
    for a,b in (("PIN='"+old_pin+"'", "PIN='"+PIN+"'"), ("TREE='"+old_tree+"'", "TREE='"+TREE+"'"),
                ("r'ci496-[0-9a-f]{12}'", "r'ci502-[0-9a-f]{12}'")):
        need(s.count(a) == 1, 'PROBE_ANCHOR'); s=s.replace(a,b)
    s += '\n'+CHILD_TAIL
    compile(s, 'probe.py', 'exec')
    return s.encode('utf-8')


def run_child(v, root, name, mode, python):
    cp = v.run(v.unit_args(root,name,mode,python), timeout=330, check=False)
    lines = cp.stdout.decode('utf-8','replace').splitlines()
    result = [x.split('=',1)[1] for x in lines if x.startswith('YTR_W03_RESUME_JSON=')]
    errors = [x.split('=',1)[1] for x in lines if x.startswith('YTR_W03_RESUME_ERROR=')]
    out = {'returncode': cp.returncode, 'entered': 'YTR_W03_RESUME_ENTERED' in lines}
    if len(result)==1: out['result']=json.loads(result[0])
    if len(errors)==1: out['error']=json.loads(errors[0])
    return out


def child_pass(mode, out):
    if out.get('returncode') != 0 or out.get('entered') is not True or 'error' in out: return False
    r = out.get('result', {})
    if not isinstance(r, dict): return False
    if mode=='engine':
        return (all(r.get(k) is True for k in ('credential_delivery','credential_readonly','normal_cleanup',
                'exception_cleanup','receipt','chunk','synthetic_network_downloader_replaced'))
                and r.get('failure_path_tests_passed')==3 and 0 < r.get('duration_ms',0) <= 300000
                and 0 < r.get('media_bytes',0) <= 14800000 and 0 < r.get('wire_upper_bytes',0) <= 20000000)
    return (all(r.get(k) is True for k in ('pin','plan','ownership','temporary_db_waiting_approval'))
            and r.get('attempts')==0 and r.get('frames')==0)


def safe_error(e):
    code=str(e) if isinstance(e,ValueError) else ''
    return {'type':type(e).__name__, 'code':code if re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}',code) else 'REVIEW_REQUIRED'}


def main():
    need(os.geteuid()==0 and sys.argv[1:]==['--resume-ci502-synthetic-only'], 'EXPLICIT_SCOPE')
    v=load(OLD/'probe.py',V1_SHA,'_frozen_v1')
    d=load(OLD/'probe-init-e8d9e4f0e107.py',DIAG_SHA,'_frozen_diag')
    here=P(__file__).resolve().parent
    a=d.checked(here/'ytr-v2-w03-a-readonly-v2.py',v.A_SHA)
    d.checked(here/'ytr-w07-readonly-diagnostic-v1.py',v.BASE_SHA)
    old=v.accepted(d.checked(v.REPORT,v.REPORT_SHA))
    token=uuid.uuid4().hex[:12]
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    result=P('/tmp')/('ytr-v2-w03-resume-'+stamp+'-'+token+'.json')
    o={'schema':'ytr_v2_w03_bc_resume_v1','scope':'CI502_STAGING_SYNTHETIC_ONLY','candidate_commit':PIN,
       'candidate_tree':TREE,'original_staging':str(OLD),'checks':{},'errors':[],'provider_requests':0,
       'actual_video_downloads':0,'agy_executions':0,'usage_queries':0,'real_credentials':0,'transition_authorized':False}
    before=None; root=None; cred=None; ident=None; units=[]; phase='preflight'
    try:
        objects=verify_old(v,d)
        before,o['preflight']=v.snapshot(a); v.parity(old,before); o['checks']['preflight']=True
        phase='staging'
        os.umask(0o022)
        candidate=STAGING/('ci502-'+token); candidate.mkdir(mode=0o755); root=candidate; o['staging']=str(root)
        user=pwd.getpwnam('ytr'); o['git_reuse']=stage(v,root,objects,user.pw_gid)
        work=root/'work'; work.mkdir(mode=0o700); os.chown(work,user.pw_uid,user.pw_gid)
        (root/'bin').mkdir(); d.exclusive(root/'bin/agy',b'#!/bin/sh\nexit 99\n',0o755)
        probe=probe_source((OLD/'probe.py').read_bytes(),v.PIN,v.TREE)
        d.exclusive(root/'probe.py',probe,0o644); o['probe_sha256']=hashlib.sha256(probe).hexdigest()
        os.umask(0o077); cred=root/'synthetic.cookies'; ident=d.exclusive(cred,v.COOKIE,0o600)
        o['checks']['staging']=True
        for mode,python in (('engine',v.ENGINE),('web',v.WEB),('kill',v.ENGINE)):
            phase=mode; name='ytr-w03bc-'+token+'-'+mode+'.service'
            need(d.unit_state(v,name).get('LoadState')=='not-found','UNIT_COLLISION')
            units.append(name); o.setdefault('units',[]).append(name)
            if mode=='kill':
                o[mode]=v.kill_test(root,name)
                need(all(o[mode].get(k) is True for k in ('forced_sigkill','private_jar_absent_after','unit_inactive')),'KILL_RESULT')
            else:
                try:
                    o[mode]=run_child(v,root,name,mode,python)
                    need(child_pass(mode,o[mode]),'CHILD_RESULT')
                finally: v.stop_test(name)
            o['checks'][mode]=True
        phase='staging_final'; verify_new(v,root/'app'); verify_new(v,root/'engine'); o['checks']['staging_final']=True
    except (Exception,SystemExit) as e:
        o['errors'].append({'phase':phase,**safe_error(e)})
    finally:
        for name in units:
            try: v.stop_test(name)
            except Exception as e: o['errors'].append({'phase':'unit_cleanup',**safe_error(e)})
        if ident is not None:
            try:
                st=cred.lstat(); need((st.st_dev,st.st_ino)==ident and stat.S_ISREG(st.st_mode) and cred.read_bytes()==v.COOKIE,'CREDENTIAL_CLEANUP')
                cred.unlink()
            except Exception as e: o['errors'].append({'phase':'credential_cleanup',**safe_error(e)})
        try:
            verify_old(v,d)
            after,o['postflight']=v.snapshot(a); v.parity(old,after)
            if before is not None: v.parity(before,after)
            o['checks']['preserved']=True
        except Exception as e: o['errors'].append({'phase':'postflight',**safe_error(e)})
        passed=not o['errors'] and set(o['checks'])=={'preflight','staging','engine','web','kill','staging_final','preserved'} and all(o['checks'].values())
        o['status']='W03_BC_RESUME_COLLECTED_REVIEW_REQUIRED' if passed else 'W03_BC_RESUME_BLOCKED_REVIEW_REQUIRED'
        v.save(result,o); print('RESULT='+str(result)); print('SHA256='+v.sha(result)); print(json.dumps(o,indent=2))
        return 0 if passed else 2


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e: print('W03_RESUME_BLOCKED:'+type(e).__name__+':'+safe_error(e)['code'],file=sys.stderr); sys.exit(2)
