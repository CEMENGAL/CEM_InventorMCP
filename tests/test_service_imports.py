"""The service and the bridge load no COM, so they run on the server without Inventor (CEMENGAL/CEM_Workspace#71). On
Windows the MCP SDK itself imports four pywin32 modules, and brings pywin32: those are its own business, and the only
ones these tests let through."""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

WITHOUT_COM = '''
import sys
BLOCKED = {"win32com", "pythoncom", "win32gui", "win32process", "win32event", "win32ts", "winerror"}
class Block:
    def find_spec(self, name, path=None, target=None):
        if name.partition(".")[0] in BLOCKED:
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
sys.meta_path.insert(0, Block())
'''


def run(code):
    return subprocess.run([sys.executable, "-c", WITHOUT_COM + code], capture_output=True, text=True, timeout=60, cwd=REPO)


def test_the_block_of_this_test_works():
    assert "No module named" in run("from src.inventor_api import InventorConnection; InventorConnection().connect()").stderr


def test_the_service_and_the_bridge_load_without_com():
    done = run('''
import cem_inventor_mcp.__main__ as main
from cem_mcp_service.hub_bridge import HubBridge
from cem_mcp_service.service import McpService
from cem_inventor_mcp.profile import INVENTOR
from cem_inventor_mcp.tools import ALL_TOOLS
McpService(INVENTOR, None, ALL_TOOLS, main.__version__).app()
HubBridge.of(INVENTOR).from_env({})
code = main.COMMAND.main(["--transport", "service"])  # stops at the certificate it was not given, with everything loaded
assert not BLOCKED & set(sys.modules)
sys.exit(code)
''')
    assert done.returncode == 2 and "certificate is missing" in done.stderr, done.stderr


def test_pywin32_is_asked_for_on_windows_only():
    source = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'"pywin32>=306; sys_platform == \'win32\'"', source)


def test_the_core_is_checked_and_never_declared():
    """It is not on PyPI: declared, pip could bring a stranger's package of that name."""
    source = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert not re.search(r'^\s*"cem-mcp-service', source, re.MULTILINE)
    code = "import sys; import importlib.util as u; u.find_spec = lambda n: None\nimport cem_inventor_mcp"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, cwd=REPO)
    assert done.returncode == 1
    assert "cem_inventor_mcp needs cem-mcp-service" in done.stderr and "software_mcp -e ." in done.stderr
    assert len(done.stderr.strip().splitlines()) == 1
