"""Recommendations applied 2026-11-11 (target_state_equation.md): C1.4 two-sided sweep bar, C10.3 one
account taking both sides on the research route."""
from __future__ import annotations

from types import SimpleNamespace

from config_layer.crt_engine_v2 import Direction, RangeDetector
from tests.helpers.crt_config import crt_config_for_test
from tests.test_crt_constructor import _candle, _range


def _detect(o, h, l, c):
    return RangeDetector(crt_config_for_test()).detect_sweep(_candle(5, o, h, l, c), _range(), None, 5)


def test_c14_a_bar_that_sweeps_both_sides_gives_no_sweep():
    # range 90..110: high 111 > 110 and close 100 < 110; low 89 < 90 and close 100 > 90
    assert _detect(100, 111, 89, 100) is None


def test_c14_one_sided_sweeps_are_unchanged():
    high = _detect(108, 111, 105, 107)
    low = _detect(92, 95, 89, 93)
    assert high.direction == Direction.SHORT and high.price == 111
    assert low.direction == Direction.LONG and low.price == 89


def test_c103_both_sides_one_account_takes_each_signal_with_its_own_side(monkeypatch):
    """execute_frame with direction='BOTH' books a BUY as LONG and a SELL as SHORT in one journal."""
    import pandas as pd
    from features.feature_schema import CANONICAL_FEATURES
    from research import strategy_execution as se

    ts = pd.date_range("2026-07-06 08:00", periods=60, freq="15min")
    rows = []
    for i, t in enumerate(ts):
        px = 2000.0 + (i if i < 30 else 60 - i)          # up for 30 bars, then down
        rows.append({**{k: 0.0 for k in CANONICAL_FEATURES}, "timestamp": t, "open": px, "high": px + 0.5,
                     "low": px - 0.5, "close": px, "volume": 100.0, "_research_position": i})
    signals = {ts[2]: ("BUY", 2002.0, 1997.0, 2012.0), ts[32]: ("SELL", 2028.0, 2033.0, 2018.0)}

    class Two:
        def compute(self, features, candle):
            s = signals.get(pd.Timestamp(candle["timestamp"]))
            if s is None:
                return SimpleNamespace(signal=None, reason="NONE", entry=float("nan"), sl=float("nan"), tp=float("nan"))
            return SimpleNamespace(signal=s[0], reason=None, entry=s[1], sl=s[2], tp=s[3])

    journal = SimpleNamespace(open_trade=None, closed=[], rejections=[], account_limits={}, firm_rules=None)
    booked = []

    def opened(trade, candle, position, *a):
        journal.open_trade = SimpleNamespace(entry_price_raw=trade.entry_price, tp2_price=trade.tp2_price, sl_price=trade.sl_price)
        booked.append(trade.direction)

    def closed(trade, price, reason, candle, end, *a):
        journal.open_trade = None

    journal.on_trade_opened, journal.on_trade_closed = opened, closed
    monkeypatch.setattr(se, "account_gate", lambda j, **k: (None, {}))   # account limits are tested elsewhere
    try:
        se.execute_frame(rows, Two(), journal, instrument="XAUUSD", direction="BOTH", timeframe="M15",
                         start=ts[0], ttl=None, price_rows=rows)
    except (KeyError, ValueError, ZeroDivisionError, TypeError, AttributeError):
        pass   # the stub journal books no TradeRecord; only the side passed to each opening is checked here
    assert booked == [Direction.LONG, Direction.SHORT]
