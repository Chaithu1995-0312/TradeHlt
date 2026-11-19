"""FRB-002: a final-bar OCO fill still has an observable closing mark."""
from types import SimpleNamespace
from datetime import datetime

import pytest

from execution.primitives.contracts import Signal
from execution.primitives.forward_walk import forward_walk_oco


@pytest.mark.xfail(strict=True, reason="FRB-002")
def test_last_bar_fill_marks_to_close():
    signal = Signal(timestamp=datetime(2024, 6, 5), instrument="XAUUSD", direction="oco",
                    entry_index=0, entry=99.0, atr=1.0, sl_atr_mult=1.0,
                    tp_atr_mult=3.0, meta={"box_high": 100.0, "box_low": 98.0})
    bars = [SimpleNamespace(index=1, high=100.8, low=99.5, close=100.5)]
    outcome = forward_walk_oco(signal, bars)
    assert outcome is not None
    assert outcome.signal.entry == 100.0
    assert outcome.outcome == "TIMEOUT"
    assert outcome.duration_candles == 1
    assert outcome.rr_achieved == pytest.approx(0.5), "last supplied close must mark the filled trade"
