"""S-2: entry margin to the displacement open, in R0 units (pure quantity + the five recorded trades)."""
import pytest

from config_layer.crt_entry_margin import entry_margin_r

# (direction, entry, sl, displacement_open, expected margin) from the 2026-08-06..11-06 XAUUSD run
FIVE = [
    (-1, 4600.8, 4619.823, 4615.64, +0.78),
    (+1, 4394.93, 4378.4554285714285, 4392.98, +0.12),
    (+1, 4349.3, 4346.3574285714285, 4340.84, +2.88),
    (-1, 4188.58, 4202.528285714286, 4188.59, 0.00),
    (+1, 4023.05, 4013.664714285714, 4019.16, +0.41),
]


@pytest.mark.parametrize("d,e,sl,od,want", FIVE)
def test_recorded_trades_margins(d, e, sl, od, want):
    assert entry_margin_r(d, e, sl, od) == pytest.approx(want, abs=0.01)


def test_born_dead_long_is_negative():
    # Sep 1 LONG (bar 1536): entry 4431.15, SL 4426.522, displacement open 4443.02 -> about -2.6R
    assert entry_margin_r(+1, 4431.15, 4426.522, 4443.02) == pytest.approx(-2.565, abs=0.01)


def test_short_mirror():
    assert entry_margin_r(-1, 100.0, 104.0, 98.0) == pytest.approx(-0.5)      # entry above a SHORT's origin


@pytest.mark.parametrize("args", [(0, 1.0, 0.5, 1.0), (+1, 1.0, 1.0, 1.0), (+1, 1.0, 2.0, 1.0),
                                  (+1, float("nan"), 0.5, 1.0), (+1, 1.0, 0.5, float("inf"))])
def test_unavailable_inputs_return_none(args):
    assert entry_margin_r(*args) is None


# ── engine gating: optional flag (S-2), absent/None = off ─────────────────────────────────────────
from types import SimpleNamespace

from config_layer.crt_engine_v2 import Candle, Direction, ExecutionEngine
from datetime import datetime


def _engine(margin_min, kill_enabled=True):
    ex = object.__new__(ExecutionEngine)
    ex.sl_anchor = "sweep_extreme"
    ex.config = SimpleNamespace(sl_atr_buffer=0.2, displacement_origin_kill_enabled=kill_enabled)
    ex.log = __import__("logging").getLogger("test")
    ex.last_build_attempt = None
    ex.entry_origin_margin_min = margin_min
    return ex


def _state():
    ts = datetime(2026, 9, 1, 4, 0)
    sweep = SimpleNamespace(candle=Candle(ts, 99, 101, 98.0, 100), price=98.0, candle_index=1)
    return SimpleNamespace(
        active_range=SimpleNamespace(h_ref=110.0, l_ref=90.0), sweep_event=sweep, direction=Direction.LONG,
        atr_abs=2.0, retest_candle=Candle(ts, 100, 101, 99, 100.0),
        displacement_candle=Candle(ts, 101.0, 104, 100.5, 103), cached_features=None)


def test_refusal_only_when_flag_set_and_margin_below_minimum():
    # LONG: entry 100.0, SL 98 - 0.4 = 97.6 (R0 2.4), displacement open 101 -> margin -0.4167
    off = _engine(None)
    assert off.build_trade(_state()) is None
    assert off.last_build_attempt.reason == "missing_cached_features"      # no S-2 refusal: flag off
    on = _engine(0.0)
    assert on.build_trade(_state()) is None
    assert on.last_build_attempt.reason == "entry_beyond_displacement_origin"
    lenient = _engine(-0.5)                                                # margin -0.4167 >= -0.5: passes S-2
    assert lenient.build_trade(_state()) is None
    assert lenient.last_build_attempt.reason == "missing_cached_features"


def test_flag_is_inert_while_the_structural_exit_is_disabled():
    ex = _engine(0.0, kill_enabled=False)
    assert ex.build_trade(_state()) is None
    assert ex.last_build_attempt.reason == "missing_cached_features"
