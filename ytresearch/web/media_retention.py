"""Opt-in retirement of freshly acquired service-owned MP4, after sealed delivery.

The exclusive Web worker is the only writer; concurrent external CLI is forbidden.
No glob deletion, no recursive removal, no restart/replay of a retirement intent.
"""
import os
from pathlib import Path
import re
import stat
from ytresearch import research_batch as b
from . import archive

HEX=re.compile(r"[0-9a-f]{64}\Z")
PROFILE="low_memory_v1"

def need(ok,code):
    if not ok:
        raise ValueError(code)

def read(root,relative):
    return b.parse_json(b.read_bytes(b.safe_path(root,relative)))

def keys(root,relative):
    p=b.safe_path(root,relative)
    if not p.exists():
        return set()
    rows=set()
    for child in p.iterdir():
        need(HEX.fullmatch(child.name) and b.safe_path(root,child.relative_to(root)).is_dir(),
             "RETENTION_UNEXPECTED_PATH")
        rows.add(child.name)
    return rows

def before_prepare(cfg,video):
    need(cfg.low_memory and cfg.media_retention=="export_only","RETENTION_DISABLED")
    need(not b.safe_path(cfg.source,Path("data/videos")/video/"media_cache.json").exists(),
         "RETENTION_HISTORICAL_CACHE")
    # No concurrent offline jobs or independent CLI use in the private runtime.
    need(not b.safe_path(cfg.root,"av").exists(),"RETENTION_OTHER_ENGINE_ROOT")
    return keys(cfg.source,"av-acq"),keys(cfg.root,"av-manual")

def check_new_acquisition(cfg,key,previous):
    need(HEX.fullmatch(key) and key not in previous,"RETENTION_OLD_ACQUISITION")
    base=Path("av-acq")/key
    folder=b.safe_path(cfg.source,base)
    need({p.name for p in folder.iterdir()}=={"plan.json"} and
         b.sha(b.safe_path(cfg.source,base/"plan.json"))==key,
         "RETENTION_ACQUISITION_NOT_FRESH")

def identity(cfg,key):
    need(HEX.fullmatch(key),"RETENTION_JOB_ID")
    base=Path("av-manual")/key
    path=b.safe_path(cfg.root,base/"job.json")
    raw=b.read_bytes(path)
    need(b.digest(raw)==key,"RETENTION_JOB_CHANGED")
    job=b.parse_json(raw)
    source=job["source"]
    acq=source["acquisition_key"]
    need(job.get("runtime_profile")==PROFILE and source["kind"]=="ACQUIRED_YOUTUBE"
         and HEX.fullmatch(acq),"RETENTION_SOURCE_SCOPE")
    ab=Path("av-acq")/acq
    src=(ab/"source.mp4").as_posix()
    asset=source["visual"]
    need(source["speech"]==asset and asset["path"]==src,"RETENTION_SOURCE_PATH")
    receipt_raw=b.read_bytes(b.safe_path(cfg.source,ab/"receipt.json"))
    receipt=b.parse_json(receipt_raw)
    need(receipt["schema"]=="av_acquisition_receipt_v2" and
         receipt["acquisition_key"]==acq and receipt["video_id"]==source["video_id"]
         and receipt["asset"]==asset and receipt["network_download_performed"] is True
         and b.sha(b.safe_path(cfg.source,ab/"plan.json"))==acq
         and not b.safe_path(cfg.source,ab/"recovery").exists(),
         "RETENTION_ACQUISITION_BINDING")
    chunk_raw=b.read_bytes(b.safe_path(cfg.root,base/"chunks.json"))
    chunks=b.parse_json(chunk_raw)
    need(len(chunks)==len(job["windows"])==1,"RETENTION_CHUNK_SCOPE")
    c=chunks[0]
    expected=(base/"media/0001.mp4").as_posix()
    need(c["index"]==1 and c["media"]==expected and
         all(c[n]==job["windows"][0][n] for n in ("index","start_ms","end_ms")),
         "RETENTION_CHUNK_PATH")
    entries=[{"root":"source","path":src,"sha256":asset["sha256"],"size_bytes":asset["size_bytes"]},
             {"root":"local","path":expected,"sha256":c["media_sha256"],"size_bytes":c["media_size_bytes"]}]
    return base,job,c,acq,{"schema":"ytr_media_ownership_v1","job_id":key,
           "acquisition_key":acq,"receipt_sha256":b.digest(receipt_raw),
           "chunks_sha256":b.digest(chunk_raw),"files":entries}

def validate_file(cfg,entry):
    root=cfg.source if entry["root"]=="source" else cfg.root
    p=b.safe_path(root,entry["path"])
    st=p.stat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.geteuid()
         and st.st_size==entry["size_bytes"] and b.sha(p)==entry["sha256"],
         "RETENTION_FILE_CHANGED_OR_SHARED")
    return p,st

def exclusive(cfg,key,acq):
    need(not b.safe_path(cfg.root,"av").exists(),"RETENTION_OTHER_ENGINE_ROOT")
    for other in keys(cfg.root,"av-manual")-{key}:
        raw=b.read_bytes(b.safe_path(cfg.root,Path("av-manual")/other/"job.json"))
        need(b.digest(raw)==other,"RETENTION_OTHER_JOB_CHANGED")
        src=b.parse_json(raw)["source"]
        need(src.get("acquisition_key")!=acq and all(
            not isinstance(src.get(n),dict) or src[n].get("path")!=(Path("av-acq")/acq/"source.mp4").as_posix()
            for n in ("visual","speech")),"RETENTION_SHARED_SOURCE")
        chunks_path=b.safe_path(cfg.root,Path("av-manual")/other/"chunks.json")
        if chunks_path.exists():
            for c in b.parse_json(b.read_bytes(chunks_path)):
                need(c.get("media")!=(Path("av-manual")/key/"media/0001.mp4").as_posix(),
                     "RETENTION_SHARED_CHUNK")

