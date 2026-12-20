"""Who may call each tool (CEMENGAL/CEM_Workspace#71), and that an Inventor with no account serves exactly a lector's."""
import re

import pytest
from cem_mcp_service.roles import Role

from cem_inventor_mcp.profile import INVENTOR
from cem_inventor_mcp.program import PROGRAM
from cem_inventor_mcp.session import Session
from cem_inventor_mcp.tools import ALL_TOOLS, InventorTool
from src import server

ROLES = {
    "lector": {"connect", "status", "inspect", "list_edges", "list_faces", "list_features", "get_parameters", "find_edge", "find_face"},
    "editor": {
        "create_part", "create_sketch", "draw_rectangle", "draw_circle", "draw_line", "draw_polygon", "draw_closed_profile", "extrude",
        "revolve", "fillet", "chamfer", "hole", "hole_linear", "circular_pattern", "delete_feature", "suppress_feature",
        "set_sheet_metal_thickness", "sheet_metal_face", "flange", "sheet_metal_cut", "set_parameter", "add_parameter", "transaction",
        "save_document", "export_document",
    },
    "admin": {"execute_python"},
}


def test_the_role_of_each_tool():
    assert {role: {tool.name for tool in ALL_TOOLS if Role.of(tool) == role} for role in Role.NAMES} == ROLES
    assert [len(ROLES[role]) for role in Role.NAMES] == [9, 25, 1]
    assert len({tool.name for tool in ALL_TOOLS}) == len(ALL_TOOLS) == 35


def test_every_tool_of_the_source_is_published_with_a_role():
    assert {tool.name for tool in server.mcp._tool_manager.list_tools()} == set().union(*ROLES.values())


def test_a_tool_cannot_be_published_without_a_role_the_platform_knows():
    source = server.mcp._tool_manager.get_tool("inspect")
    for role in (None, "", "owner"):
        with pytest.raises(ValueError):
            InventorTool(source, role)


def test_an_inventor_with_no_account_serves_a_lectors_tools():
    """execute_python is an admin's, through the service: never this computer's own mode."""
    assert PROGRAM.read_only_tools == ROLES["lector"]


def test_what_the_connector_knows_of_inventor():
    assert (PROGRAM.profile, PROGRAM.open_session) == (INVENTOR, Session)
    assert (PROGRAM.exe, tuple(PROGRAM.progids), PROGRAM.window_property) == ("Inventor.exe", ("Inventor.Application",), "MainFrameHWND")


def test_the_instructions_name_no_tool_a_role_may_not_have():
    beyond = ROLES["editor"] | ROLES["admin"]
    assert "connect" in INVENTOR.instructions
    assert [name for name in beyond if re.search(rf"\b{name}\b", INVENTOR.instructions)] == []
