"""Rule checks for crt_range.py (synthetic candles)."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "userinvestigation" / "btc_crt_range"))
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


@pytest.mark.parametrize("children", [[], [T0], [T0 + timedelta(hours=8)]])
def test_signal_requires_a_child_inside_the_second_bucket(children):
    assert cr.find_signals("H4", [c(0, 100, 110, 90, 105), c(1, 105, 108, 85, 95)], children) == []


def test_non_signal_pair_is_not_emitted():
    assert cr.find_signals("H4", [c(0, 100, 110, 90, 105), c(1, 105, 108, 95, 100)], [T0]) == []


def test_naive_utc_short_signal_uses_high_stop_and_last_child():
    from dataclasses import replace

    second = replace(c(1, 105, 115, 95, 108), timestamp=datetime(2023, 3, 1, 4))
    children = [T0 + timedelta(minutes=15 * k) for k in range(33)]
    signal, = cr.find_signals("H4", [c(0, 100, 110, 90, 105), second], children)
    assert (signal.c2_start, signal.entry_pos, signal.direction, signal.entry, signal.stop, signal.risk) == (
        T0 + timedelta(hours=4), 31, "short", 108.0, 115.0, 7.0)


def test_defensive_zero_risk_guard_if_classifier_returns_a_side(monkeypatch):
    # Isolated guard contract: the current real sweep classifier cannot emit this geometry.
    monkeypatch.setattr(cr, "signal_side", lambda first, second: "long")
    children = [T0 + timedelta(minutes=15 * k) for k in range(32)]
    assert cr.find_signals("H4", [c(0, 100, 110, 90, 105), c(1, 100, 105, 95, 95)], children) == []


def test_money_below_minimum_lot_is_rejected_without_rounding_up():
    assert cr.money(100, 10, 2, stop_budget_inr=0.000001, min_net_inr=0,
                    usd_inr=84, tax=0.312) == {"admitted": False, "reject": "size_below_min_lot"}


def test_realized_loss_keeps_cost_and_is_not_taxed():
    result = cr.money(100, 10, -1, stop_budget_inr=100, min_net_inr=0, usd_inr=1, tax=0.25)
    # Ten BTC, $10 stop plus 22bps of $100 = $102.20 loss. Losses incur no profit tax.
    assert result["admitted"] and result["lots"] == pytest.approx(10)
    assert result["inr_pre_tax"] == pytest.approx(-102.2)
    assert result["inr_net"] == pytest.approx(-102.2)


def test_random_side_control_empty_and_zero_seed_contracts():
    assert cr.random_side_control([], [], 1, seeds=3) == [0, 0, 0]
    assert cr.random_side_control([], [], 1, seeds=0) == []


def test_random_side_control_real_walks_have_known_seeded_cost_adjusted_returns():
    bars = [cr.Bar(high=100, low=100, close=100, open=100, index=0),
            cr.Bar(high=101, low=79, close=80, open=100, index=1)]
    signal = cr.Signal("H1", T0, 0, "long", 100, 90)
    # Seeds 0/1/2 select short/long/long: +2R or -1R, each less 0.022R cost.
    assert cr.random_side_control([signal], bars, 1, seeds=3) == pytest.approx([1.978, -1.022, -1.022])
