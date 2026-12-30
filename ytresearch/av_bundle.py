"""Deterministic audiovisual integration with explicit missing coverage."""
from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path
import uuid

from . import av_source as s, av_visual as v, av_extract as e
from . import research_batch as b
from . import wp6_workspace as w6, transcript_workflow as w

MAX_JSON = 64 * 1024**2


def archived_speech(root, source_root, doc, pid, key, source_manifest):
    """Use an existing sealed WP6 export only with exact old source identity."""
    s.need(doc["audio_status"] == "EMBEDDED_AUDIO", "AV_SPEECH_ALIGNMENT_UNVERIFIED")
    w6.verify_export(root,pid,key)
    _, _, plan = w.load(root,pid)
    ctx = b.lecture_source_context(source_root,source_manifest)
    s.need(b.digest(b.json_bytes(ctx.validated_assets)) == plan["source_assets_sha256"],
           "AV_SPEECH_SOURCE_MISMATCH")
    s.need(set(ctx.validated_assets) == {"primary_video"} and
           b.sha(ctx.found["primary_video"]) == doc["visual"]["sha256"] and
           plan["duration_ms"] == doc["duration_ms"], "AV_SPEECH_SOURCE_MISMATCH")
    folder = w.base_for(pid)/"wp6-exports"/key
    raw = b.read_bytes(b.safe_path(root,folder/"transcript.json"),limit=MAX_JSON)
    obj = b.parse_json(raw)
    s.need(obj["schema"] == "wp6_transcript_v1" and obj["plan_id"] == pid and
           len(obj["segments"]) == len(plan["chunks"]), "AV_SPEECH_EXPORT_INVALID")
    segments = []
    for row, window in zip(obj["segments"],plan["chunks"],strict=True):
        s.need(all(row[k] == window[k] for k in ("index","start_ms","end_ms")),
               "AV_SPEECH_WINDOW_MISMATCH")
        text = row["original_transcript"]
        s.need(text is None or isinstance(text,str), "AV_SPEECH_TEXT_INVALID")
        segments.append({"start_ms":row["start_ms"],"end_ms":row["end_ms"],
                         "text":text,"state":row["state"],
                         "response_sha256":row["response_sha256"]})
    w6.verify_export(root,pid,key)
    return {"origin":"VERIFIED_ARCHIVED_WP6_EXPORT","bundle_sha256":key,
            "plan_id":pid,"segments":segments}


def speech_track(doc, speech):
    duration = doc["duration_ms"]
    if speech is None:
        state = "NO_AUDIO_STREAM" if doc["audio_status"] == "NO_AUDIO_STREAM" else "NOT_EXTRACTED"
        return [{"start_ms":0,"end_ms":duration,"text":None,"state":state,
                 "response_sha256":None}]
    rows = speech["segments"]
    end = 0
    for row in rows:
        s.need(type(row["start_ms"]) is int and type(row["end_ms"]) is int and
               row["start_ms"] == end and end < row["end_ms"] <= duration,
               "AV_SPEECH_COVERAGE_INVALID")
        end = row["end_ms"]
    s.need(end == duration,"AV_SPEECH_COVERAGE_INVALID")
    return rows


def literal(text):
    return "\n".join("    "+line for line in text.replace("\r\n","\n").replace("\r","\n").split("\n"))


def table_csv(rows):
    out = StringIO(newline="")
    writer = csv.writer(out)
    # Spreadsheet consumers must not execute text extracted from a video.
    def safe(value):
        if value is None:
            return ""
        value = str(value)
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t","\r","\n")) else value
    writer.writerows([safe(cell) for cell in row] for row in rows)
    return out.getvalue().encode("utf-8")


