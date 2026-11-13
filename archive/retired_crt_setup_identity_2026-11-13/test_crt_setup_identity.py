"""Setup identity: captured at build time, derivable from its own fields, observation-only."""
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from config_layer.crt_setup_identity import SETUP_IDENTITY_SCHEMA, capture_setup_identity
from config_layer.state_identity import Direction

T0 = datetime(2026, 9, 1, 8, 0)


def _candle(i, o, h, l, c):
    return SimpleNamespace(timestamp=T0 + timedelta(minutes=15 * i), open=o, high=h, low=l, close=c, index=i)


def _identity(direction, *, anchor="sweep_extreme", atr=2.0, buffer=0.2):
    long_ = direction == Direction.LONG
    sweep_candle = _candle(10, 100, 101, 98.0, 100.5) if long_ else _candle(10, 100, 102.0, 99, 99.5)
    sweep = SimpleNamespace(price=99.0 if long_ else 101.5, candle=sweep_candle, candle_index=10)
    disp = _candle(11, 100.5, 104, 100.4, 103.5) if long_ else _candle(11, 99.5, 99.6, 96, 96.5)
    retest = _candle(14, 103, 103.6, 101.0, 102.5) if long_ else _candle(14, 97, 99.0, 96.4, 97.5)
    rng = SimpleNamespace(h_ref=105.0, l_ref=97.0)
    return capture_setup_identity(
        direction=direction, sweep_event=sweep, displacement_candle=disp, active_range=rng,
        retest_candle=retest, atr_abs=atr, sl_anchor=anchor, sl_atr_buffer=buffer)


def test_long_identity_carries_wick_displacement_close_and_retest_edge():
    ident = _identity(Direction.LONG)
    assert ident.schema == SETUP_IDENTITY_SCHEMA
    assert ident.direction == 1
    assert ident.sweep_wick == 98.0           # the wick, not the swept level 99.0
    assert ident.swept_level == 99.0
    assert ident.displacement_close == 103.5
    assert ident.retest_edge == 101.0         # retest low for a long
    assert ident.setup_id.startswith("LONG@2026-09-01T10:30:00#10")


def test_short_identity_uses_highs():
    ident = _identity(Direction.SHORT)
    assert ident.direction == -1
    assert ident.sweep_wick == 102.0
    assert ident.retest_edge == 99.0          # retest high for a short


@pytest.mark.parametrize("direction", [Direction.LONG, Direction.SHORT])
def test_reprice_matches_engine_equation(direction):
    ident = _identity(direction)
    d = ident.direction
    entry = 102.5 if d == 1 else 97.5
    out = ident.reprice(entry, tp1_multiple=1.0, tp2_multiple=2.0)
    sl = ident.sweep_wick - d * 0.2 * 2.0
    risk = abs(entry - sl)
    assert out["sl"] == pytest.approx(sl)
    assert out["risk"] == pytest.approx(risk)
    assert out["tp1"] == pytest.approx(entry + d * risk)
    assert out["tp2"] == pytest.approx(entry + d * 2 * risk)


def test_reprice_refuses_nonpositive_risk():
    ident = _identity(Direction.LONG)
    out = ident.reprice(97.0, 1.0, 2.0)        # entry below the stop
    assert out["tp1"] is None and out["tp2"] is None


def test_non_sweep_extreme_anchor_is_not_rederivable():
    ident = _identity(Direction.LONG, anchor="displacement")
    assert ident.reprice(102.5, 1.0, 2.0)["sl"] is None


def test_missing_founding_part_yields_none():
    assert capture_setup_identity(direction=Direction.NONE, sweep_event=None, displacement_candle=None,
                                  active_range=None, retest_candle=None, atr_abs=1.0,
                                  sl_anchor="sweep_extreme", sl_atr_buffer=0.2) is None
