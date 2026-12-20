"""What every tool answers and what it asks of Inventor, scene by scene: captured from the server as it was before
CEMENGAL/CEM_Workspace#71 (fixtures/results.json) and compared with today's, byte for byte, by test_parity.py.

A scene is a list of calls on one new session and one new fake Inventor. <tmp> is the test's own folder, with Inventor's
template files in it. What depends on the computer, and not on the server, is written the same way everywhere: that
folder, the place of a line in a traceback and the version in pydantic's help links.
"""
import re
from pathlib import Path

from fake_inventor import modelling_app

TEMPLATES = ("Metric/Standard (mm).ipt", "Metric/Sheet Metal (mm).ipt", "en-US/Standard.ipt")

SCENES = {
    "reads": [
        ("status", {}), ("connect", {}), ("status", {}), ("inspect", {}), ("list_edges", {}), ("list_edges", {"min_length": 50, "max_count": 3}),
        ("list_edges", {"min_length": 900}), ("list_faces", {}), ("list_faces", {"min_area": 2000}), ("list_features", {}), ("get_parameters", {}),
        ("find_edge", {"x": 0, "y": -30, "z": 0, "use_x": True, "use_y": True, "use_z": True}), ("find_edge", {"x": 77, "use_x": True}),
        ("find_face", {"z": 10, "use_z": True}), ("find_face", {"z": 10, "use_z": True, "min_area": 99999}),
    ],
    "sketches": [
        ("connect", {}), ("create_sketch", {}), ("create_sketch", {"plane": "xz", "offset": 25}), ("create_sketch", {"plane": "YZ", "offset": -2.5}),
        ("create_sketch", {"face_index": 1}), ("create_sketch", {"face_index": 99}), ("create_sketch", {"plane": "AB"}),
        ("draw_rectangle", {}), ("draw_rectangle", {"x": 10, "y": -5, "width": 33.3, "height": 7, "sketch_index": 1}),
        ("draw_circle", {}), ("draw_circle", {"x": 1, "y": 2, "diameter": 80, "construction": True}),
        ("draw_line", {}), ("draw_line", {"x1": 1, "y1": 2, "x2": 3, "y2": 4, "construction": True}),
        ("draw_polygon", {}), ("draw_polygon", {"x": 5, "y": 5, "radius": 10, "sides": 3}),
        ("draw_closed_profile", {"points": "[[0,0],[50,0],[25,40]]"}), ("draw_closed_profile", {"points": "[[0,0],[50,0]]"}),
        ("draw_closed_profile", {"points": "not json"}),
    ],
    "features": [
        ("connect", {}), ("extrude", {}), ("extrude", {"distance": 12.5, "direction": "symmetric", "operation": "cut", "sketch_index": 1}),
        ("extrude", {"extent_type": "all", "direction": "negative", "operation": "new"}), ("revolve", {}),
        ("revolve", {"angle": 90, "axis": "X", "operation": "cut"}), ("revolve", {"axis": "Q"}), ("fillet", {}),
        ("fillet", {"radius": 1.5, "edge_indices": "1, 2,3"}), ("fillet", {"edge_indices": "a"}), ("chamfer", {}),
        ("chamfer", {"distance": 0.5, "edge_indices": "4,5"}), ("hole", {}), ("hole", {"x": 25, "diameter": 8, "tapped": True}),
        ("hole", {"y": -10, "depth": 6}), ("hole", {"x": 3, "y": 4, "diameter": 16, "tapped": True, "pitch": 1.5, "depth": 20}),
        ("hole", {"diameter": 7, "tapped": True}), ("list_features", {}), ("circular_pattern", {"feature_index": 2}),
        ("circular_pattern", {"feature_index": 1, "count": 3, "angle": 180, "axis": "x"}),
    ],
    "holes from edges": [
        ("connect", {}),
        ("hole_linear", {"face_axis": "z", "face_value": 10, "ref1_axis": "x", "ref1_value": -50, "dist1": 8, "ref2_axis": "y", "ref2_value": 30, "dist2": 9}),
        ("hole_linear", {"face_axis": "z", "face_value": 10, "ref1_axis": "x", "ref1_value": 50, "dist1": 8, "ref2_axis": "y", "ref2_value": -30, "dist2": 9,
                         "diameter": 5, "tapped": True, "depth": 8}),
        ("hole_linear", {"face_axis": "z", "face_value": 10, "ref1_axis": "x", "ref1_value": -50, "dist1": 8, "ref2_axis": "y", "ref2_value": 30, "dist2": 9,
                         "cbore_diameter": 10, "cbore_depth": 5.5}),
        ("hole_linear", {"face_axis": "z", "face_value": 77, "ref1_axis": "x", "ref1_value": -50, "dist1": 8, "ref2_axis": "y", "ref2_value": 30, "dist2": 9}),
    ],
    "parameters": [
        ("connect", {}), ("set_parameter", {"name": "D0", "expression": "12 mm"}), ("set_parameter", {"name": "nope", "expression": "1"}),
        ("add_parameter", {"name": "ancho", "expression": "100"}), ("add_parameter", {"name": "giro", "expression": "d0 * 2", "units": "deg"}), ("get_parameters", {}),
    ],
    "sheet metal": [
        ("connect", {}), ("set_sheet_metal_thickness", {}), ("set_sheet_metal_thickness", {"thickness": 1.5}), ("sheet_metal_face", {}),
        ("sheet_metal_face", {"sketch_index": 1}), ("flange", {"edge_indices": "1"}), ("flange", {"edge_indices": "1,2", "distance": 450, "angle": 45}),
        ("sheet_metal_cut", {}), ("inspect", {}),
    ],
    "feature tree": [
        ("connect", {}), ("suppress_feature", {"indices": "1,2"}), ("list_features", {}), ("suppress_feature", {"indices": "2", "suppressed": False}),
        ("delete_feature", {"indices": "1,2"}), ("delete_feature", {"indices": "9"}),
    ],
    "transactions": [
        ("connect", {}), ("transaction", {}), ("transaction", {"action": "begin", "name": "otra"}), ("transaction", {"action": "commit"}),
        ("transaction", {"action": "commit"}), ("transaction", {"action": "begin", "name": "soporte"}), ("transaction", {"action": "abort"}),
        ("transaction", {"action": "abort"}), ("transaction", {"action": "undo"}),
    ],
    "documents": [
        ("connect", {}), ("create_part", {}), ("create_part", {"name": "Soporte", "template": "sheet_metal"}), ("create_part", {"template": "english"}),
        ("create_part", {"template": "<tmp>/Metric/Standard (mm).ipt"}), ("create_part", {"template": "<tmp>/no.ipt"}),
        ("save_document", {"path": "<tmp>/pieza.ipt"}), ("save_document", {"path": " "}), ("save_document", {"path": "D:/ACCDocs/pieza.ipt"}),
        ("export_document", {"path": "<tmp>/pieza.step"}), ("export_document", {"path": "<tmp>/pieza.stl", "format": "stl"}),
        ("export_document", {"path": "<tmp>/pieza.dwg", "format": "DWG"}), ("export_document", {"path": ""}), ("export_document", {"path": "D:/ACCDocs/pieza.step"}),
    ],
    "code": [
        ("execute_python", {"code": "print(app.SoftwareVersion.DisplayVersion, doc.DisplayName, body.Faces.Count, comp.Features.Count, inv.is_connected())"}),
        ("execute_python", {"code": "ancho = 12"}), ("execute_python", {"code": "print(ancho, math.floor(2.7))"}),
        ("execute_python", {"code": "print('antes')\nraise ValueError('roto')"}), ("execute_python", {"code": "print('x' * 7000)"}),
        ("execute_python", {"code": "esto no es python"}), ("status", {}),
    ],
    "input": [
        ("extrude", {"distance": "abc"}), ("save_document", {}), ("draw_closed_profile", {"points": [[0, 0], [1, 1]]}), ("connect", {}),
        ("extrude", {"distance": "10", "nope": 1}), ("suppress_feature", {"indices": "1", "suppressed": "maybe"}), ("create_sketch", {"face_index": 1.5}),
    ],
    "not connected": [("status", {}), ("inspect", {}), ("extrude", {}), ("transaction", {}), ("save_document", {"path": "<tmp>/x.ipt"})],
    "no document": [("connect", {}), ("status", {}), ("inspect", {}), ("extrude", {}), ("get_parameters", {})],
}


