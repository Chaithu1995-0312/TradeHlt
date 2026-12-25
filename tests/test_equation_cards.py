"""One test per equation card (docs/architecture/execution_state_equation.md section 12; target W.1, EQC-05).

Each test feeds edge-case bars to the REAL function the card cites and checks the card's equation at its
boundary: the value just inside passes and the value just outside fails, with the thresholds taken from
the test config (``tests/helpers/crt_config.py``), never re-typed. If a card's equation and its code ever
disagree, the test of that card fails.
"""
from __future__ import annotations

import math

import pytest

from config_layer import crt_transition_ops as ops
from config_layer.crt_engine_v2 import Candle, Direction, EngineState, RangeDetector, SweepEvent
from config_layer.expansion_geometry import evaluate_displacement_to_expansion
from config_layer.retest_geometry import evaluate_retest_geometry
from tests.helpers.crt_config import crt_config_for_test, crt_engine_for_test, execution_engine_for_test
from tests.test_crt_constructor import _candle, _range

CFG = crt_config_for_test()
A = 10.0          # ATR in price units for every card below
EPS = 1e-6


# Card 1 — SWEEP: H > h ∧ C < h ⇒ SHORT, s = H; L < l ∧ C > l ⇒ LONG, s = L; both ⇒ no sweep (C1.4)
def test_card1_sweep():
    det, rng = RangeDetector(CFG), _range()                       # h = 110, l = 90
    sweep = lambda o, h, l, c: det.detect_sweep(_candle(5, o, h, l, c), rng, None, 5)
    s = sweep(108, 110 + EPS, 105, 110 - EPS)
    assert s.direction == Direction.SHORT and s.price == 110 + EPS
    assert sweep(108, 110, 105, 109) is None                      # touching h is not beyond it
    assert sweep(108, 111, 105, 110) is None                      # closing at h is not back inside
    assert sweep(92, 95, 90 - EPS, 90 + EPS).direction == Direction.LONG
    assert sweep(100, 111, 89, 100) is None                       # both sides: no direction


# Card 2 — DISPLACEMENT rows 2–7
def test_card2_displacement():
    base = dict(direction=1, open_=100.0, close=100.0 + CFG.atr_min_displacement * A, body_ratio=CFG.body_ratio_min,
                candle_range=CFG.atr_min_displacement * A, sweep_price=95.0, current_index=10,
                sweep_index=10 - CFG.max_sweep_age_candles, atr_abs=A,
                atr_min_displacement=CFG.atr_min_displacement, max_sweep_age_candles=CFG.max_sweep_age_candles,
                body_ratio_min=CFG.body_ratio_min, atr_multiplier_min=CFG.atr_multiplier_min)
    run = lambda **o: ops.evaluate_sweep_to_displacement(**{**base, **o})
    assert run().passed                                           # every row exactly at its limit passes
    assert run(close=base["close"] - EPS).failure_reason == ops.FAIL_MOVE_BELOW_ATR_MIN      # row 4: |C−O| ≥ k·A
    assert run(sweep_index=base["sweep_index"] - 1).failure_reason == ops.FAIL_SWEEP_EXPIRED  # row 5: t − t_s ≤ max
    assert run(body_ratio=CFG.body_ratio_min - EPS).failure_reason == ops.FAIL_BODY_RATIO_BELOW_MIN   # row 6
    assert run(close=99.0).failure_reason == ops.FAIL_LONG_NOT_BULLISH                     # row 2: d·(C − O) > 0
    assert run(open_=90.0, close=95.0).failure_reason == ops.FAIL_LONG_NOT_ABOVE_SWEEP    # row 3: d·(C − s) > 0


# Card 3 — EXPANSION: d·(C − O) > 0 ∧ d·(C − D_C) ≥ k·A
def test_card3_expansion():
    k = CFG.expansion_atr_min_distance
    run = lambda o, c: evaluate_displacement_to_expansion(direction=1, open_=o, close=c, disp_close=200.0, atr_abs=A,
                                                          expansion_atr_min_distance=k)
    assert run(200.0, 200.0 + k * A).failure_reason is None
    assert run(200.0, 200.0 + k * A - EPS).failure_reason is not None
    assert run(205.0, 201.0).failure_reason is not None           # bearish bar


