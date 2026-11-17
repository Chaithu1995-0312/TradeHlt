"""Same-input strategy-to-order checks; synthetic candidates are not alpha evidence."""
from copy import deepcopy
from dataclasses import replace, asdict
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pytest
import json
from pathlib import Path

from config_layer.crt_engine_v2 import Candle, CRTState, Direction, Range, SweepEvent
from features.feature_schema import CANONICAL_FEATURES
from runtime.backtest_v2 import BacktestConfig, BacktestRunner
from runtime.crt_bar_driver import CRTBarDriver
from runtime.strategy_order_boundary import BacktestOrderSession, install_feature_frame
from tests.helpers.crt_config import retest_cache_for_test


@pytest.fixture(params=['XAUUSD', 'BTCUSDT'])
def boundary(tmp_path, monkeypatch, request):
    import config_layer.production_config as prod
    import runtime.backtest_v2 as bt
    from core.engine_runner import EngineRunner
    original_section = prod.get_prod_section
    projection = deepcopy(prod.get_full_config_dict())
    registry = Path(prod.PRODUCTION_REGISTRY_DIR).resolve()
    monkeypatch.setattr(prod, '_get_registry_path', lambda version, *args, **kwargs: registry / f'{version}.json')
    monkeypatch.setattr(prod, '_ACTIVE_VERSION_FILE', registry / 'ACTIVE_VERSION')
    projection['parent_crt']['enabled'] = False
    projection['backtest']['engine_gate_enabled'] = True
    projection['backtest']['bypass_zone_invalid'] = False
    projection['feature_monitor']['drift_regime_pause_enabled'] = False
    projection['capital_management']['net_target_check_enabled'] = False
    for section in ('bar_structure_snapshot', 'layer_trace', 'bar_clock_bridge', 'crt_construction_trace'):
        projection[section] = {'enabled': False}
    section = lambda name, *args, **kwargs: deepcopy(projection[name])
    monkeypatch.setattr(prod, 'get_prod_section', section)
    monkeypatch.setattr(bt, 'get_prod_section', section)
    monkeypatch.setattr('runtime.parent_crt_feed.get_prod_section', section)
    monkeypatch.setenv('BACKTEST_ENGINE_GATE', '1')
    monkeypatch.setenv('BACKTEST_BYPASS_ZONE_INVALID', '0')
    monkeypatch.setenv('TRUST_INTRABAR_TOUCH', '1')
    monkeypatch.setattr(EngineRunner, '__init__', lambda self, config: None)
    decisions = {'value': 'ACCEPT'}
    monkeypatch.setattr(EngineRunner, 'run', lambda self, *args, **kwargs:
                        {'decision': decisions['value'], 'reason': 'controlled', 'reject_stage': 'fixture'})
    symbol = request.param
    crt = prod.get_prod_config(symbol)
    cfg = BacktestConfig.from_prod_config(
        symbol, 0.01, crt_config=crt, scorer_mode='static',
        allow_router_crt_config=False, strategy_id='')
    cfg = replace(cfg, construction_route='legacy', decider='engine',
                  entry_semantics='approval_bar_close', tp1_partial=False,
                  htf_clock_basis='count', htf_candles_per_range=4, warmup_candles=3,
                  slippage_enabled=False, simulated_spread_pct=0., gap_reset_enabled=False,
                  cost_basis='simulated', trade_ttl_candles=None)
    monkeypatch.chdir(tmp_path)
    start = datetime(2026, 1, 5, 7, 30, tzinfo=timezone.utc)
    bars = [Candle(timestamp=start + timedelta(minutes=15*i), open=100., high=101.,
                   low=99., close=100., volume=100., index=i) for i in range(12)]
    vectors = np.ones((12, len(CANONICAL_FEATURES)))
    # Controlled upstream construction only. Trade building, gates, admission,
    # sizing, exit choice and journal booking below are their real authorities.
    scenario = {'direction': Direction.LONG, 'exit': 'TP2'}

    def process(driver, candle, features):
        engine, st = driver.engine, driver.engine.state
        st.current_candle_index = driver.candle_idx
        candle.index = driver.candle_idx
        st.atr_abs = 2.
        if driver.candle_idx in (5, 9):
            direction = scenario['direction']
            st.direction = direction
            st.active_range = Range(110., 90., 100., candle.timestamp,
                                    driver.htf.current_htf_id, 'LONDON')
            disp = deepcopy(candle)
            disp.open, disp.close = (95., 103.) if direction == Direction.LONG else (105., 97.)
            disp.low, disp.high = 94., 106.
            st.displacement_candle = disp
            st.sweep_event = SweepEvent(direction, 90. if direction == Direction.LONG else 110., disp)
            st.retest_candle = deepcopy(candle)
            st.cached_features = retest_cache_for_test()
            st.risk_score = SimpleNamespace(final=0.8)
            trade = engine.executor.build_trade(st, engine.risk, entry_price=candle.close)
            assert trade is not None, engine.executor.last_build_attempt
            engine.executor.open_trade(trade, candle.timestamp)
            trade.open_candle_index = driver.candle_idx
            st.active_trade, st.current_state = trade, CRTState.EXECUTION
            return {'action': 'TRADE_OPENED', 'trade_id': trade.id, 'live_metrics': {}}
        trade = st.active_trade
        if trade is not None and trade.status == 'OPEN':
            # The same closed candle is passed unchanged on both paths.
            result, partial = engine.advance_position(candle)
            return {'action': 'TRADE_' + result, 'trade_id': trade.id,
                    'tp1_filled_this_bar': partial}
        return {'action': 'HOLD'}

    monkeypatch.setattr(CRTBarDriver, 'process', process)

    def provider(runner, candle):
        n = next(i+1 for i, bar in enumerate(bars) if bar.timestamp == candle.timestamp)
        for i, bar in enumerate(bars):
            for name in ('open', 'high', 'low', 'close', 'volume'):
                vectors[i, list(CANONICAL_FEATURES).index(name)] = getattr(bar, name)
        stamps = {bar.timestamp.strftime('%Y-%m-%d %H:%M:%S'): i for i, bar in enumerate(bars[:n])}
        install_feature_frame(runner, candle, (vectors[:n], stamps, {}, {}))

    def runner():
        from config_layer.crt_config_provenance import mark_explicit
        copied = deepcopy(cfg)
        mark_explicit(copied.crt_config, instrument=symbol, note='same-input synthetic boundary fixture')
        value = BacktestRunner(copied)
        value._monitor_available = value._orch_available = False
        return value

    return SimpleNamespace(runner=runner, provider=provider, bars=bars,
                           decisions=decisions, scenario=scenario, cfg=cfg, vectors=vectors, symbol=symbol)