def build(root, base, doc, index, visual, *, speech=None):
    v.verify(root,base,index,doc)
    frames = {f["id"]:f for f in index["frames"]}
    events = []
    seen = set()
    raw_artifacts = {}
    selected=visual["schema"]=="av_visual_candidates_v2"
    if selected:
        from . import av_specialist as sp
        s.need(sp.valid_paddle_identity(visual["engine_contract"]) and
               [r["frame_id"] for r in visual["records"]]==list(frames),"AV_PADDLE_RECORD_COVERAGE")
        previous=None
        for record in visual["records"]:
            fid=record["frame_id"];frame=frames[fid]
            raw_path="ocr/"+fid+".json"
            raw=b.read_bytes(b.safe_path(root,base/raw_path),limit=sp.PADDLE_RAW_LIMIT)
            expected=sp.projection_record(root,base,frame,raw,previous)
            s.need(expected==record,"AV_PADDLE_RECORD_CHANGED")
            previous=record["projection"];seen.add(fid)
            raw_artifacts[raw_path]={"sha256":b.digest(raw),"size_bytes":len(raw)}
            events.extend(sp.selected_events(frame,previous))
    for record in ([] if selected else visual["records"]):
        fid = record["frame_id"]
        s.need(fid in frames and fid not in seen and record["raw_path"] == "ocr/"+fid+".tsv",
               "AV_OCR_EVIDENCE_INVALID")
        seen.add(fid)
        raw = b.read_bytes(b.safe_path(root,base/record["raw_path"]),limit=e.MAX_TSV)
        s.need(b.digest(raw) == record["raw_sha256"],"AV_OCR_EVIDENCE_CHANGED")
        frame = frames[fid]
        expected = e.candidates(frame,e.parse_tsv(raw,frame["width"],frame["height"]))
        s.need(expected == record["items"],"AV_OCR_CANDIDATES_CHANGED")
        raw_artifacts[record["raw_path"]] = {"sha256":b.digest(raw),"size_bytes":len(raw)}
        events.extend(expected)
    missing_ids = [x["frame_id"] for x in visual["missing"]]
    s.need(set(missing_ids) <= set(frames) and set(frames) == seen | set(missing_ids),
           "AV_VISUAL_COVERAGE_INVALID")
    rows = speech_track(doc,speech)
    timeline = []
    for row in rows:
        timeline.append({"type":"SPEECH","time_ms":row["start_ms"],**row})
    for frame in index["frames"]:
        timeline.append({"type":"FRAME","time_ms":frame["time_ms"],
                         "frame_id":frame["id"],"frame_sha256":frame["sha256"]})
    timeline.extend(events)
    timeline.sort(key=lambda x:(x["time_ms"],x["type"],x.get("item_id","")))
    coverage = {"duration_ms":doc["duration_ms"],
                "physical_speech_partition_ms":sum(r["end_ms"]-r["start_ms"] for r in rows),
                "speech_capture_ms":sum(r["end_ms"]-r["start_ms"] for r in rows
                                        if isinstance(r["text"],str) and r["text"].strip()),
                "speech_missing_or_noncomplete_spans":[[r["start_ms"],r["end_ms"]]
                    for r in rows if r["state"] not in w6.COMPLETE and r["state"] != "NO_AUDIO_STREAM"],
                "decoded_frames":index["decoded_frames"],"retained_frames":len(frames),
                "ocr_processed_frames":len(seen),"visual_unrecognized":visual["missing"],
                "timing_gaps_over_policy":index["timing_gaps_over_policy"],
                "sampling_policy":index["policy"],
                "suppressed_change_candidates":index.get("suppressed_change_candidates"),
                "max_retained_gap_ms":index.get("max_retained_gap_ms"),
                "unique_pngs":index.get("unique_pngs"),
                "visual_completeness_verified":False,"source_faithfulness_verified":False,
                "review_required":True,"model_requests":0,"live_execution_authorized":False}
    if selected:
        coverage["visual_engine_contract"]=visual["engine_contract"]
        coverage["specialist_quality_verified"]=False
    report = ["# REVIEW_REQUIRED - audiovisual evidence", "No completeness or accuracy attestation.",
              "Speech and visual observations are separate. Times for visual items are observation points."]
    for event in timeline:
        report.append("## %d ms - %s" % (event["time_ms"],event["type"]))
        if event["type"] == "SPEECH":
            report.append(literal(event["text"] or "["+event["state"]+"]"))
        elif event["type"] == "FRAME":
            report.append("![Original frame]("+frames[event["frame_id"]]["path"]+")")
        else:
            report.append(literal(event["raw_content"]))
            report.append("[Evidence]("+frames[event["frame_id"]]["path"]+")")
    artifacts = {"source.json":b.json_bytes(doc),"visual-index.json":b.json_bytes(index),
                 "visual-candidates.json":b.json_bytes(visual),
                 "timeline.json":b.json_bytes({"schema":"av_timeline_v1","events":timeline}),
                 "quality.json":b.json_bytes(coverage),
                 "report.md":("\n\n".join(report)+"\n").encode("utf-8"),
                 "transcript.txt":("\n\n".join(
                     "[%d-%d] %s"%(r["start_ms"],r["end_ms"],r["text"] or "["+r["state"]+"]")
                     for r in rows)+"\n").encode("utf-8")}
    from .av_structure import structures
    structured = ({"schema":"av_structure_paddle_v1","frames":[{"frame_id":r["frame_id"],"frame_sha256":r["frame_sha256"],"projection":r["projection"]} for r in visual["records"]],"review_required":True} if selected else structures(index,events))
    artifacts["structure.json"] = b.json_bytes(structured)
    for kind in sorted(e.KINDS):
        artifacts[kind.lower()+".json"] = b.json_bytes([x for x in events if x["type"]==kind])
    for i,event in enumerate((x for x in events if x["type"]=="TABLE"),1):
        artifacts["tables/t%06d.csv"%i] = table_csv(event["structured_content"]["rows"])
    if selected:
        # Numeric estimates only, never a certified reconstruction.
        n=0
        for event in (x for x in events if x["type"]=="CHART"):
            for plot in event["structured_content"]["plots"]:
                n+=1
                rows=[["x_label","y_estimate","y_low","y_high","pixel_x","pixel_y","pixel_tolerance","review_required"]]
                for point in plot["series"]:
                    rows.append([point["x_label"],point["y_estimate"],*point["y_interval"],*point["pixel"],point["pixel_tolerance"],True])
                artifacts["charts/c%06d.csv"%n]=table_csv(rows)
    s.need(all(len(raw)<=MAX_JSON for raw in artifacts.values()),"AV_EXPORT_ARTIFACT_LIMIT")
    all_hashes = {name:{"sha256":b.digest(raw),"size_bytes":len(raw)}
                  for name,raw in artifacts.items()}
    all_hashes.update(raw_artifacts)
    for frame in index["frames"]:
        all_hashes[frame["path"]] = {"sha256":frame["sha256"],"size_bytes":frame["size_bytes"]}
    seal = {"schema":"av_bundle_v1","artifacts":all_hashes,"speech":None if speech is None else
            {"plan_id":speech["plan_id"],"bundle_sha256":speech["bundle_sha256"]},
            "review_required":True,"release_ready":False,"model_requests":0}
    if selected:seal["visual_engine_contract"]=visual["engine_contract"]
    # Sealed damage must never be automatically repaired.
    if b.safe_path(root,base/"manifest.json").exists():
        old = verify(root,base)
        s.need(old == seal,"AV_SEALED_BUNDLE_CONFLICT")
        return seal
    for name,raw in artifacts.items():
        b.write_once(root,base/name,raw)
    b.write_once(root,base/"manifest.json",b.json_bytes(seal))
    return verify(root,base)


def verify(root, base):
    doc = b.parse_json(b.read_bytes(b.safe_path(root,base/"manifest.json"),limit=MAX_JSON))
    s.need(doc["schema"]=="av_bundle_v1" and doc["review_required"] is True
           and doc["release_ready"] is False and doc["model_requests"] == 0,
           "AV_BUNDLE_SCHEMA")
    s.need({"report.md","source.json","timeline.json","quality.json","visual-index.json",
            "visual-candidates.json","transcript.txt"} <= set(doc["artifacts"]), "AV_BUNDLE_MISSING")
    for name,info in doc["artifacts"].items():
        path = b.safe_path(root,base/name)
        s.need(path.is_file() and path.stat().st_size==info["size_bytes"]
               and b.sha(path)==info["sha256"],"AV_BUNDLE_ARTIFACT_CHANGED")
    return doc

# V8 manual AV export. Original operator response remains intact; typed
# observations are never masqueraded as OCR, provider proof or Gold.
def local_added_lines(visual,observations):
    """Candidate-only additions within one AGY state; no Gold or new OCR."""
    import unicodedata
    def compact(value):
        return "".join(unicodedata.normalize("NFC",value).split())
    def lines(value):
        return {compact(line):line for line in value.splitlines() if compact(line)}
    out=[];previous=None;position=0;seen=set()
    visual=sorted(visual,key=lambda row:row["start_ms"])
    for row in sorted(observations,key=lambda row:row["time_ms"]):
        time=row["time_ms"]
        while position<len(visual) and time>=visual[position]["end_ms"]:
            position+=1
        if position==len(visual):break
        claim=visual[position]
        if time<claim["start_ms"]:
            previous=None
            continue
        current=lines(row["raw_content"])
        claimed=lines(claim["text"])
        if previous and previous[0]==position:
            prior=previous[1]
            # Only append-only text changes with a matching known baseline;
            # do not substitute uncertain OCR for already extracted content.
            if prior and set(prior)<=set(current) and set(prior)<=set(claimed):
                added=[line for k,line in current.items()
                       if k not in prior and k not in claimed and (position,k) not in seen]
                if added:
                    out.append({"time_ms":time,"frame_id":row["frame_id"],
                                "frame_sha256":row["frame_sha256"],
                                "text":"\n".join(added),"agy_start_ms":claim["start_ms"],
                                "agy_end_ms":claim["end_ms"],"review_required":True})
                    seen.update((position,compact(line)) for line in added)
        previous=(position,current)
    return out


def manual_visual_gaps(events, duration):
    """Unrepresented intervals within a bounded window, not proof of missing content."""
    end=0
    for event in events:
        start=min(event["start_ms"],duration)
        if end<start:
            yield end,start
        end=max(end,min(event["end_ms"],duration))
    if end<duration:
        yield end,duration


