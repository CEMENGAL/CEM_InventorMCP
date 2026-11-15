"""The server's log goes to %TEMP%\\Cemengal\\InventorMCP\\server-yyyyMMdd.log, never beside the code (root 0031, docs/decisions/0004)."""
import logging

import pytest

from src import server
from src.temp_files import TempFolder


@pytest.fixture
def clean_root_logger():
    root = logging.getLogger()
    before = list(root.handlers)
    yield root
    for handler in root.handlers[:]:
        if handler not in before:
            root.removeHandler(handler)
            handler.close()


def test_the_log_file_is_in_the_temp_folder(tmp_path, clean_root_logger):
    path = server.configure_logging(TempFolder(base=tmp_path))
    assert path.parent == tmp_path / "Cemengal" / "InventorMCP"
    assert path.name.startswith("server-") and path.suffix == ".log"
    logging.getLogger("src.server").warning("tool failed")
    for handler in clean_root_logger.handlers:
        handler.flush()
    assert "tool failed" in path.read_text(encoding="utf-8")


def test_the_log_refuses_acc(tmp_path, clean_root_logger):
    with pytest.raises(ValueError, match="ACC"):
        server.configure_logging(TempFolder(base=tmp_path / "DC" / "ACCDocs" / "x"))
