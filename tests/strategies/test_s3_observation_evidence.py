"""S3 observation evidence and retained breakout policy on synthetic closed bars."""
from datetime import datetime, timezone

import pytest

from strategies.base_strategy import MissingStrategyInput
from strategies.s03_breakout import S03Breakout
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg = dict(breakout_atr_mult=0.5, min_volume_ratio=1.3, sl_atr_mult=1.0,
               tp_rr_ratio=2.5, min_confidence=0.55, base_confidence=0.55,
               disp_strength_min=0.7, disp_step=0.15, momentum_min=0.6,
               momentum_step=0.1, structure_step=0.1, ema_step=0.05,
               score_without_displacement=0.5)
    strategy = S03Breakout("XAUUSD", "M15", config=cfg)
    # Isolate the adapter: real account-risk sizing is covered by its own tests.
    monkeypatch.setattr(strategy, "_get_lot_size", lambda *a: 0.01)
    monkeypatch.setattr(strategy, "_calc_sl_inr", lambda *args: 1.0)
    monkeypatch.setattr(strategy, "_calc_tp_inr", lambda *args: 2.5)
    features = dict(break_of_structure=1.0, volume_ratio=1.5, trend_bias=1.0,
                    last_swing_high_price=2595.0, last_swing_low_price=2580.0,
                    higher_high=1.0, lower_low=0.0, disp_strength=0.8,
                    momentum_score=1.0, ema_fast=2599.0, ema_slow=2590.0,
                    atr_relative=0.001)
    candle = dict(close=2600.0, timestamp="2026-01-02T01:00:00Z")
    return strategy, features, candle


@pytest.mark.parametrize("timestamp,expected", [
    ("2026-01-02T01:00:00Z", "2026-01-02T01:00:00+00:00"),
    ("2026-01-02T06:30:00+05:30", "2026-01-02T01:00:00+00:00"),
    (datetime(2026, 1, 2, 1), "2026-01-02T01:00:00+00:00"),
    (datetime(2026, 1, 2, 1, tzinfo=timezone.utc), "2026-01-02T01:00:00+00:00"),
    (None, ""), ("bad-time", ""),
])
def test_signal_uses_supplied_bar_time(setup, timestamp, expected):
    strategy, features, candle = setup
    candle["timestamp"] = timestamp
    result = strategy.compute(features, candle)
    assert result.signal == "BUY"
    assert result.ts == expected
    assert result.reason == ""


def test_missing_time_stays_unavailable_without_changing_decision(setup):
    strategy, features, candle = setup
    candle.pop("timestamp")
    result = strategy.compute(features, candle)
    assert result.signal == "BUY"
    assert result.ts == ""


@pytest.mark.parametrize("cause,reason", [
    ("bos", "NO_STRUCTURE_BREAK"),
    ("volume", "VOLUME_BELOW_MINIMUM"),
    ("context", "MISSING_SWING_CONTEXT"),
    ("price", "INVALID_PRICE_OR_ATR"),
    ("margin", "NO_ELIGIBLE_BREAKOUT"),
    ("confidence", "CONFIDENCE_BELOW_MINIMUM"),
    ("sizing", "SIZING_REJECTED"),
])
def test_explicit_veto_retains_time_and_reason_through_saved_audit(
        setup, monkeypatch, cause, reason):
    strategy, features, candle = setup
    if cause == "bos":
        features["break_of_structure"] = 0.0
    elif cause == "volume":
        features["volume_ratio"] = 1.0
    elif cause == "context":
        features.pop("last_swing_low_price")
    elif cause == "price":
        candle["close"] = 0.0
    elif cause == "margin":
        features["last_swing_high_price"] = 2600.0
    elif cause == "confidence":
        strategy._cfg_s3 = {**strategy._cfg_s3, "min_confidence": 1.0}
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
    audit = _build_audit_record(aggregate)["strategies"]["S3"]
    assert (audit["ts"], audit["reason"]) == (result.ts, reason)


def test_missing_numeric_input_keeps_existing_exception_semantics(setup):
    strategy, features, candle = setup
    features.pop("volume_ratio")
    with pytest.raises(MissingStrategyInput, match="volume_ratio"):
        strategy.compute(features, candle)


def test_buy_policy_and_geometry_unchanged(setup):
    strategy, features, candle = setup
    result = strategy.compute(features, candle)
    assert (result.signal, result.intent, result.regime) == ("BUY", "BREAKOUT", "BREAKOUT")
    assert result.score == 0.8
    assert result.confidence == pytest.approx(0.95)
    assert (result.entry, result.sl, result.tp) == pytest.approx((2600.0, 2592.4, 2619.0))


def test_sell_policy_and_geometry_unchanged(setup):
    strategy, features, candle = setup
    features.update(break_of_structure=-1.0, trend_bias=-1.0, lower_low=1.0,
                    higher_high=0.0, momentum_score=-1.0, ema_fast=2576.0, ema_slow=2580.0)
    candle["close"] = 2575.0
    result = strategy.compute(features, candle)
    assert result.signal == "SELL"
    assert result.score == 0.8
    assert result.confidence == pytest.approx(0.95)
    assert (result.entry, result.sl, result.tp) == pytest.approx((2575.0, 2582.575, 2556.0625))


def test_unsigned_bos_repeated_condition_and_alignment_policy_are_retained(setup):
    strategy, features, candle = setup
    features["break_of_structure"] = -1.0
    first = strategy.compute(features, candle)
    second = strategy.compute(features, {**candle, "timestamp": "2026-01-02T01:15:00Z"})
    assert first.signal == second.signal == "BUY"
    assert first.confidence == second.confidence == pytest.approx(0.95)
    assert first.ts != second.ts


def test_zero_displacement_fallback_remains_a_separate_open_policy_question(setup):
    strategy, features, candle = setup
    zero = strategy.compute({**features, "disp_strength": 0.0}, candle)
    tiny = strategy.compute({**features, "disp_strength": 0.0001}, candle)
    assert zero.signal == tiny.signal == "BUY"
    assert zero.score == 0.5
    assert tiny.score == 0.0001
    assert zero.confidence == tiny.confidence == pytest.approx(0.8)
