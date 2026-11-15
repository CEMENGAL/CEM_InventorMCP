"""SEC-1 (CWE-59), as in CEM_AutocadMCP: the prune never follows, and never deletes through, a reparse point, and no
write goes through one. Other accounts may have Modify on %TEMP%\\Cemengal. Junctions need no privilege
(mklink /J); a file symlink needs one, so that case skips when the machine refuses it."""
import os
import subprocess

import pytest

from src.temp_files import TempFolder
from test_temp_files import write


@pytest.fixture
def links():
    """Junctions made by a test, removed (the link only, never its target) when it ends."""
    made = []

    def junction(link, target):
        link.parent.mkdir(parents=True, exist_ok=True)
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
        made.append(link)
        return link

    yield junction
    for link in reversed(made):
        try:
            os.rmdir(link)  # removes a junction, not what it points to
        except OSError:
            pass


def victims(folder):
    """The user's files outside the temp folder: old and large, so every prune rule would take them."""
    return [write(folder / "notes.log", 100, 30), write(folder / "big.bin", 1000, 1),
            write(folder / "deep" / "old.txt", 10, 30)]


CASES = ["subfolder", "nested subfolder", "root", "Cemengal parent"]


def build(tmp_path, links, case):
    base = tmp_path / "temp"
    root = base / "Cemengal" / "InventorMCP"
    outside = tmp_path / "outside"
    link = {"subfolder": root / "linked", "nested subfolder": root / "Kind" / "deep" / "linked",
            "root": root, "Cemengal parent": base / "Cemengal"}[case]
    target = outside / "InventorMCP" if case == "Cemengal parent" else outside
    mine = victims(target)
    links(link, outside)
    own = write(root / "old-own.log", 10, 30) if case in ("subfolder", "nested subfolder") else None
    return base, mine, own


@pytest.mark.parametrize("case", CASES)
def test_the_prune_follows_no_junction(tmp_path, links, case):
    base, mine, own = build(tmp_path, links, case)
    TempFolder("InventorMCP", base=base, max_bytes=50).prune()
    assert [p.name for p in mine if not p.exists()] == []
    if own is not None:
        assert not own.exists()  # the folder's own stale file is still pruned


def test_a_file_symlink_is_neither_followed_nor_deleted(tmp_path):
    folder = TempFolder("InventorMCP", base=tmp_path / "temp")
    target = write(tmp_path / "outside" / "precious.log", 10, 30)
    link = folder.root / "link.log"
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link)
    except OSError:
        pytest.skip("this machine refuses file symlinks without the privilege")
    folder.prune()
    assert target.exists() and os.path.lexists(link)


WRITES = [("root", lambda f: f.log_path("server")), ("Cemengal parent", lambda f: f.log_path("server")),
          ("artefact folder", lambda f: f.artefact_dir("Scripts"))]


@pytest.mark.parametrize("case, write_call", WRITES, ids=[w[0] for w in WRITES])
def test_no_write_goes_through_a_junction(tmp_path, links, case, write_call):
    base, outside = tmp_path / "temp", tmp_path / "outside"
    root = base / "Cemengal" / "InventorMCP"
    link = {"root": root, "Cemengal parent": base / "Cemengal", "artefact folder": root / "Scripts"}[case]
    if case == "artefact folder":
        root.mkdir(parents=True)
    links(link, outside)
    before = sorted(p.relative_to(outside) for p in outside.rglob("*"))
    with pytest.raises(ValueError, match="junction or link"):
        write_call(TempFolder("InventorMCP", base=base))
    assert sorted(p.relative_to(outside) for p in outside.rglob("*")) == before
