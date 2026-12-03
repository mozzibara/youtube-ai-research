"""Minimal locked product scope check, executed from an immutable policy commit."""
from __future__ import annotations

import subprocess
import sys

# Exact paths, not a prefix allowing arbitrary new modules. These are
# eligible only for R01-R06 and are not authorization for live execution.
MUTABLE = frozenset({
    "README.md", "docs/DEVELOPMENT.md",
    "requirements-multimodal.txt", "requirements-dev.txt",
    "ytresearch/av_source.py", "ytresearch/av_acquire.py",
    "ytresearch/av_visual.py", "ytresearch/av_extract.py",
    "ytresearch/av_structure.py", "ytresearch/av_bundle.py",
    "ytresearch/av_product.py", "ytresearch/av_checkpoint.py",
    "ytresearch/av_cli.py", "ytresearch/__main__.py",
    "ytresearch/av_fixture.py", "ytresearch/av_quality.py",
    "ytresearch/av_specialist.py", "ytresearch/av_speech.py",
    "tests/test_av_product.py", "tests/test_av_acquire_long.py",
    "tests/test_av_checkpoint.py", "tests/test_av_quality.py",
    "tests/test_av_specialist.py", "tests/test_av_speech.py",
    "tests/test_av_acceptance.py",
})
WORKFLOW = ".github/workflows/unit-tests.yml"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def expected_workflow(raw, pin):
    # The single authorized wiring delta after the policy commit.
    before = b"          persist-credentials: false\n      - name: Set up Python 3.12\n"
    after = b"          persist-credentials: false\n          fetch-depth: 0\n      - name: Set up Python 3.12\n"
    anchor = b"        run: python -m tools.check_public_snapshot\n"
    step = (
        "      - name: Enforce locked final product scope (PR 31)\n"
        "        if: (github.event_name == 'pull_request' && github.event.pull_request.number == 31) || (github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/feature/wp1-research-batch')\n"
        "        shell: bash\n"
        "        run: |\n"
        "          set -o pipefail\n"
        f"          git show {pin}:tools/check_final_scope.py | python - {pin}\n"
    ).encode("ascii")
    if raw.count(before) != 1 or raw.count(anchor) != 1:
        raise ValueError("SCOPE_WORKFLOW_ANCHOR")
    return raw.replace(before, after, 1).replace(anchor, anchor + step, 1)


def names(raw):
    return {v.decode("utf-8", "strict") for v in raw.split(b"\0") if v}


def main(pin):
    if len(pin) != 40 or any(c not in "0123456789abcdef" for c in pin):
        raise ValueError("SCOPE_PIN_INVALID")
    git("merge-base", "--is-ancestor", pin, "HEAD")
    changed = names(git("diff", "--name-only", "--no-renames", "-z", pin, "HEAD"))
    deleted = names(git("diff", "--name-only", "--no-renames", "--diff-filter=D", "-z", pin, "HEAD"))
    disallowed = changed - MUTABLE - {WORKFLOW}
    # Do not print arbitrary file paths from an untrusted PR.
    if disallowed or deleted:
        print(f"FINAL_SCOPE_BLOCKED disallowed={len(disallowed)} deleted={len(deleted)}")
        return 1
    raw = git("show", pin + ":" + WORKFLOW)
    if git("show", "HEAD:" + WORKFLOW) != expected_workflow(raw, pin):
        print("FINAL_SCOPE_BLOCKED workflow_changed")
        return 1
    original = git("show", pin + ":docs/DEVELOPMENT.md")
    if not git("show", "HEAD:docs/DEVELOPMENT.md").startswith(original):
        print("FINAL_SCOPE_BLOCKED development_history_changed")
        return 1
    print(f"FINAL_SCOPE_PASS changed={len(changed)} locked_policy={pin}")
    return 0


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("SCOPE_PIN_REQUIRED")
        result = main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError, UnicodeError):
        print("FINAL_SCOPE_BLOCKED invalid_pin_or_git_evidence")
        result = 1
    raise SystemExit(result)
