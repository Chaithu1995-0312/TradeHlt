"""STORY-87.2 on the research route: evaluate a timeframe projected in memory from an admitted M15 corpus.

Each test names the defect it catches. The synthetic parent is 12 hours of M15 bars on Tue 2024-03-05 from
10:00 UTC (winter; fx_metals day starts 22:00 UTC). Projected to H1, the leading 10:00 bucket is dropped and the
open 21:00 bucket is never emitted, so the H1 series is 11:00 .. 20:00.
"""
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from features.feature_schema import CANONICAL_FEATURES
from research import timeframe_build as tb
from src.control_plane import research_execution as execution
from tests.test_research_execution import Signals, config, ledger_plan  # noqa: F401  (config is a fixture)

ROOT = Path(__file__).resolve().parents[2]


def _calendar():
    from features.market_calendar import calendar_for_instrument
    return calendar_for_instrument('XAUUSD')


def _m15(hours=12):
    t0 = datetime(2024, 3, 5, 10, 0)
    return [{'timestamp': t0 + timedelta(minutes=15 * i), 'open': 2000., 'high': 2001., 'low': 1999., 'close': 2000.,
             'volume': 10.} for i in range(hours * 4)]


def _corpus(digest, data):
    return SimpleNamespace(sha256=digest, identity='sha256:' + digest, timeframe='M15', calendar=_calendar(),
                           admission_decision='APPROVE', clock=SimpleNamespace(clock_id='mt5_icmarkets_xau'),
                           frame=lambda **kw: pd.DataFrame(data))


def test_projection_for_returns_none_for_the_file_itself_and_an_identity_for_a_coarser_rule(monkeypatch):
    # Catches: a projection recorded for the file's own timeframe, a cascade from a non-M15 source, or W1 admitted.
    from data_ingestion import corpus_store
    monkeypatch.setattr(corpus_store, 'load', lambda *a, **k: _corpus('d' * 64, _m15()))
    source = {'path': 'data/x/XAUUSD_M15.csv', 'sha256': 'd' * 64, 'timeframe': 'M15'}
    assert execution.projection_for(source, 'M15', 'XAUUSD') is None
    ident = execution.projection_for(source, 'H4', 'XAUUSD')
    assert (ident['rule'], ident['parent_sha256'], ident['producer'], ident['derivation']) == \
           ('H4', 'd' * 64, tb.PRODUCER, 'direct')
    with pytest.raises(ValueError, match='Only an M15 corpus can be projected'):
        execution.projection_for({**source, 'timeframe': 'H1'}, 'H4', 'XAUUSD')
    with pytest.raises(ValueError, match='Unsupported research timeframe'):
        execution.projection_for(source, 'W1', 'XAUUSD')
    with pytest.raises(ValueError, match='Corpus changed'):
        execution.projection_for({**source, 'sha256': 'e' * 64}, 'H4', 'XAUUSD')


def test_evaluation_window_counts_projected_bars(monkeypatch):
    # Catches: a holdout fixed on M15 bars while the study evaluates H1 bars.
    from data_ingestion import corpus_store
    monkeypatch.setattr(corpus_store, 'load', lambda *a, **k: _corpus('d' * 64, _m15()))
    source = {'path': 'p', 'sha256': 'd' * 64, 'timeframe': 'M15', 'start_utc': '2024-03-05T10:00:00', 'end_utc': '2024-03-05T22:00:00'}
    plain = execution.evaluation_window(source, 'full_run', 'XAUUSD')
    projected = execution.evaluation_window(source, 'full_run', 'XAUUSD', execution.projection_for(source, 'H1', 'XAUUSD'))
    assert plain['bars'] == 48
    assert projected == {'start_utc': '2024-03-05T11:00:00', 'end_utc': '2024-03-05T20:00:00', 'bars': 10}


def test_an_h4_projection_is_its_own_trial_even_on_an_m15_source(tmp_path, monkeypatch):
    # Catches: the trial key or the ledger reading the source FILE's timeframe instead of the evaluated one.
    monkeypatch.setattr(execution, 'OUTPUT', tmp_path)
    explored = ledger_plan(tmp_path, '2026-01-01T00:00:00Z', timeframe='M15')     # an M15 exploration
    assert execution.plan_timeframe(explored) == 'M15'
    request = {'instrument': 'XAUUSD', 'direction': 'LONG', 'strategy_id': 'S2', 'fm_id': 'FM-091', 'source_run_id': 'h',
               'window': 'full_run', 'method': 'holdout', 'timeframe': 'H4'}
    holdout = {'request': request, 'trial_key': execution.trial_key(request, 'H4'), 'plan_id': 'd' * 64, 'timeframe': 'H4',
               'source': {'start_utc': '2024-05-01T00:00:00', 'end_utc': '2026-03-01T00:00:00Z', 'timeframe': 'M15'},
               'evaluation_window': {'start_utc': '2025-07-01T00:00:00Z', 'end_utc': '2026-03-01T00:00:00', 'bars': 500}}
    execution.require_holdout_window(holdout)                                     # the M15 touch does not count
    folder = tmp_path / ('b' * 64)
    folder.mkdir()
    execution._write(folder / 'request.json', {**explored, 'plan_id': 'b' * 64, 'timeframe': 'H4'})   # an H4 exploration
    with pytest.raises(ValueError, match='S2 H4 was already researched'):
        execution.require_holdout_window(holdout)