def tools_used() -> set[str]:
    return {name for calls in SCENES.values() for name, _ in calls}


class Stage:
    """The fake Inventor of one scene and the folder its files are in."""

    def __init__(self, scene: str, folder: Path):
        self.folder = folder.resolve()
        for each in TEMPLATES:
            file = self.folder / each
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
        self.app, self.document, self.journal = modelling_app(self.folder)
        if scene == "no document":
            object.__setattr__(self.app, "ActiveDocument", None)

    def given(self, arguments: dict) -> dict:
        return {k: v.replace("<tmp>", self.folder.as_posix()) if isinstance(v, str) else v for k, v in arguments.items()}

    def plain(self, value):
        """As the fixture keeps it, the same on every computer."""
        if isinstance(value, (list, tuple)):
            return [self.plain(v) for v in value]
        if not isinstance(value, str):
            return value
        for form in (str(self.folder).replace("\\", "\\\\"), str(self.folder), self.folder.as_posix()):
            value = value.replace(form, "<tmp>")
        value = re.sub(r"errors\.pydantic\.dev/[\d.]+/", "errors.pydantic.dev/<version>/", value)
        return re.sub(r'File "[^"]*[\\/]src[\\/]server\.py", line \d+', 'File "<server.py>", line <n>', value)

    def asked(self) -> list:
        """What Inventor was asked since the last time."""
        done = [self.plain(entry) for entry in self.journal]
        self.journal.clear()
        return done


async def play(scene: str, folder: Path, start) -> list[dict]:
    """Runs a scene. `start(app)` gives the function that calls a tool: (name, arguments) -> (is_error, text)."""
    stage = Stage(scene, folder)
    call = start(stage.app)
    played = []
    for name, arguments in SCENES[scene]:
        is_error, text = await call(name, stage.given(arguments))
        played.append({"tool": name, "arguments": arguments, "error": is_error, "text": stage.plain(text), "inventor": stage.asked()})
    return played
