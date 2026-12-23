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
