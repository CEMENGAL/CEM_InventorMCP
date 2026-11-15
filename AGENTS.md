# CEM_InventorMCP: agent instructions

A fork of `NeonGlay/inventor-mcp`: a Python MCP server over stdio (`src/server.py`) that drives a running
Autodesk Inventor (2024 on this machine) through COM (`pywin32`), plus a live-test script.

1. **Read [docs/index.md](docs/index.md) ("Start here") first**, then the pages its "Before you
   change X" table names. The wiki holds the conventions, the decisions and why, and the known gaps.
2. Follow the canonical skill: [.claude/skills/cem-inventormcp-dev/SKILL.md](.claude/skills/cem-inventormcp-dev/SKILL.md)
   (hard rules, verify commands).
3. Cross-repo invariants: [../../CROSS_REPO.md](../../CROSS_REPO.md).
4. Search the wiki with the qmd CLI when the index is not enough:
   `qmd query -c cem_inventormcp "..."`, or `qmd query "..."` across all wikis. Read a hit with
   `qmd get qmd://cem_inventormcp/<path>.md`. The collection names are listed in
   [../../tools/wiki/README.md](../../tools/wiki/README.md).
5. **Commit-time ingest.** Every commit carries its own wiki update in `docs/`:
   - the source page `sources/issues/<org>-<repo>-<N>.md`, or `sources/commits/<YYYY-MM>.md`, with
     each decision, its reason, and the rejected alternatives
   - the affected pages, and new pages in `index.md`
   - a `log.md` entry
   - `python ../../tools/wiki/wiki_lint.py .` with 0 errors

   The commit message is one line, `FEAT|FIX|REFACTOR|DOCS - Description. <issue URL>`, with no body
   or trailers, on `main`, only after the user sends the issue link. The git `pre-commit` hook
   rejects code without its docs update.
