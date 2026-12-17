"""Synthetic tests for the standalone Gate 0 read-only adapter."""
import os
import unittest

from ytresearch import wp5_gate0_readonly as g


class Gate0Tests(unittest.TestCase):
    def test_readonly_denial(self):
        for event, args in (("open", ("fixture", "w", os.O_WRONLY)),
                            ("open", ("fixture", None, os.O_CREAT)),
                            ("os.mkdir", ("fixture",)),
                            ("subprocess.Popen", ()),
                            ("socket.connect", ()),
                            ("sqlite3.connect", ())):
            with self.subTest(event=event), self.assertRaises(g.Blocked):
                g.audit_guard(event, args)
        g.audit_guard("open", ("fixture", "rb", os.O_RDONLY))

    def test_exact_report_projection(self):
        raw = b'    write_once(root, base / "reports" / (digest(raw)[:24] + ".json"), raw)\n'
        start = b"\ndef report(root, bid):\n"
        end = b"\ndef claim(root, base, job):\n"
        # The frozen source contains the same persistence statement in
        # a second function. That statement must remain intact.
        other = b"\ndef another_report(root, bid):\n" + raw
        source = b"prefix\n" + start + raw + b"    return result\n" + end + b"    pass\n" + other
        expected = b"prefix\n" + start + b"    return result\n" + end + b"    pass\n" + other
        self.assertEqual(g.readonly_report_source(source), expected)
        for changed in (b"other", start + raw + raw + end, start + end + other,
                        end + start + raw, source + start):
            with self.assertRaises(g.Blocked):
                g.readonly_report_source(changed)

    def test_candidate_state_excludes_reused_capture(self):
        from unittest.mock import Mock
        def row(pid, source):
            return {"plan_id": pid, "index": 1, "source_key": source,
                    "media_key": source, "batch_id": source,
                    "batch_plan": {"media_sha256": source}}
        a, b, c = row("a", "a"), row("b", "b"), row("c", "c")
        inv = {"rows": [a, b, c], "sources": set(), "media": set(),
               "states": [{"plan_id": "a", "chunk_index": 1, "state": "PENDING"},
                          {"plan_id": "b", "chunk_index": 1, "state": "REUSED_CAPTURE"},
                          {"plan_id": "c", "chunk_index": 1, "state": "PENDING"}]}
        def load(root, pid):
            return None, None, {"source_assets_sha256": pid, "model": "gemini-4-carbon-high",
                               "effort": "high", "profile": "efficiency", "duration_ms": 300000,
                               "max_calls": 1, "chunks": [{}]}
        workflow = Mock(load=load)
        self.assertEqual(g.candidate_counts(None, inv, set(), workflow),
                         {"eligible_already_staged": 2, "distinct_pair_exists": True,
                          "new_plans_created": 0, "selection_frozen": False})
        self.assertFalse(g.candidate_counts(None, inv, {"c"}, workflow)["distinct_pair_exists"])

    def test_json_and_manifest(self):
        self.assertEqual(g.canonical({"b": 2, "a": 1}), b'{"a":1,"b":2}')
        with self.assertRaises(g.Blocked):
            g.strict_json(b'{"a":1,"a":2}')
        self.assertEqual(len(g.BLOBS), 69)
        self.assertEqual(set(g.HISTORICAL), {"r9", "acp", "stopped"})
        self.assertEqual(g.git_blob(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")


    def test_frozen_import_and_readonly_report_in_isolated_python(self):
        import subprocess
        import sys
        import tempfile
        import zipfile
        from pathlib import Path
        repo = Path(__file__).resolve().parents[1]
        child = r'''
import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch

repo = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(
    "gate0_fixture", repo / "ytresearch" / "wp5_gate0_readonly.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
files = g.source_bytes(Path(sys.argv[2]))
assert len(files) == 69
sys.addaudithook(g.audit_guard)
sys.meta_path.insert(0, g.FrozenLoader(files))
from ytresearch import research_batch as b, production_controller as p
from ytresearch import wp5_final_preflight as preflight
from ytresearch import wp5_static_media as static
from ytresearch import wp5_observation_contract as observation
assert callable(p.inventory) and callable(preflight.selection_evidence)
assert callable(static.inspect_local_executable)
plan = {"reference_sha256": None, "reference_kind": "UNVERIFIED",
        "jobs": [{"id": "j01", "model": "gemini-4-carbon-high", "effort": "high"}]}
class Absent:
    def exists(self):
        return False
with patch.object(b, "load_plan", return_value=(None, Path("fixture"), plan)), \
     patch.object(b, "safe_path", return_value=Absent()), \
     patch.object(b, "write_once", side_effect=AssertionError("unexpected write")):
    report = b.report(None, "synthetic")
    assert report["jobs"][0]["status"] == "PENDING"
for fn, args, expected in (
        (b.require_live_model_verification, ("gemini-4-carbon-high", "high"),
         "WP5_LIVE_MODEL_EVIDENCE_REQUIRED"),
        (observation.require_isolated_preparation, (),
         "WP5_ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED")):
    try:
        fn(*args)
    except b.BatchError as exc:
        assert str(exc) == expected
    else:
        raise AssertionError("live fence unexpectedly open")
try:
    open(repo / "unwanted-gate0-fixture", "xb")
except g.Blocked:
    pass
else:
    raise AssertionError("write not denied")
print("FROZEN_READONLY_IMPORT_PASS")
'''
        # Read exact pinned Git objects, not a mutable checkout or CRLF files.
        # CI fetches history at checkout; this test itself is network-free.
        with tempfile.TemporaryDirectory() as tmp:
            frozen = Path(tmp).resolve() / "frozen.zip"
            # ZIP branch is portable; the directory branch intentionally
            # requires a local Windows fixed drive in the operator adapter.
            with zipfile.ZipFile(frozen, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for name, expected in g.BLOBS.items():
                    raw = subprocess.run(
                        ["git", "show", g.FROZEN + ":ytresearch/" + name],
                        cwd=repo, capture_output=True, check=True, timeout=15,
                    ).stdout
                    self.assertEqual(g.git_blob(raw), expected, name)
                    archive.writestr("youtube-ai-research-" + g.FROZEN + "/ytresearch/" + name, raw)
            completed = subprocess.run(
                [sys.executable, "-I", "-S", "-B", "-c", child, str(repo), str(frozen)],
                cwd=repo, capture_output=True, text=True, timeout=60,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("FROZEN_READONLY_IMPORT_PASS", completed.stdout)
        self.assertFalse((repo / "unwanted-gate0-fixture").exists())