def manual_project_event(event,kind,chunk,digest,limitations):
    """Project onto the planned half-open window; raw response remains authoritative."""
    offset=chunk["start_ms"];limit=chunk["end_ms"]
    start=offset+event["start_ms"];end=offset+event["end_ms"]
    if start>=limit:
        limitations.append({"chunk":chunk["index"],"note":"EVENT_OUTSIDE_PLANNED_WINDOW",
                            "type":kind,"observed_start_ms":start,"observed_end_ms":end,
                            "event":event,"response_sha256":digest})
        return None
    row={**event,"type":kind,"time_ms":start,"start_ms":start,"end_ms":min(end,limit),
         "chunk":chunk["index"],"response_sha256":digest}
    if end>limit:
        row.update(observed_start_ms=start,observed_end_ms=end,
                   boundary_adjustment="CLIPPED_TO_PLANNED_END")
    return row


def local_gap_lines(gaps, observations):
    """Review-only OCR samples inside returned-response gaps; never fill an interval."""
    out=[];position=0;seen=set()
    gaps=sorted(gaps,key=lambda row:row["start_ms"])
    for row in sorted(observations,key=lambda row:row["time_ms"]):
        time=row["time_ms"]
        while position<len(gaps) and time>=gaps[position]["end_ms"]:
            position+=1
        if position==len(gaps):break
        gap=gaps[position]
        text=row["raw_content"]
        if time<gap["start_ms"] or not text.strip() or (position,text) in seen:
            continue
        seen.add((position,text))
        out.append({"time_ms":time,"frame_id":row["frame_id"],
                    "frame_sha256":row["frame_sha256"],"text":text,
                    "gap_start_ms":gap["start_ms"],"gap_end_ms":gap["end_ms"],
                    "chunk":gap["chunk"],"basis":"PARTIAL_VISUAL_GAP",
                    "review_required":True})
    return out


def manual_chart_label_pair(event):
    """Preserve one explicit adjacent full-date/currency label pair, not a calibrated point."""
    import re
    from datetime import date
    labels=event["expected"].get("chart_labels",[])
    lines=event["text"].splitlines()
    months=("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")
    pairs=[]
    for left,right in zip(lines,lines[1:]):
        match=re.fullmatch(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) ([0-9]{1,2}), ([0-9]{4})",left)
        if not match or not re.fullmatch(r"\$[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?",right):
            continue
        if labels.count(left)!=1 or labels.count(right)!=1:
            continue
        if lines.count(left)!=1 or lines.count(right)!=1:
            continue
        try:
            iso=date(int(match[3]),months.index(match[1])+1,int(match[2])).isoformat()
        except ValueError:
            continue
        pairs.append({"date_iso":iso,"date_label":left,"value_label":right,
                      "basis":"ADJACENT_TEXT_AND_CHART_LABELS",
                      "independently_verified":False,"review_required":True})
    return pairs[0] if len(pairs)==1 else None


def manual_local_supplement(local_root,local_job,doc):
    """Reuse an explicitly selected completed local OCR job for the same video."""
    from . import av_checkpoint as checkpoint
    local_root,local_base,old=checkpoint.load(local_root,local_job)
    need_source=old["source"]["visual"]["sha256"]==doc["visual"]["sha256"]
    s.need(need_source and old["source"]["duration_ms"]==doc["duration_ms"],
           "AV_MANUAL_SUPPLEMENT_SOURCE_MISMATCH")
    manifest=verify(local_root,local_base)
    def read(name):
        return b.parse_json(b.read_bytes(b.safe_path(local_root,local_base/name),limit=MAX_JSON))
    timeline=read("timeline.json")
    index=read("visual-index.json")
    rows=[row for row in timeline["events"] if row["type"]=="SCREEN_TEXT"]
    return {"root":local_root,"base":local_base,"job_id":local_job,
            "manifest_sha256":b.digest(b.json_bytes(manifest)),
            "observations":rows,"frames":{f["id"]:f for f in index["frames"]}}


