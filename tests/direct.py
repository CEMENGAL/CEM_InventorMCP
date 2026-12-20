"""A connection with no service in between: what a tool sends goes as JSON to the session, on a thread that is not the
protocol's, as in the connector, and its answer comes back."""
import asyncio
import json

from mcp.server.fastmcp.exceptions import ToolError

from cem_inventor_mcp.tools import ALL_TOOLS

TOOLS = {tool.name: tool for tool in ALL_TOOLS}


class Direct:
    def __init__(self, session):
        self.session = session

    async def call(self, command, params=None):
        sent = json.loads(json.dumps(params or {}))
        return json.loads(json.dumps(await asyncio.to_thread(self.session.run, command, sent)))


async def outcome(connection, name, arguments) -> tuple[bool, str]:
    """(is_error, text) of a call, as its MCP client reads it."""
    try:
        return False, "\n".join(block.text for block in await TOOLS[name].run(connection, arguments))
    except ToolError as error:
        return True, str(error)
