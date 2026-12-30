"""Documentation-only CI scoping and the workflow that depends on it (offline)."""
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tools import ci_scope

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/unit-tests.yml"
REPOSITORY = "owner/name"


def jobs(ubuntu="success", windows="success"):
    return [{"name": "public-source-audit", "conclusion": "success"},
            {"name": "offline-tests (ubuntu-latest, 3.12)", "conclusion": ubuntu},
            {"name": "offline-tests (windows-latest, 3.12)", "conclusion": windows}]


SKIPPED = [{"name": "public-source-audit", "conclusion": "success"},
           {"name": "offline-tests", "conclusion": "skipped"}]


class PathTests(unittest.TestCase):
    def test_only_markdown_under_docs_and_the_readme_are_documentation(self):
        self.assertTrue(ci_scope.docs_only(["README.md", "docs/a.md", "docs/deep/b.md"]))
        for path in ("AGENTS.md", "docs/a.png", "docs/a.py", "notes.md", "ytresearch/x.py",
                     ".github/workflows/unit-tests.yml", "docs/FINAL_SCOPE.md", "sub/README.md"):
            with self.subTest(path=path):
                self.assertFalse(ci_scope.docs_only(["docs/a.md", path]))
        self.assertFalse(ci_scope.docs_only([]))

    def test_full_success_needs_both_operating_systems(self):
        self.assertTrue(ci_scope.full_success(jobs()))
        self.assertFalse(ci_scope.full_success(jobs(windows="failure")))
        self.assertFalse(ci_scope.full_success(jobs()[:2]))
        self.assertFalse(ci_scope.full_success(SKIPPED))


class ScopeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        self.git("init", "-q")
        self.code = self.commit("tool.py", "1\n")
        self.doc1 = self.commit("docs/a.md", "1\n")
        self.doc2 = self.commit("README.md", "1\n")
        self.runs = {}
        self.asked = []

    def git(self, *args):
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
        return subprocess.run(["git", *identity, *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, name, content):
        path = self.root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(content)
        self.git("add", "-A")
        self.git("commit", "-qm", name)
        return self.git("rev-parse", "HEAD")

    def get(self, path):
        self.asked.append(path)
        if "/workflows/unit-tests.yml/runs" in path:
            return {"workflow_runs": [{"id": i, "head_sha": sha} for i, (sha, _) in self.runs.items()]}
        return {"jobs": self.runs[int(path.split("/runs/")[1].split("/")[0])][1]}

    def decide(self, name, event, get=None):
        with redirect_stderr(io.StringIO()):
            return ci_scope.decide(name, event, REPOSITORY, get or self.get)

    def push(self, before, after):
        return self.decide("push", {"before": before, "after": after})

    def pull(self, head, **kwargs):
        return self.decide("pull_request", {"pull_request": {"head": {"sha": head}}}, **kwargs)

    def test_push_compares_before_and_after(self):
        self.assertEqual(self.push(self.code, self.doc2), "docs")
        code = self.commit("tool.py", "2\n")
        self.assertEqual(self.push(self.doc2, code), "full")
        for before in ("0" * 40, "f" * 40, "--output=x", None):
            with self.subTest(before=before):
                self.assertEqual(self.push(before, self.doc2), "full")
        self.assertFalse((self.root / "x").exists())

    def test_renaming_code_into_docs_is_not_documentation(self):
        self.git("mv", "tool.py", "docs/tool.md")
        self.git("commit", "-qm", "rename")
        self.assertEqual(self.push(self.doc2, self.git("rev-parse", "HEAD")), "full")

    def test_manual_runs_and_unknown_events_are_full(self):
        for name in ("workflow_dispatch", "schedule", None):
            self.assertEqual(self.decide(name, {}), "full")

    def test_pull_request_uses_the_nearest_ancestor_that_really_ran_the_suite(self):
        self.runs = {1: (self.code, jobs()), 2: (self.doc1, SKIPPED)}
        self.assertEqual(self.pull(self.doc2), "docs")
        self.assertIn("/repos/owner/name/actions/runs/1/jobs?per_page=100", self.asked)
        code = self.commit("tool.py", "2\n")
        head = self.commit("docs/a.md", "2\n")
        # The code commit never passed, so the difference from the validated one includes it.
        self.assertEqual(self.pull(head), "full")
        self.runs[3] = (code, jobs())
        self.assertEqual(self.pull(head), "docs")

    def test_pull_request_without_a_verifiable_ancestor_is_full(self):
        self.assertEqual(self.pull(self.doc2), "full")
        self.runs = {1: (self.code, jobs(windows="failure")), 2: (self.doc2, jobs())}
        self.assertEqual(self.pull(self.doc2), "full")

        def broken(path):
            raise OSError("offline")
        self.assertEqual(self.pull(self.doc2, get=broken), "full")

    def test_main_writes_the_scope_and_falls_back_to_full(self):
        event = self.root.parent / (self.root.name + ".event.json")
        output = self.root.parent / (self.root.name + ".output")
        self.addCleanup(event.unlink, True)
        self.addCleanup(output.unlink, True)
        env = {"GITHUB_EVENT_NAME": "push", "GITHUB_EVENT_PATH": str(event),
               "GITHUB_OUTPUT": str(output), "GITHUB_REPOSITORY": REPOSITORY}
        for content, expected in ((json.dumps({"before": self.code, "after": self.doc2}), "docs"),
                                  ("not json", "full")):
            event.write_text(content)
            output.write_text("")
            with patch.dict(os.environ, env), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(ci_scope.main([]), 0)
            self.assertEqual(output.read_text(), "scope=%s\n" % expected)


class GateTests(unittest.TestCase):
    def passes(self, audit, tests, changes="success", scope="full"):
        env = {"AUDIT": audit, "TESTS": tests, "CHANGES": changes, "SCOPE": scope}
        with patch.dict(os.environ, env), redirect_stdout(io.StringIO()):
            return ci_scope.main(["gate"]) == 0

    def test_gate_accepts_only_real_success_or_a_documentation_skip(self):
        self.assertTrue(self.passes("success", "success"))
        self.assertTrue(self.passes("success", "skipped", scope="docs"))
        self.assertTrue(self.passes("success", "success", changes="failure", scope=""))
        for case in (("failure", "success"), ("cancelled", "success"), ("skipped", "skipped", "success", "docs"),
                     ("success", "failure"), ("success", "cancelled", "success", "docs"),
                     ("success", "skipped"), ("success", "skipped", "failure", "docs"),
                     ("success", "failure", "success", "docs")):
            with self.subTest(case=case):
                self.assertFalse(self.passes(*case))


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")
        body = cls.text.split("\njobs:\n", 1)[1]
        parts = re.split(r"(?m)^  ([a-z-]+):\n", body)
        cls.jobs = dict(zip(parts[1::2], parts[2::2]))

    def test_no_path_filter_can_leave_the_required_check_pending(self):
        self.assertNotIn("paths-ignore", self.text)
        self.assertNotRegex(self.text, r"(?m)^\s+paths:")
        self.assertEqual(list(self.jobs), ["changes", "public-source-audit", "offline-tests", "ci-gate"])

    def test_job_conditions(self):
        audit, tests, gate = (self.jobs[n] for n in ("public-source-audit", "offline-tests", "ci-gate"))
        self.assertIn("needs: changes\n", audit)
        self.assertIn("if: ${{ !cancelled() }}", audit)
        self.assertIn("needs: [changes, public-source-audit]", tests)
        self.assertIn("if: ${{ !cancelled() && needs.public-source-audit.result == 'success' "
                      "&& needs.changes.outputs.scope != 'docs' }}", tests)
        self.assertIn("os: [ubuntu-latest, windows-latest]", tests)
        self.assertIn("needs: [changes, public-source-audit, offline-tests]", gate)
        self.assertIn("if: ${{ always() }}", gate)
        self.assertIn("python3 -m tools.ci_scope gate", gate)
        for name, source in (("AUDIT", "needs.public-source-audit.result"), ("TESTS", "needs.offline-tests.result"),
                             ("CHANGES", "needs.changes.result"), ("SCOPE", "needs.changes.outputs.scope")):
            self.assertIn("%s: ${{ %s }}" % (name, source), gate)
        self.assertIn("scope: ${{ steps.scope.outputs.scope }}", self.jobs["changes"])
        self.assertIn("fetch-depth: 0", self.jobs["changes"])
        self.assertIn("actions: read", self.jobs["changes"])

    def test_a_later_push_cannot_cancel_an_untested_one(self):
        self.assertIn("github.event.pull_request.number || github.run_id", self.text)

    def test_locked_scope_step_is_unchanged(self):
        self.assertIn("git show 61f95c63bf8eb955098b8a644da5fcae81fc0c1e:tools/check_final_scope.py",
                      self.jobs["public-source-audit"])

    def test_yaml_parses(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        parsed = yaml.safe_load(self.text)
        self.assertEqual(set(parsed["jobs"]), set(self.jobs))
        self.assertEqual(parsed["name"], "Public offline regression CI")


if __name__ == "__main__":
    unittest.main()
