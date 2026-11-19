"""FRB-073: dormant census must still agree with the kernel's pending-entry window."""
from datetime import datetime
from types import SimpleNamespace

import pytest

from execution.primitives.contracts import Signal
from execution.primitives.forward_walk import forward_walk_oco
from research.path.ambiguity_census import oco_census


@pytest.mark.xfail(strict=True, reason="FRB-073")
def test_census_matches_kernel_when_entry_ttl_exceeds_exit_horizon():
    sig = Signal("TEST", datetime(2026, 1, 1), 0, "oco", 100, 1, 2, 1,
                 {"box_high": 101.0, "box_low": 99.0})
    candles = [SimpleNamespace(index=i, high=100.2, low=99.8, close=100) for i in range(4)]
    candles[2] = SimpleNamespace(index=2, high=101.2, low=100.2, close=101)
    outcome = forward_walk_oco(sig, candles[1:], max_forward=1, entry_ttl=3)
    assert outcome is not None
    assert outcome.signal.meta["bars_to_fill"] == 2
    counts = oco_census([sig], candles, max_forward=1, entry_ttl=3)
    assert counts["n_filled"] == 1, "census truncates pending entry to max_forward instead of entry_ttl"
    assert counts["n_ttl_expired"] == 0
