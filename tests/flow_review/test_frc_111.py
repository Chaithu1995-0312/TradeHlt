"""FRC-111 probe: missing event data must carry an explicit unavailable status."""
from _t037_support import sandbox, chart


def test_missing_events_have_visible_unavailable_status(chart):
    c, run = chart
    run.trades_path.write_text("trade_id,opened_at\n")
    result = c.chart_payload("XAUUSD", run.run_id)
    assert result["event_pins"] == []
    assert result["crt_state"]["engine"]["source"].startswith("UNAVAILABLE:no events.jsonl"), result
