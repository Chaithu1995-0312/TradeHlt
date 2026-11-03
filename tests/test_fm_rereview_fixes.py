"""Regression floor for the 2026-11-02 FM semantic re-review fixes (RR-01..RR-11, RR-07 excluded).

Each case is the review's independent probe, rewritten so it FAILS on the pre-fix code: the
expected value comes from the measurement contract, not from current output. RR-07 (live
session encoding) is pending a user decision and is deliberately not pinned here.
"""
from __future__ import annotations

import ast
import copy
import math
from dataclasses import replace
from datetime import datetime, time
from pathlib import Path
from types import SimpleNamespace as NS

import pandas as pd
import pytest

from config_layer.crt_engine_v2 import (
    Candle, ConfirmationInputUnavailable, Direction, EngineState, RiskScore, UltronRiskEngine,
)
from tests.helpers.crt_config import crt_config_for_test, execution_engine_for_test

_ROOT = Path(__file__).resolve().parents[1]

_CFG = crt_config_for_test(
    conf_weights=(.25, .25, .25, .25), weak_link_weight=.2, conf_floor=0., confirmation_body_min=.5,
    retest_depth_max=.5, retest_atr_depth_fraction=.5,
    session_windows={"A": (time(9), time(11)), "B": (time(10), time(12))})
_C = Candle(datetime(2026, 1, 1, 10), 100, 103, 99, 102, 0, index=4)


def _state(**kw) -> EngineState:
    base = dict(direction=Direction.LONG, atr_abs=2, ema_fast_val=102, ema_slow_val=101,
                active_range=NS(h_ref=110., l_ref=100., size=10.),
                displacement_candle=Candle(_C.timestamp, 100, 105, 99, 104),
                current_candle_index=4, retest_candle_index=4, retest_candle=_C)
    return EngineState(**{**base, **kw})


# ── RR-01 · FM-182 · UltronRiskGate admission ────────────────────────────────

@pytest.fixture
def gate():
    from tests.test_ultron_risk_gate import _mk
    g = _mk()
    g.is_tripped = lambda: False
    return g


def _evaluate(gate, **trade):
    from tests.test_ultron_risk_gate import _portfolio, _trade
    return gate.evaluate(_trade(**trade), _portfolio())


def test_rr01_valid_long_and_short_brackets_approve(gate):
    assert _evaluate(gate)["decision"] == "approve"
    assert _evaluate(gate, direction=-1, stop_loss=102.0, take_profit_1=96.0)["decision"] == "approve"


@pytest.mark.parametrize("trade", [
    dict(stop_loss=102.0),                                  # LONG with the stop above entry
    dict(direction=-1),                                     # SHORT with the stop below entry
    dict(take_profit_1=97.0, stop_loss=98.0),               # LONG target below entry
    dict(take_profit_2=99.0),                               # TP2 on the adverse side
])
def test_rr01_wrong_side_bracket_rejects(gate, trade):
    result = _evaluate(gate, **trade)
    assert result["decision"] == "reject"
    assert "directional_bracket" in str(result)


@pytest.mark.parametrize("trade", [
    dict(rr_ratio=float("nan")), dict(entry_price=float("inf")), dict(direction=0),
    dict(direction=True), dict(rr_ratio=-1.0),
])
def test_rr01_nonfinite_or_undeclared_input_rejects(gate, trade):
    assert _evaluate(gate, **trade)["decision"] == "reject"


def test_rr01_supplied_rr_cannot_inflate_the_bracket(gate):
    # Bracket RR is 4/3; a supplied 5.0 must not lift it over the 1.5 floor.
    assert _evaluate(gate, rr_ratio=5.0, stop_loss=97.0)["decision"] == "reject"


def test_rr01_bracket_rr_is_judged_on_tp2_the_final_target(gate):
    # TP2 is final in every config (user rule 2026-10-29): a 1R TP1 does not bind ...
    assert _evaluate(gate, take_profit_1=102.0, take_profit_2=104.0)["decision"] == "approve"
    # ... and a 1R TP2 cannot be lifted by a supplied 2.0.
    assert _evaluate(gate, take_profit_1=102.0, take_profit_2=102.0)["decision"] == "reject"


# ── RR-02 · FM-154/FM-251 · per-leg exit cost ────────────────────────────────

