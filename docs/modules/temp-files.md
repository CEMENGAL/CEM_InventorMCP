---
title: "temp-files — src/temp_files.py, the self-cleaning temp folder"
type: module
updated: 2026-11-15
sources: [src/temp_files.py, tests/test_temp_files.py, tests/test_prune_reparse.py, tests/test_server_log.py, ../../../CEM_AutocadMCP/autocad_mcp/temp_files.py]
related: [../decisions/0004-logs-in-a-self-cleaning-temp-folder.md, ../../../../docs/decisions/0031-nothing-writes-under-acc-logs-in-local-temp.md, server.md]
tags: [module, logs, temp]
---

# temp-files: `src/temp_files.py`

This repo's implementation of root decision
[0031](../../../../docs/decisions/0031-nothing-writes-under-acc-logs-in-local-temp.md), copied from CEM_AutocadMCP's
`autocad_mcp/temp_files.py` ([its page](../../../CEM_AutocadMCP/docs/modules/temp-files.md)) without that repo's
`exports\` rule, since this server writes no exports. A Cemengal-only file.

```python
from src.temp_files import TempFolder

log = TempFolder().log_path("server")          # %TEMP%\Cemengal\InventorMCP\server-20261115.log
scripts = TempFolder().artefact_dir("Scripts")  # %TEMP%\Cemengal\InventorMCP\Scripts\
```

| Member | Contract |
|---|---|
| `TempFolder(app="InventorMCP", base=None, max_age_days=7, max_bytes=50 MB)` | `root = <base or tempfile.gettempdir()>\Cemengal\<app>`; `base` is for tests |
| `log_path(name, ext=".log", day=None)` | `root\<name>-yyyyMMdd<ext>`; creates `root`; the caller appends |
| `artefact_dir(kind)` | `root\<kind>\`, created |
| `prune(now=None)` | files older than `max_age_days`, then the oldest until under `max_bytes`; empty subfolders go; locked files skipped; never raises |
| `under_acc(path)` | true for any path with an `ACCDocs` segment, case-insensitive, trailing dots and spaces ignored; also used by `save_document` and `export_document` |
| `resolve_path(path)` | `realpath(abspath(path))`: absolute against the working directory, Windows-normalized, junctions, symlinks and 8.3 names resolved on the existing part ([0003](../decisions/0003-reads-never-modify-saves-need-a-path.md)) |
| `is_reparse(path)` | a junction, symlink or other reparse point; an unreadable path counts as one |

- **Once per process:** the first `log_path` or `artefact_dir` for a root prunes it.
- **Refuses ACC** before anything is created, and **never writes or deletes through a reparse point** (CEM_AutocadMCP's
  SEC-1, CWE-59): the walk neither lists nor enters one, a delete re-checks the chain, and `_prepare` raises before the
  prune and again after `mkdir`.

Users: the server's log ([server](server.md)) and `live_test.py`'s log. Tests: `tests/test_temp_files.py`,
`tests/test_prune_reparse.py` (junctions at the subfolder, nested subfolder, root and `Cemengal` parent),
`tests/test_server_log.py`, and the static guard `tests/test_no_acc_writes.py`.
