---
title: "0005 — execute_python stays unrestricted, with a rule for agents"
type: decision
status: current
updated: 2026-11-15
sources: [src/server.py, "the coordinator's reply of 2026-11-15 (msg_2720830b62ed)", .claude/skills/cem-inventormcp-dev/SKILL.md]
related: [0003-reads-never-modify-saves-need-a-path.md, ../modules/server.md]
tags: [execute-python, safety]
---

# 0005 — `execute_python` stays unrestricted, with a rule for agents

## Context

Upstream's `execute_python(code)` runs arbitrary Python in the server process with the live `app`, `doc`, `comp`,
`body`, `tg` and `inv` bound, in a namespace that persists between calls. It is upstream's escape hatch for
everything the dedicated tools do not cover, and it can call `doc.Save()`, `doc.Close()` or `app.Quit()`, which
[0003](0003-reads-never-modify-saves-need-a-path.md) forbids the tools.

## Decision

The coordinator decided on 2026-11-15: keep it as upstream has it, documented as the one unrestricted escape hatch,
local stdio only, the same stance as CEM_AutocadAPI's `send_code_to_autocad`. The skill tells an agent never to save,
close or quit the user's documents or Inventor through it; a save goes through `save_document` with the user's path.
Its docstring says the same, so a client sees it in the tool description.

**Rejected:**
- Removing it: it is the main productivity feature of upstream, and the API notes depend on it for discovery.
- Filtering the code (blocking `Save`, `Close`, `Quit`): trivially bypassed (`getattr`, `exec`), so it would promise
  a safety it cannot give.

## Consequences

- The guarantee of 0003 holds for the dedicated tools only ([known gaps](../concepts/known-gaps.md) 3).
- The server must never listen on a network transport while this tool exists; it runs on stdio only.
