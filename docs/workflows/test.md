---
title: "Test — the pytest suite with a fake Inventor"
type: workflow
updated: 2026-11-15
sources: [tests/, pyproject.toml]
related: [live-test.md, ../modules/server.md, ../concepts/known-gaps.md]
tags: [test, pytest, tdd]
---

# Test

```powershell
.venv\Scripts\python.exe -m pytest -q                          # the whole suite, no Inventor needed
.venv\Scripts\python.exe -m pytest -q tests\test_connect.py   # one file while iterating
```

Root runner target: `inventormcp` (`.claude/run-tests.ps1` in the root, wired by the coordinator). Write the test
first for every change ([root 0007](../../../../docs/decisions/0007-tdd-and-one-test-runner.md)).

| File | Pins |
|---|---|
| `fake_inventor.py` | the fake COM tree: an Inventor 2024 `Application` with one unsaved part (a 100 × 60 × 10 mm plate, in cm), 1-based collections, and a journal of every property set and changing call |
| `conftest.py` | fixture `inventor`: points `server.inv._app` at the fake |
| `test_tool_contract.py` | the 36 upstream tools, listed once, each described; `save_document`'s `path` is required |
| `test_reads_do_not_modify.py` | the eight read tools leave the journal empty, and see the part right ([0003](../decisions/0003-reads-never-modify-saves-need-a-path.md)) |
| `test_save_needs_path.py` | no save without a path; `SaveAs` to the resolved path; save and export refuse a path that is or resolves under ACC: trailing dots and spaces, UNC, `\\?\`, relative paths, a junction, a directory symlink, an 8.3 short name (the last two skip without the symlink privilege or with 8.3 names off) |
| `test_connect.py` | attach only; launch with `INVENTOR_AUTOSTART=1`; no COM at import ([0002](../decisions/0002-attach-only-launch-on-opt-in.md)) |
| `test_server_log.py` | the server log is in the temp folder; ACC refused ([0004](../decisions/0004-logs-in-a-self-cleaning-temp-folder.md)) |
| `test_temp_files.py`, `test_prune_reparse.py` | `TempFolder`, adapted from CEM_AutocadMCP (the file-symlink case skips without the privilege) |
| `test_no_acc_writes.py` | static guard: no ACC path in code, no write derived from `__file__` |
| `test_no_gencache.py` | no `gencache` / `EnsureDispatch` in code |
| `test_live_test_quit.py` | `live_test.py --quit` closes only the run's documents (by `InternalName`), restores `SilentOperation`, and quits only an Inventor the run started with `--start`, still on that PID, with nothing else open; no launch when one runs; importing `live_test` writes no log ([live test](live-test.md)) |
| `test_divergence_marked.py` | every hunk changed against `upstream/main` in `src` and `pyproject.toml` carries `Cemengal`; skips without the `upstream` ref ([0001](../decisions/0001-minimal-marked-divergence-from-upstream.md)) |

**What it cannot cover:** geometry. The fake has no modelling kernel; feature tools are verified only through the
[live test](live-test.md). Pin each live finding with a fake test.
