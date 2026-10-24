"""FRB-085: advisory candle_idx must not escape the projector result protocol."""
from types import SimpleNamespace

import pytest

from research.episodes.projectors.spine import project_trade


@pytest.mark.xfail(strict=True, reason="FRB-085")
def test_nan_advisory_index_does_not_raise_outside_projector():
    bars = [SimpleNamespace(index=i, timestamp=str(i), open=100.0,
                            high=101.0, low=99.0, close=100.0, volume=1.0)
            for i in range(2)]
    row = {"trade_id": "T1", "direction": "long", "entry_raw": "100",
           "sl": "98", "tp1": "104", "opened_at": "0", "candle_idx": "nan"}
    ep, reason = project_trade(row, bars, {"0": 0}, instrument="T",
                               max_forward=1, protocol_hash="synthetic")
    assert ep is not None or reason is not None, "projector must return an episode or skip"
