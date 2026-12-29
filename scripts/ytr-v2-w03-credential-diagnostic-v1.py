#!/usr/bin/env python3
"""Bounded W03 initial-path diagnostic. No media or production transition."""
import datetime, hashlib, importlib.util, inspect, json, os, pathlib, pwd, re, stat, subprocess, sys, uuid
P = pathlib.Path
ROOT = P('/srv/ytr/v2-staging/ci496-70ac957d8249')
V1_SHA = '073c6f9a2666bd7d244e6e7c498e48720644a6e8878f81f229b4fda1b43e6362'
EVIDENCE = {
    'ytr-v2-w03-bc-20261229T133143Z-70ac957d8249.json': (995, 'b17d8e3167de98153dc0b2027378df04c861af6493a5f10b4dc04e93a6b14ae5'),
    'ytr-v2-w03-a-20261229T133143_545973Z.json': (39181, '3dd11efd39626844e705ac90b573fadc44a3a7031ece07df81278da4426e10f1'),
    'ytr-v2-w03-a-20261229T133150_438441Z.json': (39182, '6531e23efd45945f8e7e40ac76b3d55da56f5cfd25948a4fbf6e01eeebc0acac'),
    'ytr-v2-w03-a-20261229T124648Z.json': (39181, '5a78d24dbc15eaae1e36f75f9ccdda6420102d8d0dceaace368c30bc5e885f6c'),
}
EVIDENCE.update({
    'ytr-v2-w03-init-20261229T141721Z-a99635fe9898.json': (None, '7fb47c93580e97a3690068e7f9bc0e86353c3fc25688d8c8554fa5968c58d8d0'),
    'ytr-v2-w03-a-20261229T141722_091859Z.json': (None, '753ac3699bb6c63f08d4f6a2426ad307513bcb99500a317e41d41bf43688e008'),
    'ytr-v2-w03-a-20261229T141728_672844Z.json': (None, 'a04c19685a642da2703009d31a60e4aabacccf71c919857463a1e25027815e6e'),
})
ANCHORS = (
    ('ROOT', 'import socket'),
    ('MOCK_IMPORT', 'from unittest.mock import patch,Mock'),
    ('UID', "user=pwd.getpwnam('ytr')"),
    ('NETWORK', 'try: s=socket.socket('),
    ('PROTECTED_PATHS', "for p in ('/srv/ytr/data'"),
    ('AUDIT_HOOK', 'def audit(event,args):'),
    ('PRODUCT_IMPORT', 'from ytresearch import av_acquire as a, research_batch as b'),
    ('CREDENTIAL_DIRECTORY', "cred=P(os.environ['CREDENTIALS_DIRECTORY'])"),
    ('CREDENTIAL_READ', 'need(a.read_service_credential()==COOKIE'),
    ('CONFIG', 'data=work/'),
    ('MEDIA_IMPORT', 'import av, PIL'),
    ('PRODUCT_MEDIA_IMPORT', 'from ytresearch import av_product as product'),
    ('BEFORE_DATA_CREATION', 'for p in (cfg.root,cfg.source,cfg.archives):'),
)
CODES = frozenset(('CHILD_ROOT', 'CHILD_UID', 'NETWORK_SOCKET_ALLOWED', 'PRODUCTION_PATH_VISIBLE', 'CHILD_EXEC_FORBIDDEN', 'PROVIDER_EXEC_FORBIDDEN', 'CREDENTIAL_DELIVERY', 'YOUTUBE_AUTH_CREDENTIAL_INVALID', 'YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE', 'CHILD_MODE', 'EXPLICIT_SCOPE', 'SOURCE_DIGEST', 'STAGING_PIN', 'STAGING_LAYOUT', 'STAGING_WORK', 'STAGING_EVIDENCE', 'UNIT_COLLISION', 'UNIT_NOT_INACTIVE', 'CREDENTIAL_REMAINS', 'TRACE_CONTRACT', 'PROTECTED_DRIFT', 'UNIT_DRIFT', 'WORKER_DRIFT', 'COMMAND_FAILED'))
TYPES = frozenset(('ValueError', 'BatchError', 'YouTubeInputError', 'OSError', 'PermissionError', 'FileNotFoundError', 'ModuleNotFoundError', 'ImportError', 'KeyError', 'TypeError', 'AttributeError', 'RuntimeError', 'SystemExit', 'AssertionError', 'TimeoutExpired', 'CalledProcessError', 'JSONDecodeError', 'LookupError', 'UnicodeError', 'SyntaxError'))
MODULES = frozenset(('av', 'PIL', 'ytresearch', 'socket', '_socket', 'ssl', '_ssl', 'unittest', 'pwd'))

class Boundary(BaseException):
    pass


