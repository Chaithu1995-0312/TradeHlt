"""Rule checks for crt_range.py (synthetic candles)."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import crt_range as cr  # noqa: E402
from config_layer.crt_engine_v2 import Candle  # noqa: E402

T0 = datetime(2023, 3, 1, tzinfo=timezone.utc)


def c(i, o, h, l, cl, hours=4):
    return Candle(timestamp=T0 + timedelta(hours=hours * i), open=o, high=h, low=l, close=cl, index=i)


def test_low_sweep_closed_inside_is_long_with_wick_stop():
    c1, c2 = c(0, 100, 110, 90, 105), c(1, 105, 108, 85, 95)
    assert cr.signal_side(c1, c2) == "long"
    m15 = [T0 + timedelta(minutes=15 * k) for k in range(40)]
    s = cr.find_signals("H4", [c1, c2], m15)[0]
    assert s.entry == 95 and s.stop == 85 and s.direction == "long"
    assert m15[s.entry_pos] == T0 + timedelta(hours=7, minutes=45)    # C2's last M15 bar


def test_no_signal_when_close_outside_or_both_sides_swept():
    c1 = c(0, 100, 110, 90, 105)
    assert cr.signal_side(c1, c(1, 105, 108, 85, 88)) is None      # closed below L1
    assert cr.signal_side(c1, c(1, 105, 112, 85, 100)) is None     # outside bar, both swept
    assert cr.signal_side(c1, c(1, 105, 115, 95, 108)) == "short"


def test_sequential_skips_signal_while_busy():
    bars = [cr.Bar(high=101, low=99, close=100, open=100, index=i) for i in range(60)]
    s1 = cr.Signal("H1", T0, 0, "long", 100.0, 90.0)
    s2 = cr.Signal("H1", T0, 3, "long", 100.0, 90.0)
    taken = cr.sequential([s1, s2], bars, 24)        # s1 times out after 24 bars, s2 falls inside
    assert [s.entry_pos for s, _ in taken] == [0]


def test_money_rejects_when_tp2_net_below_minimum():
    # tiny r: 2R move barely covers the 0.22% cost -> below the 30,000 INR minimum
    m = cr.money(60000.0, 50.0, 2.0, stop_budget_inr=30000, min_net_inr=30000, usd_inr=84, tax=0.312)
    assert m["admitted"] is False and m["reject"] == "net_target_below_min"
    m = cr.money(60000.0, 600.0, 2.0, stop_budget_inr=30000, min_net_inr=30000, usd_inr=84, tax=0.312)
    assert m["admitted"] is True and m["rr_net"] == pytest.approx(2.0 - 0.0022 * 60000 / 600)
