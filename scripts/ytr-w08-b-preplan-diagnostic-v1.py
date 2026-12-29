#!/usr/bin/env python3
"""Read-only retrospective W08-B diagnosis. No product or network execution."""
import datetime as dt
import hashlib, importlib.util, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, tomllib
P=pathlib.Path
DROOT=P("/tmp/ytr-w07-recovery-v2.weEn9nvX")
DIAG=DROOT/"ytr-w07-readonly-diagnostic-v1.py"
A=P("/tmp/ytr-w08-a-v2-20261229T054122Z.json")
BASE=P("/tmp/ytr-w07-20261229T024336Z.json")
def need(ok,code):
    if not ok: raise RuntimeError(code)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def fixed(p,h):
    need(p.is_file() and p.resolve()==p and p.stat().st_uid==0 and not p.stat().st_mode&0o077 and sha(p)==h,"PINNED_EVIDENCE")
def command(args,timeout=30,env=None,cwd=None):
    return subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env=env,cwd=cwd,check=False)
def hints(raw):
    s=raw.lower()
    groups={"BOT_OR_LOGIN":("not a bot","sign in to confirm","login required"),"METADATA_BLOCKED":("video_metadata_blocked",),"ENGINE_COMMAND_FAILED":("engine_command_failed",),"VIDEO_UNAVAILABLE":("video unavailable","private video"),"FORMAT_OR_JS":("requested format is not available","javascript runtime","challenge solving"),"NETWORK":("http error","timed out","connection reset","temporary failure in name resolution"),"PERMISSION":("permission denied","read-only file system"),"SPACE":("no space left","disk_space_blocked"),"OOM":("out of memory","oom-kill","killed process"),"PIN_OR_PATH":("engine_pin_or_cleanness","agy_path_mismatch"),"RETENTION":("retention_historical_cache","retention_other_engine_root","retention_unexpected_path")}
    return {k:sum(s.count(v) for v in vs) for k,vs in groups.items() if any(v in s for v in vs)}
def journal(unit,start,end):
    args=["journalctl","--no-pager","--quiet","-o","cat","--since","@"+str(start),"--until","@"+str(end),"-n","500"]
    args+=["-k"] if unit=="kernel" else ["-u",unit]
    r=command(args)
    raw=r.stdout.decode("utf-8","replace")
    return {"exit_code":r.returncode,"lines":len(raw.splitlines()),"hints":hints(raw),"raw_output_returned":False,"bounded_last_500":True}
