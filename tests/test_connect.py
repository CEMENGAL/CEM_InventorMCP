"""connect attaches to a running Inventor and launches one only when INVENTOR_AUTOSTART=1 (docs/decisions/0002).
The server touches no COM before a tool needs it."""
import importlib

import pytest

from fake_inventor import part_app
from src import inventor_api


@pytest.fixture
def com(monkeypatch):
    calls = []
    state = {"running": None}

    def get_active(progid):
        calls.append(("GetActiveObject", progid))
        if state["running"] is None:
            raise OSError("Operation unavailable")
        return state["running"]

    def dispatch(progid):
        calls.append(("Dispatch", progid))
        return part_app()[0]

    monkeypatch.setattr(inventor_api.win32com.client, "GetActiveObject", get_active)
    monkeypatch.setattr(inventor_api.win32com.client, "Dispatch", dispatch)
    monkeypatch.delenv("INVENTOR_AUTOSTART", raising=False)
    return calls, state


def test_connect_attaches_to_a_running_inventor(com):
    calls, state = com
    state["running"] = part_app()[0]
    conn = inventor_api.InventorConnection()
    assert conn.connect() == "Connected to running Inventor 2024.3"
    assert calls == [("GetActiveObject", "Inventor.Application")]


def test_connect_never_launches_inventor_by_default(com):
    calls, state = com
    conn = inventor_api.InventorConnection()
    with pytest.raises(RuntimeError, match="not running"):
        conn.connect()
    assert ("Dispatch", "Inventor.Application") not in calls
    assert not conn.is_connected()


def test_connect_launches_inventor_when_autostart_is_set(com, monkeypatch):
    calls, state = com
    monkeypatch.setenv("INVENTOR_AUTOSTART", "1")
    conn = inventor_api.InventorConnection()
    assert conn.connect() == "Started Inventor 2024.3"
    assert calls[-1] == ("Dispatch", "Inventor.Application")


def test_importing_the_server_touches_no_com(com):
    calls, state = com
    from src import server
    importlib.reload(server)
    assert calls == []
    assert server.inv._app is None
