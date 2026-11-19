"""FRB-048: gap modelling promises to fail closed without a usable open."""
from datetime import datetime
from types import SimpleNamespace

import pytest

from execution.primitives.contracts import Signal
from execution.primitives.forward_walk import AdverseFill, forward_walk


@pytest.mark.xfail(strict=True, reason="FRB-048")
def test_forward_walk_rejects_nan_gap_open():
    sig = Signal("TEST", datetime(2026, 1, 1), 0, "long", 100, 1, 2, 1)
    future = [SimpleNamespace(index=1, high=100.5, low=98, close=99, open=float("nan"))]
    with pytest.raises(ValueError, match="open|finite"):
        forward_walk(sig, future, adverse_fill=AdverseFill(stop_slippage=0.1, model_gaps=True))
