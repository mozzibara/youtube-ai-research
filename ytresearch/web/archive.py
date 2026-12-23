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
                speech_missing_ms=sum(r["end_ms"]-r["start_ms"] for r in timeline
                                      if r["type"]=="SPEECH" and r["state"]=="MISSING"),
                visual_unobserved_ms=sum(r["end_ms"]-r["start_ms"] for r in timeline
                                         if r["type"]=="VISUAL_MISSING"),
                duration_ms=manifest["quality"]["duration_ms"], status=manifest["status"])
