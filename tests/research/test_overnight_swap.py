"""EPIC-87: overnight swap measured from FundedNext and charged by the journal, with the Wednesday triple.

Rates (FundedNext MT5, XAUUSD, read 2026-11-06): swap_calculator for 1 lot gives -107.151 (buy) / -46.917 (sell)
USD per night, 3x for Wed->Thu and 1x over Fri->Mon; 1 lot = 100 oz, so -1.07151 / -0.46917 USD per oz per night.
Each test names the defect it catches. The journal is the real TradeJournal built from the active config.
"""
from dataclasses import replace
from datetime import datetime

import pytest

from config_layer.crt_engine_v2 import Direction
from features.market_calendar import get_calendar
from execution.primitives.costs import ComponentCostModel
from tests.test_cost_reconciliation import MODEL, SPECS, _close, _journal, _no_swap_model, _open, _trade

LONG_PER_NIGHT, SHORT_PER_NIGHT = 1.07151, 0.46917


def _run(opened, closed, direction=Direction.LONG, model=None):
    """Book a TP2 trade opened/closed at the given UTC stamps; return the closed record."""
    j = _journal(model=model)
    j.calendar = get_calendar("fx_metals")
    t = _trade(direction)
    _open(j, t, ts=opened)
    return _close(j, t, 2020.0 if direction == Direction.LONG else 1980.0, "TP2", ts=closed)


def _same_session(direction=Direction.LONG):
    return _run(datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 2, 16, 0), direction)


def _carry(rec, base, direction):
    """Price units per oz that the overnight hold cost on top of the same-session booking."""
    return (base.exit_price_fill - rec.exit_price_fill) if direction == Direction.LONG \
        else (rec.exit_price_fill - base.exit_price_fill)


def test_active_xauusd_block_carries_the_fundednext_swap():
    # Catches: the swap declared in the wrong unit (per lot instead of per oz), the wrong sign, or dropped.
    assert MODEL.swap_long_per_night == pytest.approx(-107.151 / SPECS["XAUUSD"]["contract_size"])
    assert MODEL.swap_short_per_night == pytest.approx(-46.917 / SPECS["XAUUSD"]["contract_size"])
    assert (MODEL.swap_triple_weekday, MODEL.swap_triple_multiplier) == (2, 3.0)
    assert [MODEL.swap_night_weight(d) for d in range(7)] == [1, 1, 3, 1, 1, 1, 1]


@pytest.mark.parametrize("direction,rate", [(Direction.LONG, LONG_PER_NIGHT), (Direction.SHORT, SHORT_PER_NIGHT)])
@pytest.mark.parametrize("opened,closed,nights,weighted", [
    (datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 3, 15, 0), 1, 1),     # Mon -> Tue
    (datetime(2026, 3, 3, 15, 0), datetime(2026, 3, 4, 15, 0), 1, 1),     # Tue -> Wed
    (datetime(2026, 3, 4, 15, 0), datetime(2026, 3, 5, 15, 0), 1, 3),     # Wed -> Thu: triple
    (datetime(2026, 3, 5, 15, 0), datetime(2026, 3, 6, 15, 0), 1, 1),     # Thu -> Fri
    (datetime(2026, 3, 6, 15, 0), datetime(2026, 3, 9, 14, 0), 1, 1),     # Fri -> Mon: the weekend is one night
    (datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 4, 15, 0), 2, 2),     # Mon -> Wed: Mon and Tue closes
    (datetime(2026, 3, 4, 15, 0), datetime(2026, 3, 9, 14, 0), 3, 5),     # Wed -> Mon: 3 + 1 + 1
])
def test_the_hold_is_charged_the_weighted_nights_at_the_direction_rate(opened, closed, nights, weighted, direction, rate):
    # Catches: a flat per-night charge (no Wednesday triple), the long rate used for a short, the weekend counted
    # as 3 nights, nights_held inflated by the multiplier, or the carry not reaching the fill.
    base, rec = _same_session(direction), _run(opened, closed, direction)
    assert rec.carry_status == "CHARGED"
    assert rec.nights_held == nights                       # the honest count, not the weighted one
    assert _carry(rec, base, direction) == pytest.approx(rate * weighted)


