"""engine_exit on synthetic paths: engine stop anchor, structural kill, resting stop, gap fill, TP2."""
from datetime import datetime, timedelta, timezone

import pytest

from config_layer.crt_engine_v2 import Candle
from research.state_entry.engine_exit import stop_for, walk_engine_exit
from research.state_entry.extract import ENTER_RETEST, Bar, EntryUnit
from tests.helpers.crt_config import crt_config_for_test, crt_engine_for_test

ORIGIN = datetime(2026, 1, 5, tzinfo=timezone.utc)


def _engine(kill=True):
    engine = crt_engine_for_test(
        crt_config_for_test(displacement_origin_kill_enabled=kill,
                            displacement_origin_kill_precedence="after_resting_fills"),
        intrabar_exits=True, entry_semantics="approval_bar_close")
    engine.executor.tp1_partial = False
    return engine


def _candles(rows):
    return [Candle(timestamp=ORIGIN + timedelta(minutes=15 * i), open=o, high=h, low=lo, close=c,
                   volume=100, index=i) for i, (o, h, lo, c) in enumerate([(100, 101, 99, 100)] + rows)]


def _walk(rows, side="long", origin=None, engine=None):
    return walk_engine_exit(engine or _engine(), _candles(rows), 0, direction=side, entry=100.0,
                            sl=95.0 if side == "long" else 105.0, entry_atr=1.0,
                            displacement_origin=origin)


@pytest.mark.parametrize("side,anchor,expected", [
    ("long", "sweep_extreme", 89.8), ("long", "displacement", 93.8),
    ("short", "sweep_extreme", 110.2), ("short", "displacement", 106.2)])
def test_stop_follows_the_anchor(side, anchor, expected):
    sweep = (100, 110, 90, 100)
    disp = (100, 106, 94, 100)
    bars = [Bar(timestamp=ORIGIN, open=o, high=h, low=lo, close=c, index=i)
            for i, (o, h, lo, c) in enumerate([sweep, disp])]
    unit = EntryUnit(entry_kind=ENTER_RETEST, direction=side, entry_row=1, entry_price=100.0,
                     setup_sweep_row=0, sweep_row=0, displacement_row=1, engine_atr=1.0)
    assert stop_for(unit, bars, 1.0, 0.2, anchor) == pytest.approx(expected)


def test_resting_stop_fills_on_a_wick():
    out = _walk([(100, 101, 94, 100)])
    assert (out["exit_reason"], out["exit_price"], out["gapped"]) == ("STOPPED", 95.0, False)
    assert out["gross_r"] == pytest.approx(-1.0)


@pytest.mark.parametrize("side,bar,fill", [("long", (92, 93, 91, 92), 92.0),
                                           ("short", (108, 109, 107, 108), 108.0)])
def test_gap_through_the_stop_fills_at_the_open(side, bar, fill):
    out = _walk([bar], side=side)
    assert (out["exit_reason"], out["exit_price"], out["gapped"]) == ("STOPPED", fill, True)
    assert out["gross_r"] == pytest.approx(-1.6)


def test_structural_kill_closes_at_the_close():
    out = _walk([(100, 101, 98, 98.5)], origin=99.0)
    assert out["exit_reason"] == "STOPPED_STRUCTURAL"
    assert out["gross_r"] == pytest.approx(-0.3)


def test_no_displacement_means_no_kill_and_the_template_is_unchanged():
    engine = _engine()
    out = _walk([(100, 101, 98, 98.5), (100, 111, 99, 110)], engine=engine)
    assert (out["exit_reason"], out["exit_pos"]) == ("TP2", 2)
    assert out["gross_r"] == pytest.approx(2.0)
    assert engine.config.displacement_origin_kill_enabled is True


def test_open_trade_closes_at_the_last_close():
    out = _walk([(100, 102, 99, 101)])
    assert out["exit_reason"] == "BACKTEST_END"
    assert out["gross_r"] == pytest.approx(0.2)


def test_exit_beyond_the_first_chunk_is_reached():
    out = _walk([(100, 101, 99, 100)] * 600 + [(100, 111, 99, 110)])
    assert (out["exit_reason"], out["exit_pos"]) == ("TP2", 601)
