"""A read tool never modifies the document (docs/decisions/0003): no property set, no Add/Update/Save/Delete."""
import json

import pytest

from src import server

READS = [
    ("status", lambda: server.status()),
    ("inspect", lambda: server.inspect()),
    ("list_edges", lambda: server.list_edges()),
    ("list_faces", lambda: server.list_faces()),
    ("list_features", lambda: server.list_features()),
    ("get_parameters", lambda: server.get_parameters()),
    ("find_edge", lambda: server.find_edge(x=0, y=-30, z=0, use_x=True, use_y=True, use_z=True)),
    ("find_face", lambda: server.find_face(z=10, use_z=True)),
]


@pytest.mark.parametrize("name, read", READS, ids=[r[0] for r in READS])
def test_a_read_changes_nothing(inventor, name, read):
    app, doc, journal = inventor
    assert read()
    assert journal == [], f"{name} changed the document: {journal}"


def test_the_reads_see_the_part(inventor):
    info = json.loads(server.inspect())
    assert info["volume_mm3"] == 60000
    assert info["bbox_mm"]["z"] == [0.0, 10.0]
    assert info["features"] == ["[1] Extrusion1", "[2] Hole1"]
    params = json.loads(server.get_parameters())
    assert [(p["name"], p["expression"]) for p in params] == [("d0", "10 mm"), ("d1", "8 mm")]
    assert server.find_face(z=10, use_z=True) == "Face 1"
    assert server.find_edge(x=0, y=-30, z=0, use_x=True, use_y=True, use_z=True) == "Edge 1"
