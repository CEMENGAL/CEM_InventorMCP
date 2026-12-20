"""The 35 tools the service publishes: each one's role here, and its definition from src/server.py, its only source.

A tool sends its name and arguments to a session (session.py), on the computer with Inventor. The arguments are checked
there, by the function that uses them, so this side needs neither Inventor nor pywin32."""
from typing import Any

from cem_mcp_service.errors import SoftwareError
from cem_mcp_service.roles import Connection, Role
from mcp import types
from mcp.server.fastmcp.exceptions import ToolError

from src import server

ROLES = {
    "lector": ("connect", "status", "inspect", "list_edges", "list_faces", "list_features", "get_parameters", "find_edge", "find_face"),
    "editor": (
        "create_part", "create_sketch", "draw_rectangle", "draw_circle", "draw_line", "draw_polygon", "draw_closed_profile", "extrude",
        "revolve", "fillet", "chamfer", "hole", "hole_linear", "circular_pattern", "delete_feature", "suppress_feature",
        "set_sheet_metal_thickness", "sheet_metal_face", "flange", "sheet_metal_cut", "set_parameter", "add_parameter", "transaction",
        "save_document", "export_document",
    ),
    "admin": ("execute_python",),  # any code, as the Windows user who has Inventor open
}


class InventorTool:
    def __init__(self, source: Any, role: str):
        if role not in Role.NAMES:
            raise ValueError(f"{source.name} needs a role of the platform, not {role!r}")
        self.name, self.role, self._source = source.name, role, source

    def definition(self) -> types.Tool:
        return types.Tool(name=self.name, description=self._source.description, inputSchema=self._source.parameters)

    async def run(self, connection: Connection, arguments: dict | None) -> list[types.ContentBlock]:
        try:
            answer = await connection.call(self.name, arguments or {})
        except SoftwareError as error:
            raise ToolError(f"Error executing tool {self.name}: {error}") from None
        if answer.get("failed"):
            raise ToolError(answer["text"])
        texts = [answer["text"]] + ([answer["note"]] if answer.get("note") else [])
        return [types.TextContent(type="text", text=text) for text in texts]


ALL_TOOLS = [InventorTool(server.mcp._tool_manager.get_tool(name), role) for role, names in ROLES.items() for name in names]
