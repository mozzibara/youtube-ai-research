"""Owner-only Web UI and REST API. No long-running extraction in HTTP."""
from pathlib import Path
from urllib.parse import urlsplit, quote
import hmac
import os
import re

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, StrictBool, StrictInt, StrictStr
from ytresearch import research_batch as b
from . import archive, usage
from .config import load
from .db import Store, Conflict
from .engine import normalize

class Submit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: StrictStr
    confirm_download: StrictBool

class Approve(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan_sha256: StrictStr
    chunk_indices: list[StrictInt]
    max_new_attempts: StrictInt
    confirm_agy_execution: StrictBool

def fail(status, code):
    raise HTTPException(status, detail={"code": code})

def create_app(cfg=None, store=None, query=usage.query):
    cfg = cfg or load()
    proxy_secret = None
    if cfg.access_mode == "public_domain":
        # Keep the secret in the middleware closure, not the environment
        # inherited by subsequent AGY usage-query child processes.
        proxy_secret = os.environ.pop("YTR_PROXY_SECRET", "")
        if not re.fullmatch(r"[0-9a-f]{64}", proxy_secret):
            raise ValueError("PRIVATE_PROXY_SECRET_REQUIRED")
    store = store or Store(cfg.db)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    here = Path(__file__).parent
    templates = Jinja2Templates(directory=str(here / "templates"))
    app.mount("/static", StaticFiles(directory=str(here / "static")), name="static")

    @app.middleware("http")
    async def access(request, call_next):
        # Uvicorn with --fd on a Unix socket has no IP peer in ASGI scope.
        # A private proxy secret is required in addition to socket permissions.
        def one(name, expected):
            values = request.headers.getlist(name)
            return len(values) == 1 and hmac.compare_digest(values[0].encode(), expected.encode())
        if cfg.access_mode == "public_domain":
            trusted = (request.scope.get("client") is None
                       and not request.headers.getlist("tailscale-user-login")
                       and one("x-ytr-owner", cfg.owner)
                       and one("x-ytr-proxy-secret", proxy_secret))
        else:
            trusted = (cfg.access_mode == "tailscale" and request.client is not None
                       and request.client.host in ("127.0.0.1", "::1")
                       and one("tailscale-user-login", cfg.owner))
        if not trusted or not one("host", urlsplit(cfg.origin).netloc):
            return JSONResponse({"detail":{"code":"ACCESS_DENIED"}}, status_code=403)
        if request.method not in ("GET","HEAD") and (
                not one("origin", cfg.origin)
                or not one("x-ytr-action", "1")):
            return JSONResponse({"detail":{"code":"CSRF_REJECTED"}}, status_code=403)
        result = await call_next(request)
        result.headers["Cache-Control"] = "no-store"
        result.headers["X-Content-Type-Options"] = "nosniff"
        result.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        return result

    @app.exception_handler(Conflict)
    async def conflict(request, exc):
        code = str(exc)
        return JSONResponse({"detail":{"code":code}}, status_code=429 if code=="QUEUE_FULL" else 409)

    def job(key):
        j = store.get(key)
        if j is None:
            fail(404,"JOB_NOT_FOUND")
        return j

    def result_for(key):
        j = job(key)
        if j["result"] is None:
            fail(409,"RESULT_NOT_AVAILABLE")
        return j

    def public(j):
        # Plan contains hashes, indices and duration, not filesystem paths.
        return {**j, "download_available": j["result"] is not None,
                "provider_model_requests": None,
                "reserved_dispatches": j["attempts"],
                "verified_prompt_frames": j["frames"]}

    @app.get("/", response_class=HTMLResponse)
    def dashboard(request: Request):
        return templates.TemplateResponse(request=request, name="dashboard.html", context={**limits(), "page":"dashboard", "low_memory":cfg.low_memory})

    @app.get("/jobs", response_class=HTMLResponse)
    def history(request: Request):
        return templates.TemplateResponse(request=request, name="jobs.html", context={"page":"history"})

    @app.get("/jobs/{key}", response_class=HTMLResponse)
    def detail(request: Request, key: str):
        job(key)
        return templates.TemplateResponse(request=request, name="job.html", context={"job_id":key,"page":"detail"})

    def limits():
        return dict(runtime_profile=cfg.runtime_profile,max_duration_s=cfg.max_duration_s,
                    max_attempts=cfg.max_attempts,queue_limit=cfg.queue_limit,
                    max_height=1080,source_limit_bytes=512*1024**2 if cfg.low_memory else None,
                    acceptance_video_id=cfg.acceptance_video_id,media_retention=cfg.media_retention,
                    paid_credits_off_attested=cfg.paid_credits_off_verified,quota_group=cfg.quota_group,
                    model_requested="Carbon",effort_requested="High",ocr=False,asr=False)

    @app.get("/api/v1/health")
    def health():
        try:
            cfg.require_live()
            enabled = True
        except ValueError:
            enabled = False
        return {"status":"OBSERVED_CONFIG_ONLY", "live_config_enabled":enabled,
                "operator_gate0_attestation":cfg.gate0_accepted, "limits":limits()}

    @app.get("/api/v1/usage")
    def get_usage():
        value = store.latest_usage()
        age=None if not value else (usage.timestamp(usage.now())-usage.timestamp(value["captured_at"])).total_seconds()
        return {"snapshot":value, "status":"UNKNOWN" if value is None else
                "OBSERVED" if 0<=age<=60 else "STALE", "age_seconds":age}

    @app.post("/api/v1/usage/refresh")
    def refresh():
        try:
            cfg.require_live()
            value = query(cfg)
            store.snapshot(None,"MANUAL_REFRESH",value)
        except Exception:
            fail(503,"USAGE_UNAVAILABLE")
        return value

    @app.post("/api/v1/jobs", status_code=202)
    def submit(body: Submit, response: Response):
        if not body.confirm_download:
            fail(400,"DOWNLOAD_CONSENT_REQUIRED")
        try:
            vid,url = normalize(body.url)
        except (ValueError, TypeError):
            fail(400,"UNSUPPORTED_URL")
        if cfg.acceptance_video_id and vid != cfg.acceptance_video_id:
            fail(409,"ACCEPTANCE_VIDEO_ONLY")
        j,reused = store.submit(vid,url,cfg.queue_limit)
        if reused:
            response.status_code=200
        return {"id":j["id"],"state":j["state"],"reused":reused,
                "agy_execution_authorized":False}

    @app.get("/api/v1/jobs")
    def jobs(limit: int=50, offset: int=0, q: str="", state: str="", sort: str="created_desc"):
        if not 1 <= limit <= 100 or not 0 <= offset <= 100000:
            fail(400,"INVALID_PAGE")
        try:
            rows=store.search(limit,offset,q,state,sort) if q or state or sort!="created_desc" else store.list(limit,offset)
        except ValueError:
            fail(400,"INVALID_HISTORY_FILTER")
        return [public(j) for j in rows]

    @app.get("/api/v1/jobs/{key}")
    def status(key: str):
        return public(job(key))

    @app.post("/api/v1/jobs/{key}/approve")
    def approve(key: str, body: Approve):
        job(key)
        if not body.confirm_agy_execution or not 1 <= body.max_new_attempts <= cfg.max_attempts:
            fail(400,"AGY_CONSENT_REQUIRED")
        try:
            cfg.require_live()
        except ValueError:
            fail(503,"GATE0_OR_OPERATION_DISABLED")
        store.approve(key,body.plan_sha256,body.chunk_indices,body.max_new_attempts)
        return {"id":key,"state":store.get(key)["state"]}

    @app.post("/api/v1/jobs/{key}/cancel")
    def cancel(key: str):
        job(key)
        store.cancel(key)
        return {"state":"CANCELLED"}

    @app.get("/api/v1/jobs/{key}/result")
    def result(key: str):
        return result_for(key)["result"]

    def checked_export(key):
        j = result_for(key)
        a = j["result"]["export"]
        try:
            directory = b.safe_path(cfg.root, Path("av-manual") / j["ytr_job_id"] / "exports" / a["export_id"])
            m,digest = archive.verify(cfg.root,directory,j["ytr_job_id"])
            if digest != a["manifest_sha256"]:
                raise ValueError("MANIFEST_CHANGED")
            return j,directory,m,digest
        except Exception:
            fail(409,"EXPORT_INTEGRITY_BLOCKED")

    def preview(key,name):
        _,directory,m,_ = checked_export(key)
        if name not in m["artifacts"]:
            fail(404,"ARTIFACT_MISSING")
        return PlainTextResponse(b.read_bytes(b.safe_path(cfg.root,directory.relative_to(cfg.root)/name),
                                             limit=16*1024*1024).decode("utf-8"))

    @app.get("/api/v1/jobs/{key}/report")
    def report(key: str):
        return preview(key,"report.md")

    @app.get("/api/v1/jobs/{key}/transcript")
    def transcript(key: str):
        return preview(key,"transcript.txt")

    @app.get("/api/v1/jobs/{key}/events")
    def events(key: str, limit: int=100, offset: int=0):
        job(key)
        try:
            return store.events(key,limit,offset)
        except ValueError:
            fail(400,"INVALID_PAGE")

    def artifact_context(key):
        j=result_for(key)
        a=j["result"]["export"]
        directory=b.safe_path(cfg.root,Path("av-manual")/j["ytr_job_id"]/"exports"/a["export_id"])
        return j,directory,a["manifest_sha256"]

    @app.get("/api/v1/jobs/{key}/artifacts")
    def artifacts(key: str):
        try:
            j,directory,digest=artifact_context(key)
            return archive.artifact_listing(cfg.root,directory,j["ytr_job_id"],digest)
        except HTTPException:
            raise
        except Exception:
            fail(409,"EXPORT_INTEGRITY_BLOCKED")

    @app.get("/api/v1/jobs/{key}/artifacts/{identifier}")
    def artifact(key: str, identifier: str, download: bool=False):
        try:
            j,directory,digest=artifact_context(key)
            name,raw=archive.read_artifact(cfg.root,directory,j["ytr_job_id"],digest,identifier)
        except HTTPException:
            raise
        except KeyError:
            fail(404,"ARTIFACT_MISSING")
        except OverflowError:
            fail(413,"ARTIFACT_TOO_LARGE")
        except Exception:
            fail(409,"EXPORT_INTEGRITY_BLOCKED")
        if not download:
            if name.startswith("images/") and name.endswith(".png"):
                if not archive.png_valid(raw):
                    fail(409,"INVALID_PNG")
                return Response(raw,media_type="image/png")
            if name.endswith((".json",".csv",".txt",".md")):
                try:
                    return PlainTextResponse(raw.decode("utf-8"))
                except UnicodeError:
                    fail(409,"INVALID_TEXT")
            fail(415,"PREVIEW_UNSUPPORTED")
        return Response(raw,media_type="application/octet-stream",
                        headers={"Content-Disposition":"attachment; filename*=UTF-8''"+quote(Path(name).name,safe="")})

    @app.get("/api/v1/jobs/{key}/download")
    def download(key: str):
        j,_,m,digest = checked_export(key)
        a = j["result"]["export"]
        try:
            target = b.safe_path(cfg.archives,a["export_id"]+".zip")
            if target.stat().st_size != a["size_bytes"] or b.sha(target)!=a["zip_sha256"]:
                raise ValueError("ZIP_CHANGED")
            archive.verify_zip(target,m,digest)
        except Exception:
            fail(409,"ZIP_INTEGRITY_BLOCKED")
        return FileResponse(target,media_type="application/zip",filename=target.name)

    return app