def need(ok, code):
    if not ok:
        raise ValueError(code)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(path, expected, size=None):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o022 and (size is None or st.st_size == size) and digest(path) == expected, 'SOURCE_DIGEST')
    return path


def load_v1():
    path = checked(ROOT / 'probe.py', V1_SHA)
    spec = importlib.util.spec_from_file_location('_w03_frozen_v1', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def safe_error(exc):
    code = str(exc) if isinstance(exc, ValueError) else ''
    out = {'type': type(exc).__name__ if type(exc).__name__ in TYPES else 'OTHER', 'code': code if code in CODES else 'REVIEW_REQUIRED'}
    if isinstance(exc, OSError) and type(exc.errno) is int:
        out['errno'] = exc.errno
    if isinstance(exc, ImportError) and exc.name in MODULES:
        out['module'] = exc.name
    if isinstance(exc, SystemExit) and type(exc.code) is int:
        out['exit_code'] = exc.code
    return out


def acl_summary(fd):
    import struct
    try:
        raw = os.getxattr(fd, 'system.posix_acl_access')
    except OSError as exc:
        return {'available': False, 'errno': exc.errno}
    if len(raw) < 4 or (len(raw)-4) % 8 or struct.unpack_from('<I', raw)[0] != 2:
        return {'available': False, 'invalid_format': True}
    tags = {1:'owner', 2:'named_user', 4:'group', 8:'named_group', 16:'mask', 32:'other'}
    rows = []
    for tag, perm, ident in struct.iter_unpack('<HHI', raw[4:]):
        row = {'tag': tags.get(tag, 'unknown'), 'perm': perm}
        if tag == 2:
            row['identity'] = 'service' if ident == os.geteuid() else 'root' if ident == 0 else 'other'
        rows.append(row)
    return {'available': True, 'entries': rows}


def credential_observation(frame, expected):
    st, handle = frame.f_locals['st'], frame.f_locals['handle']
    fd = handle.fileno()
    raw = os.pread(fd, 1024**2+1, 0)
    valid = True
    try:
        frame.f_globals['validate_cookie_bytes'](raw)
    except ValueError:
        valid = False
    path = frame.f_locals['path']
    return {
        'file_mode': format(stat.S_IMODE(st.st_mode), '04o'),
        'owner': 'root' if st.st_uid == 0 else 'service' if st.st_uid == os.geteuid() else 'other',
        'link_count': st.st_nlink, 'size_bytes': st.st_size,
        'mount_readonly': bool(os.fstatvfs(fd).f_flag & os.ST_RDONLY),
        'access_read': os.access(path, os.R_OK), 'access_write': os.access(path, os.W_OK),
        'acl': acl_summary(fd),
        'predicates': {
            'regular': stat.S_ISREG(st.st_mode), 'single_link': st.st_nlink == 1,
            'owner_allowed': st.st_uid in (0, os.geteuid()),
            'mode_no_group_other': not bool(st.st_mode & 0o077),
            'size_allowed': 0 < st.st_size <= 1024**2,
            'read_length_matches': len(raw) == st.st_size,
            'synthetic_bytes_match': raw == expected,
            'cookie_format_valid': valid,
        },
    }


def trace_initial(child, root):
    source, first = inspect.getsourcelines(child)
    anchors = []
    for label, prefix in ANCHORS:
        matches = [first+i for i, line in enumerate(source) if line.lstrip().startswith(prefix)]
        need(len(matches) == 1, 'TRACE_CONTRACT')
        anchors.append((matches[0], label))
    need(anchors == sorted(anchors) and len({x[0] for x in anchors}) == len(anchors), 'TRACE_CONTRACT')
    state = {'child_entered': False, 'phase': 'ENTRY', 'line': None, 'boundary_reached': False}
    boundary = anchors[-1][0]
    # Compile only the exact prefix; the first data write and all later code
    # are absent from the executable, even if tracing fails.
    ns = dict(child.__globals__, _w03_boundary=Boundary)
    prefix = '\n'*(first-1) + ''.join(source[:boundary-first]) + '        raise _w03_boundary()\n'
    exec(compile(prefix, child.__code__.co_filename, 'exec'), ns)
    initial = ns['child']
    def local(frame, event, arg):
        if event == 'line':
            line = frame.f_lineno
            state['line'] = line
            state['phase'] = next((label for pos, label in reversed(anchors) if pos <= line), 'ENTRY')
        return local
    def credential_trace(frame, event, arg):
        if event == 'line' and 'st' in frame.f_locals and 'credential_observation' not in state:
            try:
                state['credential_observation'] = credential_observation(frame, child.__globals__['COOKIE'])
            except Exception as exc:
                state['credential_observation'] = {'diagnostic_error': safe_error(exc)}
        if event == 'exception':
            state['credential_exception_line'] = frame.f_lineno
        return credential_trace
    def global_trace(frame, event, arg):
        if event == 'call' and frame.f_code is initial.__code__:
            state['child_entered'] = True
            return local
        if (event == 'call' and frame.f_code.co_name == 'read_service_credential'
                and frame.f_globals.get('__name__') == 'ytresearch.av_acquire'
                and P(frame.f_code.co_filename) == root/'app/ytresearch/av_acquire.py'):
            return credential_trace
        return None
    sys.settrace(global_trace)
    try:
        initial('engine', root)
    except Boundary:
        state['boundary_reached'] = state['line'] == boundary and state['child_entered']
        need(state['boundary_reached'], 'TRACE_CONTRACT')
    except (Exception, SystemExit) as exc:
        state['error'] = safe_error(exc)
    finally:
        sys.settrace(None)
    need(state['boundary_reached'] or 'error' in state, 'TRACE_CONTRACT')
    return state


def child_main():
    print('YTR_W03_INIT_ENTERED', flush=True)
    try:
        v = load_v1()
        outcome = trace_initial(v.child, ROOT)
    except (Exception, SystemExit) as exc:
        outcome = {'child_entered': False, 'phase': 'PROBE_LOAD_OR_TRACE', 'boundary_reached': False, 'error': safe_error(exc)}
    print('YTR_W03_INIT_JSON=' + json.dumps(outcome, sort_keys=True), flush=True)
    return 0 if outcome['boundary_reached'] else 2


def owned_dir(path, uid, mode=None):
    st = path.lstat()
    need(path.resolve() == path and stat.S_ISDIR(st.st_mode) and st.st_uid == uid and not st.st_mode & 0o022 and (mode is None or stat.S_IMODE(st.st_mode) == mode), 'STAGING_LAYOUT')


def exclusive(path, raw, mode):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode), 'wb') as out:
        os.fchmod(out.fileno(), mode)
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
        st = os.fstat(out.fileno())
    return st.st_dev, st.st_ino


