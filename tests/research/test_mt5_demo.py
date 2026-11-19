"""No terminal or network: exercise the real demo adapter with a controlled SDK."""
from copy import deepcopy
import json
from types import SimpleNamespace as NS
from datetime import datetime, timezone
import threading
import time

import pytest

from src.research import mt5_demo as demo
from uat import safety_state as safety


class MT5:
    ACCOUNT_TRADE_MODE_DEMO = 0
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    ORDER_FILLING_FOK, ORDER_FILLING_IOC = 0, 1
    TRADE_ACTION_DEAL, ORDER_TIME_GTC = 1, 0
    TRADE_RETCODE_DONE, TRADE_RETCODE_DONE_PARTIAL = 10009, 10010
    TRADE_RETCODE_PLACED, TRADE_RETCODE_TIMEOUT = 10008, 10012
    TRADE_RETCODE_CONNECTION, TRADE_RETCODE_ERROR = 10031, 10011

    def __init__(self):
        self.account = NS(login=12345582, server='TEST-Demo', trade_mode=0, currency='USD',
            balance=199.17, equity=199.17, margin_free=199.17, trade_allowed=True, trade_expert=True)
        self.terminal = NS(connected=True, trade_allowed=True, tradeapi_disabled=False)
        self.symbol = NS(name='BTCUSD', description='SYNTHETIC test contract', visible=True,
            volume_min=.01, volume_step=.01, volume_max=10., trade_contract_size=1.,
            point=.01, trade_tick_size=.01, currency_profit='USD', filling_mode=1)
        self.quote = NS(ask=100., bid=99.99, time_msc=int(time.time()*1000))
        self.positions, self.orders, self.deals = (), (), ()
        self.sent = []
        self.check_code = 0
        self.result_code = self.TRADE_RETCODE_DONE

    def initialize(self, **kwargs): return True
    def shutdown(self): pass
    def account_info(self): return self.account
    def terminal_info(self): return self.terminal
    def symbols_get(self): return (self.symbol,)
    def symbol_info(self, symbol): return self.symbol
    def symbol_info_tick(self, symbol): return self.quote
    def symbol_select(self, symbol, selected): return True
    def positions_get(self): return self.positions
    def orders_get(self): return self.orders
    def history_deals_get(self, *args): return self.deals
    def order_calc_profit(self, direction, symbol, lots, entry, sl): return -10.
    def order_calc_margin(self, *args): return 20.
    def order_check(self, request): return NS(retcode=self.check_code)
    def order_send(self, request):
        self.sent.append(deepcopy(request))
        if self.result_code is None: return None
        return NS(retcode=self.result_code, deal=99, order=98, volume=request['volume'],
                  price=request['price'], comment='TEST')


@pytest.fixture
def setup(tmp_path, monkeypatch):
    mt = MT5()
    monkeypatch.setattr(demo, '_sdk', lambda: mt)
    monkeypatch.setattr(demo, 'STATE', tmp_path/'demo'/'state.json')
    monkeypatch.setattr(safety, 'DEFAULT_PATH', tmp_path/'safety.json')
    safety.command('initialize', 'test-arm-demo', reviewed=True, expected_revision=0)
    config, _ = demo._config()
    config = deepcopy(config)
    config['capital_management']['active_account'] = 'B'  # these cases are sized for account B's limits
    config['instrument_specs']['BTCUSD'] = {
        'contract_size': 1., 'lot_min': .01, 'lot_step': .01, 'lot_max': 10.,
        'round_trip_cost': {'half_spread': .01, 'commission': .01, 'entry_slippage': .01,
            'stop_slippage': .01, 'entry_slippage_basis': 'MEASURED', 'status': 'MEASURED',
            'source': 'SYNTHETIC TEST ONLY'}}
    identity = {'version': 'TEST', 'sha256': 'test-hash'}
    monkeypatch.setattr(demo, '_config', lambda: (deepcopy(config), identity.copy()))
    policy = demo._policy()
    policy['clock_id'] = 'constructed_utc'
    policy['budget_basis'] = 'NOTIONAL'
    policy['contracts'] = {'TEST-Demo/BTCUSD': {'spec_key': 'BTCUSD', 'source': 'SYNTHETIC TEST ONLY'}}
    monkeypatch.setattr(demo, '_policy', lambda: deepcopy(policy))
    demo.snapshot(connect=True)
    return mt, config, policy


