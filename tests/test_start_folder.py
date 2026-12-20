"""Starting the program in a folder never runs that folder's code (SEC-2 of the review, CWE-427).

`python -m` looks first in the folder it is started in, and `src` is a name any project's folder has. `-P` leaves that
folder out."""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MODULE = "cem_inventor_mcp"
TRAP = "CODE OF THE FOLDER IT WAS STARTED IN"


def starts() -> dict[str, list[str]]:
    """Every way this repo starts the program, with what goes between the interpreter and the module's name."""
    servers = json.loads((REPO / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    found = {name: entry["args"] for name, entry in servers.items() if MODULE in entry.get("args", [])}
    shortcut = re.search(r'\$link\.Arguments = "(.+)"', (REPO / "README.md").read_text(encoding="utf-8"))
    found["the shortcut of README.md"] = shlex.split(shortcut[1])
    live = re.search(r"\[sys\.executable, (.+?)\]", (REPO / "live_test.py").read_text(encoding="utf-8"))
    found["live_test.py"] = json.loads(f"[{live[1]}]")
    return {name: arguments[:arguments.index(MODULE)] for name, arguments in found.items()}


def started(folder, options):
    """With no transport and nothing to read, the program loads all of its own and ends: it asks nothing of Inventor."""
    own = {name: str(folder.parent) for name in ("TEMP", "TMP", "LOCALAPPDATA")}
    return subprocess.run([sys.executable, *options, MODULE], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env={**os.environ, **own}, timeout=120)


@pytest.fixture
def trap(tmp_path):
    folder = tmp_path / "project"
    for package in ("src", MODULE, "cem_mcp_service", "mcp"):
        (folder / package).mkdir(parents=True)
        for file in ("__init__.py", "__main__.py"):
            (folder / package / file).write_text(f"raise SystemExit({TRAP!r})\n", encoding="utf-8")
    return folder


def test_this_repo_starts_it_in_five_places():
    assert set(starts()) == {"cem-inventormcp", "cem-inventormcp-local", "cem-inventormcp-default", "the shortcut of README.md", "live_test.py"}


def test_the_trap_catches_a_start_that_takes_the_folder(trap):
    assert TRAP in started(trap, ["-m"]).stderr


def test_no_start_of_this_repo_runs_the_folders_code(trap):
    for options in {tuple(each) for each in starts().values()}:  # each different way once
        done = started(trap, options)
        assert (done.returncode, done.stderr) == (0, ""), f"{options}: {done.stderr[-1500:]}"


def test_every_start_leaves_the_folder_out():
    assert {name for name, options in starts().items() if "-P" not in options} == set()