def _worker_plan(tmp_path, monkeypatch, config, projection_edit=None, data=None, rule='H1',
                 start_utc='2024-03-05T10:00:00Z', end_utc='2024-03-05T22:00:00Z', scanner=False):
    from src.research import strategy_execution as worker
    from data_ingestion import corpus_store
    from features import feature_pipeline, strategy_context
    from strategies import strategy_orchestrator
    data = _m15() if data is None else data
    source_file = tmp_path / 'data.csv'
    source_file.write_text('fixture bytes')
    digest = execution._hash(source_file)
    corpus = _corpus(digest, data)
    projection = tb.projection_identity(corpus, rule)
    if projection_edit:
        projection = {**projection, **projection_edit}
    plan = {'request': {'instrument': 'XAUUSD', 'direction': 'LONG', 'strategy_id': 'S2', 'fm_id': 'FM-042', 'source_run_id': 'fixture',
                        'window': 'last_500', 'timeframe': rule},
            'source': {'path': 'data.csv', 'sha256': digest, 'timeframe': 'M15', 'start_utc': start_utc,
                       'end_utc': end_utc},
            'timeframe': rule, 'projection': projection,
            'source_hashes': {}, 'config': {'sha256': 'fixture'}, 'account': {}, 'scope': 'test fixture', 'max_evaluation_bars': 20000}
    if scanner:
        (tmp_path / 'scan.jsonl').write_text('{}')
        plan['request']['method'] = 'scanner_results'
        plan['scanner'] = {'path': 'scan.jsonl', 'sha256': execution._hash(tmp_path / 'scan.jsonl')}
    plan['plan_id'] = execution._token(plan)
    output = tmp_path / 'results'
    for module in (execution, worker):
        monkeypatch.setattr(module, 'OUTPUT', output)
    monkeypatch.setattr(worker, 'ROOT', tmp_path)
    request = output / plan['plan_id'] / 'request.json'
    execution._write(request, plan)
    monkeypatch.setattr(worker, '_config', lambda: (config, plan['config']))
    monkeypatch.setattr(worker, '_source_hashes', lambda: {})
    monkeypatch.setattr(corpus_store, 'load', lambda *a, **k: corpus)
    seen = {}

    class Pipeline:
        def __init__(self, frame, **kwargs):
            seen['timeframe'] = kwargs.get('timeframe')
            seen['stamps'] = list(frame['timestamp'])
            self.frame = frame
            self._fp_cfg = {'swing_window': 2}

        def run(self):
            out = self.frame.copy()
            for key in CANONICAL_FEATURES:
                if key not in out:
                    out[key] = 0.0
            out['atr'] = 5 / 2000
            out['session'] = 3.0
            return out, None

    monkeypatch.setattr(feature_pipeline, 'FeaturePipeline', Pipeline)
    monkeypatch.setattr(strategy_context, 'context_arrays', lambda *args: {})
    monkeypatch.setattr(strategy_context, 'row_context_values', lambda *args: {})
    monkeypatch.setitem(strategy_orchestrator._STRATEGY_CLASSES, 'S2', lambda *args: Signals())
    return worker, request, seen


def test_worker_evaluates_the_projected_bars_and_records_their_timeframe(config, tmp_path, monkeypatch):
    # Catches: features/strategy/bar records computed on M15 bars while the plan says H1.
    worker, request, seen = _worker_plan(tmp_path, monkeypatch, config)
    report = worker.execute_request(request, 'XAUUSD')
    assert seen['timeframe'] == 'H1'
    assert [t.strftime('%H:%M') for t in seen['stamps']] == [f'{h:02d}:00' for h in range(11, 21)]
    assert report['evaluation']['timeframe'] == 'H1' and report['evaluation']['projection']['rule'] == 'H1'
    # Pre-registration section 5 (user decision 2026-11-06): the study refuses a trade whose full stop would pass the cap.
    assert report['account_limits']['next_trade_loss_lookahead'] is True
    assert report['evaluation']['last_bar_close_utc'] == '2024-03-05 21:00:00'
    # STORY-87.6: the evidence file sits beside the report, one row per trade and refusal, on the projected bars.
    from research.route_evidence import read_evidence
    rows = read_evidence(request.parent / 'evidence.jsonl')
    assert len([r for r in rows if r['kind'] != 'controls']) == len(report['trades']) + len(report['rejections']) > 0
    assert [r['controls'] for r in rows if r['kind'] == 'controls'] == [report['controls']]
    assert {r['trial']['timeframe'] for r in rows} == {'H1'} and {r['trial']['projection']['rule'] for r in rows} == {'H1'}
    assert {r['trial']['clock_id'] for r in rows} == {'mt5_icmarkets_xau'}
    trade = report['trades'][0]
    assert trade['bar_time']['timeframe'] == 'H1'
    assert trade['bar_time']['decision_bar'] == {'position': 0, 'bar_open_utc': '2024-03-05 11:00:00',
                                                 'bar_close_utc': '2024-03-05 12:00:00'}


