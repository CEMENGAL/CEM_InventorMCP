"""cem-inventormcp-default: this computer's Inventor with no CEM account, as its own process. Only Inventor is invented."""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from cem_inventor_mcp.profile import INVENTOR
from test_roles import ROLES

WITH_AN_INVENTOR = f'''
import sys
sys.path.insert(0, {str(Path(__file__).parent)!r})
import win32com.client
from fake_inventor import modelling_app
win32com.client.GetActiveObject = lambda progid, app=modelling_app()[0]: app
from cem_inventor_mcp.__main__ import COMMAND
sys.exit(COMMAND.main([]))
'''


def test_with_no_account_it_reads_and_never_changes_or_runs_code(tmp_path):
    async def go():
        started = StdioServerParameters(command=sys.executable, args=["-c", WITH_AN_INVENTOR], cwd=str(tmp_path),
                                        env={"TEMP": str(tmp_path), "TMP": str(tmp_path), "LOCALAPPDATA": str(tmp_path)})
        with (tmp_path / "stderr.txt").open("w", encoding="utf-8") as err:
            async with stdio_client(started, errlog=err) as (read, write), ClientSession(read, write) as client:
                assert (await client.initialize()).instructions == INVENTOR.instructions
                assert {tool.name for tool in (await client.list_tools()).tools} == ROLES["lector"]
                said = await client.call_tool("connect", {})
                assert (said.content[0].text, said.isError) == ("Connected to running Inventor 2024.3", False)
                before = (await client.call_tool("inspect", {})).content[0].text
                assert json.loads(before)["document"] == "Pieza1"
                for name in sorted(ROLES["editor"] | ROLES["admin"]):
                    said = await client.call_tool(name, {"code": "doc.Close()", "distance": 10})
                    assert said.isError and f"{name} is not read-only, and this computer's Inventor MCP" in said.content[0].text
                assert (await client.call_tool("inspect", {})).content[0].text == before

    asyncio.run(go())
    logs = list((tmp_path / "Cemengal" / "InventorMCP").glob("server-*.log"))
    assert len(logs) == 1 and "CallToolRequest" in logs[0].read_text(encoding="utf-8")


def test_a_log_that_cannot_be_written_stops_nothing(tmp_path, monkeypatch):
    import tempfile

    from cem_inventor_mcp.session import Session

    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "ACCDocs"))  # refused: every colleague would get it
    assert Session(None).run("inspect", {}) == {"text": "Error executing tool inspect: Not connected to Inventor. Call connect() first.", "failed": True}
    assert list(tmp_path.iterdir()) == []
