"""FRC-332: bitnet package Quick Start documents public constructor and run_search/save_zones."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-332", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.zone_cosine_searcher import BitNetSearchEngine
    try:
        engine = BitNetSearchEngine([[1.], [2.]], [1., -1.], [1, 0])
    except TypeError as exc:
        raise AssertionError(f"Documented constructor unusable: {exc}") from exc
    assert callable(engine.run_search) and callable(engine.save_zones)