def _partial_stop_record(*, partial_fraction):
    from runtime.backtest_v2 import _resolve_exit
    from tests.test_cost_reconciliation import MODEL, _close, _journal, _open, _trade
    j = _journal()
    j.cost_model = replace(MODEL, half_spread=0., commission=0., entry_slippage=0.,
                           stop_slippage=1., source="SYNTHETIC_REVIEW_CASE")
    t = _trade()
    _open(j, t)
    ex = execution_engine_for_test(tp1_partial=True)
    t.status = "OPEN"
    ex.update_trade(t, t.tp1_price)
    before = t.status
    ex.update_trade(t, t.sl_price)
    exit_raw, reason = _resolve_exit("TRADE_STOPPED", t, before,
                                     Candle(datetime(2026, 3, 2, 14), 2005, 2006, 2004, 2005),
                                     partial_tp_enabled=True, partial_tp_fraction=.5)
    rec = j.on_trade_closed(t, exit_raw, reason, Candle(datetime(2026, 3, 2, 14), 2005, 2006, 2004, 2005),
                            17, atr=5.0, spread_half=0.0, partial_fraction=partial_fraction)
    return reason, rec


def test_rr02_stop_slippage_charged_only_to_the_stopped_runner():
    reason, rec = _partial_stop_record(partial_fraction=.5)
    assert reason == "TP1_BE_STOP"
    # 50% at the 2010 limit + 50% at the 2005 stop minus 1.0 stop slippage on that half only.
    assert rec.exit_price_fill == pytest.approx(2007.0)


def test_rr02_partial_fraction_domain_is_enforced():
    with pytest.raises(ValueError, match="partial_fraction"):
        _partial_stop_record(partial_fraction=1.5)


