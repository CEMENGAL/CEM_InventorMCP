"""Cemengal: live test of the whole way against a running Inventor (docs/workflows/live-test.md).

An MCP client -> the bridge, as .mcp.json declares it ("cem-inventormcp-local") -> the service, on this computer's port
7448 -> the connector, started as a user starts it -> Inventor. Only the people are made up: nobody signs in, and no
saved session is read or written (both programs get a %LOCALAPPDATA% of this run's own). Close your own connector and
any service on that port first. The connector says in a dialog what it joined: leave it, it closes with the run.

First it checks what tells one Inventor from another: that its main window belongs to its own process. Then, in a NEW
unsaved part: a 100 x 60 x 10 mm plate with a tapped M8 hole, its parameters read back, the plate thickness changed
through its parameter and read back again. Then, that a reader can look and not change, through the service and with
no account ("cem-inventormcp-default"). Nothing is saved.

Inventor is shared (the user's, other agents'), and the server only attaches. With --start the script launches
Inventor itself, only when no Inventor process runs, and then owns that instance. With --quit it closes, without
saving, only the documents this run created, and quits Inventor only when the script started that instance, COM is
attached to that same process and no other document is open. Ownership is recorded through the script's own COM
connection and the process list, not through the MCP tools (security review, Low; docs/workflows/live-test.md).

Logs to %TEMP%\\Cemengal\\InventorMCP\\live-test-yyyyMMdd.log. Exit code 1 on any failed check.
"""
import argparse
import asyncio
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src.temp_files import TempFolder

REPO = Path(__file__).resolve().parent  # read only: .mcp.json and the .venv
_log_file = None  # opened on the first log line, never at import
failures = []
JOIN_SECONDS = 60  # for the connector to find Inventor and join it to the service


def log_file() -> Path:
    global _log_file
    if _log_file is None:
        _log_file = TempFolder().log_path("live-test")
    return _log_file


