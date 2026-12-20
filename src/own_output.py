"""Cemengal: what code prints goes to its own answer and to no other (CEMENGAL/CEM_Workspace#71).

contextlib.redirect_stdout takes the output of the whole process, and more than one code may be running in it: the one
of an Inventor that closed goes on, on its own thread, while the next Inventor's runs. Here the output is each
thread's: the code's, and that of every thread it starts. Any other thread prints where it did.
"""
import sys
import threading
from contextlib import contextmanager


class OwnOutput:
    """In the place of sys.stdout while any code runs, and only then."""

    def __init__(self):
        self._lock = threading.Lock()
        self._own = threading.local()  # .output: where this thread prints; None or nothing: the process's own
        self._running = 0
        self._stdout = self._start = None  # the process's own, as the first code found them

    def _mine(self):
        return getattr(self._own, "output", None)

    def __getattr__(self, name):
        output = self._mine()
        return getattr(self._stdout if output is None else output, name)

    @contextmanager
    def to(self, output):
        """What this thread prints, and the threads started from it, goes to `output`."""
        with self._lock:
            if sys.stdout is not self and not self._running:  # a thread left by other code may have put it back here
                self._stdout = sys.stdout
            if not self._running:
                self._start = threading.Thread.start
                threading.Thread.start = self._start_with_its_output(self._start)
            sys.stdout = self
            self._running += 1
        outer, self._own.output = self._mine(), output
        try:
            yield
        finally:
            self._own.output = outer
            with self._lock:
                self._running -= 1
                sys.stdout = self if self._running else self._stdout
                if not self._running:
                    threading.Thread.start = self._start

    def _start_with_its_output(self, start):
        """Python gives a new thread nothing of the one that starts it."""
        def start_with_it(thread):
            output = self._mine()
            if output is not None:
                run = thread.run

                def run_with_it():
                    self._own.output = output
                    run()

                thread.run = run_with_it
            start(thread)
        return start_with_it


OWN_OUTPUT = OwnOutput()  # one for the process: each session has its own copy of server.py, and they share this