def test_rr02_every_blended_close_passes_its_fraction():
    """Each runtime site that books a TP1_* blend must hand the journal its leg split."""
    tree = ast.parse((_ROOT / "src/runtime/backtest_v2.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and n.func.attr == "on_trade_closed"
             and isinstance(n.func.value, ast.Name) and n.func.value.id == "journal"]
    with_fraction = [c for c in calls if any(k.arg == "partial_fraction" for k in c.keywords)]
    assert len(with_fraction) == 2      # _resolve_exit close + RESET TP1_BE_RESET close


# ── RR-03 · FM-243/FM-167 · enabled BitNet is required ───────────────────────

@pytest.mark.parametrize("helper", ["approve_with_soft_conf", "approve"])
def test_rr03_enabled_model_rejects_missing_cache(helper):
    engine = UltronRiskEngine(replace(_CFG, use_bitnet=True))
    engine.compute_score = lambda s: RiskScore(sweep_score=.9,breakout_score=.9,retest_score=.9,time_score=.9,decay_factor=1,score_override=.9)
    engine.compute_soft_confirmation = lambda candle, s: .9
    state = EngineState(cached_features={})
    result = (engine.approve_with_soft_conf(state, _C) if helper == "approve_with_soft_conf"
              else engine.approve(state))
    assert result[0] is False


@pytest.mark.parametrize("score", [float("nan"), 1.5, -0.1])
def test_rr03_out_of_domain_model_score_rejects(monkeypatch, score):
    import config_layer.crt_engine_v2 as crt
    monkeypatch.setattr(crt, "bitnet_score", lambda features: score)
    monkeypatch.setattr("bitnet.bitnet_registry.assert_serve_allowed", lambda **kw: None)
    engine = UltronRiskEngine(replace(_CFG, use_bitnet=True, bitnet_main_threshold=0.0))
    state = _state(cached_features=dict(body_ratio=.8, displacement_retrace=.5,
                                        displacement_atr_ratio=2.0))
    assert engine._bitnet_rejects(state, cache=False) is True


# ── RR-04 · FM-242/156/157/158 · confirmation inputs ─────────────────────────

def test_rr04_complete_inputs_still_score():
    assert UltronRiskEngine(_CFG).compute_soft_confirmation(_C, _state()) == pytest.approx(
        .8 * (1. + .5 + math.exp(-.16) + 1.) / 4 + .2 * .5)


@pytest.mark.parametrize("bad", [
    dict(atr_abs=0), dict(atr_abs=float("nan")), dict(ema_fast_val=float("nan")),
    dict(direction=None), dict(displacement_candle=None),
    dict(active_range=NS(h_ref=110., l_ref=100., size=0.)),
])
def test_rr04_missing_input_is_unavailable(bad):
    with pytest.raises(ConfirmationInputUnavailable):
        UltronRiskEngine(_CFG).compute_soft_confirmation(_C, _state(**bad))


def test_rr04_unavailable_confirmation_rejects_without_crashing():
    engine = UltronRiskEngine(_CFG)
    engine.compute_score = lambda s: RiskScore(sweep_score=.9,breakout_score=.9,retest_score=.9,time_score=.9,decay_factor=1,score_override=.9)
    approved, _, s = engine.approve_with_soft_conf(_state(atr_abs=0), _C)
    assert approved is False and s == 0.0


# ── RR-05 · FM-243 · fusion configuration domain ─────────────────────────────

@pytest.mark.parametrize("bad", [
    dict(conf_alpha=-1.), dict(conf_beta=float("inf")), dict(conf_alpha=0., conf_beta=0.),
    dict(conf_floor=1.5), dict(tier_1_threshold=.4, tier_2_threshold=.6),
])
def test_rr05_invalid_fusion_domain_refused(bad):
    with pytest.raises(ValueError):
        crt_config_for_test(**bad)


# ── RR-06 · FM-249 · broker lot grid ─────────────────────────────────────────

def test_rr06_off_grid_cap_is_floored_to_the_grid():
    from core.position_sizing import size_trade_lots
    assert size_trade_lots(10000, 1, 1, 1, .1, .1, .37) == (pytest.approx(.3), None)
    assert size_trade_lots(3000, 84, 10, 100, .01, .01, 10)[0] == pytest.approx(.03)


@pytest.mark.parametrize("args", [
    (10000, 1, 1, 1, .1, .5, .3),           # lot_min above lot_max
    (10000, 1, float("nan"), 1, .1, .1, 1), # nonfinite risk distance
    (10000, 1, 0, 1, .1, .1, 1),            # zero risk distance
])
def test_rr06_invalid_spec_rejects(args):
    from core.position_sizing import size_trade_lots
    assert size_trade_lots(*args) == (None, "invalid_sizing_spec")


# ── RR-08 · FM-160 · flat-bar position ───────────────────────────────────────

def test_rr08_flat_bar_has_no_observed_position():
    from features.feature_pipeline import FeaturePipeline
    from features.market_calendar import UTC_CALENDAR
    frame = pd.DataFrame(dict(timestamp=pd.date_range("2026-01-01", periods=40, freq="15min"),
                              open=100., high=101., low=99., close=100., volume=10.))
    live = FeaturePipeline(frame, calendar=UTC_CALENDAR)
    live.compute_canonical_price_features()
    assert float(live.df.price_position.iloc[-1]) == pytest.approx(.5)
    flat = FeaturePipeline(frame.assign(high=100., low=100.), calendar=UTC_CALENDAR)
    flat.compute_canonical_price_features()
    assert math.isnan(float(flat.df.price_position.iloc[-1]))


# ── RR-09 · FM-163 · nonfinite candle geometry ───────────────────────────────

@pytest.mark.parametrize("bar", [dict(high=float("inf"), low=100, close=103),
                                 dict(high=104, low=float("nan"), close=103)])
def test_rr09_nonfinite_geometry_is_invalid_not_neutral(bar):
    from engines.candle_commitment import CandleCommitment
    out = CandleCommitment({}).compute(bar)
    assert out["valid"] is False and math.isfinite(out["score"])
    assert out["reason"].startswith("invalid_price_structure")


def test_rr09_valid_bar_is_marked_valid():
    from engines.candle_commitment import CandleCommitment
    out = CandleCommitment({}).compute(dict(high=104, low=100, close=103))
    assert out["valid"] is True and out["score"] == pytest.approx(.75)


# ── RR-10 · FM-183 · gap guard interval evidence ─────────────────────────────

def test_rr10_enabled_gap_guard_needs_interval_evidence():
    from runtime.backtest_v2 import TimeframeGuardError, _validate_gap_reset_vs_bar_size
    with pytest.raises(TimeframeGuardError, match="insufficient_bar_interval_evidence"):
        _validate_gap_reset_vs_bar_size(NS(gap_reset_enabled=True, gap_reset_minutes=120, timeframe='M15'),
                                        [datetime(2026, 1, 1)])
    # Disabled guard has no use for bar evidence and stays silent.
    _validate_gap_reset_vs_bar_size(NS(gap_reset_enabled=False, gap_reset_minutes=120, timeframe='M15'),
                                    [datetime(2026, 1, 1)])


# ── RR-11 · FM-175 · legacy classifier finite score ──────────────────────────

def test_rr11_score_is_required_finite_before_classification():
    """The classifier expression itself maps NaN to 0, so the guard must precede it."""
    tree = ast.parse((_ROOT / "src/runtime/backtest_v2.py").read_text(encoding="utf-8"))
    run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_backtest")
    body = next(n for n in ast.walk(run) if isinstance(n, (ast.For, ast.While))
                and any(isinstance(s, ast.Assign) and any(getattr(t, "id", None) == "signal"
                                                          for t in s.targets) for s in n.body)).body
    signal_at = next(i for i, s in enumerate(body) if isinstance(s, ast.Assign)
                     and any(getattr(t, "id", None) == "signal" for t in s.targets))
    guards = [s for s in body[:signal_at] if isinstance(s, ast.If)
              and "isfinite" in ast.unparse(s.test) and "score" in ast.unparse(s.test)
              and any(isinstance(x, ast.Raise) for x in s.body)]
    assert guards, "no finite-score guard before the legacy signal classifier"
