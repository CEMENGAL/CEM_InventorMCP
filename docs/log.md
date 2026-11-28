---
title: "Wiki log"
type: log
updated: 2026-11-28
sources: []
related:
  - index.md
tags: [log]
---

# Wiki log

This log is append-only. Each entry uses the heading `## [YYYY-MM-DD] ingest|decision|lint|query | title`.

## [2026-11-15] ingest | Fork bootstrap: cem-inventormcp-dev skill, wiki, fake-COM pytest suite, Inventor 2024

The coordinator forked `NeonGlay/inventor-mcp` to `CEMENGAL/CEM_InventorMCP` for the Inventor specialist the user
asked for ([CEMENGAL/CEM_InventorMCP#1](sources/issues/CEMENGAL-CEM_InventorMCP-1.md)). Onboarded per the root's
add-a-sibling-repo steps 2–4, from CEM_AutocadMCP: schema files, the `cem-inventormcp-dev` agent and skill, this
wiki, a `.venv` on Python 3.14 ([0006](decisions/0006-venv-on-the-miniforge-python.md)) and a fake-COM pytest suite
(47 tests). Divergence, each marked `# Cemengal` ([0001](decisions/0001-minimal-marked-divergence-from-upstream.md)):
`mcp>=1.2,<2`; `connect` attaches and launches only with `INVENTOR_AUTOSTART=1`
([0002](decisions/0002-attach-only-launch-on-opt-in.md)); no save without an explicit path, nothing saved or exported
under ACC, reads proven not to modify ([0003](decisions/0003-reads-never-modify-saves-need-a-path.md)); the server log
in a self-cleaning `%TEMP%\Cemengal\InventorMCP` ([0004](decisions/0004-logs-in-a-self-cleaning-temp-folder.md));
`execute_python` kept unrestricted by the coordinator's decision ([0005](decisions/0005-execute-python-stays-unrestricted.md)).
Added `live_test.py`; live on Inventor 2024.4 (Spanish) through MCP, all checks passed twice, nothing saved, Inventor
closed, no 2024 code fix needed ([live test](workflows/live-test.md)). Recorded in [sources/commits/2026-11](sources/commits/2026-11.md), upstream in
[2026-06](sources/commits/2026-06.md); divergence in [upstream and fork](concepts/upstream-and-fork.md), 2024
differences in [Inventor 2024](concepts/inventor-2024.md), open items in [known gaps](concepts/known-gaps.md).

## [2026-11-15] ingest | QA review fixes: ACC refused on the resolved path; every upstream hunk marked

Two findings of the independent QA review (pass 1), fixed test-first. Save and export now refuse a path that
resolves under ACC: the typed form, the absolute Windows-normalized form and the `realpath` (junctions, symlinks,
8.3 names), with trailing dots and spaces ignored ([0003](decisions/0003-reads-never-modify-saves-need-a-path.md)).
The `execute_python` and `connect` docstring hunks got their `# Cemengal` marker, and `tests/test_divergence_marked.py`
checks every hunk against `upstream/main` ([upstream and fork](concepts/upstream-and-fork.md)). Suite: 69 passed,
5 skipped. Recorded in [sources/commits/2026-11](sources/commits/2026-11.md).

## [2026-11-15] ingest | Security review fix: live_test --quit closes only its own documents

`live_test.py --quit` closed every document of any running Inventor and quit it. Now it closes only the documents the
run created (by `InternalName`, unsaved), and quits Inventor only when the run started it with the new `--start`,
COM is still on that PID and nothing else is open ([live test](workflows/live-test.md)). Test-first,
`tests/test_live_test_quit.py`; not run live. The skill, the agent and the index rule 7 say the same. Recorded in
[sources/commits/2026-11](sources/commits/2026-11.md).

## [2026-11-15] ingest | Pass 2: reviews recorded, bootstrap committed and pushed (CEMENGAL/CEM_InventorMCP#1)

The user tested and approved («bien, ya lo he probado»). Recorded the independent reviews in
[sources/commits/2026-11](sources/commits/2026-11.md): QA quick, QA-1 and QA-2 fixed and rechecked; security quick,
SEC-1 closed by the same fix, SEC-2 fixed and rechecked; I-3 (check-then-write window on save) and I-4 (`--quit`'s
note window) open as [known gaps](concepts/known-gaps.md) 11 and 12. The [issue page](sources/issues/CEMENGAL-CEM_InventorMCP-1.md)
gained the outcome; the temp-folder pages now say their SEC-1 is CEM_AutocadMCP's, not this review's. One commit on
`main`, pushed to `origin`.

## [2026-11-28] ingest | MCP entry renamed cem-inventormcp-local, server named cem-inventormcp (CEMENGAL/CEM_Workspace#12)

Root [0050](../../../docs/decisions/0050-skills-and-wikis-live-on-the-platform.md) point 8: each Cemengal MCP entry is
named after its repo, with `-local` while it runs on this machine. `.mcp.json`'s `inventor-mcp` is
`cem-inventormcp-local` (tools `mcp__cem-inventormcp-local__<tool>`), `live_test.py` reads it, and the server's own name
is `cem-inventormcp` (was upstream's `"Autodesk Inventor"`, marked `# Cemengal`); `tests/test_tool_contract.py` pins
both. Upstream's names and documents stay. The missing `.venv` was rebuilt on python.org's 3.13.16. Updated
[connect an agent](workflows/connect-an-agent.md), [live test](workflows/live-test.md), [server](modules/server.md);
recorded in [CEMENGAL/CEM_Workspace#12](sources/issues/CEMENGAL-CEM_Workspace-12.md).
