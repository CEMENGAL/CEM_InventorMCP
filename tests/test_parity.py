"""The tools as a model has always seen them (CEMENGAL/CEM_Workspace#71): the catalogue and the answers recorded from
the server of commit 883ea14 (tests/fixtures), byte for byte. What #71 changes on purpose is spelled out here."""
import asyncio
import json
from pathlib import Path

import pytest

import parity_cases as cases
from cem_inventor_mcp.session import Session
from cem_inventor_mcp.tools import ALL_TOOLS
from direct import Direct, outcome

FIXTURES = Path(__file__).resolve().parent / "fixtures"
CATALOGUE = {t["name"]: t for t in json.loads((FIXTURES / "tools_list.json").read_text(encoding="utf-8"))}
RESULTS = json.loads((FIXTURES / "results.json").read_text(encoding="utf-8"))

CONNECT = (
    "Connect to a running Autodesk Inventor. Never launches it: when none is running,\n"
    "ask the user to start Inventor.\n"
)


def test_the_catalogue_is_the_one_of_before_but_for_what_71_changes():
    expected = {name: {k: v for k, v in tool.items() if k != "outputSchema"} for name, tool in CATALOGUE.items()}
    del expected["reload_api"]
    expected["connect"]["description"] = CONNECT  # it launched Inventor with INVENTOR_AUTOSTART=1
    expected["connect"]["inputSchema"]["properties"] = {}  # `visible` was for the Inventor it launched
    now = {tool.name: tool.definition().model_dump(mode="json", exclude_none=True, by_alias=True) for tool in ALL_TOOLS}
    assert len(now) == len(ALL_TOOLS) == 35
    assert json.dumps(now, sort_keys=True, ensure_ascii=False) == json.dumps(expected, sort_keys=True, ensure_ascii=False)


def test_every_tool_has_a_recorded_answer():
    assert list(RESULTS) == list(cases.SCENES)
    assert cases.tools_used() == {tool.name for tool in ALL_TOOLS}


@pytest.mark.parametrize("scene", cases.SCENES)
def test_every_answer_and_every_call_to_inventor_is_the_one_of_before(scene, tmp_path):
    def start(app):
        direct = Direct(Session(lambda: app))

        async def call(name, arguments):
            return await outcome(direct, name, arguments)

        return call

    played = asyncio.run(cases.play(scene, tmp_path, start))
    for now, before in zip(played, RESULTS[scene], strict=True):
        assert json.loads(json.dumps(now)) == before