@pytest.mark.parametrize('direction', [Direction.LONG, Direction.SHORT])
@pytest.mark.parametrize('exit_kind', ['TP2', 'STOPPED', 'TIMEOUT'])
def test_same_input_decisions_size_and_exits(boundary, direction, exit_kind):
    b = boundary
    b.scenario['direction'] = direction
    if exit_kind == 'TIMEOUT':
        b.cfg.trade_ttl_candles = 1
    for i in (5, 9):
        if exit_kind == 'STOPPED':
            b.bars[i].low, b.bars[i].high = 80., 120.  # spanning bar: SL first
        elif exit_kind == 'TP2':
            if direction == Direction.LONG:
                b.bars[i].high = 120.
            else:
                b.bars[i].low = 80.
    offline = b.runner()
    expected = list(offline.iter_steps(iter(deepcopy(b.bars)), 12,
                                     feature_provider=b.provider))
    live = BacktestOrderSession(b.runner(), b.provider)
    actual = []
    for bar in deepcopy(b.bars):
        step = live.push(bar)
        actual.append(step)
        if step.order is not None or step.closed:
            live.acknowledge(accepted=True)
    def normalized(steps):
        rows = [asdict(step) for step in steps]
        for row in rows:
            for closed in row['closed']:
                closed.pop('execution_intent_id', None)  # each run mints its own audit UUID
        return json.dumps(rows, sort_keys=True, default=str)
    assert normalized(actual) == normalized(expected)
    orders = [step.order for step in actual if step.order]
    closes = [row for step in actual for row in step.closed]
    assert len(orders) == len(closes) == 2  # non-vacuous: two complete trades
    assert all(row.exit_reason == exit_kind for row in closes)
    assert all(order['position_size'] > 0 for order in orders)
    assert all(order['entry_price'] == 100. for order in orders)
    assert all(order['stop_loss'] != 98.6 for order in orders)  # current-bar anchor must not leak in
    assert all(row.trade_id == order['execution_id'] for row, order in zip(closes, orders))
    live.close()


