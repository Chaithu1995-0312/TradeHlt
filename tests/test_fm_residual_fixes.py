"""Independent contracts for CR-01..CR-04; no terminal or order submission."""
from dataclasses import replace
from datetime import datetime, time
import json
from types import SimpleNamespace as NS

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, EngineState, StateMachine, UltronRiskEngine
from tests.helpers.crt_config import crt_config_for_test


@pytest.fixture
def gate():
    from tests.test_ultron_risk_gate import _mk
    g = _mk()
    g.is_tripped = lambda: False
    # The finite-input boundary must reject before an automatic risk latch is touched.
    def no_persistence(*args, **kwargs):
        pytest.fail('invalid input must not mutate persisted safety state')
    g._save_ks_state = no_persistence
    return g


@pytest.mark.parametrize('field', ['account_balance', 'total_open_risk_pct', 'daily_loss_pct',
                                  'trades_today', 'open_positions'])
@pytest.mark.parametrize('bad', [float('nan'), float('inf'), -float('inf'), None, True, 'unknown', -1])
def test_cr01_invalid_portfolio_measurement_rejects(gate, field, bad):
    from tests.test_ultron_risk_gate import _trade, _portfolio
    out = gate.evaluate(_trade(), _portfolio(**{field: bad}))
    assert out['decision'] == 'reject'
    assert field in out['risk_reason']


@pytest.mark.parametrize('field', ['trades_today', 'open_positions'])
def test_cr01_counts_are_integral(gate, field):
    from tests.test_ultron_risk_gate import _trade, _portfolio
    out = gate.evaluate(_trade(), _portfolio(**{field: 1.5}))
    assert out['decision'] == 'reject' and field in out['risk_reason']


@pytest.mark.parametrize('side', [Direction.LONG, Direction.SHORT])
@pytest.mark.parametrize('reason', ['BACKTEST_END', 'GAP_RESET_CLOSE'])
@pytest.mark.parametrize('fraction', [0., .25, .5, .75])
def test_cr02_forced_close_preserves_filled_quantity_and_per_leg_cost(side, reason, fraction):
    from tests.test_cost_reconciliation import _journal, _trade, _open, MODEL
    j = _journal()
    j.net_target_policy = None       # isolated quantity/cost arithmetic, no account rule edit
    j._tp1_fraction = fraction
    j.cost_model = replace(MODEL, half_spread=0., commission=0., entry_slippage=2.,
                           stop_slippage=1., source='SYNTHETIC_CONTRACT_CASE')
    t = _trade(side)
    _open(j, t)
    t.status = 'TP1'
    j.on_tp1_filled(datetime(2026, 3, 2, 11))
    sign = 1 if side == Direction.LONG else -1
    runner_price = 2000 + sign * 4
    bar = Candle(datetime(2026, 3, 2, 14), runner_price, runner_price+1,
                 runner_price-1, runner_price)
    rec = j.on_trade_closed(t, runner_price, reason, bar, 17, 5., 0., raw_is_runner=True)
    # Limit partial gets no slippage; market slippage belongs only to the runner.
    expected = fraction*t.tp1_price + (1-fraction)*(runner_price-sign*2)
    assert rec.exit_price_fill == pytest.approx(expected)


def test_cr02_partial_carry_stops_at_its_fill_date():
    from tests.test_cost_reconciliation import _journal, _trade, _open, MODEL
    j = _journal(); j.net_target_policy = None; j._tp1_fraction = .5
    j.cost_model = replace(MODEL, half_spread=0., commission=0., entry_slippage=0.,
                           stop_slippage=0., swap_long_per_night=-1., source='SYNTHETIC_CARRY')
    t = _trade(); _open(j, t, datetime(2026, 3, 2, 10))
    t.status = 'TP1'; j.on_tp1_filled(datetime(2026, 3, 3, 10))
    bar = Candle(datetime(2026, 3, 5, 14), 2004, 2005, 2003, 2004)
    rec = j.on_trade_closed(t, 2004, 'BACKTEST_END', bar, 17, 5., 0., raw_is_runner=True)
    # Raw 2007 minus .5*1 partial night and .5*3 runner nights.
    assert rec.exit_price_fill == pytest.approx(2005.)


def test_cr02_unfilled_partial_does_not_receive_a_target_fill():
    from tests.test_cost_reconciliation import _journal, _trade, _open, MODEL
    j = _journal(); j.net_target_policy = None; j._tp1_fraction = .5
    j.cost_model = replace(MODEL, half_spread=0., commission=0., entry_slippage=0.,
                           stop_slippage=0., source='SYNTHETIC_CONTRACT_CASE')
    t = _trade(); _open(j, t)
    bar = Candle(datetime(2026, 3, 2, 14), 2004, 2005, 2003, 2004)
    rec = j.on_trade_closed(t, 2004, 'BACKTEST_END', bar, 17, 5., 0., raw_is_runner=True)
    assert rec.exit_price_fill == 2004


def _registry(tmp_path, *, names=None, semantic=None):
    from bitnet.bitnet_registry import BitNetRegistry
    payload = {}
    if names is not None: payload['feature_names'] = names
    if semantic is not None: payload['semantic_contract'] = semantic
    artifact = tmp_path/'artifact.json'; artifact.write_text(json.dumps(payload), encoding='utf-8')
    registry = tmp_path/'registry.json'
    registry.write_text(json.dumps({'_governance': {'require_selection_when_enabled': True},
        'test': {'version': 'test', 'active': True, 'model_file': str(artifact),
                 'feature_order': names, 'feature_schema_dim': len(names or [])}}), encoding='utf-8')
    return BitNetRegistry(registry).load()


