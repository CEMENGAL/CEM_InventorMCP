"""What the shared connector needs to know of Inventor (cem_mcp_service.desktop, CEMENGAL/CEM_Workspace#71).

Not yet tried on any Inventor: that MainFrameHWND is a window of its own process, and that its main window is a visible
one with a title and no owner. Both are the first steps of the live test (live_test.py)."""
from cem_mcp_service.desktop.program import DesktopProgram

from cem_inventor_mcp.profile import INVENTOR
from cem_inventor_mcp.session import Session
from cem_inventor_mcp.tools import ROLES

PROGRAM = DesktopProgram(
    profile=INVENTOR,
    exe="Inventor.exe",
    progids=("Inventor.Application",),
    window_property="MainFrameHWND",
    open_session=Session,
    read_only_tools=frozenset(ROLES["lector"]),  # what runs on this computer without a CEM account
)
