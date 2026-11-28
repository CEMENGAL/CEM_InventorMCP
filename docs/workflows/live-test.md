---
title: "Live test — through the MCP stdio server against a running Inventor 2024"
type: workflow
updated: 2026-11-28
sources: [live_test.py, .mcp.json, tests/test_live_test_quit.py, "independent security review, pass 1 (Low: --quit)"]
related: [test.md, connect-an-agent.md, ../concepts/inventor-2024.md, ../decisions/0003-reads-never-modify-saves-need-a-path.md]
tags: [live, mcp, smoke-test]
---

# Live test

```powershell
.venv\Scripts\python.exe live_test.py                  # attaches; leaves Inventor running, the part unsaved
.venv\Scripts\python.exe live_test.py --quit           # then closes only this run's part, unsaved; Inventor stays
.venv\Scripts\python.exe live_test.py --start --quit   # launches Inventor if none runs, and quits it at the end
```

**Before:** Inventor is shared with other agents (CEM_InventorAPI's) and the user. Ask the coordinator for the slot.
`--start` launches Inventor from the registry (`Current Version` → `RegistryVersion` → `InstallLocation` +
`Bin\Inventor.exe`), never a drive search, and waits until COM answers `Ready`.

**What `--quit` may touch** (since the security review of 2026-11-15, Low; before it, `--quit` closed every document
of whatever Inventor was running and quit it, so run during the user's work it discarded their unsaved documents).
`InventorOwnership` in `live_test.py` records ownership through the script's own COM connection and the process
list, so it holds whatever connection the MCP server keeps:
- before the run it notes the running Inventor PIDs (`tasklist`) and the `InternalName` of every open document;
- with `--start`, and only if no Inventor process runs, it launches Inventor and keeps that PID: this run owns it.
  If one already runs, it launches nothing and logs "not started, not owned";
- right after `create_part` it records the active document's `InternalName` (a GUID; `DisplayName` repeats as
  `Pieza1`), unless that document was open before the run;
- `--quit` closes only the recorded documents, with `Close(True)` (SkipSave), around a `SilentOperation = True` that
  is restored to the user's value afterwards. It calls `Quit()` only when the run started Inventor, COM is attached
  to that same PID (`MainFrameHWND` → `GetWindowThreadProcessId`), and no other document is open. Otherwise it logs
  why Inventor was left running.

A document the user opens during the run is never closed. An Inventor that was running before the run is never
quit. `tests/test_live_test_quit.py` pins it with fake COM objects and fake processes.

`live_test.py` is an MCP client (`mcp.ClientSession` over `stdio_client`). It starts the server as `.mcp.json`'s
`cem-inventormcp-local` entry declares (the `.venv` Python with `-m src.server`), working folder `%TEMP%`, then:

1. `list_tools`: 36 tools;
2. `connect` (attach), `create_part(template="metric")`: a new unsaved part;
3. `create_sketch("XY")`, `draw_rectangle(100 × 60)`, `extrude(10)`: volume 60,000 mm³;
4. `hole(x=25, y=0, diameter=8, tapped=True)`: an M8×1.25 6H through hole, material removed;
5. `get_parameters`: the 10 mm extrusion is a parameter; `set_parameter(<it>, "12 mm")`; `inspect`: Z 0..12;
   `get_parameters`: 12 mm read back;
6. `status`: `full_path` empty, the part was never saved;
7. with `--quit`: closes this run's documents unsaved, and quits Inventor only if this run started it (above),
   through the script's own COM connection, not a tool.

It exits 1 on any failed check and logs every call and its output to
`%TEMP%\Cemengal\InventorMCP\live-test-yyyyMMdd.log`. Never save in a live test; record counts and timings, never a
user's file names.

## Recorded runs

**2026-11-15, Inventor Professional 2024.4 (Spanish), alone on the machine**, with the coordinator's go-ahead (no
Inventor was running, so no user document was open). Started by hand from the registry's `InstallLocation`
(`Bin\Inventor.exe`, pid 21824); COM answered `Ready` after 15 s with 0 documents and `TemplatesPath`
`C:\Users\Public\Documents\Autodesk\Inventor 2024\Templates\es-ES\`.

- **Smoke, 06:34, before Inventor started:** the server listed 36 tools; `connect` answered "Inventor is not
  running…" and no Inventor process appeared ([0002](../decisions/0002-attach-only-launch-on-opt-in.md)). It
  showed `live_test.py` checking `connect` too loosely and cascading after a failed step; fixed the same minute (a
  tool error now stops the run with its reason).
- **Run 1, 06:45:05, all checks passed:** `connect` 0.01 s ("Connected to running Inventor 2024.4");
  `create_part` 16.05 s (first template load; "Part created: Pieza1", from `Metric\Standard (mm).ipt`);
  `create_sketch` 0.35 s (Sketch1); `draw_rectangle` 0.97 s; `extrude` 0.66 s → `Extrusión1 | V 60000 mm³ | F6 E12`;
  `hole` 0.99 s → `Hole M8 tapped (pitch 1.25mm, 6H) through-all at (25.0,0.0): Agujero1 | V 59653 (-347 mm³) | F7 E14`
  (the tap-drill core, about Ø6.65 × 10 mm); `get_parameters` → `d0` "10 mm", `d1` "0 gr" (the extent's taper),
  `d9` "25,000 mm" (the hole's position dimension); `set_parameter(d0, "12 mm")` → value 1.2 cm; `inspect` →
  volume 71,584 mm³, bbox X −50..50, Y −30..30, Z 0..12, features `Extrusión1`, `Agujero1`, sketches `Boceto1`–`3`;
  `get_parameters` → `d0` "12 mm"; `status` → `full_path` "", type 12290.
- **Probe, 06:45, same part:** `set_parameter(d0, "12.5 mm")` and `"12,5 mm"` both set 1.25 cm; Inventor reads the
  expression back as "12,5 mm" either way. Restored to "12 mm".
- **Run 2, 06:45:58, with `--quit`, all checks passed** (warm: `create_part` 0.52 s, each other call ≤ 0.31 s); then
  `closed without saving: ['Pieza1', 'Pieza2']`, `Inventor quit`. Ten seconds later no Inventor process was left,
  and no `.ipt` had been written. Logs: `%TEMP%\Cemengal\InventorMCP\live-test-20261115.log` and `server-20261115.log`.
  (That run used the first `--quit`, which closed every document and quit whatever Inventor ran; it was safe only
  because the coordinator had confirmed no user document was open. Replaced the same day by the ownership rule
  above; the new `--start`/`--quit` has not been run live yet: the user will test it.)

What it showed for Inventor 2024: [Inventor 2024](../concepts/inventor-2024.md). No code change was needed.
