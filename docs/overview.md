---
title: "CEM_InventorMCP — overview"
type: overview
updated: 2026-11-15
sources: [README.md, src/server.py, src/inventor_api.py, pyproject.toml, .mcp.json]
related: [index.md, concepts/upstream-and-fork.md, modules/server.md, concepts/inventor-2024.md]
tags: [overview]
---

# CEM_InventorMCP overview

An MCP server that lets an AI agent such as Claude build and inspect parametric parts in a **running Autodesk
Inventor** on the same Windows machine. It is a fork of `NeonGlay/inventor-mcp`, MIT
([upstream and fork](concepts/upstream-and-fork.md)). It is half of the Inventor specialist the user asked for on
2026-11-15 («Tenemos que crear un especialista en Inventor»); the other half is the add-in CEM_InventorAPI, owned by
another agent. Vault comes later.

```
Claude Code ──stdio (MCP)──> .venv\Scripts\python.exe -m src.server     (FastMCP, src/server.py)
                                InventorConnection (src/inventor_api.py, mm in, cm to COM)
                                  └─ COM (pywin32 dynamic dispatch) ──> Inventor.exe, ActiveDocument
```

- **No add-in inside Inventor.** The server is an out-of-process COM client; nothing is deployed into Inventor.
- **36 tools** ([server](modules/server.md)): sketches (rectangle, circle, line, polygon, closed profile), extrude,
  revolve, native holes (drilled, tapped, counterbore, linear placement), fillet, chamfer, circular pattern, sheet
  metal (thickness, face, flange, cut), parameters, feature list/delete/suppress, topology finders, `inspect`,
  `transaction`, `reload_api` and the unrestricted `execute_python`
  ([0005](decisions/0005-execute-python-stays-unrestricted.md)). Feature tools report a volume/topology delta.
- **Attach, never launch by default** ([0002](decisions/0002-attach-only-launch-on-opt-in.md)); **reads change
  nothing, saves need the user's path** ([0003](decisions/0003-reads-never-modify-saves-need-a-path.md)).
- **Files:** the server writes only its log, `%TEMP%\Cemengal\InventorMCP\server-yyyyMMdd.log`; `live_test.py`
  logs beside it ([0004](decisions/0004-logs-in-a-self-cleaning-temp-folder.md)). A save or an export goes only to
  the path the user gives, never under ACC.
- **Install:** its own `.venv` (`pip install -e ".[dev]"`); Claude Code inside this repo gets the server from the
  tracked `.mcp.json` ([connect an agent](workflows/connect-an-agent.md)).
- **Version:** upstream's knowledge is for Inventor 2026 ([API notes](inventor-api-notes.md)); this machine runs
  Inventor Professional 2024 (registry `RegistryVersion28.0`, Spanish) — differences in
  [Inventor 2024](concepts/inventor-2024.md).

## In the product family

One of the Autodesk MCP servers under `CEM_IA/`: CEM_RevitMCP, CEM_NavisworksMCP, CEM_Civil3DMCP, CEM_AutocadMCP
(also a Python COM fork, the model for this repo's schema, temp folder and tests) and this one. It makes no
CEM_API request. Python 3.12+ (the `.venv` runs 3.14, [0006](decisions/0006-venv-on-the-miniforge-python.md)),
`mcp>=1.2,<2`, `pywin32`.
