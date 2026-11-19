"""Bounded synthetic full-run coverage; fixtures do not certify trading quality."""
from copy import deepcopy
from dataclasses import replace
from datetime import time, timedelta
import csv
import json
import logging
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from config_layer.crt_constructor import CRTConstructor, PROFILE_STRICT_FOUNDING
from config_layer.crt_engine_v2 import Direction, SweepEvent
from config_layer.crt_setup_handover import HandoverError, _identity
from features.feature_schema import CANONICAL_FEATURES
from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader, ReportWriter
from runtime.crt_bar_driver import CRTBarDriver
from runtime.crt_replay_source import canonical_replay_candle
from tests.helpers.crt_config import approve_recording_score, bar_features_for_test, crt_config_for_test
from tests.test_crt_constructor import _candle, _in_expansion


@pytest.fixture(params=["M15", "H4"])
def full_run(tmp_path, monkeypatch, request):
    """Real corpus/runner/driver with 28 declared UTC bars and controlled source setups."""
    import config_layer.production_config as prod
    import utils.logging_config as log_config
    timeframe, entry_semantics = (request.param if isinstance(request.param, tuple)
                                 else (request.param, "approval_bar_legacy"))

    # Existing test modules may already have attached repository file handlers.
    # Temporarily detach them without closing/replacing another test's resources.
    loggers = [logging.getLogger()] + [value for value in logging.Logger.manager.loggerDict.values()
                                      if isinstance(value, logging.Logger)]
    for logger in loggers:
        if any(isinstance(handler, logging.FileHandler) for handler in logger.handlers):
            monkeypatch.setattr(logger, 'handlers', [handler for handler in logger.handlers
                                                    if not isinstance(handler, logging.FileHandler)])
    monkeypatch.setattr(log_config, 'LOG_DIR', tmp_path / 'logs')
    monkeypatch.setattr(log_config, '_coin_file_handlers', {})

    projection = deepcopy(prod.get_full_config_dict())
    metadata = deepcopy(prod.get_prod_metadata())
    metadata['config_hash'] = ''  # test projection has no admitted production config identity
    projection['setup']['construction_route'] = 'legacy'  # explicit fixture route; tests select their own recipient
    projection['parent_crt']['enabled'] = False
    projection['backtest']['engine_gate_enabled'] = False
    projection['feature_monitor']['drift_regime_pause_enabled'] = False
    projection['capital_management']['net_target_check_enabled'] = False
    for section in ('bar_structure_snapshot', 'layer_trace', 'bar_clock_bridge'):
        projection[section] = {'enabled': False}
    projection['crt_construction_trace'] = {
        'enabled': True, 'schema_version': '3.0.0', 'comparison_mode': 'shared_only',
        'output_dir': str(tmp_path / 'trace'), 'filename_suffix': '_construction.jsonl',
        'flush_every': 5, 'ontology_source': 'UNUSED_SHARED_ONLY', 'injection': 'none',
        'record_engine_gates': True, 'emit_on_warmup_bars': True, 'record_resolver_engine': True,
    }

    def section(name, version=None):
        if name not in projection:
            raise RuntimeError('No fixture section: ' + name)
        return deepcopy(projection[name])

    import runtime.parent_crt_feed as parent_feed
    monkeypatch.setattr(parent_feed, 'get_prod_section', section)
    registry_root = Path(prod.PRODUCTION_REGISTRY_DIR).resolve()
    monkeypatch.setattr(prod, '_get_registry_path',
                        lambda version, registry_dir=prod.PRODUCTION_REGISTRY_DIR:
                        registry_root / f'{version}.json')
    monkeypatch.setattr(prod, '_ACTIVE_VERSION_FILE', registry_root / 'ACTIVE_VERSION')
    monkeypatch.setattr(prod, 'get_prod_section', section)
    monkeypatch.setattr(prod, 'get_full_config_dict', lambda version=None: deepcopy(projection))
    monkeypatch.setattr(prod, 'get_prod_metadata', lambda *args, **kw: deepcopy(metadata))
    monkeypatch.delenv('BACKTEST_ENGINE_GATE', raising=False)
    monkeypatch.setenv('TRUST_INTRABAR_TOUCH', '0')

    # No data/ corpus: the conftest clock declaration covers this test-created file.
    bars = [_candle(i, 100, 101, 99, 100.5) for i in range(28)]
    for base in (0, 12):
        bars[base + 8] = _candle(base + 8, 92, 93, 89, 91)
        bars[base + 9] = _candle(base + 9, 95, 104, 94, 103)
        bars[base + 13] = _candle(base + 13, 80, 81, 78, 79)
        if entry_semantics == "approval_bar_close":
            bars[base + 12] = _candle(base + 12, 100, 101, 99, 100.75)
    if timeframe == "H4":
        origin = bars[0].timestamp
        bars = [replace(bar, timestamp=origin + timedelta(hours=4 * i)) for i, bar in enumerate(bars)]
    data = tmp_path / 'constructed.csv'  # avoid the canonical XAUUSD_M15 alias heuristic
    with data.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('timestamp', 'open', 'high', 'low', 'close', 'volume'))
        for bar in bars:
            writer.writerow((bar.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                             bar.open, bar.high, bar.low, bar.close, 100))

    crt = crt_config_for_test(session_windows={'LONDON': (time(0), time(23, 59, 59))},
                              max_expansion_age_candles=4, max_expansion_age_hours=0.0)
    from config_layer.crt_config_provenance import mark_explicit
    mark_explicit(crt, instrument='XAUUSD', note='bounded synthetic runner fixture')
    cfg = BacktestConfig.from_prod_config(
        'XAUUSD', 0.01, crt_config=crt, scorer_mode='static',
        allow_router_crt_config=False, strategy_id='')
    cfg = replace(cfg, timeframe=timeframe, gap_reset_minutes=1920 if timeframe == "H4" else cfg.gap_reset_minutes,
                  htf_candles_per_range=4, warmup_candles=3,
                  htf_clock_basis='count', htf_reset_exempt_sweep=False,
                  htf_reset_exempt_displacement=False,
                  sl_anchor='displacement', session_window_basis='broker_static',
                  exchange_session_windows=None, target_policy='fixed_r', trade_ttl_candles=None,
                  decider='resolver', entry_semantics=entry_semantics, retest_stop_guard=False,
                  tp1_partial=True,
                  slippage_enabled=False, simulated_spread_pct=0.0, event_flush_every=3,
                  cost_basis='simulated')  # cost-free fills: the parity compares raw exits
    features = np.zeros((len(bars), len(CANONICAL_FEATURES)), dtype=float)
    features[:, list(CANONICAL_FEATURES).index('candles_since_sweep')] = 99
    timestamps = {bar.timestamp.strftime('%Y-%m-%d %H:%M:%S'): i for i, bar in enumerate(bars)}
    extras = {name: np.zeros(len(bars)) for name in ('displacement_flag', 'retest_flag', 'rsi_state')}

    # Relative log/config-dump/journal sinks stay in temporary storage too. Config is
    # already projected in memory; no repository config or clock registry is edited.
    monkeypatch.chdir(tmp_path)
    runner = BacktestRunner(cfg, csv_path=str(data), prebuilt_features=(features, timestamps, extras))
    source_driver = CRTBarDriver.build(replace(cfg, decider='engine'), crt, runner.calendar)
    source = source_driver.engine
    source.constructor = CRTConstructor(source, profile=PROFILE_STRICT_FOUNDING)
    source.risk.approve_with_soft_conf = lambda *args: (True, None, 0.8)
    source.sm.try_expansion_to_retest = lambda st, bar, atr, ev: source.sm._commit_retest(
        st, bar, ev, reason='controlled synthetic source RETEST', guard_operands=[])
    packets = []
    for raw in CandleLoader(str(data), 'XAUUSD', timeframe=timeframe).stream():
        bar = canonical_replay_candle(raw, runner.corpus)
        phase = source_driver.advance(bar)
        if phase != 'READY':
            continue
        if bar.index in (11, 23):
            _in_expansion(source, entry_idx=bar.index - 1)
            source.state.active_range.h_ref = 112.0
            source.state.active_range.htf_candle_id = source_driver.htf.current_htf_id
            sweep = next(old for old in source.candle_buffer if old.index == bar.index - 3)
            displacement = next(old for old in source.candle_buffer if old.index == bar.index - 2)
            source.state.sweep_event = SweepEvent(
                Direction.LONG, sweep.low, sweep, candle_index=sweep.index,
                founding_reference=source.state.active_range.l_ref,
                founding_range_size=source.state.active_range.size)
            source.state.displacement_candle = displacement
            source.state._displacement_entry_idx = displacement.index
        result = source_driver.process(bar, bar_features_for_test())
        if bar.index in (11, 23):
            assert result['action'] == 'RETEST_CONFIRMED', result
            packets.append(source.state.construction_handover)
    assert len(packets) == 2

    source_writer = ReportWriter(str(tmp_path / 'source'), 'XAUUSD', run_id='bounded-native-source')
    events = source_writer._write_events(source.dump_event_log(), run_id=source_writer.run_id)
    source_manifest = {'run_id': source_writer.run_id, 'instrument': 'XAUUSD', 'timeframe': timeframe,
                       'corpus': {'ssot': runner.corpus.provenance()}, 'artifacts': {'events': events}}
    (source_writer.output_dir / 'run_manifest.json').write_text(json.dumps(source_manifest), encoding='utf-8')

    real_build = CRTBarDriver.build
    phases, actions, built = [], [], []

    def build(cls, *args, **kwargs):
        driver = real_build(*args, **kwargs)
        built.append(driver)
        approve_recording_score(driver.engine)
        advance, process = driver.advance, driver.process

        def observe_advance(bar):
            phase = advance(bar)
            phases.append((driver.candle_idx, phase, bar.timestamp))
            return phase

        def observe_process(bar, features):
            result = process(bar, features)
            actions.append((bar.index, result['action']))
            return result

        monkeypatch.setattr(driver, 'advance', observe_advance)
        monkeypatch.setattr(driver, 'process', observe_process)
        return driver

    monkeypatch.setattr(CRTBarDriver, 'build', classmethod(build))
    import charts.resolver_overlay as legacy
    monkeypatch.setattr(legacy, 'load_founding_map', lambda *args: pytest.fail('typed run fell back to CSV'))
    try:
        yield SimpleNamespace(runner=runner, data=data, packets=packets, policy=source.constructor.policy_identity(),
                              source_dir=source_writer.output_dir, source_id=source_writer.run_id,
                              events=Path(events), phases=phases, actions=actions, built=built, root=tmp_path, timeframe=timeframe)
    finally:
        log_config.close_coin_logging('XAUUSD')
        current = [logging.getLogger()] + [value for value in logging.Logger.manager.loggerDict.values()
                                          if isinstance(value, logging.Logger)]
        for logger in current:
            for handler in list(logger.handlers):
                if (isinstance(handler, logging.FileHandler)
                        and Path(handler.baseFilename).is_relative_to(tmp_path)):
                    handler.close()
                    logger.removeHandler(handler)


