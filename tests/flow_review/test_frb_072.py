"""FRB-072: verify pooling on valid same-cell events, not impossible swing mixtures."""
from datetime import datetime
from types import SimpleNamespace

import pytest

from research.exit_grid import Entry
from research.path.ambiguity_census import cell_census, pool_census


def test_same_cell_pool_matches_event_mean():
    candles = [SimpleNamespace(index=0, high=100, low=100, close=100),
               SimpleNamespace(index=1, high=103, low=98, close=100),
               SimpleNamespace(index=2, high=103, low=98, close=100)]
    for bar in candles:
        bar.timestamp = datetime(2026, 1, 1)
    small = [Entry(0, 100, "long", 1)]
    large = [Entry(0, 100, "long", 1), Entry(1, 100, "short", 1)]
    a = cell_census(small, candles, 1.0, 2.0, max_forward=1)
    b = cell_census(large, candles, 1.0, 2.0, max_forward=1)
    assert (a["n_p1"], b["n_p1"]) == (1, 2)
    pooled = pool_census({"A": {"1.0x2.0": a}, "B": {"1.0x2.0": b}}, [1.0], [2.0])["1.0x2.0"]
    assert pooled["mean_r_swing"] == pytest.approx(3.0)
    assert pooled["max_bias_R"] == pytest.approx(3.0)