def verify_existing(v):
    for d in (ROOT.parent, ROOT, ROOT/'app', ROOT/'engine', ROOT/'bin'):
        owned_dir(d, 0)
    v.verify_tree(ROOT/'app')
    v.verify_tree(ROOT/'engine')
    owned_dir(ROOT/'work', pwd.getpwnam('ytr').pw_uid, 0o700)
    need(not any((ROOT/'work'/n).exists() or (ROOT/'work'/n).is_symlink() for n in ('data','fixture.mp4','synthetic-job.json','kill-ready.json')), 'STAGING_WORK')
    need(not (ROOT/'synthetic.cookies').exists() and not (ROOT/'synthetic.cookies').is_symlink(), 'CREDENTIAL_REMAINS')
    for n in ('engine', 'web', 'kill'):
        need(v.inactive('ytr-w03bc-70ac957d8249-'+n+'.service'), 'UNIT_NOT_INACTIVE')
    need(v.inactive('ytr-w03bc-a99635fe9898-engine.service'), 'UNIT_NOT_INACTIVE')
    for name, (size, sha) in EVIDENCE.items():
        checked(P('/tmp')/name, sha, size)


def unit_state(v, name):
    p = v.run(['systemctl', 'show', '-p', 'LoadState', '-p', 'ActiveState', '-p', 'MainPID', '-p', 'Result', '-p', 'ExecMainCode', '-p', 'ExecMainStatus', name], check=False)
    fields = dict(line.split('=', 1) for line in p.stdout.decode('ascii', 'replace').splitlines() if '=' in line)
    allowed = ('LoadState','ActiveState','MainPID','Result','ExecMainCode','ExecMainStatus')
    return {'returncode': p.returncode, **{k: fields[k] for k in allowed if k in fields and re.fullmatch(r'[a-zA-Z0-9_-]{1,40}', fields[k])}}


def collect(v, name, probe):
    args = v.unit_args(ROOT, name, 'engine', v.ENGINE)
    need(args[-7:] == [v.ENGINE, '-I', '-B', str(ROOT/'probe.py'), '--child', 'engine', str(ROOT)], 'TRACE_CONTRACT')
    args[-4] = str(probe)
    cp = v.run(args, timeout=330, check=False)
    lines = cp.stdout.decode('utf-8', 'replace').splitlines()
    markers = [x.removeprefix('YTR_W03_INIT_JSON=') for x in lines if x.startswith('YTR_W03_INIT_JSON=')]
    out = {'command_returncode': cp.returncode, 'entry_marker': 'YTR_W03_INIT_ENTERED' in lines, 'unit_after_wait': unit_state(v, name)}
    if len(markers) == 1:
        out['probe'] = json.loads(markers[0])
    else:
        out['probe'] = None
    err = cp.stderr.decode('utf-8', 'replace').lower()
    out['stderr_hints'] = [label for label, pattern in (('BUS', 'failed to connect to bus'), ('TRANSIENT_START', 'failed to start transient'), ('PROPERTY', 'failed to set unit properties'), ('EXEC', 'failed to execute'), ('PERMISSION', 'permission denied'), ('INVALID_ARGUMENT', 'invalid argument')) if pattern in err]
    return out


