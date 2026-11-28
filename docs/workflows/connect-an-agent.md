---
title: "Connect an agent — the .venv and .mcp.json"
type: workflow
updated: 2026-11-28
sources: [.mcp.json, .claude/settings.local.json, pyproject.toml, .mcp.json.example, README.md]
related: [../sources/issues/CEMENGAL-CEM_Workspace-12.md, ../decisions/0006-venv-on-the-miniforge-python.md, live-test.md, ../decisions/0002-attach-only-launch-on-opt-in.md]
tags: [setup, mcp, venv]
---

# Connect an agent

**Once per checkout** (the `.venv` is untracked, [0006](../decisions/0006-venv-on-the-miniforge-python.md)):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

**Claude Code inside this repo** reads the tracked `.mcp.json`:

```json
"cem-inventormcp-local": { "type": "stdio", "command": ".venv/Scripts/python.exe", "args": ["-m", "src.server"] }
```

next to the shared `qmd` server (`http://127.0.0.1:8181/mcp`, root 0020). `.claude/settings.local.json` enables both.
The entry is named after the repo, with `-local` because the server runs on this machine; the server's own name
(`serverInfo.name`) is `cem-inventormcp` wherever it runs, and the tools read `mcp__cem-inventormcp-local__<tool>`
(root [0050](../../../../docs/decisions/0050-skills-and-wikis-live-on-the-platform.md) point 8,
[CEMENGAL/CEM_Workspace#12](../sources/issues/CEMENGAL-CEM_Workspace-12.md); `tests/test_tool_contract.py` pins both).
The path is relative: Claude Code starts a project server in the project folder. The editable install puts `src` on
the `.venv`'s path, so the server also starts from any working folder (the live test uses `%TEMP%`).

**Another client** (Claude Desktop, another repo): use the absolute path of this `.venv\Scripts\python.exe` with
`-m src.server`. Upstream's `.mcp.json.example` (system `python` with a `cwd`) still works but uses no `.venv`.

**Start Inventor first**, or set `INVENTOR_AUTOSTART=1` in the server's environment
([0002](../decisions/0002-attach-only-launch-on-opt-in.md)); the first call is `connect`. On this machine Inventor is
shared: an agent asks its coordinator before starting it.

**`KeyError: '_dispobj_'`** means a stale `gen_py` cache from someone's `EnsureDispatch`: delete
`%LOCALAPPDATA%\Temp\gen_py` (upstream's note).
