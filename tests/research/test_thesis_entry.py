"""Thesis entry at the displacement close (TRS-04 displacement_close, A-11, 2026-11-10).

Two things are pinned: the engine's TP2 authority (`ExecutionEngine.target2_price`, extracted from
`build_trade`) against hand-computed values, and `ThesisReplay`, which turns engine events into the
signal `research.strategy_execution.execute_frame` reads. No backtest is run here.
"""
from __future__ import annotations

from datetime import datetime

import pytest

from config_layer.crt_engine_v2 import Direction, EngineState, Range
from research.state_entry.event_link import STOP_NONE, STOP_OK, EventSnapshot
from research.state_entry.thesis_entry import ThesisReplay
from tests.helpers.crt_config import crt_config_for_test, execution_engine_for_test

_T0 = datetime(2026, 1, 5, 9, 0)


def _state(direction, h=120.0, l=80.0):
    st = EngineState()
    st.active_range = Range(h_ref=h, l_ref=l, equilibrium=(h + l) / 2, formed_at=_T0,
                            htf_candle_id="H", session="LONDON")
    st.direction = direction
    return st


# ── target2_price ────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("direction,entry,sl", [(Direction.LONG, 93.0, 88.0), (Direction.SHORT, 106.0, 112.0)])
def test_fixed_r_target_is_entry_plus_the_configured_multiple_of_risk(direction, entry, sl):
    cfg = crt_config_for_test()
    ex = execution_engine_for_test(cfg, target_policy="fixed_r")
    sign = 1.0 if direction == Direction.LONG else -1.0
    tp2, reason = ex.target2_price(_state(direction), entry, sl)
    assert reason is None
    assert tp2 == entry + sign * cfg.tp2_atr_multiplier * abs(entry - sl)


@pytest.mark.parametrize("direction,entry,sl,expected", [
    (Direction.LONG, 93.0, 88.0, 120.0),     # far edge = range high, 27 away, risk 5
    (Direction.SHORT, 106.0, 112.0, 80.0),   # far edge = range low, 26 away, risk 6
])
def test_structural_target_is_the_opposite_range_edge(direction, entry, sl, expected):
    ex = execution_engine_for_test(crt_config_for_test(), target_policy="structural_tp2")
    assert ex.target2_price(_state(direction), entry, sl) == (expected, None)


@pytest.mark.parametrize("direction,entry,sl,reason", [
    (Direction.LONG, 121.0, 118.0, "structural_tp2_inverted"),    # entry already above the range high
    (Direction.SHORT, 79.0, 82.0, "structural_tp2_inverted"),
    (Direction.LONG, 117.0, 112.0, "structural_tp2_too_close"),   # 3 to the edge, risk 5
    (Direction.SHORT, 83.0, 88.0, "structural_tp2_too_close"),
])
def test_structural_target_is_refused_when_passed_or_closer_than_one_r(direction, entry, sl, reason):
    ex = execution_engine_for_test(crt_config_for_test(), target_policy="structural_tp2")
    assert ex.target2_price(_state(direction), entry, sl) == (None, reason)


def test_structural_target_without_a_range_is_refused_not_guessed():
    ex = execution_engine_for_test(crt_config_for_test(), target_policy="structural_tp2")
    st = _state(Direction.LONG)
    st.active_range = None
    assert ex.target2_price(st, 93.0, 88.0) == (None, "missing_range_or_direction")


# ── ThesisReplay ─────────────────────────────────────────────────────────────────────────────────

def _event(ts="2026-01-05 09:00:00+00:00", state="DISPLACEMENT", direction="long", close=100.0, stop=95.0,
           tp2=110.0, stop_status=STOP_OK, tp2_status=None):
    return EventSnapshot(timestamp=ts, candle_index=0, state=state, end_state=state, direction=direction,
                         close=close, stop=stop, atr_abs=2.0, tp2_multiple=2.0, stop_status=stop_status,
                         tp2=tp2, tp2_status=tp2_status)


def _bar(ts="2026-01-05 09:00:00", close=100.0):
    return {"timestamp": datetime.fromisoformat(ts), "close": close}


def test_displacement_event_becomes_a_signal_with_the_engine_levels():
    out = ThesisReplay([_event(), _event(ts="2026-01-05 09:15:00+00:00", direction="short", close=101.0,
                                     stop=104.0, tp2=95.0)])
    long_sig = out.compute({}, _bar())
    assert (long_sig.signal, long_sig.entry, long_sig.sl, long_sig.tp) == ("BUY", 100.0, 95.0, 110.0)
    short_sig = out.compute({}, _bar("2026-01-05 09:15:00", 101.0))
    assert (short_sig.signal, short_sig.entry, short_sig.sl, short_sig.tp) == ("SELL", 101.0, 104.0, 95.0)


def test_only_the_entry_state_is_replayed_and_other_bars_give_no_trade():
    out = ThesisReplay([_event(state="SWEEP"), _event(ts="2026-01-05 09:15:00+00:00", state="EXPANSION")])
    assert out.by_bar == {}
    sig = out.compute({}, _bar())
    assert (sig.signal, sig.reason) == (None, "NO_THESIS_EVENT")


def test_missing_engine_stop_or_target_is_a_named_no_trade():
    no_stop = ThesisReplay([_event(stop=None, tp2=None, stop_status=STOP_NONE)]).compute({}, _bar())
    assert (no_stop.signal, no_stop.reason) == (None, f"ENGINE_STOP:{STOP_NONE}")
    no_target = ThesisReplay([_event(tp2=None, tp2_status="structural_tp2_too_close")]).compute({}, _bar())
    assert (no_target.signal, no_target.reason) == (None, "ENGINE_TARGET:structural_tp2_too_close")


def test_an_event_that_does_not_match_its_bar_close_fails_closed():
    with pytest.raises(ValueError, match="thesis event"):
        ThesisReplay([_event(close=100.0)]).compute({}, _bar(close=100.5))


def test_two_events_on_one_bar_keep_the_first_and_are_counted():
    out = ThesisReplay([_event(tp2=110.0), _event(tp2=111.0)])
    assert out.duplicates == 1 and out.compute({}, _bar()).tp == 110.0
