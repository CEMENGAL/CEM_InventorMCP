---
title: "0001 — Diverge from upstream minimally, and mark every change"
type: decision
status: current
updated: 2026-11-15
sources: [../../CROSS_REPO.md, https://github.com/CEMENGAL/CEM_InventorMCP/issues/1, src/server.py, src/inventor_api.py, LICENSE]
related: [../concepts/upstream-and-fork.md, ../sources/commits/2026-11.md]
tags: [fork, upstream]
---

# 0001 — Diverge from upstream minimally, and mark every change

## Context

[CROSS_REPO §5](../../../../CROSS_REPO.md) treats forks as not Cemengal-original and asks CEM_AutocadMCP, the closest
sibling, to keep its divergence small and recorded. `NeonGlay/inventor-mcp` is young (four commits, 2026-06-10) and
holds Inventor knowledge that is hard to rediscover, so taking its later fixes is worth keeping possible. The
coordinator's brief for #1: "Keep the divergence from upstream small and recorded in the wiki."

## Decision

- Change upstream code only for a recorded Cemengal need or a bug that breaks a tool; an Inventor 2024 difference
  counts only once a test or the live run shows it ([Inventor 2024](../concepts/inventor-2024.md)).
- Mark each change in an upstream file with a `# Cemengal` comment saying what and why, linking the decision.
  `git grep -n "Cemengal" -- src pyproject.toml` lists it; [upstream and fork](../concepts/upstream-and-fork.md)
  lists it file by file. Every changed hunk is marked, a docstring change by a comment line right after the
  docstring; `tests/test_divergence_marked.py` checks it against `upstream/main` (added after the QA review).
- Keep the `src` package name, `python -m src.server`, the README, `llms-install.md`, `LICENSE` (MIT) and
  `skills/` as they are. Cemengal-only files need no marking.
- Do not restyle upstream code.

**Rejected:**
- Renaming the package (`src` → `inventor_mcp`): a cleaner import name, but every upstream file and any merge would
  conflict, for no behaviour gain.
- Rewriting onto CEM_AutocadMCP's low-level `Server`: FastMCP is upstream's, works, and keeps the tools readable.
- Installing upstream's `skills/` into `~/.claude` as its README suggests: the brief forbids it, and a user-level
  skill would trigger in every repo; Cemengal's `cem-inventormcp-dev` skill points at them as reference instead.

## Consequences

- New tools follow upstream's shape: an `InventorConnection` method plus a `@mcp.tool()` function ([server](../modules/server.md)).
- Upstream's README and `llms-install.md` keep their 2026-only claims; the wiki records the drift ([known gaps](../concepts/known-gaps.md) 8).