def manual_gap_supplement(root,base,local_root,local_job,doc,results,source_root,paddle_root,*,cached_only=False):
    """Explicit bounded OCR of missing visual intervals using an existing sealed scan.

    Reuse selected historical raw observations, not their contextual layout claims.
    Never resume the full scan/OCR job or mark it complete.
    """
    from contextlib import ExitStack
    from . import av_checkpoint as c, av_specialist as sp
    gaps=[]
    for chunk,state,raw,obj,error,recovery in results:
        if state=="PARTIAL" and obj is not None:
            for start,end in manual_visual_gaps(obj["visual_events"],chunk["duration_ms"]):
                gaps.append({"start_ms":chunk["start_ms"]+start,"end_ms":chunk["start_ms"]+end,
                             "chunk":chunk["index"],"response_sha256":b.digest(raw)})
    if not gaps:
        return None,0
    local_root,local_base,old=c.load(local_root,local_job)
    s.need(old["schema"]=="av_job_v5" and old["source"]==doc,
           "AV_GAP_OCR_SOURCE_MISMATCH")
    profile=sp.paddle_profile(old["specialist"])
    if not cached_only:
        s.need(old["specialist"]==sp.runtime_paddle_identity(profile=profile),
               "AV_PADDLE_NETWORK_POLICY_MISMATCH")
    s.recheck(source_root,doc)
    with c.owner(local_root,local_base):
        scan_raw=b.read_bytes(b.safe_path(local_root,local_base/"scan.json"),limit=MAX_JSON)
        index=b.parse_json(scan_raw)
        s.need(index["policy"]==old["policy"],"AV_SCAN_POLICY_CHANGED")
        v.verify(local_root,local_base,index,doc)
        frames=[frame for frame in index["frames"]
                if any(g["start_ms"]<=frame["time_ms"]<g["end_ms"] for g in gaps)]
        # Explicit personal-use bound; no silent truncation or whole-video fallback.
        s.need(len(frames)<=60,"AV_GAP_OCR_FRAME_LIMIT")
        identity={"local_job_id":local_job,"scan_sha256":b.digest(scan_raw),
                  "gaps":gaps,"engine":old["specialist"]}
        cache=base/"gap-ocr"/b.digest(b.json_bytes(identity))[:20]
        observations=[];evidence=[];raw_outputs={};new_predictions=0;total=0;missing=[]
        with ExitStack() as stack:
            worker=None
            for frame in frames:
                fid=frame["id"]
                original=local_base/"cp"/(fid+".json")
                saved=cache/(fid+".json")
                binding={"frame_id":fid,"frame_sha256":frame["sha256"]}
                if c.exists(local_root,original):
                    seal=c.read(local_root,original)
                    rec=seal["record"]
                    raw_path="ocr/"+fid+".json"
                    s.need(seal["job_id"]==local_job and seal["frame_sha256"]==frame["sha256"]
                           and all(rec[k]==value for k,value in binding.items())
                           and rec["raw_path"]==raw_path,"AV_GAP_OCR_CHECKPOINT_BINDING")
                    raw=b.read_bytes(b.safe_path(local_root,local_base/raw_path),limit=sp.PADDLE_RAW_LIMIT)
                    s.need(b.digest(raw)==rec["raw_sha256"],"AV_GAP_OCR_CHECKPOINT_CHANGED")
                    origin="EXISTING_OCR_CHECKPOINT"
                    # Screen lines are frame-local. Do not reuse contextual code/layout
                    # projections across nonconsecutive observations.
                    projected=sp.projection_record(local_root,local_base,frame,raw,None)["projection"]
                    s.need(rec["projection"]["source_frame"]==projected["source_frame"]
                           and rec["projection"]["screen_lines"]==projected["screen_lines"],
                           "AV_GAP_OCR_CHECKPOINT_CHANGED")
                else:
                    origin="SELECTIVE_OCR_CACHE"
                    if c.exists(root,saved):
                        cached=c.read(root,saved)
                        s.need(all(cached[k]==value for k,value in binding.items()),
                               "AV_GAP_OCR_CACHE_BINDING")
                        raw=cached["raw_json"].encode("utf-8")
                        s.need(b.digest(raw)==cached["raw_sha256"],"AV_GAP_OCR_CACHE_CHANGED")
                        projected=sp.projection_record(local_root,local_base,frame,raw,None)["projection"]
                    elif cached_only:
                        missing.append({**binding,"time_ms":frame["time_ms"],
                                        "reason":"NO_SAVED_OCR_OBSERVATION"})
                        continue
                    else:
                        if worker is None:
                            worker=stack.enter_context(sp.PaddleWorker(paddle_root,profile=profile))
                        raw=worker.predict(b.safe_path(local_root,local_base/frame["path"]),frame["sha256"])
                        projected=sp.projection_record(local_root,local_base,frame,raw,None)["projection"]
                        c.seal(root,saved,{**binding,"raw_sha256":b.digest(raw),
                                           "raw_json":raw.decode("utf-8")})
                        new_predictions+=1
                total+=len(raw)
                s.need(total<=MAX_JSON,"AV_GAP_OCR_TOTAL_LIMIT")
                text="\n".join(line["text"] for line in projected["screen_lines"])
                observations.append({**binding,"time_ms":frame["time_ms"],"raw_content":text})
                name="gap-ocr-raw/"+fid+".json"
                raw_outputs[name]=raw
                evidence.append({**binding,"time_ms":frame["time_ms"],"origin":origin,
                                 "raw_sha256":b.digest(raw),"raw_path":name})
        s.recheck(source_root,doc)
    selection={**identity,"frames":evidence,"review_required":True,
               "full_ocr_complete":False,"selected_count":len(frames),
               "existing_checkpoint_count":sum(r["origin"]=="EXISTING_OCR_CHECKPOINT" for r in evidence)}
    if cached_only:
        selection.update(cached_only=True,missing_frames=missing,observed_count=len(evidence),
                         cached_observation_count=len(evidence)-selection["existing_checkpoint_count"],
                         missing_count=len(missing))
    return {"root":local_root,"base":local_base,"job_id":local_job,
            "manifest_sha256":b.digest(b.json_bytes(selection)),
            "observations":observations,"frames":{f["id"]:f for f in frames},
            "gap_evidence":selection,"raw_outputs":raw_outputs},new_predictions


class _SequentialArtifacts:
    """Ordinary export sink: immutable bytes on disk, only metadata retained."""
    def __init__(self,root,target):
        self.root,self.target=root,target
        self.entries={}

    def __setitem__(self,name,raw):
        s.need(name not in self.entries,"AV_LOW_MEMORY_DUPLICATE_ARTIFACT")
        try:
            b.write_once(self.root,self.target/name,raw)
        except OSError as exc:
            raise b.BatchError("AV_LOW_MEMORY_ARTIFACT_WRITE_FAILED") from exc
        self.entries[name]={"sha256":b.digest(raw),"size_bytes":len(raw)}

    def update(self,values):
        for name,raw in values.items():
            self[name]=raw

