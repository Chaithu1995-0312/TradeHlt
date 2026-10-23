"""FRC-003: instrument labels must be safe single directory segments."""
from pathlib import Path

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-003", raises=AssertionError)
def test_instrument_cannot_escape_root(tmp_path):
    from src.control_plane.jobs import _extract_instrument

    root = tmp_path / "logs"
    try:
        instrument = _extract_instrument({"instrument": "../../outside"})
    except ValueError:
        return  # rejecting an unsafe label also satisfies containment
    assert (root / instrument).resolve().is_relative_to(root.resolve())
