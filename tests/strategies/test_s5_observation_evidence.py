"""S5 bar identity/veto evidence and retained grid/zone/volatility policy."""
from datetime import datetime, timezone

import pytest

from features.strategy_context import ZONE_KINDS
from strategies.base_strategy import MissingStrategyInput
from strategies.s05_grid import S05Grid
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg = dict(n_levels=5, proximity_atr_mult=0.4, sl_atr_mult=0.8,
               tp_rr_ratio=1.2, min_confidence=0.5, min_range_atr=3.0,
               block_volatility_regime=2, min_grid_step_atr=0.5,
               base_confidence=0.5, zone_proximity_threshold=0.6, zone_step=0.1,
               low_volume_ratio=0.9, low_volume_step=0.1, rejection_step=0.1)
    strategy = S05Grid("XAUUSD", "M15", config=cfg)
    monkeypatch.setattr(strategy,"_get_lot_size",lambda *a: 0.01)
    monkeypatch.setattr(strategy,"_calc_sl_inr",lambda *args:1.0)
    monkeypatch.setattr(strategy,"_calc_tp_inr",lambda *args:1.2)
    features = dict(last_swing_low_price=2600.0,last_swing_high_price=2650.0,
                    atr_relative=2.0/2600.0,volume_ratio=1.0,volatility_regime=0.0,
                    pin_lower=0.0,hammer=0.0,pin_upper=0.0,shooting_star=0.0,
                    trend_bias=-1.0,**{k+"_zone_side":0.0 for k in ZONE_KINDS})
    candle = dict(close=2600.0,timestamp="2026-01-02T10:00:00Z")
    return strategy,features,candle


@pytest.mark.parametrize("timestamp,expected",[
    ("2026-01-02T10:00:00Z","2026-01-02T10:00:00+00:00"),
    ("2026-01-02T15:30:00+05:30","2026-01-02T10:00:00+00:00"),
    (datetime(2026,1,2,10),"2026-01-02T10:00:00+00:00"),
    (datetime(2026,1,2,10,tzinfo=timezone.utc),"2026-01-02T10:00:00+00:00"),
    (None,""),("bad-time","")])
def test_supplied_time_or_explicit_absence(setup,timestamp,expected):
    strategy,features,candle=setup
    result=strategy.compute(features,{**candle,"timestamp":timestamp})
    assert result.signal=="BUY"
    assert result.ts==expected
    assert result.reason==""


def test_missing_time_does_not_change_legacy_decision(setup):
    strategy,features,candle=setup
    candle.pop("timestamp")
    result=strategy.compute(features,candle)
    assert result.signal=="BUY" and result.ts==""


@pytest.mark.parametrize("cause,reason",[
    ("swing","MISSING_SWING_CONTEXT"),
    ("invalid","INVALID_PRICE_ATR_OR_RANGE"),
    ("range","RANGE_BELOW_MINIMUM"),
    ("step","GRID_STEP_BELOW_MINIMUM"),
    ("distance","NO_NEARBY_GRID_LEVEL"),
    ("zone","MISSING_ZONE_CONTEXT"),
    ("volatility","VOLATILITY_BLOCKED"),
    ("confidence","CONFIDENCE_BELOW_MINIMUM"),
    ("sizing","SIZING_REJECTED")])
def test_veto_evidence_survives_json_and_saved_audit(setup,monkeypatch,cause,reason):
    strategy,features,candle=setup
    if cause=="swing": features.pop("last_swing_high_price")
    elif cause=="invalid": features["last_swing_high_price"]=2600.0
    elif cause=="range": features["last_swing_high_price"]=2604.0
    elif cause=="step": strategy._cfg_s5={**strategy._cfg_s5,"n_levels":100}
    elif cause=="distance": candle["close"]=2605.0
    elif cause=="zone": features.pop("order_block_zone_side")
    elif cause=="volatility": features["volatility_regime"]=2.0
    elif cause=="confidence": strategy._cfg_s5={**strategy._cfg_s5,"min_confidence":0.9}
    else: monkeypatch.setattr(strategy,"_get_lot_size",lambda *a: 0.0)
    result=strategy.compute(features,candle)
    assert result.signal=="NO_TRADE" and result.reason==reason
    assert result.ts=="2026-01-02T10:00:00+00:00"
    restored=StrategyResult.from_dict(result.to_dict())
    assert (restored.ts,restored.reason)==(result.ts,reason)
    assert reason in result.to_json()
    aggregate=OrchestratorResult(signal="NO_TRADE",confidence=0.0,score=0.0,
        active_count=1,signal_count=0,agree_count=0,agreement_ratio=0.0,
        top_result=None,all_results=[result],pair="XAUUSD",timeframe="M15",elapsed_ms=0.0)
    audit=_build_audit_record(aggregate)["strategies"]["S5"]
    assert (audit["ts"],audit["reason"])==(result.ts,reason)