def build_manual(root,base,key,job,results,*,supplement=None):
    import shutil
    import subprocess
    identity=[{"index":c["index"],"state":state,
               "response_sha256":b.digest(raw) if raw is not None else None,
               "error":error,**({"format_recovery":recovery} if recovery else {})}
              for c,state,raw,obj,error,recovery in results]
    export_identity={"job_id":key,"responses":identity,"projection":"all_response_gaps_planned_windows_v3"}
    cached_only=bool(supplement and supplement.get("gap_evidence",{}).get("cached_only"))
    prior_images={};prior_target=None;prior_manifest=None
    if cached_only:
        # No decoding/FFmpeg fallback: reuse the exact previously exported base images.
        prior_key=b.digest(b.json_bytes(export_identity))
        prior_target=base/"exports"/prior_key[:20]
        # Existing v2 base artifacts remain valid input for saved-OCR reuse.
        # Prefer v3 when it exists; never bypass a damaged v3 manifest.
        if not b.safe_path(root,prior_target).exists():
            prior_key=b.digest(b.json_bytes({**export_identity,"projection":"partial_gaps_chart_labels_v2"}))
            prior_target=base/"exports"/prior_key[:20]
        prior_raw=b.read_bytes(b.safe_path(root,prior_target/"manifest.json"),limit=MAX_JSON)
        prior_manifest=b.parse_json(prior_raw)
        s.need(prior_manifest["schema"]=="av_manual_bundle_v1" and
               prior_manifest["export_sha256"]==prior_key and
               prior_manifest["quality"]["chunks"]==identity,"AV_GAP_CACHED_BASE_MISMATCH")
        for name,meta in prior_manifest["artifacts"].items():
            path=b.safe_path(root,prior_target/name)
            s.need(path.is_file() and path.stat().st_size==meta["size_bytes"] and
                   b.sha(path)==meta["sha256"],"AV_GAP_CACHED_BASE_CHANGED")
        index=b.parse_json(b.read_bytes(b.safe_path(root,prior_target/"visual-index.json"),limit=MAX_JSON))
        prior_images={row["path"]:row for row in index["frames"]}
        s.need(len(prior_images)==len(index["frames"])==prior_manifest["quality"]["frame_images"],
               "AV_GAP_CACHED_BASE_MISMATCH")
        export_identity["base_manifest_sha256"]=b.digest(prior_raw)
    if supplement is not None:
        export_identity["local_supplement"]={"version":("gap_ocr_cached_only_v1" if cached_only else
            "gap_ocr_v1" if "gap_evidence" in supplement else "added_lines_v1"),
            "job_id":supplement["job_id"],"manifest_sha256":supplement["manifest_sha256"]}
    export_key=b.digest(b.json_bytes(export_identity))
    target=base/"exports"/export_key[:20]
    manifest_path=b.safe_path(root,target/"manifest.json")
    if manifest_path.exists():
        manifest=b.parse_json(b.read_bytes(manifest_path,limit=MAX_JSON))
        s.need(manifest["export_sha256"]==export_key,"AV_MANUAL_EXPORT_CONFLICT")
        return {"status":manifest["status"],"job_id":key,
                "output_path":str(b.safe_path(root,target)),
                "quality":manifest["quality"],"model_requests":0,
                "provider_usage":"UNKNOWN","release":"HOLD"}
    low=job.get("runtime_profile") in s.LOW_MEMORY_PROFILES
    if low:
        s.need(supplement is None,"AV_LOW_MEMORY_SUPPLEMENT_DISABLED")
        # Only a manifest seals an export. An interrupted one is rebuilt from the
        # sealed responses; its files are moved aside, never mixed or deleted.
        if b.safe_path(root,target).exists():
            aside=b.safe_path(root,base/"unsealed"/(target.name+"-"+uuid.uuid4().hex[:12]))
            aside.parent.mkdir(exist_ok=True)
            b.safe_path(root,target).rename(aside)
    timeline=[];speech=[];visual=[];limitations=[];images=[]
    files=_SequentialArtifacts(root,target) if low else {}
    visual_gaps=[];chart_label_candidates=[]
    ffmpeg=None if cached_only else shutil.which("ffmpeg")
    for chunk,state,raw,obj,error,recovery in results:
        i=chunk["index"];offset=chunk["start_ms"];duration=chunk["duration_ms"]
        media=b.safe_path(root,chunk["media"])
        s.need(b.sha(media)==chunk["media_sha256"],"AV_MANUAL_MEDIA_CHANGED")
        digest=b.digest(raw) if raw is not None else None
        if raw is not None:files["responses/%04d.json"%i]=raw
        if recovery:
            normalized=b.json_bytes(obj)
            s.need(b.digest(normalized)==recovery["normalized_sha256"],"AV_MANUAL_NORMALIZED_MISMATCH")
            files["normalized-responses/%04d.json"%i]=normalized
            files["normalization/%04d.json"%i]=b.json_bytes(recovery)
            limitations.append({"chunk":i,"note":"FORMAT_RECOVERY_REVIEW_REQUIRED",
                                "format_recovery":recovery})
        if state!="COMPLETE" or chunk["boundary_delta_ms"]:
            limitations.append({"chunk":i,"state":state,"error":error,
                                "planned_end_ms":chunk["end_ms"],
                                "observed_end_ms":offset+duration})
        if obj is None:
            row={"type":"SPEECH","time_ms":offset,"start_ms":offset,
                 "end_ms":chunk["end_ms"],"state":"MISSING","text":"",
                 "precision_ms":None,"chunk":i,"response_sha256":digest}
            speech.append(row);timeline.append(row)
            timeline.append({"type":"VISUAL_MISSING","time_ms":offset,
                             "start_ms":offset,"end_ms":chunk["end_ms"],"chunk":i,
                             "state":state,"response_sha256":digest})
            continue
        limitations.extend({"chunk":i,"note":note} for note in obj["limitations"])
        planned=chunk["end_ms"]-offset
        observed=min(duration,planned)
        for start,end in manual_visual_gaps(obj["visual_events"],observed):
            gap={"type":"VISUAL_MISSING","time_ms":offset+start,
                 "start_ms":offset+start,"end_ms":offset+end,"chunk":i,
                 "state":"MISSING" if state=="PARTIAL" else "UNOBSERVED",
                 "reason":"NO_VISUAL_EVENT_IN_"+state+"_RESPONSE",
                 "response_sha256":digest,"review_required":True}
            visual_gaps.append(gap);timeline.append(gap)
        if observed<planned:
            gap={"type":"VISUAL_MISSING","time_ms":offset+observed,
                 "start_ms":offset+observed,"end_ms":chunk["end_ms"],"chunk":i,
                 "state":"MISSING","reason":"CLIP_SHORTER_THAN_PLANNED",
                 "response_sha256":digest,"review_required":True}
            visual_gaps.append(gap);timeline.append(gap)
        end=0
        for event in obj["speech_events"]:
            row=manual_project_event(event,"SPEECH",chunk,digest,limitations)
            if row is not None:
                speech.append(row);timeline.append(row);end=row["end_ms"]-offset
        if end<observed:
            row={"type":"SPEECH","time_ms":offset+end,"start_ms":offset+end,
                 "end_ms":offset+observed,"state":"MISSING","text":"",
                 "precision_ms":None,"chunk":i,"response_sha256":digest}
            speech.append(row);timeline.append(row)
        if observed<planned:
            row={"type":"SPEECH","time_ms":offset+observed,"start_ms":offset+observed,
                 "end_ms":chunk["end_ms"],"state":"MISSING","text":"",
                 "precision_ms":None,"chunk":i,"response_sha256":digest,
                 "reason":"CLIP_SHORTER_THAN_PLANNED"}
            speech.append(row);timeline.append(row)
        for j,event in enumerate(obj["visual_events"],1):
            name="images/%04d-%04d.png"%(i,j)
            row=manual_project_event(event,"VISUAL",chunk,digest,limitations)
            if row is None:
                prior_images.pop(name,None)  # raw response and old evidence stay preserved
                continue
            row["image"]=None
            if cached_only and name in prior_images:
                image=prior_images.pop(name)
                meta=prior_manifest["artifacts"][name]
                raw_image=b.read_bytes(b.safe_path(root,prior_target/name),limit=MAX_JSON)
                s.need(image["requested_time_ms"]==row["start_ms"] and
                       image["actual_frame_time_verified"] is False and
                       image["sha256"]==meta["sha256"]==b.digest(raw_image),
                       "AV_GAP_CACHED_BASE_IMAGE_MISMATCH")
                files[name]=raw_image;row["image"]=name;images.append(image)
            elif ffmpeg:
                try:
                    cp=subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-nostdin",
                        "-ss",str(event["start_ms"]/1000),"-i",str(media),
                        "-frames:v","1","-f","image2pipe","-vcodec","png","pipe:1"],
                        capture_output=True,check=True,timeout=60)
                    if cp.stdout.startswith(bytes((137,80,78,71,13,10,26,10))):
                        files[name]=cp.stdout
                        row["image"]=name
                        images.append({"path":name,"sha256":b.digest(cp.stdout),
                                       "requested_time_ms":row["start_ms"],
                                       "actual_frame_time_verified":False})
                    if low:
                        del cp
                except (OSError,subprocess.SubprocessError):
                    pass
            if row["image"] is None:
                limitations.append({"chunk":i,"visual_event":j,"note":"LOCAL_FRAME_UNAVAILABLE"})
            visual.append(row);timeline.append(row)
            units=event["expected"]
            candidate=manual_chart_label_pair(event)
            if candidate is not None:
                chart_label_candidates.append({**candidate,"start_ms":row["start_ms"],
                    "end_ms":row["end_ms"],"chunk":i,"visual_event":j,
                    "response_sha256":digest})
            if units.get("table"):
                files["tables/t%04d-%04d.csv"%(i,j)]=table_csv(units["table"])
            if units.get("chart_series"):
                files["charts/c%04d-%04d.csv"%(i,j)]=table_csv(
                    [["plot_index","observed_x","observed_y","independently_verified"]]+
                    [[*point,False] for point in units["chart_series"]])
    s.need(not prior_images,"AV_GAP_CACHED_BASE_IMAGE_MISMATCH")
    if chart_label_candidates:
        files["charts/date-labels.csv"]=table_csv(
            [["chunk","visual_event","start_ms","end_ms","date_iso","date_label","value_label",
              "response_sha256","independently_verified"]]+
            [[r[k] for k in ("chunk","visual_event","start_ms","end_ms","date_iso",
               "date_label","value_label","response_sha256","independently_verified")]
             for r in chart_label_candidates])
    local_candidates=[];gap_candidates=[]
    if supplement is not None:
        # Do not expand the existing PARTIAL-only OCR selection or attribution.
        gap_candidates=local_gap_lines([g for g in visual_gaps
            if g["reason"]=="NO_VISUAL_EVENT_IN_PARTIAL_RESPONSE"],supplement["observations"])
        local_candidates=(gap_candidates if "gap_evidence" in supplement else
            sorted(local_added_lines(visual,supplement["observations"])+gap_candidates,
                   key=lambda row:row["time_ms"]))
        if "gap_evidence" in supplement:
            files["gap-ocr-evidence.json"]=b.json_bytes(supplement["gap_evidence"])
            files.update(supplement["raw_outputs"])
            if cached_only and supplement["gap_evidence"]["missing_count"]:
                limitations.append({"note":"LOCAL_OCR_OBSERVATIONS_MISSING",
                                    "count":supplement["gap_evidence"]["missing_count"]})
        for row in local_candidates:
            frame=supplement["frames"][row["frame_id"]]
            s.need(frame["sha256"]==row["frame_sha256"],"AV_MANUAL_SUPPLEMENT_FRAME_MISMATCH")
            path="supplemental-images/"+row["frame_id"]+".png"
            raw=b.read_bytes(b.safe_path(supplement["root"],supplement["base"]/frame["path"]),limit=MAX_JSON)
            s.need(b.digest(raw)==row["frame_sha256"],"AV_MANUAL_SUPPLEMENT_FRAME_CHANGED")
            files[path]=raw
            row["image"]=path
            timeline.append({**row,"type":"LOCAL_SCREEN_TEXT_CANDIDATE",
                             "start_ms":row["time_ms"],"end_ms":row["time_ms"]})
        files["supplemental-text.json"]=b.json_bytes({"schema":"av_manual_local_additions_v1",
            "local_job_id":supplement["job_id"],"local_manifest_sha256":supplement["manifest_sha256"],
            "observations":local_candidates,"review_required":True})
        if local_candidates:
            limitations.append({"note":"LOCAL_TEXT_ADDITIONS_REVIEW_REQUIRED",
                                "count":len(local_candidates)})
    timeline.sort(key=lambda row:(row["time_ms"],row["type"]))
    speech.sort(key=lambda row:row["time_ms"])
    status="MANUAL_EXPORT_REVIEW_REQUIRED" if all(x["state"]=="COMPLETE" for x in identity) and not limitations else "MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
    quality={"status":status,"duration_ms":job["source"]["duration_ms"],
             "chunks":identity,"limitations":limitations,"speech_events":len(speech),
             "visual_events":len(visual),"frame_images":len(images),
             "accuracy_verified":False,"actual_client_support_verified":False,
             "provider_usage":"UNKNOWN","program_model_requests":0,
             "visual_gap_scope":"RETURNED_RESPONSE_UNOBSERVED_AND_CLIP_TAIL",
             "visual_gap_count":len(visual_gaps),
             "visual_gap_ms":sum(r["end_ms"]-r["start_ms"] for r in visual_gaps),
             "chart_label_candidate_count":len(chart_label_candidates)}
    if supplement is not None:
        quality["local_text_candidate_count"]=len(local_candidates)
        quality["local_gap_text_candidate_count"]=len(gap_candidates)
        if "gap_evidence" in supplement:
            selection=supplement["gap_evidence"]
            quality.update(local_ocr_scope="PARTIAL_VISUAL_GAPS_ONLY",
                local_ocr_selected_frames=selection["selected_count"],
                local_ocr_reused_checkpoint_frames=selection["existing_checkpoint_count"],
                local_ocr_full_video_complete=False)
            if cached_only:
                quality.update(local_ocr_cached_only=True,
                    local_ocr_observed_frames=selection["observed_count"],
                    local_ocr_reused_cache_frames=selection["cached_observation_count"],
                    local_ocr_missing_frames=selection["missing_count"])
    report=["# AGY manual video extraction — REVIEW REQUIRED",
            "Operator-supplied results, not independently verified accuracy. Times are milliseconds.",
            "Chart values are reported observations, not calibrated source data.",
            "Visual gaps are unobserved intervals, not proof of missing source content. "
            "Gap totals count returned-response intervals and short clip tails, not wholly missing chunks. "
            "Projected event times are bounded by planned chunk windows; raw responses remain unchanged."]
    for event in timeline:
        report.append("## %d–%d ms | %s"%(event["start_ms"],event["end_ms"],event["type"]))
        report.append(literal(event.get("text") or "["+event.get("state",event["type"])+"]"))
        if event.get("boundary_adjustment"):
            report.append("Observed end %d ms; projected end clipped to planned window. "
                          "Original text and response retained."%event["observed_end_ms"])
        if event["type"]=="VISUAL_MISSING" and event.get("reason"):
            report.append("Review required: "+event["reason"]+
                          ". No source-content omission is established by this gap alone.")
        if event["type"]=="VISUAL":
            for kind,values in event["expected"].items():
                if values:report.extend([kind+":",literal(b.json_bytes(values).decode("utf-8"))])
            if event["image"]:report.append("![Local frame at requested time]("+event["image"]+")")
        elif event["type"]=="LOCAL_SCREEN_TEXT_CANDIDATE":
            report.append("Local OCR addition candidate; observation time only, not an AGY claim.")
            if event.get("basis")=="PARTIAL_VISUAL_GAP":
                report.append("Observed inside an unrepresented partial-response interval; not a restored interval.")
            report.append("![Local observed frame]("+event["image"]+")")
    if chart_label_candidates:
        report.extend(["## Date/value label candidates (review required, not calibrated chart points)",
                       literal(b.json_bytes(chart_label_candidates).decode("utf-8"))])
    if cached_only:
        report.extend(["## Saved OCR observations only (no new inference)",
            literal(b.json_bytes({k:selection[k] for k in ("selected_count","observed_count",
                "existing_checkpoint_count","cached_observation_count","missing_count","missing_frames")}).decode("utf-8")),
            "Missing observations remain missing; no interval restoration is verified."])
    if limitations:report.extend(["## Limitations",literal(b.json_bytes(limitations).decode("utf-8"))])
    files.update({"source.json":b.json_bytes(job["source"]),
                  "timeline.json":b.json_bytes({"schema":"av_manual_timeline_v1","events":timeline}),
                  "structure.json":b.json_bytes({"events":visual,
                      "chart_label_candidates":chart_label_candidates}),
                  "visual-index.json":b.json_bytes({"frames":images}),
                  "quality.json":b.json_bytes(quality),
                  "report.md":("\n\n".join(report)+"\n").encode("utf-8"),
                  "transcript.txt":("\n".join("[%d-%d] %s"%(r["start_ms"],r["end_ms"],
                     r["text"] or "["+r["state"]+"]") for r in speech)+"\n").encode("utf-8")})
    for kind in ("slide","code","terminal","formula","table","table_spans",
                 "chart_labels","chart_axis_labels","chart_series","diagram"):
        files[kind+".json"]=b.json_bytes([{"start_ms":r["start_ms"],"end_ms":r["end_ms"],
             "chunk":r["chunk"],"values":r["expected"][kind]} for r in visual
             if r["expected"].get(kind)])
    if low:
        artifacts=files.entries
        for name,meta in artifacts.items():
            path=b.safe_path(root,target/name)
            s.need(path.stat().st_size==meta["size_bytes"] and b.sha(path)==meta["sha256"],
                   "AV_LOW_MEMORY_ARTIFACT_CHANGED")
    else:
        for name,raw in files.items():b.write_once(root,target/name,raw)
        artifacts={name:{"sha256":b.digest(raw),"size_bytes":len(raw)}
                   for name,raw in files.items()}
    manifest={"schema":"av_manual_bundle_v1","export_sha256":export_key,"status":status,
              "quality":quality,"artifacts":artifacts}
    b.write_once(root,target/"manifest.json",b.json_bytes(manifest))
    return {"status":status,"job_id":key,"output_path":str(b.safe_path(root,target)),
            "quality":quality,"model_requests":0,"provider_usage":"UNKNOWN","release":"HOLD"}


