---
title: "server — src/server.py and src/inventor_api.py, the 36 tools"
type: module
updated: 2026-11-28
sources: [src/server.py, src/inventor_api.py, tests/test_tool_contract.py, tests/test_reads_do_not_modify.py, tests/test_save_needs_path.py, tests/test_connect.py]
related: [../decisions/0002-attach-only-launch-on-opt-in.md, ../decisions/0003-reads-never-modify-saves-need-a-path.md, ../decisions/0005-execute-python-stays-unrestricted.md, temp-files.md]
tags: [module, tools, fastmcp]
---

# server: `src/server.py` and `src/inventor_api.py`

`src/server.py` is a FastMCP server (`mcp.server.fastmcp.FastMCP("cem-inventormcp")`, stdio; upstream named it `"Autodesk Inventor"`, renamed for root 0050 point 8). Each tool is a
`@mcp.tool()` function that converts its arguments and calls the module-level `inv = InventorConnection()`.
`InventorConnection` (`src/inventor_api.py`) holds the COM `Application` in `_app`; every tool argument is in
millimetres and the wrapper divides by 10 for COM (centimetres). Angles go to COM in radians.

**Adding a tool:** a method on `InventorConnection`, a `@mcp.tool()` function with a docstring (FastMCP builds the
schema from the signature and the docstring), and `tests/test_tool_contract.py`'s list. Mark the change
`# Cemengal` ([0001](../decisions/0001-minimal-marked-divergence-from-upstream.md)).

## Tools

| Group | Tools | Changes the document |
|---|---|---|
| Read | `status`, `inspect`, `list_edges`, `list_faces`, `list_features`, `get_parameters`, `find_edge`, `find_face` | never ([0003](../decisions/0003-reads-never-modify-saves-need-a-path.md); `tests/test_reads_do_not_modify.py`) |
| Connection | `connect` | attaches; launches only with `INVENTOR_AUTOSTART=1` ([0002](../decisions/0002-attach-only-launch-on-opt-in.md)) |
| Document | `create_part` (new unsaved part from a template), `save_document(path)`, `export_document(path, format)` | save/export only to the user's explicit path, never under ACC |
| Sketch | `create_sketch`, `draw_rectangle`, `draw_circle` (adds a diameter dimension), `draw_line`, `draw_polygon`, `draw_closed_profile` | yes |
| Feature | `extrude`, `revolve`, `fillet`, `chamfer`, `hole`, `hole_linear`, `circular_pattern`, `delete_feature`, `suppress_feature` | yes; returns `V <mm³> (<delta>) \| F<faces> E<edges>` |
| Sheet metal | `set_sheet_metal_thickness`, `sheet_metal_face`, `flange`, `sheet_metal_cut` | yes |
| Parameters | `set_parameter`, `add_parameter` | yes (`doc.Update()`) |
| Power | `execute_python`, `reload_api`, `transaction` | `execute_python`: anything ([0005](../decisions/0005-execute-python-stays-unrestricted.md)); `transaction` wraps an undo unit (`begin`/`commit`/`abort`) |

- `hole` puts its centre point in a new sketch on the XY plane and then a second sketch with dimensioned
  construction lines from the origin (the placement sketch must hold only points). Tapped holes use
  `CreateTapInfo(True, "ISO Metric profile", "M<d>x<pitch>", "6H", True)` with the coarse pitch table.
- `reload_api` re-imports `inventor_api.py` and keeps the COM connection; it clears `execute_python`'s namespace.

## Settings

| Variable | Effect |
|---|---|
| `INVENTOR_AUTOSTART=1` | `connect` may launch Inventor (`Dispatch`) when none is running ([0002](../decisions/0002-attach-only-launch-on-opt-in.md)) |

`main()` calls `configure_logging()` first: the root logger gets a `FileHandler` on
`%TEMP%\Cemengal\InventorMCP\server-yyyyMMdd.log` at INFO, and a failure there never stops the server
([0004](../decisions/0004-logs-in-a-self-cleaning-temp-folder.md)). Importing the module touches no COM
(`tests/test_connect.py`).
