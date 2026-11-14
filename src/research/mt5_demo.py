"""Research-only, account-bound MT5 DEMO orders. No production activation.

The SDK owns prices, fills, positions and deal P&L. Canonical account/risk/cost
authorities own admission. A preview is not an order; ambiguous sends never retry.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import time
import threading
import uuid

from uat.safety_state import entry_guard, locked, status as safety_status, unregister

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / 'configs/research/mt5_demo.json'
STATE = ROOT / 'logs/mt5_demo/state.json'
_mutex = threading.RLock()


@contextmanager
def _state_lock():
    # Terminal I/O must not hold the shared safety mutex and delay a halt command.
    with _mutex, locked(STATE, serialize=False):
        yield


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _policy():
    value = json.loads(POLICY.read_text(encoding='utf-8'))
    for key in ('initialize_timeout_ms', 'magic', 'deviation_points',
                'max_quote_age_seconds', 'preview_ttl_seconds', 'history_days'):
        if not isinstance(value[key], int) or value[key] <= 0:
            raise ValueError(f'Invalid demo policy: {key}')
    if not isinstance(value['contracts'], dict):
        raise ValueError('Invalid demo contract declarations')
    if value['history_days'] < 7:
        raise ValueError('Demo loss checks require at least seven days of broker history')
    return value


def _config():
    from src.control_plane.research_execution import _config as load
    return load()


def _server_day(moment, clock):
    """Broker-server calendar day of a UTC moment: prop-firm daily loss limits reset at server midnight."""
    from data_ingestion.clock_contract import from_utc_scalar
    return from_utc_scalar(moment, clock).date()


def _clock(policy, server):
    from data_ingestion.clock_contract import parse_clock_defs
    raw = json.loads((ROOT/'configs/data_provenance/ohlcv_clock_registry.json').read_text(encoding='utf-8'))
    clock = parse_clock_defs(raw['clocks'])[policy['clock_id']]
    if clock.server and clock.server != server:
        raise ValueError('Configured broker clock does not match the demo server')
    return clock


def _utc_epoch(raw, policy, server):
    from data_ingestion.clock_contract import to_utc_scalar
    wall = datetime.fromtimestamp(raw, timezone.utc).replace(tzinfo=None)
    return to_utc_scalar(wall, _clock(policy, server)).replace(tzinfo=timezone.utc).timestamp()


def _load():
    if not STATE.exists():
        return {'binding': None, 'previews': {}, 'requests': {}}
    state = json.loads(STATE.read_text(encoding='utf-8'))
    if not isinstance(state.get('requests'), dict) or not isinstance(state.get('previews'), dict):
        raise ValueError('Corrupt demo state; order submission blocked')
    if not state.get('binding') and state['requests']:
        raise ValueError('Demo account binding is missing for recorded orders')
    for receipt in state['requests'].values():
        if not isinstance(receipt, dict) or receipt.get('status') not in (
            'SENDING', 'UNKNOWN', 'PENDING', 'FILLED', 'PARTIAL_FILL', 'BROKER_REJECTED',
            'BROKER_DEAL_OBSERVED', 'BROKER_POSITION_OBSERVED'):
            raise ValueError('Corrupt demo order receipt; submission blocked')
    return state


def _save(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix('.tmp')
    with temp.open('w', encoding='utf-8') as stream:
        json.dump(state, stream, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, STATE)


def _sdk():
    import MetaTrader5
    return MetaTrader5


def _account(mt, binding=None, *, trading=False):
    account, terminal = mt.account_info(), mt.terminal_info()
    if account is None or terminal is None or not terminal.connected:
        raise ValueError('MT5 terminal or account is unavailable')
    if account.trade_mode != mt.ACCOUNT_TRADE_MODE_DEMO:
        raise PermissionError('Only MT5 DEMO accounts are permitted')
    identity = {'fingerprint': _hash([account.server, account.login]),
                'server': account.server, 'login_tail': str(account.login)[-4:]}
    if binding and identity != binding:
        raise PermissionError('MT5 account changed; orders and monitoring are blocked')
    if trading and (not account.trade_allowed or not account.trade_expert
                    or not terminal.trade_allowed or terminal.tradeapi_disabled):
        raise ValueError('Enable algorithmic trading in the verified demo terminal')
    return account, identity


@contextmanager
def _terminal(policy, state, *, bind=False):
    mt = _sdk()
    if not mt.initialize(path=policy['terminal_path'], timeout=policy['initialize_timeout_ms']):
        raise ValueError('Cannot attach to the configured MT5 terminal')
    try:
        if not bind and not state['binding']:
            raise ValueError('Connect the demo terminal first')
        account, identity = _account(mt, state['binding'])
        if bind:
            state['binding'] = identity
        yield mt, account
    finally:
        mt.shutdown()  # Detaches Python; does not close terminal or positions.


def _rows(value, label, fields):
    if value is None:
        raise ValueError(f'MT5 {label} unavailable; exposure is unknown')
    return [{key: getattr(row, key) for key in fields} for row in value]


def _broker(mt, policy):
    now = datetime.now(timezone.utc)
    positions = _rows(mt.positions_get(), 'positions',
        ('ticket', 'identifier', 'symbol', 'type', 'volume', 'price_open', 'price_current',
         'sl', 'tp', 'profit', 'swap', 'time', 'magic', 'comment'))
    orders = _rows(mt.orders_get(), 'orders', ('ticket', 'symbol', 'type', 'volume_current',
        'price_open', 'sl', 'tp', 'time_setup', 'magic', 'comment'))
    from data_ingestion.clock_contract import from_utc_scalar
    account = mt.account_info()
    clock = _clock(policy, account.server)
    start_wall = from_utc_scalar(now-timedelta(days=policy['history_days']), clock).replace(tzinfo=timezone.utc)
    end_wall = from_utc_scalar(now, clock).replace(tzinfo=timezone.utc)
    deals = _rows(mt.history_deals_get(start_wall, end_wall), 'deal history',
        ('ticket', 'order', 'position_id', 'symbol', 'type', 'entry', 'volume', 'price',
         'profit', 'commission', 'swap', 'fee', 'time', 'magic', 'comment'))
    for row in positions + orders + deals:
        row['tool_owned'] = row['magic'] == policy['magic']
        key = 'time_setup' if 'time_setup' in row else 'time'
        row['time_utc'] = _utc_epoch(row[key], policy, account.server)
    return {'positions': positions, 'orders': orders, 'deals': deals,
            'observed_at': now.isoformat(), 'history_days': policy['history_days']}


def _reconcile(state, broker, policy):
    for receipt in state['requests'].values():
        if receipt['status'] not in ('SENDING', 'UNKNOWN', 'PENDING'):
            continue
        comment = receipt['request']['comment']
        matches = [r for r in broker['deals'] if r['tool_owned'] and r['comment'] == comment
                   and r['symbol'] == receipt['request']['symbol']
                   and r['entry'] == 0]
        if matches:
            receipt['status'] = 'BROKER_DEAL_OBSERVED'
            receipt['deals'] = [r['ticket'] for r in matches]
        elif any(r['tool_owned'] and r['comment'] == comment for r in broker['positions']):
            receipt['status'] = 'BROKER_POSITION_OBSERVED'
        elif any(r['tool_owned'] and r['comment'] == comment for r in broker['orders']):
            receipt['status'] = 'PENDING'
        else:
            receipt['status'] = 'UNKNOWN'


def snapshot(*, connect=False):
    from core.position_sizing import AccountRules, NetTargetPolicy
    with _state_lock():
        state, policy = _load(), _policy()
        if not state['binding'] and not connect:
            return {'ok': True, 'connected': False, 'requests': list(state['requests'].values())}
        with _terminal(policy, state, bind=connect) as (mt, account):
            # Persist the verified binding even if a later history read fails.
            _save(state)
            broker = _broker(mt, policy)
            _reconcile(state, broker, policy)
            _save(state)
            symbols = mt.symbols_get()
            if symbols is None:
                raise ValueError('MT5 symbol list unavailable')
            candidates = [s for s in symbols if s.visible or s.name in ('BTCUSD', 'BTCUSDT', 'XAUUSD')]
            candidates.sort(key=lambda s: (s.name not in ('BTCUSD', 'XAUUSD'), s.name))
            config, config_identity = _config()
            cm = config['capital_management']
            rules = AccountRules.from_capital_management(cm, consumer='mt5_demo_monitor')
            net = NetTargetPolicy.from_capital_management(cm, consumer='mt5_demo_monitor')
            return {'ok': True, 'connected': True, 'account': {**state['binding'],
                'currency': account.currency, 'balance': account.balance, 'equity': account.equity,
                'margin_free': account.margin_free, 'mode': 'DEMO'}, **broker,
                'account_limits': {'config': config_identity, 'capital_inr': rules.capital_inr,
                    'investment_cap_inr': rules.investment_inr, 'max_stop_inr': rules.max_sl_inr,
                    'min_net_target_inr': net.min_net_target_inr(rules.capital_inr) if net else None,
                    'usd_inr_rate': cm['usd_to_inr_rate']},
                'budget_basis': policy['budget_basis'], 'suggested_order': policy.get('suggested_order'),
                'symbols': [{'symbol': s.name, 'description': s.description,
                    'lot_min': s.volume_min, 'lot_step': s.volume_step,
                    'configured': f'{account.server}/{s.name}' in policy['contracts']}
                    for s in candidates[:200]],
                'requests': list(state['requests'].values())[-100:]}


def _number(value, name):
    if isinstance(value, bool):
        raise ValueError(f'{name} must be a positive number')
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f'{name} must be a positive finite number')
    return result


def _admit(mt, account, body, policy, state):
    """Re-run complete admission on preview and immediately before order_send."""
    from core.position_sizing import (AccountRules, NetTargetPolicy, instrument_spec,
        floor_to_lot_step, usd_quote_pnl_inr, stop_round_trip_cost_per_unit,
        evaluate_net_target)
    from core.ultron_risk_gate import UltronRiskGate
    from config_layer.crt_engine_v2 import Trade, Direction
    from src.research.passive_benchmark import account_change_pct
    from src.control_plane.research_execution import priced_specs

    _account(mt, state['binding'], trading=True)
    if account.currency != 'USD':
        raise ValueError('This adapter requires a USD demo account; currency conversion is undeclared')
    safety = safety_status()
    if not safety['ok'] or not safety['initialized'] or safety['tripped']:
        raise ValueError('Entry safety is halted or uninitialized')
    if any(r['status'] in ('SENDING', 'UNKNOWN', 'PENDING') for r in state['requests'].values()):
        raise ValueError('An earlier send is unresolved; reconcile it in MT5 before another order')
    symbol, side = body['symbol'], body['side']
    if not isinstance(symbol, str) or side not in ('BUY', 'SELL'):
        raise ValueError('Exact broker symbol and BUY/SELL direction are required')
    contract = policy['contracts'].get(f'{account.server}/{symbol}')
    if not isinstance(contract, dict) or not contract.get('source'):
        raise ValueError(f'No reviewed MT5 contract/cost binding for {account.server}/{symbol}; '
                         'BTCUSD cannot use Binance BTCUSDT settings')
    if contract.get('spec_key') != symbol:
        raise ValueError('MT5 symbol aliases are not permitted')
    config, identity = _config()
    config = deepcopy(config)
    if contract.get('instrument_spec'):
        config['instrument_specs'][symbol] = deepcopy(contract['instrument_spec'])
    specs = config['instrument_specs']
    spec = instrument_spec(specs, symbol, consumer='mt5_demo')
    info = mt.symbol_info(symbol)
    if info is None or info.currency_profit != 'USD':
        raise ValueError('Broker symbol/quote currency is unavailable or unsupported')
    for key, actual in (('contract_size', info.trade_contract_size), ('lot_step', info.volume_step),
                        ('lot_min', info.volume_min)):
        if not math.isclose(float(spec[key]), float(actual), rel_tol=1e-9):
            raise ValueError(f'Broker {key} differs from the configured contract')
    if not info.visible and not mt.symbol_select(symbol, True):
        raise ValueError('Cannot select broker symbol')
    quote = mt.symbol_info_tick(symbol)
    age = time.time() - (_utc_epoch(quote.time_msc / 1000, policy, account.server) if quote else 0)
    if quote is None or not -1 <= age <= policy['max_quote_age_seconds']:
        raise ValueError('A fresh MT5 quote is required')
    volume, sl, tp = (_number(body[k], k) for k in ('volume', 'sl', 'tp'))
    if not info.volume_min <= volume <= min(info.volume_max, float(spec['lot_max'])):
        raise ValueError('Requested volume is outside the broker/configured limits')
    if not math.isclose(volume, floor_to_lot_step(volume, info.volume_step), abs_tol=1e-10):
        raise ValueError('Volume must match the broker lot step; it will not be rounded up')
    price = _number(quote.ask if side == 'BUY' else quote.bid, 'quote price')
    worst = price + (1 if side == 'BUY' else -1) * policy['deviation_points'] * info.point
    if not (sl < min(price, worst) < max(price, worst) < tp if side == 'BUY'
            else tp < min(price, worst) < max(price, worst) < sl):
        raise ValueError('Stop and target must bracket the entry and allowed price movement')
    for value in (sl, tp):
        tick_size = _number(info.trade_tick_size, 'broker tick size')
        if not math.isclose(value / tick_size, round(value / tick_size), abs_tol=1e-7):
            raise ValueError('Stop and target must match the broker price grid')
    direction = mt.ORDER_TYPE_BUY if side == 'BUY' else mt.ORDER_TYPE_SELL
    cm = config['capital_management']
    rules = AccountRules.from_capital_management(cm, consumer='mt5_demo')
    net_policy = NetTargetPolicy.from_capital_management(cm, consumer='mt5_demo')
    if net_policy is None or config['ultron_risk_gate']['disabled']:
        raise ValueError('Canonical account and risk gates must be enabled')
    fx = _number(cm['usd_to_inr_rate'], 'declared USD/INR rate')
    notional = usd_quote_pnl_inr(max(price, worst), spec['contract_size'], volume, fx)
    if policy['budget_basis'] == 'NOTIONAL' and notional > rules.investment_inr:
        raise ValueError(f'Notional INR {notional:.2f} exceeds investment cap INR {rules.investment_inr:.2f}')
    if policy['budget_basis'] not in ('NOTIONAL', 'MARGIN'):
        raise ValueError('Unsupported demo budget basis')
    if quote.ask-quote.bid > 2*float(specs[symbol]['round_trip_cost']['half_spread']):
        raise ValueError('Observed spread exceeds the reviewed cost buffer; review a larger buffer')
    if specs[symbol].get('market') == 'SPOT' and side != 'BUY':
        raise ValueError('Configured spot contracts permit LONG only')
    broker = _broker(mt, policy)
    if broker['positions'] or broker['orders']:
        raise ValueError('Existing demo exposure/orders must be resolved before another entry')
    clock = _clock(policy, account.server)
    today = _server_day(datetime.now(timezone.utc), clock)
    daily = [r for r in broker['deals'] if _server_day(datetime.fromtimestamp(r['time_utc'], timezone.utc), clock) == today]
    # Broker reports account-currency amounts. Charge every negative deal component conservatively.
    if not all(math.isfinite(float(r[key])) for r in broker['deals']
               for key in ('profit', 'commission', 'swap', 'fee')):
        raise ValueError('Invalid broker accounting values; loss state is unknown')
    loss = sum(-min(0., r['profit']+r['commission']+r['swap']+r['fee']) for r in daily) * fx
    weekly = sum(-min(0., r['profit']+r['commission']+r['swap']+r['fee']) for r in broker['deals']) * fx
    if weekly >= float(config['uat']['kill_switch']['weekly_loss_limit_inr']):
        raise ValueError('Demo rolling-week loss limit reached')
    portfolio = {'account_balance': account.equity * fx, 'total_open_risk_pct': 0.,
        'trades_today': len({r['order'] for r in daily if r['entry'] in (0, 2)}),
        'daily_loss_pct': account_change_pct(rules.capital_inr, rules.capital_inr+loss),
        'open_positions': 0, 'positions': {}}
    gate = UltronRiskGate(config['ultron_risk_gate'],
        instrument_specs=priced_specs(specs, symbol, max(worst, sl, tp)), usd_inr_rate=fx,
        account_rules=rules, net_target_policy=net_policy, tp1_fraction=0.,
        safety_state_path=STATE.parent/'automatic_risk.json', allow_demo_assumptions=True)
    geometry = Trade(id='manual-demo-preview', direction=Direction.LONG if side == 'BUY' else Direction.SHORT,
                     entry_price=worst, sl_price=sl, tp1_price=tp, tp2_price=tp)
    result = gate.evaluate({'execution_id': 'mt5-demo-review', 'symbol': symbol,
        'direction': 1 if side == 'BUY' else -1, 'entry_price': worst, 'stop_loss': sl,
        'take_profit_1': tp, 'take_profit_2': tp, 'rr_ratio': geometry.risk_reward_tp1,
        'position_size': volume, 'position_size_hint': volume}, portfolio)
    if result['decision'] != 'approve' or volume > result['final_position_size'] + 1e-10:
        raise ValueError('Canonical risk admission refused: '+result['risk_reason'])
    passed, reason, net = evaluate_net_target(net_policy, instrument_specs=specs, instrument=symbol,
        entry=worst, tp1=tp, tp2=tp, tp1_fraction=0., lots=volume, capital_inr=rules.capital_inr,
        usd_inr_rate=fx, consumer='mt5_demo', allow_demo_assumptions=True)
    if not passed:
        raise ValueError('Requested-volume target refused: '+str(reason))
    stop_cost = stop_round_trip_cost_per_unit(specs, symbol, consumer='mt5_demo', price=max(worst, sl, tp),
                                             allow_demo_assumptions=True)
    stop_inr = usd_quote_pnl_inr(abs(worst-sl)+stop_cost, spec['contract_size'], volume, fx)
    if stop_inr > rules.max_sl_inr:
        raise ValueError('Requested-volume stop exceeds the account stop budget')
    broker_stop = mt.order_calc_profit(direction, symbol, volume, worst, sl)
    margin = mt.order_calc_margin(direction, symbol, volume, worst)
    if broker_stop is None or margin is None or not math.isfinite(broker_stop) or not math.isfinite(margin):
        raise ValueError('Broker stop-loss/margin calculation failed')
    if abs(broker_stop) * fx > rules.max_sl_inr or not 0 <= margin <= account.margin_free:
        raise ValueError('Broker risk or free margin check failed')
    margin_budget = _number(body['margin_budget_usd'], 'reviewed margin budget USD') if policy['budget_basis']=='MARGIN' else None
    if margin_budget is not None and (margin > margin_budget or margin_budget > account.margin_free):
        raise ValueError('Broker margin exceeds the reviewed budget, or budget exceeds free margin')
    # FOK/IOC are selected from broker flags. RETURN is unsupported for market execution.
    if info.filling_mode & 1:
        filling = mt.ORDER_FILLING_FOK
    elif info.filling_mode & 2:
        filling = mt.ORDER_FILLING_IOC
    else:
        raise ValueError('No supported immediate broker filling mode')
    request = {'action': mt.TRADE_ACTION_DEAL, 'symbol': symbol, 'volume': volume, 'type': direction,
        'price': price, 'sl': sl, 'tp': tp, 'deviation': policy['deviation_points'],
        'magic': policy['magic'], 'type_time': mt.ORDER_TIME_GTC, 'type_filling': filling,
        'comment': body['comment']}
    check = mt.order_check(request)
    if check is None or check.retcode != 0:
        raise ValueError(f'Broker order check refused: {getattr(check, "retcode", "unavailable")}')
    return {'request': request, 'config': identity, 'policy_hash': _hash(policy), 'quote_time_msc': quote.time_msc,
            'clock': _clock(policy, account.server).describe(),
            'notional_inr': notional, 'stop_budget_inr': stop_inr, 'net_target': net,
            'budget_basis': policy['budget_basis'], 'margin_budget_usd': margin_budget,
            'cost_model': specs[symbol]['round_trip_cost'],
            'margin_usd': margin, 'currency_rate_basis': f'Configured USD/INR {fx}; not a live FX quote',
            'exit_basis': 'Manual full-position broker SL/TP; no strategy or TP1 partial execution'}


def preview(body):
    required = {'symbol', 'side', 'volume', 'sl', 'tp'}
    if _policy()['budget_basis']=='MARGIN': required.add('margin_budget_usd')
    if set(body) != required:
        raise ValueError('Provide symbol, side, volume, stop and target only')
    with _state_lock():
        state, policy = _load(), _policy()
        key = uuid.uuid4().hex
        proposal = {**body, 'comment': 'CRTdemo-' + key[:20]}
        with _terminal(policy, state) as (mt, account):
            checked = _admit(mt, account, proposal, policy, state)
        row = {**checked, 'preview_id': key, 'body': proposal, 'binding': state['binding'],
               'expires_at': time.time()+policy['preview_ttl_seconds']}
        # Keep pending intent history; only unsubmitted previews may expire.
        state['previews'] = {k: r for k, r in state['previews'].items() if r['expires_at'] > time.time()}
        state['previews'][key] = row
        _save(state)
        return {'ok': True, 'preview': row}


def submit(body):
    if set(body) != {'preview_id', 'request_id', 'reviewed'} or body['reviewed'] is not True:
        raise ValueError('Review the exact demo order preview before submitting')
    request_id = body['request_id']
    if not isinstance(request_id, str) or not 8 <= len(request_id) <= 100:
        raise ValueError('A valid idempotency request ID is required')
    consumer = 'mt5-demo-submit'
    try:
        with _state_lock():
            state, policy = _load(), _policy()
            if request_id in state['requests']:
                receipt = state['requests'][request_id]
                if receipt['preview_id'] != body['preview_id']:
                    raise ValueError('Request ID already belongs to another preview')
                return {'ok': True, 'receipt': receipt}
            row = state['previews'].get(body['preview_id'])
            if not row or row['expires_at'] < time.time():
                raise ValueError('Preview expired; check the order again')
            if any(r['preview_id'] == body['preview_id'] for r in state['requests'].values()):
                raise ValueError('Preview already submitted; inspect its receipt')
            if row['binding'] != state['binding'] or row['policy_hash'] != _hash(policy) or row['config'] != _config()[1]:
                raise ValueError('Account, configuration or policy changed; review again')
            with _terminal(policy, state) as (mt, account):
                checked = _admit(mt, account, row['body'], policy, state)
                old, fresh = row['request'], checked['request']
                info = mt.symbol_info(fresh['symbol'])
                if abs(fresh['price']-old['price']) > policy['deviation_points'] * info.point:
                    raise ValueError('Price moved outside the reviewed range; check again')
                with entry_guard(consumer):
                    _account(mt, state['binding'], trading=True)
                    tick = mt.symbol_info_tick(fresh['symbol'])
                    if (tick is None or not -1 <= time.time()-_utc_epoch(tick.time_msc/1000, policy, account.server) <= policy['max_quote_age_seconds']
                            or time.time() > row['expires_at']):
                        raise ValueError('Quote or preview expired before send; review again')
                    if checked['config'] != _config()[1] or checked['policy_hash'] != _hash(_policy()):
                        raise ValueError('Configuration changed before send; review again')
                    if row['clock'] != _clock(policy, account.server).describe():
                        raise ValueError('Broker clock changed; review again')
                    receipt = {'request_id': request_id, 'preview_id': row['preview_id'],
                        'binding': state['binding'], 'request': fresh, 'created_at': time.time(),
                        'status': 'SENDING', 'reviewed': True, 'admission': checked,
                        'reviewed_preview': row}
                    state['requests'][request_id] = receipt
                    _save(state)  # Durable BEFORE send: crashes/timeouts cannot duplicate this intent.
                    try:
                        result = mt.order_send(fresh)
                        receipt['status'] = 'UNKNOWN'
                        if result is not None:
                            receipt['result'] = {k: getattr(result, k) for k in
                                ('retcode', 'deal', 'order', 'volume', 'price', 'comment')}
                            code = result.retcode
                            if code == mt.TRADE_RETCODE_DONE:
                                receipt['status'] = 'FILLED'
                            elif code == mt.TRADE_RETCODE_DONE_PARTIAL:
                                receipt['status'] = 'PARTIAL_FILL'
                            elif code == mt.TRADE_RETCODE_PLACED:
                                receipt['status'] = 'PENDING'
                            elif code not in (mt.TRADE_RETCODE_TIMEOUT, mt.TRADE_RETCODE_CONNECTION, mt.TRADE_RETCODE_ERROR):
                                receipt['status'] = 'BROKER_REJECTED'
                    except Exception:
                        receipt['status'] = 'UNKNOWN'
                    _save(state)
                    return {'ok': True, 'receipt': receipt}
    finally:
        unregister(consumer)
