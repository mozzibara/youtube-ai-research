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
    "ytresearch/wp5_release_acceptance.py", "ytresearch/wp5_authorization.py",
    "ytresearch/production_controller.py", "ytresearch/wp5_tui_launch.py",
    "tests/test_av_product.py", "tests/test_av_acquire_long.py",
    "tests/test_av_checkpoint.py", "tests/test_av_quality.py",
    "tests/test_av_specialist.py", "tests/test_av_speech.py",
    "tests/test_av_acceptance.py",
})
WORKFLOW = ".github/workflows/unit-tests.yml"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


V1_PIN = "ccb2c2b5871706d53470b8998d077bc4bbe75ac5"
PREVIOUS_PIN = "0acf9c276a31833b5a99b55999cf2aff261f80cc"
TRANSITION_BASE = "82fc39db221cb2a09b51cb8eac11bc7c57f69284"
POLICY_PATHS = frozenset({"docs/FINAL_SCOPE.md", "AGENTS.md", "tools/check_final_scope.py"})


def expected_workflow(raw, pin):
    # Replace only the exact two previous pin literals on the locked step.
    old = f"git show {PREVIOUS_PIN}:tools/check_final_scope.py | python - {PREVIOUS_PIN}".encode("ascii")
    new = f"git show {pin}:tools/check_final_scope.py | python - {pin}".encode("ascii")
    if raw.count(old) != 1 or raw.count(PREVIOUS_PIN.encode("ascii")) != 2:
        raise ValueError("SCOPE_V9_WORKFLOW_ANCHOR")
    return raw.replace(old, new, 1)

def names(raw):
    return {v.decode("utf-8", "strict") for v in raw.split(b"\0") if v}


def main(pin):
    if len(pin) != 40 or any(c not in "0123456789abcdef" for c in pin):
        raise ValueError("SCOPE_PIN_INVALID")
    git("merge-base", "--is-ancestor", V1_PIN, "0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1")
    git("merge-base", "--is-ancestor", "0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1", "333b21c5bf6d71151c696d7375d7493287c0dae3")
    git("merge-base", "--is-ancestor", "333b21c5bf6d71151c696d7375d7493287c0dae3", PREVIOUS_PIN)
    git("merge-base", "--is-ancestor", PREVIOUS_PIN, TRANSITION_BASE)
    git("merge-base", "--is-ancestor", pin, "HEAD")
    if git("rev-parse", pin + "^").decode("ascii").strip() != TRANSITION_BASE:
        raise ValueError("SCOPE_V9_TRANSITION_PARENT")
    transition = names(git("diff", "--name-only", "--no-renames", "-z", TRANSITION_BASE, pin))
    if transition != POLICY_PATHS:
        raise ValueError("SCOPE_V9_TRANSITION_PATHS")
    changed = names(git("diff", "--name-only", "--no-renames", "-z", pin, "HEAD"))
    deleted = names(git("diff", "--name-only", "--no-renames", "--diff-filter=D", "-z", pin, "HEAD"))
    disallowed = changed - MUTABLE - {WORKFLOW}
    # Do not print arbitrary file paths from an untrusted PR.
    if disallowed or deleted:
        print(f"FINAL_SCOPE_BLOCKED disallowed={len(disallowed)} deleted={len(deleted)}")
        return 1
    raw = git("show", TRANSITION_BASE + ":" + WORKFLOW)
    if git("show", "HEAD:" + WORKFLOW) != expected_workflow(raw, pin):
        print("FINAL_SCOPE_BLOCKED workflow_changed")
        return 1
    original = git("show", TRANSITION_BASE + ":docs/DEVELOPMENT.md")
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
