---
name: cem-inventormcp-dev
description: Develop CEM_InventorMCP, the Inventor MCP fork — the Python stdio FastMCP server that drives a running Autodesk Inventor (2024 here) through COM (pywin32), its 36 tools, execute_python, transactions, the attach-only connection, the temp-folder log helper, the live test and the pytest suite with fake COM. Triggers "Inventor MCP", "CEM_InventorMCP", "cem-inventormcp-local", "inventor-mcp", "MCP tool for Inventor".
---

# CEM_InventorMCP development

A fork of `NeonGlay/inventor-mcp`. `src/server.py` is a FastMCP server over stdio whose tools call
`src/inventor_api.py`'s `InventorConnection`, which drives a running Inventor through COM with `pywin32` dynamic
dispatch. All tool dimensions are millimetres; Inventor's COM units are centimetres. Claude Code starts it from the
tracked `.mcp.json` as `.venv\Scripts\python.exe -m src.server`; nothing runs inside Inventor. Upstream targets
Inventor 2026; this machine runs Inventor Professional 2024 with a Spanish UI.

**Before planning or editing, read [docs/index.md](../../../docs/index.md) ("Start here"), then the pages it names.**
Search with qmd when the index is not enough (`qmd query -c cem_inventormcp "..."`).

## Hard rules

- It is a fork: change upstream code only for a recorded Cemengal need or a bug that breaks a tool, and mark each
  change with a `# Cemengal` comment ([0001](../../../docs/decisions/0001-minimal-marked-divergence-from-upstream.md)).
- Never use `win32com.client.gencache.EnsureDispatch`: its `gen_py` cache breaks `GetActiveObject`
  (`tests/test_no_gencache.py`). Dynamic dispatch only.
- `connect` attaches to a running Inventor; the server launches Inventor only with `INVENTOR_AUTOSTART=1`. Find
  Inventor through COM or the registry, never by searching drives
  ([0002](../../../docs/decisions/0002-attach-only-launch-on-opt-in.md)).
- A read tool never modifies the document. No tool saves unless the user gives an explicit path, and nothing is
  saved or exported under ACC (any `ACCDocs` segment)
  ([0003](../../../docs/decisions/0003-reads-never-modify-saves-need-a-path.md)).
- Logs and temporary artefacts go only through `src.temp_files.TempFolder` to `%TEMP%\Cemengal\InventorMCP\`,
  which prunes itself and never follows a reparse point; nothing writes beside its own script
  ([0004](../../../docs/decisions/0004-logs-in-a-self-cleaning-temp-folder.md), root
  [0031](../../../../../docs/decisions/0031-nothing-writes-under-acc-logs-in-local-temp.md)).
- `execute_python` is the one unrestricted tool (local stdio only). Never save, close or quit the user's documents
  or Inventor through it; a save goes through `save_document` with the user's path
  ([0005](../../../docs/decisions/0005-execute-python-stays-unrestricted.md)).
- Inventor 2024 differences are fixed only where a test or a live run shows them, with a fake-COM test first
  ([Inventor 2024](../../../docs/concepts/inventor-2024.md)).
- Upstream's `skills/` stay in the repo as reference; never install them into `~/.claude`.
- Inventor is shared with other agents and the user: ask the coordinator before starting it. Close only what your run
  created, without saving, and quit only an Inventor your run started: `live_test.py --quit` does exactly that
  (`--start` to launch one you then own) ([live test](../../../docs/workflows/live-test.md)).
- Test code never ships: the package is `src` only; `tests/` stays outside it.

## Verify

```powershell
.venv\Scripts\python.exe -m pytest -q          # fake COM, no Inventor needed
.venv\Scripts\python.exe live_test.py --quit   # live, through the MCP stdio server; closes only its own part
.venv\Scripts\python.exe live_test.py --start --quit   # launches Inventor if none runs, quits only that one
python ..\..\tools\wiki\wiki_lint.py .         # 0 errors
```

A live run is not coverage: pin what it showed with a unit test ([test](../../../docs/workflows/test.md)).

## Finish: commit-time ingest

Every commit carries its own wiki update (CROSS_REPO.md §4/§9): the source page in `docs/sources/` with each decision,
its reason and the rejected alternatives; the affected pages; `docs/index.md` for new pages; one `docs/log.md` entry.
Run `python ../../tools/wiki/wiki_lint.py .` to 0 errors and commit one line: `TYPE - Description. <issue URL>`
([finish a change](../../../docs/workflows/finish-a-change.md)).