def local_asr_base(root,base,key,job,results):
    """Reuse only the exact current, already sealed base export."""
    from . import av_speech as m
    s.need(len(results)==1,"AV_LOCAL_ASR_SINGLE_CHUNK_REQUIRED")
    chunk,state,raw,obj,error,recovery=results[0]
    doc=job["source"];duration=doc["duration_ms"]
    audio=doc["visual"]["metadata"].get("audio")
    s.need(doc["audio_status"]=="EMBEDDED_AUDIO" and audio is not None
           and audio["start_ms"]==0 and doc["visual"]["metadata"]["start_ms"]==0
           and abs(audio["duration_ms"]-duration)<=1000
           and 0<duration<=m.DURATION and chunk["index"]==1
           and chunk["start_ms"]==0 and chunk["end_ms"]==duration
           and chunk["duration_ms"]==duration and chunk["boundary_delta_ms"]==0
           and chunk["media_sha256"]==doc["visual"]["sha256"]
           and chunk["media_size_bytes"]==doc["visual"]["size_bytes"],
           "AV_LOCAL_ASR_INITIAL_MEDIA_SCOPE")
    s.need(state=="PARTIAL" and raw is not None and obj is not None
           and error is None and recovery is None,"AV_LOCAL_ASR_CAPTURE_REQUIRED")
    # Require the native captured response, not a newly supplied transcript.
    capture=b.parse_json(b.read_bytes(b.safe_path(root,base/"acp/0001/capture.json")))
    response_sha=b.digest(raw)
    s.need(capture["status"]=="CAPTURED" and capture["response_state"]=="PARTIAL"
           and capture["response_sha256"]==response_sha
           and capture["prompt_frame_written"] is True
           and capture["owned_child_stopped"] is True
           and capture.get("format_recovery") is None,"AV_LOCAL_ASR_CAPTURE_BINDING")
    media=b.safe_path(root,chunk["media"])
    s.need(media.is_file() and media.stat().st_size==chunk["media_size_bytes"]
           and b.sha(media)==chunk["media_sha256"],"AV_LOCAL_ASR_MEDIA_CHANGED")
    identity=[{"index":1,"state":state,"response_sha256":response_sha,"error":None}]
    export_key=b.digest(b.json_bytes({"job_id":key,"responses":identity,
                                      "projection":"all_response_gaps_planned_windows_v3"}))
    target=base/"exports"/export_key[:20]
    manifest_raw=b.read_bytes(b.safe_path(root,target/"manifest.json"),limit=MAX_JSON)
    manifest=b.parse_json(manifest_raw)
    s.need(manifest["schema"]=="av_manual_bundle_v1" and manifest["export_sha256"]==export_key
           and manifest["status"]=="MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
           and manifest["quality"]["chunks"]==identity
           and manifest["quality"]["duration_ms"]==duration,
           "AV_LOCAL_ASR_BASE_MANIFEST")
    files={};total=0
    for name,meta in manifest["artifacts"].items():
        s.need(name not in ("manifest.json","asr-evidence.json")
               and type(meta.get("size_bytes")) is int and 0<=meta["size_bytes"]<=MAX_JSON,
               "AV_LOCAL_ASR_BASE_ARTIFACT")
        total+=meta["size_bytes"]
        s.need(total<=512*1024**2,"AV_LOCAL_ASR_BASE_SIZE_LIMIT")
        path=b.safe_path(root,target/name)
        s.need(path.is_file() and path.stat().st_size==meta["size_bytes"],
               "AV_LOCAL_ASR_BASE_CHANGED")
        data=b.read_bytes(path,limit=MAX_JSON)
        s.need(meta=={"sha256":b.digest(data),"size_bytes":len(data)},
               "AV_LOCAL_ASR_BASE_CHANGED")
        files[name]=data
    required={"responses/0001.json","source.json","timeline.json","structure.json",
              "visual-index.json","quality.json","report.md","transcript.txt"}
    required.update(k+".json" for k in m.KEYS)
    s.need(required<=set(files),"AV_LOCAL_ASR_BASE_ARTIFACT_MISSING")
    s.need(files["responses/0001.json"]==raw and files["source.json"]==b.json_bytes(doc)
           and b.parse_json(files["quality.json"])==manifest["quality"],
           "AV_LOCAL_ASR_BASE_BINDING")
    timeline=b.parse_json(files["timeline.json"])
    s.need(timeline["schema"]=="av_manual_timeline_v1","AV_LOCAL_ASR_BASE_TIMELINE")
    speech=[r for r in timeline["events"] if r["type"]=="SPEECH"]
    visuals=[r for r in timeline["events"] if r["type"]=="VISUAL"]
    expected_visual=[manual_project_event(event,"VISUAL",chunk,response_sha,[])
                     for event in obj["visual_events"]]
    s.need([{k:v for k,v in row.items() if k!="image"} for row in visuals]==expected_visual
           and b.parse_json(files["structure.json"])["events"]==visuals
           and manifest["quality"]["visual_events"]==len(visuals),
           "AV_LOCAL_ASR_BASE_VISUAL")
    frames=b.parse_json(files["visual-index.json"])["frames"]
    images={r["path"]:r for r in frames}
    s.need(len(images)==len(frames)==manifest["quality"]["frame_images"]
           and set(images)=={name for name in files if name.startswith("images/")}
           and set(images)=={r["image"] for r in visuals if r.get("image")},
           "AV_LOCAL_ASR_BASE_IMAGES")
    for row in visuals:
        name=row.get("image")
        if name:
            image=images[name]
            s.need(image["sha256"]==b.digest(files[name])
                   and image["requested_time_ms"]==row["start_ms"]
                   and image["actual_frame_time_verified"] is False,
                   "AV_LOCAL_ASR_BASE_IMAGE_BINDING")
    expected=[manual_project_event(event,"SPEECH",chunk,response_sha,[])
              for event in obj["speech_events"]]
    end=expected[-1]["end_ms"] if expected else 0
    if end<duration:
        expected.append({"type":"SPEECH","time_ms":end,"start_ms":end,"end_ms":duration,
                         "state":"MISSING","text":"","precision_ms":None,"chunk":1,
                         "response_sha256":response_sha})
    s.need(speech==expected and any(r["state"]=="MISSING" for r in speech),
           "AV_LOCAL_ASR_BASE_SPEECH")
    binding={"job_id":key,"source_sha256":doc["visual"]["sha256"],
             "media_sha256":chunk["media_sha256"],"response_sha256":response_sha,
             "base_export_sha256":export_key,"base_manifest_sha256":b.digest(manifest_raw),
             "duration_ms":duration}
    return {"binding":binding,"manifest":manifest,"files":files,
            "timeline":timeline["events"],"speech":speech,"media":media}


