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
