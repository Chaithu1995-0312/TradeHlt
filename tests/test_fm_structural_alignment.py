"""Independent semantic expectations; historical output parity is not a gate."""
from datetime import datetime, timezone, timedelta
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from features.formula_registry import compute_derived, load_ontology, validate_registry
from features.registry.semantic_contracts import iter_identities, resolve_identity
from features import candle_math
from features.derived_math import displacement_retrace_signed, momentum_score_atr
from features.mt5_measurements import bind_terminal_snapshot, TerminalClockProfile
from features.reward_bracket import reward_risk_clears


def test_union_identity_contracts_are_unique_and_complete():
    ont = load_ontology()
    rows = list(iter_identities(ont))
    assert len({s['id'] for _, _, s in rows}) == len(rows)
    assert validate_registry(ont) == []
    byid = {s['id']: (name, s) for _, name, s in rows}
    assert byid['FM-149'][0] == 'pdh_level'
    assert byid['FM-247'][0] == 'engine_price_pnl'
    assert byid['FM-089'][1]['version'] == 2
    assert byid['FM-089'][1]['measurement_basis']['native_field'] == 'MqlRates.tick_volume'
    assert all(s['economic_validation'] == 'NOT_ESTABLISHED' for _, _, s in rows)


def test_historical_ambiguous_ids_need_origin():
    with pytest.raises(ValueError, match='AMBIGUOUS'):
        resolve_identity('FM-149')
    assert resolve_identity('FM-149', origin='EPIC-85-integration') == 'FM-247'
    assert resolve_identity('FM-149', origin='CURRENT') == 'FM-149'


@pytest.mark.parametrize('retest,expected',[(110,0),(105,.5),(100,1),(95,1.5),(115,-.5)])
def test_giveback_semantics_in_both_directions(retest, expected):
    assert displacement_retrace_signed(retest, 100, 110) == expected
    assert displacement_retrace_signed(200-retest, 100, 90) == expected


def test_zero_body_giveback_is_unavailable():
    assert math.isnan(displacement_retrace_signed(100,100,100))


def test_price_unit_conversion_does_not_change_momentum():
    assert momentum_score_atr(2,.03,100) == pytest.approx(2/3)
    assert momentum_score_atr(200,.03,10000) == pytest.approx(2/3)


def test_geometry_and_singular_compositions():
    assert candle_math.body_size(100,110)==10
    assert candle_math.upper_wick(100,112,110)==2
    assert candle_math.lower_wick(100,98,110)==2
    assert math.isnan(candle_math.body_ratio(100,100,100,100))
    assert math.isnan(candle_math.body_to_total_wick_ratio(100,110,100,110))


def test_raw_distance_is_direct_and_does_not_saturate():
    parent = [SimpleNamespace(high=100, low=90)]
    x = compute_derived('pdh_distance_direct_atr', close=110, d1_parent_history=parent, atr=1)
    y = compute_derived('pdh_distance_direct_atr', close=120, d1_parent_history=parent, atr=1)
    assert (x,y)==(-10,-20)
    assert math.isnan(compute_derived('pdh_distance_direct_atr', close=110,d1_parent_history=[],atr=1))


@pytest.mark.parametrize('direction', [1,-1])
def test_wrong_side_bracket_cannot_pass_magnitude_ratio(direction):
    assert not reward_risk_clears(100,100-10*direction,100-30*direction,3,direction)
    assert reward_risk_clears(100,100-10*direction,100+30*direction,3,direction)
    assert not reward_risk_clears(100,90,float('nan'),3)