def test_fusion_refusal_never_becomes_order(boundary):
    boundary.decisions['value'] = 'REJECT'
    session = BacktestOrderSession(boundary.runner(), boundary.provider)
    steps = [session.push(bar) for bar in deepcopy(boundary.bars)]
    assert not any(step.order or step.closed for step in steps)
    assert sum(len(step.rejected) for step in steps) == 2
    assert session.runner._strategy_engine.state.active_trade is None
    session.close()


def test_missing_ack_and_failed_venue_halt_progression(boundary):
    session = BacktestOrderSession(boundary.runner(), boundary.provider)
    for bar in deepcopy(boundary.bars[:5]):
        step = session.push(bar)
    assert step.order
    with pytest.raises(RuntimeError, match='reconciliation'):
        session.push(deepcopy(boundary.bars[5]))
    session.acknowledge(accepted=False)
    with pytest.raises(RuntimeError, match='reconciliation'):
        session.push(deepcopy(boundary.bars[5]))
    session.close()


def test_stop_does_not_synthesize_exit_and_duplicate_is_refused(boundary):
    session = BacktestOrderSession(boundary.runner(), boundary.provider)
    for bar in deepcopy(boundary.bars[:5]):
        step = session.push(bar)
    session.acknowledge(accepted=True)
    with pytest.raises(ValueError, match='duplicate'):
        session.push(deepcopy(boundary.bars[4]))
    with pytest.raises(ValueError, match='reordered'):
        session.push(deepcopy(boundary.bars[3]))
    session.close()
    assert session.runner._strategy_journal.open_trade is not None
    assert not session.runner._strategy_journal.closed


def test_future_or_invalid_feature_frames_refused(boundary):
    runner = boundary.runner()
    stamps = {bar.timestamp.strftime('%Y-%m-%d %H:%M:%S'): i
              for i, bar in enumerate(boundary.bars)}
    with pytest.raises(ValueError, match='future'):
        install_feature_frame(runner, boundary.bars[0], (boundary.vectors, stamps, {}, {}))
    boundary.provider(runner, boundary.bars[0])
    key = boundary.bars[0].timestamp.strftime('%Y-%m-%d %H:%M:%S')
    invalid = boundary.vectors[:1].copy()
    invalid[0, list(CANONICAL_FEATURES).index('atr_relative')] = np.nan
    with pytest.raises(ValueError, match='invalid measurements'):
        install_feature_frame(runner, boundary.bars[0], (invalid, {key: 0}, {}, {}))
    with pytest.raises(ValueError, match='row indices'):
        install_feature_frame(runner, boundary.bars[0], (boundary.vectors[:1], {key: 7}, {}, {}))


def test_legacy_planner_cannot_submit_orders():
    from engines.live_engine import LiveEngineConfig
    from runtime.live_engine_hook import HookedLiveEngine
    hook = HookedLiveEngine(LiveEngineConfig(enabled=False), hook_submit_orders=True)
    with pytest.raises(RuntimeError, match='canonical'):
        hook.process({}, None, None)


def test_paper_and_research_percentage_projection_share_the_same_authority():
    from core.position_sizing import account_change_pct
    from research.passive_benchmark import account_change_pct as report_projection
    assert report_projection is account_change_pct
    assert report_projection(100000., 104500.) == 4.5


def test_operational_account_limits_use_candle_day_and_keep_three_loss_stop():
    from unittest.mock import MagicMock
    from core.ultron_live_adapter import UltronLiveAdapter
    gate = MagicMock()
    gate.is_tripped.return_value = False
    gate.config = {'max_trades_per_day': 10}
    gate.gate_limit.side_effect = lambda key: {'max_daily_loss_pct': 4.5,
                                               'max_portfolio_risk_pct': 3.0}[key]
    adapter = UltronLiveAdapter(gate, paper_balance=100000.)
    timestamp = datetime(2026, 1, 5, 10, tzinfo=timezone.utc)
    for _ in range(3):
        assert adapter.preflight('XAUUSD', event_time=timestamp, risk_pct=1.5)['decision'] == 'pass'
        adapter.register_fill(SimpleNamespace(symbol='XAUUSD', risk_pct=1.5), 1.5)
        adapter.register_model_close(SimpleNamespace(instrument='XAUUSD', pnl_inr_net=-1500.,
                                                     closed_at=timestamp), initial_capital=100000.)
    assert adapter.preflight('XAUUSD', event_time=timestamp, risk_pct=1.5)['risk_reason'] == 'daily_loss_limit'
    assert adapter.preflight('XAUUSD', event_time=timestamp+timedelta(days=1), risk_pct=1.5)['decision'] == 'pass'
    assert adapter.preflight('XAUUSD', event_time=timestamp+timedelta(days=1), risk_pct=3.1)['risk_reason'] == 'over_exposure'