def build_local_asr(root,base,context,evidence_raw,*,verify_only=False):
    """New attributed export, with original visual artifacts copied exactly."""
    from . import av_speech as m
    binding=context["binding"]
    evidence=m.local_asr_validate(m.strict_json(evidence_raw),binding)
    digest=b.digest(evidence_raw)
    speech,metrics=m.local_asr_project(context["speech"],evidence,digest)
    timeline=[r for r in context["timeline"] if r["type"]!="SPEECH"]+speech
    timeline.sort(key=lambda r:(r["time_ms"],r["type"]))
    files=dict(context["files"])
    quality=dict(context["manifest"]["quality"])
    status="MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
    quality.update(status=status,accuracy_verified=False,
                   speech_events=len(speech),local_asr={
                       **metrics,"origin":"LOCAL_ASR_CANDIDATE","review_required":True,
                       "evidence_sha256":digest,"base_manifest_sha256":binding["base_manifest_sha256"],
                       "original_speech_events":len(context["speech"]),
                       "original_missing_ms":sum(r["end_ms"]-r["start_ms"] for r in context["speech"]
                                                 if r["state"]=="MISSING"),
                       "actual_accuracy_verified":False,"timestamp_accuracy_verified":False})
    quality["limitations"]=[*quality["limitations"],
        {"note":"LOCAL_ASR_CANDIDATES_REQUIRE_INDEPENDENT_AUDIO_REVIEW",
         "evidence_sha256":digest,"remaining_missing_ms":metrics["remaining_missing_ms"]}]
    if evidence["schema"] in (m.LOCAL_ASR_V2_SCHEMA,m.LOCAL_ASR_V3_SCHEMA):
        quality["local_asr"].update(raw_segments=len(evidence["raw_capture"]["segments"]),
            rejected_segments=len(evidence["rejected_segments"]),
            raw_capture_sha256=evidence["raw_capture_sha256"],
            recovery=evidence["raw_capture"]["intent"].get("recovery"))
    if evidence["schema"]==m.LOCAL_ASR_V3_SCHEMA:
        quality["local_asr"].update(prior_evidence_sha256=evidence["prior_evidence_sha256"],
                                    boundary_rule="ADJACENT_FLOAT_SAME_MS_V1",
                                    cache_only=True)
    report=["# AGY visual + local ASR speech candidates — REVIEW REQUIRED",
            "Original AGY response remains PARTIAL. Local ASR candidates are not verified verbatim "
            "or provider observations. Unrecognized intervals remain MISSING. Times are milliseconds. "
            "Original visual artifacts are unchanged; requested image times are not verified frame times."]
    for event in timeline:
        report.append("## %d–%d ms | %s"%(event["start_ms"],event["end_ms"],event["type"]))
        if event.get("origin")=="LOCAL_ASR_CANDIDATE":
            report.append("Local ASR candidate; timestamp accuracy and source fidelity unverified.")
        report.append(literal(event.get("text") or "["+event.get("state",event["type"])+"]"))
        if event.get("boundary_adjustment"):
            report.append("Observed end %d ms; projected end clipped to planned window."%event["observed_end_ms"])
        if event["type"]=="VISUAL":
            for kind,values in event["expected"].items():
                if values:report.extend([kind+":",literal(b.json_bytes(values).decode("utf-8"))])
            if event.get("image"):
                report.append("![Local frame at requested time]("+event["image"]+")")
        if event["type"]=="VISUAL_MISSING":
            report.append("Unobserved interval; source omission not established.")
    report.extend(["## Limitations",literal(b.json_bytes(quality["limitations"]).decode("utf-8"))])
    files.update({"timeline.json":b.json_bytes({"schema":"av_manual_timeline_v1","events":timeline}),
                  "quality.json":b.json_bytes(quality),"asr-evidence.json":evidence_raw,
                  "report.md":("\n\n".join(report)+"\n").encode("utf-8"),
                  "transcript.txt":("\n".join("[%d-%d] %s%s"%(r["start_ms"],r["end_ms"],
                      "[LOCAL_ASR_CANDIDATE] " if r.get("origin")=="LOCAL_ASR_CANDIDATE" else "",
                      r["text"] or "["+r["state"]+"]") for r in speech)+"\n").encode("utf-8")})
    export_key=b.digest(b.json_bytes({"projection":"local_asr_supplement_v1",
                         "binding":binding,"asr_evidence_sha256":digest}))
    target=base/"exports"/export_key[:20]
    manifest={"schema":"av_manual_bundle_v1","export_sha256":export_key,"status":status,
              "quality":quality,"artifacts":{name:{"sha256":b.digest(data),"size_bytes":len(data)}
                                             for name,data in files.items()}}
    manifest_raw=b.json_bytes(manifest)
    path=b.safe_path(root,target/"manifest.json")
    if path.exists():
        s.need(b.read_bytes(path,limit=MAX_JSON)==manifest_raw,"AV_LOCAL_ASR_EXPORT_CONFLICT")
        for name,meta in manifest["artifacts"].items():
            item=b.safe_path(root,target/name)
            s.need(item.is_file() and item.stat().st_size==meta["size_bytes"]
                   and b.sha(item)==meta["sha256"],"AV_LOCAL_ASR_EXPORT_CHANGED")
    else:
        s.need(not verify_only,"AV_LOCAL_ASR_PRIOR_EXPORT_REQUIRED")
        for name,data in files.items():
            b.write_once(root,target/name,data)
        b.write_once(root,target/"manifest.json",manifest_raw)
    return {"status":status,"job_id":binding["job_id"],"output_path":str(b.safe_path(root,target)),
            "quality":quality,"local_asr_evidence_sha256":digest,
            "model_requests":0,"provider_usage":"UNKNOWN","release":"HOLD"}
