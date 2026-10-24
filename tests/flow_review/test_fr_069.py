"""FR-069 (duplicate FR-037): gap reasons must retain the previous timestamp."""
from datetime import datetime, timezone

import pytest

from config_layer.crt_engine_v2 import Candle
from runtime.crt_bar_driver import GapDetector


@pytest.mark.xfail(strict=True, reason="FR-069")
def test_gap_reason_preserves_both_endpoints():
    previous = datetime(2026, 1, 5, tzinfo=timezone.utc)
    current = datetime(2026, 1, 6, tzinfo=timezone.utc)
    detector = GapDetector(60)
    assert detector.check(Candle(previous, 100, 101, 99, 100)) == (False, "")
    detected, reason = detector.check(Candle(current, 100, 101, 99, 100))
    assert detected
    assert "1440min > 60min" in reason
    assert f"{previous:%Y-%m-%d %H:%M} → {current:%Y-%m-%d %H:%M}" in reason
