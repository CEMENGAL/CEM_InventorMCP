"""Every hunk that changes an upstream file carries a '# Cemengal' marker in its added lines (docs/decisions/0001).

Diffs the working tree against upstream/main with git's default three lines of context, as a reviewer reads it.
Skips cleanly where the upstream ref is absent (a clone without the remote, a CI-like run).
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
UPSTREAM = "upstream/main"
UPSTREAM_FILES = ["src/server.py", "src/inventor_api.py", "src/__init__.py", "pyproject.toml"]


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf-8")


def upstream_available():
    return shutil.which("git") is not None and git("rev-parse", "--verify", "-q", UPSTREAM).returncode == 0


def unmarked_hunks(diff: str):
    """(file, hunk header) for each hunk whose added lines never mention Cemengal."""
    found, file, header, marked = [], None, None, True
    for line in diff.splitlines() + ["@@ end"]:
        if line.startswith("@@") or line.startswith("diff --git"):
            if header is not None and not marked:
                found.append((file, header))
            header, marked = (line, False) if line.startswith("@@ ") else (None, True)
        if line.startswith("+++ "):
            file = line[6:] if line.startswith("+++ b/") else line[4:]
        elif header is not None and line.startswith("+") and "Cemengal" in line:
            marked = True
    return found


def test_the_checker_finds_an_unmarked_hunk():
    diff = ("diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n"
            "@@ -1,2 +1,3 @@\n a\n+b  # Cemengal: why\n c\n"
            "@@ -9,2 +10,3 @@\n d\n+e\n f\n")
    assert unmarked_hunks(diff) == [("x.py", "@@ -9,2 +10,3 @@")]


@pytest.mark.skipif(not upstream_available(), reason=f"no {UPSTREAM} ref (git fetch upstream to run this check)")
def test_every_changed_upstream_hunk_is_marked():
    run = git("diff", UPSTREAM, "--", *UPSTREAM_FILES)
    assert run.returncode == 0, run.stderr
    assert unmarked_hunks(run.stdout) == []
