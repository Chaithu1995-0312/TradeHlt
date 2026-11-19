"""Readiness must exclude warmup without hiding invalid later observations."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from config_layer.production_config import get_prod_section
from features.feature_pipeline import FeaturePipeline, required_warmup_rows
from features.feature_schema import CANONICAL_FEATURES
from features.market_calendar import UTC_CALENDAR
from features.resolver_supply import ResolverSupplyError, build_supply_rows, plan_supply
from features import strategy_context
from strategies.base_strategy import BaseStrategy, MissingStrategyInput


def _frame_pipeline(tail=8):
    cfg = dict(get_prod_section('feature_pipeline'))
    warmup = required_warmup_rows(cfg)
    frame = pd.DataFrame({name: np.ones(warmup + tail) for name in CANONICAL_FEATURES})
    frame['timestamp'] = pd.date_range('2026-01-01', periods=len(frame), freq='15min')
    frame.loc[:warmup - 1, 'atr_relative'] = np.nan
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline.df, pipeline._fp_cfg = frame, cfg
    return pipeline, warmup


def test_only_derived_prefix_is_excluded_and_history_is_unchanged():
    pipeline, warmup = _frame_pipeline()
    original = pipeline.df
    expected_times = original['timestamp'].iloc[warmup:].tolist()
    frame = pipeline.finalize()
    assert frame['timestamp'].tolist() == expected_times
    assert len(original) == warmup + 8
    assert original['atr_relative'].iloc[:warmup].isna().all()


@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_later_invalid_row_is_refused_without_compressing_time(value):
    pipeline, warmup = _frame_pipeline()
    pipeline.df.loc[warmup + 3, 'body_ratio'] = value
    with pytest.raises(ValueError, match='after warmup.*body_ratio'):
        pipeline.finalize()
    assert len(pipeline.df) == warmup + 8
    assert pipeline.df.loc[warmup + 4, 'timestamp'] - pipeline.df.loc[warmup + 2, 'timestamp'] == pd.Timedelta('30min')


def test_unavailable_optional_reference_does_not_remove_an_observation():
    pipeline, _ = _frame_pipeline()
    pipeline.df['pdh_level'] = np.nan
    assert len(pipeline.finalize()) == 8


def test_warmup_covers_longer_dependency_windows():
    cfg = dict(get_prod_section('feature_pipeline'))
    assert required_warmup_rows({**cfg, 'rsi_period': 200}) >= 200
    assert required_warmup_rows({**cfg, 'atr_period': 180}) >= 180
    assert required_warmup_rows({**cfg, 'volume_ma_window': 150}) >= 149


def test_float32_overflow_is_not_a_finite_model_input():
    pipeline, warmup = _frame_pipeline()
    pipeline.df = pipeline.df.iloc[warmup:].copy()
    pipeline.df['close'] = 1e100
    with pytest.raises(ValueError, match='nonfinite'):
        pipeline.build_feature_vector()


@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_strategy_strict_read_rejects_nonfinite_values(value):
    with pytest.raises(MissingStrategyInput, match='body_ratio'):
        BaseStrategy._x({'body_ratio': value}, 'body_ratio')
    assert BaseStrategy._x({'body_ratio': 0}, 'body_ratio') == 0


@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_missing_context_side_is_not_fabricated_as_no_zone(value):
    assert strategy_context._context_value('side', value) is None
    assert strategy_context._context_value('price', value) is None
    assert strategy_context._context_value('side', 0) == 0


@pytest.mark.parametrize('column', ['body_ratio', 'needed_flag'])
@pytest.mark.parametrize('value', [np.nan, np.inf, 'not_numeric'])
def test_resolver_supply_refuses_invalid_canonical_and_extra_values(column, value):
    frame = pd.DataFrame({name: [1.] for name in CANONICAL_FEATURES})
    frame.attrs['semantic_contract'] = {'identity_scope':'CURRENT','normalization_basis':'atr_absolute',
                                        'sweep_semantics':'e01_lifecycle'}
    frame['needed_flag'] = [0.]
    vectors = frame[list(CANONICAL_FEATURES)].to_numpy(dtype=object).copy()
    if column in CANONICAL_FEATURES:
        vectors[0, list(CANONICAL_FEATURES).index(column)] = value
    else:
        frame[column] = [value]
    resolver = SimpleNamespace(required_when_features={'needed_flag'}, waived_when_features=set())
    with pytest.raises(ResolverSupplyError, match=column):
        build_supply_rows(frame, vectors, plan_supply(resolver, frame.columns))


def test_missing_sweep_dependency_cannot_substitute_a_retest_event():
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = dict(get_prod_section('feature_pipeline'))
    pipeline.df = pd.DataFrame(dict(atr_relative=[.01], close=[100.], high=[101.], low=[99.],
        body_size=[1.], ema_fast=[99.], retest_flag=[1],
        structure_break_event=[0], structure_break_level=[np.nan]))
    with pytest.raises(ValueError, match='liquidity_sweep dependency'):
        pipeline.compute_canonical_temporal_features()


def test_volume_warmup_does_not_seed_the_adaptive_rule_with_neutral_ratios():
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = {**get_prod_section('feature_pipeline'), 'volume_ma_window': 3,
                       'volume_spike_adaptive_window': 5, 'volume_spike_min_samples': 3}
    pipeline.df = pd.DataFrame({'volume': [1., 2., 3., 4., 10., 0.], 'high': [2.]*6, 'low': [1.]*6})
    pipeline.compute_volume_features()
    assert pipeline.df['volume_ratio'].iloc[:2].isna().all()
    assert 'volume_spike' not in pipeline.df
    pipeline.promote_volume_spike()
    assert pipeline.df['volume_spike'].iloc[:4].isna().all()
    assert pipeline.df['volume_spike'].iloc[4] == 1
    assert pipeline.df['volume_spike'].iloc[5] == 0


def test_zero_volume_is_not_neutral_participation():
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = dict(get_prod_section('feature_pipeline'))
    pipeline.df = pd.DataFrame({'volume': np.zeros(100), 'high': np.ones(100)*2, 'low': np.ones(100)})
    pipeline.compute_volume_features()
    pipeline.promote_volume_spike()
    assert pipeline.df['volume_ratio'].isna().all()
    assert pipeline.df['volume_spike'].isna().all()
    assert pipeline.df['volume'].eq(0).all()


@pytest.mark.parametrize('flag', [np.nan, np.inf, -.5, .5, 2.])
def test_unknown_or_nonbinary_patterns_cannot_become_no_pattern(flag):
    from features.confirmation_state import LONG_ARM
    features = {name: 0. for name in LONG_ARM}
    features['hammer'] = flag
    with pytest.raises(ValueError, match='hammer'):
        strategy_context.pattern_evidence_score(features, 'BUY', {name: .8 for name in LONG_ARM})


@pytest.mark.parametrize('missing', [None, np.nan, np.inf])
def test_eligible_zone_with_missing_bounds_is_not_zero_proximity(missing):
    features = {f'{kind}_zone_side': 0 for kind in strategy_context.ZONE_KINDS}
    features.update(order_block_zone_side=1, order_block_zone_high=missing, order_block_zone_low=99.)
    assert strategy_context.zone_proximity(features, 'BUY', 100., 1., 1.) is None


def test_liquidity_without_a_reference_has_no_synthetic_distance_or_pressure():
    from features.causal_structure import causal_structure_series
    values = np.arange(10, dtype=float) + 100.
    series = causal_structure_series(values+1, values-1, values, np.full(10, .01),
                                    k=1, double_sweep_window=3, sweep_semantics='e01_lifecycle')
    assert np.isnan(series['liquidity_distance']).all()
    assert np.isnan(series['liquidity_proximity_score']).all()
    assert np.isnan(series['_last_swing_high_price']).all()


def test_range_proxy_ratio_is_not_one_before_its_reference_is_known():
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = {**get_prod_section('feature_pipeline'), 'volume_ma_window': 3}
    pipeline.df = pd.DataFrame({'volume': [1.]*5, 'high': [1., 1., 1., 3., 4.], 'low': [1.]*5})
    pipeline.compute_volume_features()
    assert pipeline.df['volume_range_proxy_ratio'].iloc[:3].isna().all()
    assert pipeline.df['volume_range_proxy_ratio'].iloc[3] == 3


@pytest.mark.parametrize('value', [0., -1., np.nan, np.inf])
def test_undefined_ratio_scalars_do_not_fabricate_neutral_observations(value):
    from features import derived_math as dm
    assert np.isnan(dm.retest_depth(100., 99., value))
    assert np.isnan(dm.volatility_ratio(102., 98., value, 100.))
    assert np.isnan(dm.displacement_atr_ratio(4., value))
    assert np.isnan(dm.disp_strength_atr_rescale(2., value))


def test_zero_displacement_has_no_numeric_retrace():
    from features import derived_math as dm
    assert np.isnan(dm.displacement_retrace(100., 100., 100.))


def test_missing_gaussian_implementation_does_not_invent_a_model_score(monkeypatch):
    import builtins
    from engines.scoring_engine import compute_gaussian_score
    original_import = builtins.__import__
    def unavailable(name, *args, **kwargs):
        if name == 'bitnet.zone_cosine_searcher':
            raise ImportError('required scorer unavailable')
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', unavailable)
    with pytest.raises(ImportError, match='required scorer unavailable'):
        compute_gaussian_score([.5], {})


def test_event_age_zero_requires_a_founding_event_on_that_bar():
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = dict(get_prod_section('feature_pipeline'))
    pipeline.df = pd.DataFrame(dict(atr_relative=[.01]*5, close=[100.]*5, high=[101.]*5,
        low=[99.]*5, body_size=[1.]*5, ema_fast=[99.]*5, retest_flag=[0]*5,
        structure_break_event=[0]*5, structure_break_level=[np.nan]*5,
        liquidity_sweep=[0, 0, 1, 0, 0]))
    pipeline.compute_canonical_temporal_features()
    age = pipeline.df['candles_since_sweep']
    assert age.iloc[:2].isna().all()
    assert age.iloc[2:].tolist() == [0., 1., 2.]
    assert pipeline.df['candles_since_sweep_valid'].tolist() == [False, False, True, True, True]


def test_scorer_refuses_unknown_event_age_instead_of_clamping_it_to_zero():
    from engines.scoring_engine import compute_scores
    for age in (np.nan, np.inf, -1):
        with pytest.raises(ValueError, match='candles_since_sweep'):
            compute_scores(.5, 1., .01, .5, age, True, False, score_weights=(.25,)*4)
    with pytest.raises(ValueError, match='score_weights'):
        compute_scores(.5, 1., .01, .5, 0, True, False)


@pytest.mark.parametrize('flag', [np.nan, np.inf, 2.])
def test_unavailable_sweep_flag_cannot_found_an_event(flag):
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = dict(get_prod_section('feature_pipeline'))
    pipeline.df = pd.DataFrame(dict(atr_relative=[.01], close=[100.], high=[101.], low=[99.],
        body_size=[1.], ema_fast=[99.], retest_flag=[0], structure_break_event=[0],
        structure_break_level=[np.nan], liquidity_sweep=[flag]))
    with pytest.raises(ValueError, match='no inferred founding'):
        pipeline.compute_canonical_temporal_features()


def test_scorer_does_not_treat_nan_as_a_true_event_flag():
    from engines.scoring_engine import compute_scores
    with pytest.raises(ValueError, match='sweep_detected'):
        compute_scores(.5, 1., .01, .5, 0, np.nan, False, score_weights=(.25,)*4)
