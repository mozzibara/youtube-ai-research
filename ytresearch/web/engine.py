"""Adapter for the frozen CI429 CLI. No direct provider transport."""
import json
from contextlib import contextmanager
import stat
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import parse_qs, urlsplit
from ytresearch import research_batch as b, av_acquire as acquisition
from .config import PIN, TREE
from . import archive

HELD = {"513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201",
        "4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b"}
HEX = re.compile(r"[0-9a-f]{64}\Z")
VID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
# Only a guard against a hang: 30 minutes of video take hours on a small host.
# Each download and each ffmpeg run has its own shorter limit.
PREPARE_TIMEOUT = 43200

def normalize(url):
    if not isinstance(url, str) or not 1 <= len(url) <= 2048:
        raise ValueError("UNSUPPORTED_URL")
    u = urlsplit(url.strip())
    if (u.scheme != "https" or u.username or u.password or u.port
            or u.hostname not in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be")):
        raise ValueError("UNSUPPORTED_URL")
    q = parse_qs(u.query, keep_blank_values=True)
    if "list" in q:
        raise ValueError("PLAYLIST_NOT_SUPPORTED")
    if u.hostname == "youtu.be":
        v = u.path.removeprefix("/")
    elif u.path == "/watch":
        v = q.get("v", [""])[0] if len(q.get("v", [])) == 1 else ""
    elif u.path.startswith("/shorts/"):
        v = u.path.removeprefix("/shorts/")
    else:
        raise ValueError("UNSUPPORTED_URL")
    if not VID.fullmatch(v):
        raise ValueError("UNSUPPORTED_VIDEO_ID")
    return v, "https://www.youtube.com/watch?v=" + v

# Execute inspection in the pinned code, not the Web interpreter.
INSPECT = """
import json,sys
sys.path.insert(0,sys.argv[1])
from ytresearch import av_product as p,av_source as s,research_batch as b
root,base,job,chunks=p.manual_load(sys.argv[2],sys.argv[4])
s.recheck(sys.argv[3],job["source"])
state=p.manual_status(root,sys.argv[4])
for c in state["chunks"]:
    media=b.safe_path(root,c["media"])
    prompt=b.safe_path(root,c["prompt"])
    raw=b.read_bytes(prompt)
    if (b.sha(media)!=c["media_sha256"] or media.stat().st_size!=c["media_size_bytes"]
        or b.digest(raw)!=c["prompt_sha256"]
        or media.stat().st_size>14800000
        or p.acp_request_upper_bytes(media,raw,media.stat().st_size)>20000000):
        raise ValueError("CHUNK_CHANGED")
print(json.dumps({"state":state,"source_sha256":job["source"]["visual"]["sha256"],
                  "video_id":job["source"]["video_id"]},ensure_ascii=True))
"""

PROBE = """
import json,sys
sys.path.insert(0,sys.argv[1])
from ytresearch import av_source as s
found=s.inspect(sys.argv[2],sys.argv[3],int(sys.argv[4]))
print(json.dumps({"sha256":found["sha256"],"size_bytes":found["size_bytes"],
                  "duration_ms":found["metadata"]["duration_ms"]}))
"""

@contextmanager
def prepare_stage(code):
    """No raw exceptions in Web preparation error records."""
    try:
        yield
    except acquisition.YouTubeInputError:
        raise
    except Exception as exc:
        # Only exact, stable existing codes; never echo exception text.
        value = str(exc)
        if value in ("AV_DOWNLOAD_FAILED_NO_REPLAY", "AV_DOWNLOAD_UNSEALED_NO_REPLAY"):
            code = "SOURCE_DOWNLOAD_FAILED"
        elif value in ("AV_DOWNLOAD_ID", "AV_DOWNLOAD_DURATION", "AV_DOWNLOAD_STREAM_OR_RESOLUTION",
                       "AV_DOWNLOAD_TIMELINE_MISMATCH", "AV_SOURCE_SIZE", "AV_SOURCE_RESOLUTION_LIMIT", "AV_STREAM_SELECTION_REQUIRED"):
            code = "SOURCE_VERIFY_FAILED"
        elif value == "AV_MANUAL_MEDIA_LIMIT_UNSATISFIED":
            code = "CHUNK_PREPARE_FAILED"
        elif value in ("DISK_SPACE_BLOCKED", "LOW_MEMORY_HEADROOM_BLOCKED", "EXISTING_JOB_REVIEW_REQUIRED"):
            code = value
        raise acquisition.YouTubeInputError(code) from None


def check_index(path):
    """Worker account must read, but never write, root-owned Index."""
    p = Path(path)
    try:
        st = p.lstat()
        if (not p.is_absolute() or p.resolve() != p or not stat.S_ISREG(st.st_mode)
                or st.st_uid != 0 or st.st_nlink != 1 or st.st_mode & 0o022
                or not os.access(p, os.R_OK) or os.access(p, os.W_OK)):
            raise acquisition.YouTubeInputError("ENGINE_INDEX_PERMISSION")
    except OSError:
        raise acquisition.YouTubeInputError("ENGINE_INDEX_PERMISSION") from None


class Engine:
    def __init__(self, cfg):
        self.cfg = cfg

    def invoke(self, args, *, timeout=30, auth_file=None, metadata=False, preparation_cli=False):
        # No shell, no user-supplied flags. Do not log raw provider output.
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
                   AGY_CLI_DISABLE_AUTO_UPDATE="true", GIT_OPTIONAL_LOCKS="0")
        env.pop("YTR_ENGINE_PROFILE",None)
        env.pop(acquisition.AUTH_PATH_ENV,None)
        env.pop("CREDENTIALS_DIRECTORY",None)
        env.pop("YTR_WEB_PREPARATION",None)
        if preparation_cli:
            env["YTR_WEB_PREPARATION"]="1"
        if auth_file is not None:
            acquisition.auth_arguments(auth_file)
            env[acquisition.AUTH_PATH_ENV]=auth_file
        if self.cfg.low_memory:
            env["YTR_ENGINE_PROFILE"]=self.cfg.runtime_profile
        try:
            cp = subprocess.run(args, cwd=self.cfg.engine, env=env, timeout=timeout,
                                capture_output=True, check=False)
        except subprocess.TimeoutExpired:
            if metadata:
                raise acquisition.YouTubeInputError("YOUTUBE_METADATA_TIMEOUT") from None
            raise
        if cp.returncode or len(cp.stdout) > 16 * 1024 * 1024:
            if preparation_cli and cp.returncode and len(cp.stdout) <= 65536:
                try:
                    report = json.loads(cp.stdout)
                    code = report.get("failure_code") if isinstance(report,dict) else None
                except (ValueError,UnicodeError):
                    code = None
                if isinstance(code,str) and code in acquisition.AUTH_ERRORS:
                    raise acquisition.YouTubeInputError(code)
                if code in ("AV_DOWNLOAD_FAILED_NO_REPLAY","AV_DOWNLOAD_UNSEALED_NO_REPLAY"):
                    raise acquisition.YouTubeInputError("SOURCE_DOWNLOAD_FAILED")
                if code in ("AV_DOWNLOAD_ID","AV_DOWNLOAD_DURATION","AV_DOWNLOAD_STREAM_OR_RESOLUTION",
                            "AV_DOWNLOAD_TIMELINE_MISMATCH","AV_SOURCE_SIZE","AV_SOURCE_RESOLUTION_LIMIT","AV_STREAM_SELECTION_REQUIRED"):
                    raise acquisition.YouTubeInputError("SOURCE_VERIFY_FAILED")
                if code == "AV_MANUAL_MEDIA_LIMIT_UNSATISFIED":
                    raise acquisition.YouTubeInputError("CHUNK_PREPARE_FAILED")
            if metadata:
                code = (acquisition.metadata_error(cp.stderr) if cp.returncode
                        else "YOUTUBE_METADATA_RESPONSE_INVALID")
                raise acquisition.YouTubeInputError(code)
            raise ValueError("ENGINE_COMMAND_FAILED")
        try:
            return cp.stdout.decode("utf-8", "strict")
        except UnicodeError:
            if metadata:
                raise acquisition.YouTubeInputError("YOUTUBE_METADATA_RESPONSE_INVALID") from None
            raise

    def pin(self):
        git = shutil.which("git")
        if not git:
            raise ValueError("GIT_REQUIRED")
        def run(*args):
            return self.invoke([git, "-C", str(self.cfg.engine), *args]).strip()
        if self.cfg.low_memory:
            check_index(run("rev-parse","--path-format=absolute","--git-path","index"))
        if (run("rev-parse", "HEAD") != self.cfg.execution_pin or run("rev-parse", "HEAD^{tree}") != self.cfg.execution_tree
                or run("status", "--porcelain", "--untracked-files=all")):
            raise ValueError("ENGINE_PIN_OR_CLEANNESS")
        native = shutil.which("agy")
        if not native or Path(native).resolve() != self.cfg.agy.resolve():
            raise ValueError("AGY_PATH_MISMATCH")

    def cli(self, *args, timeout=30, auth_file=None, preparation_cli=False):
        self.pin()
        # Isolated imports from the selected worktree. No untrusted PYTHONPATH.
        entry = ("import sys;sys.path.insert(0,sys.argv.pop(1));"
                 "from runpy import run_module;run_module('ytresearch',run_name='__main__')")
        result = json.loads(self.invoke([str(self.cfg.python), "-I", "-B", "-X", "utf8",
                        "-c", entry, str(self.cfg.engine), *args], timeout=timeout,
                        **({"auth_file":auth_file} if auth_file is not None else {}),
                        **({"preparation_cli":True} if preparation_cli else {})))
        if result["status"] in ("BLOCKED", "LOCAL_STOPPED_OR_BLOCKED"):
            raise ValueError("ENGINE_BLOCKED")
        return result

    def inspect(self, key):
        if not HEX.fullmatch(key):
            raise ValueError("INVALID_JOB_ID")
        self.pin()
        return json.loads(self.invoke([str(self.cfg.python), "-I", "-B", "-X", "utf8",
                    "-c", INSPECT, str(self.cfg.engine), str(self.cfg.root),
                    str(self.cfg.source), key], timeout=600))

    def existing(self, video=None, digest=None):
        # Never create a second identity to evade an existing attempt. An
        # uploaded file is matched by its bytes, whatever its earlier source.
        base = b.safe_path(self.cfg.root, "av-manual")
        matches = []
        if base.exists():
            for folder in base.iterdir():
                if not HEX.fullmatch(folder.name):
                    raise ValueError("UNEXPECTED_JOB_PATH")
                p = b.safe_path(self.cfg.root, folder.relative_to(self.cfg.root) / "job.json")
                raw = b.read_bytes(p)
                doc = b.parse_json(raw)
                if b.digest(raw) != folder.name:
                    raise ValueError("EXISTING_JOB_IDENTITY_CHANGED")
                source = doc["source"]
                if digest is not None:
                    if (source.get("visual") or {}).get("sha256") != digest:
                        continue
                    # Local encoding makes no request; it may simply run again.
                    incoming = folder / "incoming"
                    if (source.get("kind") == "LOCAL_MP4" and not (folder / "acp").exists()
                            and not (folder / "exports").exists()
                            and not (incoming.exists() and any(incoming.iterdir()))):
                        continue
                    matches.append(folder)
                elif source["video_id"] == video:
                    matches.append(folder)
        if not matches:
            return None
        # Reuse exactly one already verified ordinary export. Other old jobs
        # stay blocked; do not silently generate an export or replay them.
        candidates = []
        for folder in matches:
            exports = b.safe_path(self.cfg.root, folder.relative_to(self.cfg.root) / "exports")
            if exports.exists():
                for d in exports.iterdir():
                    if not re.fullmatch(r"[0-9a-f]{20}", d.name):
                        raise ValueError("UNEXPECTED_EXPORT_PATH")
                    try:
                        manifest = archive.verify(self.cfg.root, d, folder.name)[0]
                    except (ValueError, KeyError, OSError):
                        continue
                    candidates.append((folder.name, d, manifest))
        if len(candidates) > 1 and len({name for name, _, _ in candidates}) == 1:
            # A continued job has one export per run. Take the fullest one.
            def filled(row):
                return sum(c["state"] in ("COMPLETE", "PARTIAL") for c in row[2]["quality"]["chunks"])
            best = max(map(filled, candidates))
            candidates = [row for row in candidates if filled(row) == best]
        if len(candidates) != 1:
            raise ValueError("EXISTING_JOB_REVIEW_REQUIRED")
        return candidates[0][:2]

    def disk_guard(self, *, source_on_disk=False):
        """Check the source, result and archive filesystems independently."""
        floor = 20 * 1024**3
        if self.cfg.runtime_profile == "low_memory_v2":
            # Clips and export, then the original and its temporary merge copy.
            floor += 1024**3 + (0 if source_on_disk else 2 * self.cfg.source_max_bytes)
        for root in (self.cfg.root, self.cfg.source, self.cfg.archives):
            if shutil.disk_usage(root).free < floor:
                raise ValueError("DISK_SPACE_BLOCKED")

    def low_resource_guard(self):
        if not self.cfg.low_memory:
            return
        mem={}
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith(("MemAvailable:","SwapFree:","SwapTotal:")):
                mem[line.split(":")[0]]=int(line.split()[1])*1024
        # Conservative admission checks, not measured runtime minima.
        if (mem.get("MemAvailable",0)<256*1024**2
                or mem.get("SwapFree",0)<1024**3
                or mem.get("SwapTotal",0)<4*1024**3-1024**2):
            raise ValueError("LOW_MEMORY_HEADROOM_BLOCKED")

    def prepare(self, video, url, stage=None):
        if normalize(url) != (video, url):
            raise ValueError("URL_CHANGED")
        with prepare_stage("PRECHECK_FAILED"):
            prior = self.existing(video)
        if prior:
            return {"existing": prior}
        self.cfg.require_live()
        # Local conditions come first: a failure here has sent no request.
        with prepare_stage("PRECHECK_FAILED"):
            self.low_resource_guard()
            self.disk_guard()
        with prepare_stage("PRECHECK_PIN_FAILED"):
            self.pin()
        # One explicit source mode for the entire preparation. No retry,
        # browser login or credential fallback on failure.
        with acquisition.youtube_auth_session(self.cfg.youtube_auth_mode) as auth_file:
            return self._prepare_url(video, url, auth_file, stage or (lambda name: None))

    def prepare_local(self, digest):
        """Prepare one uploaded MP4. No network and no invented video ID."""
        if not HEX.fullmatch(digest):
            raise ValueError("INVALID_DIGEST")
        with prepare_stage("PRECHECK_FAILED"):
            prior = self.existing(digest=digest)
        if prior:
            return {"existing": prior}
        self.cfg.require_live()
        with prepare_stage("PRECHECK_FAILED"):
            self.low_resource_guard()
            self.disk_guard(source_on_disk=True)
        with prepare_stage("PRECHECK_PIN_FAILED"):
            self.pin()
        name = "uploads/" + digest + ".mp4"
        with prepare_stage("SOURCE_VERIFY_FAILED"):
            found = json.loads(self.invoke([str(self.cfg.python), "-I", "-B", "-X", "utf8", "-c", PROBE,
                               str(self.cfg.engine), str(self.cfg.source), name,
                               str(self.cfg.source_max_bytes)], timeout=600))
            if found["sha256"] != digest or not 0 < found["size_bytes"] <= self.cfg.source_max_bytes:
                raise ValueError("UPLOAD_CHANGED")
        if found["duration_ms"] > self.cfg.max_duration_s * 1000:
            raise acquisition.YouTubeInputError("VIDEO_DURATION_LIMIT")
        with prepare_stage("CHUNK_PREPARE_FAILED"):
            result = self.cli("extract-video", "--local-media", name, "--agy-manual",
                              "--root", str(self.cfg.root), "--source-root", str(self.cfg.source),
                              timeout=PREPARE_TIMEOUT, preparation_cli=True)
        with prepare_stage("PLAN_REGISTER_FAILED"):
            plan = self.plan(result["job_id"], None, digest)
            if self.cfg.low_memory:
                from . import media_retention as retention
                retention.register_local(self.cfg, plan)
            return {"plan": plan, "plan_sha256": b.digest(b.json_bytes(plan))}

    def _prepare_url(self, video, url, auth_file, stage=lambda name: None):
        # Source acquisition only; no model dispatch. Use the same private
        # cookie jar for metadata and the one explicitly consented download.
        args = [str(self.cfg.python), "-I", "-B", "-m", "yt_dlp",
            "--ignore-config", "--no-plugin-dirs", "--no-cache-dir", "--no-playlist",
            "--skip-download", "--dump-single-json", "--no-warnings", "--socket-timeout", "30",
            *acquisition.auth_arguments(auth_file), url]
        stage("METADATA_REQUESTED")
        try:
            metadata = json.loads(self.invoke(args, timeout=90, metadata=True))
        except json.JSONDecodeError:
            raise acquisition.YouTubeInputError("YOUTUBE_METADATA_RESPONSE_INVALID") from None
        if not isinstance(metadata, dict):
            raise acquisition.YouTubeInputError("YOUTUBE_METADATA_RESPONSE_INVALID")
        duration = metadata.get("duration")
        if (metadata.get("id") != video or metadata.get("extractor_key") != "Youtube"
                or metadata.get("live_status") != "not_live"
                or metadata.get("_type", "video") != "video"
                or type(duration) not in (int, float) or not math.isfinite(duration)
                or duration <= 0):
            raise acquisition.YouTubeInputError("YOUTUBE_METADATA_CONTRACT_FAILED")
        if duration > self.cfg.max_duration_s:
            raise acquisition.YouTubeInputError("VIDEO_DURATION_LIMIT")
        title = metadata.get("title")
        title = title[:300] if isinstance(title, str) else None
        # The disk may have filled since the check before the metadata request.
        with prepare_stage("PRECHECK_FAILED"):
            self.disk_guard()
        with prepare_stage("ACQUISITION_PLAN_FAILED"):
            args = ["extract-video", url, "--agy-manual", "--root", str(self.cfg.root),
                    "--source-root", str(self.cfg.source)]
            if self.cfg.low_memory:
                from . import media_retention as retention
                old_acquisitions,old_jobs=retention.before_prepare(self.cfg,video)
                args.extend(["--max-height","1080","--max-bytes",str(self.cfg.source_max_bytes)])
            result = self.cli(*args, timeout=PREPARE_TIMEOUT, preparation_cli=True)
            if self.cfg.low_memory and result["status"]!="ACQUISITION_PLANNED_NO_NETWORK":
                raise ValueError("LOW_MEMORY_FRESH_ACQUISITION_REQUIRED")
            if result["status"] == "ACQUISITION_PLANNED_NO_NETWORK":
                key = result["acquisition_key"]
                if not HEX.fullmatch(key) or result["plan"]["video_id"] != video:
                    raise ValueError("ACQUISITION_PLAN_CHANGED")
                if self.cfg.low_memory:
                    retention.check_new_acquisition(self.cfg,key,old_acquisitions)
        if result["status"] == "ACQUISITION_PLANNED_NO_NETWORK":
            stage("DOWNLOAD_REQUESTED")
            with prepare_stage("SOURCE_DOWNLOAD_FAILED"):
                result = self.cli(*args, "--acquisition-key", key, "--confirm-download", timeout=PREPARE_TIMEOUT,
                                  preparation_cli=True,
                                  **({"auth_file":auth_file} if auth_file is not None else {}))
        with prepare_stage("PLAN_REGISTER_FAILED"):
            key = result["job_id"]
            if key in HELD:
                raise ValueError("HISTORICAL_JOB_HOLD")
            plan = self.plan(key, video)
            if self.cfg.low_memory:
                retention.register(self.cfg,plan,old_jobs,old_acquisitions)
            return {"plan": plan, "plan_sha256": b.digest(b.json_bytes(plan)), "title": title}

    def plan(self, key, video, digest=None):
        if key in HELD:
            raise ValueError("HISTORICAL_JOB_HOLD")
        checked = self.inspect(key)
        state = checked["state"]
        chunks = state["chunks"]
        if (checked["video_id"] != video or state["status"] == "MANUAL_PAUSED"
                or digest is not None and checked["source_sha256"] != digest
                or not 0 < state["duration_ms"] <= self.cfg.max_duration_s * 1000
                or not 1 <= len(chunks) <= self.cfg.max_attempts
                or any(c["state"] != "MISSING" or c["acp_attempt_exists"]
                       or c["format_recovery"] for c in chunks)):
            raise ValueError("PREPARED_JOB_REVIEW_REQUIRED")
        return {"job_id": key, "video_id": video, "source_sha256": checked["source_sha256"],
                "pin": self.cfg.execution_pin, "tree": self.cfg.execution_tree, "duration_ms": state["duration_ms"],
                "model_requested": "Carbon", "effort_requested": "High",
                "paid_credits_off_required": True,
                "indices": [c["index"] for c in chunks],
                "chunks": [self.binding(c) for c in chunks]}

    @staticmethod
    def binding(c):
        return {k: c[k] for k in ("index","start_ms","end_ms","media_sha256",
                                  "media_size_bytes","prompt_sha256","acp_request_upper_bytes")}

    def check_next(self, plan, index, completed, failed=()):
        """`failed` chunks were submitted before; they are never sent again."""
        self.cfg.require_live()
        self.low_resource_guard()
        if self.cfg.runtime_profile == "low_memory_v2":
            self.disk_guard(source_on_disk=True)
        checked = self.inspect(plan["job_id"])
        state = checked["state"]
        if (checked["source_sha256"] != plan["source_sha256"] or checked["video_id"] != plan["video_id"]
                or state["status"] == "MANUAL_PAUSED"
                or state["duration_ms"] != plan["duration_ms"]
                or [self.binding(c) for c in state["chunks"]] != plan["chunks"]
                or plan["pin"] != self.cfg.execution_pin or plan["tree"] != self.cfg.execution_tree):
            raise ValueError("APPROVED_PLAN_CHANGED")
        for c in state["chunks"]:
            if c["index"] in completed:
                if not self.captured(plan["job_id"], c):
                    raise ValueError("CAPTURE_CHANGED")
            elif c["index"] in failed:
                continue
            elif c["state"] != "MISSING" or c["acp_attempt_exists"] or c["format_recovery"]:
                raise ValueError("ATTEMPT_EXISTS_OR_INVALID")
        if index not in plan["indices"] or index in completed or index in failed:
            raise ValueError("CHUNK_NOT_APPROVED")

    def outcome(self, key, index):
        """What sealed evidence proves about one submission, never a guess."""
        try:
            c = next(x for x in self.inspect(key)["state"]["chunks"] if x["index"] == index)
            if not c["acp_attempt_exists"]:
                return "NOT_STARTED" if c["state"] == "MISSING" else "UNCERTAIN"
            cap = b.parse_json(b.read_bytes(b.safe_path(self.cfg.root, Path("av-manual") / key / "acp"
                                            / ("%04d" % index) / "capture.json")))
            if cap["owned_child_stopped"] is not True:
                return "UNCERTAIN"
            return "CAPTURED" if self.captured(key, c) else "FAILED"
        except Exception:
            return "UNCERTAIN"

    def captured(self, key, c):
        if (c["state"] not in ("PARTIAL","COMPLETE") or not c["acp_attempt_exists"]
                or c["format_recovery"] or not c["response_sha256"]):
            return False
        path = b.safe_path(self.cfg.root, Path("av-manual") / key / "acp"
                           / ("%04d" % c["index"]) / "capture.json")
        cap = b.parse_json(b.read_bytes(path))
        return (cap["status"] == "CAPTURED" and cap["response_state"] == c["state"]
                and cap["response_sha256"] == c["response_sha256"]
                and cap["prompt_frame_written"] is True and cap["owned_child_stopped"] is True
                and cap.get("format_recovery") is None)

    def run(self, plan, index, completed, failed=(), *, quota_guard):
        self.check_next(plan, index, completed, failed)
        quota_guard()
        result = self.cli("extract-resume", plan["job_id"], "--root", str(self.cfg.root),
                          "--source-root", str(self.cfg.source), "--agy-auto",
                          "--chunk-index", str(index), "--max-chunks", "1", timeout=2100)
        c = next(x for x in result["chunks"] if x["index"] == index)
        if (len(result["acp_attempts"]) != 1 or result["program_prompt_send_attempts"] != 1
                or result["program_prompt_frames_written"] != 1 or not self.captured(plan["job_id"], c)):
            raise ValueError("CAPTURE_REVIEW_REQUIRED")
        return 1

    def export(self, key, completed, failed=()):
        self.cfg.require_live()
        state = self.inspect(key)["state"]
        if (not completed or any(
                not self.captured(key,c) if c["index"] in completed else
                (c["state"]!="MISSING" or c["acp_attempt_exists"])
                for c in state["chunks"] if c["index"] not in failed)):
            raise ValueError("NO_VALID_CAPTURE_OR_UNCERTAIN_ATTEMPT")
        result = self.cli("extract-export", key, "--root", str(self.cfg.root),
                          "--source-root", str(self.cfg.source), timeout=3600)
        if result["job_id"] != key:
            raise ValueError("EXPORT_JOB_CHANGED")
        out = Path(result["output_path"])
        expected = b.safe_path(self.cfg.root, Path("av-manual") / key / "exports" / out.name)
        if out.resolve() != expected.resolve():
            raise ValueError("EXPORT_PATH_CHANGED")
        return expected
