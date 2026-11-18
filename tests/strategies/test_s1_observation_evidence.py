"""S1 observation identity and failure evidence; trading policy is held fixed."""
from datetime import datetime, timezone

import pytest

from engines import crt_engine
from strategies.s01_crt_wrapper import S01CRTWrapper
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    strategy = S01CRTWrapper("XAUUSD", "M15")
    # Hold account sizing and the score constant to isolate the adapter contract.
    monkeypatch.setattr(strategy, "_get_lot_size", lambda *a: 0.01)
    monkeypatch.setattr(strategy, "_calc_sl_inr", lambda *args: 1.0)
    monkeypatch.setattr(strategy, "_calc_tp_inr", lambda *args: 2.0)
    monkeypatch.setattr(crt_engine, "compute", lambda *args: {"score": 0.8})
    features = dict(session="london", trend_bias=1.0, break_of_structure=1.0,
                    sweep_detected=0.0, retest_depth=0.5, atr_relative=0.001)
    candle = dict(close=2600.0, timestamp="2026-01-02T01:00:00Z")
    return strategy, features, candle


@pytest.mark.parametrize("timestamp,expected", [
    ("2026-01-02T01:00:00Z", "2026-01-02T01:00:00+00:00"),
    ("2026-01-02T06:30:00+05:30", "2026-01-02T01:00:00+00:00"),
    (datetime(2026, 1, 2, 1), "2026-01-02T01:00:00+00:00"),
    (datetime(2026, 1, 2, 1, tzinfo=timezone.utc), "2026-01-02T01:00:00+00:00"),
    (None, ""), ("not-a-timestamp", ""),
])
def test_signal_uses_bar_identity_or_explicitly_unavailable(setup, timestamp, expected):
    strategy, features, candle = setup
    candle["timestamp"] = timestamp
    result = strategy.compute(features, candle)
    assert result.signal == "BUY"
    assert result.ts == expected
    assert result.reason == ""
    restored = StrategyResult.from_dict(result.to_dict())
    assert restored.ts == expected


def test_missing_time_never_becomes_processing_time(setup):
    strategy, features, candle = setup
    del candle["timestamp"]
    assert strategy.compute(features, candle).ts == ""


@pytest.mark.parametrize("cause,expected", [
    ("score", "SCORE_BELOW_MINIMUM"),
    ("direction", "NO_DIRECTIONAL_SETUP"),
    ("price", "INVALID_PRICE_OR_ATR"),
    ("sizing", "SIZING_REJECTED"),
    ("returned_error", "CRT_SCORER_ERROR: missing body_ratio"),
    ("raised_error", "CRT_SCORER_ERROR: synthetic scorer failure"),
])
def test_no_trade_preserves_bar_and_distinguishes_failure(setup, monkeypatch, cause, expected):
    strategy, features, candle = setup
    if cause == "score":
        monkeypatch.setattr(crt_engine, "compute", lambda *args: {"score": 0.1})
    elif cause == "direction":
        features["trend_bias"] = 0.0
    elif cause == "price":
        candle["close"] = 0.0
    elif cause == "sizing":
        monkeypatch.setattr(strategy, "_get_lot_size", lambda *a: 0.0)
    elif cause == "returned_error":
        monkeypatch.setattr(crt_engine, "compute", lambda *args: {
            "score": 0.0, "reason": "missing body_ratio"})
    else:
        def fail(*args):
            raise RuntimeError("synthetic scorer failure")
        monkeypatch.setattr(crt_engine, "compute", fail)
    result = strategy.compute(features, candle)
    assert result.signal == "NO_TRADE"
    assert result.ts == "2026-01-02T01:00:00+00:00"
    assert result.reason == expected
    restored = StrategyResult.from_dict(result.to_dict())
    assert restored.reason == expected
    assert restored.ts == result.ts
    assert expected in result.to_json()


def test_actual_scorer_missing_input_retains_its_reason(setup, monkeypatch):
    strategy, features, candle = setup
    # Undo just the controlled scorer: exercise the real engine error return.
    monkeypatch.undo()
    result = strategy.compute(features, candle)
    assert result.signal == "NO_TRADE"
    assert result.reason.startswith("CRT_SCORER_ERROR:")
    assert "candles_since_sweep" in result.reason
    assert result.ts == "2026-01-02T01:00:00+00:00"


@pytest.mark.parametrize("trend,bos,sweep,depth,signal,intent", [
    (1, 1, 0, 0.0, "BUY", "BREAKOUT"),
    (-1, -1, 0, 0.0, "SELL", "BREAKOUT"),
    (1, -1, 1, 0.0, "BUY", "BREAKOUT"),
    (1, -1, 0, 0.5, "BUY", "PULLBACK"),
])
def test_metadata_correction_preserves_direction_and_geometry(
        setup, trend, bos, sweep, depth, signal, intent):
    strategy, features, candle = setup
    features.update(trend_bias=trend, break_of_structure=bos,
                    sweep_detected=sweep, retest_depth=depth)
    result = strategy.compute(features, candle)
    cfg = strategy._cfg_s1
    distance = candle["close"] * features["atr_relative"] * cfg["sl_atr_mult"]
    direction = 1 if signal == "BUY" else -1
    assert (result.signal, result.intent, result.score) == (signal, intent, 0.8)
    assert result.sl == pytest.approx(candle["close"] - direction * distance)
    assert result.tp == pytest.approx(candle["close"] + direction * distance * cfg["tp_rr_ratio"])


def test_legacy_results_without_reason_still_deserialize():
    result = StrategyResult.no_trade("S2", "XAUUSD", "M15")
    old = result.to_dict()
    old.pop("reason")
    assert StrategyResult.from_dict(old).reason == ""
    assert result.ts  # Other strategies keep their existing timestamp default.


def test_saved_orchestrator_audit_retains_s1_failure_evidence(setup, monkeypatch):
    from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
    strategy, features, candle = setup
    monkeypatch.setattr(crt_engine, "compute", lambda *args: {
        "score": 0.0, "reason": "missing body_ratio"})
    rejected = strategy.compute(features, candle)
    aggregate = OrchestratorResult(
        signal="NO_TRADE", confidence=0.0, score=0.0, active_count=1,
        signal_count=0, agree_count=0, agreement_ratio=0.0, top_result=None,
        all_results=[rejected], pair="XAUUSD", timeframe="M15", elapsed_ms=0.0)
    audit = _build_audit_record(aggregate)["strategies"]["S1"]
    assert audit["ts"] == "2026-01-02T01:00:00+00:00"
    assert audit["reason"] == "CRT_SCORER_ERROR: missing body_ratio"
    assert audit["signal"] == "NO_TRADE"
