"""S9 saved observation evidence and preserved pattern/confidence policy."""
from datetime import datetime, timezone
import json

import pytest

from features.confirmation_state import LONG_ARM, SHORT_ARM
from strategies import s09_pattern_recog as mod
from strategies.base_strategy import MissingStrategyInput
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg = dict(min_pattern_score=.6, sl_atr_mult=1.2, tp_rr_ratio=1.8,
               min_confidence=.5, trend_step=.1, momentum_min=.5,
               momentum_step=.1, volume_ratio_min=1.2, volume_step=.05)
    weights = dict(hammer=.8, pin_lower=.7, dragonfly_doji=.6,
                   engulfing_bull=.9, morning_star=1., shooting_star=.8,
                   pin_upper=.7, gravestone_doji=.6, engulfing_bear=.9)
    monkeypatch.setattr("strategies.base_strategy.load_context_cfg", lambda: {
        "pattern_weights_version": "test-v1", "pattern_weights": weights,
        "roi_fill_fraction_min": .4, "roi_fill_fraction_max": 1.})
    s = mod.S09PatternRecog("XAUUSD", "M15", config=cfg)
    monkeypatch.setattr(s, "_get_lot_size", lambda *a: .01)
    monkeypatch.setattr(s, "_calc_sl_inr", lambda *a: 1.)
    monkeypatch.setattr(s, "_calc_tp_inr", lambda *a: 1.8)
    f = {name: 0. for name in (*LONG_ARM, *SHORT_ARM)}
    f.update(hammer=1., atr_relative=5/2600, trend_bias=0., momentum_score=0., volume_ratio=1.)
    c = dict(close=2600., timestamp="2026-07-30T10:00:00Z")
    return s, f, c, weights


def audit(r):
    out = OrchestratorResult(signal=r.signal, confidence=r.confidence, score=r.score,
        active_count=1, signal_count=int(r.is_actionable()), agree_count=int(r.is_actionable()),
        agreement_ratio=float(r.is_actionable()), top_result=r if r.is_actionable() else None,
        all_results=[r], pair=r.pair, timeframe=r.timeframe, elapsed_ms=0.)
    return _build_audit_record(out)["strategies"]["S9"]


@pytest.mark.parametrize("stamp,expected", [
    ("2026-07-30T10:00:00Z", "2026-07-30T10:00:00+00:00"),
    ("2026-07-30T15:30:00+05:30", "2026-07-30T10:00:00+00:00"),
    (datetime(2026, 7, 30, 10), "2026-07-30T10:00:00+00:00"),
    (datetime(2026, 7, 30, 10, tzinfo=timezone.utc), "2026-07-30T10:00:00+00:00"),
    (None, ""), ("invalid", "")])
def test_observation_time_or_absence(setup, stamp, expected):
    s, f, c, _ = setup
    r = s.compute(f, {**c, "timestamp": stamp})
    assert r.signal == "BUY" and r.ts == expected and r.reason == ""


def test_missing_timestamp_preserves_eligibility(setup):
    s, f, c, _ = setup
    c.pop("timestamp")
    assert s.compute(f, c).ts == ""


@pytest.mark.parametrize("cause,reason", [
    ("pattern", "PATTERN_SCORE_BELOW_MINIMUM"), ("tie", "TIED_PATTERN_SCORES"),
    ("confidence", "CONFIDENCE_BELOW_MINIMUM"), ("price", "INVALID_PRICE_OR_ATR"),
    ("atr_relative", "INVALID_PRICE_OR_ATR"), ("sizing", "SIZING_REJECTED")])
def test_rejection_evidence_survives_json_and_audit(setup, monkeypatch, cause, reason):
    s, f, c, _ = setup
    if cause == "pattern": f["hammer"] = 0.
    elif cause == "tie": f["shooting_star"] = 1.
    elif cause == "confidence": s._cfg_s9 = {**s._cfg_s9, "min_confidence": .9}
    elif cause == "price": c["close"] = 0.
    elif cause == "atr_relative": f["atr_relative"] = 0.
    else: monkeypatch.setattr(s, "_get_lot_size", lambda *a: 0.)
    r = s.compute(f, c)
    assert r.signal == "NO_TRADE" and r.reason == reason
    assert r.ts == "2026-07-30T10:00:00+00:00"
    restored = StrategyResult.from_dict(json.loads(r.to_json()))
    assert restored.score_evidence == r.score_evidence and restored.reason == reason
    saved = audit(r)
    assert saved["score_evidence"] == r.score_evidence
    assert saved["ts"] == r.ts and saved["reason"] == reason
    if cause in ("pattern", "tie"):
        assert r.score_evidence["selected_direction"] is None
        assert r.score_evidence["confidence_increments"] is None


