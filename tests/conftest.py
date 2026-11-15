import pytest

from fake_inventor import part_app
from src import server


@pytest.fixture
def inventor(monkeypatch):
    """(app, doc, journal): the server's connection points at a fake Inventor 2024 with one unsaved part."""
    app, doc, journal = part_app()
    monkeypatch.setattr(server.inv, "_app", app)
    return app, doc, journal
