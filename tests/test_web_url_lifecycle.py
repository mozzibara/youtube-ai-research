"""W02 synthetic-only lifecycle and authenticated acquisition regressions."""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock

from ytresearch import av_acquire as a, research_batch as b
from ytresearch.web import credential_files as cf
from ytresearch.web.config import Config
from ytresearch.web.db import Store
from ytresearch.web.engine import Engine, check_index
from ytresearch.web.worker import Worker

VID="Tst00000008"
COOKIE=b"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSYNTHETIC\tfixture-value\n"

@unittest.skipUnless(sys.platform=="linux","Linux credential file semantics")
class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()/"credentials"
        self.uid=os.geteuid()
        cf.ensure_dir(self.root,uid=self.uid)
        self.live=self.root/"youtube.cookies"
        self.incoming=self.root/"incoming.cookies"

    def stage(self,raw=COOKIE):
        self.incoming.write_bytes(raw)
        self.incoming.chmod(0o600)

    def test_register_rotate_revoke(self):
        self.stage()
        cf.apply(self.root,"register",uid=self.uid)
        self.assertEqual(self.live.read_bytes(),COOKIE)
        self.assertFalse(self.incoming.exists())
        self.assertEqual(stat.S_IMODE(self.live.stat().st_mode),0o600)
        changed=COOKIE.replace(b"fixture-value",b"other-fixture")
        self.stage(changed)
        cf.apply(self.root,"rotate",uid=self.uid)
        self.assertEqual(self.live.read_bytes(),changed)
        self.assertFalse(self.incoming.exists())
        cf.apply(self.root,"revoke",uid=self.uid)
        self.assertFalse(self.live.exists())

    def test_invalid_rotation_preserves_original(self):
        self.stage()
        cf.apply(self.root,"register",uid=self.uid)
        self.stage(COOKIE.replace(b"youtube.com",b"example.com"))
        with self.assertRaises(ValueError):
            cf.apply(self.root,"rotate",uid=self.uid)
        self.assertEqual(self.live.read_bytes(),COOKIE)

    def test_no_clobber_and_wrong_permissions(self):
        self.stage()
        self.incoming.chmod(0o644)
        with self.assertRaises(ValueError):
            cf.apply(self.root,"register",uid=self.uid)
        self.assertFalse(self.live.exists())
        self.incoming.chmod(0o600)
        cf.apply(self.root,"register",uid=self.uid)
        self.stage()
        with self.assertRaises(ValueError):
            cf.apply(self.root,"register",uid=self.uid)
        self.assertTrue(self.incoming.exists())

    def test_links_refused(self):
        other=self.root/"other"
        other.write_bytes(COOKIE)
        other.chmod(0o600)
        self.incoming.symlink_to(other)
        with self.assertRaises(OSError):
            cf.apply(self.root,"register",uid=self.uid)
        self.incoming.unlink()
        os.link(other,self.incoming)
        with self.assertRaises(ValueError):
            cf.apply(self.root,"register",uid=self.uid)
        self.assertFalse(self.live.exists())

    def test_revoke_invalid_content(self):
        self.live.write_bytes(b"expired-or-invalid")
        self.live.chmod(0o600)
        self.stage()
        cf.apply(self.root,"revoke",uid=self.uid)
        self.assertFalse(self.live.exists())
        self.assertFalse(self.incoming.exists())

    def test_ephemeral_cleanup_on_exception(self):
        with patch.object(a,"read_service_credential",return_value=COOKIE):
            with self.assertRaisesRegex(RuntimeError,"fixture"):
                with a.youtube_auth_session("owner_cookie") as path:
                    self.assertTrue(Path(path).exists())
                    raise RuntimeError("fixture")
            self.assertFalse(Path(path).exists())

    def test_admin_stopped_gate_no_mutation(self):
        path=Path(__file__).resolve().parents[1]/"scripts/ytr-vps-admin.py"
        spec=importlib.util.spec_from_file_location("ytr_admin_fixture",path)
        admin=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(admin)
        with patch.object(admin,"verify_installed",return_value={"runtime_profile":"low_memory_v1"}), \
             patch.object(admin,"CONF",self.incoming),patch.object(admin,"cfg",return_value={"live_enabled":False}), \
             patch.object(admin,"service",return_value=True),patch.object(admin,"set_cfg") as mutate, \
             patch.object(admin,"run") as run:
            self.stage()
            with self.assertRaisesRegex(ValueError,"AUTH_REQUIRES_ALL_YTR_UNITS_STOPPED"):
                admin.credential_admin("register")
            mutate.assert_not_called()
            run.assert_not_called()


