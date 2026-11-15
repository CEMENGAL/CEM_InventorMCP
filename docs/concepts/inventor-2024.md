---
title: "Inventor 2024 on this machine — what differs from upstream's 2026 notes"
type: concept
updated: 2026-11-15
sources: ["reg query HKLM\\SOFTWARE\\Autodesk\\Inventor (2026-11-15)", src/inventor_api.py, live_test.py, ../workflows/live-test.md]
related: [../inventor-api-notes.md, ../workflows/live-test.md, known-gaps.md]
tags: [inventor-2024, com, enums]
---

# Inventor 2024 on this machine

| | |
|---|---|
| Product | Autodesk Inventor Professional 2024, `LastVersionRun` 28.3.0 |
| Registry | `HKLM\SOFTWARE\Autodesk\Inventor\RegistryVersion28.0` (`InstallLocation`, `ProductName`, `DefaultLanguage` = `ESP`) |
| COM | ProgID `Inventor.Application`, `CurVer` = `Inventor.Application.1`; found through `GetActiveObject`, never a drive search |
| UI language | Spanish |

**Rule:** a 2024 difference is fixed only where a test or the live run shows it, with a fake-COM test first, and
recorded here. Upstream's README invites exactly this report ("Testing on Inventor 2024/2025 (enum values may
differ)").

## What the live run showed

See the recorded runs of 2026-11-15 in [live test](../workflows/live-test.md) (Inventor 2024.4). **Nothing needed a
code change**; upstream's 2026 values hold on 2024 for everything exercised:

| Item | Upstream (2026) | Inventor 2024.4 here |
|---|---|---|
| `kPartDocumentObject` | 12290 | same (`status` type 12290; `active_part` accepts it) |
| Extent / operation enums | 20993 positive, 20994 negative, 20481 join | same (extrude join positive, hole negative) |
| Dimension orientation | 19201 horizontal | accepted (the hole's position dimension `d9` was created) |
| Metric template | `Metric\Standard (mm).ipt` under `TemplatesPath` | same file names under `Templates\es-ES\` (the folder is localized, the names are not) |
| Tapped hole `CreateTapInfo(True, "ISO Metric profile", "M8x1.25", "6H", True)` | works | works on the Spanish install: the thread-type string is not localized |
| Names Inventor gives | `Extrusion1`, `Hole1`, `Sketch1` | **localized**: `Extrusión1`, `Agujero1`, `Boceto1` — the tool's own message says "Sketch1"; match features by index or type, never by an English name |
| Parameter expressions | `"25 mm"` | **read back with the decimal comma**: `"25,000 mm"`, `"12,5 mm"`; both `"12.5 mm"` and `"12,5 mm"` are accepted on write. Compare `value` (cm), not the expression text |
| `create_part` | — | 16 s the first time in a session (template load), 0.5 s after |

Not exercised live yet: chamfer (`AddUsingDistance`), fillet, revolve, sheet metal (`Thickness` decimal comma),
`hole_linear`, `circular_pattern`, export ([known gaps](known-gaps.md)).
