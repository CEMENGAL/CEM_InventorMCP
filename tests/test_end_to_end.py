"""The whole way: an MCP client -> the bridge, a process of its own -> the service on loopback -> the connector -> a
session -> Inventor, and back (CEMENGAL/CEM_Workspace#71). Only Windows, Inventor, the people and their sign-ins are
invented."""
import asyncio
import io
import json
import sys
import tempfile
import threading
from contextlib import asynccontextmanager, suppress

import httpx
import pytest
from cem_mcp_service.cem_api_identity import CemUser
from cem_mcp_service.desktop.connector import Connector, Screen
from cem_mcp_service.desktop.connector_log import ConnectorLog
from cem_mcp_service.desktop.testing import FakeDesktop, FakeProcess
from cem_mcp_service.desktop.words import DesktopWords
from cem_mcp_service.service import McpService
from cem_mcp_service.sign_in_files import SignInFiles
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

from cem_inventor_mcp import __version__
from cem_inventor_mcp.profile import INVENTOR
from cem_inventor_mcp.program import PROGRAM
from cem_inventor_mcp.tools import ALL_TOOLS
from fake_inventor import modelling_app
from test_roles import ROLES

PEOPLE = {f"made-up-{name}": CemUser(n, f"{name}@example.com", name, name.partition("-")[0])
          for n, name in enumerate(("lector", "editor", "admin", "admin-2"), 1)}
TOKEN_FILES = ("session-token", "service.json")


class Identity:
    async def whoami(self, token):
        return PEOPLE.get(token)


class OpenInventor:
    def __init__(self, pid, document="Pieza1"):
        self.pid, (self.app, self.document, self.journal) = pid, modelling_app()
        object.__setattr__(self.document, "DisplayName", document)
        self.process = FakeProcess(pid, self.app, f"Autodesk Inventor Professional 2024 - [{document}]")


class NoSignIn:
    """In place of the sign-in window: these people are signed in, and no test may open the real one."""

    def open(self, why):
        raise AssertionError(f"the sign-in window was asked for: {why}")


class Joined:
    """A connector at work, what its window says, and the Inventors it has joined."""

    def __init__(self, desktop, files, url):
        self.desktop, self.window = desktop, io.StringIO()
        screen = Screen(DesktopWords(PROGRAM), self.window)
        self.connector = Connector(PROGRAM, screen, desktop, NoSignIn(), service_url=url, files=files)
        self.connector.supervisor.SCAN_SECONDS = self.connector.supervisor.SIGN_IN_SECONDS = 0.05

    @property
    def sessions(self):
        return {state.pid: state.session_id for state in self.connector.supervisor.states() if state.attached}


class World:
    def __init__(self, folder):
        self.folder = folder
        self.service = McpService(INVENTOR, Identity(), ALL_TOOLS, __version__)
        listener = McpService.bind(0)
        self.url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        self.server = self.service.uvicorn_server(port=listener.getsockname()[1])
        self.thread = threading.Thread(target=self.server.run, kwargs={"sockets": [listener]}, daemon=True)
        self.thread.start()

    def sign_in(self, person):
        """What the sign-in window leaves for this person."""
        local = self.folder / person
        folder = INVENTOR.user_dir({"LOCALAPPDATA": str(local)})
        folder.mkdir(parents=True, exist_ok=True)
        (folder / TOKEN_FILES[0]).write_text(f"made-up-{person}", encoding="ascii")
        (folder / TOKEN_FILES[1]).write_text('{"service": "local"}', encoding="ascii")
        return local, folder

    @asynccontextmanager
    async def attached(self, person, *inventors):
        """The connector of this person's computer, with these Inventors open, in the order they were opened."""
        _, folder = self.sign_in(person)
        desktop = FakeDesktop(PROGRAM, *(each.process for each in inventors))
        joined = Joined(desktop, SignInFiles(INVENTOR, folder / TOKEN_FILES[0]), self.url)
        working = asyncio.create_task(joined.connector.run())
        try:
            await until(lambda: joined.sessions)
            yield joined
        finally:
            working.cancel()
            with suppress(asyncio.CancelledError):
                await working

    @asynccontextmanager
    async def client(self, person):
        local, _ = self.sign_in(person)
        started = StdioServerParameters(
            command=sys.executable, args=["-P", "-m", "cem_inventor_mcp", "--transport", "bridge"], cwd=str(self.folder),
            env={"LOCALAPPDATA": str(local), INVENTOR.url_env: f"{self.url}/inventor/mcp"},
        )
        with (self.folder / "bridge.log").open("a", encoding="utf-8") as log:
            async with stdio_client(started, errlog=log) as (read, write), ClientSession(read, write) as session:
                assert (await session.initialize()).instructions == INVENTOR.instructions
                yield session

    @asynccontextmanager
    async def straight_to_the_service(self, person, session=None):
        """A client with no bridge, bound to a session or to none: what the service itself shows, runs and refuses."""
        bound = {INVENTOR.session_header: session} if session else {}
        async with httpx.AsyncClient(headers={"Authorization": f"Bearer made-up-{person}", **bound}, timeout=60) as http:
            async with streamable_http_client(f"{self.url}/inventor/mcp", http_client=http) as (read, write, _), ClientSession(read, write) as session:
                assert (await session.initialize()).instructions == INVENTOR.instructions
                yield session


