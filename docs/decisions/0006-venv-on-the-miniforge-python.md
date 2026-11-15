---
title: "0006 — The .venv on miniforge's Python 3.14, with mcp>=1.2,<2"
type: decision
status: current
updated: 2026-11-15
sources: [pyproject.toml, "pip list in .venv, 2026-11-15", "the coordinator's reply of 2026-11-15 (msg_2720830b62ed)", ../../../CEM_AutocadMCP/pyproject.toml]
related: [../workflows/connect-an-agent.md, ../concepts/upstream-and-fork.md]
tags: [venv, python, dependencies]
---

# 0006 — The `.venv` on miniforge's Python 3.14, with `mcp>=1.2,<2`

## Context

Upstream needs Python 3.12+ and `mcp[cli]>=1.0.0`, installed system-wide in its README. The brief asks for the repo's
own `.venv` and `mcp` pinned as CEM_AutocadMCP does, if compatible. The Python on `PATH` here is miniforge's base,
3.14.10. The coordinator: if pywin32 has no 3.14 wheel, build on an installed 3.12/3.13 and record it; never install a
new Python system-wide without asking.

## Decision

- `python -m venv .venv` from miniforge's base Python 3.14.10, then `.venv\Scripts\python.exe -m pip install -e ".[dev]"`.
  pywin32 312 has a 3.14 wheel, so no other interpreter was needed. Installed on 2026-11-15: `mcp` 1.30.0,
  `pywin32` 312, `pytest` 9.2.0.
- `pyproject.toml`: `mcp>=1.2,<2` (CEM_AutocadMCP's pin; FastMCP is in `mcp` since 1.2; the `[cli]` extra is only
  for `mcp dev`/`mcp install` and is dropped), `pywin32>=306`, a `dev` extra with `pytest>=8`.

**Rejected:** a conda env (CEM_API style): this server needs only pip packages, and a plain `.venv` is what
`.mcp.json` and the sibling MCP use.

## Consequences

- The `.venv` is per machine and untracked; a new checkout runs the two commands in
  [connect an agent](../workflows/connect-an-agent.md).
- If miniforge's base Python is upgraded, rebuild the `.venv`.