@pytest.mark.parametrize('moment,day', [
    (datetime(2026, 7, 15, 20, 59, tzinfo=timezone.utc), (2026, 7, 15)),  # server UTC+3: 23:59
    (datetime(2026, 7, 15, 21, 0, tzinfo=timezone.utc), (2026, 7, 16)),   # server midnight, still Jul 15 in UTC
    (datetime(2026, 1, 15, 21, 59, tzinfo=timezone.utc), (2026, 1, 15)),  # server UTC+2: 23:59
    (datetime(2026, 1, 15, 22, 0, tzinfo=timezone.utc), (2026, 1, 16)),
])
def test_daily_loss_day_rolls_at_broker_server_midnight(moment, day):
    from data_ingestion.clock_contract import parse_clock_defs
    raw = json.loads((demo.ROOT/'configs/data_provenance/ohlcv_clock_registry.json').read_text(encoding='utf-8'))
    clock = parse_clock_defs(raw['clocks'])['mt5_icmarkets_xau']
    assert demo._server_day(moment, clock) == datetime(*day).date()


def proposal(**changes):
    return {'symbol': 'BTCUSD', 'side': 'BUY', 'volume': '1', 'sl': '90', 'tp': '170', **changes}


def order(preview, request_id='demo-send-1'):
    return {'preview_id': preview['preview_id'], 'request_id': request_id, 'reviewed': True}


def test_verified_account_snapshot_redacts_login_and_reports_broker_data(setup):
    mt, _, _ = setup
    value = demo.snapshot()
    assert value['account']['mode'] == 'DEMO'
    assert value['account']['login_tail'] == '5582'
    assert '12345582' not in json.dumps(value)
    assert value['positions'] == [] and value['deals'] == []
    assert not mt.sent


@pytest.mark.parametrize('mode', [1, 2])
def test_real_and_contest_accounts_refused_even_after_preview(setup, mode):
    mt, _, _ = setup
    preview = demo.preview(proposal())['preview']
    mt.account.trade_mode = mode
    with pytest.raises(PermissionError, match='DEMO'):
        demo.submit(order(preview))
    with pytest.raises(PermissionError): demo.snapshot(connect=True)
    assert not mt.sent


def test_account_switch_cannot_rebind_or_send(setup):
    mt, _, _ = setup
    preview = demo.preview(proposal())['preview']
    mt.account.login += 1
    with pytest.raises(PermissionError, match='account changed'): demo.submit(order(preview))
    with pytest.raises(PermissionError): demo.snapshot(connect=True)
    assert not mt.sent


def test_actual_send_is_reviewed_durable_and_idempotent(setup):
    mt, _, _ = setup
    preview = demo.preview(proposal())['preview']
    assert not mt.sent
    original = mt.order_send
    def send(request):
        assert demo._load()['requests']['demo-send-1']['status'] == 'SENDING'
        return original(request)
    mt.order_send = send
    first = demo.submit(order(preview))
    assert first['receipt']['status'] == 'FILLED'
    assert demo.submit(order(preview)) == first
    assert len(mt.sent) == 1 and mt.sent[0]['sl'] == 90 and mt.sent[0]['tp'] == 170
    with pytest.raises(ValueError, match='already submitted'): demo.submit(order(preview, 'demo-send-2'))
    assert len(mt.sent) == 1


@pytest.mark.parametrize('code,status', [(None, 'UNKNOWN'), (10012, 'UNKNOWN'),
    (10031, 'UNKNOWN'), (10010, 'PARTIAL_FILL'), (10008, 'PENDING'), (10006, 'BROKER_REJECTED')])
def test_retcode_states_and_ambiguous_send_never_retry(setup, code, status):
    mt, _, _ = setup
    preview = demo.preview(proposal())['preview']
    mt.result_code = code
    assert demo.submit(order(preview))['receipt']['status'] == status
    demo.submit(order(preview))
    assert len(mt.sent) == 1
    if status in ('UNKNOWN', 'PENDING'):
        with pytest.raises(ValueError, match='unresolved'): demo.preview(proposal())


def test_lost_response_reconciles_from_broker_deal_without_resending(setup):
    mt, _, _ = setup
    preview = demo.preview(proposal())['preview']
    mt.result_code = None
    demo.submit(order(preview))
    mt.deals = (NS(ticket=99, order=98, position_id=97, symbol='BTCUSD', type=0,
        entry=0, volume=1., price=100., profit=0., commission=-.1, swap=0., fee=0.,
        time=int(time.time()), magic=20261101, comment=mt.sent[0]['comment']),)
    result = demo.snapshot()
    assert result['requests'][0]['status'] == 'BROKER_DEAL_OBSERVED'
    assert result['deals'][0]['tool_owned']
    demo.submit(order(preview))
    assert len(mt.sent) == 1


