"""Independent admission/equation examples for CERT-01..15; no historical parity gate."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
import ast
import copy
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from features.mt5_measurements import TerminalClockProfile, bind_terminal_snapshot
from features.feature_states import FeatureStateEncoder
from features.feature_schema import CANONICAL_FEATURES
from features.strategy_context import terminal_quote_spread_fraction
from features.structural_target_context import ExactTargetPublisher, available_target_price
from strategies.base_strategy import BaseStrategy
from config_layer.crt_engine_v2 import RiskScore, EngineState, UltronRiskEngine, ConfirmationInputUnavailable
from tests.helpers.crt_config import crt_config_for_test

UTC = timezone.utc
START = datetime(2026,1,1,tzinfo=UTC)
END = datetime(2027,1,1,tzinfo=UTC)

def profile(server='synthetic', field='MqlTick.time_msc', basis='UTC'):
    return TerminalClockProfile('independent-fixture-v1', server, field, basis, START, END,
                                'synthetic UTC/native-field mapping fixture, not broker certification')

def packet(now=None, *, clock=True, bar=None, bar_profile=None, period=None):
    now = now or datetime(2026,11,3,5,tzinfo=UTC)
    ms = int(now.timestamp()*1000)
    return bind_terminal_snapshot(
        dict(time=ms//1000,time_msc=ms,bid=100.,ask=100.4,last=0.,volume=0,volume_real=0.,flags=2),
        dict(chart_mode=0,point=.01,spread=40,trade_tick_size=.01,trade_contract_size=100,
             volume_min=.1,volume_max=.37,volume_step=.1),
        symbol='XAUUSD',server='synthetic',received_at=now,sequence=7,
        max_quote_age_seconds=10,max_future_skew_seconds=0,
        clock_profile=profile() if clock else None, bar=bar,bar_closed=bool(bar),
        bar_clock_profile=bar_profile,bar_period_seconds=period)


@pytest.mark.parametrize('name', ['atr_magnitude','momentum_magnitude'])
def test_s15_transport_explicit_causal_window(name):
    assert BaseStrategy._magnitude_code(name,3.,[1.,2.,3.],as_of_index=2,window=3) == 2
    assert BaseStrategy._magnitude_code(name,3.,[1.,2.,3.,1000.],as_of_index=2,window=3) == 2
    assert BaseStrategy._magnitude_code(name,3.,[1.,2.,3.]) is None
    assert BaseStrategy._magnitude_code(name,3.,[1.,math.nan,3.],as_of_index=2,window=3) is None


def test_canonical_transport_uses_current_identity_without_aliasing_history():
    e=FeatureStateEncoder(); x={k:0. for k in CANONICAL_FEATURES}
    assert e.classify(x) == e.classify_vector([x[k] for k in CANONICAL_FEATURES])
    assert e.input_spec('liquidity_sweep').fm_id == 'FM-090'
    assert e.spec('liquidity_sweep').fm_id == 'FM-058'
    assert e.input_spec('sweep_detected').fm_id == 'FM-091'
    assert e.input_spec('double_sweep').fm_id == 'FM-092'
    assert e.spec('retest_flag_e01').fm_id == 'FM-094'


def test_resolver_consumes_qualified_e01_retest():
    from features.crt_state_resolver import CRTStateResolver
    r=CRTStateResolver(instrument='XAUUSD')
    assert 'retest_flag_e01' in r.required_when_features
    assert 'retest_flag' not in r.required_when_features
    x={k:0. for k in CANONICAL_FEATURES}
    x.update(retest_flag_e01=0,displacement_flag=0,rsi_state=0)
    assert isinstance(r.resolve(x), str)


def test_native_clock_unknown_is_refused_and_raw_preserved():
    p=packet(clock=False)
    assert p['quote_status']=='CLOCK_PROFILE_UNVERIFIED'
    assert p['normalized_tick_time_utc'] is None
    assert p['raw_tick']['time_msc'] > 0 and not p['records']['FM-262']['valid']


@pytest.mark.parametrize('stamp,hours', [('2026-01-15T12:00:00+00:00',2),
    ('2026-07-15T12:00:00+00:00',3),('2026-11-03T05:39:00+00:00',2),
    ('2026-03-08T06:59:59+00:00',2),('2026-03-08T07:00:00+00:00',3),
    ('2026-11-01T05:59:59+00:00',3),('2026-11-01T06:00:00+00:00',2)])
def test_declared_broker_clock_or_refusal_at_dst_ambiguity(stamp,hours):
    expected=datetime.fromisoformat(stamp)
    native=expected+timedelta(hours=hours)
    p=profile('ICMarketsSC-Demo',basis='ICMARKETS_SERVER_WALL_US_DST')
    # The overlap at the autumn transition has two possible UTC instants; refuse it.
    if stamp.startswith('2026-11-01T0'):
        with pytest.raises(ValueError,match='ambiguous'):
            p.normalize(int(native.timestamp()*1000),server=p.server,native_field=p.native_field)
    else:
        assert p.normalize(int(native.timestamp()*1000),server=p.server,native_field=p.native_field)==expected


@pytest.mark.parametrize('change', [dict(server='other'),dict(native_field='MqlRates.time'),
    dict(mapping_evidence=''),dict(valid_until_utc=START),dict(basis='INFER_FROM_RECEIPT')])
def test_unadmitted_clock_route_fails(change):
    p=replace(profile(),**change)
    with pytest.raises(ValueError):
        p.normalize(int(datetime(2026,11,3,tzinfo=UTC).timestamp()*1000),server='synthetic',native_field='MqlTick.time_msc')


def test_native_quote_envelope_and_expiry():
    now=datetime(2026,11,3,5,tzinfo=UTC); p=packet(now)
    assert terminal_quote_spread_fraction(p,symbol='XAUUSD',server='synthetic',decision_at=now,max_age_seconds=10)==pytest.approx(.4/100.2)
    assert terminal_quote_spread_fraction(p,symbol='XAUUSD',server='synthetic',decision_at=now+timedelta(seconds=11),max_age_seconds=10) is None
    assert terminal_quote_spread_fraction(p,symbol='EURUSD',server='synthetic',decision_at=now,max_age_seconds=10) is None
    assert terminal_quote_spread_fraction(dict(bid=100,ask=100.4),symbol='XAUUSD',server='synthetic',decision_at=now,max_age_seconds=10) is None


@pytest.mark.parametrize('key,value', [('definition_hash','wrong'),('definition_revision',999),
    ('origin','historical'),('valid',False),('sequence',8),('clock_profile_id',None),
    ('units','pips'),('measurement_profile','other'),('source_field','request.ask'),('field','price'),('value',100.5)])
def test_mismatched_quote_envelope_is_refused(key,value):
    now=datetime(2026,11,3,5,tzinfo=UTC);p=packet(now)
    p['records']['FM-263'][key]=value
    assert terminal_quote_spread_fraction(p,symbol='XAUUSD',server='synthetic',decision_at=now,max_age_seconds=10) is None


@pytest.mark.parametrize('key,value',[('sequence',99),('clock_profile_id','other'),
                                    ('received_at_utc','2026-11-03T05:00:01+00:00')])
def test_quote_cannot_join_records_from_another_source_packet(key,value):
    now=datetime(2026,11,3,5,tzinfo=UTC);p=packet(now);p[key]=value
    assert terminal_quote_spread_fraction(p,symbol='XAUUSD',server='synthetic',decision_at=now+timedelta(seconds=2),max_age_seconds=10) is None


def test_quote_time_equality_is_semantic_and_naive_receipt_is_refused():
    now=datetime(2026,11,3,5,tzinfo=UTC);p=packet(now)
    for key in ('normalized_time_utc','available_at'):
        p['records']['FM-263'][key]=p['records']['FM-263'][key].replace('+00:00','Z')
    assert terminal_quote_spread_fraction(p,symbol='XAUUSD',server='synthetic',decision_at=now,max_age_seconds=10)==pytest.approx(.4/100.2)
    p['received_at_utc']='2026-11-03T05:00:00'
    assert terminal_quote_spread_fraction(p,symbol='XAUUSD',server='synthetic',decision_at=now,max_age_seconds=10) is None


def test_bars_need_own_clock_period_and_completion():
    now=datetime(2026,11,3,5,tzinfo=UTC)
    bar=dict(time=int(now.timestamp())-900,open=100,high=101,low=99,close=100,tick_volume=4,real_volume=0,spread=40)
    p=packet(now,bar=bar)
    assert not p['records']['FM-089']['valid']
    p=packet(now,bar=bar,bar_profile=profile(field='MqlRates.time'),period=900)
    assert p['records']['FM-089']['valid']
    assert not p['records']['FM-271']['valid']
    p=packet(now,bar=bar,bar_profile=profile(field='MqlRates.time'),period=1800)
    assert p['records']['FM-089']['reason']=='BAR_NOT_CLOSED'


def test_partial_score_never_becomes_valid_through_override():
    for r in (RiskScore(),RiskScore(score_override=.9),RiskScore(sweep_score=0.,score_override=.9)):
        with pytest.raises(ValueError): _=r.final
    assert RiskScore(sweep_score=0,breakout_score=0,retest_score=0,time_score=0,decay_factor=1).final==0
    with pytest.raises(ConfirmationInputUnavailable):
        UltronRiskEngine(crt_config_for_test()).compute_score(EngineState())


def test_exact_target_packet_is_source_revision_and_observation_bound():
    now=pd.Timestamp('2026-11-03T05:00:00Z');out={}
    ExactTargetPublisher('XAUUSD','M15')._record(out,'pdh_level',110.,now-pd.Timedelta(days=1),now,'pdh_level')
    get=lambda f,ts=now: available_target_price(f,'pdh_level','pdh_level',ts,instrument='XAUUSD',timeframe='M15')
    assert get(out)==110
    assert get(out,now+pd.Timedelta(minutes=15)) is None
    for key in ('pdh_level_id','pdh_level_definition_hash','pdh_level_origin','pdh_level_instrument'):
        bad={**out,key:'wrong'}
        if key=='pdh_level_id': bad.pop(key)  # nonempty identity alone is insufficient
        assert get(bad) is None


def test_lot_cap_is_floored_after_cap():
    from core.position_sizing import size_trade_lots
    lots,reason=size_trade_lots(3000,100,1,1,.1,.1,.37)
    assert reason is None and lots == pytest.approx(.3)
    assert size_trade_lots(1,100,1,1,.1,.1,.37)[0] is None
    assert lots*100 <= 3000


@pytest.mark.parametrize('scale',[1.,1e-12,1e12])
def test_exact_sample_zscore_has_no_epsilon_and_refuses_flat_window(scale):
    from features.feature_pipeline import FeaturePipeline, NORMALIZE_TO_NEW_COL
    p=object.__new__(FeaturePipeline);p._fp_cfg={'zscore_window':3}
    p.df=pd.DataFrame({k:np.array([1.,2.,3.,3.,3.])*scale for k in NORMALIZE_TO_NEW_COL})
    p.compute_normalization()
    for col in NORMALIZE_TO_NEW_COL.values():
        assert p.df[col].iloc[2]==pytest.approx(1.)
        assert np.isnan(p.df[col].iloc[0]) and np.isnan(p.df[col].iloc[4])


def test_governance_census_is_parseable():
    p=Path(__file__).resolve().parents[1]/'scripts/governance/crt_config_construction_census.py'
    ast.parse(p.read_text(encoding='utf8'))


def test_displacement_policy_is_injected_at_its_owner(monkeypatch):
    import config_layer.crt_engine_v2 as mod
    now=datetime(2026,11,3,5,tzinfo=UTC)
    c=mod.Candle(now,100,103,99,102)
    s=EngineState(direction=mod.Direction.LONG,atr_abs=2,ema_fast_val=102,ema_slow_val=101,
                  active_range=NS(h_ref=110.,l_ref=90.,size=20.),
                  displacement_candle=mod.Candle(now,100,105,99,104))
    e=UltronRiskEngine(crt_config_for_test(conf_weights=(0.,0.,0.,1.),weak_link_weight=0.,conf_floor=0.))
    assert e.compute_soft_confirmation(c,s)==pytest.approx(1.)
    original=mod._policy
    monkeypatch.setattr(mod,'_policy',lambda key:4. if key=='engine.confirmation.displacement_scale' else original(key))
    assert e.compute_soft_confirmation(c,s)==pytest.approx(.5)


@pytest.mark.parametrize('role', ['engine.trade.default_risk','engine.trade.risk_cap',
                                'engine.trade.risk_floor','engine.trade.risk_gain'])
def test_retired_default_risk_roles_cannot_be_injected(role):
    from config_layer.semantic_parameters import policy
    with pytest.raises(ValueError,match='retired'): policy(role)


def test_build_refuses_missing_score_policy_and_invalid_warmup():
    from config_layer.crt_engine_v2 import Candle,Direction
    from tests.helpers.crt_config import execution_engine_for_test
    now=datetime(2026,11,3,5,tzinfo=UTC)
    c=Candle(now,100,103,99,102)
    s=EngineState(direction=Direction.LONG,atr_abs=2.,active_range=NS(h_ref=110.,l_ref=90.,size=20.),
                  sweep_event=NS(price=95.),retest_candle=c,displacement_candle=Candle(now,100,105,95,104),
                  cached_features={'sweep_detected':0.,'double_sweep':0.,'displacement_retrace':.5,
                    'candles_since_sweep':1.,'momentum_score':1.,'body_ratio':.8,'displacement_atr_ratio':2.})
    ex=execution_engine_for_test()
    assert ex.build_trade(s,NS(resolve_risk_pct=lambda x:.01)) is None
    assert ex.last_build_attempt.reason=='RISK_SCORE_OR_POLICY_UNAVAILABLE'
    s.risk_score=RiskScore(sweep_score=.9,breakout_score=.9,retest_score=.9,time_score=.9,decay_factor=1.)
    assert ex.build_trade(s,None) is None
    # 2026-11-04 (user: "follow account C"): risk is the selected account's fixed fraction,
    # not the score band, so the band lambda's .01 no longer reaches the trade.
    from config_layer.production_config import get_prod_section
    from core.position_sizing import AccountRules
    account = AccountRules.from_capital_management(get_prod_section("capital_management"),
                                                   consumer="test")
    assert ex.build_trade(s,NS(resolve_risk_pct=lambda x:.01)).risk_pct==account.max_sl_fraction_of_capital
    s.atr_abs=math.nan
    assert ex.build_trade(s,NS(resolve_risk_pct=lambda x:.01)) is None


def test_missing_construction_risk_cannot_be_opened():
    from config_layer.crt_engine_v2 import Trade,Direction
    from tests.helpers.crt_config import execution_engine_for_test
    ex=execution_engine_for_test();t=Trade('fixture',Direction.LONG,100,90,110,120)
    with pytest.raises(ValueError,match='admitted'): ex.open_trade(t,START)
    assert t.status=='PENDING' and t.opened_at is None
    t.risk_pct=.01
    ex.open_trade(t,START)
    assert t.status=='OPEN'
