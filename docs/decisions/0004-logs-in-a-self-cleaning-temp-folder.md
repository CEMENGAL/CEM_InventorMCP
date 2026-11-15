---
title: "0004 — Logs and temporary files in a self-cleaning %TEMP%\\Cemengal\\InventorMCP"
type: decision
status: current
updated: 2026-11-15
sources: [src/temp_files.py, src/server.py, live_test.py, tests/test_temp_files.py, tests/test_prune_reparse.py, tests/test_server_log.py, tests/test_no_acc_writes.py, ../../../../docs/decisions/0031-nothing-writes-under-acc-logs-in-local-temp.md]
related: [../modules/temp-files.md, ../../../CEM_AutocadMCP/docs/decisions/0003-no-writes-under-acc-or-beside-scripts.md]
tags: [logs, temp, acc, guard]
---

# 0004 — Logs and temporary files in a self-cleaning `%TEMP%\Cemengal\InventorMCP`

## Context

Root [0031](../../../../docs/decisions/0031-nothing-writes-under-acc-logs-in-local-temp.md) holds MCP servers strictly:
nothing under ACC or beside the tool's own files; logs in a local temp folder that cleans itself. Upstream writes no
file of its own (FastMCP logs to stderr); this fork adds a server log and `live_test.py`'s log. The brief: reuse
CEM_AutocadMCP's temp-files approach.

## Decision

- `src/temp_files.py` is CEM_AutocadMCP's `TempFolder` with `app="InventorMCP"`, minus its `exports\` rule (no
  exports here): the first write of a process prunes files older than 7 days, then the oldest until under 50 MB;
  it refuses ACC and never lists, enters, deletes or writes through a reparse point (CEM_AutocadMCP's SEC-1).
- `server.main()` adds a `FileHandler` on `server-yyyyMMdd.log` (INFO, so tool calls and errors are recorded); a
  failure to open it never stops the server. `live_test.py` appends to `live-test-yyyyMMdd.log`.
- Guards: `tests/test_no_acc_writes.py` (no ACC path spelled; no Python write derived from `__file__`), plus the
  temp-folder and reparse tests copied and adapted from CEM_AutocadMCP.

**Rejected:**
- Importing CEM_AutocadMCP's module across repos: siblings do not import each other's code outside the 0001 root
  pattern, and its exports rule does not apply here.
- Console-only logging: an MCP server's stderr is swallowed by the client; a file is what a later agent can read.

## Consequences

- A future artefact (a script dump, a screenshot) uses `TempFolder().artefact_dir(kind)`.
- The two copies of `TempFolder` can drift; a fix to one should be offered to the other ([known gaps](../concepts/known-gaps.md) 10).
