import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from ytresearch.web.engine import normalize, Engine, PIN, TREE
from ytresearch.web.config import Config

class EngineTests(unittest.TestCase):
    def test_url_allowlist(self):
        expected="https://www.youtube.com/watch?v=Tst00000001"
        self.assertEqual(normalize("https://youtu.be/Tst00000001?si=synthetic"),("Tst00000001",expected))
        for url in ("http://youtu.be/Tst00000001","https://youtube.com.evil.invalid/watch?v=Tst00000001",
                    "https://youtu.be/Tst00000001?list=x","https://youtube.com/live/Tst00000001",
                    "https://owner@example.com@youtube.com/watch?v=Tst00000001"):
            with self.assertRaises(ValueError):
                normalize(url)

    def test_no_live_default(self):
        cfg=Config(Path("data"),Path("engine"),Path("python"),Path("agy"),"owner@example.com","https://ytr.example.ts.net")
        e=Engine(cfg)
        with patch.object(e,"existing",return_value=None),patch.object(e,"invoke") as invoke:
            with self.assertRaisesRegex(ValueError,"GATE0"):
                e.prepare("Tst00000001","https://www.youtube.com/watch?v=Tst00000001")
            invoke.assert_not_called()

    def test_single_chunk_command_and_guard(self):
        e=Engine(Mock())
        plan={"job_id":"a"*64}
        guard=Mock()
        result={"chunks":[{"index":1}],"acp_attempts":[{}],
                "program_prompt_send_attempts":1,"program_prompt_frames_written":1}
        with patch.object(e,"check_next"),patch.object(e,"captured",return_value=True),patch.object(e,"cli",return_value=result) as cli:
            self.assertEqual(e.run(plan,1,[],quota_guard=guard),1)
            guard.assert_called_once()
            self.assertIn("--agy-auto",cli.call_args.args)
            self.assertEqual(cli.call_args.args[-4:],("--chunk-index","1","--max-chunks","1"))
            guard.side_effect=ValueError("QUOTA")
            with self.assertRaises(ValueError):
                e.run(plan,1,[],quota_guard=guard)
            self.assertEqual(cli.call_count,1)


