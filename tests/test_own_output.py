"""What the code of execute_python prints is in its own answer and in no other (CEMENGAL/CEM_Workspace#71).

The code of an Inventor that closed may go on running on its thread, and the next Inventor's runs on another."""
import io
import sys
import threading

import pytest

from cem_inventor_mcp.session import Session
from fake_inventor import modelling_app
from src.own_output import OWN_OUTPUT

WAIT = 20


class Running:
    """A session whose code is running on a thread of its own: it has said `before` and is held until go()."""

    def __init__(self, code):
        self._held, self._go, self.answer = threading.Event(), threading.Event(), None
        self._app = modelling_app()[0]
        object.__setattr__(self._app, "Espera", self._wait)
        self._thread = threading.Thread(target=self._run, args=(code,), daemon=True)
        self._thread.start()
        assert self._held.wait(WAIT)

    def _wait(self):
        self._held.set()
        assert self._go.wait(WAIT)

    def _run(self, code):
        self.answer = Session(lambda: self._app).run("execute_python", {"code": code})["text"]

    def go(self):
        self._go.set()
        self._thread.join(WAIT)
        assert not self._thread.is_alive()


def answer(code, **given):
    """The answer of another session's code, which has these in its Inventor."""
    app = modelling_app()[0]
    for name, value in given.items():
        object.__setattr__(app, name, value)
    return Session(lambda: app).run("execute_python", {"code": code})["text"]


@pytest.mark.parametrize("say", ["print({0!r})", "import sys; sys.stdout.write({0!r} + '\\n')", "import pprint; pprint.pp({0!r})"])
def test_code_still_running_prints_in_its_own_answer_and_not_in_the_next_ones(say):
    first = Running("print('uno a'); app.Espera(); " + say.format("uno b"))
    shown = "'uno b'" if "pprint" in say else "uno b"
    assert answer("print('dos a'); app.Sigue(); print('dos b')", Sigue=first.go) == "dos a\ndos b"
    assert first.answer == f"uno a\n{shown}"


def test_the_one_that_ends_last_keeps_its_output_whole():
    first = Running("print('uno a'); app.Espera(); print('uno b')")
    assert answer("print('dos')") == "dos"
    assert answer("print(1 / 0)").startswith("ERROR:\n")
    first.go()
    assert first.answer == "uno a\nuno b"


def test_the_threads_the_code_starts_print_in_its_answer():
    code = """
import threading
from concurrent.futures import ThreadPoolExecutor
one = threading.Thread(target=print, args=("hilo",)); one.start(); one.join()
def nested():
    two = threading.Thread(target=print, args=("hilo de un hilo",)); two.start(); two.join()
three = threading.Thread(target=nested); three.start(); three.join()
with ThreadPoolExecutor(1) as pool:
    pool.submit(print, "grupo").result()
"""
    assert answer(code) == "hilo\nhilo de un hilo\ngrupo"


def test_a_thread_left_by_code_that_ended_never_prints_in_the_next_answer():
    go, ended = threading.Event(), threading.Event()

    def late():
        go.wait(WAIT)
        print("tarde")
        ended.set()

    def let_it():
        go.set()
        assert ended.wait(WAIT)

    assert answer("import threading; threading.Thread(target=app.Tarde, daemon=True).start(); print('uno')", Tarde=late) == "uno"
    assert answer("print('a'); app.Sigue(); print('b')", Sigue=let_it) == "a\nb"


def test_what_is_not_the_codes_is_not_in_its_answer(capsys):
    """Another thread of the connector that prints meanwhile: to the window, as with no code running."""
    def other():
        one = threading.Thread(target=print, args=("de la ventana",))
        one.start()
        one.join()

    asked, done = threading.Event(), threading.Event()

    def connector():
        asked.wait(WAIT)
        other()
        done.set()

    working = threading.Thread(target=connector, daemon=True)
    working.start()

    def sigue():
        asked.set()
        assert done.wait(WAIT)

    assert answer("print('a'); app.Sigue(); print('b')", Sigue=sigue) == "a\nb"
    assert capsys.readouterr().out == "de la ventana\n"


@pytest.mark.parametrize("code", ["print('x')", "1 / 0", "import sys; sys.exit()", "import io, sys; sys.stdout = io.StringIO()"])
def test_the_process_has_its_own_output_back_after_any_code(code):
    before, start = sys.stdout, threading.Thread.start
    answer(code)
    assert sys.stdout is before and threading.Thread.start is start


def test_code_that_takes_the_output_for_itself_still_can():
    code = "import contextlib, io\nmine = io.StringIO()\nwith contextlib.redirect_stdout(mine): print('mio')\nprint('fuera', mine.getvalue())"
    assert answer(code) == "fuera mio"


def test_output_taken_by_code_that_outlives_another_leaves_the_process_as_it_was():
    """It gives back, when it ends, the output it found: by then the one of the code that had started before it is over."""
    before = sys.stdout
    first = Running("import contextlib, io\nwith contextlib.redirect_stdout(io.StringIO()):\n    app.Espera()\nprint('uno')")
    assert answer("print('dos')") == "dos"
    first.go()
    assert first.answer == "uno" and sys.stdout is before
    assert answer("print('tres')") == "tres"


def test_a_thread_that_gives_the_output_back_late_breaks_nothing(capsys):
    """It took the output while its code ran, and gives it back when no code does."""
    import contextlib

    before, taken, go, ended = sys.stdout, threading.Event(), threading.Event(), threading.Event()

    def late():
        with contextlib.redirect_stdout(io.StringIO()):
            taken.set()
            go.wait(WAIT)
        ended.set()

    try:
        assert answer("import threading; print('uno'); threading.Thread(target=app.Tarde, daemon=True).start(); app.Toma()",
                      Tarde=late, Toma=lambda: taken.wait(WAIT)) == "uno"
        go.set()
        assert ended.wait(WAIT)
        print("de la ventana")
        assert answer("print('dos')") == "dos"
        print("otra vez")
        assert capsys.readouterr().out == "de la ventana\notra vez\n"
    finally:
        sys.stdout = before


def test_one_output_inside_another_gives_each_its_own():
    outer, inner = io.StringIO(), io.StringIO()
    with OWN_OUTPUT.to(outer):
        print("a")
        with OWN_OUTPUT.to(inner):
            print("dentro")
        print("b")
    assert (outer.getvalue(), inner.getvalue()) == ("a\nb\n", "dentro\n")
