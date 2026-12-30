"""CI scope: may this run skip the offline suite because only documentation changed?

Standard library only. Anything that cannot be verified means "full".
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

WORKFLOW = "unit-tests.yml"
SHA = re.compile(r"[0-9a-f]{40}\Z")
# A unit test reads this document, so changing it needs the suite.
READ_BY_TESTS = {"docs/FINAL_SCOPE.md"}
RUNS_CHECKED = 20


def docs_only(paths) -> bool:
    return bool(paths) and all(
        path == "README.md"
        or (path.startswith("docs/") and path.endswith(".md") and path not in READ_BY_TESTS)
        for path in paths
    )


def full_success(jobs) -> bool:
    """Both operating systems really ran the offline suite (a skip is not a pass)."""
    tests = [job for job in jobs if job["name"].startswith("offline-tests (")]
    return all(job["conclusion"] == "success" for job in tests) and all(
        any(system in job["name"] for job in tests) for system in ("ubuntu", "windows")
    )


def git(*args) -> str:
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout.decode("utf-8")


def commit(value) -> str:
    if not isinstance(value, str) or not SHA.match(value):
        raise ValueError("COMMIT_UNAVAILABLE")
    return value


def validated_ancestor(head, repository, get):
    """Nearest ancestor of head whose run of this workflow passed the full suite."""
    base = "/repos/" + repository + "/actions"
    runs = {}
    for run in get(base + "/workflows/" + WORKFLOW + "/runs?status=success&per_page=100")["workflow_runs"]:
        runs.setdefault(run["head_sha"], []).append(run["id"])
    checked = 0
    for sha in git("rev-list", head).split()[1:]:
        for run_id in runs.get(sha, []):
            if full_success(get(base + "/runs/%d/jobs?per_page=100" % run_id)["jobs"]):
                return sha
            checked += 1
            if checked >= RUNS_CHECKED:
                return None
    return None


def decide(event_name, event, repository, get) -> str:
    try:
        if event_name == "push":
            base, head = commit(event["before"]), commit(event["after"])
        elif event_name == "pull_request":
            head = commit(event["pull_request"]["head"]["sha"])
            base = validated_ancestor(head, repository, get)
        else:
            return "full"
        if base:
            # --no-renames: moving code into docs/ must show the removed code.
            changed = git("diff", "--name-only", "--no-renames", "-z", base, head, "--")
            if docs_only([path for path in changed.split("\0") if path]):
                return "docs"
    except Exception as error:
        print("CI_SCOPE_UNVERIFIED " + type(error).__name__, file=sys.stderr)
    return "full"


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ytr-ci-scope"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    url = os.environ.get("GITHUB_API_URL", "https://api.github.com") + path
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def gate(env) -> bool:
    """The required check: the audit passed, and the tests passed or were rightly skipped."""
    if env.get("AUDIT") != "success":
        return False
    return env.get("TESTS") == "success" or (
        env.get("CHANGES") == "success" and env.get("SCOPE") == "docs" and env.get("TESTS") == "skipped"
    )


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["gate"]:
        passed = gate(os.environ)
        print("CI_GATE_PASS" if passed else "CI_GATE_FAIL")
        return 0 if passed else 1
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    except (KeyError, OSError, ValueError):
        event = {}
    scope = decide(os.environ.get("GITHUB_EVENT_NAME"), event, os.environ.get("GITHUB_REPOSITORY", ""), api)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write("scope=" + scope + "\n")
    print("CI_SCOPE " + scope)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
