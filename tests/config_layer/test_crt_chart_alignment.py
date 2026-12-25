"""CRT chart alignment (2026-12-25, user: "All three fixes").

1. H4 parent: a candle that takes both sides of C1 is no sweep (C1.4 at parent scale), and the
   resolver mirror follows the engine's both-sides rule.
2. backtest.reset_range_from_closed_parent (optional, absent = false): a reset rebuilds the M15
   sweep range from the last closed HTF candle instead of the last atr_period bars, which include
   the current bar and so can never be swept by it.
3. parent_crt.bias_start (optional, absent = "c3_close"): "c2_close" makes the parent bias live
   from the close of C2, through the C3 candle.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from config_layer.crt_engine_v2 import Candle, CRTState as M15State
from config_layer.parent_crt import BIAS_STARTS, ParentCRTTrack
from config_layer.state_identity import CRTState, Direction
from tests.test_crt_constructor import _engine

_T0 = datetime(2026, 7, 6, 1, 0)


def _c(i: int, o: float, h: float, l: float, c: float, minutes: int = 240) -> Candle:
    return Candle(timestamp=_T0 + timedelta(minutes=minutes * i), open=o, high=h, low=l, close=c, index=i)


def _track(*ohlc, bias_start: str = "c3_close") -> ParentCRTTrack:
    t = ParentCRTTrack(bias_start=bias_start)
    for i, (o, h, l, c) in enumerate(ohlc):
        t.on_parent_close(_c(i, o, h, l, c))
    return t


C1 = (100, 110, 90, 100)


# ── 1. both sides of C1 ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("c2", [
    (100, 111, 89, 100),   # took both, closed inside
    (100, 111, 85, 88),    # took both, closed below C1 (was labelled SHORT)
    (100, 115, 89, 112),   # took both, closed above C1 (was labelled LONG)
])
def test_parent_candle_taking_both_sides_is_no_sweep(c2):
    t = _track(C1, c2)
    assert t.state == CRTState.RANGE_C1
    assert t.sweep is None and t.bias == Direction.NONE
    assert (t.range.h_ref, t.range.l_ref) == (c2[1], c2[2])      # the range rolls to this candle


def test_one_sided_parent_sweeps_are_unchanged():
    assert _track(C1, (105, 112, 95, 108)).sweep.direction == Direction.SHORT
    assert _track(C1, (95, 105, 88, 92)).sweep.direction == Direction.LONG


def test_resolver_both_sides_gives_no_sweep():
    from features.crt_state_resolver import CRTStateResolver
    r = object.__new__(CRTStateResolver)
    r._memory = SimpleNamespace(range_ready=True, range_h_ref=110.0, range_l_ref=90.0)
    assert r._detect_htf_range_sweep({"high": 111.0, "low": 89.0, "close": 100.0}) == 0
    assert r._detect_htf_range_sweep({"high": 111.0, "low": 95.0, "close": 105.0}) == 1
    assert r._detect_htf_range_sweep({"high": 105.0, "low": 89.0, "close": 95.0}) == -1


# ── 3. when the parent bias starts ─────────────────────────────────────────────────────────

SWEEP_LOW = (95, 100, 89, 92)
C3_UP = (92, 99, 91, 98)


def test_default_bias_starts_only_after_c3():
    assert _track(C1, SWEEP_LOW).bias == Direction.NONE                       # during C3
    assert _track(C1, SWEEP_LOW, C3_UP).bias == Direction.LONG                # after C3


def test_c2_close_bias_covers_the_c3_candle():
    t = _track(C1, SWEEP_LOW, bias_start="c2_close")
    assert t.state == CRTState.MANIPULATION_C2 and t.bias == Direction.LONG
    t = _track(C1, SWEEP_LOW, C3_UP, bias_start="c2_close")
    assert t.state == CRTState.DISTRIBUTION_C3 and t.bias == Direction.LONG
    # C3 fails: back to C1, bias off
    assert _track(C1, SWEEP_LOW, (98, 99, 91, 92), bias_start="c2_close").bias == Direction.NONE
    # the candle after C3 restarts the range either way
    assert _track(C1, SWEEP_LOW, C3_UP, (98, 101, 97, 100), bias_start="c2_close").bias == Direction.NONE


def test_bias_start_rejects_unknown_values():
    assert BIAS_STARTS == ("c3_close", "c2_close")
    with pytest.raises(ValueError):
        ParentCRTTrack(bias_start="c1_close")


def test_feed_passes_bias_start_to_the_track():
    from config_layer.htf_state import HTFStateThresholds
    from runtime.parent_crt_feed import ParentCRTFeed
    th = HTFStateThresholds(1.2, 0.7, 1.0)
    assert ParentCRTFeed("H4", th, log_transitions=False).bias == Direction.NONE
    feed = ParentCRTFeed("H4", th, log_transitions=False, bias_start="c2_close")
    assert feed.track._bias_start == "c2_close"


# ── 2. reset range from the last closed HTF candle ─────────────────────────────────────────

def _m15(i: int, o: float, h: float, l: float, c: float) -> Candle:
    return _c(i, o, h, l, c, minutes=15)


def _seeded_engine(flag: bool):
    engine = _engine()
    # 16 bars of the previous H4: high 120 on its first bar, low 80 on its second
    window = [_m15(0, 100, 120, 99, 100), _m15(1, 100, 101, 80, 100)]
    window += [_m15(i, 100, 101, 99, 100) for i in range(2, 16)]
    engine.initialise_range(window, "HTF-1", "LONDON")
    engine._reset_range_from_parent = flag
    engine._closed_parent_window = list(window) if flag else []
    return engine, window


def test_flag_off_reset_range_is_the_last_atr_bars_including_this_one():
    engine, _ = _seeded_engine(False)
    assert engine._reset_range_from_parent is False
    bar = _m15(16, 100, 103, 97, 100)
    engine.process_candle(bar, "HTF-2", bar_features=None)
    rng = engine.state.active_range
    assert (rng.h_ref, rng.l_ref) == (103, 97)          # window lost the 120/80 and holds this bar


def test_flag_on_reset_range_is_the_closed_parent_candle():
    engine, window = _seeded_engine(True)
    bar = _m15(16, 100, 103, 97, 100)
    engine.process_candle(bar, "HTF-2", bar_features=None)
    rng = engine.state.active_range
    assert (rng.h_ref, rng.l_ref) == (120, 80)          # the previous H4's own high and low
    assert rng.child_count == len(window)


def test_flag_on_lets_the_reset_bar_sweep_the_parent_range():
    engine, _ = _seeded_engine(True)
    bar = _m15(16, 110, 121, 109, 115)                  # takes the H4 high, closes back below it
    engine.process_candle(bar, "HTF-2", bar_features=None)
    assert engine.state.current_state == M15State.SWEEP
    assert engine.state.direction == Direction.SHORT


def test_backtest_config_rejects_the_flag_on_a_count_clock(monkeypatch):
    from runtime.crt_bar_driver import CRTBarDriver
    bt_cfg = SimpleNamespace(reset_range_from_closed_parent=True, htf_clock_basis="count")
    monkeypatch.setattr(CRTBarDriver, "build_engine", staticmethod(lambda *a, **k: object()))
    import runtime.parent_crt_feed as pcf
    monkeypatch.setattr(pcf.ParentCRTFeed, "from_prod_config", classmethod(lambda cls, cal=None: None))
    with pytest.raises(ValueError, match="reset_range_from_closed_parent"):
        CRTBarDriver.build(bt_cfg, None, None)
