"""S2 observation identity and veto evidence, with existing policy held fixed."""
from datetime import datetime, timezone

import pytest

from strategies.base_strategy import MissingStrategyInput
from strategies.s02_mean_reversion import S02MeanReversion
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg = dict(rsi_oversold=30.0, rsi_overbought=70.0, bb_proximity_pct=0.002,
               sl_atr_mult=1.5, tp_rr_ratio=1.5, min_confidence=0.55,
               base_confidence=0.55, rsi_extreme_low=20.0, rsi_extreme_high=80.0,
               rsi_extreme_step=0.1, rejection_step=0.1, low_volume_ratio=0.8,
               low_volume_step=0.1, inside_bar_step=0.05)
    strategy = S02MeanReversion("XAUUSD", "M15", config=cfg)
    # The adapter contract is isolated from account sizing, tested separately.
    monkeypatch.setattr(strategy, "_get_lot_size", lambda *a: 0.01)
    monkeypatch.setattr(strategy, "_calc_sl_inr", lambda *args: 1.0)
    monkeypatch.setattr(strategy, "_calc_tp_inr", lambda *args: 1.5)
    features = dict(rsi_14=25.0, trend_bias=0.0, bb_lower=2599.0, bb_upper=2640.0,
                    volume_ratio=1.0, inside_bar=0.0, pin_lower=0.0, hammer=0.0,
                    pin_upper=0.0, shooting_star=0.0, atr_relative=0.001)
    candle = dict(close=2600.0, timestamp="2026-01-02T01:00:00Z")
    return strategy, features, candle


@pytest.mark.parametrize("timestamp,expected", [
    ("2026-01-02T01:00:00Z", "2026-01-02T01:00:00+00:00"),
    ("2026-01-02T06:30:00+05:30", "2026-01-02T01:00:00+00:00"),
    (datetime(2026, 1, 2, 1), "2026-01-02T01:00:00+00:00"),
    (datetime(2026, 1, 2, 1, tzinfo=timezone.utc), "2026-01-02T01:00:00+00:00"),
    (None, ""), ("bad-time", ""),
])
def test_signal_retains_supplied_time_or_explicit_absence(setup, timestamp, expected):
    strategy, features, candle = setup
    candle["timestamp"] = timestamp
    result = strategy.compute(features, candle)
    assert result.signal == "BUY"
    assert result.ts == expected
    assert result.reason == ""


def test_missing_time_never_becomes_processing_time(setup):
    strategy, features, candle = setup
    candle.pop("timestamp")
    result = strategy.compute(features, candle)
    assert result.signal == "BUY"
    assert result.ts == ""


@pytest.mark.parametrize("cause,reason", [
    ("context", "MISSING_BAND_CONTEXT"),
    ("price", "INVALID_PRICE_OR_ATR"),
    ("atr_relative", "INVALID_PRICE_OR_ATR"),
    ("eligibility", "NO_ELIGIBLE_REVERSION"),
    ("confidence", "CONFIDENCE_BELOW_MINIMUM"),
    ("sizing", "SIZING_REJECTED"),
])
def test_explicit_veto_evidence_survives_json_and_saved_audit(
        setup, monkeypatch, cause, reason):
    strategy, features, candle = setup
    if cause == "context":
        features.pop("bb_upper")
    elif cause == "price":
        candle["close"] = 0.0
    elif cause == "atr_relative":
        features["atr_relative"] = 0.0
    elif cause == "eligibility":
        features["rsi_14"] = 50.0
    elif cause == "confidence":
        strategy._cfg_s2 = {**strategy._cfg_s2, "min_confidence": 1.0}
    else:
        monkeypatch.setattr(strategy, "_get_lot_size", lambda *a: 0.0)
    result = strategy.compute(features, candle)
    assert result.signal == "NO_TRADE"
    assert result.reason == reason
    assert result.ts == "2026-01-02T01:00:00+00:00"
    restored = StrategyResult.from_dict(result.to_dict())
    assert (restored.ts, restored.reason) == (result.ts, reason)
    assert reason in result.to_json()
    aggregate = OrchestratorResult(
        signal="NO_TRADE", confidence=0.0, score=0.0, active_count=1,
        signal_count=0, agree_count=0, agreement_ratio=0.0, top_result=None,
        all_results=[result], pair="XAUUSD", timeframe="M15", elapsed_ms=0.0)
    audit = _build_audit_record(aggregate)["strategies"]["S2"]
    assert (audit["ts"], audit["reason"]) == (result.ts, reason)


