import tempfile
from pathlib import Path
import unittest
from ytresearch import research_batch as b
from ytresearch.web import archive

class ArchiveTests(unittest.TestCase):
    def test_exact_manifest_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"root";root.mkdir()
            archives=Path(tmp)/"archives";archives.mkdir()
            key="a"*64
            identity={"job_id":key,"responses":[],"projection":"all_response_gaps_planned_windows_v3"}
            eid=b.digest(b.json_bytes(identity))
            directory=root/eid[:20];directory.mkdir()
            files={"source.json":b"{}","quality.json":b"{}","timeline.json":b'{"events":[]}',
                   "report.md":b"report","transcript.txt":b"transcript"}
            for name,data in files.items(): (directory/name).write_bytes(data)
            manifest={"schema":"av_manual_bundle_v1","export_sha256":eid,
                      "status":"MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED",
                      "quality":{"chunks":[],"duration_ms":1000,"frame_images":0},
                      "artifacts":{name:{"size_bytes":len(raw),"sha256":b.digest(raw)} for name,raw in files.items()}}
            (directory/"manifest.json").write_bytes(b.json_bytes(manifest))
            out=archive.package(root,directory,key,archives)
            target=archives/(eid[:20]+".zip")
            frozen=target.read_bytes()
            self.assertEqual(archive.package(root,directory,key,archives),out)
            self.assertEqual(target.read_bytes(),frozen)
            (directory/"report.md").write_bytes(b"change")
            with self.assertRaises(ValueError):
                archive.package(root,directory,key,archives)
            self.assertEqual(target.read_bytes(),frozen)
