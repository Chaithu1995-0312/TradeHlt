"""S4 canonical quantity ownership, observation evidence and retained fade policy."""
from datetime import datetime, timezone

import pytest

from features.fm_resolve import resolve_fm_callable
from strategies import s04_stat_arb as module
from strategies.base_strategy import MissingStrategyInput
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg = dict(spread_atr_entry=1.5, sl_atr_mult=1.5, tp_rr_ratio=1.5,
               min_confidence=0.55, base_confidence=0.55, excess_step=0.1,
               excess_cap=0.2, rsi_confirm_buy=45.0, rsi_confirm_sell=55.0,
               rsi_step=0.05, momentum_confirm=0.2, momentum_step=0.05, score_scale=2.0)
    strategy = module.S04StatArb("XAUUSD", "M15", config=cfg)
    monkeypatch.setattr(strategy, "_get_lot_size", lambda *a: 0.01)
    monkeypatch.setattr(strategy, "_calc_sl_inr", lambda *args: 1.0)
    monkeypatch.setattr(strategy, "_calc_tp_inr", lambda *args: 1.5)
    features = dict(ema_fast=2606.0, ema_slow=2600.0, atr_relative=2.0 / 2600.0,
                    rsi_14=50.0, momentum_score=0.5, ema_spread=999.0)
    candle = dict(close=2600.0, timestamp="2026-01-02T10:00:00Z")
    return strategy, features, candle


def advance(setup, **features):
    strategy, original, candle = setup
    return strategy.compute({**original, "ema_fast": 2605.0, **features},
                            {**candle, "timestamp": "2026-01-02T10:15:00Z"})


def test_calls_resolved_fm030_with_raw_inputs_not_the_config_dependent_slot(setup, monkeypatch):
    strategy, features, candle = setup
    canonical = resolve_fm_callable("FM-030")
    assert module._EMA_SPREAD_ATR is canonical
    seen = []
    def spy(*args):
        seen.append(args)
        return canonical(*args)
    monkeypatch.setattr(module, "_EMA_SPREAD_ATR", spy)
    first = strategy.compute(features, candle)
    second = advance(setup)
    assert seen == [(2606.0, 2600.0, 2.0/2600.0, 2600.0),
                    (2605.0, 2600.0, 2.0/2600.0, 2600.0)]
    assert first.reason == "PREVIOUS_BAR_UNAVAILABLE"
    assert second.signal == "SELL"
    assert strategy._prev_spread == 2.5


@pytest.mark.parametrize("timestamp,expected", [
    ("2026-01-02T10:15:00Z", "2026-01-02T10:15:00+00:00"),
    ("2026-01-02T15:45:00+05:30", "2026-01-02T10:15:00+00:00"),
    (datetime(2026,1,2,10,15,tzinfo=timezone.utc), "2026-01-02T10:15:00+00:00"),
])
def test_signal_uses_bar_time_without_altering_contiguity(setup, timestamp, expected):
    strategy, features, candle = setup
    strategy.compute(features, candle)
    result = strategy.compute({**features, "ema_fast":2605.0}, {**candle,"timestamp":timestamp})
    assert result.signal == "SELL"
    assert result.ts == expected
    assert result.reason == ""


def test_naive_runtime_times_keep_utc_observation_identity(setup):
    strategy, features, candle = setup
    strategy.compute(features, {**candle,"timestamp":datetime(2026,1,2,10)})
    result = strategy.compute({**features,"ema_fast":2605.0},
                              {**candle,"timestamp":datetime(2026,1,2,10,15)})
    assert result.signal == "SELL"
    assert result.ts == "2026-01-02T10:15:00+00:00"


@pytest.mark.parametrize("timestamp", [None, "bad-time"])
def test_unavailable_time_never_becomes_processing_time(setup, timestamp):
    strategy, features, candle = setup
    result = strategy.compute(features, {**candle,"timestamp":timestamp})
    assert result.signal == "NO_TRADE"
    assert result.ts == ""