def _terminal(*, future=False):
    now=datetime(2026,11,2,tzinfo=timezone.utc)
    ms=int((now+timedelta(hours=2 if future else 0)).timestamp()*1000)
    tick=dict(time=ms//1000,time_msc=ms,bid=100.,ask=100.4,last=0.,volume=0,volume_real=0.,flags=2)
    info=dict(chart_mode=0,point=.01,spread=40,trade_tick_size=.01,trade_contract_size=100,
              volume_min=.01,volume_max=10,volume_step=.01,trade_calc_mode=0,currency_profit='USD')
    bar=dict(time=ms//1000-900,open=100,high=101,low=99,close=100,tick_volume=100,real_volume=0,spread=40)
    return bind_terminal_snapshot(tick,info,symbol='XAUUSD',server='synthetic_test',received_at=now,
                                  sequence=1,max_quote_age_seconds=10,max_future_skew_seconds=1,
                                  bar=bar,bar_closed=True, bar_period_seconds=900,
                                  clock_profile=TerminalClockProfile("synthetic-utc", "synthetic_test", "MqlTick.time_msc", "UTC", now-timedelta(days=1), now+timedelta(days=1), "synthetic UTC fixture"),
                                  bar_clock_profile=TerminalClockProfile("synthetic-bars-utc", "synthetic_test", "MqlRates.time", "UTC", now-timedelta(days=1), now+timedelta(days=1), "synthetic UTC fixture"))


def test_terminal_bar_count_is_not_deal_size_or_real_volume():
    r=_terminal(); byname={x['field']:x for x in r['records'].values()}
    assert byname['bar_tick_count']['value']==100
    assert byname['bar_tick_count']['fm_id']=='FM-089'
    assert byname['last_deal_volume_integer']['value']==0
    assert not byname['last_deal_volume_integer']['valid']
    assert not byname['bar_trade_volume']['valid']
    assert byname['spread_price']['value']==pytest.approx(.4)
    assert byname['spread_points_derived']['value']==pytest.approx(40)
    assert not r['trade_increment_inferred']


def test_future_terminal_clock_does_not_become_fresh():
    r=_terminal(future=True)
    assert r['quote_status']=='CLOCK_CONFLICT'
    assert r['raw_tick_age_seconds']==-7200
    assert not next(x for x in r['records'].values() if x['field']=='bid')['valid']


def test_percentiles_require_causal_full_window_and_ignore_future():
    from features.magnitude_states import MagnitudeStateEncoder
    e=MagnitudeStateEncoder();values=[1.,2.,3.,1000.]
    assert e.continuous_to_code('atr_magnitude',3,series=values) is None
    a=e.continuous_to_code('atr_magnitude',3,series=values,as_of_index=2,window=3)
    b=e.continuous_to_code('atr_magnitude',3,series=[1.,2.,3.,-1000.],as_of_index=2,window=3)
    assert a==b and a is not None
    assert e.continuous_to_code('atr_magnitude',2,series=values,as_of_index=1,window=3) is None


@pytest.mark.parametrize('side',[1,-1])
@pytest.mark.parametrize('fraction,expected',[(.5,7.5),(.3,6.5)])
def test_stopped_runner_contributes_actual_partial_fraction(side,fraction,expected):
    from config_layer.crt_engine_v2 import Trade,Direction
    from tests.helpers.crt_config import execution_engine_for_test
    ex=execution_engine_for_test(tp1_partial=True)
    t=Trade('fixture',Direction.LONG if side==1 else Direction.SHORT,
            100,100-side*10,100+side*10,100+side*20,status='OPEN',partial_fraction=fraction)
    ex.update_trade(t,100+side*10)
    assert t.original_risk_distance==10
    assert t.sl_price==100+side*5
    ex.update_trade(t,t.sl_price)
    assert t.pnl==pytest.approx(expected)
    before=t.pnl
    assert ex.update_trade(t,t.sl_price)=='UNCHANGED'
    assert t.pnl==before


def test_tp2_only_never_books_tp1():
    from config_layer.crt_engine_v2 import Trade,Direction
    from tests.helpers.crt_config import execution_engine_for_test
    ex=execution_engine_for_test(tp1_partial=False)
    t=Trade('fixture',Direction.LONG,100,90,110,120,status='OPEN')
    ex.update_trade(t,110)
    assert t.sl_price==90 and t.pnl==0
    ex.update_trade(t,120)
    assert t.pnl==20


def test_invalid_score_override_cannot_increase_risk():
    from config_layer.crt_engine_v2 import RiskScore
    with pytest.raises(ValueError,match='override'):
        _=RiskScore(sweep_score=0,breakout_score=0,retest_score=0,time_score=0,decay_factor=1,score_override=1.5).final


def test_sma_rsi_flat_and_all_gain_cases():
    import numpy as np
    import pandas as pd
    from features.feature_pipeline import FeaturePipeline
    from features.market_calendar import UTC_CALENDAR
    for closes,expected in [(np.ones(25)*100,50),(np.arange(25)+100,100),(200-np.arange(25),0)]:
        frame=pd.DataFrame(dict(timestamp=pd.date_range('2026-01-01',periods=25,freq='15min'),
                                open=closes,high=closes+1,low=closes-1,close=closes,volume=1))
        p=FeaturePipeline(frame,calendar=UTC_CALENDAR)
        p.compute_indicators()
        assert p.df.rsi_14.iloc[-1]==expected


def test_all_52_parameter_roles_have_typed_domains_and_order_constraints():
    from config_layer.semantic_parameters import contracts, validate_values
    values={name:spec['declared_value'] for name,spec in contracts()['parameters'].items()}
    assert len(values)==52
    validate_values(values)
    for name in values:
        with pytest.raises(ValueError):
            validate_values({name:float('nan')},complete=False)
    with pytest.raises(ValueError):
        validate_values({'telemetry.dwell.minimum_sample':1.5},complete=False)
    with pytest.raises(ValueError):
        validate_values({'planner.intent.pullback.lower':.7,'planner.intent.pullback.upper':.3},complete=False)


def test_positive_generic_volume_does_not_certify_native_mt5_tick_count():
    import pandas as pd
    from features.feature_pipeline import FeaturePipeline
    from features.market_calendar import UTC_CALENDAR
    frame=pd.DataFrame(dict(timestamp=pd.date_range('2026-01-01',periods=40,freq='15min'),
                            open=100.,high=101.,low=99.,close=100.,volume=10.))
    unknown=FeaturePipeline(frame.copy(),calendar=UTC_CALENDAR);unknown.compute_volume_features()
    assert not unknown.df.volume_ratio_valid.iloc[-1]
    frame.attrs.update(volume_basis='MT5_BAR_TICK_COUNT',source_binding_verified=True)
    bound=FeaturePipeline(frame,calendar=UTC_CALENDAR);bound.compute_volume_features()
    assert bound.df.volume_ratio_valid.iloc[-1] and bound.df.volume_ratio.iloc[-1]==1


def test_sweep_score_uses_founding_reference_when_active_range_changes():
    from config_layer.crt_engine_v2 import SweepEvent,Direction,UltronRiskEngine
    from tests.helpers.crt_config import crt_config_for_test
    score=UltronRiskEngine(crt_config_for_test())
    event=SweepEvent(Direction.SHORT,112,SimpleNamespace(),founding_reference=110,founding_range_size=20)
    assert score.score_sweep(event,SimpleNamespace(h_ref=200,l_ref=100,size=100))==pytest.approx(.5)
    with pytest.raises(ValueError,match='founding'):
        score.score_sweep(SweepEvent(Direction.SHORT,112,SimpleNamespace()),SimpleNamespace())


def test_breakout_quality_uses_full_bar_range_not_total_wicks():
    from config_layer.crt_engine_v2 import Candle,UltronRiskEngine
    from tests.helpers.crt_config import crt_config_for_test
    score=UltronRiskEngine(crt_config_for_test())
    candle=Candle(datetime(2026,1,1),100,112,98,110,0,index=0)
    assert score.score_breakout(candle,7)==pytest.approx(.5*(10/14)+.5*(2/3))
    with pytest.raises(ValueError):score.score_breakout(candle,float('nan'))


def test_counterfactual_missing_htf_window_is_unavailable():
    from config_layer.crt_engine_v2 import TelemetryCollector
    t=TelemetryCollector()
    t.on_reset('DISPLACEMENT','HTF rollover',10,displacement_age_candles=3,ema_aligned=True,
               remaining_htf_candles=2,direction_consistent=True,candle_ts=None,shadow_used=False,candidate_age_at_entry=0)
    r=next(x for x in t.flush() if x['kind']=='RESET_ATTRIBUTED')
    assert r['counterfactual_status']=='HTF_WINDOW_UNAVAILABLE'
    assert r['would_expand_score'] is None and r['would_expand'] is None


def test_dwell_includes_zero_and_separates_censored_observation():
    from config_layer.crt_engine_v2 import TelemetryCollector
    t=TelemetryCollector()
    t._expansion_records=[dict(duration_candles=0,ended_by='retest'),dict(duration_candles=100,ended_by='eof')]
    s=t.flush()[0]['expansion_dwell_stats']
    assert s['count']==1 and s['mean']==0 and s['total_observations']==2 and s['censored_count']==1
    assert s['p90'] is None and s['sample_status']=='INSUFFICIENT_SAMPLE'