@pytest.fixture
def world(tmp_path):
    made = World(tmp_path)
    yield made
    made.server.should_exit = True
    made.thread.join(5)


async def until(check):
    for _ in range(1000):
        if check():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("it did not happen in time")


async def said(client, tool, **arguments):
    result = await client.call_tool(tool, arguments)
    assert result.structuredContent is None
    return "\n".join(block.text for block in result.content), result.isError


def test_each_role_sees_its_tools_and_no_more(world):
    async def go():
        inventor = OpenInventor(1)
        async with world.attached("lector", inventor):
            for n, role in enumerate(ROLES, 1):
                async with world.straight_to_the_service(role) as client:
                    listed = {tool.name for tool in (await client.list_tools()).tools}
                    assert listed == set().union(*list(ROLES.values())[:n]) | {"inventor_sessions"}
                    for name in set().union(*list(ROLES.values())[n:]):
                        text, failed = await said(client, name, code="print(1)")
                        assert failed and f"{name} needs the CEM role" in text
            async with world.client("lector") as client:
                listed = {tool.name for tool in (await client.list_tools()).tools}
                assert listed == ROLES["lector"] | {"inventor_sessions", "inventor_use_session"}
                text, failed = await said(client, "extrude")
                assert failed and "extrude needs the CEM role" in text
                assert await said(client, "connect") == ("Connected to running Inventor 2024.3", False)
                assert json.loads((await said(client, "inspect"))[0])["document"] == "Pieza1"
        assert inventor.journal == []

    asyncio.run(go())


def test_a_part_is_modelled_and_its_errors_come_back_as_errors(world, tmp_path):
    async def go():
        inventor = OpenInventor(1)
        async with world.attached("editor", inventor), world.client("editor") as client:
            assert await said(client, "extrude") == ("Error executing tool extrude: Not connected to Inventor. Call connect() first.", True)
            await said(client, "connect")
            assert await said(client, "extrude", distance=10) == ("Extrude 10.0mm positive (join): Extrude3 | V 72500 (+12500 mm³) | F6 E12", False)
            text, failed = await said(client, "extrude", distance="abc")
            assert failed and text.startswith("Error executing tool extrude: 1 validation error for extrudeArguments\ndistance\n")
            # The guard is on the computer with Inventor, where the path means something.
            inventor.journal.clear()
            for tool in ("save_document", "export_document"):
                text, failed = await said(client, tool, path="C:/DC/ACCDocs/x/pieza.ipt")
                assert failed and "under ACC" in text
            assert inventor.journal == []
            text, failed = await said(client, "save_document", path=str(tmp_path / "pieza.ipt"))
            assert not failed and inventor.document.saved_as == (str(tmp_path / "pieza.ipt"), False)

    asyncio.run(go())


