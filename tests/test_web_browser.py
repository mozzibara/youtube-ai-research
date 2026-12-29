"""Real Chromium, local synthetic ASGI responses; no live worker/network."""
import os
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

REQUIRED = os.environ.get("YTR_BROWSER_REQUIRED") == "1"
try:
    from fastapi.testclient import TestClient
    from playwright.sync_api import sync_playwright, expect
    from ytresearch.web.app import create_app
    AVAILABLE = True
except ImportError:
    if REQUIRED:
        raise
    AVAILABLE = False

from ytresearch import research_batch as b
from ytresearch.web.config import Config
from ytresearch.web.db import Store
from ytresearch.web import archive

def png():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind+data))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))
            + chunk(b"IDAT",zlib.compress(b"\0\x20\x40\x80"))
            + chunk(b"IEND",b""))

@unittest.skipUnless(AVAILABLE,"optional browser test dependencies not installed")
class BrowserUXTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p=Path(tmp.name).resolve()
        data=p/"data";data.mkdir()
        for n in ("local","archives","source"):
            (data/n).mkdir()
        self.cfg=Config(data,p,p,p,"owner@example.com","https://ytr.example.ts.net",
                        live_enabled=True,gate0_accepted=True,paid_credits_off_verified=True,
                        exclusive_account_verified=True,quota_group="Gemini Models",
                        runtime_profile="low_memory_v1",max_duration_s=300,max_attempts=1,
                        queue_limit=1,media_retention="export_only")
        self.store=Store(self.cfg.db)
        self.query=Mock(side_effect=AssertionError("provider query forbidden"))
        self.client=TestClient(create_app(self.cfg,self.store,self.query),
                               base_url=self.cfg.origin,client=("127.0.0.1",50000))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)
        self.requests=[]
        self.external=[]
        self.errors=[]
        self.route_errors=[]
        self.pw=sync_playwright().start()
        self.addCleanup(self.pw.stop)
        try:
            self.browser=self.pw.chromium.launch(headless=True)
        except Exception:
            if REQUIRED:
                raise
            self.skipTest("Chromium not installed; CI requires it")
        self.addCleanup(self.browser.close)
        self.context=self.browser.new_context(viewport={"width":1440,"height":900},
                                              accept_downloads=True)
        self.addCleanup(self.context.close)
        self.context.route("**/*",self.route)
        self.page=self.context.new_page()
        self.page.on("pageerror",lambda error:self.errors.append(str(error)))
        self.addCleanup(self.assert_clean)
        now=datetime.now(timezone.utc)
        self.snap={"status":"OBSERVED","captured_at":now.isoformat(),"buckets":[
            {"group":"Gemini Models","window":window,"remaining_fraction":0.75,
             "reset_time":(now+timedelta(hours=4)).isoformat()} for window in ("weekly","5h")],
            "raw_sha256":"a"*64,"raw_bytes":12}
        self.store.snapshot(None,"MANUAL_REFRESH",self.snap)
        self.old=self.fixture()

    def assert_clean(self):
        self.assertEqual(self.errors,[])
        self.assertEqual(self.route_errors,[])
        self.assertEqual(self.external,[])
        self.query.assert_not_called()

    def route(self, route):
        req=route.request
        target=urlsplit(req.url)
        if target.scheme!="https" or target.netloc!="ytr.example.ts.net":
            self.external.append(req.url)
            route.abort()
            return
        self.requests.append((req.method,target.path))
        try:
            headers=req.all_headers()
            headers["tailscale-user-login"]=self.cfg.owner
            headers["host"]=target.netloc
            # All browser HTTP goes through the real FastAPI ASGI app. Only
            # the trusted test proxy identity is injected, not Origin/action.
            response=self.client.request(req.method,target.path+("?" + target.query if target.query else ""),
                                         headers=headers,content=req.post_data_buffer or b"")
            route.fulfill(status=response.status_code,headers=dict(response.headers),body=response.content)
        except Exception as exc:
            self.route_errors.append(str(exc))
            route.abort()

    def fixture(self):
        cfg=self.cfg
        job={"source":{"video_id":"Tst00000001","title":"Synthetic 연구 영상"}}
        key=b.digest(b.json_bytes(job))
        base=cfg.root/"av-manual"/key
        base.mkdir(parents=True)
        (base/"job.json").write_bytes(b.json_bytes(job))
        status="MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
        quality={"chunks":[],"duration_ms":1000,"frame_images":1,"status":status}
        eid=b.digest(b.json_bytes({"job_id":key,"responses":[],"projection":"all_response_gaps_planned_windows_v3"}))
        directory=base/"exports"/eid[:20]
        (directory/"images").mkdir(parents=True)
        name="images/0001-0001.png"
        image=png()
        files={"source.json":b.json_bytes(job["source"]),"quality.json":b.json_bytes(quality),
               "timeline.json":b.json_bytes({"events":[{"type":"SPEECH","state":"MISSING","start_ms":500,"end_ms":1000}]}),
               "report.md":"# 합성 보고서\n<script>window.untrustedExecuted=true</script>\n## 검토\n문서 후보".encode(),
               "transcript.txt":"[0-500] 연구 후보\n[500-1000] [MISSING]\n".encode(),
               "slide.json":b.json_bytes([{"start_ms":0,"end_ms":500,"values":["synthetic slide"]}]),
               "visual-index.json":b.json_bytes({"frames":[{"path":name,"sha256":b.digest(image),
                    "requested_time_ms":0,"actual_frame_time_verified":False}]}),
               name:image}
        for n,raw in files.items():
            (directory/n).write_bytes(raw)
        manifest={"schema":"av_manual_bundle_v1","export_sha256":eid,"status":status,
                  "quality":quality,"artifacts":{n:{"size_bytes":len(raw),"sha256":b.digest(raw)} for n,raw in files.items()}}
        (directory/"manifest.json").write_bytes(b.json_bytes(manifest))
        export=archive.package(cfg.root,directory,key,cfg.archives)
        j,_=self.store.submit("Tst00000001","https://youtu.be/Tst00000001",1)
        result={"export":export,"usage":{"before":None,"after":None,"observed_delta":[],
                  "program_prompt_attempts":0,"program_prompt_frames_written":0,
                  "provider_model_requests":None,"exact_job_consumption":None},
                  "actual_accuracy_verified":False,"release":"HOLD"}
        self.store.update(j["id"],"QUEUED_PREPARE","REVIEW_REQUIRED",result=result,ytr_job_id=key)
        self.directory=directory
        return self.store.get(j["id"])

    def goto(self,path):
        self.page.goto(self.cfg.origin+path)
        expect(self.page.locator("#connection")).to_have_text("API 연결 정상")

    def test_dashboard_theme_font_responsive_and_consent(self):
        p=self.page
        self.goto("/")
        expect(p.locator("#quota")).to_contain_text("75.00%")
        expect(p.locator("#jobs")).to_contain_text("Tst00000001")
        expect(p.locator("#limits")).to_contain_text("5분 · 신규 청크 최대 1개")
        expect(p.locator("#limits")).not_to_contain_text("30분")
        expect(p.locator("#prepare")).to_be_enabled()
        self.assertEqual(p.evaluate("document.fonts.load('400 14px \"Pretendard Variable\"').then(f=>f.length)"),1)
        self.assertTrue(p.evaluate("document.fonts.check('400 14px \"Pretendard Variable\"','영상 연구')"))
        p.locator("#settings-open").click()
        p.locator("#theme").select_option("dark")
        expect(p.locator("html")).to_have_attribute("data-theme","dark")
        p.locator("#density").select_option("compact")
        p.locator("#timezone").select_option("UTC")
        p.locator("[data-close=settings-dialog]").click()
        p.reload()
        expect(p.locator("html")).to_have_attribute("data-theme","dark")
        expect(p.locator("html")).to_have_attribute("data-density","compact")
        for width in (360,768,1440):
            p.set_viewport_size({"width":width,"height":900})
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=window.innerWidth"))
        p.locator("#url").fill("https://youtu.be/Tst00000002")
        p.locator("#prepare").click()
        self.assertFalse(any(method=="POST" for method,_ in self.requests))
        p.locator("#consent").check()
        p.locator("#prepare").click()
        p.wait_for_url("**/jobs/*")
        expect(p.locator("#state")).to_have_text("준비 대기")
        self.assertEqual(sum(method=="POST" and path=="/api/v1/jobs" for method,path in self.requests),1)
        self.assertFalse(any(method=="POST" and path.endswith("/approve") for method,path in self.requests))
        self.assertFalse(any(method=="POST" and path.endswith("/usage/refresh") for method,path in self.requests))

    def test_exact_plan_changed_and_explicit_approval(self):
        j,_=self.store.submit("Tst00000002","https://youtu.be/Tst00000002",1)
        key=j["id"]
        plan={"indices":[1],"duration_ms":1000,"model_requested":"Carbon","effort_requested":"High",
              "chunks":[{"index":1,"start_ms":0,"end_ms":1000,"media_size_bytes":1200}]}
        digest=b.digest(b.json_bytes(plan))
        self.store.update(key,"QUEUED_PREPARE","WAITING_APPROVAL",plan=plan,plan_sha256=digest)
        self.goto("/jobs/"+key)
        p=self.page
        expect(p.locator("#state")).to_have_text("실행 승인 대기")
        expect(p.locator("#approve")).to_be_disabled()
        p.locator("#agy-consent").check()
        expect(p.locator("#approve")).to_be_disabled()
        p.locator("#credits-consent").check()
        expect(p.locator("#approve")).to_be_enabled()
        newer={**plan,"duration_ms":1200}
        new_digest=b.digest(b.json_bytes(newer))
        self.store.update(key,"WAITING_APPROVAL","WAITING_APPROVAL",plan=newer,plan_sha256=new_digest)
        p.locator("#approve").click()
        expect(p.locator("#agy-consent")).not_to_be_checked()
        expect(p.locator("#approve")).to_be_disabled()
        self.assertFalse(any(method=="POST" and path.endswith("/approve") for method,path in self.requests))
        p.locator("#agy-consent").check()
        p.locator("#credits-consent").check()
        p.once("dialog",lambda dialog:dialog.accept())
        p.locator("#approve").click()
        expect(p.locator("#state")).to_have_text("AGY 실행 대기")
        self.assertEqual(self.store.get(key)["state"],"QUEUED_RUN")
        self.assertEqual(self.store.get(key)["attempts"],0)
        self.assertEqual(sum(method=="POST" and path.endswith("/approve") for method,path in self.requests),1)

    def test_history_and_result_tabs_artifact_download(self):
        p=self.page
        self.goto("/jobs")
        expect(p.locator("#jobs")).to_contain_text("Tst00000001")
        p.locator("#search").fill("absent")
        p.locator("#history-filter button").click()
        expect(p.locator("#jobs")).to_contain_text("표시할 작업이 없습니다")
        p.locator("#search").fill("Tst00000001")
        p.locator("#history-filter button").click()
        expect(p.locator("#jobs")).to_contain_text("Tst00000001")
        p.locator(".job-title-link").click()
        expect(p.locator("#metrics")).to_contain_text("1.000초")
        p.locator("#tab-speech").click()
        expect(p.locator("#transcript")).to_contain_text("연구 후보")
        p.locator("#speech-search").fill("MISSING")
        expect(p.locator("#transcript")).to_contain_text("[MISSING]")
        expect(p.locator("#transcript")).not_to_contain_text("연구 후보")
        p.locator("#tab-report").click()
        expect(p.locator("#report")).to_contain_text("<script>")
        self.assertIsNone(p.evaluate("window.untrustedExecuted"))
        p.locator("#tab-visual").click()
        img=p.locator("#gallery img")
        expect(img).to_be_visible()
        img.click()
        expect(p.locator("#image-dialog")).to_be_visible()
        p.locator("[data-close=image-dialog]").click()
        p.locator("#tab-structure").click()
        expect(p.locator("#structure-text")).to_contain_text("synthetic slide")
        p.locator("#tab-files").click()
        expect(p.locator("#file-integrity")).to_contain_text("목록 검증 완료")
        p.locator("#file-search").fill("transcript.txt")
        expect(p.locator("#files")).to_contain_text("transcript.txt")
        with p.expect_download() as got:
            p.locator("#files").get_by_role("link",name="저장").click()
        self.assertEqual(Path(got.value.path()).read_bytes(),(self.directory/"transcript.txt").read_bytes())
        p.locator("#tab-files").focus()
        p.keyboard.press("ArrowRight")
        expect(p.locator("#tab-overview")).to_have_attribute("aria-selected","true")
        self.assertFalse(any(method=="POST" for method,_ in self.requests))

    def test_failed_submit_is_visible_no_replay(self):
        self.store.submit("Tst00000002","https://youtu.be/Tst00000002",1)
        self.goto("/")
        p=self.page
        expect(p.locator("#prepare")).to_be_enabled()
        p.locator("#url").fill("https://youtu.be/Tst00000003")
        p.locator("#consent").check()
        p.locator("#prepare").click()
        expect(p.locator("#message")).to_contain_text("대기열 한도")
        expect(p.locator("#prepare")).to_be_enabled()
        self.assertEqual(sum(method=="POST" and path=="/api/v1/jobs" for method,path in self.requests),1)

    def test_theme_contrast_core_text(self):
        def lum(h):
            rgb=[int(h[i:i+2],16)/255 for i in (1,3,5)]
            rgb=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in rgb]
            return sum(a*b for a,b in zip(rgb,(.2126,.7152,.0722)))
        self.goto("/")
        p=self.page
        for mode in ("light","dark"):
            p.locator("#settings-open").click()
            p.locator("#theme").select_option(mode)
            p.locator("[data-close=settings-dialog]").click()
            values=p.evaluate("""() => { const s=getComputedStyle(document.documentElement);
                return Object.fromEntries(['--text','--muted','--surface','--bg','--soft','--primary','--primary-on']
                    .map(k=>[k,s.getPropertyValue(k).trim()])); }""")
            for fg,bg in (("--text","--surface"),("--muted","--surface"),("--text","--bg"),
                          ("--muted","--soft"),("--primary-on","--primary"),("--primary","--surface")):
                a,c=sorted((lum(values[fg]),lum(values[bg])))
                self.assertGreaterEqual((c+.05)/(a+.05),4.5,(mode,fg,bg))
