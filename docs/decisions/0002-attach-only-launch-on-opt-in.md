---
title: "0002 — Attach to a running Inventor; launch it only on opt-in"
type: decision
status: current
updated: 2026-11-15
sources: [src/inventor_api.py, tests/test_connect.py, https://github.com/CEMENGAL/CEM_InventorMCP/issues/1, ../../../CEM_AutocadMCP/docs/decisions/0002-lazy-connection-and-progid-discovery.md]
related: [../modules/server.md, ../workflows/live-test.md, ../concepts/inventor-2024.md]
tags: [com, connection]
---

# 0002 — Attach to a running Inventor; launch it only on opt-in

## Context

Upstream's `connect` tries `GetActiveObject("Inventor.Application")` and, failing that, `Dispatch`, which starts a
new Inventor. On this machine Inventor is shared: another agent (CEM_InventorAPI's) also needs it, only one can use
it at a time, and the coordinator decides who starts it. An agent calling `connect` must not silently launch a
multi-gigabyte application, possibly a second instance. CEM_AutocadMCP solved the same problem with
`ACAD_AUTOSTART=1`.

## Decision

- `connect` attaches through `GetActiveObject("Inventor.Application")` (the registered ProgID; `CurVer` is
  `Inventor.Application.1`), never by searching drives for `Inventor.exe`.
- With no Inventor running it raises `RuntimeError("Inventor is not running. Start Inventor, then call connect
  again (set INVENTOR_AUTOSTART=1 to let the server launch it).")`.
- Only when the server's environment has `INVENTOR_AUTOSTART=1` does it fall back to upstream's `Dispatch` and
  `Visible`.
- Importing the server touches no COM; upstream already connected only on `connect` (or on `execute_python`).

Pinned by `tests/test_connect.py` (attach, no launch by default, launch on opt-in, no COM at import).

**Rejected:**
- Removing the launch entirely: a single-user machine may want it; the opt-in costs one line.
- Connecting implicitly on every tool, as CEM_AutocadMCP does: a larger change to upstream's explicit `connect`
  design for no observed problem.

## Consequences

- An agent that gets "Inventor is not running" asks the user or its coordinator; the live test starts Inventor by
  hand after asking ([live test](../workflows/live-test.md)).
