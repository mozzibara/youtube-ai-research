import tempfile
from pathlib import Path
import unittest
from ytresearch.web.db import Store, Conflict

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store=Store(Path(self.temp.name)/"web.sqlite3")

    def test_duplicate_claim_approval_and_restart(self):
        j,reused=self.store.submit("Tst00000001","synthetic",10)
        self.assertFalse(reused)
        self.assertEqual(self.store.submit("Tst00000001","other",10)[0]["id"],j["id"])
        self.assertEqual(self.store.claim()["state"],"PREPARING")
        self.assertIsNone(self.store.claim())
        key=j["id"]
        self.store.update(key,"PREPARING","WAITING_APPROVAL",plan={"indices":[1]},plan_sha256="a"*64)
        with self.assertRaises(Conflict):
            self.store.approve(key,"b"*64,[1],1)
        self.store.approve(key,"a"*64,[1],1)
        self.store.approve(key,"a"*64,[1],1)
        self.assertEqual(self.store.claim()["state"],"RUNNING_AGY")
        with self.assertRaises(Conflict):
            self.store.cancel(key)
        self.store.reconcile()
        self.assertEqual(self.store.get(key)["error"],"INTERRUPTED_NO_REPLAY")
        self.store.submit("Tst00000002","synthetic",10)
        self.assertIsNone(self.store.claim())

    def test_cancel_and_queue_bound(self):
        j,_=self.store.submit("Tst00000001","synthetic",1)
        with self.assertRaises(Conflict):
            self.store.submit("Tst00000002","synthetic",1)
        self.store.cancel(j["id"])
        self.assertEqual(self.store.get(j["id"])["state"],"CANCELLED")
        self.assertIsNone(self.store.claim())

    def test_full_history_literal_search_sort_and_events(self):
        keys=[]
        for i in range(60):
            j,_=self.store.submit("Tst%08d"%i,"synthetic %d"%i,100)
            keys.append(j["id"])
        self.assertEqual(len(self.store.search(limit=50)),50)
        self.assertEqual(self.store.search(q="Tst00000000")[0]["id"],keys[0])
        self.assertEqual(self.store.search(q="%"),[])
        self.assertEqual(self.store.search(q="' OR 1=1 --"),[])
        self.assertEqual(len(self.store.search(state="QUEUED_PREPARE",limit=100)),60)
        self.store.cancel(keys[0])
        self.assertEqual(len(self.store.search(state="OPEN",limit=100)),59)
        self.assertEqual(self.store.search(sort="created_asc")[0]["id"],keys[0])
        with self.assertRaises(ValueError): self.store.search(sort="id; DROP TABLE jobs")
        with self.assertRaises(ValueError): self.store.search(q="x"*201)
        self.assertEqual(self.store.events(keys[0])[0]["event_code"],"OWNER_CANCELLED")
        self.assertEqual(self.store.events(keys[0],offset=1)[0]["event_code"],"SUBMITTED")
        self.assertEqual(self.store.events(keys[0],offset=2),[])
        self.assertEqual(len(self.store.list(100)),60)
