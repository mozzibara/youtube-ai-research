#!/usr/bin/env bash
set -euo pipefail
umask 077
export LC_ALL=C GIT_OPTIONAL_LOCKS=0 GIT_TERMINAL_PROMPT=0
WORK=/tmp/ytr-w07-recovery-v2.weEn9nvX
D="$WORK/ytr-w07-readonly-diagnostic-v1.py"
V="$WORK/ytr-w07-web-deployment-v1.py"
R="$WORK/ytr-w07-web-deployment-v2.py"
BASE=/tmp/ytr-w07-20261229T024336Z.json
FAIL=/tmp/ytr-w07-deploy-20261229T034901Z.json
ANALYSIS=/tmp/ytr-w07-failure-analysis-20261229T040909Z.json
LAST=/tmp/ytr-w07-recovery-v2-20261229T042043Z.json
DRIFT=/tmp/ytr-w08-a-db-drift-20261229T052801Z.json
BLOCK=/tmp/ytr-w08-a-20261229T052449Z.json
RESULT="/tmp/ytr-w08-a-v2-$(date -u +%Y%m%dT%H%M%SZ).json"
echo '=== 01. PINNED LOCAL EVIDENCE ==='
printf '%s  %s\n' \
  101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04 "$D" \
  56e19f7973f9a7dbef75f9ddb04cd14a3219bfc67220c41a9d79c8848bb2649e "$V" \
  27efc1d1085eb918b0f185d89d1896eb950daf0795155c049599083ba997d455 "$R" \
  9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a "$BASE" \
  576190d1b2f5171c4bd081a8aceeffe033e5ec3beda326e6b803c5e814eb4436 "$FAIL" \
  2e46d7674e5fc3354d886df232373837efb205b7208e0fe5a0d52da6bf689366 "$ANALYSIS" \
  5357921903c4813f286ede7a4a7a535b9c514246148343d8b9b228d6270973df "$LAST" \
  883d98c3dbfc11f772ec5ac52d1ae33a735bb0b4cbbf8f3e0ab6fd67814a0ada "$BLOCK" \
  c6c5c9e82364f834edff788e15dc67bf4fa4544292056f24699e1a833a534e0e "$DRIFT" | sha256sum -c -
echo '=== 02. W08-A READ-ONLY PRECHECK ==='
RC=0
python3 -I -B - "$D" "$V" "$R" "$BASE" "$FAIL" "$ANALYSIS" "$LAST" "$BLOCK" "$DRIFT" "$RESULT" <<'PY' || RC=$?
import ast, copy, datetime, hashlib, importlib.util, json, os, pathlib, re, shutil, sys, tomllib
P = pathlib.Path

def require(ok, code):
    if not ok: raise RuntimeError(code)

def private(p):
    require(p.resolve()==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o077, 'PRIVATE_EVIDENCE_UNSAFE')
    return p

def load(name, p):
    private(p)
    ast.parse(p.read_bytes(), filename=p.name)
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def prior_ok(last, V):
    require(last['status']=='W07_WEB_DEPLOYED_SERVER_CHECKS_PASS_BROWSER_PENDING' and last['mode']=='deploy' and last['owned_dropin_present'] is True and last['provider_calls']==last['worker_restart_commands']==0, 'W07_RESULT_NOT_ACCEPTED')
    require((last['web_pin'],last['web_tree'])==(V.PIN,V.TREE) and last['baseline_sha256']==V.BASELINE_SHA and len(last['http_checks'])==11, 'W07_RESULT_BINDING')
    require(len(last['v2_unit_checks'])==3 and all(len(x)==4 and all(v['reconstructed_original_hash_match'] is True for v in x.values()) for x in last['v2_unit_checks']), 'W07_UNIT_EVIDENCE')

def marker_check(V, original):
    expect=(json.dumps({'web_pin':V.PIN,'web_tree':V.TREE,'approved_scope':'W07_WEB_ONLY'})+'\n').encode()
    require(private(original).read_bytes()==expect, 'V1_MARKER_CHANGED')
    require(private(V.ATTEMPT).read_bytes()==expect and V.sha(V.ATTEMPT)=='f134a0eff07c8f192925322ca570451249356c793087abee49f349f45b8afb9d', 'V2_MARKER_CHANGED')

def candidate_check(D,V):
    git=D.git_info(V.RELEASE)
    require((git['commit'],git['tree'],git['clean'])==(V.PIN,V.TREE,True),'WEB_PIN_OR_CLEANNESS')
    require(not D.cmd('git','-c','safe.directory='+str(V.RELEASE),'-C',str(V.RELEASE),'status','--porcelain','--untracked-files=all','--ignored'),'WEB_IGNORED_OR_UNTRACKED')
    for root, dirs, files in os.walk(V.RELEASE):
        for n in ['.']+dirs+files:
            p=P(root)/n; st=p.lstat()
            require(not p.is_symlink() and st.st_uid==0 and not st.st_mode&0o022,'WEB_SOURCE_OWNERSHIP')
    require(V.GUARD.resolve()==V.GUARD and V.GUARD.stat().st_uid==0 and not V.GUARD.stat().st_mode&0o022 and V.GUARD.read_bytes()==V.guard_source(),'GUARD_CHANGED')
    require(V.own_drop() and not V.DROP.stat().st_mode&0o022 and V.sha(V.DROP)=='2202b4ef8abc302f3c1416e40caec079d1a8aada9ff49005111443968ca3212b','DROPIN_CHANGED')
    require((V.RELEASE/'requirements-web.txt').read_bytes()==(V.ROOT/'app/requirements-web.txt').read_bytes(),'WEB_REQUIREMENTS_CHANGED')
    return {k:git[k] for k in ('commit','tree','clean')}

