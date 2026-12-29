import hashlib, importlib.util, json, os, pathlib, re, sys, tempfile
P = pathlib.Path

def label(x):
    return x if isinstance(x, str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,150}', x) else 'REDACTED'

def summarize(e):
    o = {'type': type(e).__name__, 'code': 'REVIEW_REQUIRED', 'frames': []}
    if isinstance(e, ValueError) and re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}', str(e)):
        o['code'] = str(e)
    tb = e.__traceback__
    while tb:
        f = tb.tb_frame
        name = f.f_code.co_name
        loc = f.f_locals
        o['frames'].append({'file': label(P(f.f_code.co_filename).name), 'function': label(name), 'line': tb.tb_lineno})
        if name in ('plain', 'checked', 'accepted', 'owned_dir', 'verify_new', 'verify_tree'):
            for k in ('p', 'path', 'root'):
                if isinstance(loc.get(k), (P, str)):
                    o['failed_path_name'] = label(P(loc[k]).name)
                    break
        if name == 'preflight' and isinstance(loc.get('n'), str):
            o['unit_or_check'] = label(loc['n'])
        if name == 'parity':
            a, b = loc.get('a'), loc.get('b')
            if isinstance(a, dict) and isinstance(b, dict):
                keys = ('protected_before','db_before','ledger_before','existing_exports','app_git','engine_git','web_git','installation','dependencies','worker_probe','systemd_support')
                o['parity_mismatch_sections'] = [k for k in keys if a.get(k) != b.get(k)]
                diffs = []
                for n in ('ytr-web.service','ytr-web.socket','ytr-web-worker.service','ytr-caddy.service','fail2ban.service'):
                    for k in ('MainPID','InvocationID','NRestarts','ActiveState','unit_files','effective_properties_digest'):
                        if a.get('units_before',{}).get(n,{}).get(k) != b.get('units_before',{}).get(n,{}).get(k): diffs.append([n,k])
                o['parity_unit_mismatches'] = diffs
        if name == 'snapshot' and isinstance(loc.get('p'), P):
            p = loc['p']
            if p.parent == P('/tmp') and re.fullmatch(r'ytr-v2-w03-a-[0-9T_Z-]+\.json',p.name):
                try:
                    st = p.lstat()
                    if p.is_symlink() or not p.is_file() or st.st_uid != 0 or st.st_size > 16*1024**2: raise ValueError('REPORT_IDENTITY')
                    raw = p.read_bytes(); j = json.loads(raw)
                    o['a_report'] = {'name':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'status':label(j.get('status')),
                        'failed_checks':[label(k) for k,v in j.get('checks',{}).items() if v is not True],
                        'unstable':[label(k) for k,v in j.get('stable',{}).items() if v is not True],
                        'errors':[{'section':label(x.get('section')),'type':label(x.get('type'))} for x in j.get('errors',[]) if isinstance(x,dict)]}
                except Exception as x:
                    o['a_report_unavailable'] = type(x).__name__
        tb = tb.tb_next
    return o

def main():
    assert os.geteuid() == 0
    assert len(sys.argv) == 2
    folder = P(sys.argv[1]); assert folder.parent == P('/tmp') and re.fullmatch(r'ytr-v2-w03-def\.[A-Za-z0-9]+',folder.name) and folder.resolve() == folder
    pins = {'ytr-v2-w03-def-v1.py':'4e8f1b1810a271efe239fa2781f52f7985893126c6fd1cfa7050424c883fbb8a',
            'ytr-v2-w03-a-readonly-v2.py':'3261f98a2b3de2996bcfa0b58e0dff12c2634533922b403eb2597c8e06016406',
            'ytr-w07-readonly-diagnostic-v1.py':'101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04',
            'ytr-v2-w03-bc-resume-v1.py':'c566436e7bf62bc3d65e3bb20deb0298bc357a3f9e5994389116daf4061a4046'}
    for name, sha in pins.items():
        p = folder/name; st = p.lstat()
        assert p.resolve() == p and p.is_file() and st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o022 and hashlib.sha256(p.read_bytes()).hexdigest() == sha
    spec = importlib.util.spec_from_file_location('def_readonly', folder/'ytr-v2-w03-def-v1.py')
    h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
    def forbidden(*a, **k): raise ValueError('PLAN_MUTATION_FORBIDDEN')
    h.transition = forbidden; h.request = forbidden
    result = {'schema':'ytr_w03_def_plan_diagnostic_v1','scope':'READONLY_PLAN_ONLY','transition_authorized':False}
    try:
        rc = h.main('--plan'); result.update(status='PLAN_PASSED_REVIEW_REQUIRED',plan_returncode=rc)
    except Exception as e:
        result.update(status='PLAN_BLOCKED_REVIEW_REQUIRED',failure=summarize(e),plan_returncode=2)
    raw = (json.dumps(result,indent=2,ensure_ascii=True)+'\n').encode()
    fd, path = tempfile.mkstemp(prefix='ytr-w03-def-plan-diagnostic-',suffix='.json',dir='/tmp')
    with os.fdopen(fd,'wb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
    print('RESULT='+path); print('SHA256='+hashlib.sha256(raw).hexdigest()); print(raw.decode(),end='')
    return result['plan_returncode']

if __name__ == '__main__': sys.exit(main())
