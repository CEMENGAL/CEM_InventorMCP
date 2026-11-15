"""live_test.py --quit closes only what the run created, and quits Inventor only when the script started that
instance (security review, Low; docs/workflows/live-test.md). Fake COM objects and process functions: no Inventor."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live_test  # noqa: E402
from live_test import InventorOwnership  # noqa: E402


class Doc:
    def __init__(self, app, name, internal):
        self.app, self.DisplayName, self.InternalName = app, name, internal

    def Close(self, skip_save=False):
        self.app.closed.append((self.DisplayName, skip_save))
        self.app.docs.remove(self)


class Documents:
    def __init__(self, app):
        self.app = app

    @property
    def Count(self):
        return len(self.app.docs)

    def Item(self, index):
        return self.app.docs[index - 1]


class App:
    def __init__(self, pid=100, silent=False):
        self.pid, self.SilentOperation, self.docs, self.closed, self.quit = pid, silent, [], [], False
        self.Documents = Documents(self)

    def open(self, name):
        doc = Doc(self, name, "{%08d}" % (len(self.docs) + len(self.closed) + 1))
        self.docs.append(doc)
        self.ActiveDocument = doc
        return doc

    def Quit(self):
        self.quit = True


class Machine:
    """The Inventor processes of the machine; the instance COM attaches to; what was launched."""

    def __init__(self, app=None):
        self.app, self.launched = app, []

    def attach(self):
        return self.app

    def pids(self):
        return {self.app.pid} if self.app else set()

    def launch(self):
        self.app = App(pid=4242)
        self.launched.append(self.app.pid)
        return self.app.pid

    def run_creates(self, own, name):
        """What live_test.run does: the MCP server's create_part, then the script notes the new active document."""
        doc = self.app.open(name)
        own.note_created()
        return doc

    def ownership(self):
        return InventorOwnership(attach=self.attach, list_pids=self.pids, launch=self.launch,
                                 app_pid=lambda app: app.pid, log=lambda line: None)


def test_users_inventor_keeps_running_with_their_documents():
    machine = Machine(App(pid=100, silent=False))
    mine = machine.app.open("Assembly of the user")
    own = machine.ownership()
    own.begin(start=False)
    machine.run_creates(own, "Pieza1")
    own.finish()
    assert machine.app.closed == [("Pieza1", True)]
    assert machine.app.docs == [mine]
    assert not machine.app.quit
    assert machine.app.SilentOperation is False  # the user's setting, restored
    assert machine.launched == []


def test_an_instance_the_script_started_is_closed_and_quit():
    machine = Machine()
    own = machine.ownership()
    own.begin(start=True)
    assert machine.launched == [4242]
    machine.run_creates(own, "Pieza1")
    machine.run_creates(own, "Pieza2")
    own.finish()
    assert sorted(machine.app.closed) == [("Pieza1", True), ("Pieza2", True)]
    assert machine.app.quit


def test_start_does_not_launch_or_own_when_inventor_already_runs():
    machine = Machine(App(pid=100))
    own = machine.ownership()
    own.begin(start=True)
    machine.run_creates(own, "Pieza1")
    own.finish()
    assert machine.launched == []
    assert machine.app.closed == [("Pieza1", True)]
    assert not machine.app.quit


def test_a_document_the_user_opened_meanwhile_keeps_an_owned_instance_running():
    machine = Machine()
    own = machine.ownership()
    own.begin(start=True)
    machine.run_creates(own, "Pieza1")
    users = machine.app.open("Opened by the user")  # not noted by the run
    own.finish()
    assert machine.app.closed == [("Pieza1", True)]
    assert machine.app.docs == [users]
    assert not machine.app.quit


def test_no_quit_when_com_attaches_to_another_process_than_the_one_started():
    machine = Machine()
    own = machine.ownership()
    own.begin(start=True)
    machine.app.pid = 9999  # e.g. the started one died and the user started another
    machine.run_creates(own, "Pieza1")
    own.finish()
    assert machine.app.closed == [("Pieza1", True)]
    assert not machine.app.quit


def test_without_inventor_quit_does_nothing():
    machine = Machine()
    own = machine.ownership()
    own.begin(start=False)
    own.note_created()  # create_part failed: nothing to note, must not raise
    own.finish()  # must not raise
    assert machine.launched == []


def test_importing_live_test_writes_no_log():
    assert live_test._log_file is None


def test_a_document_open_before_the_run_is_never_noted_even_if_active():
    machine = Machine(App(pid=100))
    mine = machine.app.open("Active part of the user")
    own = machine.ownership()
    own.begin(start=False)
    own.note_created()  # create_part failed, so the user's document is still the active one
    own.finish()
    assert machine.app.docs == [mine] and machine.app.closed == []
