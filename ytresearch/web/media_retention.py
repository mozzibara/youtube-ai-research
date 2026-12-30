"""Opt-in retirement of service-owned MP4 (download, upload, clips), after sealed delivery.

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
CHUNKS={"low_memory_v1":1,"low_memory_v2":6}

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
    profile=job.get("runtime_profile")
    need(profile in CHUNKS,"RETENTION_SOURCE_SCOPE")
    if source["kind"]=="LOCAL_MP4" and profile=="low_memory_v2":
        # The upload itself is the evidence: its name is its own digest.
        acq=receipt_raw=None
        asset=source["visual"]
        src="uploads/"+asset["sha256"]+".mp4"
        need(source["video_id"] is None and source["speech"] in (asset,None)
             and asset["path"]==src,"RETENTION_SOURCE_PATH")
    else:
        acq,asset,src,receipt_raw=acquired(cfg,source)
    chunk_raw=b.read_bytes(b.safe_path(cfg.root,base/"chunks.json"))
    chunks=b.parse_json(chunk_raw)
    need(1<=len(chunks)==len(job["windows"])<=CHUNKS[profile],"RETENTION_CHUNK_SCOPE")
    entries=[{"root":"source","path":src,"sha256":asset["sha256"],"size_bytes":asset["size_bytes"]}]
    for i,(c,window) in enumerate(zip(chunks,job["windows"],strict=True),1):
        expected=(base/("media/%04d.mp4"%i)).as_posix()
        need(c["index"]==i and c["media"]==expected and
             all(c[n]==window[n] for n in ("index","start_ms","end_ms")),
             "RETENTION_CHUNK_PATH")
        entries.append({"root":"local","path":expected,"sha256":c["media_sha256"],
                        "size_bytes":c["media_size_bytes"]})
    return base,job,chunks,acq,{"schema":"ytr_media_ownership_v1","job_id":key,
           "acquisition_key":acq,"receipt_sha256":b.digest(receipt_raw) if receipt_raw else None,
           "chunks_sha256":b.digest(chunk_raw),"files":entries}

def acquired(cfg,source):
    """The exact completed download that this job was prepared from."""
    acq=source["acquisition_key"]
    need(source["kind"]=="ACQUIRED_YOUTUBE" and HEX.fullmatch(acq),"RETENTION_SOURCE_SCOPE")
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
    return acq,asset,src,receipt_raw

def validate_file(cfg,entry):
    root=cfg.source if entry["root"]=="source" else cfg.root
    p=b.safe_path(root,entry["path"])
    st=p.stat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.geteuid()
         and st.st_size==entry["size_bytes"] and b.sha(p)==entry["sha256"],
         "RETENTION_FILE_CHANGED_OR_SHARED")
    return p,st

def exclusive(cfg,key,acq,files):
    owned_path=files[0]["path"]
    clips={f["path"] for f in files[1:]}
    need(not b.safe_path(cfg.root,"av").exists(),"RETENTION_OTHER_ENGINE_ROOT")
    for other in keys(cfg.root,"av-manual")-{key}:
        raw=b.read_bytes(b.safe_path(cfg.root,Path("av-manual")/other/"job.json"))
        need(b.digest(raw)==other,"RETENTION_OTHER_JOB_CHANGED")
        src=b.parse_json(raw)["source"]
        need((acq is None or src.get("acquisition_key")!=acq) and all(
            not isinstance(src.get(n),dict) or src[n].get("path")!=owned_path
            for n in ("visual","speech")),"RETENTION_SHARED_SOURCE")
        chunks_path=b.safe_path(cfg.root,Path("av-manual")/other/"chunks.json")
        if chunks_path.exists():
            for c in b.parse_json(b.read_bytes(chunks_path)):
                need(c.get("media") not in clips,"RETENTION_SHARED_CHUNK")

def register(cfg,plan,old_jobs,old_acquisitions):
    base,own=owned(cfg,plan)
    need(plan["job_id"] not in old_jobs and own["acquisition_key"] is not None
         and own["acquisition_key"] not in old_acquisitions,"RETENTION_NOT_NEW_OWNED_JOB")
    need(not b.safe_path(cfg.root,base/"retention-ownership.json").exists(),"RETENTION_OWNERSHIP_EXISTS")
    b.write_once(cfg.root,base/"retention-ownership.json",b.json_bytes(own))

def register_local(cfg,plan):
    """An interrupted local preparation may repeat; its record must not differ."""
    base,own=owned(cfg,plan)
    need(own["acquisition_key"] is None,"RETENTION_SOURCE_SCOPE")
    b.write_once(cfg.root,base/"retention-ownership.json",b.json_bytes(own))

def owned(cfg,plan):
    key=plan["job_id"]
    base,job,chunks,acq,own=identity(cfg,key)
    need(plan["indices"]==[c["index"] for c in chunks] and plan["video_id"]==job["source"]["video_id"]
         and plan["source_sha256"]==job["source"]["visual"]["sha256"]
         and plan["pin"]==cfg.execution_pin and plan["tree"]==cfg.execution_tree,
         "RETENTION_NOT_NEW_OWNED_JOB")
    need(len(plan["chunks"])==len(chunks) and all(binding[n]==c[n]
         for binding,c in zip(plan["chunks"],chunks) for n in (
         "index","start_ms","end_ms","media_sha256",
         "media_size_bytes","prompt_sha256","acp_request_upper_bytes")),
         "RETENTION_PLAN_BINDING")
    own["plan_sha256"]=b.digest(b.json_bytes(plan))
    exclusive(cfg,key,acq,own["files"])
    for entry in own["files"]:
        validate_file(cfg,entry)
    return base,own

def retire(cfg,store,web_key,key,directory,result):
    need(cfg.low_memory and cfg.media_retention=="export_only","RETENTION_DISABLED")
    row=store.get(web_key)
    indices=(row["plan"] or {}).get("indices") or [None]
    need(row["state"]=="REVIEW_REQUIRED" and row["result"]==result
         and row["ytr_job_id"]==key and row["attempts"]==row["frames"]==len(indices)
         and row["error"] is None and row["plan_sha256"]==b.digest(b.json_bytes(row["plan"])),
         "RETENTION_RESULT_NOT_COMMITTED")
    # The owner's approvals must still bind the exact consumed plan.
    with store.reading() as conn:
        approvals=conn.execute("SELECT plan_sha256,indices,attempt_limit FROM approvals WHERE job_id=?",
                               (web_key,)).fetchall()
    approved=[b.parse_json(a["indices"].encode("utf-8")) for a in approvals]
    need(approved and all(a["plan_sha256"]==row["plan_sha256"] and a["attempt_limit"]==len(x)
                          for a,x in zip(approvals,approved))
         and set().union(*approved)==set(indices),"RETENTION_APPROVAL_CHANGED")
    base,job,chunks,acq,expected=identity(cfg,key)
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
    need([x["index"] for x in q["chunks"]]==[c["index"] for c in chunks]==indices
         and all(x["state"] in ("PARTIAL","COMPLETE") and not x.get("error")
                 and not x.get("format_recovery") for x in q["chunks"])
         and not any(x.get("note")=="LOCAL_FRAME_UNAVAILABLE" for x in q["limitations"]),
         "RETENTION_EXPORT_REVIEW")
    for c,exported in zip(chunks,q["chunks"],strict=True):
        cap=read(cfg.root,base/("acp/%04d/capture.json"%c["index"]))
        need(cap["status"]=="CAPTURED" and cap["owned_child_stopped"] is True
             and cap["prompt_frame_written"] is True and cap.get("format_recovery") is None
             and cap["response_state"]==exported["state"]
             and cap["response_sha256"]==exported["response_sha256"]
             and b.sha(b.safe_path(cfg.root,c["response"]))==cap["response_sha256"],
             "RETENTION_CAPTURE_UNCERTAIN")
    zip_path=b.safe_path(cfg.archives,export["export_id"]+".zip")
    need(zip_path.stat().st_size==export["size_bytes"] and b.sha(zip_path)==export["zip_sha256"],
         "RETENTION_ZIP_CHANGED")
    archive.verify_zip(zip_path,manifest,digest)
    exclusive(cfg,key,acq,own["files"])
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