def test_code_runs_for_an_admin_only_and_only_in_their_own_inventor(world):
    async def go():
        one, other = OpenInventor(1, "una.ipt"), OpenInventor(2, "otra.ipt")
        async with world.attached("admin", one) as mine, world.attached("admin-2", other) as theirs:
            async with world.client("admin") as admin:
                assert await said(admin, "execute_python", code="nombre = doc.DisplayName; print(nombre)") == ("una.ipt", False)
                text, failed = await said(admin, "inventor_use_session", session=theirs.sessions[2])
                assert failed and "otra.ipt" not in text
                assert await said(admin, "execute_python", code="print(nombre)") == ("una.ipt", False)
            async with world.straight_to_the_service("admin-2") as second:
                text, _ = await said(second, "execute_python", code="print(doc.DisplayName); print(nombre)")
                assert text.startswith("otra.ipt\nERROR:") and "NameError" in text
            other.journal.clear()
            async with world.straight_to_the_service("admin", session=theirs.sessions[2]) as admin:
                text, failed = await said(admin, "execute_python", code="doc.Update(); print(doc.DisplayName)")
                assert failed and "otra.ipt" not in text
            assert other.journal == [] and mine.sessions[1] != theirs.sessions[2]
            async with world.straight_to_the_service("editor") as editor:
                text, failed = await said(editor, "execute_python", code="print(1)")
                assert failed and "execute_python needs the CEM role" in text

    asyncio.run(go())


def test_with_no_inventor_joined_the_client_reads_what_to_do(world):
    async def go():
        async with world.straight_to_the_service("editor") as client:
            text, failed = await said(client, "connect")
            assert failed and "CEM_InventorMCP" in text

    asyncio.run(go())


def test_an_answer_too_big_for_the_service_is_an_error_and_the_next_call_works(world):
    async def go():
        async with world.attached("editor", inventor := OpenInventor(1)), world.straight_to_the_service("editor") as client:
            object.__setattr__(inventor.document, "DisplayName", "x" * (INVENTOR.max_message_bytes + 1))
            await said(client, "connect")
            text, failed = await said(client, "inspect")
            assert failed and "too large" in text and len(text) < 3000
            object.__setattr__(inventor.document, "DisplayName", "Pieza1")
            assert not (await said(client, "inspect"))[1]

    asyncio.run(go())


def test_with_two_inventors_open_only_the_first_is_reached_and_everybody_is_told(world):
    """Windows gives the first that opened and never the other (measured with AutoCAD, not yet with Inventor)."""
    async def go():
        first, second = OpenInventor(1, "una.ipt"), OpenInventor(2, "otra.ipt")
        async with world.attached("admin", first, second) as joined, world.straight_to_the_service("admin") as client:
            await until(lambda: "[unido]" in joined.window.getvalue())
            assert list(joined.sessions) == [1]
            listed = json.loads((await said(client, "inventor_sessions"))[0])["sessions"]
            assert [each["pid"] for each in listed] == [1]
            assert "another Inventor is open and cannot be reached: pid 2" in listed[0]["document"]
            unido, otro = [line for line in joined.window.getvalue().splitlines() if "proceso" in line][-2:]
            assert "[unido]" in unido and "una.ipt" in unido
            assert "[no se ofrece]" in otro and "otra.ipt" in otro and "hay otro Inventor abierto antes" in otro

            assert "cannot be reached" not in (await said(client, "connect"))[0]
            assert "cannot be reached" not in (await said(client, "inspect"))[0]
            for tool, arguments in (("extrude", {"distance": 10}), ("execute_python", {"code": "print(doc.DisplayName)"})):
                text, failed = await said(client, tool, **arguments)
                assert not failed and "This call went to the document una.ipt (Inventor pid 1). Another Inventor is open" in text
                assert "pid 2" in text and "nothing was done there" in text
            assert first.journal != [] and second.journal == []

            # The first closes: the other is joined, and takes no call as the one that was there.
            first.journal.clear()
            joined.desktop.close(1)
            await until(lambda: list(joined.sessions) == [2])
            assert await said(client, "extrude", distance=10) == ("Error executing tool extrude: Not connected to Inventor. Call connect() first.", True)
            assert second.journal == []
            await said(client, "connect")
            text, failed = await said(client, "extrude", distance=10)
            assert not failed and text.startswith("Extrude 10.0mm") and "cannot be reached" not in text
            assert first.journal == [] and second.journal != []

    asyncio.run(go())