def test_a_same_session_trade_pays_no_carry_and_is_not_flagged():
    # Catches: carry charged (or UNMEASURED flagged) on a trade that never crossed a rollover.
    rec = _same_session()
    assert rec.nights_held == 0 and rec.carry_status == "NONE"


def test_a_block_without_swap_is_still_flagged_unmeasured():
    # Catches: a missing swap silently becoming free carry for instruments that declare none.
    rec = _run(datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 3, 15, 0), model=_no_swap_model())
    assert rec.carry_status == "UNMEASURED" and rec.nights_held == 1


def test_a_swap_credit_is_not_netted_off_the_cost():
    # Catches: a positive swap subsidising the trade (the carry-harvest payoff, F-034, must not leak in).
    credit = replace(MODEL, swap_long_per_night=+0.5)
    base = _run(datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 2, 16, 0), model=credit)
    rec = _run(datetime(2026, 3, 4, 15, 0), datetime(2026, 3, 5, 15, 0), model=credit)
    assert rec.carry_status == "CHARGED" and rec.exit_price_fill == pytest.approx(base.exit_price_fill)


def test_no_triple_rule_means_every_rollover_is_one_night():
    # Catches: the Wednesday weight applying when the block declares no triple day.
    flat = replace(MODEL, swap_triple_weekday=None, swap_triple_multiplier=1.0)
    base = _run(datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 2, 16, 0), model=flat)
    rec = _run(datetime(2026, 3, 4, 15, 0), datetime(2026, 3, 5, 15, 0), model=flat)
    assert base.exit_price_fill - rec.exit_price_fill == pytest.approx(LONG_PER_NIGHT)


def _block(**swap):
    block = {k: v for k, v in SPECS["XAUUSD"]["round_trip_cost"].items() if k not in ComponentCostModel.SWAP_BLOCK_KEYS}
    block.update(swap)
    return block


def test_the_swap_declaration_is_all_or_nothing():
    # Catches: a half-declared swap (one side, or a weekday without a multiplier) silently becoming zero or one-sided.
    none = ComponentCostModel.from_spec_block(_block(), instrument="XAUUSD")
    assert (none.swap_long_per_night, none.swap_short_per_night, none.swap_triple_weekday) == (None, None, None)
    with pytest.raises(KeyError, match="both swap_long_per_night and swap_short_per_night"):
        ComponentCostModel.from_spec_block(_block(swap_long_per_night=-1.0), instrument="XAUUSD")
    with pytest.raises(KeyError, match="together"):
        ComponentCostModel.from_spec_block(
            _block(swap_long_per_night=-1.0, swap_short_per_night=-0.5, swap_triple_weekday=2), instrument="XAUUSD")
    ok = ComponentCostModel.from_spec_block(_block(swap_long_per_night=-1.0, swap_short_per_night=-0.5), instrument="XAUUSD")
    assert (ok.swap_long_per_night, ok.swap_short_per_night, ok.swap_triple_weekday, ok.swap_triple_multiplier) == (-1.0, -0.5, None, 1.0)


@pytest.mark.parametrize("bad", [
    {"swap_long_per_night": True, "swap_short_per_night": -0.5},
    {"swap_long_per_night": "x", "swap_short_per_night": -0.5},
    {"swap_long_per_night": float("nan"), "swap_short_per_night": -0.5},
])
def test_a_non_numeric_swap_is_refused(bad):
    # Catches: a boolean, string or NaN swap being coerced into a number.
    with pytest.raises(ValueError, match="finite number"):
        ComponentCostModel.from_spec_block(_block(**bad), instrument="XAUUSD")


@pytest.mark.parametrize("weekday,multiplier", [(7, 3.0), (-1, 3.0), (True, 3.0), (2, 0.5), (2, float("inf"))])
def test_a_bad_triple_rule_is_refused(weekday, multiplier):
    # Catches: a weekday outside 0..6, a boolean weekday, or a multiplier below 1 / non-finite.
    with pytest.raises(ValueError):
        ComponentCostModel.from_spec_block(
            _block(swap_long_per_night=-1.0, swap_short_per_night=-0.5, swap_triple_weekday=weekday,
                   swap_triple_multiplier=multiplier), instrument="XAUUSD")
