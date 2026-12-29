import tempfile
from pathlib import Path
import unittest
try:
    from fastapi.testclient import TestClient
    from ytresearch.web.app import create_app
    WEB_AVAILABLE=True
except ImportError:
    WEB_AVAILABLE=False
from ytresearch.web.config import Config
from ytresearch.web.db import Store

@unittest.skipUnless(WEB_AVAILABLE,"optional Web test dependencies not installed")
class WebTests(unittest.TestCase):
    def test_dashboard_displays_actual_configured_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for profile, duration, attempts, expected in (
                ("standard", 1800, 6, "30분 · 신규 청크 최대 6개"),
                ("low_memory_v1", 300, 1, "5분 · 신규 청크 최대 1개"),
            ):
                with self.subTest(profile=profile):
                    cfg = Config(p,p,p,p,"owner@example.com","https://ytr.example.ts.net",
                                 runtime_profile=profile, max_duration_s=duration,
                                 max_attempts=attempts)
                    app = create_app(cfg, Store(p/"web.sqlite3"))
                    with TestClient(app,base_url=cfg.origin,client=("127.0.0.1",50000)) as c:
                        response = c.get("/",headers={"tailscale-user-login":cfg.owner})
                        self.assertEqual(response.status_code,200)
                        self.assertIn(expected,response.text)
                        if profile == "low_memory_v1":
                            self.assertIn("저메모리 프로파일 · 영상 비보존", response.text)
                            self.assertNotIn("30분", response.text)

    def test_owner_origin_and_no_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);cfg=Config(p,p,p,p,"owner@example.com","https://ytr.example.ts.net")
            store=Store(p/"web.sqlite3")
            app=create_app(cfg,store)
            with TestClient(app,base_url=cfg.origin,client=("127.0.0.1",50000)) as c:
                self.assertEqual(c.get("/api/v1/health").status_code,403)
                c.headers["tailscale-user-login"]=cfg.owner
                self.assertEqual(c.get("/").status_code,200)
                data={"url":"https://youtu.be/Tst00000001","confirm_download":True}
                self.assertEqual(c.post("/api/v1/jobs",json=data).status_code,403)
                c.headers.update({"origin":cfg.origin,"x-ytr-action":"1"})
                r=c.post("/api/v1/jobs",json=data)
                self.assertEqual(r.status_code,202)
                key=r.json()["id"]
                self.assertEqual(c.post("/api/v1/jobs",json=data).status_code,200)
                approval={"plan_sha256":"a"*64,"chunk_indices":[1],"max_new_attempts":1,"confirm_agy_execution":True}
                self.assertEqual(c.post("/api/v1/jobs/"+key+"/approve",json=approval).status_code,503)
                self.assertEqual(c.get("/api/v1/jobs/"+key+"/download").status_code,409)
                self.assertEqual(c.post("/api/v1/usage/refresh",json={}).status_code,503)
                self.assertEqual(c.post("/api/v1/jobs/"+key+"/cancel",json={}).status_code,200)

    def test_canonical_config_existing_result_and_verified_download(self):
        # Exercise the actual storage/lookup/preview/ZIP path end to end,
        # with a synthetic ordinary export and no engine subprocess.
        import json
        import os
        import sys
        from unittest.mock import patch
        from ytresearch import research_batch as b
        from ytresearch.web.config import load
        from ytresearch.web.engine import Engine
        from ytresearch.web.worker import Worker
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            data=parent/"data";data.mkdir()
            for name in ("local","source","archives"):
                (data/name).mkdir()
            agy=parent/("agy.exe" if os.name=="nt" else "agy")
            agy.write_bytes(b"synthetic-not-an-executable")
            settings=parent/"web.toml"
            # TEMP may use a short-name ancestor on Windows.
            settings.write_text("\n".join(k+" = "+json.dumps(str(v)) for k,v in {
                "data":data,"engine":parent,"python":sys.executable,"agy":agy,
                "owner":"owner@example.com","origin":"https://ytr.example.ts.net"
            }.items()),encoding="utf-8")
            cfg=load(settings)
            self.assertEqual(cfg.data,data.resolve())
            self.assertEqual(cfg.root,b.safe_root(data/"local"))
            job={"source":{"video_id":"Tst00000001"}}
            key=b.digest(b.json_bytes(job))
            base=cfg.root/"av-manual"/key;base.mkdir(parents=True)
            (base/"job.json").write_bytes(b.json_bytes(job))
            status="MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
            response=b'{"status":"PARTIAL"}'
            chunks=[{"index":1,"state":"PARTIAL","response_sha256":b.digest(response),"error":None}]
            identity={"job_id":key,"responses":chunks,
                      "projection":"all_response_gaps_planned_windows_v3"}
            eid=b.digest(b.json_bytes(identity))
            directory=base/"exports"/eid[:20]
            (directory/"responses").mkdir(parents=True)
            quality={"chunks":chunks,"duration_ms":1000,"frame_images":0,"status":status}
            files={"source.json":b.json_bytes(job["source"]),
                   "quality.json":b.json_bytes(quality),
                   "timeline.json":b.json_bytes({"events":[
                      {"type":"SPEECH","state":"MISSING","start_ms":0,"end_ms":1000},
                      {"type":"VISUAL_MISSING","start_ms":0,"end_ms":1000}]}),
                   "report.md":b"synthetic report","transcript.txt":b"synthetic transcript",
                   "responses/0001.json":response}
            for name,raw in files.items():
                (directory/name).write_bytes(raw)
            manifest={"schema":"av_manual_bundle_v1","export_sha256":eid,"status":status,
                      "quality":quality,"artifacts":{name:{"size_bytes":len(raw),"sha256":b.digest(raw)}
                                                      for name,raw in files.items()}}
            (directory/"manifest.json").write_bytes(b.json_bytes(manifest))
            store=Store(cfg.db)
            webjob,_=store.submit("Tst00000001","https://www.youtube.com/watch?v=Tst00000001",10)
            with patch.object(Engine,"invoke") as invoke:
                self.assertTrue(Worker(cfg,store,Engine(cfg)).once())
                invoke.assert_not_called()
            prefix="/api/v1/jobs/"+webjob["id"]
            app=create_app(cfg,store)
            with TestClient(app,base_url=cfg.origin,client=("127.0.0.1",50000)) as client:
                client.headers["tailscale-user-login"]=cfg.owner
                result=client.get(prefix+"/result")
                self.assertEqual(result.status_code,200)
                self.assertEqual(result.json()["export"]["speech_missing_ms"],1000)
                self.assertEqual(result.json()["export"]["visual_unobserved_ms"],1000)
                self.assertEqual(result.json()["usage"]["program_prompt_attempts"],0)
                self.assertEqual(client.get(prefix+"/report").text,"synthetic report")
                self.assertEqual(client.get(prefix+"/transcript").text,"synthetic transcript")
                listing=client.get(prefix+"/artifacts")
                self.assertEqual(listing.status_code,200)
                items=listing.json()["items"]
                self.assertEqual(len(items),len(files)+1)
                self.assertEqual(listing.json()["manifest_sha256"],result.json()["export"]["manifest_sha256"])
                tx=next(x for x in items if x["name"]=="transcript.txt")
                artifact=prefix+"/artifacts/"+tx["artifact_id"]
                self.assertEqual(client.get(artifact).text,"synthetic transcript")
                self.assertEqual(client.get(artifact+"?download=true").content,files["transcript.txt"])
                self.assertIn("attachment",client.get(artifact+"?download=true").headers["content-disposition"])
                self.assertEqual(client.get(prefix+"/artifacts/"+"0"*64).status_code,404)
                self.assertEqual(client.get(prefix+"/artifacts/unregistered").status_code,404)
                self.assertEqual(client.get(prefix+"/events").status_code,200)
                self.assertEqual(client.get(prefix+"/events?limit=101").status_code,400)
                self.assertEqual(len(client.get("/api/v1/jobs?q=Tst00000001").json()),1)
                self.assertEqual(client.get("/api/v1/jobs?q=absent").json(),[])
                self.assertEqual(client.get("/api/v1/jobs?sort=invalid").status_code,400)
                self.assertEqual(client.get("/api/v1/health").json()["limits"]["max_height"],1080)
                download=client.get(prefix+"/download")
                self.assertEqual(download.status_code,200)
                self.assertEqual(b.digest(download.content),result.json()["export"]["zip_sha256"])
                # Existing result is never served if its registered content changes.
                (directory/"report.md").write_bytes(b"changed")
                self.assertEqual(client.get(prefix+"/report").status_code,409)
                self.assertEqual(client.get(prefix+"/download").status_code,409)
                self.assertEqual(client.get(prefix+"/artifacts").status_code,409)
                report_item=next(x for x in items if x["name"]=="report.md")
                self.assertEqual(client.get(prefix+"/artifacts/"+report_item["artifact_id"]).status_code,409)
                # Unrelated artifact corruption does not make a valid target
                # byte/hash binding false; full ZIP and listing still block.
                self.assertEqual(client.get(artifact).status_code,200)
                (directory/"manifest.json").write_bytes(b"{}")
                self.assertEqual(client.get(artifact).status_code,409)

