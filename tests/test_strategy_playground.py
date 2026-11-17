"""Playground review is causal observation, not an order or a fitted FM filter."""
from copy import deepcopy
from datetime import datetime, timedelta
from types import SimpleNamespace

import pandas as pd
import pytest

from src.control_plane import strategy_playground as pg

IDENTITY = {'version': 'test', 'sha256': 'config'}
SOURCES = {'strategy.py': 'source'}
CATALOG = {'strategies': [{'id': 'S2', 'bindings': [
    {'fm_id': 'FM-A'}, {'fm_id': 'FM-MISSING'}, {'fm_id': 'FM-OLD'}]}],
    'formulas': [
        {'id': 'FM-A', 'name': 'atr_relative', 'vector_key': 'atr_relative', 'selectable': True},
        {'id': 'FM-MISSING', 'name': 'callable_only', 'selectable': True},
        {'id': 'FM-OLD', 'name': 'atr_relative', 'selectable': False}]}


def report():
    return {'execution_id': 'a'*64, 'selection': {'instrument': 'BTCUSDT', 'direction': 'LONG',
            'strategy_id': 'S2', 'method': 'account_backtest'},
            'source': {'timeframe': 'M15'}, 'config': IDENTITY, 'provenance': SOURCES,
            'status': 'COMPLETED', 'account': {'economics_complete': True},
            'trades': [
                {'trade_id': 'win', 'opened_at': '2026-11-01T23:45:00Z', 'pnl_rr_net': 2.,
                 'features': {'atr_relative': .001, 'unbound': 99}},
                {'trade_id': 'loss', 'opened_at': '2026-11-02T00:00:00Z', 'pnl_rr_net': -1.,
                 'features': {'atr_relative': .004}}]}


def analyze(value=None, identity=IDENTITY, sources=SOURCES):
    return pg.analyze_report(value or report(), CATALOG, identity, sources, min_trades=30)


def test_entry_fms_include_losers_and_keep_missing_identity_explicit():
    value = analyze()
    assert value['statistics']['trades'] == 2
    assert value['statistics']['avg_r'] == .5
    assert len(value['fm_summary']) == 1
    assert value['fm_summary'][0]['wins'] == {'count': 1, 'min': .001, 'max': .001}
    assert value['fm_summary'][0]['other'] == {'count': 1, 'min': .004, 'max': .004}
    snapshot = value['observations'][0]['fm_values']
    assert {row['fm_id'] for row in snapshot} == {'FM-A', 'FM-MISSING'}
    assert snapshot[1]['value'] is None and snapshot[1]['status'] == 'UNAVAILABLE'
    assert value['execution_mode'] == 'REVIEW_ONLY'


def test_entry_timing_uses_closed_bar_availability_utc_and_includes_losses():
    value = analyze()
    assert value['observations'][0]['available_at_utc'] == '2026-11-02T00:00:00Z'
    assert value['timing'] == [{'hour_utc': 0, 'trades': 2, 'wins': 1, 'win_rate_pct': 50.,
                               'profit_factor': 2., 'sum_r': 1., 'avg_r': .5, 'sample_sufficient': False}]
    changed = report()
    changed['trades'][0]['opened_at'] = '2026-11-02T05:15:00+05:30'
    assert analyze(changed)['observations'][0]['available_at_utc'] == '2026-11-02T00:00:00Z'


def test_config_changes_prevent_relabelling_old_fms_and_stale_sources_are_visible():
    value = analyze(identity={'version': 'other'})
    assert not value['config_current'] and not value['fm_summary']
    assert not value['observations'][0]['fm_values']
    assert not analyze(sources={})['source_current']
    assert not analyze(sources={})['fm_summary']


def test_pass_requires_complete_holdout_and_does_not_validate_timing_or_ranges():
    value = report()
    value['verdict'] = {'verdict': 'PASS'}
    assert analyze(value)['validation'] == 'EXPLORATORY'
    value['selection']['method'] = 'holdout'
    assert analyze(value)['validation'] == 'HOLDOUT_PASSED'
    value['account']['economics_complete'] = False
    assert analyze(value)['validation'] == 'EXPLORATORY'


def test_empty_and_nonfinite_records_do_not_invent_evidence():
    value = report()
    value['trades'] = []
    result = analyze(value)
    assert result['statistics']['trades'] == 0 and not result['timing']
    value['trades'] = [{'pnl_rr_net': float('nan')}]
    assert analyze(value)['statistics']['trades'] == 0
    assert pg.fm_snapshot({'atr_relative': float('nan')}, CATALOG['strategies'][0], CATALOG['formulas'])[0]['value'] is None


