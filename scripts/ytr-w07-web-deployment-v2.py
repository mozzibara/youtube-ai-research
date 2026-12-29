#!/usr/bin/env python3
"""W07 V2 recovery adapter; reuse the SHA-pinned V1 deployment and guard."""
import argparse
import importlib.util
import json
import pathlib
import re
import sys

P = pathlib.Path
V1_SHA = '56e19f7973f9a7dbef75f9ddb04cd14a3219bfc67220c41a9d79c8848bb2649e'
FAIL_SHA = '576190d1b2f5171c4bd081a8aceeffe033e5ec3beda326e6b803c5e814eb4436'
ANALYSIS_SHA = '2e46d7674e5fc3354d886df232373837efb205b7208e0fe5a0d52da6bf689366'
WORKER = 'ytr-web-worker.service'
DEPS = ('Requires','Wants','BindsTo','PartOf','ConsistsOf','BoundBy','RequiredBy','PropagatesStopTo','StopPropagatedFrom','Triggers','TriggeredBy')
PROPS = ('LoadState','ActiveState','SubState','MainPID','InvocationID','NRestarts','WorkingDirectory','ExecStart','FragmentPath','DropInPaths','ControlGroup',*DEPS,'User','Group','Environment','EnvironmentFiles','ReadWritePaths','ProtectSystem','ProtectHome')
EXCLUDE = {'MainPID','InvocationID','NRestarts','ActiveState','SubState'}
EXEC_RE = re.compile(r'\{ path=(.*?) ; argv\[\]=(.*?) ; ignore_errors=(.*?) ; start_time=\[(.*?)\] ; stop_time=\[(.*?)\] ; pid=(\d+) ; code=(.*?) ; status=(.*?) \}')


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


def compare_unit(name, old, cur, raw, jd, python):
    """Reconstruct only proven volatile representations; exact old hash required."""
    for k in ('LoadState','ActiveState','SubState','MainPID','InvocationID','NRestarts','dropin_count','unit_files'):
        require(cur.get(k)==old.get(k), 'UNIT_'+k.upper())
    require(cur['ActiveState']=='active' and cur['NRestarts'] in (0,None) and cur['dropin_count']==0, 'UNIT_INACTIVE_OR_RESTARTED')
    effective = {k:raw.get(k) for k in PROPS if k not in EXCLUDE}
    require(jd(effective)==cur['effective_properties_digest'] and jd(raw.get('ExecStart',''))==cur['execstart_digest'], 'UNIT_OBSERVATION_RACE')
    changes = []
    for k in DEPS:
        now = (raw.get(k) or '').split()
        before = old['unit_dependencies'][k]
        require(sorted(now)==sorted(before), 'UNIT_DEPENDENCY_'+k.upper())
        if now!=before:
            effective[k]=' '.join(before)
            changes.append(k)
    if cur['execstart_digest']!=old['execstart_digest']:
        require(name==WORKER,'UNIT_EXECSTART_CHANGED')
        m=EXEC_RE.fullmatch(raw.get('ExecStart',''))
        require(m is not None,'WORKER_EXECSTART_FORMAT')
        path,args,ignore,start,stop,pid,code,status=m.groups()
        require((path,args,ignore)==(python,python+' -B -m ytresearch.web.worker','no'),'WORKER_EXECSTART_STATIC_CHANGED')
        require((start,stop,pid,code,status)==('n/a','n/a','0','(null)','0/0'),'WORKER_EXECSTART_METADATA_UNEXPECTED')
        ts=raw.get('ExecMainStartTimestamp','')
        require(bool(ts) and ts!='n/a','WORKER_START_TIMESTAMP_MISSING')
        restored='{ path='+path+' ; argv[]='+args+' ; ignore_errors='+ignore+' ; start_time=['+ts+'] ; stop_time=[n/a] ; pid='+str(old['MainPID'])+' ; code=(null) ; status=0/0 }'
        require(jd(restored)==old['execstart_digest'],'WORKER_ORIGINAL_EXECSTART_HASH_MISMATCH')
        effective['ExecStart']=restored
        changes.append('ExecStart_runtime_metadata')
    require(jd(effective)==old['effective_properties_digest'],'UNIT_OTHER_EFFECTIVE_PROPERTY_CHANGED')
    return {'reconstructed_original_hash_match':True,'raw_hash_match':cur['effective_properties_digest']==old['effective_properties_digest'],'normalized_fields':changes}


