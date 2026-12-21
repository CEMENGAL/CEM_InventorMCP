"""What the shared connector does with Inventor, beside its own tests (cem_mcp_service.desktop, CEMENGAL/CEM_Workspace#71)."""
import os
from dataclasses import replace

from cem_mcp_service.desktop.connector import Connector, OnlyOne, Screen
from cem_mcp_service.desktop.testing import FakeDesktop, FakeProcess, settle
from cem_mcp_service.desktop.words import DesktopWords

from cem_inventor_mcp.program import PROGRAM
from cem_inventor_mcp.session import Session
from fake_inventor import modelling_app


def test_one_connector_never_offers_two_inventors():
    """Windows gives the first that opened only: the others are out of reach until it closes."""
    desktop = FakeDesktop(PROGRAM, *(FakeProcess(pid, modelling_app()[0]) for pid in (1, 2, 3)))
    connector = Connector(PROGRAM, desktop=desktop)
    for still_open in ([1, 2, 3], [2, 3], [3]):
        settle(connector.running)
        assert [each.pid for each in connector.discover() if each.offered] == still_open[:1]
        desktop.close(still_open[0])


def test_the_window_and_what_the_code_prints_never_mix(capsys):
    app = modelling_app()[0]
    screen = Screen(DesktopWords(PROGRAM))
    object.__setattr__(app, "Pausa", lambda: screen.say("en la ventana"))
    answer = Session(lambda: app).run("execute_python", {"code": "print('uno'); app.Pausa(); print('dos')"})
    assert answer == {"text": "uno\ndos"}
    assert capsys.readouterr().out == "en la ventana\n"


def test_opening_it_again_tells_the_one_that_is_open_and_ends(capsys):
    """Nobody has to close it first: the open one asks the person what to do (CEMENGAL/CEM_Workspace#76)."""
    own = replace(PROGRAM, profile=replace(PROGRAM.profile, user_folder=("Cemengal", f"InventorMCP-prueba-{os.getpid()}")))
    first = OnlyOne(own.profile)  # of a name of this test's own: the user's may be open
    try:
        assert Connector.main(own) == 1
        assert first.was_pressed()
    finally:
        first.let_go()
    assert capsys.readouterr().out == "El conector de Inventor ya está abierto en otra ventana.\n"
