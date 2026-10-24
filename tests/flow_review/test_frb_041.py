"""FRB-041: stored repository-relative clock keys must survive a cwd change."""
from pathlib import Path

import pytest

from data_ingestion import clock_registry


@pytest.mark.xfail(strict=True, reason="FRB-041")
def test_registry_keys_are_independent_of_cwd(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    registry = root / "configs/data_provenance/ohlcv_clock_registry.json"
    monkeypatch.chdir(root)
    expected_key = clock_registry.normalize_key("data/mt5/XAUUSD_M15.csv")
    expected_registry = set(clock_registry.load_registry(registry))
    assert expected_registry
    monkeypatch.chdir(tmp_path)
    actual = (clock_registry.normalize_key("data/mt5/XAUUSD_M15.csv"),
              set(clock_registry.load_registry(registry)))
    assert actual == (expected_key, expected_registry), "stored clock keys must not depend on cwd"