def configure(V, failed, analysis):
    original_bind=V.bind_baseline
    original_execute=V.execute
    v1_attempt=V.ATTEMPT
    V.ATTEMPT=V.CONTROL/'deployment-attempt-v2.json'
    baseline={}
    def bind(path):
        original_bind(path)
        baseline.update(V.D.obj(path))
    def snapshot():
        D=V.D
        r=D.resources(); require(r['floor_pass'] and r['swappiness']==20,'RESOURCE_FLOOR')
        u=D.units(); require(u['socket']=={'exists':True,'is_socket':True,'mode':'0o660'},'SOCKET_CHANGED')
        record={}; V.OUT.setdefault('v2_unit_checks',[]).append(record)
        for name in V.IDENTITY:
            old=baseline['units_before'][name]; cur=u[name]
            item={'raw_effective_hash':cur.get('effective_properties_digest'),'raw_execstart_hash':cur.get('execstart_digest'),'pid':cur.get('MainPID'),'invocation_id':cur.get('InvocationID')}
            record[name]=item
            try:
                raw=D.cmd('systemctl','show',name,*['--property='+p for p in (*PROPS,'ExecMainStartTimestamp')])
                raw=dict(line.split('=',1) for line in raw.splitlines() if '=' in line)
                item.update(compare_unit(name,old,cur,raw,D.jd,str(V.PYTHON)))
                if name==WORKER:
                    pid=P('/proc')/str(cur['MainPID'])
                    require((pid/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')==[str(V.PYTHON).encode(),b'-B',b'-m',b'ytresearch.web.worker'],'WORKER_RUNNING_ARGV_CHANGED')
                    require((pid/'cwd').resolve()==V.ROOT/'app' and cur.get('process_exe_sha256')==old.get('process_exe_sha256'),'WORKER_RUNNING_IDENTITY_CHANGED')
                ev=dict(s.split() for s in cur['cgroup']['memory.events'].splitlines())
                require(all(ev.get(k)=='0' for k in ('oom','oom_kill','oom_group_kill')),'PROTECTED_OOM')
            except Exception as exc:
                item['error']=V.error_code(exc)
                raise
        require(not D.process_counts(),'PROVIDER_OR_MEDIA_PROCESS_PRESENT')
        db,rows=D.db_snapshot(True)
        v={'app_git':D.git_info(V.ROOT/'app'),'engine_git':D.git_info(V.ROOT/'engine'),'installation':D.install(),'protected_files':D.files(),'operational_evidence':D.evidence(),'db':db,'ledger':D.ledgers(),'exports':D.exports(rows)}
        hashes={k:D.jd(x) for k,x in v.items()}
        V.OUT['v2_last_asset_parity']={k:h==V.BASE[k] for k,h in hashes.items()}
        require(hashes==V.BASE,'PROTECTED_SNAPSHOT_CHANGED')
        require(len(rows)==1 and not db['slot_rows'] and not db['open_jobs'] and not db['hold_jobs'],'SLOT_OR_QUEUE_CHANGED')
        return {'hashes':hashes,'db':db,'ledger':v['ledger'],'exports':v['exports'],'units':u,'resources':r},rows[0]
    def execute(mode,host,auth):
        V.OUT.update(schema='ytr_w07_web_deployment_v2',recovery_from_v1=True,v1_failure_sha256=FAIL_SHA,v1_analysis_sha256=ANALYSIS_SHA)
        D=V.D
        for p,h in ((failed,FAIL_SHA),(analysis,ANALYSIS_SHA)):
            require(p.resolve()==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o077 and V.sha(p)==h,'RECOVERY_EVIDENCE_CHANGED')
        f,a=D.obj(failed),D.obj(analysis)
        require(f['deployment_error']==f['rollback_error']=='PROTECTED_UNIT_CHANGED' and f['rollback_attempted'] is True and f['owned_dropin_present'] is False and len(f['http_checks'])==11,'V1_FAILURE_NOT_BOUND')
        require(all(a['protected_asset_parity'].values()) and all(x['identity_same'] and x['unit_files_same'] and not x['dependency_membership_changes'] for x in a['protected_units'].values()),'V1_PROTECTED_ASSETS_NOT_BOUND')
        require(a['web']['original_runtime_check']=='PASS' and a['web']['dropin_exists'] is False and all(a[k] is True for k in ('candidate_exists','candidate_pin_tree_clean','guard_unchanged','attempt_marker_matches_v1')),'V1_ROLLBACK_NOT_BOUND')
        require(v1_attempt.resolve()==v1_attempt and v1_attempt.is_file() and v1_attempt.stat().st_uid==0 and not v1_attempt.stat().st_mode&0o077 and D.obj(v1_attempt)=={'web_pin':V.PIN,'web_tree':V.TREE,'approved_scope':'W07_WEB_ONLY'},'V1_MARKER_CHANGED')
        require(V.RELEASE.is_dir() and V.GUARD.is_file() and V.GUARD.read_bytes()==V.guard_source(),'V1_CANDIDATE_MISSING_OR_CHANGED')
        if mode=='deploy':
            require(not V.DROP.exists() and not V.DROP.is_symlink(),'ORIGINAL_WEB_NOT_RESTORED')
        else:
            require(V.ATTEMPT.is_file(),'V2_ATTEMPT_REQUIRED')
        return original_execute(mode,host,auth)
    V.bind_baseline=bind
    V.snapshot=snapshot
    V.execute=execute


def main():
    import hashlib
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument('--v1',required=True); p.add_argument('--failed',required=True); p.add_argument('--analysis',required=True)
    a,remaining=p.parse_known_args()
    source=P(a.v1).resolve(); require(hashlib.sha256(source.read_bytes()).hexdigest()==V1_SHA,'V1_SOURCE_HASH_MISMATCH')
    spec=importlib.util.spec_from_file_location('w07_v1_pinned',source)
    V=importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
    configure(V,P(a.failed),P(a.analysis))
    sys.argv=[sys.argv[0],*remaining]
    return V.main()

if __name__=='__main__':
    sys.exit(main())
