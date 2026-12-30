import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from ytresearch import research_batch as b
from ytresearch.web import archive

class ArchiveTests(unittest.TestCase):
    def test_exact_manifest_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"root";root.mkdir()
            archives=Path(tmp)/"archives";archives.mkdir()
            job={"source":{}}
            key=b.digest(b.json_bytes(job))
            base=root/"av-manual"/key
            base.mkdir(parents=True)
            (base/"job.json").write_bytes(b.json_bytes(job))
            identity={"job_id":key,"responses":[],"projection":"all_response_gaps_planned_windows_v3"}
            eid=b.digest(b.json_bytes(identity))
            directory=base/"exports"/eid[:20];directory.mkdir(parents=True)
            status="MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED"
            quality={"chunks":[],"duration_ms":1000,"frame_images":0,"status":status}
            files={"source.json":b.json_bytes(job["source"]),"quality.json":b.json_bytes(quality),
                   "timeline.json":b'{"events":[]}',"report.md":b"report","transcript.txt":b"transcript"}
            for name,data in files.items(): (directory/name).write_bytes(data)
            manifest={"schema":"av_manual_bundle_v1","export_sha256":eid,
                      "status":status,
                      "quality":quality,
                      "artifacts":{name:{"size_bytes":len(raw),"sha256":b.digest(raw)} for name,raw in files.items()}}
            (directory/"manifest.json").write_bytes(b.json_bytes(manifest))
            out=archive.package(root,directory,key,archives)
            target=archives/(eid[:20]+".zip")
            frozen=target.read_bytes()
            self.assertEqual(archive.package(root,directory,key,archives),out)
            # Mixed original and canonical path spellings must also work.
            # Windows CI TEMP may contain a short-name ancestor.
            self.assertEqual(archive.package(root.resolve(),directory,key,archives),out)
            self.assertEqual(archive.package(root,directory.resolve(),key,archives.resolve()),out)
            self.assertEqual(target.read_bytes(),frozen)
            with self.assertRaises(ValueError):
                archive.verify(archives,directory,key)
            with self.assertRaises(ValueError):
                archive.verify(root,directory/".."/directory.name,key)
            (directory/"report.md").write_bytes(b"change")
            with self.assertRaises(ValueError):
                archive.package(root,directory,key,archives)
            self.assertEqual(target.read_bytes(),frozen)

    def test_package_counts_chunks_without_a_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            directory=root/"export";directory.mkdir()
            (directory/"timeline.json").write_bytes(b'{"events":[]}')
            states=("COMPLETE","PARTIAL","MISSING","INVALID")
            manifest={"export_sha256":"e"*64,"status":"synthetic","artifacts":{},
                      "quality":{"chunks":[{"state":x} for x in states],"duration_ms":1,"frame_images":0}}
            (root/("e"*20+".zip")).write_bytes(b"zip")
            with patch.object(archive,"verify",return_value=(manifest,"f"*64)),patch.object(archive,"verify_zip"):
                self.assertEqual(archive.package(root,directory,"a"*64,root)["missing_chunks"],2)

    def test_export_path_alias_must_not_bypass_link_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            root=parent/"root";root.mkdir()
            directory=root/"export";directory.mkdir()
            alias=parent/"alias"
            try:
                alias.symlink_to(directory,target_is_directory=True)
            except (OSError,NotImplementedError):
                # Windows CI may lack symlink creation privilege. Exercise
                # the same rejection using a mocked reparse predicate.
                from unittest.mock import patch
                with patch.object(b,"_is_symlink_or_junction",
                                  side_effect=lambda path: path==directory.absolute()):
                    with self.assertRaises(ValueError):
                        archive._export_paths(root,directory)
            else:
                with self.assertRaises(ValueError):
                    archive._export_paths(root,alias)

    def test_png_framing_validation(self):
        import struct,zlib
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
        png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0\0\0\0"))+chunk(b"IEND",b"")
        self.assertTrue(archive.png_valid(png))
        self.assertFalse(archive.png_valid(png[:-1]))
        self.assertFalse(archive.png_valid(png+b"<html>"))
        self.assertFalse(archive.png_valid(b"<svg/>"))
