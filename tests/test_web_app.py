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
                download=client.get(prefix+"/download")
                self.assertEqual(download.status_code,200)
                self.assertEqual(b.digest(download.content),result.json()["export"]["zip_sha256"])
                # Existing result is never served if its registered content changes.
                (directory/"report.md").write_bytes(b"changed")
                self.assertEqual(client.get(prefix+"/report").status_code,409)
                self.assertEqual(client.get(prefix+"/download").status_code,409)