def web_identity(V, units, old):
    V.web_check(units,True); w=units[V.WEB]
    for k in ('MainPID','InvocationID','NRestarts','unit_files','process_exe_sha256','execstart_digest'):
        require(w[k]==old[k],'WEB_IDENTITY_CHANGED')
    require({k:sorted(v) for k,v in w['unit_dependencies'].items()}=={k:sorted(v) for k,v in old['unit_dependencies'].items()},'WEB_DEPENDENCIES_CHANGED')
    return {k:w[k] for k in ('MainPID','InvocationID','NRestarts','unit_files','cgroup')}

def bind_db_drift(D, V, base, last, block, drift):
    old=D.obj(base)['db_before']; b=D.obj(block); r=D.obj(drift)
    require(b['status']=='W08_A_BLOCKED_REVIEW_REQUIRED' and b['error']=='PROTECTED_SNAPSHOT_CHANGED' and b['asset_parity']=={k:k!='db' for k in V.BASE},'BLOCK_EVIDENCE_CHANGED')
    require(last['after']['db']==old and last['after']['hashes']==V.BASE,'ORIGINAL_BASELINE_CHANGED')
    expected=copy.deepcopy(old)
    expected['table_counts']['usage_snapshots']=8
    expected['table_row_sha256']['usage_snapshots']='454505461fb28c6e4ef26f32569ca9edd171efdf5e4cf8e6f5bc2fe6f2111d14'
    require(old['table_counts']['usage_snapshots']==7 and r['database']==expected and r['changed_tables']==['usage_snapshots'] and not r['database_metadata_changes'],'DB_DELTA_NOT_EXACT')
    require(r['usage_only_append'] is True and r['historical_usage_prefix_identical'] is True and r['database_snapshot_stable'] is True and r['acceptance_slot_unconsumed_observed'] is True and r['new_usage_records_truncated'] is False,'DB_APPEND_NOT_VERIFIED')
    require(r['new_usage_records']==[{'id':8,'phase':'MANUAL_REFRESH','captured_at':'2026-12-29T04:28:01.013222+00:00','job_linked':False,'normalized_json_sha256':'cfe0f2e76f55c43cbc7401770141db18f76ffc8864561e4eaff3c53b0dc7f4da'}] and r['ledger']==last['after']['ledger'] and not r['process_counts'],'APPEND_OR_LEDGER_CHANGED')
    require(D.jd(expected)=='5e20d6fa6400ad60bfa449f1bcf3f7058f9f314af882b21c59f4706810fa9d7c','NEW_DB_HASH_CHANGED')
    # In-memory comparator only; original W07 baseline remains untouched.
    original_hashes=dict(V.BASE)
    V.BASE=dict(original_hashes,db=D.jd(expected))
    return original_hashes, expected

