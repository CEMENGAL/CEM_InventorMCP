"""Cemengal: connect attaches to a running Inventor and nothing here launches one (docs/decisions/0002, CEMENGAL/CEM_Workspace#71).
The server touches no COM before a tool needs it."""
import importlib
import re
from pathlib import Path

import pytest

from fake_inventor import part_app
from src import inventor_api

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def com(monkeypatch):
    import win32com.client

    calls = []
    state = {"running": None}

    def get_active(progid):
        calls.append(("GetActiveObject", progid))
        if state["running"] is None:
            raise OSError("Operation unavailable")
        return state["running"]

    monkeypatch.setattr(win32com.client, "GetActiveObject", get_active)
    monkeypatch.setattr(win32com.client, "Dispatch", lambda progid: calls.append(("Dispatch", progid)))
    return calls, state


def test_connect_attaches_to_a_running_inventor(com):
    calls, state = com
    state["running"] = part_app()[0]
    conn = inventor_api.InventorConnection()
    assert conn.connect() == "Connected to running Inventor 2024.3"
    assert calls == [("GetActiveObject", "Inventor.Application")]


@pytest.mark.parametrize("autostart", [None, "1"])
def test_connect_never_launches_inventor(com, monkeypatch, autostart):
    """INVENTOR_AUTOSTART=1 launched it until #71; a computer that still has it set is not listened to."""
    calls, state = com
    if autostart:
        monkeypatch.setenv("INVENTOR_AUTOSTART", autostart)
    conn = inventor_api.InventorConnection()
    with pytest.raises(RuntimeError, match=r"^Inventor is not running\. Start Inventor, then call connect again\.$"):
        conn.connect()
    assert calls == [("GetActiveObject", "Inventor.Application")]
    assert not conn.is_connected()


def test_importing_the_server_touches_no_com(com):
    calls, state = com
    from src import server
    importlib.reload(server)
    assert calls == []
    assert server.inv._app is None


def code_lines():
    for path in [*(REPO / "src").glob("*.py"), *(REPO / "cem_inventor_mcp").glob("*.py")]:
        for line in path.read_text(encoding="utf-8").splitlines():
            yield path.relative_to(REPO).as_posix(), line.split("#")[0]


def test_no_code_can_launch_inventor():
    assert [(f, line) for f, line in code_lines() if re.search(r"\bDispatch(Ex)?\(|CoCreateInstance|INVENTOR_AUTOSTART|Popen", line)] == []


def test_only_the_local_mode_asks_com_for_whatever_inventor_answers():
    assert [f for f, line in code_lines() if re.search(r"\bGetActiveObject\(|\bGetObject\(", line)] == ["src/inventor_api.py"]