def main(out):
    need(os.geteuid()==0,"ROOT_REQUIRED")
    for p,h in ((DIAG,"101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04"),(A,"bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3"),(BASE,"9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a")): fixed(p,h)
    spec=importlib.util.spec_from_file_location("diag",DIAG)
    D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)
    a=D.obj(A); base=D.obj(BASE)
    need(a["status"]=="W08_A_LOCAL_PREFLIGHT_PASS_OWNER_GATE_PENDING","PREFLIGHT_BINDING")
    db,rows=D.db_snapshot(True)
    expected=dict(a["database"]["table_row_sha256"],jobs="6a881e1d921ebb30e26f2d491ca3162237a94f54cde758ac66f43cfa6046fbb4",job_events="334f89330dabfaefcb22556e3d40f4c6217f66cfbb26785aa6e2b1c73ce99409")
    need(db["table_row_sha256"]==expected and db["table_counts"]==dict(a["database"]["table_counts"],jobs=2,job_events=7),"POST_FAILURE_DB_CHANGED")
    need(db["schema_exact_match"] and db["quick_check_ok"] and db["foreign_key_violations"]==0 and db["program_attempts"]==db["frames"]==0 and db["open_jobs"]==0,"DB_GUARD")
    need(D.ledgers()==a["ledger"] and not D.process_counts(),"LEDGER_OR_PROCESS_CHANGED")
    need(D.jd(D.files())==D.jd(base["protected_files"]) and D.jd(D.evidence())==D.jd(base["operational_evidence"]),"PROTECTED_FILES_CHANGED")
    cfg=tomllib.loads(D.plain(D.ETC/"web.toml").read_text())
    video=D.obj(D.REPORT/"activation.json")["video_id"]
    need(D.VID.fullmatch(video) and video==cfg["acceptance_video_id"],"SLOT_BINDING")
    con=sqlite3.connect(D.plain(D.DATA/"web.sqlite3").as_uri()+"?mode=ro",uri=True)
    con.row_factory=sqlite3.Row
    try:
        con.execute("PRAGMA query_only=ON");con.execute("BEGIN")
        row=con.execute("SELECT * FROM jobs WHERE video_id=?",(video,)).fetchone()
        need(row is not None and row["state"]=="BLOCKED" and row["error"]=="OPERATION_STOPPED_NO_RETRY" and all(row[k] is None for k in ("ytr_job_id","plan","plan_sha256","result")),"SLOT_ROW_CHANGED")
        events=list(con.execute("SELECT stage,event_code,created_at FROM job_events WHERE job_id=? ORDER BY id",(row["id"],)))
        need([(x["stage"],x["event_code"]) for x in events]==[("QUEUED_PREPARE","SUBMITTED"),("PREPARING","CLAIMED"),("BLOCKED","STATE_UPDATED")],"EVENT_SEQUENCE")
        out["events"]=[dict(x) for x in events]
        out["canonical_url_match"]=row["url"]=="https://www.youtube.com/watch?v="+video
        start=int(dt.datetime.fromisoformat(events[1]["created_at"].replace("Z","+00:00")).timestamp())
        end=int(dt.datetime.fromisoformat(events[2]["created_at"].replace("Z","+00:00")).timestamp())
        out["prepare_elapsed_s"]=(dt.datetime.fromisoformat(events[2]["created_at"].replace("Z","+00:00"))-dt.datetime.fromisoformat(events[1]["created_at"].replace("Z","+00:00"))).total_seconds()
    finally: con.close()
    units=D.units(); w=units["ytr-web-worker.service"]
    need(w["MainPID"]==a["unit_checks"][0]["ytr-web-worker.service"]["pid"] and w["InvocationID"]==a["unit_checks"][0]["ytr-web-worker.service"]["invocation_id"] and w["NRestarts"]==0 and w["ActiveState"]=="active","WORKER_CHANGED")
    out["worker"]={k:w[k] for k in ("MainPID","InvocationID","NRestarts","cgroup","environment_matches")}
    out["git"]={k:D.git_info(p) for k,p in (("app",D.ROOT/"app"),("engine",D.ROOT/"engine"))}
    out["resources_now"]=D.resources()
    roots=[D.DATA/"local",D.DATA/"source",D.DATA/"archives"]
    out["disk_free_now"]=[shutil.disk_usage(p).free for p in roots]
    cache=roots[1]/"data/videos"/video/"media_cache.json"
    other=roots[0]/"av"
    out["retention_guards_now"]={"historical_cache_exists":cache.exists() or cache.is_symlink(),"other_engine_root_exists":other.exists() or other.is_symlink(),"acquisition_dirs":D.ledgers()["counts"].get("acquisition_dirs",0),"slot_engine_jobs":D.ledgers()["slot_counts"].get("jobs",0)}
    env={"HOME":"/var/lib/ytr","PATH":"/var/lib/ytr/.local/bin:/var/lib/ytr/.deno/bin:/usr/local/bin:/usr/bin:/bin","LC_ALL":"C","GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0","GIT_CONFIG_COUNT":"2","GIT_CONFIG_KEY_0":"safe.directory","GIT_CONFIG_VALUE_0":"/srv/ytr/app","GIT_CONFIG_KEY_1":"safe.directory","GIT_CONFIG_VALUE_1":"/srv/ytr/engine","PYTHONDONTWRITEBYTECODE":"1"}
    # Service-user access checks only; this is not the systemd sandbox.
    code="""import importlib.util,importlib.metadata,json,os,shutil,sys
v=None
try: v=importlib.metadata.version("yt-dlp")
except importlib.metadata.PackageNotFoundError: pass
print(json.dumps({"yt_dlp_distribution":bool(v),"yt_dlp_module":importlib.util.find_spec("yt_dlp") is not None,"agy_path_matches":bool(shutil.which("agy")) and os.path.realpath(shutil.which("agy"))==os.path.realpath(sys.argv[1]),"ffmpeg_available":bool(shutil.which("ffmpeg")),"deno_available":bool(shutil.which("deno")),"data_access_rw":[os.access(p,os.R_OK|os.W_OK|os.X_OK) for p in sys.argv[2:]]}))"""
    runner=["runuser","-u","ytr","--","/usr/bin/env","-i"]+[k+"="+v for k,v in env.items()]
    r=command(runner+[cfg["python"],"-I","-B","-c",code,cfg["agy"]]+[str(p) for p in roots],cwd=cfg["engine"])
    out["service_user_probe"]={"exit_code":r.returncode,"scope":"CURRENT_DAC_NOT_SYSTEMD_SANDBOX","checks":json.loads(r.stdout) if r.returncode==0 else None}
    for label,flag in (("head","HEAD"),("tree","HEAD^{tree}")):
        r=command(runner+["git","-C",cfg["engine"],"rev-parse",flag])
        out["service_user_probe"][label+"_match"]=r.returncode==0 and r.stdout.decode().strip()==cfg["engine_pin" if label=="head" else "engine_tree"]
    out["journal"]={k:journal(k,start-15,end+15) for k in ("ytr-web-worker.service","kernel")}
    out["original_metadata_output_available"]=False
    out["original_exception_persisted"]=False
    need(D.db_snapshot()==db and D.ledgers()==a["ledger"] and not D.process_counts(),"CONCURRENT_CHANGE")
    out["database_stable"]=True
    out["status"]="COLLECTED_REVIEW_REQUIRED"
if __name__=="__main__":
    target=P(sys.argv[1])
    need(target.parent==P("/tmp") and re.fullmatch(r"ytr-w08-b-preplan-[0-9]{8}T[0-9]{6}Z[.]json",target.name),"OUTPUT_PATH")
    out={"schema":"ytr_w08_b_preplan_diagnostic_v1","scope":"READ_ONLY_LOCAL_RETROSPECTIVE","provider_calls":0,"metadata_requests":0,"new_downloads":0,"service_changes":0,"submission_authorized":False}
    rc=0
    try: main(out)
    except Exception as exc:
        out.update(status="BLOCKED_REVIEW_REQUIRED",error=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r"[A-Z0-9_]+",str(exc)) else type(exc).__name__);rc=2
    with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"w") as f: f.write(json.dumps(out,indent=2,ensure_ascii=True)+"\n")
    print(out["status"]);sys.exit(rc)