@pytest.mark.parametrize("cause,reason", [
    ("invalid", "INVALID_PRICE_ATR_OR_EMA"),
    ("first", "PREVIOUS_BAR_UNAVAILABLE"),
    ("gap", "NONCONTIGUOUS_BAR"),
    ("below", "SPREAD_BELOW_MINIMUM"),
    ("widening", "NO_ELIGIBLE_CONTRACTION"),
    ("confidence", "CONFIDENCE_BELOW_MINIMUM"),
    ("sizing", "SIZING_REJECTED"),
])
def test_vetoes_retain_bar_and_reason_in_json_and_saved_audit(setup, monkeypatch, cause, reason):
    strategy, features, candle = setup
    if cause not in ("invalid", "first"):
        strategy.compute(features, candle)
        features = {**features,"ema_fast":2605.0}
        candle = {**candle,"timestamp":"2026-01-02T10:15:00Z"}
    if cause == "invalid": features["atr_relative"] = 0.0
    elif cause == "gap": candle["timestamp"] = "2026-01-02T11:00:00Z"
    elif cause == "below": features["ema_fast"] = 2602.0
    elif cause == "widening": features["ema_fast"] = 2607.0
    elif cause == "confidence": strategy._cfg_s4 = {**strategy._cfg_s4,"min_confidence":1.0}
    elif cause == "sizing": monkeypatch.setattr(strategy,"_get_lot_size",lambda *a: 0.0)
    result = strategy.compute(features, candle)
    assert result.signal == "NO_TRADE"
    assert result.reason == reason
    assert result.ts == candle["timestamp"].replace("Z","+00:00")
    restored = StrategyResult.from_dict(result.to_dict())
    assert (restored.ts,restored.reason) == (result.ts,reason)
    assert reason in result.to_json()
    aggregate = OrchestratorResult(signal="NO_TRADE", confidence=0.0, score=0.0,
        active_count=1, signal_count=0, agree_count=0, agreement_ratio=0.0,
        top_result=None, all_results=[result], pair="XAUUSD", timeframe="M15", elapsed_ms=0.0)
    audit = _build_audit_record(aggregate)["strategies"]["S4"]
    assert (audit["ts"],audit["reason"]) == (result.ts,reason)


def test_sell_score_confidence_and_geometry_remain_identical(setup):
    strategy, features, candle = setup
    strategy.compute(features,candle)
    result = advance(setup)
    assert (result.signal,result.intent,result.regime) == ("SELL","REVERSAL","RANGING")
    assert result.confidence == pytest.approx(0.7)
    assert result.score == pytest.approx(5.0/6.0)
    assert (result.entry,result.sl,result.tp) == (2600.0,2603.0,2595.5)


def test_buy_policy_and_geometry_remain_identical(setup):
    strategy,features,candle = setup
    features.update(ema_fast=2594.0,momentum_score=-0.5)
    strategy.compute(features,candle)
    result = advance(setup,ema_fast=2595.0,momentum_score=-0.5)
    assert result.signal == "BUY"
    assert result.confidence == pytest.approx(0.7)
    assert (result.entry,result.sl,result.tp) == (2600.0,2597.0,2604.5)


def test_momentum_bonus_is_extension_evidence_and_excess_scaling_is_continuous(setup):
    strategy,features,candle = setup
    strategy.compute(features,candle)
    # Spread 2.25: excess .75 produces .075, not a full-unit step.
    result = advance(setup,ema_fast=2604.5,momentum_score=-0.5)
    assert result.signal == "SELL"
    assert result.confidence == pytest.approx(0.625)


def test_atr_growth_can_contract_the_ratio_with_unchanged_emas(setup):
    strategy,features,candle = setup
    strategy.compute(features,candle)
    result = advance(setup,ema_fast=2606.0,atr_relative=2.4/2600.0)
    assert result.signal == "SELL"
    assert strategy._prev_spread == 2.5


def test_gap_rejects_then_seeds_the_next_contiguous_observation(setup):
    strategy,features,candle = setup
    strategy.compute(features,candle)
    gap = strategy.compute({**features,"ema_fast":2605.0},{**candle,"timestamp":"2026-01-02T11:00:00Z"})
    assert gap.reason == "NONCONTIGUOUS_BAR"
    assert strategy._prev_spread == 2.5
    result = strategy.compute({**features,"ema_fast":2604.0},{**candle,"timestamp":"2026-01-02T11:15:00Z"})
    assert result.signal == "SELL"


def test_exact_entry_boundary_does_not_signal(setup):
    strategy,features,candle = setup
    strategy.compute(features,candle)
    assert advance(setup,ema_fast=2603.0).reason == "NO_ELIGIBLE_CONTRACTION"


def test_invalid_bar_does_not_advance_state(setup):
    strategy,features,candle = setup
    strategy.compute(features,candle)
    rejected = advance(setup,atr_relative=0.0)
    assert rejected.reason == "INVALID_PRICE_ATR_OR_EMA"
    assert strategy._prev_spread == 3.0
    assert strategy._prev_ts == candle["timestamp"]


def test_late_input_exception_retains_existing_state_update_order(setup):
    strategy,features,candle = setup
    strategy.compute(features,candle)
    missing={**features,"ema_fast":2605.0}; missing.pop("rsi_14")
    with pytest.raises(MissingStrategyInput,match="rsi_14"):
        strategy.compute(missing,{**candle,"timestamp":"2026-01-02T10:15:00Z"})
    assert strategy._prev_spread == 2.5
