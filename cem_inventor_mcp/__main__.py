"""`python -P -m cem_inventor_mcp [--transport stdio|bridge|connector|service]`: the four ways to run CEM_InventorMCP,
which are the core's (cem_mcp_service.desktop.command). `-P`: no code of the folder it is started in.

- `stdio` (default, cem-inventormcp-default): this computer's Inventor, with no account, a lector's tools only.
- `bridge` (cem-inventormcp and cem-inventormcp-local): to the service, with the session the sign-in saved.
- `connector`: joins this computer's Inventor to the service.
- `service --cem-api-cert F [--port 7448]`: the service itself, on 127.0.0.1, with no Inventor and no pywin32.

The tools and the program are imported only by what uses them (tests/test_service_imports.py)."""
import sys

from cem_mcp_service.desktop.command import DesktopCommand

from cem_inventor_mcp import __version__
from cem_inventor_mcp.profile import INVENTOR


def _tools():
    from cem_inventor_mcp.tools import ALL_TOOLS

    return ALL_TOOLS


def _program():
    from cem_inventor_mcp.program import PROGRAM

    return PROGRAM


COMMAND = DesktopCommand(INVENTOR, __version__, module="cem_inventor_mcp", tools=_tools, program=_program)

if __name__ == "__main__":
    sys.exit(COMMAND.main())
