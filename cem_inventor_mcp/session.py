"""One session: one Inventor, its connection, its open transaction and the variables execute_python keeps.

A session runs the functions of src/server.py on a copy of that module of its own, so nothing of one session is seen
by another. COM objects belong to the thread that got them: a session is called always on the same one, where no
asyncio loop runs (cem_mcp_service.desktop)."""
import asyncio
from collections.abc import Callable
from importlib.util import find_spec, module_from_spec
from types import ModuleType
from typing import Any

from mcp.server.fastmcp.exceptions import ToolError

from src.inventor_api import InventorConnection


class OwnInventor(InventorConnection):
    """A connection to the one Inventor `find` gives, which raises when that one does not answer: never to another."""

    def __init__(self, find: Callable[[], Any]):
        super().__init__()
        self._find = find

    def connect(self) -> str:
        self._app = None
        self._app = self._find()
        return f"Connected to running Inventor {self._app.SoftwareVersion.DisplayVersion}"


class Session:
    def __init__(self, find: Callable[[], Any] | None):
        """`find` gives this session's Application; None, in the local mode: the Inventor that answers first."""
        self._server = self._copy_of_the_source()
        self._server.inv = OwnInventor(find) if find else InventorConnection()
        if find is None:  # the connector keeps a log of its own (cem_mcp_service.desktop.connector_log)
            try:
                self._server.configure_logging()
            except Exception:  # a refused or unwritable log never stops a call
                pass

    @staticmethod
    def _copy_of_the_source() -> ModuleType:
        spec = find_spec("src.server")
        module = module_from_spec(spec)  # not in sys.modules: nobody else gets this one
        spec.loader.exec_module(module)
        return module

    def run(self, name: str, arguments: dict) -> dict:
        """What the tool answered, plain data only: its text, and whether it failed."""
        tool = self._server.mcp._tool_manager.get_tool(name)
        if tool is None:
            raise LookupError(f"Unknown tool: {name}")
        try:
            return {"text": asyncio.run(tool.run(arguments))}
        except ToolError as error:
            return {"text": str(error), "failed": True}
        except SystemExit:  # execute_python's code called exit()
            return {"text": f"Error executing tool {name}: the code asked to end the process, which goes on", "failed": True}

    def document(self) -> str | None:
        """The active document's name; None with no document, no connection or no Inventor any more."""
        try:
            return str(self._server.inv.app.ActiveDocument.DisplayName)
        except Exception:
            return None

    def release(self) -> None:
        """Lets go of every object of Inventor: its variables, its transaction and its connection."""
        self._server._exec_ns.clear()
        self._server.inv._txn = self._server.inv._app = None