# Card 4 — RETEST: k_min·A ≤ depth ≤ max(f·(h − l), k·A), displacement range / A ≤ cap
def test_card4_retest():
    h, l = 110.0, 90.0
    ceiling = max(CFG.retest_depth_max * (h - l), CFG.retest_atr_depth_fraction * A)
    floor = CFG.retest_min_depth_atr_fraction * A
    run = lambda close, disp_range=1.0: evaluate_retest_geometry(
        is_long=True, close=close, h_ref=h, l_ref=l, atr=A, displacement_range=disp_range, displacement_atr=A,
        retest_depth_max=CFG.retest_depth_max, retest_atr_depth_fraction=CFG.retest_atr_depth_fraction,
        retest_min_depth_atr_fraction=CFG.retest_min_depth_atr_fraction,
        max_displacement_strength=CFG.max_displacement_strength)
    assert run(l + floor).failure_reason is None and run(l + ceiling).failure_reason is None
    assert run(l + floor - EPS).failure_reason is not None
    assert run(l + ceiling + EPS).failure_reason is not None
    assert run(l + floor, disp_range=CFG.max_displacement_strength * A + EPS).failure_reason is not None


# Card 5 — RESET rows 3–5 (row 4 measured on the sweep-wick move, strict: C5.4)
def test_card5_reset():
    base = dict(has_active_range=True, trade_live=False, state_name="DISPLACEMENT", current_clock_id="H1",
                range_clock_id="H1", htf_reset_exempt_sweep=False, htf_reset_exempt_displacement=False,
                direction=1, close=110.0, disp_open=100.0, disp_close=110.0, sweep_price=99.0,
                retrace_reset_pct=0.5, extension_reset_fib=1.618)
    run = lambda **o: ops.evaluate_setup_reset(**{**base, **o})
    level = 110.0 - 0.5 * (110.0 - 99.0)                        # 104.5
    assert run(close=level) == (False, "") and run(close=level - EPS)[0] is True          # row 4, strict
    ext = 99.0 + 1.618 * (110.0 - 99.0)
    assert run(close=ext - EPS) == (False, "") and run(close=ext)[1].startswith("1.618 extension hit")  # row 5
    assert run(current_clock_id="H2")[0] is True                                          # row 3: flip resets
    assert run(current_clock_id="H2", state_name="EXPANSION", close=0.0) == (False, "")   # row 3: protected
    assert run(trade_live=True, close=0.0) == (False, "")                                 # row 2


# Card 6 — APPROVAL row 5: C = max(floor, (1 − w)·Σ wᵢ·fᵢ + w·min(f_body, f_mom))
def test_card6_confirmation_score():
    engine = crt_engine_for_test(CFG)
    st = EngineState()
    st.direction, st.atr_abs = Direction.LONG, A
    st.ema_fast_val, st.ema_slow_val = 105.0, 100.0               # spread 5 = 0.5·A
    st.active_range = _range()                                    # l = 90, size 20
    st.displacement_candle = _candle(3, 100, 112, 99, 110)        # body 10
    bar = Candle(timestamp=_candle(9, 0, 0, 0, 0).timestamp, open=93.0, high=94.0, low=92.5, close=93.8)
    c = engine.risk.compute_soft_confirmation(bar, st)
    f_body = min(1.0, bar.body_ratio / CFG.confirmation_body_min)
    f_mom = max(0.0, min(1.0, (105.0 - 100.0) / A))
    ceiling = max(CFG.retest_depth_max * 20.0, CFG.retest_atr_depth_fraction * A)
    f_dist = math.exp(-(((93.8 - 90.0) / ceiling) ** 2))
    from config_layer.crt_engine_v2 import _policy
    f_disp = min(1.0, 10.0 / (_policy("engine.confirmation.displacement_scale") * A))
    w = CFG.conf_weights
    linear = w[0] * f_body + w[1] * f_mom + w[2] * f_dist + w[3] * f_disp
    expected = min(1.0, max(CFG.conf_floor, (1 - CFG.weak_link_weight) * linear + CFG.weak_link_weight * min(f_body, f_mom)))
    assert c == pytest.approx(expected, abs=1e-12)


# Card 7 — TRADE PLAN rows 2 and 7: SL from the anchor ± buffer·A; TP2 = E + d·m·r or the far range edge
@pytest.mark.parametrize("anchor", ["displacement", "sweep_extreme"])
def test_card7_stop_and_target(anchor):
    st = EngineState()
    st.direction, st.atr_abs, st.active_range = Direction.LONG, A, _range()
    st.displacement_candle = _candle(3, 96, 104, 95, 103)
    st.sweep_event = SweepEvent(Direction.LONG, 88.0, _candle(2, 91, 92, 88, 91), candle_index=2)
    ex = execution_engine_for_test(CFG, sl_anchor=anchor)
    expected_sl = (95.0 if anchor == "displacement" else 88.0) - CFG.sl_atr_buffer * A
    assert ex.stop_price(st) == pytest.approx(expected_sl)
    tp2, why = ex.target2_price(st, 103.0, expected_sl)
    assert why is None and tp2 == pytest.approx(103.0 + CFG.tp2_atr_multiplier * (103.0 - expected_sl))


