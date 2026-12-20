"""One session is one Inventor: its connection, its transaction and the variables execute_python keeps are its own
(CEMENGAL/CEM_Workspace#71)."""
import asyncio
import gc
import sys
import weakref

import pytest

from cem_inventor_mcp.session import Session
from direct import Direct, outcome
from fake_inventor import modelling_app
from src import inventor_api, server


def say(session, name, **arguments):
    return asyncio.run(outcome(Direct(session), name, arguments))


@pytest.fixture
def two():
    """Two sessions and the journals of their Inventors."""
    (one, _, first), (other, _, second) = modelling_app(), modelling_app()
    return Session(lambda: one), Session(lambda: other), first, second


def test_what_one_session_models_never_reaches_the_other(two):
    a, b, first, second = two
    assert say(a, "connect") == (False, "Connected to running Inventor 2024.3")
    assert say(b, "status") == (False, "Not connected to Inventor. Call connect() first.")
    assert not say(a, "extrude")[0]
    assert first and not second


def test_execute_python_keeps_its_variables_for_its_own_session_only(two):
    a, b, *_ = two
    say(a, "execute_python", code="secreto = 7")
    assert say(a, "execute_python", code="print(secreto)") == (False, "7")
    assert "NameError: name 'secreto' is not defined" in say(b, "execute_python", code="print(secreto)")[1]


def test_each_session_opens_and_closes_its_own_transaction(two):
    a, b, first, second = two
    for session in (a, b):
        say(session, "connect")
    say(a, "transaction", action="begin")
    assert say(b, "transaction", action="commit") == (False, "No open transaction")
    assert say(a, "transaction", action="abort") == (False, "Transaction aborted — all changes since 'begin' rolled back")
    assert len(first) == 2 and not second


def test_a_session_leaves_the_module_it_comes_from_as_it_was(two):
    say(two[0], "execute_python", code="x = 1")
    assert server.inv._app is None and server._exec_ns == {}
    assert sys.modules["src.server"] is server


@pytest.mark.parametrize("tool, arguments", [("connect", {}), ("execute_python", {"code": "print(app.SoftwareVersion.DisplayVersion)"})])
def test_a_session_takes_the_inventor_it_is_given_and_never_looks_for_another(monkeypatch, tool, arguments):
    """Whoever connects, the tool or execute_python by itself: COM is never asked for "the" Inventor."""
    import win32com.client

    def never(*args):
        raise AssertionError(f"COM was asked: {args}")

    for name in ("GetActiveObject", "Dispatch", "DispatchEx", "GetObject"):
        monkeypatch.setattr(win32com.client, name, never)
    app, _, _ = modelling_app()
    failed, text = say(Session(lambda: app), tool, **arguments)
    assert not failed and "2024.3" in text


def test_a_session_whose_inventor_is_no_longer_the_one_that_answers_holds_none():
    """It had one, and another process answers now: connect says so, and no later call reaches the old or the new one."""
    app, _, journal = modelling_app()
    answers = [app]

    def find():
        if not answers:
            raise RuntimeError("This session's Inventor (process 7) is not the one that answers.")
        return answers.pop()

    session = Session(find)
    assert say(session, "connect") == (False, "Connected to running Inventor 2024.3")
    assert say(session, "connect") == (True, "Error executing tool connect: This session's Inventor (process 7) is not the one that answers.")
    assert say(session, "extrude") == (True, "Error executing tool extrude: Not connected to Inventor. Call connect() first.")
    assert journal == []


def test_code_that_ends_the_process_ends_only_its_call():
    app, _, _ = modelling_app()
    session = Session(lambda: app)
    failed, text = say(session, "execute_python", code="import sys; sys.exit(3)")
    assert failed and text.startswith("Error executing tool execute_python: ")
    assert say(session, "execute_python", code="print('sigo')") == (False, "sigo")


def test_an_unknown_tool_is_refused():
    with pytest.raises(LookupError, match="Unknown tool: reload_api"):
        Session(modelling_app).run("reload_api", {})


def test_a_session_says_its_active_document():
    app, _, _ = modelling_app()
    session = Session(lambda: app)
    assert session.document() is None  # before connect
    say(session, "connect")
    assert session.document() == "Pieza1"
    object.__setattr__(app, "ActiveDocument", None)
    assert session.document() is None


def test_a_session_that_is_released_holds_nothing_of_inventor():
    """What Python keeps of Inventor's keeps Inventor open after the user closes it."""
    app, document, _ = modelling_app()
    session = Session(lambda: app)
    say(session, "transaction", action="begin")
    say(session, "connect")
    say(session, "transaction", action="begin")
    say(session, "execute_python", code="def mia():\n    return cara\ncara = body.Faces.Item(1)")
    held = [weakref.ref(each) for each in (app, document, document.ComponentDefinition.SurfaceBodies.Item(1).Faces.Item(1))]
    session.release()
    del app, document
    gc.collect()
    assert [each() for each in held] == [None] * 3
    assert say(session, "inspect") == (True, "Error executing tool inspect: Not connected to Inventor. Call connect() first.")


def test_a_new_connection_has_no_transaction():
    assert inventor_api.InventorConnection()._txn is None