def main():
    need(os.geteuid() == 0 and sys.argv[1:] == ['--diagnose-credential-predicates-only'], 'EXPLICIT_SCOPE')
    v = load_v1()
    here = P(__file__).resolve().parent
    a = checked(here/'ytr-v2-w03-a-readonly-v2.py', v.A_SHA)
    checked(here/'ytr-w07-readonly-diagnostic-v1.py', v.BASE_SHA)
    old = v.accepted(checked(v.REPORT, v.REPORT_SHA))
    token = uuid.uuid4().hex[:12]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    name = 'ytr-w03bc-'+token+'-engine.service'
    result = P('/tmp')/('ytr-v2-w03-credential-'+stamp+'-'+token+'.json')
    out = {'schema': 'ytr_v2_w03_credential_diagnostic_v1', 'scope': 'EXISTING_STAGING_CREDENTIAL_PREDICATES_ONLY', 'staging': str(ROOT), 'candidate_commit': v.PIN, 'candidate_tree': v.TREE, 'provider_requests': 0, 'agy_executions': 0, 'production_writes': 0, 'transition_authorized': False, 'errors': []}
    before = None
    cred = ROOT/'synthetic.cookies'
    ident = None
    attempted = False
    phase = 'preflight'
    try:
        verify_existing(v)
        before, out['preflight'] = v.snapshot(a)
        v.parity(old, before)
        phase = 'new_diagnostic_unit'
        need(unit_state(v, name).get('LoadState') == 'not-found', 'UNIT_COLLISION')
        probe = ROOT/('probe-init-'+token+'.py')
        exclusive(probe, P(__file__).read_bytes(), 0o644)
        ident = exclusive(cred, v.COOKIE, 0o600)
        out['unit'] = name
        attempted = True
        out['engine'] = collect(v, name, probe)
    except (Exception, SystemExit) as exc:
        out['errors'].append({'phase': phase, **safe_error(exc)})
    finally:
        if attempted:
            try:
                v.stop_test(name)
                out['unit_inactive'] = True
                jp = v.run(['journalctl', '--no-pager', '-u', name, '-o', 'cat'], check=False)
                out['journal_returncode'] = jp.returncode
                journal = jp.stdout.decode('utf-8', 'replace')
                out['journal_message_count'] = sum(bool(line.strip()) for line in journal.splitlines())
                out['journal_exit_statuses'] = sorted(set(re.findall(r'status=([0-9]+/[A-Z0-9_]+)', journal)))
                out['unit_creation_observed'] = bool(out.get('engine', {}).get('entry_marker') or (jp.returncode == 0 and out['journal_exit_statuses']))
            except Exception as exc:
                out['errors'].append({'phase': 'unit_cleanup', **safe_error(exc)})
        if ident is not None:
            try:
                st = cred.lstat()
                need((st.st_dev, st.st_ino) == ident and stat.S_ISREG(st.st_mode) and cred.read_bytes() == v.COOKIE, 'CREDENTIAL_REMAINS')
                cred.unlink()
            except Exception as exc:
                out['errors'].append({'phase': 'credential_cleanup', **safe_error(exc)})
        try:
            verify_existing(v)
            after, out['postflight'] = v.snapshot(a)
            v.parity(old, after)
            if before is not None:
                v.parity(before, after)
            out['preserved'] = True
        except Exception as exc:
            out['errors'].append({'phase': 'postflight', **safe_error(exc)})
        probe_result = out.get('engine', {}).get('probe') or {}
        out['status'] = 'INITIAL_BOUNDARY_REACHED_REVIEW_REQUIRED' if not out['errors'] and probe_result.get('boundary_reached') and out.get('engine', {}).get('command_returncode') == 0 else 'INITIAL_FAILURE_REVIEW_REQUIRED'
        v.save(result, out)
        print('RESULT='+str(result))
        print('SHA256='+digest(result))
        print(json.dumps(out, indent=2))
    return 0 if out['status'] == 'INITIAL_BOUNDARY_REACHED_REVIEW_REQUIRED' else 2


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--child', 'engine', str(ROOT)]:
            sys.exit(child_main())
        sys.exit(main())
    except Exception as exc:
        print('W03_INIT_BLOCKED:'+json.dumps(safe_error(exc), sort_keys=True), file=sys.stderr)
        sys.exit(2)