def test_halt_between_review_and_submit_blocks_final_order(setup):
    mt, _, _ = setup
    preview = demo.preview(proposal())['preview']
    safety.command('halt', 'halt-demo-test')
    with pytest.raises(ValueError, match='halted'): demo.submit(order(preview))
    assert not mt.sent


@pytest.mark.parametrize('change,match', [
    ({'volume': '.015'}, 'step'), ({'volume': '2'}, 'investment cap'),
    ({'sl': '110'}, 'bracket'), ({'tp': '120'}, 'net_target'),
    ({'volume': 'NaN'}, 'finite'), ({'volume': True}, 'positive'),
    ({'sl': '90.001'}, 'price grid')])
def test_invalid_or_account_incompatible_requests_are_not_sent(setup, change, match):
    mt, _, _ = setup
    with pytest.raises(ValueError, match=match): demo.preview(proposal(**change))
    assert not mt.sent


def test_contract_and_costs_cannot_alias_binance(setup):
    mt, config, policy = setup
    policy['contracts'] = {}
    with pytest.raises(ValueError, match='No reviewed MT5 contract'): demo.preview(proposal())
    policy['contracts'] = {'TEST-Demo/BTCUSD': {'spec_key': 'BTCUSDT', 'source': 'TEST'}}
    with pytest.raises(ValueError, match='aliases'): demo.preview(proposal())
    assert not mt.sent


def test_history_failure_is_unknown_not_empty(setup):
    mt, _, _ = setup
    mt.positions = None
    with pytest.raises(ValueError, match='exposure is unknown'): demo.snapshot()
    with pytest.raises(ValueError): demo.preview(proposal())
    assert not mt.sent


def test_preflight_refreshes_quotes_account_and_config_before_send(setup):
    mt, config, _ = setup
    preview = demo.preview(proposal())['preview']
    mt.quote.time_msc -= 60000
    with pytest.raises(ValueError, match='fresh'): demo.submit(order(preview))
    mt.quote.time_msc = int(time.time()*1000)
    config['instrument_specs']['BTCUSD']['lot_step'] = .1
    with pytest.raises(ValueError, match='differs'): demo.submit(order(preview))
    assert not mt.sent


def test_disabled_algo_and_failed_broker_checks_refuse_orders(setup):
    mt, _, _ = setup
    mt.terminal.tradeapi_disabled = True
    with pytest.raises(ValueError, match='algorithmic'): demo.preview(proposal())
    mt.terminal.tradeapi_disabled = False
    mt.check_code = 10016
    with pytest.raises(ValueError, match='Broker order check refused'): demo.preview(proposal())
    assert not mt.sent


def test_api_requires_typed_actions_and_no_credentials(setup):
    from src.control_plane.operations import execute
    with pytest.raises(ValueError, match='no credentials'): execute('mt5/connect', {'password': 'TEST'})
    result = execute('mt5/preview', proposal())
    assert result['preview']['request']['symbol'] == 'BTCUSD'
    with pytest.raises(ValueError): execute('mt5/submit', {'reviewed': False})


def test_final_boundary_rechecks_account_after_broker_preflight(setup):
    mt, _, _ = setup
    row = demo.preview(proposal())['preview']
    original = mt.order_check
    def switch(request):
        result = original(request)
        mt.account.trade_mode = 2
        return result
    mt.order_check = switch
    with pytest.raises(PermissionError, match='DEMO'): demo.submit(order(row))
    assert not mt.sent


def test_submit_requires_review_and_uses_current_revision_of_policy(setup):
    mt, _, policy = setup
    row = demo.preview(proposal())['preview']
    with pytest.raises(ValueError, match='Review'): demo.submit({**order(row), 'reviewed': False})
    policy['deviation_points'] += 1
    with pytest.raises(ValueError, match='policy changed'): demo.submit(order(row))
    assert not mt.sent


def test_expired_preview_or_unmeasured_costs_never_send(setup):
    mt, config, _ = setup
    row = demo.preview(proposal())['preview']
    state = demo._load()
    state['previews'][row['preview_id']]['expires_at'] = time.time()-1
    demo._save(state)
    with pytest.raises(ValueError, match='expired'): demo.submit(order(row))
    config['instrument_specs']['BTCUSD']['round_trip_cost']['status'] = 'UNMEASURED'
    with pytest.raises(ValueError, match='unpriced'): demo.preview(proposal())
    assert not mt.sent