def _select(fixture, policy=None):
    fixture.runner.use_recorded_foundings(run_dir=fixture.source_dir, run_id=fixture.source_id,
                                         source_policy_id=policy or fixture.policy)


def _run(fixture):
    return fixture.runner.run(CandleLoader(str(fixture.data), 'XAUUSD', timeframe=fixture.timeframe).stream(), 28,
                              output_dir=str(fixture.root / 'recipient'))


def _artifacts(fixture):
    manifest_path, = (fixture.root / 'recipient').glob('*/run_manifest.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    paths = manifest['artifacts']
    with Path(paths['trades_csv']).open(encoding='utf-8', newline='') as stream:
        trades = list(csv.DictReader(stream))
    events = [json.loads(line) for line in Path(paths['events']).read_text(encoding='utf-8').splitlines()]
    trace = [json.loads(line) for line in Path(paths['construction_trace']).read_text(encoding='utf-8').splitlines()]
    summary = json.loads(Path(paths['summary']).read_text(encoding='utf-8'))
    return manifest, trades, events, trace, summary


def test_full_runner_replays_two_episodes_and_writes_bound_outputs(full_run):
    from charts.recorded_foundings import load_recorded_foundings
    fixture = full_run
    _select(fixture)
    metrics = _run(fixture)
    manifest, trades, events, trace, summary = _artifacts(fixture)
    assert len(fixture.phases) == 28
    assert [phase for _, phase, _ in fixture.phases[:4]] == ['WARMUP', 'WARMUP', 'INIT', 'INIT']
    assert all(ts.utcoffset().total_seconds() == 0 for _, _, ts in fixture.phases)
    assert [(i, action) for i, action in fixture.actions if action == 'RETEST_CONFIRMED'] == [
        (11, 'RETEST_CONFIRMED'), (23, 'RETEST_CONFIRMED')]
    assert [i for i, action in fixture.actions if action == 'TRADE_OPENED'] == [12, 24]
    assert len(trades) == 2 and metrics.approved_trades == 2
    assert all(trade['exit_reason'] != 'BACKTEST_END' for trade in trades)
    assert all(trade['run_id'] == manifest['run_id'] for trade in trades)
    assert summary['run_id'] == manifest['run_id']
    assert manifest['identity']['identity_status'] == 'UNVERIFIED'
    assert summary['identity_status'] == 'UNVERIFIED'
    assert all(trade['identity_status'] == 'UNVERIFIED' for trade in trades)
    assert manifest['corpus']['ssot']['corpus_sha256'] == fixture.runner.corpus.sha256
    assert manifest['run_ids']['typed_founding_source'] == fixture.source_id
    assert manifest['fingerprint']['typed_founding_source_policy_id'] == fixture.policy
    from runtime.bar_structure_snapshot import corpus_sha256
    upstream = fixture.source_dir / 'run_manifest.json'
    assert Path(manifest['artifacts']['typed_founding_source']) == upstream
    assert manifest['fingerprint']['typed_founding_source_manifest_sha256'] == corpus_sha256(upstream)
    assert manifest['fingerprint']['typed_founding_source_events_sha256'] == corpus_sha256(fixture.events)
    assert len(trace) == 28 and [row['bar_index'] for row in trace] == list(range(28))
    assert all(row['construction.status'] == 'WARMUP' for row in trace[:4])
    # Selecting mode-C typed replay does not select the shared native constructor adapter.
    assert all(row['construction.status'] == 'NOT_SELECTED' for row in trace[4:])
    assert all(row['construction.step'] is None and row['agree'] is None for row in trace)
    result = load_recorded_foundings(Path(manifest['artifacts']['events']).parent,
                                    run_id=manifest['run_id'], instrument='XAUUSD',
                                    corpus_sha=fixture.runner.corpus.sha256, expected_policy_id=fixture.policy,
                                    timeframe=fixture.timeframe)
    assert [packet.handover_id for _, packet in result.entries] == [packet.handover_id for packet in fixture.packets]


def test_full_runner_rejects_bad_due_cache_then_accepts_later_episode(full_run):
    fixture = full_run
    original = fixture.packets[0].to_dict()
    changed = deepcopy(original)
    changed['payload']['locked']['cache']['body_ratio'] += 0.1
    changed['handover_id'] = _identity(changed['payload'])
    rows = [json.loads(line) for line in fixture.events.read_text(encoding='utf-8').splitlines()]
    for row in rows:
        packet = row.get('metadata', {}).get('construction_handover')
        if packet is not None and packet['handover_id'] == original['handover_id']:
            row['metadata']['construction_handover'] = changed
    fixture.events.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
    _select(fixture)
    _run(fixture)
    manifest, trades, events, trace, summary = _artifacts(fixture)
    assert (11, 'CONSTRUCTION_REJECTED') in fixture.actions
    assert (23, 'RETEST_CONFIRMED') in fixture.actions
    assert [i for i, action in fixture.actions if action == 'TRADE_OPENED'] == [24]
    assert len(trades) == 1


def test_full_runner_bad_source_policy_fails_before_walking(full_run):
    fixture = full_run
    _select(fixture, policy='wrong-source-policy')
    with pytest.raises(HandoverError, match='policy'):
        _run(fixture)
    assert len(fixture.built) == 1 and fixture.phases == [] and fixture.actions == []
    assert not list((fixture.root / 'recipient').glob('*/run_manifest.json'))

def test_full_runner_binding_is_carried_by_all_outputs(full_run):
    fixture = full_run
    _select(fixture)
    _run(fixture)
    manifest, trades, events, trace, summary = _artifacts(fixture)
    binding = manifest['identity']['crt_run_binding']
    assert binding['route'] == 'recorded_replay'
    assert manifest["timeframe"] == fixture.timeframe
    assert manifest["corpus"]["ssot"]["timeframe"] == fixture.timeframe
    assert all(row["timeframe"] == fixture.timeframe for row in trace)
    assert binding['feed']['rows'] == 28
    assert binding['feed']['corpus_sha256'] == fixture.runner.corpus.sha256
    assert binding['selection']['source']['run_id'] == fixture.source_id
    assert binding['selection']['source']['policy_id'] == fixture.policy
    assert binding['production_eligible'] is False
    assert summary['crt_run_binding'] == binding
    identity = json.loads(Path(manifest['artifacts']['identity']).read_text(encoding='utf-8'))
    assert identity == manifest['identity']
    assert all(row['crt_package_sha256'] == binding['package_sha256'] for row in trades + events)
    assert identity['identity_status'] == 'UNVERIFIED'


def test_full_runner_explicit_shared_native_route_is_bound(full_run):
    from dataclasses import replace
    fixture = full_run
    fixture.runner.cfg = replace(fixture.runner.cfg, decider='engine')
    fixture.runner.use_shared_construction()
    _run(fixture)
    manifest_path, = (fixture.root / 'recipient').glob('*/run_manifest.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    assert all(ts.utcoffset().total_seconds() == 0 for _, _, ts in fixture.phases)
    binding = manifest['identity']['crt_run_binding']
    assert binding['route'] == 'shared_native'
    assert binding['selection']['profile'] == 'strict_founding_v1'
    assert binding['selection']['source'] is None
    assert fixture.built[0].engine._construction_resolver is not None


def test_full_runner_foreign_feed_is_rejected_before_driver_mutation(full_run):
    from dataclasses import replace
    fixture = full_run
    _select(fixture)
    candles = list(CandleLoader(str(fixture.data), 'XAUUSD', timeframe=fixture.timeframe).stream())
    candles[0] = replace(candles[0], volume=candles[0].volume + 1)
    with pytest.raises(ValueError, match='feed mismatch'):
        fixture.runner.run(iter(candles), 28, output_dir=str(fixture.root / 'recipient'))
    assert fixture.phases == []
    assert not list((fixture.root / 'recipient').glob('*/run_manifest.json'))


@pytest.mark.parametrize('kind', ['count', 'truncated', 'configuration', 'features', 'implementation', 'position_implementation', 'source', 'profile'])
def test_full_runner_refuses_incomplete_or_drifting_binding(full_run, kind):
    fixture = full_run
    _select(fixture)
    candles = list(CandleLoader(str(fixture.data), 'XAUUSD', timeframe=fixture.timeframe).stream())
    def stream():
        for index, candle in enumerate(candles):
            if index == 1:
                if kind == 'configuration':
                    fixture.runner._overrides['changed_during_run'] = True
                elif kind == 'features':
                    fixture.runner._resolver_extra_arrays['changed_during_run'] = [0] * 28
                elif kind == 'implementation':
                    # A DIFFERENT implementation is the point: the drift guard compares the installed
                    # approver's code, so it must not be the same helper the fixture installed.
                    fixture.built[0].engine.risk.approve_with_soft_conf = lambda *args: (True, None, 0.8)
                elif kind == 'position_implementation':
                    original = fixture.built[0].engine.advance_position
                    fixture.built[0].engine.advance_position = lambda bar: original(bar)
                elif kind == 'source':
                    with fixture.events.open('a', encoding='utf-8') as output:
                        output.write('\n')
                elif kind == 'profile':
                    fixture.built[0].engine.constructor.profile = 'strict_founding_v1'
            if kind == 'truncated' and index == 27:
                break
            yield candle
    with pytest.raises(ValueError):
        fixture.runner.run(stream(), 27 if kind == 'count' else 28, output_dir=str(fixture.root / 'recipient'))
    assert not list((fixture.root / 'recipient').glob('*/run_manifest.json'))
    if kind == 'count':
        assert fixture.phases == []


def test_full_runner_artifact_seal_and_chart_gate(full_run):
    import governance.run_identity as identity
    from charts.shared_construction_overlay import load_shared_track
    fixture = full_run
    _select(fixture)
    _run(fixture)
    manifest_path, = (fixture.root / 'recipient').glob('*/run_manifest.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    seal = manifest['crt_artifact_binding']
    assert seal['package_sha256'] == manifest['identity']['crt_run_binding']['package_sha256']
    assert set(seal['artifacts']) == {'events', 'trades_csv', 'construction_trace'}
    # The real fixture is deliberately UNVERIFIED; no synthetic upgrade is made.
    track = load_shared_track(manifest_path.parent, run_id=manifest['run_id'], instrument='XAUUSD',
                              corpus_sha=fixture.runner.corpus.sha256, base_ts=[], timeframe=fixture.timeframe)
    assert track['identity_evidence'] == 'BOUND_UNVERIFIED'
    evidence = identity.read_crt_consumer_artifacts(manifest, root=Path.cwd(),
                 run_id=manifest['run_id'], corpus_sha=fixture.runner.corpus.sha256)
    assert evidence['identity_evidence'] == 'BOUND_UNVERIFIED'
    assert evidence['contents'] == {}
    # Validating the seal also checks actual runner output bytes, even when joins deny.
    target = Path(manifest['artifacts']['events'])
    target.write_bytes(target.read_bytes() + b' ')
    with pytest.raises(ValueError, match='content or pointer'):
        identity.read_crt_consumer_artifacts(manifest, root=Path.cwd(),
                    run_id=manifest['run_id'], corpus_sha=fixture.runner.corpus.sha256)


def test_selected_seal_failure_prevents_completed_manifest(full_run, monkeypatch):
    import governance.run_identity as identity
    fixture = full_run
    _select(fixture)
    def fail(*args, **kwargs):
        raise ValueError('synthetic seal failure')
    monkeypatch.setattr(identity, 'seal_crt_artifacts', fail)
    with pytest.raises(ValueError, match='manifest publication failed'):
        _run(fixture)
    assert not list((fixture.root / 'recipient').glob('*/run_manifest.json'))


@pytest.mark.parametrize("route", ["shared_native", "recorded_replay"])
def test_full_runner_fresh_verified_identity_reaches_bound_chart(full_run, monkeypatch, route):
    import config_layer.production_config as prod
    from governance.run_identity import identity_digest
    from charts.shared_construction_overlay import load_shared_track
    fixture = full_run
    # New synthetic identity from the actual test projection, not an upgrade
    # of any recorded UNVERIFIED output or an admitted production claim.
    projection = deepcopy(prod.get_full_config_dict())
    digest = identity_digest(projection)
    projection['config_hash'] = digest
    metadata = deepcopy(prod.get_prod_metadata())
    metadata['config_hash'] = digest
    monkeypatch.setattr(prod, 'get_full_config_dict', lambda version=None: deepcopy(projection))
    monkeypatch.setattr(prod, 'get_prod_metadata', lambda *args, **kwargs: deepcopy(metadata))
    if route == 'shared_native':
        fixture.runner.cfg = replace(fixture.runner.cfg, decider='engine')
        fixture.runner.use_shared_construction()
    else:
        _select(fixture)
    _run(fixture)
    manifest_path, = (fixture.root / 'recipient').glob('*/run_manifest.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    assert manifest['identity']['identity_status'] == 'VERIFIED'
    assert manifest['identity']['crt_run_binding']['route'] == route
    bars = list(CandleLoader(str(fixture.data), 'XAUUSD', timeframe=fixture.timeframe).stream())
    track = load_shared_track(manifest_path.parent, run_id=manifest['run_id'], instrument='XAUUSD',
                              corpus_sha=fixture.runner.corpus.sha256,
                              base_ts=[bar.timestamp for bar in bars], timeframe=fixture.timeframe)
    assert track['identity_evidence'] == 'BOUND_VERIFIED'
    assert track['source'] == 'RECORDED:shared_constructor/schema3'
    assert len(track['states']) == 28
    assert manifest['identity']['crt_run_binding']['production_eligible'] is False


@pytest.mark.parametrize("direction,expected_pips", [(Direction.LONG, 25.0), (Direction.SHORT, 75.0)])
def test_f123_runner_preserves_same_bar_partial_evidence(full_run, monkeypatch, direction, expected_pips):
    """Actual runner/engine/journal wiring; controlled geometry and structural decision."""
    import runtime.backtest_v2 as backtest
    fixture = full_run
    build = CRTBarDriver.build
    resolve = backtest._resolve_exit
    evidence = []

    def build_position(cls, *args, **kwargs):
        driver = build(*args, **kwargs)
        # The shared fixture selects close-only; this case requires a wick TP1 fill.
        driver.engine._intrabar_exits = True
        real_build_trade = driver.engine.executor.build_trade

        def position(state, risk):
            trade = real_build_trade(state, risk)
            if trade is not None:
                trade.direction = direction
                trade.entry_price = 79.5
                trade.sl_price = 77.0 if direction == Direction.LONG else 82.0
                trade.tp1_price = 80.5 if direction == Direction.LONG else 78.5
                trade.tp2_price = 85.0 if direction == Direction.LONG else 74.0
            return trade

        monkeypatch.setattr(driver.engine.executor, "build_trade", position)
        monkeypatch.setattr(driver.engine, "_displacement_origin_kill",
                            lambda trade, candle: candle.index in (13, 25))
        return driver

    def capture(*args, **kwargs):
        if args[0] == "TRADE_STOPPED_STRUCTURAL":
            evidence.append((args[2], kwargs.get("tp1_filled_this_bar")))
        return resolve(*args, **kwargs)

    monkeypatch.setattr(CRTBarDriver, "build", classmethod(build_position))
    monkeypatch.setattr(backtest, "_resolve_exit", capture)
    _select(fixture)
    _run(fixture)
    manifest, trades, events, trace, summary = _artifacts(fixture)
    assert len(trades) == 2
    assert evidence == [("OPEN", True), ("OPEN", True)]
    assert all(row["exit_reason"] == "TP1_STRUCTURAL_STOP" for row in trades)
    assert all(float(row["pnl_pips_raw"]) == pytest.approx(expected_pips) for row in trades)
    assert sum(event["event"] == "TRADE_STOPPED_STRUCTURAL" for event in events) == 2


@pytest.mark.parametrize("full_run", [("M15","approval_bar_close"),("H4","approval_bar_close")], indirect=True)
def test_confirmation_close_full_runner_binds_price_time_and_selector(full_run):
    fixture = full_run
    _select(fixture)
    _run(fixture)
    manifest, trades, events, trace, summary = _artifacts(fixture)
    assert len(trades) == 2
    opened = [e for e in events if e["event"] == "TRADE_OPENED"]
    assert len(opened) == 2
    assert all(e["price"] == 100.75 and e["metadata"]["entry_semantics"] == "approval_bar_close"
               for e in opened)
    assert all(float(t["entry_raw"]) == 100.75 for t in trades)
    assert all(int(t["duration_candles"]) > 0 for t in trades)
    assert summary["entry_semantics"] == "approval_bar_close"
    assert all(p.to_dict()["payload"]["locked"]["selectors"]["entry_semantics"] == "approval_bar_close"
               for p in fixture.packets)

@pytest.mark.parametrize("full_run", [
    ("M15","approval_bar_legacy"),("H4","approval_bar_legacy"),
    ("M15","approval_bar_close"),("H4","approval_bar_close")], indirect=True)
def test_canonical_exit_cpu_matches_full_migrated_runner_ledger(full_run):
    import config_layer.production_config as prod
    from research.oracle.lifecycle_alignment import WalkSettings, walk_opened
    fixture=full_run
    _select(fixture)
    _run(fixture)
    manifest,trades,events,trace,summary=_artifacts(fixture)
    raw=fixture.runner.corpus.frame(parse_dates=["timestamp"])
    ep=prod.get_prod_section("execution_planner")
    settings=WalkSettings(40,float(ep["partial_tp_fraction"]),0.5,"production","ledger_blend","mark_to_close")
    walks=walk_opened(events,trace,raw,settings,crt_engine=fixture.built[-1].engine,
                      partial_tp_enabled=fixture.built[-1].engine.executor.tp1_partial,  # one authority
                      end_of_feed=True)
    assert len(walks)==len(trades)==2
    recorded={r["trade_id"]:r for r in trades}
    for walk in walks:
        actual=recorded[walk["trade_id"]]
        outcome=walk["outcome"]["outcome"]
        assert outcome["exit_price"]==pytest.approx(float(actual["exit_fill"]))
        assert outcome["outcome"]==actual["exit_reason"]
        assert outcome["duration_candles"]==int(actual["duration_candles"])
        assert outcome["rr_gross"]==pytest.approx(float(actual["pnl_rr_raw"]),abs=0.00005)
        assert walk["y_R_net"] is None

def test_full_runner_configured_shared_route_auto_selects_and_stamps(full_run):
    fixture = full_run
    prior = fixture.runner
    cfg = replace(prior.cfg, decider="engine", construction_route="shared_native")
    fixture.runner = BacktestRunner(cfg, csv_path=str(fixture.data),
        prebuilt_features=(prior.feature_vectors, prior.feature_ts_to_idx, prior._resolver_extra_arrays))
    assert fixture.runner._shared_construction_selected
    _run(fixture)
    manifest_path, = (fixture.root / "recipient").glob("*/run_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = json.loads(Path(manifest["artifacts"]["summary"]).read_text(encoding="utf-8"))
    assert manifest["identity"]["crt_run_binding"]["route"] == "shared_native"
    assert summary["construction_route"] == "shared_native"
    assert fixture.built[0].engine._construction_resolver is not None
