import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from ytresearch import research_batch as b
from ytresearch.web import archive, media_retention as m
from ytresearch.web.config import Config, PIN, TREE
from ytresearch.web.db import Store
from ytresearch.web.engine import Engine
from ytresearch.web.worker import Worker

@unittest.skipUnless(os.name=="posix","Linux service-owned media contract")
class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name).resolve()
        self.cfg=Config(root,root,root,root,"owner","https://ytr.example.com",
            access_mode="public_domain",runtime_profile="low_memory_v1",
            media_retention="export_only",engine_pin="a"*40,engine_tree="b"*40,
            max_attempts=1,max_duration_s=300,queue_limit=1)
        for p in (self.cfg.root,self.cfg.source,self.cfg.archives): p.mkdir()
        self.store=Store(self.cfg.db)
        self.video="Tst00000001"
        old_acq,old_jobs=m.before_prepare(self.cfg,self.video)
        body={"video_id":self.video,"max_height":1080}
        self.acq=b.digest(b.json_bytes(body))
        ab=Path("av-acq")/self.acq
        b.write_once(self.cfg.source,ab/"plan.json",b.json_bytes(body))
        m.check_new_acquisition(self.cfg,self.acq,old_acq)
        self.source=self.cfg.source/ab/"source.mp4"
        self.source.write_bytes(b"synthetic downloaded media")
        asset={"path":(ab/"source.mp4").as_posix(),"size_bytes":self.source.stat().st_size,
               "sha256":b.sha(self.source)}
        receipt={"schema":"av_acquisition_receipt_v2","acquisition_key":self.acq,
                 "video_id":self.video,"asset":asset,"network_download_performed":True}
        b.write_once(self.cfg.source,ab/"receipt.json",b.json_bytes(receipt))
        window={"index":1,"start_ms":0,"end_ms":1000}
        doc={"kind":"ACQUIRED_YOUTUBE","video_id":self.video,"acquisition_key":self.acq,
             "visual":asset,"speech":asset,"duration_ms":1000}
        job={"source":doc,"runtime_profile":"low_memory_v1","windows":[window]}
        self.key=b.digest(b.json_bytes(job))
        self.base=Path("av-manual")/self.key
        b.write_once(self.cfg.root,self.base/"job.json",b.json_bytes(job))
        self.chunk=self.cfg.root/self.base/"media/0001.mp4"
        self.chunk.parent.mkdir()
        self.chunk.write_bytes(b"synthetic clip")
        response=b'{"status":"PARTIAL"}'
        response_path=self.base/"incoming/0001.json"
        b.write_once(self.cfg.root,response_path,response)
        binding={**window,"media_sha256":b.sha(self.chunk),"media_size_bytes":self.chunk.stat().st_size,
                 "prompt_sha256":"c"*64,"acp_request_upper_bytes":1000}
        chunk={**binding,"media":(self.base/"media/0001.mp4").as_posix(),
               "response":response_path.as_posix()}
        b.write_once(self.cfg.root,self.base/"chunks.json",b.json_bytes([chunk]))
        self.plan={"job_id":self.key,"video_id":self.video,"source_sha256":asset["sha256"],
                   "pin":self.cfg.execution_pin,"tree":self.cfg.execution_tree,
                   "indices":[1],"chunks":[binding]}
        m.register(self.cfg,self.plan,old_jobs,old_acq)
        self.cap=self.cfg.root/self.base/"acp/0001/capture.json"
        cap={"status":"CAPTURED","owned_child_stopped":True,"prompt_frame_written":True,
             "format_recovery":None,"response_state":"PARTIAL","response_sha256":b.digest(response)}
        b.write_once(self.cfg.root,self.base/"acp/0001/capture.json",b.json_bytes(cap))
        status="MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
        rows=[{"index":1,"state":"PARTIAL","response_sha256":b.digest(response),"error":None}]
        quality={"chunks":rows,"duration_ms":1000,"frame_images":0,"status":status,"limitations":[]}
        identity={"job_id":self.key,"responses":rows,"projection":"all_response_gaps_planned_windows_v3"}
        eid=b.digest(b.json_bytes(identity))
        self.directory=self.cfg.root/self.base/"exports"/eid[:20]
        files={"source.json":b.json_bytes(doc),"quality.json":b.json_bytes(quality),
               "timeline.json":b.json_bytes({"events":[]}),"report.md":b"report",
               "transcript.txt":b"transcript","responses/0001.json":response}
        for n,v in files.items():
            b.write_once(self.cfg.root,self.directory.relative_to(self.cfg.root)/n,v)
        manifest={"schema":"av_manual_bundle_v1","export_sha256":eid,"status":status,"quality":quality,
                  "artifacts":{n:{"sha256":b.digest(v),"size_bytes":len(v)} for n,v in files.items()}}
        b.write_once(self.cfg.root,self.directory.relative_to(self.cfg.root)/"manifest.json",b.json_bytes(manifest))
        row,_=self.store.submit(self.video,"synthetic",1)
        self.web_key=row["id"]
        self.store.claim()
        digest=b.digest(b.json_bytes(self.plan))
        self.store.update(self.web_key,"PREPARING","WAITING_APPROVAL",plan=self.plan,
                          plan_sha256=digest,ytr_job_id=self.key)
        self.store.approve(self.web_key,digest,[1],1)
        self.store.claim()
        self.store.update(self.web_key,"RUNNING_AGY","EXPORTING",attempts=1,frames=1)

    def finish(self):
        Worker(self.cfg,self.store,Mock()).finish(self.web_key,"EXPORTING",self.key,
                                                 self.directory,attempts=1,frames=1)

    def test_commit_then_retire_and_reuse_without_media(self):
        frozen={p:b.sha(p) for p in self.directory.rglob("*") if p.is_file()}
        self.finish()
        row=self.store.get(self.web_key)
        self.assertEqual(row["state"],"REVIEW_REQUIRED")
        self.assertFalse(self.source.exists())
        self.assertFalse(self.chunk.exists())
        result=m.read(self.cfg.root,self.base/"retention-result.json")
        self.assertEqual(result["status"],"MEDIA_RETIRED_EXPORT_PRESERVED")
        self.assertEqual(len(result["removed"]),2)
        self.assertEqual({p:b.sha(p) for p in frozen},frozen)
        self.assertTrue(self.cap.exists())
        with patch.object(Engine,"invoke") as invoke:
            self.assertEqual(Engine(self.cfg).existing(self.video),(self.key,self.directory))
            self.assertEqual(archive.package(self.cfg.root,self.directory,self.key,self.cfg.archives),
                             row["result"]["export"])
            invoke.assert_not_called()
        with self.assertRaises(ValueError):
            m.retire(self.cfg,self.store,self.web_key,self.key,self.directory,row["result"])

    def test_no_delete_before_result_commit_or_on_capture_failure(self):
        with self.assertRaisesRegex(ValueError,"RETENTION_RESULT_NOT_COMMITTED"):
            m.retire(self.cfg,self.store,self.web_key,self.key,self.directory,{})
        self.cap.write_bytes(b.json_bytes({"status":"UNCERTAIN","owned_child_stopped":False}))
        self.finish()
        self.assertTrue(self.source.exists())
        self.assertTrue(self.chunk.exists())
        self.assertFalse((self.cfg.root/self.base/"retention-intent.json").exists())
        self.assertTrue(self.store.get(self.web_key)["result"])

    def test_other_job_reference_refused_and_no_retry(self):
        doc={"source":{"acquisition_key":self.acq}}
        k=b.digest(b.json_bytes(doc))
        b.write_once(self.cfg.root,Path("av-manual")/k/"job.json",b.json_bytes(doc))
        self.finish()
        self.assertTrue(self.source.exists())
        self.assertTrue(self.chunk.exists())
        self.assertFalse((self.cfg.root/self.base/"retention-intent.json").exists())
        self.assertTrue(self.store.get(self.web_key)["result"])

    def test_hardlink_or_changed_chunk_refuses_both_deletions(self):
        alias=self.chunk.with_name("other.mp4")
        os.link(self.chunk,alias)
        self.finish()
        self.assertTrue(self.source.exists())
        self.assertTrue(self.chunk.exists())
        self.assertTrue(alias.exists())
        self.assertFalse((self.cfg.root/self.base/"retention-intent.json").exists())

    def test_old_acquisition_and_interrupted_retirement_refused(self):
        with self.assertRaisesRegex(ValueError,"RETENTION_OLD_ACQUISITION"):
            m.check_new_acquisition(self.cfg,self.acq,{self.acq})
        b.write_once(self.cfg.root,self.base/"retention-intent.json",b"prior intent")
        self.finish()
        self.assertTrue(self.source.exists())
        self.assertTrue(self.chunk.exists())
        self.assertEqual((self.cfg.root/self.base/"retention-intent.json").read_bytes(),b"prior intent")

    def test_standard_pin_remains_exact(self):
        c=Config(self.cfg.data,self.cfg.engine,self.cfg.python,self.cfg.agy,"owner","https://ytr.example.ts.net")
        self.assertFalse(c.low_memory)
        self.assertEqual((c.execution_pin,c.execution_tree),(PIN,TREE))
        self.assertEqual((self.cfg.execution_pin,self.cfg.execution_tree),("a"*40,"b"*40))

    def test_packaging_failure_never_retires_media(self):
        with patch("ytresearch.web.worker.archive.package",side_effect=ValueError("ZIP failure")):
            with self.assertRaisesRegex(ValueError,"ZIP failure"):
                self.finish()
        self.assertTrue(self.source.exists())
        self.assertTrue(self.chunk.exists())
        self.assertIsNone(self.store.get(self.web_key)["result"])
        self.assertFalse((self.cfg.root/self.base/"retention-intent.json").exists())

    def test_interruption_after_first_unlink_preserves_remaining_media(self):
        original=Path.unlink
        def fail(p,*args,**kwargs):
            if p==self.chunk:
                raise OSError("synthetic second unlink failure")
            return original(p,*args,**kwargs)
        with patch.object(Path,"unlink",fail):
            self.finish()
        row=self.store.get(self.web_key)
        self.assertIsNotNone(row["result"])
        self.assertFalse(self.source.exists())
        self.assertTrue(self.chunk.exists())
        self.assertTrue((self.cfg.root/self.base/"retention-intent.json").exists())
        self.assertFalse((self.cfg.root/self.base/"retention-result.json").exists())
        with self.assertRaisesRegex(ValueError,"RETENTION_ALREADY_CONSUMED"):
            m.retire(self.cfg,self.store,self.web_key,self.key,self.directory,row["result"])
        self.assertTrue(self.chunk.exists())
        self.assertEqual(archive.package(self.cfg.root,self.directory,self.key,self.cfg.archives),
                         row["result"]["export"])

    def test_low_memory_configuration_bounds_and_headroom(self):
        import json
        import sys
        from ytresearch.web.config import load
        if sys.platform!="linux":
            self.skipTest("Linux profile")
        agy=self.cfg.data/"agy"
        agy.write_bytes(b"synthetic")
        settings=self.cfg.data/"test.toml"
        fields={"data":str(self.cfg.data),"engine":str(self.cfg.engine),"python":sys.executable,
                "agy":str(agy),"owner":"owner","origin":"https://ytr.example.com",
                "access_mode":"public_domain","runtime_profile":"low_memory_v1",
                "media_retention":"export_only","engine_pin":"a"*40,"engine_tree":"b"*40,
                "max_duration_s":300,"max_attempts":1,"queue_limit":1}
        def config(**kw):
            settings.write_text("\n".join(k+" = "+json.dumps(v) for k,v in {**fields,**kw}.items()))
            return load(settings)
        self.assertTrue(config().low_memory)
        for invalid in ({"max_attempts":2},{"max_duration_s":301},{"queue_limit":2},
                        {"media_retention":"retain"},{"engine_pin":PIN},{"engine_tree":""}):
            with self.assertRaisesRegex(ValueError,"INVALID_LOW_MEMORY_PROFILE"):
                config(**invalid)
        e=Engine(config())
        with patch.object(Path,"read_text",return_value="MemAvailable: 100 kB\nSwapFree: 200 kB\nSwapTotal: 4194300 kB\n"):
            with self.assertRaisesRegex(ValueError,"LOW_MEMORY_HEADROOM_BLOCKED"):
                e.low_resource_guard()
        with patch.object(Path,"read_text",return_value="MemAvailable: 524288 kB\nSwapFree: 2097152 kB\nSwapTotal: 4194300 kB\n"):
            e.low_resource_guard()
