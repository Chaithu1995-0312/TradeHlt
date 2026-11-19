"""Rule checks for userinvestigation/orb/orb.py (synthetic bars)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "userinvestigation" / "orb"))
import orb  # noqa: E402


def day_frame(utc_start, closes, highs=None, lows=None):
    """M15 bars from utc_start; open = previous close."""
    ts = pd.date_range(utc_start, periods=len(closes), freq="15min", tz="UTC")
    highs = highs or [c + 0.5 for c in closes]
    lows = lows or [c - 0.5 for c in closes]
    opens = [closes[0]] + closes[:-1]
    return pd.DataFrame({"timestamp": ts.tz_localize(None), "open": opens, "high": highs,
                         "low": lows, "close": closes, "volume": 1})


def test_winter_long_breakout_uses_london_0800_range():
    # January: London = UTC. Bars from 08:00 UTC: 4 OR bars, then breakout above.
    closes = [100, 101, 100, 101,  101, 103, 104]
    f = day_frame("2026-01-15 08:00", closes)
    s = orb.find_setups(f)
    assert len(s) == 1
    st = s[0]
    assert (st.or_high, st.or_low) == (101.5, 99.5)
    assert st.direction == "long" and st.entry_idx == 5 and st.entry == 103 and st.stop == 99.5


def test_summer_range_starts_0700_utc():
    # July: London = UTC+1, so London 08:00 = 07:00 UTC.
    closes = [100, 101, 100, 101,  99, 98]
    f = day_frame("2026-07-15 07:00", closes)
    st = orb.find_setups(f)[0]
    # close 99 < range low 99.5: the first window bar already breaks
    assert st.direction == "short" and st.entry_idx == 4 and st.entry == 99 and st.stop == 101.5


def test_first_break_only_and_missing_range_bar_skips_day():
    closes = [100, 101, 100, 101,  103, 95, 110]
    assert len(orb.find_setups(day_frame("2026-01-15 08:00", closes))) == 1
    f = day_frame("2026-01-15 08:00", closes).drop(index=2).reset_index(drop=True)
    assert orb.find_setups(f) == []


def test_walk_is_tp2_final():
    bars = [orb.Bar(high=h, low=l, close=c, open=o, index=i) for i, (o, h, l, c) in enumerate(
        [(100, 100, 100, 100), (100, 105.5, 99, 104), (104, 104, 94, 94.5)])]
    w = orb.walk(100.0, "long", 5.0, bars, 0)      # touches 1R then returns to the stop
    assert w["rr_gross"] == pytest.approx(-1.0)


def test_complete_range_without_breakout_has_no_setup():
    assert orb.find_setups(day_frame("2026-01-15 08:00", [100, 101, 100, 101, 100, 101])) == []


def test_kernel_bars_uses_positions_and_preserves_prices():
    frame = day_frame("2026-01-15 08:00", [100, 101]).set_axis([40, 50])
    bars = orb.kernel_bars(frame)
    assert [(b.index, b.open, b.high, b.low, b.close) for b in bars] == [
        (0, 100, 100.5, 99.5, 100), (1, 100, 101.5, 100.5, 101)]
    assert orb.kernel_bars(frame.iloc[:0]) == []


@pytest.fixture
def synthetic_account_and_cost():
    from core.position_sizing import NetTargetPolicy
    from execution.primitives.costs import ComponentCostModel

    # Unit-test inputs only: this declared usable cost block is not evidence of live broker costs.
    block = dict(half_spread=0.5, commission=0.25, entry_slippage=0.5, stop_slippage=2,
                 entry_slippage_basis="MEASURED", status="MEASURED", source="SYNTHETIC")
    spec = dict(contract_size=1, lot_step=1, lot_min=1, lot_max=10, round_trip_cost=block)
    account = orb.Account(100, 1000, 1, spec, {"XAUUSD": spec}, NetTargetPolicy(0.1, 0.3, 0.25))
    return account, ComponentCostModel.from_spec_block(block, instrument="XAUUSD")


def test_account_rejects_below_minimum_lot(synthetic_account_and_cost):
    from dataclasses import replace

    account, cost = synthetic_account_and_cost
    account = replace(account, stop_budget_inr=0.1)
    assert account.money(100, "long", 10, 2, "TP_HIT", cost) == {
        "admitted": False, "reject": "size_below_min_lot"}


def test_account_rejects_target_below_declared_minimum(synthetic_account_and_cost):
    from dataclasses import replace

    account, cost = synthetic_account_and_cost
    result = replace(account, capital_inr=10000).money(100, "long", 10, 2, "TP_HIT", cost)
    assert result == {"admitted": False, "reject": "net_target_below_min", "lots": 10}


def test_account_refuses_an_unpriced_target(synthetic_account_and_cost):
    from dataclasses import replace

    account, cost = synthetic_account_and_cost
    result = replace(account, instrument_specs={}).money(100, "long", 10, 2, "TP_HIT", cost)
    assert not result["admitted"] and result["reject"].startswith("net_target_unpriced:")


@pytest.mark.parametrize("side,gross,exit_kind,expected_cost,expected_pre,expected_net", [
    ("long", 2, "TP_HIT", 0.2, 180, 135),
    ("short", -1, "SL_HIT", 0.4, -140, -140),
])
def test_account_prices_cost_and_taxes_only_profits(synthetic_account_and_cost, side, gross,
                                                  exit_kind, expected_cost, expected_pre, expected_net):
    account, cost = synthetic_account_and_cost
    result = account.money(100, side, 10, gross, exit_kind, cost)
    assert result["admitted"] and result["lots"] == 10
    assert result["cost_r"] == pytest.approx(expected_cost)
    assert result["rr_net"] == pytest.approx(gross - expected_cost)
    assert result["inr_pre_tax"] == pytest.approx(expected_pre)
    assert result["inr_net"] == pytest.approx(expected_net)


def test_random_control_without_setups_or_seeds(synthetic_account_and_cost):
    _, cost = synthetic_account_and_cost
    assert orb.random_control([], pd.DataFrame(), [], cost, seeds=3) == [0, 0, 0]
    assert orb.random_control([], pd.DataFrame(), [], cost, seeds=0) == []


def test_random_control_real_walks_use_same_risk_and_exit_specific_cost(synthetic_account_and_cost):
    _, cost = synthetic_account_and_cost
    frame = day_frame("2026-01-15 09:00", [100, 80], highs=[100, 101], lows=[100, 79])
    bars = orb.kernel_bars(frame)
    setup = orb.Setup("2026-01-15", 0, "long", 100, 90, 110, 90, (0,))
    assert orb.random_control([setup], frame, bars, cost, seeds=3) == pytest.approx([1.8, -1.4, -1.4])