@unittest.skipUnless(WEB_AVAILABLE,"optional Web test dependencies not installed")
class PublicDomainTests(unittest.IsolatedAsyncioTestCase):
    async def test_domain_proxy_auth_and_csrf(self):
        import httpx
        from unittest.mock import patch, Mock
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            cfg=Config(p,p,p,p,"owner","https://ytr.example.com",
                       access_mode="public_domain",acceptance_video_id="Tst00000001",
                       max_attempts=1,max_duration_s=300)
            store=Store(p/"web.sqlite3")
            with patch.dict("os.environ",{"YTR_PROXY_SECRET":""}):
                with self.assertRaises(ValueError):
                    create_app(cfg,store)
            secret="a"*64
            query=Mock()
            with patch.dict("os.environ",{"YTR_PROXY_SECRET":secret}):
                app=create_app(cfg,store,query)
            good={"x-ytr-owner":"owner","x-ytr-proxy-secret":secret}
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app,client=None),base_url=cfg.origin) as c:
                for route in ("/","/static/app.js","/api/v1/usage","/api/v1/jobs","/api/v1/jobs/missing/download","/api/v1/jobs/missing/events",
                              "/api/v1/jobs/missing/artifacts","/api/v1/jobs/missing/artifacts/"+"a"*64):
                    self.assertEqual((await c.get(route)).status_code,403)
                    self.assertEqual((await c.get(route,headers={"tailscale-user-login":"owner"})).status_code,403)
                self.assertEqual((await c.get("/api/v1/health",headers=good)).status_code,200)
                for bad in ({**good,"x-ytr-proxy-secret":"b"*64},{**good,"x-ytr-owner":"other"},
                            {**good,"tailscale-user-login":"owner"},{**good,"host":"other.example.com"}):
                    self.assertEqual((await c.get("/api/v1/health",headers=bad)).status_code,403)
                duplicate=list(good.items())+[("x-ytr-proxy-secret",secret)]
                self.assertEqual((await c.get("/api/v1/health",headers=duplicate)).status_code,403)
                body={"url":"https://youtu.be/Tst00000001","confirm_download":True}
                self.assertEqual((await c.post("/api/v1/jobs",headers=good,json=body)).status_code,403)
                mutation={**good,"origin":cfg.origin,"x-ytr-action":"1"}
                other={**body,"url":"https://youtu.be/Tst00000002"}
                self.assertEqual((await c.post("/api/v1/jobs",headers=mutation,json=other)).status_code,409)
                self.assertEqual((await c.post("/api/v1/jobs",headers=mutation,json=body)).status_code,202)
                self.assertEqual((await c.post("/api/v1/usage/refresh",headers=mutation,json={})).status_code,503)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app,client=("127.0.0.1",1)),base_url=cfg.origin) as c:
                self.assertEqual((await c.get("/api/v1/health",headers=good)).status_code,403)
            query.assert_not_called()

    async def test_public_domain_config_validation(self):
        import json,os,sys
        from ytresearch.web.config import load
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);data=p/"data";data.mkdir()
            for n in ("local","source","archives"): (data/n).mkdir()
            agy=p/("agy.exe" if os.name=="nt" else "agy");agy.write_bytes(b"synthetic")
            raw={"data":str(data),"engine":str(p),"python":sys.executable,"agy":str(agy),
                 "owner":"owner","origin":"https://ytr.example.com","access_mode":"public_domain"}
            f=p/"web.toml"
            def load_with(**kw):
                f.write_text("\n".join(k+" = "+json.dumps(v) for k,v in {**raw,**kw}.items()),encoding="utf-8")
                return load(f)
            self.assertEqual(load_with().access_mode,"public_domain")
            for origin in ("http://ytr.example.com","https://127.0.0.1","https://ytr.example.com:8443",
                           "https://ytr.example.com/path","https://user"+"@"+"ytr.example.com","https://ytr.example.ts.net"):
                with self.assertRaises(ValueError): load_with(origin=origin)
            with self.assertRaises(ValueError): load_with(acceptance_video_id="Tst00000001")
            with self.assertRaises(ValueError): load_with(access_mode="none")

    async def test_real_unix_socket_with_inherited_fd(self):
        import json,os,socket,subprocess,sys,asyncio
        if sys.platform!="linux":
            self.skipTest("Linux inherited Unix socket contract")
        from pathlib import Path
        # Launch only the Web app, never the worker or provider process.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);data=p/"data";data.mkdir()
            for n in ("local","source","archives"): (data/n).mkdir()
            agy=p/"agy";agy.write_bytes(b"synthetic-not-executable")
            settings=p/"web.toml"
            raw={"data":str(data),"engine":str(p),"python":sys.executable,"agy":str(agy),
                 "owner":"owner","origin":"https://ytr.example.com","access_mode":"public_domain"}
            settings.write_text("\n".join(k+" = "+json.dumps(v) for k,v in raw.items()),encoding="utf-8")
            secret="b"*64
            env=dict(os.environ,YTR_WEB_CONFIG=str(settings),YTR_PROXY_SECRET=secret,
                     PYTHONDONTWRITEBYTECODE="1")
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
                listener.bind(str(p/"web.sock"));listener.listen(8)
                proc=subprocess.Popen([sys.executable,"-B","-m","uvicorn",
                    "ytresearch.web.app:create_app","--factory","--fd",str(listener.fileno()),
                    "--no-proxy-headers","--no-access-log"],pass_fds=(listener.fileno(),),
                    cwd=Path(__file__).resolve().parents[1],env=env,stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL)
                try:
                    import httpx
                    async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds=str(p/"web.sock")),
                                                 base_url="http://ytr.example.com",timeout=1) as c:
                        for _ in range(30):
                            self.assertIsNone(proc.poll(),"Web process exited")
                            try:
                                r=await c.get("/api/v1/health")
                                break
                            except httpx.TransportError:
                                await asyncio.sleep(.1)
                        else:
                            self.fail("Unix socket Web process did not respond")
                        self.assertEqual(r.status_code,403)
                        good={"X-YTR-Owner":"owner","X-YTR-Proxy-Secret":secret}
                        self.assertEqual((await c.get("/api/v1/health",headers=good)).status_code,200)
                finally:
                    proc.terminate()
                    try: proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill();proc.wait(timeout=5)
