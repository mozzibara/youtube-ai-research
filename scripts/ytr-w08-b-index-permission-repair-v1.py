#!/usr/bin/env python3
"""One-shot permission repair only. Reuse the pinned network-isolated prefix probe."""
import datetime, hashlib, importlib.util, json, os, pathlib, pwd, re, stat, sys
P=pathlib.Path
INDEX=P("/srv/ytr/app/.git/worktrees/engine/index")
MARK=P("/tmp/ytr-w08-b-index-permission-repair-v1.attempt.json")
D_PATH=P("/tmp/ytr-w07-recovery-v2.weEn9nvX/ytr-w07-readonly-diagnostic-v1.py")
PREFIX=P("/tmp/ytr-w08-b-local-prefix.YzYaVYTj/ytr-w08-b-local-prefix-v1.py")
A=P("/tmp/ytr-w08-a-v2-20261229T054122Z.json")
BASE=P("/tmp/ytr-w07-20261229T024336Z.json")
W07=P("/tmp/ytr-w07-recovery-v2-20261229T042043Z.json")
F=P("/tmp/ytr-w08-b-local-prefix-20261229T064229Z.json")
ERR=P("/tmp/ytr-w08-git-permission.0frz72Q6/git.stderr")
WEB=P("/srv/ytr/web-releases/ci479-2f047e502943")
CONTROL=P("/srv/ytr/web-releases/w07-v1-control")
def need(ok,code):
    if not ok: raise RuntimeError(code)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def fixed(p,h):
    need(p.resolve()==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o077 and digest(p)==h,"PINNED_INPUT")
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def record(p,obj):
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"w") as f:
        f.write(json.dumps(obj,indent=2,ensure_ascii=True)+"\n")
        f.flush();os.fsync(f.fileno())
def error(exc):
    s=str(exc)
    return {"type":type(exc).__name__,"code":s if re.fullmatch(r"[A-Z][A-Z0-9_]{2,100}",s) else None,"errno":getattr(exc,"errno",None)}
def file_state(fd):
    s=os.fstat(fd); h=hashlib.sha256()
    os.lseek(fd,0,os.SEEK_SET)
    while True:
        b=os.read(fd,1048576)
        if not b: break
        h.update(b)
    end=os.fstat(fd)
    need((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns,end.st_ctime_ns),"INDEX_CHANGED_DURING_READ")
    return {"dev":s.st_dev,"ino":s.st_ino,"size":s.st_size,"mtime_ns":s.st_mtime_ns,"sha256":h.hexdigest(),"uid":s.st_uid,"gid":s.st_gid,"mode":format(stat.S_IMODE(s.st_mode),"04o"),"nlink":s.st_nlink,"regular":stat.S_ISREG(s.st_mode)}
def same_content(a,b):
    return all(a[k]==b[k] for k in ("dev","ino","size","mtime_ns","sha256","nlink","regular"))
def path_bound(fd):
    s=os.fstat(fd); t=INDEX.lstat()
    need(stat.S_ISREG(t.st_mode) and t.st_nlink==1 and (s.st_dev,s.st_ino)==(t.st_dev,t.st_ino),"INDEX_PATH_REPLACED")
def probe(PF):
    r={};PF.main(r)
    need(r["status"]=="COLLECTED_REVIEW_REQUIRED" and r["probe_exit_code"]==0 and r["database_and_ledger_stable"] is True and r["probe"]["metadata_called"] is False,"PREFIX_PROBE_UNAVAILABLE")
    return r["probe"]
def failed_prefix(p):
    return p.get("status")=="LOCAL_PREFIX_BLOCKED" and [s["name"] for s in p["steps"]]==["load","normalize","existing","require_live","low_resource_guard","pin"] and all(s["pass"] is True for s in p["steps"][:-1]) and p["steps"][-1]["pass"] is False and p["error"]["code"]=="ENGINE_COMMAND_FAILED" and [(x["step"],x["returncode"]) for x in p["git_calls"]]==[("head",0),("tree",0),("status",128)] and "PERMISSION" in p["git_calls"][-1]["hints"]
def passed_prefix(p):
    return p.get("status")=="LOCAL_PREFIX_PASS_STOP_BEFORE_METADATA" and [s["name"] for s in p["steps"]]==["load","normalize","existing","require_live","low_resource_guard","pin"] and all(s["pass"] is True for s in p["steps"]) and [(x["step"],x["returncode"]) for x in p["git_calls"]]==[("head",0),("tree",0),("status",0)] and p["git_calls"][-1]["stdout_empty"] is True and p["existing_match"] is False
