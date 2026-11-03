"""FR-115: inspect direct reverse-order feeder pushes without asserting an unowned policy.

INSUFFICIENT EVIDENCE for a defect: BarBuilder owns upstream time-order rejection;
LiveRailFeeder.push has no declared direct-call monotonicity precondition/check.
"""
from datetime import datetime, timedelta, timezone
from test_fr_103 import sandbox


def closed_bar(index=0):
    from config_layer.crt_engine_v2 import Candle
    from inout.live_rail.types import ClosedBar, ClockBasis, DataVenue
    start = datetime(2026, 10, 24, tzinfo=timezone.utc) + timedelta(minutes=15 * index)
    return ClosedBar(Candle(index=index, timestamp=start, open=100.0, high=101.0,
                     low=99.0, close=100.0, volume=1.0), {}, "XAUUSD",
                     ClockBasis.UTC, DataVenue.TICKDB, 1, start, start + timedelta(minutes=15))


def test_direct_push_preserves_input_order(tmp_path, monkeypatch):
    sandbox(tmp_path, monkeypatch)
    from runtime.live_rail_feeder import LiveRailFeeder
    feeder = LiveRailFeeder(symbol="XAUUSD", timeframe="M15")
    feeder.push(closed_bar(1))
    feeder.push(closed_bar(0))
    frame = feeder._bars_to_frame()
    assert frame.iloc[0]["timestamp"] > frame.iloc[1]["timestamp"]