def test_same_admitted_orders_reach_actual_order_manager(boundary, tmp_path, monkeypatch):
    import asyncio
    from unittest.mock import MagicMock
    from tests.test_live_rail_orchestrator import _cfg, _ctx, _closed_bar, StubHook
    from live.order_manager import OrderManager, PaperVenueExecutor
    from runtime.live_rail_orchestrator import LiveRailOrchestrator
    b = boundary
    for i in (5, 9):
        b.bars[i].high = 120.
    ctx = _ctx(_cfg(tmp_path / 'unused.jsonl', symbol=b.symbol), StubHook(), tmp_path)
    ctx.feeder.push = lambda bar: None  # controlled synthetic pipeline supplied by b.provider
    ctx.strategy = BacktestOrderSession(b.runner(), b.provider)
    ctx.orders = OrderManager(PaperVenueExecutor(), dry_run=True, fill_timeout_s=5.,
                              allow_partial=False, tp1_partial=False)
    ctx.orders._ex.send = MagicMock(wraps=ctx.orders._ex.send)
    ctx.orders._ex.close = MagicMock(wraps=ctx.orders._ex.close)
    rail = LiveRailOrchestrator(ctx, report_path=tmp_path / 'audit.jsonl')
    bars = [replace(_closed_bar(i), candle=deepcopy(bar), symbol=b.symbol,
                    period_start=bar.timestamp, period_end=bar.timestamp+timedelta(minutes=15))
            for i, bar in enumerate(b.bars)]
    asyncio.run(rail.run_bars(bars))
    assert not rail._strategy_halted
    assert not ctx.hook.calls  # the independent planner must not run
    records = [json.loads(row) for row in (tmp_path / 'audit.jsonl').read_text().splitlines()]
    fills = [row for row in records if row['kind'] == 'STRATEGY_FILL']
    assert len(fills) == ctx.orders._ex.send.call_count == ctx.orders._ex.close.call_count == 2
    for call, row in zip(ctx.orders._ex.send.call_args_list, fills):
        plan = row['plan']
        assert call.kwargs['qty'] == plan['position_size']
        assert call.kwargs['sl'] == plan['stop_loss']
        assert call.kwargs['tp'] == plan['take_profit_2']
    assert rail.paper_report()['account_balance_inr'] == ctx.strategy.runner._strategy_journal.cap.current_capital
    assert not rail.paper_report()['open_execution_ids']
    ctx.strategy.close()


def test_config_drift_is_refused_before_next_bar(boundary):
    config = {'test_snapshot': 1}
    session = BacktestOrderSession(boundary.runner(), boundary.provider,
                                   config_snapshot=lambda: config)
    session.push(deepcopy(boundary.bars[0]))
    config['test_snapshot'] = 2
    with pytest.raises(RuntimeError, match='configuration changed'):
        session.push(deepcopy(boundary.bars[1]))
    session.close()


def test_journal_size_refusal_cannot_reach_venue(boundary, monkeypatch):
    from runtime.backtest_v2 import CapitalCurve
    monkeypatch.setattr(CapitalCurve, 'position_size', lambda *a, **kw: 0.)
    session = BacktestOrderSession(boundary.runner(), boundary.provider)
    steps = [session.push(bar) for bar in deepcopy(boundary.bars)]
    assert not any(step.order or step.closed for step in steps)
    assert sum(len(step.rejected) for step in steps) == 2
    assert session.runner._strategy_journal.cap.current_capital == session.runner.cfg.initial_capital
    session.close()