def main(out):
    need(os.geteuid()==0,"ROOT_REQUIRED")
    need(os.readlink("/proc/self/ns/net")!=os.readlink("/proc/1/ns/net"),"NETWORK_ISOLATION_REQUIRED")
    os.environ["GIT_OPTIONAL_LOCKS"]="0"
    for p,h in (
        (D_PATH,"101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04"),
        (PREFIX,"a9372dab3a6195e02abfd6636b5a8fb4d45a2d392a8962bffa69ef47dadb90a8"),
        (A,"bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3"),
        (BASE,"9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a"),
        (W07,"5357921903c4813f286ede7a4a7a535b9c514246148343d8b9b228d6270973df"),
        (F,"4a43810bb9b1ff53ae046d13810fba99750223a702649f3129bd7993fcb2395a"),
        (ERR,"65551d9de963e54af2e2eb3aec40fcdc1782480ac49625661b6dec07706a9681")): fixed(p,h)
    need(ERR.read_text().strip()=="fatal: /srv/ytr/app/.git/worktrees/engine/index: index file open failed: Permission denied","DENIED_PATH_BINDING")
    D=load("repair_diag",D_PATH);PF=load("repair_prefix",PREFIX)
    a=D.obj(A);base=D.obj(BASE);w07=D.obj(W07);f=D.obj(F)
    need(f["database_and_ledger_stable"] and failed_prefix(f["probe"]) and f["probe"]["metadata_called"] is False,"FAILURE_BINDING")
    expected=dict(a["database"]["table_row_sha256"],jobs="6a881e1d921ebb30e26f2d491ca3162237a94f54cde758ac66f43cfa6046fbb4",job_events="334f89330dabfaefcb22556e3d40f4c6217f66cfbb26785aa6e2b1c73ce99409")
    db_expected=dict(a["database"],table_counts=dict(a["database"]["table_counts"],jobs=2,job_events=7),table_row_sha256=expected,state_counts={"REVIEW_REQUIRED":1,"BLOCKED":1},slot_rows=[{"state":"BLOCKED","attempts":0,"frames":0,"result_present":False,"approval_exists":False}])
    old_units=w07["after"]["units"]
    def snapshot():
        db,rows=D.db_snapshot(True)
        need(db==db_expected,"FAILED_JOB_DB_CHANGED")
        need(D.ledgers()==a["ledger"] and D.exports(rows)==a["historical_exports"] and not D.process_counts(),"LEDGER_EXPORT_PROCESS_CHANGED")
        need(D.files()==base["protected_files"] and D.evidence()==base["operational_evidence"] and D.install()==base["installation"],"PROTECTED_ASSET_CHANGED")
        for name in ("app","engine"):
            need(D.git_info(D.ROOT/name)==base[name+"_git"],"ENGINE_OR_APP_PIN_CHANGED")
        web=D.git_info(WEB)
        need(web["clean"] and (web["commit"],web["tree"])==("2f047e5029431da899947859e02b29b59d04b7c4","a43410d2cedd0306152dc19a130c1616d593c9e1"),"WEB_PIN_CHANGED")
        units=D.units(); ident={}
        for name in ("ytr-web.service","ytr-web-worker.service","ytr-web.socket","ytr-caddy.service","fail2ban.service"):
            u=units[name];old=old_units[name]
            keys=("MainPID","InvocationID","NRestarts","ActiveState","SubState","unit_files","dropin_count","process_exe_sha256")
            need(all(u.get(k)==old.get(k) for k in keys),"SERVICE_IDENTITY_CHANGED")
            need({k:sorted(v) for k,v in u["unit_dependencies"].items()}=={k:sorted(v) for k,v in old["unit_dependencies"].items()},"SERVICE_DEPENDENCIES_CHANGED")
            ident[name]={k:u.get(k) for k in (*keys,"effective_properties_digest","execstart_digest")}
        markers={n:D.meta(CONTROL/n) for n in ("guard.py","deployment-attempt.json","deployment-attempt-v2.json")}
        need(markers["deployment-attempt-v2.json"]["sha256"]=="f134a0eff07c8f192925322ca570451249356c793087abee49f349f45b8afb9d","DEPLOYMENT_MARKER_CHANGED")
        return {"db_sha256":D.jd(db),"ledger":a["ledger"],"units":ident,"socket":units["socket"],"markers":markers,"web":web}
    need(not MARK.exists() and not MARK.is_symlink(),"REPAIR_ATTEMPT_EXISTS")
    need(INDEX.resolve()==INDEX,"INDEX_PATH_UNEXPECTED")
    for p in INDEX.parents:
        s=p.lstat()
        need(stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022,"INDEX_PARENT_UNSAFE")
    need(D.cmd("git","-C","/srv/ytr/engine","rev-parse","--path-format=absolute","--git-path","index")==str(INDEX),"INDEX_BINDING")
    gid=pwd.getpwnam("ytr").pw_gid
    need(gid!=0,"SERVICE_GROUP_INVALID")
    fd=os.open(INDEX,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    changed=False
    try:
        path_bound(fd);original=file_state(fd);out["index_before"]=original
        need(original["regular"] and original["nlink"]==1 and (original["uid"],original["gid"],original["mode"])==(0,0,"0600"),"INDEX_PRECONDITION")
        before=snapshot()
        out["prefix_before"]=probe(PF)
        need(failed_prefix(out["prefix_before"]),"EXPECTED_PERMISSION_FAILURE_NOT_REPRODUCED")
        path_bound(fd);need(file_state(fd)==original,"INDEX_PRECHECK_CHANGED")
        record(MARK,{"scope":"YTR-W08-B-INDEX-PERMISSION-REPAIR-V1","index_before":original,"target_gid":gid,"target_mode":"0640"})
        out["attempt_marker_created"]=True
        changed=True
        os.fchown(fd,0,gid);os.fchmod(fd,0o640)
        path_bound(fd);new=file_state(fd);out["index_after"]=new
        need(same_content(original,new) and (new["uid"],new["gid"],new["mode"])==(0,gid,"0640"),"INDEX_REPAIR_VERIFY")
        out["prefix_after"]=probe(PF)
        need(passed_prefix(out["prefix_after"]),"LOCAL_PREFIX_NOT_REPAIRED")
        after=snapshot()
        need(after==before,"PROTECTED_SNAPSHOT_CHANGED")
        path_bound(fd);need(file_state(fd)==new,"INDEX_POSTCHECK_CHANGED")
        out.update(index_content_identical=True,protected_snapshot_identical=True,db_sha256=after["db_sha256"],worker=after["units"]["ytr-web-worker.service"],blocked_job_preserved=True,program_attempts=0,prompt_frames=0,status="W08_B_INDEX_PERMISSION_REPAIR_PASS_BLOCKED_JOB_PRESERVED")
    except BaseException:
        if changed:
            out["rollback_attempted"]=True
            try:
                path_bound(fd);cur=file_state(fd)
                need(same_content(original,cur) and cur["uid"]==0 and cur["gid"] in (0,gid) and cur["mode"] in ("0600","0640"),"ROLLBACK_CONCURRENT_INDEX_CHANGE")
                os.fchmod(fd,0o600);os.fchown(fd,0,0)
                path_bound(fd);cur=file_state(fd)
                need(same_content(original,cur) and (cur["uid"],cur["gid"],cur["mode"])==(0,0,"0600"),"ROLLBACK_VERIFY")
                out["rollback_index_restored"]=True
            except BaseException as exc:
                out["rollback_error"]=error(exc)
        raise
    finally: os.close(fd)
if __name__=="__main__":
    target=P(sys.argv[1])
    need(target.parent==P("/tmp") and re.fullmatch(r"ytr-w08-b-index-repair-[0-9]{8}T[0-9]{6}Z[.]json",target.name),"OUTPUT_PATH")
    out={"schema":"ytr_w08_b_index_permission_repair_v1","timestamp_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"scope":"INDEX_OWNER_GROUP_MODE_ONLY","provider_calls":0,"metadata_requests":0,"new_downloads":0,"service_changes":0,"database_writes":0,"submission_authorized":False,"preparation_recovery_authorized":False}
    # Reserve the unique evidence file before changing permissions.
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"w") as report:
        try: main(out)
        except BaseException as exc: out.update(status="BLOCKED_REVIEW_REQUIRED",error=error(exc))
        report.write(json.dumps(out,indent=2,ensure_ascii=True)+"\n");report.flush();os.fsync(report.fileno())
    print(out["status"])
    sys.exit(0 if out["status"]=="W08_B_INDEX_PERMISSION_REPAIR_PASS_BLOCKED_JOB_PRESERVED" else 2)
