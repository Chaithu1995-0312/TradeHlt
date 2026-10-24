"""FRB-084: use a real timestamp join so NaN cannot hide behind a missing bar."""
from types import SimpleNamespace

import pytest

from research.episodes.projectors.spine import project_trade


@pytest.mark.xfail(strict=True, reason="FRB-084")
@pytest.mark.parametrize("field", ["entry_raw", "sl"])
def test_project_trade_rejects_nan_geometry(field):
    bars = [SimpleNamespace(index=i, timestamp=str(i), open=100.0,
                            high=101.0, low=99.0, close=100.0, volume=1.0)
            for i in range(2)]
    row = {"trade_id": "T1", "direction": "long", "entry_raw": "100",
           "sl": "98", "tp1": "104", "opened_at": "0", field: "nan"}
    ep, reason = project_trade(row, bars, {"0": 0}, instrument="T",
                               max_forward=1, protocol_hash="synthetic")
    assert ep is None and reason == "bad_geometry", (
        "non-finite geometry was not rejected as bad_geometry", reason
    )
