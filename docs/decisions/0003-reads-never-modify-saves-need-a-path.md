---
title: "0003 — Reads never modify the document; a save needs the user's explicit path; nothing under ACC"
type: decision
status: current
updated: 2026-11-15
sources: [https://github.com/CEMENGAL/CEM_InventorMCP/issues/1, "independent QA review, pass 1 (Medium: resolved paths)", src/inventor_api.py, src/temp_files.py, src/server.py, tests/test_reads_do_not_modify.py, tests/test_save_needs_path.py, tests/fake_inventor.py, ../../../../docs/decisions/0042-files-from-cem-test-only-nothing-saved-in-acc.md]
related: [../modules/server.md, 0005-execute-python-stays-unrestricted.md, ../../../CEM_AutocadMCP/docs/decisions/0004-reads-never-modify-the-drawing.md]
tags: [safety, save, acc]
---

# 0003 — Reads never modify the document; a save needs the user's explicit path; nothing under ACC

## Context

The coordinator's contract for #1: "A read tool never modifies the document. No tool saves a document unless the user
gives an explicit path argument." Root [0042](../../../../docs/decisions/0042-files-from-cem-test-only-nothing-saved-in-acc.md):
nothing is ever saved in ACC, because the Desktop Connector syncs it to every colleague. Upstream's
`save_document(path="")` saved **in place** when the path was empty, and its server instructions ended the typical
workflow with "save", inviting an agent to overwrite the user's file. `export_document` wrote wherever it was told.

## Decision

- **Reads** (`status`, `inspect`, `list_edges`, `list_faces`, `list_features`, `get_parameters`, `find_edge`,
  `find_face`) set no property and call no `Add`/`Update`/`Save`/`Delete`. Upstream's already complied; the test
  pins it with a fake COM tree that journals every assignment and every changing call (`tests/fake_inventor.py`).
- **`save_document(path)`**: `path` is required in the tool schema; an empty or blank path raises
  `ValueError("Refusing to save without an explicit path: …")` before touching Inventor; otherwise
  `doc.SaveAs(abspath, False)`. There is no in-place `Save`.
- **`save_document` and `export_document` refuse a path that is, or resolves, under ACC** (`_target_path`), with
  the unchanged message `Refusing to <verb> under ACC (an ACCDocs folder): <path as typed>`, before any COM call.
  Three forms are checked with `src.temp_files.under_acc`, which matches a whole segment case-insensitively and
  ignores trailing dots and spaces, as Windows does (`ACCDocs. ` is `ACCDocs`):
  1. the path as typed (catches UNC `\\server\share\…\ACCDocs\…` and `\\?\` paths without touching the network);
  2. `os.path.abspath` against the server's working directory, normalized the Windows way (GetFullPathName:
     separators, `..`, trailing dots and spaces), so a relative path typed while the working directory is under ACC
     is caught;
  3. `os.path.realpath` of that (`src.temp_files.resolve_path`), which resolves junctions, symlinks and 8.3 short
     names on the part of the path that exists (GetFinalPathNameByHandle underneath); the rest need not exist.

  `SaveAs` then receives the resolved path. Added 2026-11-15 after the independent QA review (Medium): the first
  version checked only the path as typed, so `C:\DC\ACCDocs.\x.ipt`, a relative path inside ACC or a junction into
  ACC got through. Pinned by `tests/test_save_needs_path.py`, parametrized over save and export: spelled variants,
  relative paths, a junction with an existing and a missing tail, a directory symlink and an 8.3 short name. The
  last two skip on a machine without the symlink privilege or with 8.3 names off, as this one.
- The FastMCP instructions say to save only when the user asks, to the path the user gives.

**Rejected:**
- Keeping in-place save behind a flag: an agent would set it; the user can always give the document's own path.
- An allow-list of save folders: the user decides where their part goes; only ACC is ruled out by policy.
- Wrapping `execute_python` to block `Save`: see [0005](0005-execute-python-stays-unrestricted.md).
- Checking only the typed path (the first version): bypassed by Windows normalization and links (QA, above).
- Checking only the resolved path: a typed UNC path under ACC would first be resolved over the network, and
  `realpath` can fail on an unreachable share; the typed check refuses it at once.
- Comparing against the Desktop Connector's root (`C:\DC\ACCDocs`): the root can differ per machine; any `ACCDocs`
  segment is the rule of root 0031 and of `TempFolder`.

## Consequences

- A save always names its file; a live test never saves ([live test](../workflows/live-test.md)).
- Other changing tools (features, parameters) mark the document dirty, as any edit does; closing without saving
  discards it.
