"""Research cost rules A and B (research.study.cost_rules, FM-335 / FM-336) on synthetic bars.

Owner 2026-11-28: rules A (close before the first swap rollover) and B (refuse an entry whose stop-exit
round trip is above 0.10R) live in a new inactive version and in the research walk only."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from config_layer.strict_config import ConfigKeyMissingError
from research.state_entry.extract import Bar, EntryUnit
from research.state_entry.walk import GEOM_FIXED_ATR, ARM_SL_FIRST, Geometry, walk_all
from research.study.cost_rules import (EXIT_CAUSE_ROLLOVER, CostRules, bars_before_rollover,
                                       capped_close_cost_r, entry_cost_r)
from research.study.stack_walk import calendar, cost_model

VERSION = "v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_cost_2026_11"
G = Geometry(sl_atr_buffer=0.0, tp1_mult=2.0, tp2_mult=2.0, fixed_sl_atr_mult=1.0, partial_fraction=0.0)
RULES = CostRules(max_entry_cost_r=0.10, max_rollovers_held=0, version="test")


def flat_bars(start: datetime, n: int, price: float = 2000.0) -> list[Bar]:
    """M15 bars that never move: every trade runs to its walk end."""
    return [Bar(start + timedelta(minutes=15 * i), price, price + 0.01, price - 0.01, price, i) for i in range(n)]


def unit(row: int, atr: float, price: float = 2000.0) -> EntryUnit:
    return EntryUnit(entry_kind="EVERY_BAR", direction="long", entry_row=row, entry_price=price, setup_sweep_row=row,
                     sweep_row=row, displacement_row=None, engine_atr=atr)


# 2026-01-06 is a Tuesday in New York winter time: the 17:00 New York rollover is 22:00 UTC.
START = datetime(2026, 1, 6, 20, 0, tzinfo=timezone.utc)


def test_section_keys_are_strict():
    with pytest.raises(ConfigKeyMissingError):
        CostRules.from_section({"max_entry_cost_r": 0.1}, version="x")
    with pytest.raises(ValueError):
        CostRules.from_section({"max_entry_cost_r": 0.0, "max_rollovers_held": 0}, version="x")
    with pytest.raises(ValueError):
        CostRules.from_section({"max_entry_cost_r": 0.1, "max_rollovers_held": True}, version="x")


def test_version_declares_the_rules_and_active_does_not():
    assert CostRules.for_version(VERSION) == CostRules(0.10, 0, VERSION)
    assert CostRules.for_version(None) is None


def test_fm335_entry_cost_is_the_stop_exit_round_trip():
    c = cost_model("XAUUSD")
    want = (c.entry_leg_price() + c.exit_leg_price("stop")) / 3.5
    assert entry_cost_r(c, 3.5) == pytest.approx(want)
    assert entry_cost_r(c, 3.5) > c.cost_r(2000.0, 3.5, exit_kind="TP_HIT")     # never below a target exit
    with pytest.raises(ValueError):
        entry_cost_r(c, 0.0)


def test_fm336_bars_before_rollover():
    bars = flat_bars(START, 40)
    cal = calendar("XAUUSD")
    assert bars_before_rollover(cal, bars, 0, 16, 0) == 7        # 20:15 .. 21:45 UTC, 22:00 is past the rollover
    assert bars_before_rollover(cal, bars, 0, 4, 0) == 4         # horizon shorter than the cap
    assert bars_before_rollover(cal, bars, 7, 16, 0) == 0        # entry at 21:45: the next bar already crosses
    assert bars_before_rollover(cal, bars, 0, 16, 1) == 16       # one rollover allowed: the whole horizon


def test_walk_without_rules_is_unchanged():
    bars = flat_bars(START, 40)
    c, cal = cost_model("XAUUSD"), calendar("XAUUSD")
    a, da = walk_all([unit(0, 5.0)], bars, G, c, horizons=(16,), arms=(ARM_SL_FIRST,), geometries=(GEOM_FIXED_ATR,),
                     calendar=cal)
    b, db = walk_all([unit(0, 5.0)], bars, G, c, horizons=(16,), arms=(ARM_SL_FIRST,), geometries=(GEOM_FIXED_ATR,),
                     calendar=cal, cost_rules=None)
    assert a == b and da == db
    assert a[0]["nights"] > 0 and "exit_cause" not in a[0]


def test_rule_a_closes_before_the_rollover_as_a_market_exit():
    bars = flat_bars(START, 40)
    c, cal = cost_model("XAUUSD"), calendar("XAUUSD")
    rows, drops = walk_all([unit(0, 5.0)], bars, G, c, horizons=(16,), arms=(ARM_SL_FIRST,),
                           geometries=(GEOM_FIXED_ATR,), calendar=cal, cost_rules=RULES)
    assert drops == {}
    r = rows[0]
    assert r["exit_cause"] == EXIT_CAUSE_ROLLOVER and r["duration"] == 7 and r["nights"] == 0.0
    assert r["cost_r"] == pytest.approx(capped_close_cost_r(c, 5.0))
    assert r["entry_cost_r"] == pytest.approx(entry_cost_r(c, 5.0))
    assert r["y_net"] == pytest.approx(r["y_gross"] - r["cost_r"])


def test_rule_a_refuses_an_entry_with_no_bar_before_the_rollover():
    bars = flat_bars(START, 40)
    rows, drops = walk_all([unit(7, 5.0)], bars, G, cost_model("XAUUSD"), horizons=(16,), arms=(ARM_SL_FIRST,),
                           geometries=(GEOM_FIXED_ATR,), calendar=calendar("XAUUSD"), cost_rules=RULES)
    assert rows == [] and drops == {"rollover_at_entry_h16": 1}


def test_rule_b_refuses_a_tight_stop():
    bars = flat_bars(START, 40)
    rows, drops = walk_all([unit(0, 2.0)], bars, G, cost_model("XAUUSD"), horizons=(16,), arms=(ARM_SL_FIRST,),
                           geometries=(GEOM_FIXED_ATR,), calendar=calendar("XAUUSD"), cost_rules=RULES)
    assert rows == [] and drops == {"entry_cost_above_max_fixed_atr": 1}       # 0.35 / 2.0 = 0.175R > 0.10R


def test_rules_need_the_calendar():
    with pytest.raises(ValueError):
        walk_all([unit(0, 5.0)], flat_bars(START, 40), G, cost_model("XAUUSD"), horizons=(16,),
                 arms=(ARM_SL_FIRST,), geometries=(GEOM_FIXED_ATR,), calendar=None, cost_rules=RULES)
