"""The server lists every upstream tool once, and each has a description (docs/modules/server.md)."""
import asyncio

from src import server

UPSTREAM_TOOLS = {
    "execute_python", "reload_api", "inspect", "list_edges", "list_faces", "transaction", "connect", "status",
    "create_part", "save_document", "export_document", "create_sketch", "draw_rectangle", "draw_circle",
    "draw_line", "draw_polygon", "draw_closed_profile", "extrude", "revolve", "fillet", "chamfer", "hole",
    "hole_linear", "circular_pattern", "get_parameters", "set_parameter", "add_parameter",
    "set_sheet_metal_thickness", "sheet_metal_face", "flange", "sheet_metal_cut", "find_edge", "find_face",
    "list_features", "delete_feature", "suppress_feature",
}


def tools():
    return asyncio.run(server.mcp.list_tools())


def test_every_upstream_tool_is_listed_once():
    names = [t.name for t in tools()]
    assert len(names) == len(set(names))
    assert set(names) == UPSTREAM_TOOLS


def test_every_tool_has_a_description():
    assert [t.name for t in tools() if not (t.description or "").strip()] == []


def test_save_document_requires_a_path_in_its_schema():
    save = next(t for t in tools() if t.name == "save_document")
    assert "path" in save.inputSchema.get("required", [])


def test_server_is_named_after_its_repo():
    # Cemengal: root decision 0050 point 8 (CEMENGAL/CEM_Workspace#12); the entry adds -local, the server does not
    assert server.mcp.name == "cem-inventormcp"


def test_mcp_json_entry_is_named_after_its_repo_with_local():
    import json
    from pathlib import Path

    entries = json.loads((Path(__file__).resolve().parents[1] / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    assert "cem-inventormcp-local" in entries
    assert "inventor-mcp" not in entries