def test_below_minimum_precedes_tie_and_feature_price_reads(setup):
    s, f, c, _ = setup
    f["hammer"] = 0.
    f.pop("momentum_score")
    c.pop("close")
    r = s.compute(f, c)
    assert r.reason == "PATTERN_SCORE_BELOW_MINIMUM"
    s._cfg_s9 = {**s._cfg_s9, "min_pattern_score": 0.}
    assert s.compute(f, c).reason == "TIED_PATTERN_SCORES"


def test_overlap_is_not_added_and_opposing_winner_survives(setup):
    s, f, c, weights = setup
    f.update(pin_lower=1., shooting_star=1., engulfing_bull=1.)
    r = s.compute(f, c)
    assert (r.signal, r.score) == ("BUY", .9)
    e = r.score_evidence
    assert e["directional_scores"] == {"BUY": .9, "SELL": .8}
    assert e["active_patterns"]["BUY"] == ["hammer", "pin_lower", "engulfing_bull"]
    assert e["winning_patterns"] == {"BUY": ["engulfing_bull"], "SELL": ["shooting_star"]}
    assert e["configured_pattern_weights"] == weights and e["pattern_weights_version"] == "test-v1"
    assert e["pattern_flags"]["hammer"] == 1.
    weights["hammer"] = .9
    assert s.compute(f, c).score_evidence["winning_patterns"]["BUY"] == ["hammer", "engulfing_bull"]
    # Existing evidence is a snapshot, not a reference to the mutable config.
    assert e["configured_pattern_weights"]["hammer"] == .8


@pytest.mark.parametrize("side", ["BUY", "SELL"])
def test_actual_bonuses_clipping_and_geometry(setup, side):
    s, f, c, _ = setup
    sign = 1 if side == "BUY" else -1
    f.update(hammer=float(sign == 1), shooting_star=float(sign == -1),
             trend_bias=sign, momentum_score=sign*.6, volume_ratio=1.3)
    r = s.compute(f, c)
    assert r.signal == side and r.score == .8 and r.confidence == 1.
    e = r.score_evidence
    assert e["confidence_increments"] == {"trend": .1, "momentum": .1, "volume": .05}
    assert e["confidence_before_clip"] == pytest.approx(1.05) and e["confidence"] == 1.
    assert e["selected_direction"] == side and r.intent == "REVERSAL"
    assert r.sl == pytest.approx(2600-sign*6)
    assert r.tp == pytest.approx(2600+sign*10.8)
    assert audit(r)["score_evidence"] == e


def test_threshold_equalities_and_opposing_trend_are_not_vetoes(setup):
    s, f, c, _ = setup
    f.update(hammer=0., dragonfly_doji=1., trend_bias=-1., momentum_score=.5, volume_ratio=1.2)
    r = s.compute(f, c)
    assert r.signal == "BUY" and r.confidence == .6 and r.regime == "TRENDING"
    assert r.score_evidence["confidence_increments"] == dict(trend=0., momentum=0., volume=0.)


@pytest.mark.parametrize("missing,error", [("hammer", KeyError), ("momentum_score", MissingStrategyInput)])
def test_missing_inputs_keep_existing_exception_policy(setup, missing, error):
    s, f, c, _ = setup
    f.pop(missing)
    with pytest.raises(error): s.compute(f, c)


def test_same_bar_flags_need_no_local_history_and_results_are_independent(setup):
    s, f, c, _ = setup
    first = s.compute(f, c)
    second = s.compute({**f, "hammer": 0., "engulfing_bear": 1.}, c)
    assert first.signal == "BUY" and second.signal == "SELL"
    assert first.score_evidence["selected_direction"] == "BUY"
    first.score_evidence["active_patterns"]["BUY"].clear()
    assert second.score_evidence["active_patterns"]["SELL"] == ["engulfing_bear"]
