---
title: "CEMENGAL/CEM_InventorMCP#1 — Arranque de CEM_InventorMCP: fork de inventor-mcp adaptado a Inventor 2024"
type: source
updated: 2026-11-15
sources: [https://github.com/CEMENGAL/CEM_InventorMCP/issues/1]
related: [../commits/2026-11.md, ../../concepts/upstream-and-fork.md]
tags: [issue, bootstrap]
---

# CEMENGAL/CEM_InventorMCP#1

Opened 2026-11-15 by CEM-NuriaCansado; no comments. The body (Spanish, quoted):

> Fork de NeonGlay/inventor-mcp (MIT): servidor MCP en Python que maneja Inventor por COM. Primera entrega: el esquema
> del repo (skill, agente, wiki, tests con COM falso), adaptado a Inventor 2024 (probado en origen con 2026), logs en
> %TEMP%\Cemengal\InventorMCP (decisión 0031 de la raíz), divergencia con upstream pequeña y documentada, y una prueba
> en vivo contra Inventor 2024.

The change, its decisions and the rejected alternatives are recorded in
[sources/commits/2026-11](../commits/2026-11.md); the live run in [live test](../../workflows/live-test.md).

**Outcome.** Pass 1 built the fork's schema, wiki and tests and ran it live on Inventor 2024.4; the QA and security
quick reviews found QA-1/SEC-1 (ACC on the typed path, Medium), QA-2 (unmarked hunks, Low) and SEC-2 (`--quit`, Low),
all fixed and rechecked; I-3 and I-4 (Info) stay open as [known gaps](../../concepts/known-gaps.md) 11 and 12. The user
tested and approved, and pass 2 committed it all on `main` and pushed it to `origin` (2026-11-15). The table of findings
is in [sources/commits/2026-11](../commits/2026-11.md).
