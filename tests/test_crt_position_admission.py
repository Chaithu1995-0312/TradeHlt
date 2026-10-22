"""Strict confirmed-position boundaries: invalid inputs never reach pricing or mutate state."""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest

from config_layer.crt_engine_v2 import CRTState, Direction
from config_layer.crt_setup_handover import HandoverError
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _candle
from tests.test_crt_setup_handover import _pending


def _live():
    engine, _ = _pending()
    engine.reset_lg.should_reset = lambda *args: (False, "")
    engine._session_name_at = lambda candle: "LONDON"
    engine.risk.approve_with_soft_conf = lambda *args: (True, None, 0.8)
    result = engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                   bar_features=bar_features_for_test())
    assert result['action'] == 'TRADE_OPENED'
    assert engine.state.current_state == CRTState.EXECUTION
    return engine


@pytest.mark.parametrize('bad', ['nan_open', 'infinite_high', 'string_close', 'bool_low', 'bounds',
                                 'naive_time', 'duplicate_time', 'earlier_time', 'engine_index'])
def test_invalid_live_bar_is_atomic_before_ingestion_reset_and_pricing(bad):
    engine = _live()
    bar = _candle(13, 100, 101, 99, 100.5)
    if bad == 'nan_open': bar.open = float('nan')
    elif bad == 'infinite_high': bar.high = float('inf')
    elif bad == 'string_close': bar.close = '100.5'
    elif bad == 'bool_low': bar.low = True
    elif bad == 'bounds': bar.high = 98
    elif bad == 'naive_time': bar.timestamp = bar.timestamp.replace(tzinfo=None)
    elif bad == 'duplicate_time': bar.timestamp = engine.candle_buffer[-1].timestamp
    elif bad == 'earlier_time': bar.timestamp = engine.candle_buffer[-1].timestamp - timedelta(minutes=15)
    else: engine.state.current_candle_index = -1
    before = deepcopy((engine.state, engine.candle_buffer))
    engine.reset_lg.should_reset = lambda *args: pytest.fail('bad input reached reset')
    engine._intrabar_trigger_price = lambda *args: pytest.fail('bad input reached trigger pricing')
    engine.executor.update_trade = lambda *args: pytest.fail('bad input reached position update')
    with pytest.raises(HandoverError):
        engine.process_candle(bar, 'HTF-2', bar_features=bar_features_for_test())
    assert (engine.state, engine.candle_buffer) == before


@pytest.mark.parametrize('field,value', [
    ('entry_price', float('nan')), ('sl_price', float('inf')), ('tp1_price', None),
    ('tp2_price', '110'), ('risk_pct', True), ('pnl', float('nan')), ('partial_pnl', float('inf')),
    ('direction', Direction.NONE), ('open_candle_index', -1), ('open_candle_index', 99),
    ('opened_at', None), ('displacement_origin', float('nan')),
])
def test_invalid_live_position_cannot_be_priced(field, value):
    engine = _live()
    setattr(engine.state.active_trade, field, value)
    before = deepcopy((engine.state, engine.candle_buffer))
    engine.executor.update_trade = lambda *args: pytest.fail('invalid position reached update')
    with pytest.raises(HandoverError):
        engine.process_candle(_candle(13, 100, 101, 99, 100.5), 'HTF-1', bar_features=bar_features_for_test())
    assert (engine.state, engine.candle_buffer) == before


@pytest.mark.parametrize('direction', [Direction.LONG, Direction.SHORT])
def test_valid_partial_trailing_stop_and_final_target_keep_existing_services(direction):
    engine = _live()
    trade = engine.state.active_trade
    trade.entry_price = 100.
    trade.direction = direction
    trade.sl_price, trade.tp1_price, trade.tp2_price = (95., 105., 110.) if direction == Direction.LONG else (105., 95., 90.)
    first = _candle(13, 104., 106., 104., 105.) if direction == Direction.LONG else _candle(13, 96., 96., 94., 95.)
    engine.process_candle(first, 'HTF-1', bar_features=bar_features_for_test())
    assert trade.status == 'TP1'
    assert trade.sl_price == (102.5 if direction == Direction.LONG else 97.5)
    second = _candle(14, 106., 111., 106., 110.) if direction == Direction.LONG else _candle(14, 94., 94., 89., 90.)
    engine.process_candle(second, 'HTF-1', bar_features=bar_features_for_test())
    assert trade.status == 'TP2'
    assert trade.pnl == 7.5


def test_legacy_profile_keeps_existing_input_path():
    from config_layer.crt_constructor import CRTConstructor
    engine = _live()
    engine.constructor = CRTConstructor(engine)
    engine.state.construction_handover = None
    # A substituted legacy updater proves the new strict preflight is not imposed.
    calls = []
    engine._intrabar_trigger_price = lambda trade, candle: candle.close
    engine._displacement_origin_kill = lambda *args: False
    engine.executor.update_trade = lambda trade, price: calls.append(price) or 'UNCHANGED'
    engine.process_candle(_candle(13, 100, 101, 99, 100.5), 'HTF-1', bar_features=bar_features_for_test())
    assert calls == [100.5]
