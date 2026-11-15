"""No tool saves a document unless the user gives an explicit path, and nothing is saved or exported under ACC
(docs/decisions/0003, root 0042)."""
import pytest

from src import server


@pytest.mark.parametrize("path", ["", "   "])
def test_save_without_a_path_refuses_and_saves_nothing(inventor, path):
    app, doc, journal = inventor
    with pytest.raises(ValueError, match="explicit path"):
        server.save_document(path)
    assert journal == []


def test_save_with_a_path_saves_as_that_file(inventor, tmp_path):
    app, doc, journal = inventor
    target = tmp_path / "plate.ipt"
    assert "Saved as" in server.save_document(str(target))
    assert doc.saved_as == (str(target), False)
    assert ("call", "Document", "Save") not in journal


@pytest.mark.parametrize("path", [r"C:\DC\ACCDocs\CEMENGAL\Project\plate.ipt", "c:/dc/accdocs/x/plate.ipt"])
def test_save_refuses_a_path_under_acc(inventor, path):
    app, doc, journal = inventor
    with pytest.raises(ValueError, match="ACC"):
        server.save_document(path)
    assert journal == []


def test_export_refuses_a_path_under_acc(inventor):
    app, doc, journal = inventor
    with pytest.raises(ValueError, match="ACC"):
        server.export_document(r"C:\DC\ACCDocs\CEMENGAL\Project\plate.step", "STEP")
    assert journal == []


# --- QA finding (Medium): a path that RESOLVES under ACC is refused too (docs/decisions/0003) -------------------

import os
import re
import subprocess

TOOLS = [("save", lambda p: server.save_document(p)), ("export", lambda p: server.export_document(p, "STEP"))]
TOOL_IDS = [t[0] for t in TOOLS]


def refused(verb, call, path, journal):
    """The unchanged message, naming the path as typed, and no COM call."""
    with pytest.raises(ValueError, match=re.escape(f"Refusing to {verb} under ACC (an ACCDocs folder): {path}")):
        call(path)
    assert journal == []


def junction(link, target):
    target.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    return link


@pytest.fixture
def acc(tmp_path):
    r"""A local folder laid out like the Desktop Connector's: <tmp>\DC\ACCDocs\Org\Project."""
    folder = tmp_path / "DC" / "ACCDocs" / "Org" / "Project"
    folder.mkdir(parents=True)
    return folder


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
@pytest.mark.parametrize("path", [
    r"C:\DC\ACCDocs.\Org\plate.ipt",          # Windows strips the trailing dot
    r"C:\DC\ACCDocs. . \Org\plate.ipt",       # and trailing dots and spaces
    r"C:\DC\ACCDocs \Org\plate.ipt",
    r"\server\share\DC\ACCDocs\Org\plate.ipt",
    r"\?\C:\DC\ACCDocs\Org\plate.ipt",
    r"D:/dc/ACCDOCS/org/plate.ipt",
], ids=["trailing-dot", "dots-and-spaces", "trailing-space", "unc", "long-path-prefix", "drive-case"])
def test_a_spelled_variant_of_acc_is_refused(inventor, verb, call, path):
    refused(verb, call, path, inventor[2])


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
def test_a_relative_path_inside_acc_is_refused(inventor, acc, monkeypatch, verb, call):
    monkeypatch.chdir(acc)
    refused(verb, call, "plate.ipt", inventor[2])
    refused(verb, call, r"..\Other\plate.ipt", inventor[2])


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
def test_a_relative_path_climbing_into_acc_is_refused(inventor, acc, monkeypatch, verb, call):
    monkeypatch.chdir(acc.parents[2])  # <tmp>\DC
    refused(verb, call, r"ACCDocs\Org\plate.ipt", inventor[2])


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
def test_a_junction_into_acc_is_refused(inventor, acc, tmp_path, verb, call):
    link = junction(tmp_path / "parts", acc)
    try:
        refused(verb, call, str(link / "plate.ipt"), inventor[2])
        refused(verb, call, str(link / "new" / "deeper" / "plate.ipt"), inventor[2])  # the tail need not exist
    finally:
        os.rmdir(link)  # the junction only, never its target


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
def test_a_directory_symlink_into_acc_is_refused(inventor, acc, tmp_path, verb, call):
    link = tmp_path / "linked"
    try:
        os.symlink(acc, link, target_is_directory=True)
    except OSError:
        pytest.skip("this machine refuses symlinks without the privilege")
    refused(verb, call, str(link / "plate.ipt"), inventor[2])


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
def test_an_8dot3_short_name_of_acc_is_refused(inventor, acc, verb, call):
    import win32api
    short = win32api.GetShortPathName(str(acc))
    if "accdocs" in short.lower():
        pytest.skip("8.3 short names are disabled on this volume")
    refused(verb, call, os.path.join(short, "plate.ipt"), inventor[2])


@pytest.mark.parametrize("verb, call", TOOLS, ids=TOOL_IDS)
def test_a_folder_merely_named_like_acc_is_allowed(inventor, tmp_path, verb, call):
    """Only a whole ACCDocs segment counts, not ACCDocsBackup or MyACCDocs."""
    for name in ("ACCDocsBackup", "MyACCDocs"):
        target = tmp_path / name / "plate.ipt"
        target.parent.mkdir()
        try:
            call(str(target))
        except Exception as exc:  # the fake has no translator for export; only the ACC refusal matters here
            assert "under ACC" not in str(exc)


def test_a_save_goes_to_the_resolved_path(inventor, tmp_path, monkeypatch):
    app, doc, journal = inventor
    real = tmp_path / "real"
    link = junction(tmp_path / "via", real)
    try:
        server.save_document(str(link / "plate.ipt"))
        assert doc.saved_as == (os.path.realpath(real / "plate.ipt"), False)
        monkeypatch.chdir(real)
        server.save_document("rel.ipt")
        assert doc.saved_as == (os.path.realpath(real / "rel.ipt"), False)
    finally:
        os.rmdir(link)
