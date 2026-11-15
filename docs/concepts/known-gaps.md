---
title: "Known gaps — missing, unverified or risky"
type: concept
updated: 2026-11-15
sources: [src/server.py, src/inventor_api.py, tests/, ../workflows/live-test.md, "CEM_CybersecurityManager run 2026-11-15-inventor-bootstrap-quick"]
related: [inventor-2024.md, ../modules/server.md, ../workflows/test.md]
tags: [gaps, risk]
---

# Known gaps

1. **Most tools not run live on Inventor 2024.** The live test covers connect, create_part, sketch, rectangle,
   extrude, tapped hole, parameters, inspect, status. Fillet, chamfer, revolve, polygon, closed profile,
   `hole_linear`, `circular_pattern`, sheet metal, feature delete/suppress, export and `transaction` are not
   ([Inventor 2024](inventor-2024.md)).
2. **The fake COM covers reads and the Cemengal guards, not geometry.** Feature tools are not unit-tested: what
   they build is only checked live ([test](../workflows/test.md)).
3. **`execute_python` can do anything**, saving and closing included; only the skill's rule stops it
   ([0005](../decisions/0005-execute-python-stays-unrestricted.md)).
4. **`export_document`'s fallback** calls `doc.SaveAs(path, False)` when the translator add-in has no `SaveCopyAs`:
   that would rename the open document to the export path. Upstream code, not changed: every Inventor translator
   seen has `SaveCopyAs`. If one does not, change it to a copy, test first.
5. **`create_part`'s fallback** takes the first `.ipt` found under `TemplatesPath` when no `Standard (mm).ipt`
   exists, which on a localized install may be the wrong template.
6. **No time budget.** Upstream's tools have no bound on long loops (`list_edges` caps output, not COM calls); a
   large part may make a call slow. Not seen on simple parts.
7. **Feature tools without a document** fail with upstream's `RuntimeError` text; `connect` must be called first
   (upstream's explicit-connect design, kept).
8. **The README and `llms-install.md` say 34 tools and "starts Inventor if not running"**: the code has 36 tools,
   and since [0002](../decisions/0002-attach-only-launch-on-opt-in.md) it launches only on opt-in. Upstream files,
   left as they are; the wiki wins.
9. **Localized names and decimal commas** on the Spanish install (`Boceto1`, `Agujero1`, `"12,5 mm"`): `create_sketch`
   still reports `Sketch<n>` from its own count, and an agent matching names or expression text in English or with a
   decimal point will miss ([Inventor 2024](inventor-2024.md)). Not changed: upstream behaviour, harmless once known.
10. **Two copies of `TempFolder`** (here and CEM_AutocadMCP): a fix to one should be offered to the other
   ([0004](../decisions/0004-logs-in-a-self-cleaning-temp-folder.md)).
11. **Check-then-write window on save and export** (security review I-3, Info, open, not tested; CWE-367): a junction
   swapped into the resolved path between `_target_path`'s ACC check and Inventor's `SaveAs` would redirect the write.
   It needs write access to the user's target folder; no other writer seen. `subst` drives were not tried
   ([0003](../decisions/0003-reads-never-modify-saves-need-a-path.md)).
12. **`live_test.py --quit` may take a document opened in the same instant as its own** (security review I-4, Info,
   open; CWE-367): a document the user opens or creates in the shared Inventor, active between `create_part` returning
   and `note_created`, would be closed unsaved. The window is one COM round trip; checking that the noted document is
   the part `create_part` reported (its name, or an empty `FullFileName`) would narrow it
   ([live test](../workflows/live-test.md)).