out={'schema':'ytr_w08_a_readonly_v2','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'READ_ONLY_LOCAL_PREFLIGHT','provider_calls':0,'service_changes':0,'video_submissions':0,'agy_attempts':0,'owner_account_model_credits_exclusive':'PENDING_OWNER_CONFIRMATION','quota_freshness':'NOT_QUERIED','release':'HOLD','submission_authorized_by_this_report':False}
rc=2; video=None; stage='initialize'
try:
    require(os.geteuid()==0,'ROOT_REQUIRED')
    dp,vp,rp,base,fail,analysis,lastpath,block,drift,target=map(P,sys.argv[1:])
    for p in (base,fail,analysis,lastpath,block,drift): private(p)
    D=load('diag',dp); V=load('v1',vp); R=load('v2',rp); V.D=D; V.OUT={}
    last=D.obj(lastpath); prior_ok(last,V)
    original=V.ATTEMPT
    R.configure(V,fail,analysis); V.bind_baseline(base)
    stage='markers_and_candidate'
    marker_check(V,original); old=last['after']['units'][V.WEB]
    out['web_git']=candidate_check(D,V)
    stage='bind_exact_db_append'
    original_hashes,expected_db=bind_db_drift(D,V,base,last,block,drift)
    out['database_baseline_transition']={'w07_db_sha256':original_hashes['db'],'w08_expected_db_sha256':V.BASE['db'],'manual_refresh_record_id':8,'manual_refresh_budget_remaining':0,'owner_refresh_provenance':'PENDING_OWNER_CONFIRMATION'}
    stage='baseline_snapshot'
    snap,row=V.snapshot()  # ONLY read-only V2 comparator; never execute/main/prepare/switch/rollback.
    require(snap['hashes']==V.BASE and snap['db']==expected_db,'W08_EXACT_ASSET_PARITY_CHANGED')
    out['original_w07_asset_parity']={k:v==original_hashes[k] for k,v in snap['hashes'].items()}
    out['asset_parity']=V.OUT['v2_last_asset_parity']; out['unit_checks']=V.OUT['v2_unit_checks']; out['database']=snap['db']; out['ledger']=snap['ledger']; out['historical_exports']=snap['exports']
    out['web']=web_identity(V,snap['units'],old)
    stage='activation_and_resources'
    act=D.obj(D.REPORT/'activation.json'); cfg=tomllib.loads(D.plain(D.ETC/'web.toml').read_text()); bind=D.evidence()['bindings']
    require(all(bind[k] is True for k in ('preflight_pin_tree_match','preflight_low_memory_attested','historical_preflight_hash_match','activation_pin_match','activation_slot_matches_config','activation_max_one','activation_separate_approval','activation_worker_invocation_match')) and bind['operation_exists'] is False,'ACTIVATION_CHANGED')
    require(cfg['live_enabled'] is True and cfg['gate0_accepted'] is True and cfg['paid_credits_off_verified'] is True and cfg['exclusive_account_verified'] is True and (cfg['max_duration_s'],cfg['max_attempts'],cfg['queue_limit'],cfg['runtime_profile'],cfg['media_retention'])==(300,1,1,'low_memory_v1','export_only'),'RUNTIME_CONFIG_CHANGED')
    video=act['video_id']; require(D.VID.fullmatch(video) and video==cfg['acceptance_video_id'],'SLOT_VIDEO_CHANGED')
    require(snap['db']['program_attempts']==snap['db']['frames']==0 and snap['db']['table_counts']['approvals']==0 and not any(snap['ledger']['slot_counts'].values()),'SLOT_ALREADY_USED')
    resources=D.resources(); mem=resources['mem']; disks={k:shutil.disk_usage(p).free for k,p in [('local',D.DATA/'local'),('source',D.DATA/'source'),('archives',D.DATA/'archives')]}
    require(resources['floor_pass'] and resources['swappiness']==20 and sys.version_info[:2]==(3,12) and mem['MemAvailable']>=256*1024**2 and mem['SwapFree']>=1024**3 and min(disks.values())>=20*1024**3,'W08_HEADROOM_BLOCKED')
    out['activation_bindings']=bind; out['resources']=resources; out['disk_free_by_role']=disks; out['quota_group_configured']=bool(cfg['quota_group'])
    require(out['quota_group_configured'],'QUOTA_GROUP_MISSING')
    stage='final_read_only_recheck'
    require(D.db_snapshot()==snap['db'] and D.ledgers()==snap['ledger'] and not D.process_counts(),'CONCURRENT_JOB_OR_LEDGER_CHANGE')
    require(D.jd(D.evidence())==V.BASE['operational_evidence'] and D.jd(D.files())==V.BASE['protected_files'],'PROTECTED_EVIDENCE_CHANGED')
    units=D.units(); web_identity(V,units,old)
    for name in V.IDENTITY:
        require(all(units[name].get(k)==snap['units'][name].get(k) for k in ('MainPID','InvocationID','NRestarts','ActiveState','unit_files','effective_properties_digest')),'CONCURRENT_UNIT_CHANGE')
    marker_check(V,original)
    out['slot']='UNCONSUMED_OBSERVED'; out['status']='W08_A_LOCAL_PREFLIGHT_PASS_OWNER_GATE_PENDING'; rc=0
except Exception as e:
    out['status']='W08_A_BLOCKED_REVIEW_REQUIRED'; out['failed_stage']=stage
    out['error']=str(e) if isinstance(e,(RuntimeError,ValueError)) and re.fullmatch(r'[A-Z0-9_]+',str(e)) else type(e).__name__
    if 'V' in locals(): out['unit_checks']=V.OUT.get('v2_unit_checks',[]); out['asset_parity']=V.OUT.get('v2_last_asset_parity',{})
target=P(sys.argv[-1]); require(target.parent==P('/tmp') and re.fullmatch(r'ytr-w08-a-v2-\d{8}T\d{6}Z\.json',target.name),'OUTPUT_PATH')
raw=(json.dumps(out,indent=2,ensure_ascii=True)+'\n').encode()
with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f: f.write(raw)
print(out['status'])
if rc==0:
    # Only the owner needs this URL; it is not included in the result JSON.
    try:
        with open('/dev/tty','w') as tty: tty.write('OWNER LOCAL ONLY — approved URL: https://www.youtube.com/watch?v='+video+'\nDo not include the URL in the returned report.\n')
    except OSError: print('OWNER_LOCAL_URL_NOT_DISPLAYED')
sys.exit(rc)
PY
echo '=== 03. RESULT ==='
echo "EXIT_CODE=$RC"
echo "RESULT=$RESULT"
test -f "$RESULT"
sha256sum "$RESULT"
echo '=== BEGIN RESULT JSON ==='
cat "$RESULT"
echo '=== END RESULT JSON ==='
exit "$RC"