def held(inventor):
    """Gives this Inventor an Espera() that says it was reached and waits, and the two events: reached, and go on."""
    reached, go_on = threading.Event(), threading.Event()

    def wait():
        reached.set()
        assert go_on.wait(20)

    object.__setattr__(inventor.app, "Espera", wait)
    return reached, go_on


def test_code_of_an_inventor_that_closed_never_prints_in_the_next_ones_answer(world):
    async def go():
        first, second = OpenInventor(1, "una.ipt"), OpenInventor(2, "otra.ipt")
        reached, go_on = held(first)
        ended = threading.Event()
        object.__setattr__(first.app, "Fin", ended.set)

        def let_it():
            go_on.set()
            assert ended.wait(20)

        object.__setattr__(second.app, "Sigue", let_it)
        async with world.attached("admin", first) as joined, world.straight_to_the_service("admin") as client:
            working = asyncio.create_task(said(client, "execute_python", code="print('uno'); app.Espera(); print('DE UNO'); app.Fin()"))
            await until(reached.is_set)
            joined.desktop.close(1)
            assert (await working)[1]  # its Inventor closed: the call failed, and its code goes on
            joined.desktop.add(second.process)
            await until(lambda: list(joined.sessions) == [2])
            assert await said(client, "execute_python", code="print('a'); app.Sigue(); print('b')") == ("a\nb", False)

    asyncio.run(go())


def test_a_call_waits_120_s_one_at_a_time_and_keeps_its_turn(world, monkeypatch):
    """Inventor does one thing at a time, and goes on with a call nobody waits for any more: the next is not sent."""
    relay = world.service.relay
    assert (relay.TIMEOUT_SECONDS, relay.CONCURRENT_CALLS, relay.HOLD_AFTER_TIMEOUT) == (120, 1, True)

    async def go():
        inventor = OpenInventor(1)
        reached, go_on = held(inventor)
        async with world.attached("admin", inventor), world.straight_to_the_service("admin") as client:
            assert await said(client, "execute_python", code="print('listo')") == ("listo", False)

            # One at a time: the second is not refused, and runs when the first has ended.
            one = asyncio.create_task(said(client, "execute_python", code="app.Espera(); orden = ['uno']"))
            await until(reached.is_set)
            other = asyncio.create_task(said(client, "execute_python", code="orden.append('dos'); print(orden)"))
            await asyncio.sleep(0.3)
            assert not one.done() and not other.done()
            go_on.set()
            assert await one == ("(ok, no output)", False) and await other == ("['uno', 'dos']", False)

            # Out of time: it keeps its turn until it ends.
            reached.clear(), go_on.clear()
            monkeypatch.setattr(relay, "TIMEOUT_SECONDS", 0.5)
            text, failed = await said(client, "execute_python", code="app.Espera(); app.Tarde = 1")
            assert failed and "Command timed out after 0.5 s waiting for Inventor: execute_python" in text
            monkeypatch.setattr(relay, "TIMEOUT_SECONDS", 120)
            inventor.journal.clear()
            text, failed = await said(client, "execute_python", code="app.Pronto = 1")
            assert failed and "Inventor is still running execute_python" in text and "This call was not sent" in text
            go_on.set()
            await until(lambda: inventor.journal)
            for _ in range(100):  # its late answer is on its way
                text, failed = await said(client, "execute_python", code="print('sigue')")
                if not failed:
                    break
                await asyncio.sleep(0.05)
            assert (text, failed) == ("sigue", False)
            assert "Tarde" in str(inventor.journal) and "Pronto" not in str(inventor.journal)

    asyncio.run(go())


def test_the_connectors_log_has_no_session_and_no_code(world, tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    log = ConnectorLog(INVENTOR)
    path = log.open()

    async def go():
        async with world.attached("admin", OpenInventor(1)), world.straight_to_the_service("admin") as client:
            assert await said(client, "execute_python", code="secreto = 'planos del cliente'; print(secreto)") == ("planos del cliente", False)

    try:
        asyncio.run(go())
    finally:
        log.close()
    written = path.read_text(encoding="utf-8")
    assert path == tmp_path / "Cemengal" / "InventorMCP" / "connector.log" and written
    assert "made-up-" not in written and "secreto" not in written and "planos" not in written
