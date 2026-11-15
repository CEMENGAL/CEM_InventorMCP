# CEM_InventorMCP

A fork of `NeonGlay/inventor-mcp`: a Python MCP server over stdio (`src/server.py`, FastMCP, 36 tools, with
`src/inventor_api.py`'s `InventorConnection`) that drives a running Autodesk Inventor through COM (`pywin32`). Claude
Code (through `.mcp.json`) starts it as `.venv\Scripts\python.exe -m src.server`; there is no add-in inside Inventor.
Upstream developed it on Inventor 2026; this machine runs **Inventor 2024**.

**Read [docs/index.md](docs/index.md) ("Start here") before planning or editing**, then the pages it
names. The wiki holds the conventions, the decisions and their reasons, and the known gaps. The
upstream README and `docs/inventor-api-notes.md` describe upstream's intent and Inventor 2026; the code and the wiki win.

Load the `cem-inventormcp-dev` skill (`.claude/skills/cem-inventormcp-dev/SKILL.md`) before writing code.
Cross-repo rules: [../../CROSS_REPO.md](../../CROSS_REPO.md).

Every commit carries its wiki update ([docs/workflows/finish-a-change.md](docs/workflows/finish-a-change.md)).
Commit message: `FEAT|FIX|REFACTOR|DOCS - Description. <issue URL>`. **That line is the entire
message**: no body, no file list, no test tally, no `Co-Authored-By`. Use one `git commit -m "..."`.
