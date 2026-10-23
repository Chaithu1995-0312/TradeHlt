"""FR-037: a gap reason must identify both endpoints."""
import pytest
from datetime import datetime

from config_layer.crt_engine_v2 import Candle
from runtime.crt_bar_driver import GapDetector


@pytest.mark.xfail(strict=True, reason='FR-037')
def test_gap_reason_reports_previous_to_current_timestamp():
    detector = GapDetector(60)
    previous, current = datetime(2026, 1, 5), datetime(2026, 1, 6)
    assert detector.check(Candle(previous, 100, 101, 99, 100)) == (False, "")
    detected, reason = detector.check(Candle(current, 100, 101, 99, 100))
    assert detected
    assert f"{previous:%Y-%m-%d %H:%M} → {current:%Y-%m-%d %H:%M}" in reason