def log(line: str) -> None:
    print(line)
    with open(log_file(), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def check(ok: bool, what: str) -> None:
    log(("  PASS " if ok else "  FAIL ") + what)
    if not ok:
        failures.append(what)


@asynccontextmanager
async def client(entry: str, folder: Path):
    """An MCP client of one of the entries of .mcp.json, with the session saved in this folder, if any."""
    declared = json.loads((REPO / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"][entry]
    command = Path(declared["command"])
    if not command.is_absolute():
        command = REPO / command  # Claude Code resolves it from the project folder
    started = StdioServerParameters(command=str(command), args=declared.get("args", []), cwd=tempfile.gettempdir(),
                                    env={**declared.get("env", {}), "LOCALAPPDATA": str(folder)})
    async with stdio_client(started) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        yield session


@asynccontextmanager
async def service_and_connector(base: Path):
    """The service on its own port, for two made-up people, and the connector in its own process. Gives the folder of
    each person's session. The two are the same CEM user with another role, so both reach this Inventor."""
    from cem_mcp_service.cem_api_identity import CemUser  # here, so that importing this file needs nothing of it
    from cem_mcp_service.service import McpService

    from cem_inventor_mcp import __version__
    from cem_inventor_mcp.profile import INVENTOR
    from cem_inventor_mcp.tools import ALL_TOOLS

    people, folders = {}, {}
    for role in ("editor", "lector"):
        made_up = f"live-test-{uuid.uuid4().hex}"
        people[made_up] = CemUser(1, f"{role}@example.com", role, role)
        folders[role] = base / role
        saved = INVENTOR.user_dir({"LOCALAPPDATA": str(folders[role])})
        saved.mkdir(parents=True)
        (saved / INVENTOR.session_file).write_text(made_up, encoding="ascii")
        (saved / "service.json").write_text('{"service": "local"}', encoding="ascii")

    class MadeUpPeople:
        async def whoami(self, token):
            return people.get(token)

    service = McpService(INVENTOR, MadeUpPeople(), ALL_TOOLS, __version__)
    listener = service.bind(INVENTOR.default_port)  # an OSError when somebody has it
    server = service.uvicorn_server()
    serving = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    serving.start()
    connector = subprocess.Popen([sys.executable, "-P", "-m", "cem_inventor_mcp", "--transport", "connector"], cwd=REPO,
                                 env={**os.environ, "LOCALAPPDATA": str(folders["editor"]), "PYTHONIOENCODING": "utf-8"},
                                 stdout=(base / "connector.txt").open("wb"), stderr=subprocess.STDOUT)
    try:
        until = time.monotonic() + JOIN_SECONDS
        while not service.registry.sessions(1):
            if connector.poll() is not None or time.monotonic() > until:
                said = (base / "connector.txt").read_text(encoding="utf-8", errors="replace").strip()
                raise RuntimeError(f"the connector did not join an Inventor to the service; it said:\n{said}")
            await asyncio.sleep(0.5)
        yield folders
    finally:
        connector.terminate()
        connector.wait(10)
        server.should_exit = True
        serving.join(10)


async def call(session, tool: str, **args) -> str:
    started = time.perf_counter()
    result = await session.call_tool(tool, args)
    text = "\n".join(c.text for c in result.content if getattr(c, "type", "") == "text")
    log(f"> {tool}({json.dumps(args, ensure_ascii=False)}) [{time.perf_counter() - started:.2f} s]"
        f"{' ERROR' if result.isError else ''}\n{text}")
    if result.isError:  # every later step depends on this one: stop here
        raise ToolError(f"{tool} returned an error: {text.splitlines()[0] if text else ''}")
    return text


class ToolError(Exception):
    pass


async def run(ownership=None) -> None:
    app = attach_inventor()
    if app is None:
        raise RuntimeError("no Inventor is open: start one, or use --start")
    pid, open_now = app_pid(app), inventor_pids()
    check(pid in open_now, f"Application -> MainFrameHWND -> pid {pid}, one of the Inventors open {sorted(open_now)}")
    check(len(open_now) == 1, "one Inventor open (with two, see the acceptance script)")
    del app  # nothing of Inventor is held here while the connector works

    with tempfile.TemporaryDirectory(prefix="cem-live-test-", ignore_cleanup_errors=True) as base:
        async with service_and_connector(Path(base)) as folders:
            async with client("cem-inventormcp-local", folders["editor"]) as session:
                await model(session, pid, ownership)
            async with client("cem-inventormcp-local", folders["lector"]) as session:
                await only_reads(session, 11, "needs the CEM role")  # its 9 and the two of sessions
        async with client("cem-inventormcp-default", Path(base) / "nobody") as session:
            await only_reads(session, 9, "is not read-only")


async def model(session, pid: int, ownership) -> None:
    tools = (await session.list_tools()).tools
    check(len(tools) == 36, f"an editor lists {len(tools)} tools: 34 and the two of sessions")
    sessions = json.loads(await call(session, "inventor_sessions"))["sessions"]
    check([each["pid"] for each in sessions] == [pid], "the session joined is this very Inventor")

    check((await call(session, "connect")).startswith("Connected to running Inventor"),
          "connect attaches to the running Inventor")
    created = await call(session, "create_part", template="metric")
    if ownership is not None:
        ownership.note_created()  # the new part is now Inventor's active document
    check("Part created" in created, "new unsaved part")
    await call(session, "create_sketch", plane="XY")
    await call(session, "draw_rectangle", x=0, y=0, width=100, height=60)
    check("V 60000" in await call(session, "extrude", distance=10), "plate volume 60,000 mm3")
    hole = await call(session, "hole", x=25, y=0, diameter=8, tapped=True)
    check("Hole" in hole and "(-" in hole, "tapped M8 hole removes material")

    params = json.loads(await call(session, "get_parameters"))
    thickness = next((p for p in params if p["expression"].replace(" ", "") == "10mm"), None)
    check(thickness is not None, "the plate thickness is a parameter (10 mm)")
    if thickness:
        await call(session, "set_parameter", name=thickness["name"], expression="12 mm")
        info = json.loads(await call(session, "inspect"))
        check(info.get("bbox_mm", {}).get("z") == [0.0, 12.0], "the plate follows its parameter (Z 0..12)")
        after = {p["name"]: p["expression"] for p in json.loads(await call(session, "get_parameters"))}
        check(after.get(thickness["name"]).replace(" ", "") == "12mm", "parameter read back as 12 mm")
    status = json.loads(await call(session, "status"))
    check(status.get("full_path") == "", "the part was never saved (no file name)")


async def only_reads(session, tools: int, refusal: str) -> None:
    listed = (await session.list_tools()).tools
    check(len(listed) == tools, f"a reader lists {len(listed)} tools")
    await call(session, "connect")
    before = await call(session, "inspect")
    refused = await session.call_tool("extrude", {"distance": 10})
    check(refused.isError and refusal in refused.content[0].text, "a reader's extrude is refused")
    check(await call(session, "inspect") == before, "and the part is as it was")


class InventorOwnership:
    """What this run may close or quit (security review, Low; docs/workflows/live-test.md).

    Recorded through the script's own COM connection and the process list, so it holds whatever connection the MCP
    server keeps. begin(start) notes the Inventor processes and the documents open before the run, and launches
    Inventor only when asked and none runs; note_created() records the active document after create_part;
    finish() is --quit."""

    def __init__(self, attach, list_pids, launch, app_pid, log=log):
        self._attach, self._list_pids, self._launch, self._app_pid, self._log = attach, list_pids, launch, app_pid, log
        self.started_pid = None
        self.before = set()   # InternalName of the documents open before the run: never ours
        self.created = []     # InternalName of the documents this run created

    def begin(self, start: bool = False) -> None:
        running = set(self._list_pids())
        if start and not running:
            self.started_pid = self._launch()
            self._log(f"started Inventor (pid {self.started_pid}): this run owns it")
        elif start:
            self._log(f"Inventor already running (pids {sorted(running)}): not started, not owned")
        app = self._attach()
        if app is not None:
            self.before = {self._key(doc) for doc in self._documents(app)}

    def note_created(self) -> None:
        app = self._attach()
        try:
            key = self._key(app.ActiveDocument) if app is not None else None
        except Exception:  # no active document: create_part failed
            key = None
        if key and key not in self.before and key not in self.created:
            self.created.append(key)

    def finish(self) -> None:
        app = self._attach()
        if app is None:
            self._log("--quit: no Inventor to close")
            return
        silent = app.SilentOperation
        app.SilentOperation = True  # no prompt for our own unsaved documents
        names = []
        try:
            for doc in self._documents(app):
                if self._key(doc) in self.created:
                    names.append(doc.DisplayName)
                    doc.Close(True)  # SkipSave
        finally:
            app.SilentOperation = silent  # the user's setting, as it was
        self._log(f"closed without saving (this run's documents only): {names}")
        reasons = []
        if self.started_pid is None:
            reasons.append("this run did not start Inventor")
        elif self._app_pid(app) != self.started_pid:
            reasons.append(f"COM is attached to pid {self._app_pid(app)}, not the started {self.started_pid}")
        if app.Documents.Count:
            reasons.append(f"{app.Documents.Count} other document(s) open")
        if reasons:
            self._log("Inventor left running: " + "; ".join(reasons))
            return
        app.Quit()
        self._log(f"Inventor quit (pid {self.started_pid}, started by this run)")

    @staticmethod
    def _documents(app) -> list:
        return [app.Documents.Item(i) for i in range(1, app.Documents.Count + 1)]

    @staticmethod
    def _key(doc) -> str:
        return doc.InternalName  # a GUID per document; DisplayName repeats ("Pieza1")


# --- the real machine: processes, registry, COM -------------------------------------------------------------------

def inventor_pids() -> set:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Inventor.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return {int(row[1]) for row in csv.reader(io.StringIO(out)) if len(row) > 1 and row[1].isdigit()}


def attach_inventor():
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    try:
        return win32com.client.GetActiveObject("Inventor.Application")
    except Exception:
        return None


def app_pid(app) -> int:
    import win32process
    return win32process.GetWindowThreadProcessId(app.MainFrameHWND)[1]


def inventor_exe() -> Path:
    """Inventor.exe from the registry (Current Version -> RegistryVersion -> InstallLocation), never a drive search."""
    import winreg
    base = "SOFTWARE\\Autodesk\\Inventor"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base + "\\Current Version") as key:
        version = winreg.QueryValueEx(key, "RegistryVersion")[0]
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base + "\\" + version) as key:
        return Path(winreg.QueryValueEx(key, "InstallLocation")[0]) / "Bin" / "Inventor.exe"


def launch_inventor(timeout: float = 300) -> int:
    process = subprocess.Popen([str(inventor_exe())])
    started = time.time()
    while time.time() - started < timeout:
        app = attach_inventor()
        try:
            if app is not None and app.Ready:
                return process.pid
        except Exception:
            pass
        time.sleep(3)
    raise RuntimeError(f"Inventor (pid {process.pid}) did not become ready in {timeout:.0f} s")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", action="store_true",
                        help="launch Inventor if none runs (this run then owns it)")
    parser.add_argument("--quit", action="store_true",
                        help="close this run's documents unsaved; quit Inventor only if this run started it")
    args = parser.parse_args()
    log(f"\n=== live test {datetime.now():%Y-%m-%d %H:%M:%S} ===")
    ownership = InventorOwnership(attach_inventor, inventor_pids, launch_inventor, app_pid)
    try:
        ownership.begin(start=args.start)
        asyncio.run(run(ownership))
    except Exception as exc:  # the service, the connector or Inventor broke: record it, still close our documents when asked
        while isinstance(exc, BaseExceptionGroup) and len(exc.exceptions) == 1:
            exc = exc.exceptions[0]  # the client's task group wraps the real error
        failures.append(f"{type(exc).__name__}: {exc}")
        log(f"  FAIL {type(exc).__name__}: {exc}")
    if args.quit:
        ownership.finish()
    log(f"=== {'FAILED: ' + '; '.join(failures) if failures else 'all checks passed'} (log: {log_file()}) ===")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