def test_worker_keeps_a_bar_whose_label_precedes_the_window_but_whose_children_are_inside(config, tmp_path, monkeypatch):
    # Catches: the worker choosing its bars by label, which drops the opening D1 bar of a window (here the market
    # day labelled 22:00 UTC whose first M15 bar, 22:00, is missing, so its first child is 22:15).
    t0 = datetime(2024, 3, 4, 12, 0)
    data = [{'timestamp': t0 + timedelta(minutes=15 * i), 'open': 2000., 'high': 2001., 'low': 1999., 'close': 2000., 'volume': 10.}
            for i in range(72 * 4)]
    data = [row for row in data if row['timestamp'] != datetime(2024, 3, 5, 22, 0)]
    worker, request, seen = _worker_plan(tmp_path, monkeypatch, config, data=data, rule='D1',
                                         start_utc='2024-03-05T22:15:00Z', end_utc='2024-03-07T12:00:00Z')
    report = worker.execute_request(request, 'XAUUSD')
    assert report['evaluation']['start_utc'] == '2024-03-05 22:00:00'          # the label precedes the window start
    assert report['evaluation']['source_rows'] == 1 and report['evaluation']['timeframe'] == 'D1'
    assert 'first_bar' not in seen['stamps'] and report['bar_time']['first_evaluated_bar'] == {
        'bar_open_utc': '2024-03-05 22:00:00', 'bar_close_utc': '2024-03-06 22:00:00'}


def test_scanner_attribution_runs_write_no_evidence_file(config, tmp_path, monkeypatch):
    # Catches: the evidence hook running for a scanner report (no booked trades, no account limits), which would
    # fail the job after the attribution was computed.
    worker, request, _ = _worker_plan(tmp_path, monkeypatch, config, scanner=True)
    fake = {'status': 'COMPLETED', 'counters': {}, 'strategy_errors': {}, 'groups': {}, 'statistics': {}, 'trades': [],
            'rejections': [], 'detections': [], 'scanner': {}, 'account': {}, 'validation': 'SCANNER_ATTRIBUTION_EXPLORATORY',
            'economic_claims_allowed': False}
    monkeypatch.setattr(worker, 'scanner_attribution', lambda *a, **k: dict(fake))
    report = worker.execute_request(request, 'XAUUSD')
    assert report['status'] == 'COMPLETED' and (request.parent / 'report.json').is_file()
    assert not (request.parent / 'evidence.jsonl').exists()


def test_worker_refuses_a_projection_whose_parent_changed(config, tmp_path, monkeypatch):
    # Catches: a plan executed on a different parent, producer or calendar than the one fixed at preflight.
    worker, request, _ = _worker_plan(tmp_path, monkeypatch, config, projection_edit={'parent_sha256': 'f' * 64})
    with pytest.raises(ValueError, match='Projection identity changed'):
        worker.execute_request(request, 'XAUUSD')


_JOINED = 'data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv'


@pytest.mark.skipif(not (ROOT / _JOINED).is_file(), reason='joined XAUUSD corpus is local data (gitignored)')
def test_real_holdout_window_on_h4_is_fixed_on_projected_bars():
    source = execution._source_run('XAUUSD', 'corpus:' + _JOINED + '@2026-07-05..2026-10-06')
    projection = execution.projection_for(source, 'H4', 'XAUUSD')
    assert projection['parent_sha256'] == '878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94'
    window = execution.evaluation_window(source, 'full_run', 'XAUUSD', projection)
    # The market day opens 21:00 UTC in summer; the first M15 bar is 22:00. The opening bar's label precedes it,
    # but all of its children are inside the window, so it belongs to the holdout.
    assert (window['start_utc'], window['end_utc'], window['bars']) == ('2026-07-05T21:00:00', '2026-10-06T09:00:00', 400)
    d1 = execution.evaluation_window(source, 'full_run', 'XAUUSD', execution.projection_for(source, 'D1', 'XAUUSD'))
    assert (d1['start_utc'], d1['bars']) == ('2026-07-05T21:00:00', 66)     # the 6 July trading day is the first holdout day