def test_buy_geometry_and_no_rejection_policy_are_retained(setup):
    strategy, features, candle = setup
    result = strategy.compute(features, candle)
    assert (result.signal, result.intent, result.regime) == ("BUY", "REVERSAL", "RANGING")
    assert result.score == 0.5
    assert result.confidence == 0.55
    assert (result.entry, result.sl, result.tp) == pytest.approx((2600.0, 2596.1, 2605.85))


def test_sell_geometry_is_retained(setup):
    strategy, features, candle = setup
    features["rsi_14"] = 75.0
    candle["close"] = 2640.0
    result = strategy.compute(features, candle)
    assert result.signal == "SELL"
    assert result.score == 0.5
    assert result.confidence == 0.55
    assert (result.entry, result.sl, result.tp) == pytest.approx((2640.0, 2643.96, 2634.06))


def test_directional_rejection_adds_confidence_but_not_rsi_score(setup):
    strategy, features, candle = setup
    plain = strategy.compute(features, candle)
    supporting = strategy.compute({**features, "pin_lower": 1.0}, candle)
    opposite = strategy.compute({**features, "pin_upper": 1.0}, candle)
    assert plain.signal == supporting.signal == opposite.signal == "BUY"
    assert plain.score == supporting.score == opposite.score == 0.5
    assert plain.confidence == opposite.confidence == 0.55
    assert supporting.confidence == pytest.approx(0.65)


@pytest.mark.parametrize("close", [2598.0, 2602.0])
def test_band_proximity_accepts_either_side_without_return_inside(setup, close):
    strategy, features, candle = setup
    features["bb_lower"] = 2600.0
    candle["close"] = close
    assert strategy.compute(features, candle).signal == "BUY"


@pytest.mark.parametrize("rsi", [30.0, 70.0])
def test_configured_rsi_boundaries_remain_strict(setup, rsi):
    strategy, features, candle = setup
    features["rsi_14"] = rsi
    features["bb_upper"] = features["bb_lower"] = candle["close"]
    assert strategy.compute(features, candle).reason == "NO_ELIGIBLE_REVERSION"


def test_any_opposing_trend_sign_is_a_veto(setup):
    strategy, features, candle = setup
    features["trend_bias"] = -0.0001
    assert strategy.compute(features, candle).reason == "NO_ELIGIBLE_REVERSION"


def test_supporting_bonuses_are_preserved(setup):
    strategy, features, candle = setup
    features.update(rsi_14=15.0, pin_lower=1.0, volume_ratio=0.5, inside_bar=1.0)
    result = strategy.compute(features, candle)
    assert result.signal == "BUY"
    assert result.score == pytest.approx(0.7)
    assert result.confidence == pytest.approx(0.9)


def test_persistent_conditions_are_not_silently_deduplicated(setup):
    strategy, features, candle = setup
    first = strategy.compute(features, candle)
    second = strategy.compute(features, {**candle, "timestamp": "2026-01-02T01:15:00Z"})
    assert first.signal == second.signal == "BUY"
    assert first.ts != second.ts


def test_missing_numeric_input_keeps_existing_exception_semantics(setup):
    strategy, features, candle = setup
    features.pop("rsi_14")
    with pytest.raises(MissingStrategyInput, match="rsi_14"):
        strategy.compute(features, candle)


def test_missing_pattern_input_is_not_silently_assumed_false(setup):
    strategy, features, candle = setup
    features.pop("hammer")
    with pytest.raises(KeyError, match="hammer"):
        strategy.compute(features, candle)