@unittest.skipUnless(sys.platform=="linux", "Linux systemd credential ACL")
class ServiceCredentialAclTests(unittest.TestCase):
    UID = 12345

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / "ytr-youtube-cookies"
        self.path.write_bytes(COOKIE)
        self.path.chmod(0o600)
        env = patch.dict(os.environ, {"CREDENTIALS_DIRECTORY": str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    def acl(self, uid=None, group=0, other=0, extra=()):
        uid = self.UID if uid is None else uid
        return struct.pack("<I", 2) + b"".join(
            struct.pack("<HHI", *row) for row in (
                (1, 4, 0xffffffff), (2, 4, uid), *extra,
                (4, group, 0xffffffff), (16, 4, 0xffffffff),
                (32, other, 0xffffffff)))

    def read_acl(self, raw, *, mode=0o440, uid=None, owner=0,
                 readonly=True, links=1, size=None):
        uid = self.UID if uid is None else uid
        st = SimpleNamespace(st_mode=stat.S_IFREG | mode, st_uid=owner,
                             st_nlink=links, st_size=len(COOKIE) if size is None else size)
        with patch.object(a.os, "fstat", return_value=st), \
             patch.object(a.os, "geteuid", return_value=uid), \
             patch.object(a.os, "fstatvfs", return_value=SimpleNamespace(
                 f_flag=os.ST_RDONLY if readonly else 0)), \
             patch.object(a.os, "getxattr", side_effect=raw if isinstance(raw, OSError) else None,
                          return_value=raw):
            return a.read_service_credential()

    def test_legacy_owner_only_unchanged(self):
        for mode in (0o400, 0o600):
            self.path.chmod(mode)
            with patch.object(a.os, "getxattr") as acl:
                self.assertEqual(a.read_service_credential(), COOKIE)
                acl.assert_not_called()

    def test_exact_readonly_service_acl(self):
        self.assertEqual(self.read_acl(self.acl()), COOKIE)

    def test_reject_broader_or_unverified_acl(self):
        cases = (
            (OSError("no ACL"), {}), (b"", {}), (self.acl(), {"readonly": False}),
            (self.acl(group=4), {}), (self.acl(other=4), {}),
            (self.acl(uid=self.UID+1), {}),
            (self.acl(extra=((2, 4, self.UID+1),)), {}),
            (self.acl(extra=((8, 4, 123),)), {}),
            (self.acl(), {"mode": 0o460}), (self.acl(), {"mode": 0o441}),
            (self.acl(), {"owner": self.UID}), (self.acl(), {"uid": 0}),
            (self.acl().replace(struct.pack("<HHI", 2, 4, self.UID),
                                struct.pack("<HHI", 2, 6, self.UID)), {}),
        )
        for raw, kwargs in cases:
            with self.subTest(kwargs=kwargs, raw_type=type(raw).__name__):
                with self.assertRaisesRegex(a.YouTubeInputError, "^YOUTUBE_AUTH_CREDENTIAL_INVALID$"):
                    self.read_acl(raw, **kwargs)

    def test_existing_metadata_and_content_guards(self):
        for kwargs in ({"links": 2}, {"owner": 999}, {"size": 0},
                       {"size": 1024**2+1}, {"size": len(COOKIE)+1}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaisesRegex(a.YouTubeInputError, "^YOUTUBE_AUTH_CREDENTIAL_INVALID$"):
                    self.read_acl(self.acl(), **kwargs)
        self.path.write_bytes(b"x" * len(COOKIE))
        with self.assertRaisesRegex(a.YouTubeInputError, "^YOUTUBE_AUTH_CREDENTIAL_INVALID$"):
            self.read_acl(self.acl())
        self.path.unlink()
        self.path.symlink_to(self.root / "missing")
        with self.assertRaisesRegex(a.YouTubeInputError, "^YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE$"):
            a.read_service_credential()


@unittest.skipUnless(sys.platform=="linux","Linux owner-cookie acquisition")
class AuthenticatedDownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.source=self.root/"source"
        self.source.mkdir()
        self.key=a.plan(self.source,VID,max_bytes=4*1024**2)["acquisition_key"]
        self.base=self.source/a.BASE/self.key

    def attempt(self,side_effect):
        with patch.object(a,"read_service_credential",return_value=COOKIE):
            with a.youtube_auth_session("owner_cookie") as jar:
                with patch.dict(os.environ,{a.AUTH_PATH_ENV:jar}), \
                     patch.object(a.importlib.util,"find_spec",return_value=True), \
                     patch.object(a.subprocess,"run",side_effect=side_effect) as run:
                    try:
                        return a.acquire(self.source,self.key,confirmed=True)
                    finally:
                        self.assertEqual(run.call_count,1)

    def test_real_local_fixture_receipt_and_sanitized_output(self):
        fixture=self.root/"fixture.mp4"
        ff=shutil.which("ffmpeg")
        subprocess.run([ff,"-hide_banner","-loglevel","error","-f","lavfi","-i",
                        "testsrc2=size=160x120:rate=5:duration=2","-f","lavfi","-i",
                        "sine=frequency=440:sample_rate=16000:duration=2",
                        "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(fixture)],
                       capture_output=True,check=True,timeout=60)
        real=subprocess.run
        def fake(cmd,**kw):
            self.assertIn("--cookies",cmd)
            self.assertEqual(cmd[cmd.index("--cookies")+1],os.environ[a.AUTH_PATH_ENV])
            self.assertIn("--no-plugin-dirs",cmd)
            self.assertEqual(cmd[cmd.index("--retries")+1],"0")
            # Actual offline subprocess, never yt-dlp. It transfers a local fixture.
            return real([sys.executable,"-I","-B","-c",
                "import shutil,sys;shutil.copyfile(sys.argv[1],'source.mp4');"
                "print(sys.argv[2]);print('2');print('fixture-value',file=sys.stderr)",
                str(fixture),VID],**kw)
        result=self.attempt(fake)
        self.assertEqual(result["status"],"ACQUISITION_RECEIPT_SEALED")
        self.assertEqual(a.verify(self.source,self.key)["asset"]["metadata"]["height"],120)
        self.assertEqual((self.base/"download-id.txt").read_bytes(),(VID+"\n2\n").encode())
        self.assertEqual((self.base/"download-stderr.txt").read_bytes(),b"YOUTUBE_METADATA_COMMAND_FAILED\n")
        for path in self.base.glob("*.json"):
            self.assertNotIn(b"fixture-value",path.read_bytes())

    def test_auth_failure_is_sanitized_and_no_replay(self):
        def fake(cmd,**kw):
            kw["stderr"].write(b"Sign in to confirm you are not a bot; fixture-value")
            return subprocess.CompletedProcess(cmd,1)
        with self.assertRaisesRegex(a.YouTubeInputError,"SOURCE_DOWNLOAD_AUTH_REQUIRED"):
            self.attempt(fake)
        self.assertEqual((self.base/"download-stderr.txt").read_bytes(),b"YOUTUBE_AUTH_REQUIRED\n")
        self.assertEqual(a.download_result(self.source,a.BASE/self.key)["returncode"],1)
        with patch.object(a.importlib.util,"find_spec",return_value=True), \
             patch.object(a.subprocess,"run") as run:
            with self.assertRaisesRegex(b.BatchError,"UNSEALED_NO_REPLAY"):
                a.acquire(self.source,self.key,confirmed=True)
            run.assert_not_called()

    def test_timeout_retains_intent(self):
        def fake(cmd,**kw):
            kw["stderr"].write(b"fixture-value")
            raise subprocess.TimeoutExpired(cmd,1)
        with self.assertRaisesRegex(a.YouTubeInputError,"SOURCE_DOWNLOAD_TIMEOUT"):
            self.attempt(fake)
        self.assertTrue((self.base/"intent.json").exists())
        self.assertFalse((self.base/"receipt.json").exists())
        self.assertNotIn(b"fixture-value",(self.base/"download-stderr.txt").read_bytes())
        self.assertEqual(a.download_result(self.source,a.BASE/self.key)["status"],"TIMEOUT")

    def test_missing_credential_no_download(self):
        with patch.dict(os.environ,{},clear=True),patch.object(a.subprocess,"run") as run:
            with self.assertRaises(a.YouTubeInputError):
                with a.youtube_auth_session("owner_cookie"):
                    self.fail("missing credential accepted")
            run.assert_not_called()
        self.assertFalse((self.base/"intent.json").exists())


class PreparationErrorTests(unittest.TestCase):
    def test_cli_allowlisted_failure_only(self):
        cfg=Config(Path("data"),Path("engine"),Path("python"),Path("agy"),
                   "owner@example.com","https://ytr.example.ts.net")
        engine=Engine(cfg)
        for code,expected in (("SOURCE_DOWNLOAD_AUTH_REQUIRED","SOURCE_DOWNLOAD_AUTH_REQUIRED"),
                              ("AV_DOWNLOAD_TIMELINE_MISMATCH","SOURCE_VERIFY_FAILED"),
                              ("arbitrary fixture secret","ENGINE_COMMAND_FAILED")):
            raw=json.dumps({"status":"BLOCKED","failure_code":code}).encode()
            with patch("ytresearch.web.engine.subprocess.run",
                       return_value=subprocess.CompletedProcess([],1,raw,b"secret fixture")) as call, \
                 patch.dict(os.environ,{"CREDENTIALS_DIRECTORY":"/synthetic"}):
                with self.assertRaisesRegex(ValueError,"^"+expected+"$"):
                    engine.invoke(["synthetic"],preparation_cli=True)
                self.assertNotIn("CREDENTIALS_DIRECTORY",call.call_args.kwargs["env"])

    def test_worker_preserves_safe_error_no_approval_or_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            cfg=Config(root,root,root,root,"owner@example.com","https://ytr.example.ts.net")
            store=Store(root/"web.sqlite3")
            job,_=store.submit(VID,"synthetic",1)
            engine=Mock()
            engine.prepare.side_effect=a.YouTubeInputError("SOURCE_DOWNLOAD_AUTH_REQUIRED")
            worker=Worker(cfg,store,engine)
            self.assertTrue(worker.once())
            row=store.get(job["id"])
            self.assertEqual((row["state"],row["error"],row["attempts"],row["frames"]),
                             ("BLOCKED","SOURCE_DOWNLOAD_AUTH_REQUIRED",0,0))
            self.assertFalse(worker.once())
            engine.prepare.assert_called_once()
            engine.run.assert_not_called()

    def _blocked_code(self, *patches, low=False):
        """Real Worker/Store/Engine path up to the failing local precondition."""
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            cfg=Config(root,root,root,root,"owner","https://ytr.example.com",live_enabled=True,
                       gate0_accepted=True,paid_credits_off_verified=True,exclusive_account_verified=True,
                       quota_group="synthetic",runtime_profile="low_memory_v1" if low else "standard")
            store=Store(root/"web.sqlite3")
            job,_=store.submit(VID,"https://www.youtube.com/watch?v="+VID,1)
            engine=Engine(cfg)
            meta={"id":VID,"extractor_key":"Youtube","live_status":"not_live","duration":200}
            with patch.object(engine,"pin"),patch.object(engine,"invoke",return_value=json.dumps(meta)), \
                 patch.object(engine,"cli") as cli,contextlib.ExitStack() as stack:
                for target,name,options in patches:
                    stack.enter_context(patch.object(engine if target is None else target,name,**options))
                self.assertTrue(Worker(cfg,store,engine).once())
            cli.assert_not_called()
            row=store.get(job["id"])
            self.assertEqual((row["state"],row["attempts"],row["frames"]),("BLOCKED",0,0))
            return row["error"]

    def test_disk_floor_reason_reaches_job(self):
        disk=(shutil,"disk_usage",{"return_value":SimpleNamespace(free=20*1024**3-1)})
        existing=(None,"existing",{"return_value":None})
        self.assertEqual(self._blocked_code(existing,disk),"DISK_SPACE_BLOCKED")

    def test_memory_headroom_reason_reaches_job(self):
        text="MemAvailable: 200000 kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n"
        existing=(None,"existing",{"return_value":None})
        meminfo=(Path,"read_text",{"return_value":text})
        self.assertEqual(self._blocked_code(existing,meminfo,low=True),"LOW_MEMORY_HEADROOM_BLOCKED")

    def test_existing_job_conflict_reason_reaches_job(self):
        existing=(None,"existing",{"side_effect":ValueError("EXISTING_JOB_REVIEW_REQUIRED")})
        self.assertEqual(self._blocked_code(existing),"EXISTING_JOB_REVIEW_REQUIRED")

    def test_unlisted_precheck_text_is_not_exposed(self):
        existing=(None,"existing",{"side_effect":ValueError("fixture /private/path")})
        self.assertEqual(self._blocked_code(existing),"PRECHECK_FAILED")

    def test_every_public_code_has_korean_label(self):
        script=(Path(__file__).resolve().parents[1]/"ytresearch/web/static/app.js").read_text(encoding="utf-8")
        labels=next(x for x in script.splitlines() if x.startswith("const errorNames="))
        self.assertEqual([c for c in sorted(a.AUTH_ERRORS) if c+':"' not in labels],[])

    def test_index_permission_predicates(self):
        path=Path("/synthetic/index")
        if os.name=="nt":
            self.skipTest("Linux Index permission semantics")
        st=SimpleNamespace(st_uid=0,st_nlink=1,st_mode=stat.S_IFREG|0o640)
        with patch.object(Path,"lstat",return_value=st),patch.object(Path,"resolve",return_value=path):
            with patch("ytresearch.web.engine.os.access",side_effect=[True,False]):
                check_index(path)
            with patch("ytresearch.web.engine.os.access",return_value=False):
                with self.assertRaisesRegex(a.YouTubeInputError,"ENGINE_INDEX_PERMISSION"):
                    check_index(path)
            with patch("ytresearch.web.engine.os.access",return_value=True):
                with self.assertRaisesRegex(a.YouTubeInputError,"ENGINE_INDEX_PERMISSION"):
                    check_index(path)


class CliStageTests(unittest.TestCase):
    def test_combined_preparation_does_not_mislabel_chunk_failure(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from ytresearch import av_cli, av_product
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            key=a.plan(root,VID)["acquisition_key"]
            argv=["extract-video","https://www.youtube.com/watch?v="+VID,
                  "--root",str(root),"--source-root",str(root),"--agy-manual",
                  "--acquisition-key",key,"--confirm-download"]
            for source_error,chunk_error,expected in (
                (RuntimeError("fixture source"),None,"SOURCE_VERIFY_FAILED"),
                (None,RuntimeError("fixture chunk"),"CHUNK_PREPARE_FAILED")):
                buf=StringIO()
                with patch.dict(os.environ,{"YTR_WEB_PREPARATION":"1"}), \
                     patch.object(a,"acquire",return_value={}) as download, \
                     patch.object(a,"resolve",return_value={},side_effect=source_error), \
                     patch.object(av_product,"manual_prepare",side_effect=chunk_error) as chunk, \
                     redirect_stdout(buf):
                    self.assertEqual(av_cli.main(argv),1)
                    self.assertEqual(json.loads(buf.getvalue())["failure_code"],expected)
                    download.assert_called_once()
                    if source_error:
                        chunk.assert_not_called()
                    else:
                        chunk.assert_called_once()


class ActivationHeadroomTests(unittest.TestCase):
    def activate(self, available, swap_free):
        path=Path(__file__).resolve().parents[1]/"scripts/ytr-vps-admin.py"
        spec=importlib.util.spec_from_file_location("ytr_admin_headroom_fixture",path)
        admin=importlib.util.module_from_spec(spec)
        # The launcher is Linux-only; no lock is taken by this fixture.
        with patch.dict(sys.modules,{"fcntl":sys.modules.get("fcntl") or Mock()}):
            spec.loader.exec_module(admin)
        state={"runtime_profile":"low_memory_v1","web_pin":"a"*40,"web_tree":"b"*40,"domain":"ytr.example.com"}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"preflight.json").write_text(json.dumps(dict(state,low_memory_offline_attested=True)))
            with patch.object(admin,"verify_installed",return_value=state), \
                 patch.object(admin,"cfg",return_value={"live_enabled":False}), \
                 patch.object(admin,"service",return_value=False),patch.object(admin,"REPORT",root), \
                 patch.object(admin,"AUTH_DIR",root/"credentials"), \
                 patch.object(admin,"target",return_value={"available_bytes":available,"swap_free_bytes":swap_free}), \
                 patch.object(admin,"confirm") as confirm,patch.object(admin,"run") as run, \
                 patch.object(admin,"set_cfg") as mutate:
                with self.assertRaises(ValueError) as caught:
                    admin.activate(SimpleNamespace(production=False,video_id=VID,quota_group="synthetic"))
                for call in (confirm,run,mutate):
                    call.assert_not_called()
                self.assertFalse((root/"activation.json").exists())
        return str(caught.exception)

    def test_worker_floor_is_checked_before_slot_is_issued(self):
        memory,swap=256*1024**2,1024**3
        self.assertEqual(self.activate(memory-1,swap),"LOW_MEMORY_HEADROOM_BLOCKED")
        self.assertEqual(self.activate(memory,swap-1),"LOW_MEMORY_HEADROOM_BLOCKED")
        # At the floor the existing next gate decides.
        self.assertEqual(self.activate(memory,swap),"PROXY_NOT_RUNNING")