class YouTubeAuthCandidateTests(unittest.TestCase):
    def test_anonymous_default_no_credentials(self):
        from ytresearch import av_acquire as a
        with patch.object(a, "read_service_credential") as read:
            with a.youtube_auth_session("anonymous") as value:
                self.assertIsNone(value)
            read.assert_not_called()
        self.assertEqual(a.auth_arguments(None), [])

    def test_cookie_format_only_youtube(self):
        from ytresearch import av_acquire as a
        good = b"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSYNTHETIC\tfixture\n"
        a.validate_cookie_bytes(good)
        for bad in (b"", b"wrong", good.replace(b"youtube.com", b"example.com"),
                    good.replace(b"TRUE", b"MAYBE"), b"# Netscape HTTP Cookie File\n"):
            with self.assertRaisesRegex(a.YouTubeInputError,"CREDENTIAL_INVALID"):
                a.validate_cookie_bytes(bad)

    @unittest.skipUnless(__import__("sys").platform=="linux", "systemd credential candidate is Linux-only")
    def test_private_jar_scope_and_cleanup(self):
        from ytresearch import av_acquire as a
        import os
        from pathlib import Path
        import tempfile
        good = b"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSYNTHETIC\tfixture\n"
        with tempfile.TemporaryDirectory() as d:
            original=Path(d)/"ytr-youtube-cookies"
            original.write_bytes(good)
            original.chmod(0o400)
            with patch.dict(os.environ,{"CREDENTIALS_DIRECTORY":d}):
                with a.youtube_auth_session("owner_cookie") as name:
                    self.assertEqual(a.auth_arguments(name),["--cookies",name])
                    Path(name).write_bytes(good+b"# fixture update\n")
                    self.assertEqual(original.read_bytes(),good)
                    self.assertEqual(Path(name).stat().st_mode & 0o777,0o600)
                self.assertFalse(Path(name).exists())
                original.chmod(0o644)
                with self.assertRaises(a.YouTubeInputError):
                    with a.youtube_auth_session("owner_cookie"):
                        self.fail("invalid permissions accepted")

    def test_metadata_failure_safe_codes(self):
        from ytresearch import av_acquire as a
        self.assertEqual(a.metadata_error(b"Sign in to confirm you are not a bot; fixture"),"YOUTUBE_AUTH_REQUIRED")
        self.assertEqual(a.metadata_error(b"HTTP Error 403"),"YOUTUBE_METADATA_NETWORK_FAILED")
        self.assertEqual(a.metadata_error(b"unknown fixture"),"YOUTUBE_METADATA_COMMAND_FAILED")
        self.assertEqual(str(a.YouTubeInputError("arbitrary secret")),"YOUTUBE_METADATA_COMMAND_FAILED")

    def test_metadata_command_failure_no_raw(self):
        from ytresearch import av_acquire as a
        import subprocess
        cfg=Config(Path("data"),Path("engine"),Path("python"),Path("agy"),
                   "owner@example.com","https://ytr.example.ts.net")
        e=Engine(cfg)
        with patch("ytresearch.web.engine.subprocess.run",
                   return_value=subprocess.CompletedProcess([],1,b"",b"Sign in to confirm; fixture")) as call:
            with self.assertRaisesRegex(a.YouTubeInputError,"^YOUTUBE_AUTH_REQUIRED$"):
                e.invoke(["synthetic"], metadata=True)
            call.assert_called_once()
            self.assertNotIn(a.AUTH_PATH_ENV,call.call_args.kwargs["env"])

    def test_metadata_duration_and_auth_no_implicit_retry(self):
        from ytresearch import av_acquire as a
        import json
        cfg=Config(Path("data"),Path("engine"),Path("python"),Path("agy"),
                   "owner@example.com","https://ytr.example.ts.net",max_duration_s=300)
        e=Engine(cfg)
        vid="Tst00000001"
        url="https://www.youtube.com/watch?v="+vid
        meta={"id":vid,"extractor_key":"Youtube","live_status":"not_live","duration":301}
        with patch.object(e,"invoke",return_value=json.dumps(meta)) as inv,patch.object(e,"cli") as cli:
            with self.assertRaisesRegex(a.YouTubeInputError,"^VIDEO_DURATION_LIMIT$"):
                e._prepare_url(vid,url,None)
            inv.assert_called_once()
            cli.assert_not_called()
        with patch.object(e,"invoke",side_effect=a.YouTubeInputError("YOUTUBE_AUTH_REQUIRED")) as inv,patch.object(e,"cli") as cli:
            with self.assertRaisesRegex(a.YouTubeInputError,"^YOUTUBE_AUTH_REQUIRED$"):
                e._prepare_url(vid,url,None)
            inv.assert_called_once()
            cli.assert_not_called()

    @unittest.skipUnless(__import__("sys").platform=="linux", "Linux auth candidate")
    def test_same_jar_metadata_download(self):
        from ytresearch import av_acquire as a
        import json
        import os
        from types import SimpleNamespace
        cfg=Config(Path("data"),Path("engine"),Path("python"),Path("agy"),
                   "owner@example.com","https://ytr.example.ts.net")
        e=Engine(cfg)
        vid="Tst00000001"
        url="https://www.youtube.com/watch?v="+vid
        meta={"id":vid,"extractor_key":"Youtube","live_status":"not_live","duration":200}
        good=b"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSYNTHETIC\tfixture\n"
        with patch.object(a,"read_service_credential",return_value=good):
            with a.youtube_auth_session("owner_cookie") as jar:
                with patch.object(e,"invoke",return_value=json.dumps(meta)) as inv, \
                     patch.object(e,"cli",side_effect=[
                         {"status":"ACQUISITION_PLANNED_NO_NETWORK","acquisition_key":"a"*64,"plan":{"video_id":vid}},
                         {"job_id":"b"*64}]) as cli, \
                     patch.object(e,"plan",return_value={"job_id":"b"*64}), \
                     patch("ytresearch.web.engine.shutil.disk_usage",return_value=SimpleNamespace(free=30*1024**3)):
                    e._prepare_url(vid,url,jar)
                    argv=inv.call_args.args[0]
                    self.assertEqual(argv[argv.index("--cookies")+1],jar)
                    self.assertNotIn("auth_file",cli.call_args_list[0].kwargs)
                    self.assertEqual(cli.call_args_list[1].kwargs["auth_file"],jar)
                    cmd=a.command({"video_id":vid,"max_height":1080,"min_height":1,"max_bytes":1024}, "ffmpeg",auth_file=jar)
                    self.assertEqual(cmd[cmd.index("--cookies")+1],jar)
