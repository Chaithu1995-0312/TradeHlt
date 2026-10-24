"""FRB-086: projection and its join parity must agree on accepted directions."""
from types import SimpleNamespace

import pytest

from research.episodes.projectors.spine import entry_geometry_parity, project_trade


@pytest.mark.xfail(strict=True, reason="FRB-086")
def test_parity_accepts_direction_normalized_by_projector():
    bars = [SimpleNamespace(index=i, timestamp=str(i), open=100.0,
                            high=101.0, low=99.0, close=100.0, volume=1.0)
            for i in range(2)]
    row = {"trade_id": "T1", "direction": " LONG ", "entry_raw": "100",
           "sl": "98", "tp1": "104", "opened_at": "0"}
    ep, reason = project_trade(row, bars, {"0": 0}, instrument="T",
                               max_forward=1, protocol_hash="synthetic")
    assert reason is None and ep is not None
    parity = entry_geometry_parity([ep], [row], bars)
    assert parity["ok"], parity["mismatches"]
