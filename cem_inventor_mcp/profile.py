"""Inventor's profile for the shared service core (cem_mcp_service, CEMENGAL/CEM_Workspace#68, #71).

The service, its guard, the identity, the relay, the bridge and the instance supervisor are the core's, which names no
software: every name and number that is Inventor's is here. `/inventor/*` is this repo's alone."""
from cem_mcp_service.profile import SoftwareProfile

# Opening the connector is pressing it, also with one open already, and only a press opens the sign-in window
# (CEMENGAL/CEM_Workspace#76). Inventor has no button of its own yet: only the shortcut.
_OPEN = "on the computer with Inventor, open CEM_InventorMCP from the Start menu"

INVENTOR = SoftwareProfile(
    key="inventor",
    path_prefix="/inventor",  # /inventor/mcp and /inventor/connect
    default_port=7448,
    server_name="cem-inventormcp",
    session_header="X-Cem-Inventor-Session",
    vpn_only_code="inventormcp_vpn_only",
    sessions_tool="inventor_sessions",
    use_session_tool="inventor_use_session",
    sessions_tool_description=(
        "CEMENGAL TOOL (InventorMCP sessions, read-only): the Inventors your connector has joined to the InventorMCP "
        "service: id, machine, process id, active document, and which one this connection is bound to. With several, "
        "bind one with inventor_use_session before any other call. The document says so when another Inventor is open "
        "on that computer and cannot be reached."
    ),
    use_session_tool_description=(
        "CEMENGAL TOOL (InventorMCP sessions, read-only): bind this connection to one of your connected Inventors (an "
        "id from inventor_sessions): every later Inventor call goes to it, and fails if that Inventor closes (never "
        "another one). Needed when you have several Inventors connected."
    ),
    url_env="CEM_INVENTORMCP_HUB_URL",
    session_env="CEM_INVENTORMCP_SESSION",
    default_url="https://vpn.cemengal.app/inventor/mcp",
    user_folder=("Cemengal", "InventorMCP"),
    logger="cem_inventor_mcp",
    app="Inventor",
    apps="Inventors",
    an_app="an Inventor",
    log_noun="inventor",
    button="CEM_InventorMCP",
    sign_in=f"{_OPEN} and sign in",
    sign_in_again=f"{_OPEN} again, and sign in if it asks",
    service_label="InventorMCP",
    mcp_label="Inventor MCP",
    max_sessions=8,
    call_timeout=120,
    hold_after_timeout=True,  # a call that outlives it is still running in Inventor
    concurrent_calls=1,  # Inventor does one thing at a time, and the supervisor needs it
    max_message_bytes=1024 * 1024,
    # What every client reads, whatever its role: it names no tool that a role may not have.
    instructions=(
        "MCP server for parametric 3D modeling in Autodesk Inventor. "
        "All dimensions are in millimeters. "
        "Call connect first: it attaches to the Inventor the user has open and never launches one. "
        "Your tools are the ones your CEM role reaches. "
        "To model: a new part, a sketch, its geometry, then the solid. "
        "Save only when the user asks, to the explicit path the user gives."
    ),
)
