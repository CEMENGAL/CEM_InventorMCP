---
title: "CEM_InventorMCP wiki — index"
type: index
updated: 2026-11-28
sources: [README.md, src/server.py, src/inventor_api.py, CLAUDE.md]
related: [overview.md, log.md]
tags: [index]
---

# CEM_InventorMCP wiki

## Start here

**1. Read [overview.md](overview.md).** CEM_InventorMCP is a **fork of `NeonGlay/inventor-mcp`**: a Python FastMCP
server over stdio (`src/server.py`, 36 tools) that drives a running Autodesk Inventor through COM (`pywin32`) with
`src/inventor_api.py`'s `InventorConnection`. Claude Code starts it from `.mcp.json` as
`.venv\Scripts\python.exe -m src.server`; nothing runs inside Inventor. Upstream targets Inventor 2026; this machine
runs **Inventor Professional 2024** (Spanish UI). Upstream vs our parts: [upstream and fork](concepts/upstream-and-fork.md).

**2. Hard rules.** Each links to its reason.

1. Change upstream code only for a recorded Cemengal need; mark it with a `# Cemengal` comment
   → [0001](decisions/0001-minimal-marked-divergence-from-upstream.md)
2. Never `gencache.EnsureDispatch`: it breaks `GetActiveObject` → [Inventor 2024](concepts/inventor-2024.md),
   upstream's [API notes](inventor-api-notes.md)
3. `connect` attaches; Inventor is launched only with `INVENTOR_AUTOSTART=1`; find it through COM or the
   registry, never by searching drives → [0002](decisions/0002-attach-only-launch-on-opt-in.md)
4. A read never modifies the document; no save without the user's explicit path; nothing saved or exported under
   ACC → [0003](decisions/0003-reads-never-modify-saves-need-a-path.md)
5. Logs and temp files only through `TempFolder`, to `%TEMP%\Cemengal\InventorMCP\` (self-cleaning, no reparse
   points) → [0004](decisions/0004-logs-in-a-self-cleaning-temp-folder.md), root
   [0031](../../../docs/decisions/0031-nothing-writes-under-acc-logs-in-local-temp.md)
6. `execute_python` is unrestricted: never save, close or quit the user's work through it →
   [0005](decisions/0005-execute-python-stays-unrestricted.md)
7. Inventor is shared with other agents and the user: ask the coordinator before starting it; close only what your
   run created, without saving; quit only an Inventor your run started →
   [live test](workflows/live-test.md)

**3. Before you change X, read Y.**

| Task / area | Read |
|---|---|
| Add or change a tool | [server](modules/server.md), [test](workflows/test.md), [0001](decisions/0001-minimal-marked-divergence-from-upstream.md) |
| An enum, an API call or a template that fails on Inventor 2024 | [Inventor 2024](concepts/inventor-2024.md), upstream's [API notes](inventor-api-notes.md) |
| Connecting, "Inventor is not running", launching Inventor | [0002](decisions/0002-attach-only-launch-on-opt-in.md), [server](modules/server.md) |
| Saving, exporting, anything that writes a file | [0003](decisions/0003-reads-never-modify-saves-need-a-path.md), [0004](decisions/0004-logs-in-a-self-cleaning-temp-folder.md), [temp-files](modules/temp-files.md) |
| `execute_python`, `reload_api`, transactions | [0005](decisions/0005-execute-python-stays-unrestricted.md), [server](modules/server.md) |
| The `.venv`, `.mcp.json`, the Python version | [connect an agent](workflows/connect-an-agent.md), [0006](decisions/0006-venv-on-the-miniforge-python.md) |
| Testing against a live Inventor | [live test](workflows/live-test.md) |
| Pulling from upstream | [upstream and fork](concepts/upstream-and-fork.md) |
| Anything | [known gaps](concepts/known-gaps.md) |

**4. Test and verify:** [test](workflows/test.md) with `.venv\Scripts\python.exe -m pytest -q`, then the
[live test](workflows/live-test.md) through MCP for anything COM-bound.

**5. Finish:** [finish a change](workflows/finish-a-change.md). Every commit carries its `docs/` update. Lint with
`python ../../tools/wiki/wiki_lint.py .`. The message is one line, `TYPE - Description. <issue URL>`, committed on
`main` after the user sends the issue link.

## Catalog

### Hub

- [overview.md](overview.md): what the server is, how Claude reaches Inventor, its place among the MCP servers.
- [log.md](log.md): append-only history of ingests, lints and queries.

### Modules

- [server](modules/server.md): `src/server.py` and `src/inventor_api.py`, the 36 tools, `execute_python`, the settings.
- [temp-files](modules/temp-files.md): `src/temp_files.py`, `TempFolder`, the self-cleaning temp folder.

### Concepts

- [upstream-and-fork](concepts/upstream-and-fork.md): the fork divergence, file by file, and how to sync.
- [inventor-2024](concepts/inventor-2024.md): what differs on this machine's Inventor 2024 from upstream's 2026 notes.
- [inventor-api-notes](inventor-api-notes.md): upstream's Inventor 2026 COM field notes, unchanged.
- [known-gaps](concepts/known-gaps.md): what is missing, unverified or risky, with the open review items I-3 and I-4.

### Workflows

- [test](workflows/test.md): the pytest suite, the fake Inventor, what it cannot cover.
- [live-test](workflows/live-test.md): `live_test.py` through MCP stdio, with the recorded runs.
- [connect-an-agent](workflows/connect-an-agent.md): the `.venv`, Claude Code through `.mcp.json`, other clients.
- [finish-a-change](workflows/finish-a-change.md): commit with the wiki ingest.

### Decisions

- [0001](decisions/0001-minimal-marked-divergence-from-upstream.md): minimal, marked divergence from upstream (current).
- [0002](decisions/0002-attach-only-launch-on-opt-in.md): attach to a running Inventor; launch only on opt-in (current).
- [0003](decisions/0003-reads-never-modify-saves-need-a-path.md): reads never modify; saves need an explicit path; nothing under ACC (current).
- [0004](decisions/0004-logs-in-a-self-cleaning-temp-folder.md): logs in a self-cleaning temp folder (current).
- [0005](decisions/0005-execute-python-stays-unrestricted.md): `execute_python` stays unrestricted, with a rule for agents (current).
- [0006](decisions/0006-venv-on-the-miniforge-python.md): the `.venv` on miniforge's Python 3.14, `mcp>=1.2,<2` (current).

### Sources

- [commits 2026-06](sources/commits/2026-06.md): upstream's four commits.
- [commits 2026-11](sources/commits/2026-11.md): the Cemengal bootstrap (CEMENGAL/CEM_InventorMCP#1), the QA and security review findings and how each ended, the commit.

### Issues

- [CEMENGAL/CEM_InventorMCP#1](sources/issues/CEMENGAL-CEM_InventorMCP-1.md): the bootstrap issue and its outcome; its record is in commits 2026-11.
- [CEMENGAL/CEM_Workspace#12](sources/issues/CEMENGAL-CEM_Workspace-12.md): MCP entries named after their repo; `inventor-mcp` became `cem-inventormcp-local`, the server `cem-inventormcp`.
