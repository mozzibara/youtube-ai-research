"""Private local-only checkpoints. No provider, download or approval replay."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import re

from . import research_batch as b, av_source as s, av_visual as v
from . import av_bundle as f, av_extract as e
from . import av_specialist as sp

LIMIT=64*1024**2


def read(root,rel):
    return b.parse_json(b.read_bytes(b.safe_path(root,rel),limit=LIMIT))


def seal(root,rel,obj):
    raw=b.json_bytes(obj)
    s.need(len(raw)<=LIMIT,"AV_CHECKPOINT_SIZE")
    b.write_once(root,rel,raw)


def exists(root,rel):
    return b.safe_path(root,rel).exists()


@contextmanager
def owner(root,base):
    """Cooperative OS file lock, released on process death; never unlink."""
    path=b.safe_path(root,base/"local.lock")
    with path.open("a+b") as handle:
        handle.seek(0,os.SEEK_END)
        if handle.tell()==0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            raise b.BatchError("AV_LOCAL_JOB_BUSY") from None
        try:
            yield
        finally:
            handle.seek(0)
            if os.name=="nt":
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(handle.fileno(),fcntl.LOCK_UN)


class Journal:
    def __init__(self,root,base,key):
        self.root,self.base,self.key=root,base,key

    def check_pause(self):
        if exists(self.root,self.base/"pause"):
            raise b.BatchError("AV_LOCAL_PAUSED")

    def bucket(self,bucket,frames):
        # Decoder restarts at source origin after interruption, deliberately
        # avoiding unverified seek/keyframe equivalence. Existing immutable
        # PNGs and bucket records must match on deterministic replay.
        rec={"job_id":self.key,"bucket":dict(bucket),"frames":list(frames)}
        seal(self.root,self.base/"cp"/("b%06d.json"%bucket["index"]),rec)
        self.check_pause()

    def ocr_path(self,frame):
        return self.base/"cp"/(frame["id"]+".json")

    def read_ocr(self,frame):
        rel=self.ocr_path(frame)
        if not exists(self.root,rel):
            return None
        obj=read(self.root,rel)
        s.need(obj["job_id"]==self.key and obj["frame_sha256"]==frame["sha256"],
               "AV_OCR_CHECKPOINT_BINDING")
        rec=obj["record"]
        expected="ocr/"+frame["id"]+".tsv"
        s.need(rec["frame_id"]==frame["id"] and rec["raw_path"]==expected,
               "AV_OCR_CHECKPOINT_PATH")
        raw=b.read_bytes(b.safe_path(self.root,self.base/expected),limit=e.MAX_TSV)
        s.need(b.digest(raw)==rec["raw_sha256"] and
               e.candidates(frame,e.parse_tsv(raw,frame["width"],frame["height"]))==rec["items"],
               "AV_OCR_CHECKPOINT_CHANGED")
        return raw

    def seal_ocr(self,frame,record):
        seal(self.root,self.ocr_path(frame),{"job_id":self.key,
             "frame_sha256":frame["sha256"],"record":record})
        self.check_pause()


def load(root,key):
    root=b.safe_root(root)
    s.need(isinstance(key,str) and re.fullmatch(r"[0-9a-f]{64}",key) is not None,
           "AV_JOB_ID")
    base=Path("av-jobs")/key
    raw=b.read_bytes(b.safe_path(root,base/"job.json"),limit=LIMIT)
    obj=b.parse_json(raw)
    s.need(b.digest(raw)==key and ((obj["schema"]=="av_job_v4" and
           obj.get("structure_schema")=="av_structure_candidates_v2") or
           (obj["schema"]=="av_job_v5" and obj.get("structure_schema")=="av_structure_paddle_v1" and
            sp.valid_paddle_identity(obj.get("specialist")) and obj.get("ocr") is False)), "AV_JOB_CHANGED")
    return root,base,obj


def progress(root,key):
    root,base,job=load(root,key)
    def count(prefix):
        folder=b.safe_path(root,base/"cp")
        return sum(1 for path in folder.glob(prefix+"*.json") if path.is_file()) if folder.exists() else 0
    done=exists(root,base/"manifest.json")
    if done:
        verify(root,key)
    return {"job_id":key,"status":"REVIEW_REQUIRED_COMPLETE" if done else
            "PAUSE_REQUESTED" if exists(root,base/"pause") else
            "LOCAL_CHECKPOINTS_PRESENT" if exists(root,base/"started") else "PREPARED",
            "bucket_records_observed":count("b"),"ocr_records_observed":count("f"),
            "scan_checkpoint":exists(root,base/"scan.json"),
            "ocr_checkpoint":exists(root,base/"visual.json"),
            "progress_counts_verified":False,
            "model_requests":0,"live_execution_authorized":False,"release":"HOLD"}


def verify(root,key):
    root,base,job=load(root,key)
    seal_obj=f.verify(root,base)
    s.need(read(root,base/"source.json")==job["source"],"AV_BUNDLE_JOB_BINDING")
    # Rebuild expected deterministic products without writing, checking
    # evidence and sealed manifest via the existing build verifier.
    index=read(root,base/"scan.json")
    visual=read(root,base/"visual.json")
    s.need(read(root,base/"visual-index.json")==index and
           read(root,base/"visual-candidates.json")==visual,"AV_BUNDLE_STAGE_BINDING")
    speech=read(root,base/"speech.json")
    s.need(speech==job["speech"],"AV_SPEECH_CHECKPOINT_BINDING")
    s.need((visual.get("engine_contract")==job["specialist"]) if job["schema"]=="av_job_v5" else visual["schema"]=="av_visual_candidates_v1", "AV_SPECIALIST_JOB_BINDING")
    f.build(root,base,job["source"],index,visual,speech=speech)
    return seal_obj


def prepare(root,source_root,doc,*,ocr=False,language="eng",speech=None,
            sample_ms=1000,max_frames=3000,max_decoded=v.MAX_DECODED,
            max_evidence_bytes=512*1024**2,scan_timeout=3600,paddle_root=None,
            paddle_profile=sp.PADDLE_LEGACY_PROFILE):
    sp.paddle_predict_overrides(paddle_profile)
    s.need(paddle_root is not None or paddle_profile==sp.PADDLE_LEGACY_PROFILE,
           "AV_PADDLE_PROFILE_REQUIRES_ENGINE")
    root=b.safe_root(root)
    s.recheck(source_root,doc)
    s.need(type(ocr) is bool and isinstance(language,str) and
           re.fullmatch(r"[a-z]{3}(?:\+[a-z]{3}){0,3}",language) is not None,
           "AV_OCR_CONTRACT")
    policy=v.policy_for(doc["duration_ms"],sample_ms,max_frames,max_decoded,
                        max_evidence_bytes,scan_timeout)
    obj={"schema":"av_job_v4","source":doc,"ocr":ocr,"language":language,
         "structure_schema":"av_structure_candidates_v2",
         "speech":speech,"policy":policy}
    if paddle_root is not None:
        s.need(not ocr,"AV_SINGLE_VISUAL_ENGINE_REQUIRED")
        sp.check_prepared(paddle_root)
        obj.update(schema="av_job_v5",structure_schema="av_structure_paddle_v1",specialist=sp.runtime_paddle_identity(profile=paddle_profile))
    raw=b.json_bytes(obj)
    key=b.digest(raw)
    base=Path("av-jobs")/key
    s.need(len(str(b.safe_path(root,base/"visual-candidates.json")))+40<250,
           "AV_OUTPUT_ROOT_TOO_LONG")
    seal(root,base/"job.json",obj)
    return key


def extract_selected(root,base,index,j,paddle_root,*,profile=sp.PADDLE_LEGACY_PROFILE):
    from contextlib import ExitStack
    records=[];missing=[];previous=None;raw_total=record_total=0;cached={}
    with ExitStack() as stack:
        worker=None
        for frame in index["frames"]:
            j.check_pause()
            rel="ocr/"+frame["id"]+".json"
            checkpoint=j.ocr_path(frame)
            path=b.safe_path(root,base/rel)
            if exists(root,checkpoint):
                raw=b.read_bytes(path,limit=sp.PADDLE_RAW_LIMIT)
                rec=sp.projection_record(root,base,frame,raw,previous)
                s.need(read(root,checkpoint)=={"job_id":j.key,"frame_sha256":frame["sha256"],"record":rec},"AV_PADDLE_CHECKPOINT_CHANGED")
            else:
                # Do not trust an unsealed prior output, or repair it silently.
                s.need(not path.exists(),"AV_PADDLE_UNSEALED_OUTPUT")
                if frame["sha256"] in cached:
                    raw=b.read_bytes(b.safe_path(root,base/cached[frame["sha256"]]),limit=sp.PADDLE_RAW_LIMIT)
                else:
                    if worker is None:worker=stack.enter_context(sp.PaddleWorker(paddle_root,profile=profile))
                    raw=worker.predict(b.safe_path(root,base/frame["path"]),frame["sha256"])
                rec=sp.projection_record(root,base,frame,raw,previous)
                b.write_once(root,base/rel,raw)
                j.seal_ocr(frame,rec)
            previous=rec["projection"];cached[frame["sha256"]]=rel
            raw_total+=len(raw);record_total+=len(b.json_bytes(rec))
            s.need(raw_total<=64*1024**2 and record_total<=16*1024**2,"AV_PADDLE_TOTAL_LIMIT")
            records.append(rec)
            if not previous["screen_lines"] and not previous["blocks"]:
                missing.append({"frame_id":frame["id"],"reason":"NO_PADDLE_OBSERVATION"})
    return {"schema":"av_visual_candidates_v2","ocr_requested":True,"language":"kor+eng",
            "engine":"PP_STRUCTURE_V3_LOCAL","engine_contract":sp.runtime_paddle_identity(profile=profile),
            "records":records,"missing":missing,"visual_completeness_verified":False}


def execute(root,source_root,key,*,resume=False,paddle_root=None):
    root,base,job=load(root,key)
    doc=job["source"]
    s.recheck(source_root,doc)
    with owner(root,base):
        if exists(root,base/"manifest.json"):
            verify(root,key)
            return progress(root,key)
        selected=job["schema"]=="av_job_v5"
        s.need((paddle_root is not None)==selected,"AV_PADDLE_ROOT_REQUIRED_OR_UNEXPECTED")
        if selected:
            profile=sp.paddle_profile(job["specialist"])
            s.need(job["specialist"] == sp.runtime_paddle_identity(profile=profile), "AV_PADDLE_NETWORK_POLICY_MISMATCH")
            sp.check_prepared(paddle_root)
            sp.offline_gate()
        if exists(root,base/"started"):
            s.need(resume is True,"AV_EXPLICIT_LOCAL_RESUME_REQUIRED")
        else:
            seal(root,base/"started",{"job_id":key,"local_only":True})
        if resume and exists(root,base/"pause"):
            b.safe_path(root,base/"pause").unlink()
        j=Journal(root,base,key)
        j.check_pause()
        policy=job["policy"]
        if exists(root,base/"scan.json"):
            index=read(root,base/"scan.json")
            s.need(index["policy"]==policy,"AV_SCAN_POLICY_CHANGED")
            v.verify(root,base,index,doc)
        else:
            index=v.scan(root,source_root,doc,base,sample_ms=policy["sample_ms"],
                         max_frames=policy["max_frames"],max_decoded=policy["max_decoded"],
                         max_bytes=policy["max_bytes"],timeout_seconds=policy["timeout_seconds"],
                         checkpoint=j.bucket)
            seal(root,base/"scan.json",index)
        j.check_pause()
        if exists(root,base/"visual.json"):
            visual=read(root,base/"visual.json")
        else:
            visual=(extract_selected(root,base,index,j,paddle_root,profile=profile) if selected else
                    e.extract(root,base,index,ocr=job["ocr"],language=job["language"],checkpoint=j))
            seal(root,base/"visual.json",visual)
        s.need(visual.get("engine_contract")==job["specialist"] if selected else visual["schema"]=="av_visual_candidates_v1","AV_SPECIALIST_JOB_BINDING")
        j.check_pause()
        s.recheck(source_root,doc)
        seal(root,base/"speech.json",job["speech"])
        f.build(root,base,doc,index,visual,speech=job["speech"])
        verify(root,key)
        return progress(root,key)


def pause(root,key):
    root,base,_=load(root,key)
    s.need(not exists(root,base/"manifest.json"),"AV_ALREADY_COMPLETE")
    seal(root,base/"pause",{"job_id":key,"action":"PAUSE_AT_LOCAL_CHECKPOINT"})
    return progress(root,key)
