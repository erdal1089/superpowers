import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))

import pytest


@pytest.fixture(autouse=True)
def _default_scene():
    """engine.layout() sets the projection for the station it lays out; start every test from the default."""
    import iso
    iso.reset()
    yield
    iso.reset()
