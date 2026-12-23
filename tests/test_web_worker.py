import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from ytresearch import research_batch as b
from ytresearch.web.worker import Worker
from ytresearch.web.db import Store
from ytresearch.web.config import Config
from ytresearch.web import usage

class WorkerTests(unittest.TestCase):
    def test_two_chunks_and_no_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            cfg=Config(root,root,root,root,"owner@example.com","https://ytr.example.ts.net",
                       live_enabled=True,gate0_accepted=True,paid_credits_off_verified=True,
                       exclusive_account_verified=True,quota_group="Gemini Models")
            store=Store(root/"web.sqlite3")
            engine=Mock()
            plan={"job_id":"a"*64,"indices":[1,2]}
            digest=b.digest(b.json_bytes(plan))
            engine.prepare.return_value={"plan":plan,"plan_sha256":digest}
            engine.run.return_value=1
            engine.export.return_value=root
            q={"captured_at":usage.now(),"buckets":[
                {"group":"Gemini Models","window":w,"remaining_fraction":.5,"reset_time":"2099-01-01T00:00:00Z"} for w in ("5h","weekly")]}
            worker=Worker(cfg,store,engine,query=lambda c:q)
            job,_=store.submit("Tst00000001","synthetic",10)
            key=job["id"]
            worker.once()
            self.assertEqual(store.get(key)["state"],"WAITING_APPROVAL")
            engine.run.assert_not_called()
            store.approve(key,digest,[1,2],2)
            export={"export_id":"b"*20,"manifest_sha256":"c"*64,"zip_sha256":"d"*64,"size_bytes":123}
            with patch("ytresearch.web.worker.archive.package",return_value=export):
                worker.once()
            self.assertEqual(store.get(key)["state"],"REVIEW_REQUIRED")
            self.assertEqual(engine.run.call_count,2)
            self.assertEqual(store.get(key)["result"]["usage"]["program_prompt_attempts"],2)
            self.assertFalse(worker.once())
