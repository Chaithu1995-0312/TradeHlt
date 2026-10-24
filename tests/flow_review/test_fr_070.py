"""FR-070: supported weekly/monthly calendar clocks must close a window."""
from datetime import datetime, timezone

import pytest

from config_layer.crt_engine_v2 import Candle
from runtime.crt_bar_driver import HTFBuilder


@pytest.mark.parametrize("rule,end", [
    ("W1", datetime(2026, 1, 12, tzinfo=timezone.utc)),
    ("MN1", datetime(2026, 2, 1, tzinfo=timezone.utc)),
])
@pytest.mark.xfail(strict=True, reason="FR-070")
def test_calendar_clock_closes_supported_period(rule, end):
    builder = HTFBuilder(16, "XAUUSD", clock_basis="calendar", calendar_rule=rule)
    first = Candle(datetime(2026, 1, 5, tzinfo=timezone.utc), 100, 101, 99, 100)
    assert builder.push(first) is False
    assert builder.push(Candle(end, 100, 101, 99, 100)) is True
    assert builder.completed_window == [first]
    assert builder.current_htf_id.startswith("XAUUSD-HTFCAL-")