def test_no_eligible_zones_and_opposite_trend_still_allow_base_buy(setup):
    strategy,features,candle=setup
    result=strategy.compute(features,candle)
    assert (result.signal,result.intent,result.regime)==("BUY","PULLBACK","RANGING")
    assert result.score==result.confidence==0.5
    assert (result.entry,result.sl,result.tp)==pytest.approx((2600.0,2598.4,2601.92))


def test_sell_geometry_and_opposite_trend_policy_are_retained(setup):
    strategy,features,candle=setup
    features.update(atr_relative=2.0/2650.0,trend_bias=1.0)
    candle["close"]=2650.0
    result=strategy.compute(features,candle)
    assert result.signal=="SELL"
    assert result.score==result.confidence==0.5
    assert (result.entry,result.sl,result.tp)==pytest.approx((2650.0,2651.6,2648.08))


def test_directional_zone_support_changes_bonus_not_eligibility(setup):
    strategy,features,candle=setup
    zone=dict(order_block_zone_low=2599.0,order_block_zone_high=2601.0)
    supporting=strategy.compute({**features,**zone,"order_block_zone_side":1.0},candle)
    opposite=strategy.compute({**features,**zone,"order_block_zone_side":-1.0},candle)
    assert supporting.signal==opposite.signal=="BUY"
    assert supporting.confidence==supporting.score==pytest.approx(0.6)
    assert opposite.confidence==opposite.score==0.5


def test_confidence_bonuses_and_score_alias_are_retained(setup):
    strategy,features,candle=setup
    features.update(order_block_zone_side=1.0,order_block_zone_low=2599.0,
                    order_block_zone_high=2601.0,volume_ratio=0.5,hammer=1.0)
    result=strategy.compute(features,candle)
    assert result.signal=="BUY"
    assert result.score==result.confidence==pytest.approx(0.8)


def test_interval_endpoints_exact_ties_and_midpoint_policy(setup):
    strategy,_,_=setup
    assert strategy._nearest_grid_level(2600.0,2600.0,10.0,5,0.8)==(2600.0,"BUY")
    assert strategy._nearest_grid_level(2650.0,2600.0,10.0,5,0.8)==(2650.0,"SELL")
    assert strategy._nearest_grid_level(2602.5,2600.0,1.0,5,0.6)==(2602.0,"BUY")
    assert strategy._nearest_grid_level(2602.0,2600.0,1.0,4,0.6)==(2602.0,"BUY")


def test_grid_proximity_boundary_remains_inclusive(setup):
    strategy,_,_=setup
    assert strategy._nearest_grid_level(2600.5,2600.0,10.0,5,0.5)==(2600.0,"BUY")
    assert strategy._nearest_grid_level(2600.5001,2600.0,10.0,5,0.5)==(None,None)


def test_persistent_conditions_are_not_silently_deduplicated(setup):
    strategy,features,candle=setup
    first=strategy.compute(features,candle)
    second=strategy.compute(features,{**candle,"timestamp":"2026-01-02T10:15:00Z"})
    assert first.signal==second.signal=="BUY"
    assert first.ts!=second.ts


def test_missing_numeric_input_keeps_exception_semantics(setup):
    strategy,features,candle=setup
    features.pop("volume_ratio")
    with pytest.raises(MissingStrategyInput,match="volume_ratio"):
        strategy.compute(features,candle)


def test_missing_pattern_input_is_not_assumed_false(setup):
    strategy,features,candle=setup
    features.pop("hammer")
    with pytest.raises(KeyError,match="hammer"):
        strategy.compute(features,candle)