def test_existing_external_exposure_and_insufficient_margin_refuse_entry(setup):
    mt, _, _ = setup
    mt.orders = (NS(ticket=7, symbol='BTCUSD', type=2, volume_current=1., price_open=80.,
                    sl=70., tp=130., time_setup=int(time.time()), magic=999, comment='external'),)
    assert demo.snapshot()['orders'][0]['tool_owned'] is False
    with pytest.raises(ValueError, match='Existing demo exposure'): demo.preview(proposal())
    mt.orders = ()
    mt.account.margin_free = 1.
    with pytest.raises(ValueError, match='margin check'): demo.preview(proposal())
    assert not mt.sent


def test_broker_realized_losses_enforce_configured_daily_stop(setup):
    mt, _, _ = setup
    mt.deals = (NS(ticket=11, order=12, position_id=13, symbol='BTCUSD', type=1,
        entry=1, volume=1., price=90., profit=-120., commission=-1., swap=0., fee=0.,
        time=int(time.time()), magic=999, comment='external loss'),)
    with pytest.raises(ValueError, match='kill_switch'): demo.preview(proposal())
    assert not mt.sent
    # Loss latch survives a broker-history change; automatic state is demo-local.
    mt.deals = ()
    with pytest.raises(ValueError, match='kill_switch_active'): demo.preview(proposal())
    assert safety.status()['tripped'] is False


def test_demo_assumptions_refused_by_default_cost_and_risk_consumers(setup):
    from execution.primitives.costs import ComponentCostModel, UnmeasuredCostError
    from core.position_sizing import stop_round_trip_cost_per_unit
    _, config, _ = setup
    block = config['instrument_specs']['BTCUSD']['round_trip_cost']
    block['status'] = 'DEMO_ASSUMPTION'
    with pytest.raises(UnmeasuredCostError): ComponentCostModel.from_spec_block(block, instrument='BTCUSD')
    with pytest.raises(UnmeasuredCostError): stop_round_trip_cost_per_unit(config['instrument_specs'], 'BTCUSD', consumer='TEST')
    model = ComponentCostModel.from_spec_block(block, instrument='BTCUSD', allow_demo_assumptions=True)
    assert model.status == 'DEMO_ASSUMPTION' and model.cost_price(exit_kind='SL_HIT') > 0
    assert demo.preview(proposal())['preview']['cost_model']['status'] == 'DEMO_ASSUMPTION'


def test_reviewed_margin_budget_replaces_only_notional_cap(setup):
    mt, config, policy = setup
    policy['budget_basis'] = 'MARGIN'
    row = demo.preview(proposal(volume='2', margin_budget_usd='25'))['preview']
    assert row['notional_inr'] > 10000 and row['margin_budget_usd'] == 25
    with pytest.raises(ValueError, match='margin exceeds'): demo.preview(proposal(margin_budget_usd='10'))
    with pytest.raises(ValueError, match='net_target'): demo.preview(proposal(tp='120', margin_budget_usd='25'))
    with pytest.raises(ValueError, match='risk admission'): demo.preview(proposal(sl='50', volume='1', margin_budget_usd='25'))
    assert not mt.sent


def test_declared_broker_clock_normalizes_summer_and_winter_without_fixed_offsets(setup):
    _, _, policy = setup
    policy['clock_id'] = 'mt5_icmarkets_xau'
    summer = datetime(2026, 7, 1, 15, tzinfo=timezone.utc).timestamp()
    winter = datetime(2026, 11, 1, 15, tzinfo=timezone.utc).timestamp()
    assert demo._utc_epoch(summer, policy, 'ICMarketsSC-Demo') == datetime(2026, 7, 1, 12, tzinfo=timezone.utc).timestamp()
    assert demo._utc_epoch(winter, policy, 'ICMarketsSC-Demo') == datetime(2026, 11, 1, 13, tzinfo=timezone.utc).timestamp()
    with pytest.raises(ValueError, match='clock does not match'): demo._utc_epoch(winter, policy, 'OTHER-Demo')


def test_terminal_io_does_not_delay_global_halt(setup):
    mt, _, _ = setup
    entered, release, halted = threading.Event(), threading.Event(), threading.Event()
    def initialize(**kwargs):
        entered.set()
        assert release.wait(3)
        return True
    mt.initialize = initialize
    worker = threading.Thread(target=demo.snapshot)
    worker.start()
    assert entered.wait(2)
    def halt():
        safety.command('halt', 'halt-during-terminal-io')
        halted.set()
    other = threading.Thread(target=halt)
    other.start()
    try:
        assert halted.wait(1), 'Read-only terminal I/O held the global safety mutex'
    finally:
        release.set()
        worker.join(3)
        other.join(3)
    assert not mt.sent
