"""FM-340..FM-348: the words restate the locked 30-minute rule and the pass equation exactly."""
import random
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import research.asian_continuation as ac
from config_layer.crt_engine_v2 import Candle
from execution.primitives.costs import EXIT_ORDER_LIMIT, EXIT_ORDER_STOP, ComponentCostModel
from features.market_calendar import get_calendar
from features.registry import load_ontology
from research import equation_words as words

ROOT = Path(__file__).resolve().parents[2]
SPEC = ac.load_frozen_spec(ROOT)
CAL = get_calendar(SPEC["calendar"])
COST = ComponentCostModel.from_spec_block(SPEC["round_trip_cost"], instrument=SPEC["instrument"])


def bar(o, c, at=datetime(2024, 1, 10)):
    return Candle(timestamp=at, open=o, high=max(o, c) + 0.1, low=min(o, c) - 0.1, close=c, volume=1.0, index=0)


class Spoken(ac.AsianContinuation):
    """The locked rule, with S worked out again from the FM words at every candle it looks at."""

    def __init__(self):
        super().__init__(SPEC)
        self.seen = []

    def _signal(self, candle):
        events, day, s = super()._signal(candle), self._days.parent_candle, 0
        if day is not None and candle.index >= SPEC["entry"]["warmup_candles"]:
            s = words.prior_day_breakout_signal(words.same_direction_run(list(self._history)), candle.close,
                                                day.high, day.low, candle.timestamp.hour, SPEC["entry"])
        self.seen.append((s, {"long": 1, "short": -1}[events[0].direction] if events else 0))
        return events


def random_feed(seed, days=60):
    rng, price, wall = random.Random(seed), 2000.0, datetime(2024, 1, 8)
    drift = 0.0
    for i in range(days * 96):
        at = wall + timedelta(minutes=15 * i)
        if at.weekday() > 4 or at.hour == 0:
            continue
        if i % 24 == 0:
            drift = rng.choice([-0.6, 0.0, 0.6])
        close = price + drift + rng.gauss(0, 1.0)
        yield Candle(timestamp=CAL.to_utc(at), open=price, high=max(price, close) + rng.random(),
                     low=min(price, close) - rng.random(), close=close, volume=1.0, index=i)
        price = close


def test_words_give_the_same_signals_and_results_as_the_locked_rule():
    sides, trades, nights = set(), 0, 0
    for seed in range(4):
        rule = Spoken()
        for c in random_feed(seed):
            rule.on_candle(c)
        assert all(a == b for a, b in rule.seen)
        sides |= {b for _, b in rule.seen}
        for t in rule.trades:
            side = 1 if t.direction == "long" else -1
            held = words.swap_nights_held(CAL, COST, t.signal_at, t.exit_at)
            k = words.booked_trade_cost(COST, side, ac._EXIT_ORDERS[t.exit_kind], held)
            assert held == t.nights
            assert words.booked_net_r(side, t.entry, t.exit_price, t.stop, k) == pytest.approx(t.net_r, abs=1e-12)
            trades, nights = trades + 1, nights + held
    assert sides == {-1, 0, 1} and trades > 20 and nights > 0


def test_run_counts_back_to_the_last_change():
    up, down, same = bar(1, 2), bar(2, 1), bar(1, 1)
    assert words.same_direction_run([]) == 0
    assert words.same_direction_run([down, up, same, up]) == 3       # an unchanged close counts as up
    assert words.same_direction_run([up, down, down]) == -2


@pytest.mark.parametrize("run,close,hour,s", [(3, 11, 0, 1), (5, 11, 6, 1), (2, 11, 0, 0), (3, 10, 0, 0), (3, 11, 7, 0),
                                              (-3, 4, 0, -1), (-2, 4, 0, 0), (-3, 5, 0, 0), (-3, 11, 0, 0)])
def test_signal_needs_the_run_the_level_and_the_hour(run, close, hour, s):
    assert words.prior_day_breakout_signal(run, close, 10, 5, hour, SPEC["entry"]) == s


def test_wednesday_night_counts_three_and_the_weekend_one():
    at = lambda day: CAL.to_utc(datetime(2024, 1, day, 12))
    assert words.swap_nights_held(CAL, COST, at(9), at(9)) == 0
    assert words.swap_nights_held(CAL, COST, at(10), at(11)) == 3     # Wednesday to Thursday
    assert words.swap_nights_held(CAL, COST, at(12), at(15)) == 1     # Friday to Monday


def test_cost_and_result():
    assert words.booked_trade_cost(COST, 1, EXIT_ORDER_LIMIT, 0) == pytest.approx(0.26)
    assert words.booked_trade_cost(COST, 1, EXIT_ORDER_STOP, 3) == pytest.approx(0.35 + 3 * 1.07151)
    assert words.booked_net_r(-1, 100, 96, 102, 0.26) == pytest.approx(3.74 / 2)
    with pytest.raises(ValueError):
        words.booked_net_r(1, 100, 101, 100, 0)


def test_the_nine_words_are_registered_with_their_producers():
    rows = {v["id"]: v for v in load_ontology()["decision_chain_formulas"].values()}
    new = [rows[f"FM-{n}"] for n in range(340, 349)]
    assert [r["producer"]["qualname"] for r in new] == [
        "same_direction_run", "prior_day_breakout_signal", "swap_nights_held", "booked_trade_cost", "booked_net_r",
        "TradeProfile.mean_r", "phase", "phase", "phase"]
    assert all("not evidence" in r["notes"] for r in new)
