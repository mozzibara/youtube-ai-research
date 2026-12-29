"""Offline policy unit tests; contains no real URLs, credentials or corpus."""
import unittest

from tools.check_public_snapshot import scan_record


class PublicSnapshotAuditTests(unittest.TestCase):
    def test_clean_synthetic_source_fixture_is_allowed(self):
        self.assertEqual(
            scan_record(
                "tests/fixture.py",
                'url = "https://youtube.com/watch?v=Tst00000001"\n',
            ),
            [],
        )

    def test_private_directory_is_rejected(self):
        self.assertIn(
            "PRIVATE_CORPUS_PATH",
            scan_record("research/index.json", '{"source_count":77}'),
        )

    def test_unreviewed_video_url_is_rejected(self):
        example_id = "ABC" + "12345678"
        bad = f'url = "https://youtube.com/watch?v={example_id}"'
        self.assertIn(
            "REAL_OR_UNREVIEWED_VIDEO_URL",
            scan_record("tests/fixture.py", bad),
        )

    def test_token_like_literal_is_rejected(self):
        token = ("AI" + "za") + "0" * 32
        self.assertIn(
            "TOKEN_LIKE_LITERAL", scan_record("tests/fixture.py", token)
        )

    def test_public_publisher_guard_cannot_be_removed(self):
        self.assertIn(
            "RESEARCH_PUBLICATION_GATE_MISSING",
            scan_record("ytresearch/batch.py", "def publish_batch(): pass"),
        )
        self.assertIn(
            "RESEARCH_PUBLICATION_GATE_MISSING",
            scan_record("ytresearch/__main__.py", "def main(): return 0"),
        )

    def test_nonexample_email_is_rejected(self):
        email = "operator" + "@" + "nonexample.invalid"
        self.assertIn("NON_EXAMPLE_EMAIL", scan_record("tests/fixture.py", email))

    def test_web_exact_paths_not_broad_static_allowlist(self):
        self.assertEqual(scan_record("ytresearch/web/static/app.css","body {}"),[])
        self.assertIn("NON_ALLOWLISTED_FILE",scan_record("ytresearch/web/static/private.json","{}"))
        self.assertIn("NON_EXAMPLE_EMAIL",scan_record("ytresearch/web/templates/job.html","x"+"@"+"notexample.invalid"))
        self.assertEqual(scan_record("scripts/install-ytr.ps1","Write-Host 'Plan'"),[])

    def test_font_binary_exception_is_exact(self):
        from tools.check_public_snapshot import FONT_PATH, FONT_SHA256, FONT_SIZE
        import hashlib
        from pathlib import Path
        raw=(Path(__file__).resolve().parents[1]/FONT_PATH).read_bytes()
        self.assertEqual(len(raw),FONT_SIZE)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),FONT_SHA256)
        self.assertIn("NON_ALLOWLISTED_FILE",scan_record("ytresearch/web/static/fonts/other.woff2","binary"))
        self.assertEqual(scan_record("docs/VPS-MAINTENANCE.md","maintenance"),[])

    def test_vps_exact_deployment_paths(self):
        self.assertEqual(scan_record("scripts/install-ytr-vps.sh","#!/bin/bash"),[])
        self.assertEqual(scan_record("config/ytr.Caddyfile.example","admin off"),[])
        self.assertIn("NON_ALLOWLISTED_FILE",scan_record("config/Caddyfile","admin off"))
        self.assertIn("NON_ALLOWLISTED_FILE",scan_record("scripts/secret.env","value"))


if __name__ == "__main__":
    unittest.main()
