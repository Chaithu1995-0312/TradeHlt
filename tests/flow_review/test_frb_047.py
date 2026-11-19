"""FRB-047: a NaN risk must fail the entry function's risk guard."""
from datetime import datetime
from types import SimpleNamespace

import pytest

from execution.primitives.contracts import Signal
from execution.primitives.forward_walk import forward_walk


@pytest.mark.xfail(strict=True, reason="FRB-047")
def test_forward_walk_rejects_nan_atr():
    sig = Signal("TEST", datetime(2026, 1, 1), 0, "long", 100, 1, 2, float("nan"))
    future = [SimpleNamespace(index=1, high=101, low=99, close=100, open=100)]
    with pytest.raises(ValueError, match="risk|finite|atr|ATR"):
        forward_walk(sig, future)
