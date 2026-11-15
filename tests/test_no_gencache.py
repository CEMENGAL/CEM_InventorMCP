"""Never win32com.client.gencache.EnsureDispatch: its gen_py cache breaks GetActiveObject (README, upstream notes)."""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CODE = [p for p in REPO.rglob("*.py") if not {".venv", ".git", "tests"}.intersection(p.relative_to(REPO).parts)]


def test_no_code_uses_gencache():
    offenders = [f"{p.relative_to(REPO)}:{n}" for p in CODE
                 for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                 if re.search(r"gencache|EnsureDispatch", line.split("#")[0])]
    assert offenders == []
