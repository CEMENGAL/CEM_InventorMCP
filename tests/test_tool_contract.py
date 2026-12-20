"""What each tool tells a model about itself (docs/modules/server.md). The whole catalogue is in test_parity.py, and the
roles in test_roles.py."""
import json
from pathlib import Path

from cem_inventor_mcp.tools import ALL_TOOLS
from src import server


def tools():
    return [tool.definition() for tool in ALL_TOOLS]


def test_every_tool_has_a_description():
    assert [t.name for t in tools() if not (t.description or "").strip()] == []


def test_save_document_requires_a_path_in_its_schema():
    save = next(t for t in tools() if t.name == "save_document")
    assert "path" in save.inputSchema.get("required", [])


def test_server_is_named_after_its_repo():
    # Cemengal: root decision 0050 point 8 (CEMENGAL/CEM_Workspace#12); the entry adds -local, the server does not
    assert server.mcp.name == "cem-inventormcp"


def test_mcp_json_declares_the_three_ways_to_use_it():
    """This computer with no account, this computer's own service, and the server's (CEMENGAL/CEM_Workspace#71)."""
    entries = json.loads((Path(__file__).resolve().parents[1] / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    ours = {name: entry for name, entry in entries.items() if "inventormcp" in name}
    python = {"type": "stdio", "command": ".venv/Scripts/python.exe"}
    assert ours == {
        "cem-inventormcp-default": {**python, "args": ["-P", "-m", "cem_inventor_mcp"]},
        "cem-inventormcp-local": {**python, "args": ["-P", "-m", "cem_inventor_mcp", "--transport", "bridge"],
                                  "env": {"CEM_INVENTORMCP_HUB_URL": "http://localhost:7448/inventor/mcp"}},
        "cem-inventormcp": {**python, "args": ["-P", "-m", "cem_inventor_mcp", "--transport", "bridge"]},
    }
