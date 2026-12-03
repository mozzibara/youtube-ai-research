"""Bounded local frame scan with adaptive long-video retention and PNG reuse."""
from __future__ import annotations

from io import BytesIO
import time

from . import research_batch as b
from . import av_source as s

MAX_RETAINED = 12000
MAX_DECODED = 4_000_000
MAX_PNG_BYTES = 2 * 1024**3


def signature(image):
    return image.convert("L").resize((96,54)).tobytes()


def changed(a, z, threshold=12):
    if a is None:
        return True
    if a == z:
        return False
    for y in range(0,54,6):
        for x in range(0,96,8):
            delta = sum(abs(a[j*96+i]-z[j*96+i])
                        for j in range(y,y+6) for i in range(x,x+8))
            if delta >= threshold*48:
                return True
    return False


def policy_for(duration, sample_ms, max_frames, max_decoded, max_bytes, timeout_seconds):
    s.integer(sample_ms,100,10000,"AV_SAMPLE_INTERVAL")
    s.integer(max_frames,5,MAX_RETAINED,"AV_FRAME_BUDGET")
    s.integer(max_decoded,1,MAX_DECODED,"AV_DECODE_BUDGET")
    s.integer(max_bytes,1,MAX_PNG_BYTES,"AV_EVIDENCE_BUDGET")
    s.integer(timeout_seconds,1,14400,"AV_SCAN_TIMEOUT")
    # Reserve final frame; at least three retention positions per bucket.
    buckets = max(1,(max_frames-1)//3)
    effective = max(sample_ms,(duration+buckets-1)//buckets)
    count = (duration+effective-1)//effective
    return {"sample_ms":sample_ms,"effective_bucket_ms":effective,
            "bucket_count":count,"bucket_frame_limit":(max_frames-1)//count,
            "max_frames":max_frames,"max_decoded":max_decoded,"max_bytes":max_bytes,
            "timeout_seconds":timeout_seconds,"tile_threshold":12,
            "adaptive_sampling":effective>sample_ms}


def scan(root,source_root,doc,base,*,sample_ms=1000,max_frames=3000,
         max_decoded=MAX_DECODED,max_bytes=512*1024**2,timeout_seconds=3600,
         checkpoint=None):
    import av
    s.recheck(source_root,doc)
    asset = doc["visual"]
    path = b.safe_path(source_root,asset["path"])
    duration = doc["duration_ms"]
    policy = policy_for(duration,sample_ms,max_frames,max_decoded,max_bytes,timeout_seconds)
    stride, limit = policy["effective_bucket_ms"],policy["bucket_frame_limit"]
    frames,gaps,buckets = [],[],[]
    blobs = {}
    decoded,total_bytes = 0,0
    prior,retained_sig,last_time = None,None,None
    max_gap = 0
    bucket = None
    checkpoint_start = 0
    deadline = time.monotonic()+timeout_seconds

    def retain(state,reason):
        nonlocal total_bytes,retained_sig
        ts,pts,frame,sig = state
        if frames and frames[-1]["time_ms"] == ts:
            return False
        s.need(len(frames)<max_frames,"AV_RETAINED_FRAME_LIMIT")
        image = frame.to_image()   # full resolution only for retained evidence
        buffer = BytesIO()
        image.save(buffer,format="PNG")
        raw = buffer.getvalue()
        h = b.digest(raw)
        name = "f%06d.png"%(len(frames)+1)
        rel = blobs.get(h)
        if rel is None:
            total_bytes += len(raw)
            s.need(total_bytes<=max_bytes,"AV_EVIDENCE_BYTE_LIMIT")
            rel = "frames/"+name
            b.write_once(root,base/rel,raw)
            blobs[h] = rel
        frames.append({"id":name[:-4],"time_ms":ts,"pts":pts,"sha256":h,
                       "size_bytes":len(raw),"width":image.width,"height":image.height,
                       "reason":reason,"path":rel})
        retained_sig = sig
        return True

    with path.open("rb") as handle,av.open(
        handle,mode="r",format="mov",
        options={"enable_drefs":"0","use_absolute_path":"0",
                 "protocol_whitelist":"file,pipe"}
    ) as c:
        stream = c.streams.video[0]
        for frame in c.decode(stream):
            decoded += 1
            s.need(decoded<=max_decoded and time.monotonic()<=deadline,"AV_DECODE_LIMIT")
            s.need(frame.pts is not None and frame.time_base is not None,"AV_FRAME_PTS_MISSING")
            ts = s.ms(frame.pts,frame.time_base)-asset["metadata"]["start_ms"]
            s.need(0<=ts<duration and (last_time is None or ts>last_time),"AV_FRAME_TIME_INVALID")
            if last_time is None and ts>0:
                gaps.append([0,ts])
            if last_time is not None:
                delta=ts-last_time
                max_gap=max(max_gap,delta)
                if delta>sample_ms:
                    gaps.append([last_time,ts])
            s.need(0<frame.width*frame.height<=s.MAX_PIXELS,"AV_FRAME_RESOLUTION")
            # Scale in FFmpeg/PyAV before the Python/Pillow conversion.
            sig=signature(frame.reformat(width=96,height=54,format="rgb24").to_image())
            state=(ts,frame.pts,frame,sig)
            n=ts//stride
            if bucket is None or bucket["index"]!=n:
                if bucket is not None and checkpoint is not None:
                    checkpoint(bucket,frames[checkpoint_start:])
                    checkpoint_start=len(frames)
                bucket={"index":n,"start_ms":n*stride,"end_ms":min((n+1)*stride,duration),
                        "decoded":0,"retained":0,"suppressed_change_candidates":0}
                buckets.append(bucket)
                bucket["retained"]+=int(retain(state,"FIRST" if prior is None else "PERIODIC"))
            elif changed(retained_sig,sig):
                before=prior is not None and prior[0]//stride==n and frames[-1]["time_ms"]!=prior[0]
                needed=2 if before else 1
                if bucket["retained"]+needed<=limit:
                    if before:
                        bucket["retained"]+=int(retain(prior,"BEFORE_CHANGE"))
                    bucket["retained"]+=int(retain(state,"CHANGE"))
                else:
                    # Count candidate observations, not distinct semantic events.
                    bucket["suppressed_change_candidates"]+=1
            bucket["decoded"]+=1
            prior,last_time=state,ts
    s.need(prior is not None,"AV_NO_DECODED_FRAMES")
    if retain(prior,"LAST"):
        bucket["retained"]+=1
    if checkpoint is not None:
        checkpoint(bucket,frames[checkpoint_start:])
    if duration-last_time>sample_ms:
        gaps.append([last_time,duration])
    s.recheck(source_root,doc)
    return {"schema":"av_visual_index_v2","source_sha256":asset["sha256"],
            "duration_ms":duration,"policy":policy,"frames":frames,"buckets":buckets,
            "decoded_frames":decoded,"last_decoded_ms":last_time,
            "max_interframe_gap_ms":max_gap,"timing_gaps_over_policy":gaps,
            "max_retained_gap_ms":max([frames[0]["time_ms"],duration-frames[-1]["time_ms"]]+
                 [z["time_ms"]-a["time_ms"] for a,z in zip(frames,frames[1:])]),
            "suppressed_change_candidates":sum(x["suppressed_change_candidates"] for x in buckets),
            "unique_pngs":len(blobs),"retained_bytes":total_bytes,
            "visual_completeness_verified":False,"decode_completed":True}


def verify(root,base,index,doc):
    s.need(index["schema"] in ("av_visual_index_v1","av_visual_index_v2") and
           index["source_sha256"]==doc["visual"]["sha256"] and
           index["duration_ms"]==doc["duration_ms"],"AV_INDEX_SOURCE_MISMATCH")
    last=-1
    blobs={}
    for i,frame in enumerate(index["frames"],1):
        name="f%06d"%i
        h=frame["sha256"]
        expected=blobs.get(h,"frames/"+name+".png") if index["schema"]=="av_visual_index_v2" else "frames/"+name+".png"
        s.need(frame["id"]==name and frame["path"]==expected and
               last<frame["time_ms"]<doc["duration_ms"],"AV_INDEX_FRAME_INVALID")
        path=b.safe_path(root,base/frame["path"])
        s.need(path.is_file() and path.stat().st_size==frame["size_bytes"],"AV_FRAME_CHANGED")
        if h not in blobs or index["schema"]=="av_visual_index_v1":
            s.need(b.sha(path)==h,"AV_FRAME_CHANGED")
        blobs[h]=expected
        last=frame["time_ms"]
    s.need(bool(index["frames"]),"AV_EMPTY_INDEX")
    if index["schema"]=="av_visual_index_v2":
        s.need(index["unique_pngs"]==len(blobs) and
               index["retained_bytes"]==sum(b.safe_path(root,base/p).stat().st_size for p in blobs.values()),
               "AV_INDEX_STORAGE_MISMATCH")
    return index