def test_real_pipeline_closed_prefix_matches_batch_and_shared_route(monkeypatch):
    """Actual feature producer/active route, separate from controlled-candidate tests."""
    from runtime.live_rail_feeder import LiveRailFeeder
    from features.feature_pipeline import FeaturePipeline
    from features.market_calendar import calendar_for_instrument
    from tests.test_live_rail_orchestrator import _closed_bar
    feeder = LiveRailFeeder(symbol='XAUUSD', timeframe='M15')
    bars = [_closed_bar(i) for i in range(90)]
    prices = np.random.default_rng(20261104).normal(2000., 2., len(bars))
    for i, bar in enumerate(bars):
        bar.candle.open = bar.candle.close = float(prices[i])
        bar.candle.high, bar.candle.low = float(prices[i]+1.), float(prices[i]-1.)
        bar.candle.volume = 100. + i % 7
    session = BacktestOrderSession.from_prod_config('XAUUSD', 'M15', feeder.install_strategy_features)
    prefix_vectors = None
    steps = []
    for i, bar in enumerate(bars):
        feeder.push(bar)
        step = session.push(bar.candle)
        steps.append(step)
        # This bounded fixture supplies no forced approvals. Any natural order
        # is a recorded strategy event, never a venue fill in this test.
        if step.order or step.closed:
            session.acknowledge(accepted=True)
        if i == 82:
            prefix_vectors = feeder._strategy_frame[0].copy()
    frame = feeder._bars_to_frame()
    frame.attrs['instrument'] = 'XAUUSD'
    enriched, batch = FeaturePipeline(frame, calendar=calendar_for_instrument('XAUUSD'),
                                       timeframe='M15').run()
    np.testing.assert_allclose(prefix_vectors, batch[:len(prefix_vectors)], rtol=0., atol=0.)
    np.testing.assert_allclose(session.runner.feature_vectors, batch, rtol=0., atol=0.)
    assert len(steps) == len(bars)  # warmup is never skipped at the strategy boundary
    from runtime.backtest_v2 import DEFAULT_SCORER_MODE
    assert session.runner.cfg.scorer_mode == DEFAULT_SCORER_MODE
    engine = session.runner._strategy_engine
    assert engine._required_construction_route == 'shared_native'
    assert engine.executor.sl_anchor == 'displacement'
    session.close()


@pytest.mark.parametrize('failure', ['venue', 'audit', 'close'])
def test_venue_refusal_halts_instead_of_inventing_a_fill(boundary, tmp_path, failure, caplog):
    import asyncio
    from unittest.mock import MagicMock
    from tests.test_live_rail_orchestrator import _cfg, _ctx, _closed_bar, StubHook
    from runtime.live_rail_orchestrator import LiveRailOrchestrator
    from live.order_manager import OrderManager, PaperVenueExecutor
    b = boundary
    b.bars[5].high = 120.
    ctx = _ctx(_cfg(tmp_path/'unused.jsonl', symbol=b.symbol), StubHook(), tmp_path)
    ctx.feeder.push = lambda bar: None
    ctx.strategy = BacktestOrderSession(b.runner(), b.provider)
    ctx.orders = OrderManager(PaperVenueExecutor(), dry_run=True, fill_timeout_s=5.,
                              allow_partial=False, tp1_partial=False)
    if failure == 'venue':
        ctx.orders._ex.send = MagicMock(return_value=None)
    else:
        ctx.orders._ex.send = MagicMock(wraps=ctx.orders._ex.send)
    if failure == 'close':
        ctx.orders._ex.close = MagicMock(return_value=False)
    rail = LiveRailOrchestrator(ctx, report_path=tmp_path/'refused.jsonl')
    if failure == 'audit':
        def unavailable(record):
            raise OSError('controlled audit failure')
        rail._audit = unavailable
    bars = [replace(_closed_bar(i), candle=deepcopy(bar), symbol=b.symbol,
                    period_start=bar.timestamp, period_end=bar.timestamp+timedelta(minutes=15))
            for i, bar in enumerate(b.bars)]
    asyncio.run(asyncio.wait_for(rail.run_bars(bars), timeout=5.))
    assert rail._strategy_halted
    assert ctx.orders._ex.send.call_count == 1
    if failure == 'venue':
        assert not rail._strategy_open
    else:
        assert len(rail._strategy_open) == 1
    if failure == 'audit':
        assert 'audit unavailable' in caplog.text
    else:
        assert 'STRATEGY_RECONCILIATION_REQUIRED' in (tmp_path/'refused.jsonl').read_text()
    ctx.strategy.close()