def register(cfg,plan,old_jobs,old_acquisitions):
    key=plan["job_id"]
    base,job,c,acq,own=identity(cfg,key)
    need(key not in old_jobs and acq not in old_acquisitions and
         plan["indices"]==[1] and plan["video_id"]==job["source"]["video_id"]
         and plan["source_sha256"]==job["source"]["visual"]["sha256"]
         and plan["pin"]==cfg.execution_pin and plan["tree"]==cfg.execution_tree,
         "RETENTION_NOT_NEW_OWNED_JOB")
    binding=plan["chunks"][0]
    need(all(binding[n]==c[n] for n in ("index","start_ms","end_ms","media_sha256",
         "media_size_bytes","prompt_sha256","acp_request_upper_bytes")),
         "RETENTION_PLAN_BINDING")
    own["plan_sha256"]=b.digest(b.json_bytes(plan))
    exclusive(cfg,key,acq)
    for entry in own["files"]:
        validate_file(cfg,entry)
    p=b.safe_path(cfg.root,base/"retention-ownership.json")
    need(not p.exists(),"RETENTION_OWNERSHIP_EXISTS")
    b.write_once(cfg.root,base/"retention-ownership.json",b.json_bytes(own))

def retire(cfg,store,web_key,key,directory,result):
    need(cfg.low_memory and cfg.media_retention=="export_only","RETENTION_DISABLED")
    row=store.get(web_key)
    need(row["state"]=="REVIEW_REQUIRED" and row["result"]==result
         and row["ytr_job_id"]==key and row["attempts"]==row["frames"]==1
         and row["error"] is None and row["plan_sha256"]==b.digest(b.json_bytes(row["plan"])),
         "RETENTION_RESULT_NOT_COMMITTED")
    # The original authorization must still bind the exact consumed plan.
    with store.tx() as conn:
        approval=conn.execute("SELECT plan_sha256,indices,attempt_limit FROM approvals WHERE job_id=?",
                              (web_key,)).fetchone()
        need(approval is not None and approval["plan_sha256"]==row["plan_sha256"]
             and b.parse_json(approval["indices"].encode("utf-8"))==[1]
             and approval["attempt_limit"]==1,"RETENTION_APPROVAL_CHANGED")
    base,job,c,acq,expected=identity(cfg,key)
    expected["plan_sha256"]=row["plan_sha256"]
    own=read(cfg.root,base/"retention-ownership.json")
    need(own==expected,"RETENTION_OWNERSHIP_CHANGED")
    need(not b.safe_path(cfg.root,base/"retention-intent.json").exists()
         and not b.safe_path(cfg.root,base/"retention-result.json").exists(),
         "RETENTION_ALREADY_CONSUMED")
    manifest,digest=archive.verify(cfg.root,directory,key)
    export=result["export"]
    need(export["integrity_verified"] is True and digest==export["manifest_sha256"]
         and manifest["export_sha256"][:20]==export["export_id"],"RETENTION_EXPORT_CHANGED")
    q=manifest["quality"]
    need(len(q["chunks"])==1 and q["chunks"][0]["index"]==1 and
         q["chunks"][0]["state"] in ("PARTIAL","COMPLETE") and
         not q["chunks"][0].get("error") and not q["chunks"][0].get("format_recovery")
         and not any(x.get("note")=="LOCAL_FRAME_UNAVAILABLE" for x in q["limitations"]),
         "RETENTION_EXPORT_REVIEW")
    cap=read(cfg.root,base/"acp/0001/capture.json")
    need(cap["status"]=="CAPTURED" and cap["owned_child_stopped"] is True
         and cap["prompt_frame_written"] is True and cap.get("format_recovery") is None
         and cap["response_state"]==q["chunks"][0]["state"]
         and cap["response_sha256"]==q["chunks"][0]["response_sha256"]
         and b.sha(b.safe_path(cfg.root,c["response"]))==cap["response_sha256"],
         "RETENTION_CAPTURE_UNCERTAIN")
    zip_path=b.safe_path(cfg.archives,export["export_id"]+".zip")
    need(zip_path.stat().st_size==export["size_bytes"] and b.sha(zip_path)==export["zip_sha256"],
         "RETENTION_ZIP_CHANGED")
    archive.verify_zip(zip_path,manifest,digest)
    exclusive(cfg,key,acq)
    # Validate *all* files before writing the immutable intent or deleting any.
    files=[validate_file(cfg,entry) for entry in own["files"]]
    intent={"schema":"ytr_media_retirement_intent_v1","ownership_sha256":b.digest(b.json_bytes(own)),
            "export_manifest_sha256":digest,"zip_sha256":export["zip_sha256"],"job_id":key,
            "files":own["files"],"automatic_retry":False}
    b.write_once(cfg.root,base/"retention-intent.json",b.json_bytes(intent))
    removed=[]
    for entry,(p,initial) in zip(own["files"],files,strict=True):
        current,st=validate_file(cfg,entry)
        need(current==p and (st.st_dev,st.st_ino)==(initial.st_dev,initial.st_ino),
             "RETENTION_FILE_REPLACED")
        p.unlink()
        # Linux only: persist the directory entry change before sealing outcome.
        fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        removed.append(entry)
    b.write_once(cfg.root,base/"retention-result.json",b.json_bytes({
        "schema":"ytr_media_retirement_result_v1","intent_sha256":b.digest(b.json_bytes(intent)),
        "removed":removed,"status":"MEDIA_RETIRED_EXPORT_PRESERVED","automatic_retry":False}))