def test_cr03_selected_existing_artifact_is_not_semantic_proof(tmp_path):
    from features.semantic_equivalence import FeatureSemanticIncompatible
    with pytest.raises(FeatureSemanticIncompatible):
        _registry(tmp_path).assert_serve_allowed(use_bitnet=True)


def test_cr03_current_hash_cannot_self_certify_unreviewed_input(tmp_path):
    from features.semantic_equivalence import build_contract, FeatureSemanticIncompatible
    contract = build_contract()
    declared = {'contract_hash': contract['contract_hash']}
    with pytest.raises(FeatureSemanticIncompatible):
        _registry(tmp_path, names=['body_ratio'], semantic=declared).assert_serve_allowed(use_bitnet=True)


def test_cr03_artifact_binding_calls_existing_compatibility_authority(tmp_path, monkeypatch):
    import features.semantic_equivalence as authority
    calls = []
    def verified_fixture(names, declared, **kw):
        calls.append((names, declared))
        return {'status': 'MATCH'}
    monkeypatch.setattr(authority, 'require_artifact_compatible', verified_fixture)
    names = ['body_ratio']; declared = {'contract_hash': 'SYNTHETIC_REVIEWED_FIXTURE'}
    _registry(tmp_path, names=names, semantic=declared).assert_serve_allowed(use_bitnet=True)
    assert calls == [(names, declared)]  # integration of the authority, not real model certification


def test_cr04_new_setup_and_new_inputs_always_use_a_current_score(monkeypatch):
    import config_layer.crt_engine_v2 as crt
    cfg = crt_config_for_test(use_bitnet=True)
    engine = UltronRiskEngine(cfg)
    monkeypatch.setattr('bitnet.bitnet_registry.assert_serve_allowed', lambda **kw: None)
    calls = []
    def score(features):
        calls.append(dict(features))
        return .9 if len(calls) == 1 else .1
    monkeypatch.setattr(crt, 'bitnet_score', score)
    state = EngineState(current_candle_index=1, retest_candle_index=1, atr_abs=2.,
        cached_features=dict(body_ratio=.8, displacement_retrace=.5, displacement_atr_ratio=2.))
    assert engine._bitnet_rejects(state, cache=True) is False
    StateMachine(cfg).reset_to_range(state, 'CONTRACT_TEST_RESET')
    assert not hasattr(state, 'bitnet_main_score')
    state.cached_features = dict(body_ratio=.1, displacement_retrace=.9, displacement_atr_ratio=.1)
    state.current_candle_index = state.retest_candle_index = 10
    assert engine._bitnet_rejects(state, cache=True) is True
    state.current_candle_index = 11
    assert engine._bitnet_rejects(state, cache=True) is True
    assert len(calls) == 3
    assert calls[-1]['candles_since_retest'] == 1


def test_cr04_artifact_replacement_at_same_path_reloads_composition(tmp_path, monkeypatch):
    from bitnet import composition
    artifact = tmp_path/'model.json'
    artifact.write_text('first revision', encoding='utf-8')
    loaded = []
    def load(path):
        obj = NS(metadata=lambda: NS(artifact_sha256=composition._sha256_file(path)))
        # Freeze the hash at load time, as real ModelMetadata does.
        identity = obj.metadata()
        obj.metadata = lambda: identity
        loaded.append(obj)
        return obj
    monkeypatch.setattr(composition, 'load_legacy_composition', load)
    monkeypatch.setattr(composition, '_default_composition', None)
    monkeypatch.setattr(composition, '_default_composition_path', None)
    first = composition.get_default_composition(str(artifact))
    assert composition.get_default_composition(str(artifact)) is first
    artifact.write_text('second revision', encoding='utf-8')
    assert composition.get_default_composition(str(artifact)) is not first
    assert len(loaded) == 2


@pytest.mark.parametrize('side,values,expected', [
    ('long', [(100,103,99,102), (102,103,101.6,102.5)], 102.25),
    ('short', [(100,101,97,98), (98,98.4,97,97.5)], 97.75),
])
def test_cr02_array_backend_preserves_partial_at_feed_end(side, values, expected):
    from dataclasses import asdict
    from research.gpu.exit_parity import walk_cases
    from tests.research.test_crt_exit_walk import candle
    bars = [asdict(candle(i, v)) for i, v in enumerate(values, 1)]
    entry_bar = asdict(candle(0, (100,101,99,100)))
    for bar in [entry_bar]+bars:
        bar['timestamp'] = bar['timestamp'].isoformat()
    case = dict(direction=side, entry=100., sl=95. if side=='long' else 105.,
                tp1=102. if side=='long' else 98., tp2=104. if side=='long' else 96.,
                entry_index=0, max_forward=10, entry_atr=1., intrabar_exits=True,
                structural_enabled=False, partial_tp_enabled=True, end_of_feed=True,
                partial_fraction=.5, structural_precedence='after_resting_fills',
                displacement_origin=None, trade_ttl_candles=None, entry_candle=entry_bar, future=bars)
    result = walk_cases([case], backend='numpy')[0]
    assert result['status'] == 'CLOSED_AT_FEED_END'
    assert result['outcome']['exit_price'] == pytest.approx(expected)