@pytest.fixture
def market(monkeypatch):
    from features import feature_pipeline, strategy_context
    from features.feature_schema import CANONICAL_FEATURES
    at = datetime(2026, 11, 2, 12)
    rows = [{'timestamp': at-timedelta(minutes=15*i), 'open': 2000., 'high': 2002.,
             'low': 1998., 'close': 2000., 'volume': 10.} for i in (2, 1, 0)]
    class Pipeline:
        def __init__(self, frame, timeframe):
            self.frame = frame
            self._fp_cfg = {'swing_window': 2}
        def run(self):
            frame = self.frame.copy()
            for key in CANONICAL_FEATURES:
                if key not in frame:
                    frame[key] = .001
            return frame, None
    monkeypatch.setattr(feature_pipeline, 'FeaturePipeline', Pipeline)
    monkeypatch.setattr(strategy_context, 'context_arrays', lambda *args: {})
    monkeypatch.setattr(strategy_context, 'row_context_values', lambda *args: {})
    policy = {'max_quote_future_ms': 5000, 'max_quote_age_ms': 30000, 'max_signal_age_seconds': 30}
    now = at+timedelta(minutes=15, seconds=5)
    seen = []
    class Strategy:
        signal = 'BUY'
        def compute(self, features, candle):
            seen.append(candle['timestamp'])
            return SimpleNamespace(signal=self.signal, entry=2000., sl=1990., tp=2020., reason='rule matched')
    strategy = Strategy()
    def run(**kw):
        options = dict(rows=rows, price=2001., stamp=now, strategy=strategy, config={}, catalog=CATALOG,
                       strategy_info=CATALOG['strategies'][0], policy=policy, now=now)
        options.update(kw)
        return pg.current_signal(**options)
    return SimpleNamespace(run=run, rows=rows, now=now, strategy=strategy, seen=seen)


def test_recurrence_uses_each_completed_bar_and_proposes_review_only(market):
    result = market.run()
    assert result['status'] == 'MATCH_FOR_REVIEW'
    assert result['account_approval'] == 'NOT_EVALUATED'
    assert result['entry'] == 2000 and result['stop'] == 1990 and result['target'] == 2020
    assert market.seen == [row['timestamp'] for row in market.rows]
    assert result['fm_values'][0]['value'] == .001


def test_no_match_and_price_invalidation_are_not_trades(market):
    market.strategy.signal = 'NO_TRADE'
    assert market.run()['status'] == 'NO_MATCH'
    market.strategy.signal = 'BUY'
    assert market.run(price=2021.)['status'] == 'INVALIDATED'


def test_stale_partial_and_gapped_market_data_are_refused(market):
    with pytest.raises(ValueError, match='quote'):
        market.run(stamp=market.now-timedelta(seconds=60))
    with pytest.raises(ValueError, match='unfinished'):
        market.run(now=market.now-timedelta(seconds=10), stamp=market.now-timedelta(seconds=10))
    with pytest.raises(ValueError, match='gaps'):
        market.run(rows=market.rows[::2])
    assert market.run(now=market.now+timedelta(seconds=40), stamp=market.now+timedelta(seconds=40))['status'] == 'EXPIRED'
    assert not market.seen


def test_stale_report_blocks_before_accessing_public_feed(monkeypatch):
    from src.control_plane import research_capabilities
    from src.research import paper_sessions
    monkeypatch.setattr(pg, '_load', lambda _: report())
    monkeypatch.setattr(pg, '_config', lambda: ({}, {'version': 'changed'}))
    monkeypatch.setattr(pg, '_source_hashes', lambda: SOURCES)
    monkeypatch.setattr(research_capabilities, 'research_capabilities', lambda: CATALOG)
    monkeypatch.setattr(paper_sessions.PublicMarket, 'poll', lambda _: pytest.fail('Feed must not be called'))
    with pytest.raises(ValueError, match='stale'):
        pg.scan('a'*64)


def test_operations_route_allows_only_execution_identity(monkeypatch):
    from src.control_plane import operations
    monkeypatch.setattr(pg, 'analyze', lambda key: {'ok': True, 'execution_id': key})
    assert operations.execute('playground/analyze', {'execution_id': 'a'*64})['ok']
    with pytest.raises(ValueError, match='only'):
        operations.execute('playground/scan', {'execution_id': 'a'*64, 'place_order': True})