# Card 8 — ACCOUNT row 4: lots = floor((SL_max / rate) / |E − SL| / contract, step)
def test_card8_lot_size():
    from core.position_sizing import size_trade_lots
    sl_max_inr, rate, dist, contract = 7560.0, 84.0, 9.0, 100.0          # account C: $90 over a $9 stop
    lots, why = size_trade_lots(sl_max_inr, rate, dist, contract, 0.01, 0.01, 50.0)
    assert why is None and lots == pytest.approx(math.floor((sl_max_inr / rate) / dist / contract / 0.01 + 1e-9) * 0.01)
    assert size_trade_lots(sl_max_inr, rate, 1000.0, contract, 0.01, 0.01, 50.0)[0] is None   # under the minimum lot


# Card 9 — ENGINE GATE row 10: τ₀ = mid(min, max); τₙ = clip(x₍min(⌊p·n⌋, n−1)₎, min, max)
def test_card9_dynamic_threshold():
    from core.dynamic_threshold import DynamicThreshold
    t = DynamicThreshold(percentile=85, t_min=0.45, t_max=0.65)
    assert t.compute() == pytest.approx(0.55)
    for f in (0.50, 0.627, 0.58):
        t.update(f)
    assert t.compute() == pytest.approx(0.627)                    # n ≤ 6: the highest past F
    for f in (0.9,) * 10:
        t.update(f)
    assert t.compute() == pytest.approx(0.65)                     # clipped to the maximum


# Card 11 — H4 PARENT: C1 range, C2 sweep (SP-001), C3 impulse away from the sweep (SP-002) ⇒ bP;
# bP ≠ 0 only in DISTRIBUTION_C3 and for one parent candle
def test_card11_parent_bias():
    from config_layer.parent_crt import ParentCRTTrack
    from config_layer.state_identity import CRTState

    def track_after(*candles):
        t = ParentCRTTrack()
        for i, (o, h, l, c) in enumerate(candles):
            t.on_parent_close(_candle(i, o, h, l, c))
        return t

    c1 = (100, 110, 90, 100)                                       # row 1: ph = 110, pl = 90
    t = track_after(c1)
    assert t.state == CRTState.RANGE_C1 and (t.range.h_ref, t.range.l_ref) == (110, 90) and t.bias == Direction.NONE
    # row 2: low swept and closed back inside ⇒ C2 LONG at the low; bias still 0
    t = track_after(c1, (95, 100, 90 - EPS, 90 + EPS))
    assert t.state == CRTState.MANIPULATION_C2 and t.sweep.direction == Direction.LONG and t.bias == Direction.NONE
    assert track_after(c1, (95, 100, 90, 95)).state == CRTState.RANGE_C1          # touching pl is not beyond it
    # both sides taken: no sweep, the range rolls forward (as Card 1 row 4, C1.4 at parent scale)
    t = track_after(c1, (100, 111, 89, 100))
    assert t.state == CRTState.RANGE_C1 and t.sweep is None and (t.range.h_ref, t.range.l_ref) == (111, 89)
    assert track_after(c1, (100, 111, 85, 88)).state == CRTState.RANGE_C1          # took both, closed below pl
    # row 3: bullish close above the sweep price ⇒ C3, bP = LONG; a bearish candle sends it back to C1
    sweep = (95, 100, 89, 92)
    t = track_after(c1, sweep, (92, 99, 91, 98))
    assert t.state == CRTState.DISTRIBUTION_C3 and t.bias == Direction.LONG
    assert track_after(c1, sweep, (98, 99, 91, 92)).bias == Direction.NONE
    assert track_after(c1, sweep, (88, 89, 87, 88.5)).state == CRTState.RANGE_C1   # bullish but not above the sweep price
    # rows 4–5: the candle after C3 restarts the range, so the bias lasts one parent candle
    t = track_after(c1, sweep, (92, 99, 91, 98), (98, 101, 97, 100))
    assert t.state == CRTState.RANGE_C1 and t.bias == Direction.NONE and (t.range.h_ref, t.range.l_ref) == (101, 97)
