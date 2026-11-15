---
title: "Upstream and fork — what is theirs, what is ours"
type: concept
updated: 2026-11-15
sources: [README.md, LICENSE, "git log upstream/main", src/server.py, src/inventor_api.py, pyproject.toml]
related: [../decisions/0001-minimal-marked-divergence-from-upstream.md, ../sources/commits/2026-06.md, ../sources/commits/2026-11.md, inventor-2024.md]
tags: [fork, upstream]
---

# Upstream and fork

| | |
|---|---|
| Upstream | `https://github.com/NeonGlay/inventor-mcp`, remote `upstream` |
| Fork | `https://github.com/CEMENGAL/CEM_InventorMCP` (public, a GitHub fork), remote `origin` |
| Licence | MIT (`LICENSE`). Keep it and the attribution |
| Upstream state | four commits on 2026-06-10, one author ([sources](../sources/commits/2026-06.md)) |
| Local folder | `CEM_IA/CEM_InventorMCP` |

## The divergence

**Upstream files changed, each marked `# Cemengal`** (2026-11-15, [CEMENGAL/CEM_InventorMCP#1](../sources/issues/CEMENGAL-CEM_InventorMCP-1.md)):

| File | Change | Why |
|---|---|---|
| `pyproject.toml` | `mcp[cli]>=1.0.0` → `mcp>=1.2,<2`; `dev` extra with pytest; pytest settings | the pin CEM_AutocadMCP uses; FastMCP is in `mcp` since 1.2; `[cli]` unused ([0006](../decisions/0006-venv-on-the-miniforge-python.md)) |
| `src/inventor_api.py` `connect` | no `Dispatch` unless `INVENTOR_AUTOSTART=1` | [0002](../decisions/0002-attach-only-launch-on-opt-in.md) |
| `src/inventor_api.py` `save_document`, `export_document`, new `_target_path` | path required, no in-place `Save`; a path that is or resolves under `ACCDocs` (typed, absolute, through links and 8.3 names) refused; `SaveAs` gets the resolved path | [0003](../decisions/0003-reads-never-modify-saves-need-a-path.md) |
| `src/server.py` | `save_document(path)` required; `connect` and `execute_python` docstrings (each marked by a comment line after it); the FastMCP instructions no longer end the workflow with "save"; `configure_logging` called by `main` | [0003](../decisions/0003-reads-never-modify-saves-need-a-path.md), [0004](../decisions/0004-logs-in-a-self-cleaning-temp-folder.md), [0005](../decisions/0005-execute-python-stays-unrestricted.md) |
| `docs/inventor-api-notes.md` | YAML front matter and a comment on top; the notes unchanged | the wiki lint needs front matter on every `docs/` page |
| `.gitignore` | `.venv/`, `.pytest_cache/` appended | |

**Cemengal-only files (no marking):** `src/temp_files.py` (from CEM_AutocadMCP), `live_test.py`, `tests/`, the rest of
`docs/`, `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.agents/`, `.mcp.json`, `.gitattributes`.

**Kept as upstream:** the 36 tools and their behaviour, the `src` package name and `python -m src.server`, the
README, `llms-install.md`, `.mcp.json.example`, `skills/` (reference only, never installed into `~/.claude`), the
read tools (tests show they change nothing already), the Inventor 2026 enum values (no 2024 difference shown yet,
[Inventor 2024](inventor-2024.md)).

`git grep -n "Cemengal" -- src pyproject.toml docs/inventor-api-notes.md .gitignore` lists the code divergence.
Every changed hunk of an upstream file carries a `# Cemengal` marker in its added lines, docstring changes included
(the marker goes on a comment line right after the docstring, not in the text clients see).
`tests/test_divergence_marked.py` diffs `src` and `pyproject.toml` against `upstream/main` and fails on an unmarked
hunk; it skips where the `upstream` ref is absent. Added 2026-11-15 after the QA review (Low) found the
`execute_python` and `connect` docstring hunks unmarked.

## Syncing from upstream

```
git fetch upstream
git log --oneline main..upstream/main      # anything new?
git merge upstream/main                    # expect conflicts in inventor_api.py and server.py
```

Never push to `upstream`. A contribution back (Inventor 2024 findings, which upstream's README asks for) is the
user's call.
