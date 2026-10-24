"""FRC-110: chart_api's module contract requires visible missing-artifact failures."""
import pytest
from _t037_support import sandbox, chart


@pytest.mark.xfail(strict=True, reason="FRC-110", raises=AssertionError)
def test_missing_trades_differs_from_zero_trades(chart):
    c, run = chart
    run.events_path.write_text("")
    missing = c.chart_payload("XAUUSD", run.run_id)
    run.trades_path.write_text("trade_id,opened_at\n")
    zero = c.chart_payload("XAUUSD", run.run_id)
    assert missing != zero, missing
