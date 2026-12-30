"""Verify ordinary manual Export and publish a separate immutable ZIP."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import zipfile
from ytresearch import research_batch as b

HEX = re.compile(r"[0-9a-f]{64}\Z")
MAX_MANIFEST = 16 * 1024 * 1024

def _export_paths(root, directory):
    # Validate both original spellings before canonicalizing. In particular,
    # Windows TEMP can use a short (8.3) name for the same private directory.
    # Never resolve an unchecked symlink/junction into an allowed root.
    root = b.safe_root(root)
    directory = b.safe_root(directory)
    return root, b.safe_path(root, directory.relative_to(root))

def verify(root, directory, key):
    root, directory = _export_paths(root, directory)
    if not HEX.fullmatch(key) or directory.parent != b.safe_path(root,Path("av-manual")/key/"exports"):
        raise ValueError("EXPORT_JOB_PATH")
    job_raw=b.read_bytes(b.safe_path(root,Path("av-manual")/key/"job.json"))
    if b.digest(job_raw)!=key:
        raise ValueError("JOB_IDENTITY_CHANGED")
    job=b.parse_json(job_raw)
    raw = b.read_bytes(b.safe_path(root, directory.relative_to(root) / "manifest.json"), MAX_MANIFEST)
    manifest = b.parse_json(raw)
    if manifest["schema"] != "av_manual_bundle_v1" or b.json_bytes(manifest) != raw:
        raise ValueError("INVALID_MANIFEST")
    ident = {"job_id": key, "responses": manifest["quality"]["chunks"],
             "projection": "all_response_gaps_planned_windows_v3"}
    export = b.digest(b.json_bytes(ident))
    if manifest["export_sha256"] != export or directory.name != export[:20]:
        raise ValueError("EXPORT_IDENTITY_MISMATCH")
    if manifest["status"] not in ("MANUAL_EXPORT_REVIEW_REQUIRED", "MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"):
        raise ValueError("INVALID_EXPORT_STATUS")
    entries = manifest["artifacts"]
    if not isinstance(entries, dict) or not {"source.json", "quality.json", "timeline.json",
            "report.md", "transcript.txt"} <= entries.keys():
        raise ValueError("MISSING_REQUIRED_ARTIFACT")
    names = set()
    for name, meta in entries.items():
        path = PurePosixPath(name)
        if (name == "manifest.json" or path.is_absolute() or path.as_posix() != name
                or not path.parts or any(x in (".", "..") for x in path.parts)
                or "\\" in name or ":" in name or name.casefold() in names):
            raise ValueError("UNSAFE_ARTIFACT_NAME")
        names.add(name.casefold())
        file = b.safe_path(root, directory.relative_to(root) / name)
        if (not file.is_file() or type(meta["size_bytes"]) is not int
                or file.stat().st_size != meta["size_bytes"]
                or not HEX.fullmatch(meta["sha256"]) or b.sha(file) != meta["sha256"]):
            raise ValueError("ARTIFACT_CHANGED")
    actual = set()
    for p in directory.rglob("*"):
        b.safe_path(root, p.relative_to(root))
        if p.is_file():
            actual.add(p.relative_to(directory).as_posix())
    if actual != set(entries) | {"manifest.json"}:
        raise ValueError("UNREGISTERED_OR_MISSING_ARTIFACT")
    if ((directory/"source.json").read_bytes()!=b.json_bytes(job["source"])
            or (directory/"quality.json").read_bytes()!=b.json_bytes(manifest["quality"])
            or manifest["quality"]["status"]!=manifest["status"]):
        raise ValueError("EXPORT_SOURCE_OR_QUALITY_CHANGED")
    expected_responses={}
    seen=set()
    for row in manifest["quality"]["chunks"]:
        index=row["index"]
        if type(index) is not int or index<=0 or index in seen:
            raise ValueError("INVALID_RESPONSE_INDEX")
        seen.add(index)
        if row["response_sha256"] is not None:
            expected_responses["responses/%04d.json"%index]=row["response_sha256"]
    if ({n:entries[n]["sha256"] for n in entries if n.startswith("responses/")}
            !=expected_responses):
        raise ValueError("RESPONSE_BINDING_CHANGED")
    return manifest, b.digest(raw)

def verify_zip(path, manifest, manifest_sha):
    with zipfile.ZipFile(path) as z:
        entries = manifest["artifacts"]
        rows = z.infolist()
        if len(rows) != len(entries) + 1 or set(z.namelist()) != set(entries) | {"manifest.json"}:
            raise ValueError("ZIP_ENTRY_MISMATCH")
        if z.testzip() is not None:
            raise ValueError("ZIP_CRC")
        if b.digest(z.read("manifest.json")) != manifest_sha:
            raise ValueError("ZIP_MANIFEST_CHANGED")
        for name, meta in entries.items():
            if z.getinfo(name).file_size != meta["size_bytes"]:
                raise ValueError("ZIP_SIZE")
            h = hashlib.sha256()
            with z.open(name) as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            if h.hexdigest() != meta["sha256"]:
                raise ValueError("ZIP_ARTIFACT_CHANGED")

def package(root, directory, key, archives):
    root, directory = _export_paths(root, directory)
    archives = b.safe_root(archives)
    manifest, digest = verify(root, directory, key)
    target = b.safe_path(archives, manifest["export_sha256"][:20] + ".zip")
    if not target.exists():
        fd, temp = tempfile.mkstemp(dir=archives, prefix=".pending-", suffix=".zip")
        os.close(fd)
        try:
            with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as z:
                for name in sorted(set(manifest["artifacts"]) | {"manifest.json"}):
                    z.write(b.safe_path(root, directory.relative_to(root) / name), name)
            verify_zip(temp, manifest, digest)
            verify(root, directory, key)
            # Atomic no-clobber publication, same filesystem. No overwrite fallback.
            os.link(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)
    verify_zip(target, manifest, digest)
    timeline = b.parse_json(b.safe_path(root, directory.relative_to(root) / "timeline.json").read_bytes())["events"]
    return dict(export_id=manifest["export_sha256"][:20], manifest_sha256=digest,
                zip_sha256=b.sha(target), size_bytes=target.stat().st_size,
                artifact_count=len(manifest["artifacts"]), integrity_verified=True,
                image_count=manifest["quality"]["frame_images"],
                missing_chunks=sum(c["state"] not in ("COMPLETE","PARTIAL") for c in manifest["quality"]["chunks"]),
                speech_missing_ms=sum(r["end_ms"]-r["start_ms"] for r in timeline
                                      if r["type"]=="SPEECH" and r["state"]=="MISSING"),
                visual_unobserved_ms=sum(r["end_ms"]-r["start_ms"] for r in timeline
                                         if r["type"]=="VISUAL_MISSING"),
                duration_ms=manifest["quality"]["duration_ms"], status=manifest["status"])

# UX V2 read-only, bounded, manifest-bound artifact access. Existing full
# verification/ZIP publication remains unchanged.
VIEW_LIMIT = 16 * 1024 * 1024

def artifact_id(name):
    return b.digest(name.encode("utf-8"))

def artifact_category(name):
    if name == "transcript.txt":
        return "speech"
    if name == "report.md":
        return "report"
    if name.startswith("images/") and name.endswith(".png"):
        return "visual"
    if name in {"slide.json","table.json","table_spans.json","chart_labels.json",
                "chart_axis_labels.json","chart_series.json","diagram.json",
                "code.json","terminal.json","formula.json","structure.json"} or name.startswith(("tables/","charts/")):
        return "structure"
    return "files"

def bound_manifest(root, directory, key, expected):
    root,directory = _export_paths(root,directory)
    if not HEX.fullmatch(key) or directory.parent != b.safe_path(root,Path("av-manual")/key/"exports"):
        raise ValueError("EXPORT_JOB_PATH")
    job = b.read_bytes(b.safe_path(root,Path("av-manual")/key/"job.json"))
    if b.digest(job)!=key:
        raise ValueError("JOB_IDENTITY_CHANGED")
    raw = b.read_bytes(b.safe_path(root,directory.relative_to(root)/"manifest.json"),MAX_MANIFEST)
    if b.digest(raw)!=expected:
        raise ValueError("MANIFEST_CHANGED")
    m=b.parse_json(raw)
    ident={"job_id":key,"responses":m["quality"]["chunks"],"projection":"all_response_gaps_planned_windows_v3"}
    eid=b.digest(b.json_bytes(ident))
    if (m["schema"]!="av_manual_bundle_v1" or b.json_bytes(m)!=raw
            or m["export_sha256"]!=eid or directory.name!=eid[:20]
            or m["status"] not in ("MANUAL_EXPORT_REVIEW_REQUIRED","MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED")):
        raise ValueError("EXPORT_IDENTITY_MISMATCH")
    return root,directory,m,raw

def read_artifact(root, directory, key, expected, identifier):
    if not HEX.fullmatch(identifier):
        raise KeyError("ARTIFACT_MISSING")
    root,directory,m,raw=bound_manifest(root,directory,key,expected)
    entries={**m["artifacts"],"manifest.json":{"size_bytes":len(raw),"sha256":expected}}
    names=[n for n in entries if artifact_id(n)==identifier]
    if len(names)!=1:
        raise KeyError("ARTIFACT_MISSING")
    name=names[0]
    path=PurePosixPath(name)
    if (path.is_absolute() or path.as_posix()!=name or not path.parts
            or any(x in (".","..") for x in path.parts)
            or chr(92) in name or ":" in name):
        raise ValueError("UNSAFE_ARTIFACT_NAME")
    meta=entries[name]
    if type(meta["size_bytes"]) is not int or not 0<=meta["size_bytes"]<=VIEW_LIMIT:
        raise OverflowError("ARTIFACT_TOO_LARGE")
    data=b.read_bytes(b.safe_path(root,directory.relative_to(root)/name),VIEW_LIMIT)
    if len(data)!=meta["size_bytes"] or b.digest(data)!=meta["sha256"]:
        raise ValueError("ARTIFACT_CHANGED")
    return name,data

def png_valid(raw):
    """Check PNG framing, CRC, IHDR and reasonable dimensions without decoding."""
    import struct,zlib
    if raw[:8]!=bytes((137,80,78,71,13,10,26,10)):
        return False
    pos=8
    first=True
    seen_data=False
    while pos+12<=len(raw):
        length,kind=struct.unpack_from(">I4s",raw,pos)
        end=pos+12+length
        if end>len(raw):
            return False
        if zlib.crc32(memoryview(raw)[pos+4:end-4])!=struct.unpack_from(">I",raw,end-4)[0]:
            return False
        if first:
            if kind!=b"IHDR" or length!=13:
                return False
            w,h,depth,color,compression,filtr,interlace=struct.unpack_from(">IIBBBBB",raw,pos+8)
            if (not 0<w<=16384 or not 0<h<=16384 or w*h>32_000_000
                    or depth not in (1,2,4,8,16) or color not in (0,2,3,4,6)
                    or compression or filtr or interlace not in (0,1)):
                return False
            first=False
        elif kind==b"IHDR":
            return False
        if kind==b"IDAT":
            seen_data=True
        if kind==b"IEND":
            return length==0 and end==len(raw) and seen_data
        pos=end
    return False

def artifact_listing(root,directory,key,expected):
    m,digest=verify(root,directory,key)
    if digest!=expected:
        raise ValueError("MANIFEST_CHANGED")
    root,directory,m,raw=bound_manifest(root,directory,key,expected)
    entries={**m["artifacts"],"manifest.json":{"size_bytes":len(raw),"sha256":digest}}
    frames={}
    if "visual-index.json" in entries and entries["visual-index.json"]["size_bytes"]<=VIEW_LIMIT:
        _,index=read_artifact(root,directory,key,expected,artifact_id("visual-index.json"))
        for row in b.parse_json(index).get("frames",[]):
            name=row.get("path")
            if (name in entries and row.get("sha256")==entries[name]["sha256"]
                    and type(row.get("requested_time_ms")) is int and row["requested_time_ms"]>=0):
                frames[name]=row["requested_time_ms"]
    items=[]
    for name,meta in sorted(entries.items()):
        category=artifact_category(name)
        bounded=meta["size_bytes"]<=VIEW_LIMIT
        items.append(dict(artifact_id=artifact_id(name),name=name,category=category,
                          size_bytes=meta["size_bytes"],sha256=meta["sha256"],
                          preview_supported=bounded and (category=="visual" or name.endswith((".json",".csv",".txt",".md"))),
                          download_supported=bounded,requested_time_ms=frames.get(name),
                          actual_frame_time_verified=False if name in frames else None))
    title=None
    if entries["source.json"]["size_bytes"]<=VIEW_LIMIT:
        _,source=read_artifact(root,directory,key,expected,artifact_id("source.json"))
        candidate=b.parse_json(source).get("title")
        if isinstance(candidate,str) and 0<len(candidate)<=300:
            title=candidate
    return dict(manifest_sha256=digest,artifact_count=len(m["artifacts"]),items=items,title=title)
