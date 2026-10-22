"""Mapping boundaries grounded in real engine counterexamples, not enum-name inference."""
from copy import deepcopy

import pytest

from governance.semantic_grounding import GROUNDED, SemanticGrounder
from semantics.registry import load_concept_contracts, load_representation_shards, validate_representations
from semantics.market.episodes import project_events
from config_layer.crt_engine_v2 import CRTState, Direction
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _candle
from tests.test_crt_position_admission import _live
from tests.test_crt_setup_handover import _pending


@pytest.mark.parametrize('state', ['EXECUTION', 'RESOLUTION'])
def test_legacy_execution_display_representation_is_grounded_to_the_accepted_position_contract(state):
    hit = SemanticGrounder(registry=None, index=None).ground('REPRESENTATION', 'crt_engine:CRTState.' + state)
    assert hit.status == GROUNDED
    assert hit.payload['concept_id'] == 'DEX-05'
    assert hit.payload['parameterization'] == {}
    assert hit.payload['divergence_ref'].startswith('DEX-05 ')
    contract = load_concept_contracts()['concepts']['DEX-05']
    assert contract['status'] == 'ACCEPTED' and contract['layer'] == 'DECISION_EXECUTION'
    assert contract['lifecycle']['states'] == ['OPEN', 'PARTIAL', 'CLOSED']
    assert contract['version'] == 2


def test_mapping_to_an_unknown_or_proposed_contract_is_rejected():
    contracts = load_concept_contracts()['concepts']
    shards = deepcopy(load_representation_shards())
    shards['crt_engine.yaml']['representations']['CRTState.RESOLUTION']['concept_id'] = 'NO_SUCH_CONCEPT'
    assert validate_representations(contracts, shards)
    shards['crt_engine.yaml']['representations']['CRTState.RESOLUTION']['concept_id'] = 'GP-07'
    assert any('PROPOSED' in error for error in validate_representations(contracts, shards))


def test_enum_only_markers_still_do_not_fabricate_filled_position_instances_or_market_stages():
    rows = [{'event': 'STATE_TRANSITION', 'run_id': 'mapping-boundary', 'candle_index': index, 'state_to': state}
            for index, state in enumerate(['RANGE', 'SWEEP', 'EXECUTION', 'RESOLUTION'])]
    result = project_events(rows, founding='m15_structural_range')
    assert [mark.engine_state for mark in result.position_track] == ['EXECUTION', 'RESOLUTION']
    assert all(mark.concept_id is None for mark in result.position_track)
    assert all(stage.concept_id.startswith('MKT-P01.') for episode in result.episodes for stage in episode.stages)


def test_execution_transition_can_precede_its_fill_event_on_the_same_bar():
    engine = _live()
    events = engine.state.event_log
    transition = next(i for i, event in enumerate(events)
                      if event.event == 'STATE_TRANSITION' and event.state_to == 'EXECUTION')
    fill = next(i for i, event in enumerate(events) if event.event == 'TRADE_OPENED')
    assert transition < fill
    assert events[transition].timestamp == events[fill].timestamp
    assert engine.state.active_trade.status == 'OPEN'
    assert engine.state.active_trade.opened_at is not None


@pytest.mark.parametrize('direction', [Direction.LONG, Direction.SHORT])
def test_resolution_after_tp1_does_not_mean_closed_and_later_close_need_not_stamp_closed_at(direction):
    engine = _live()
    trade = engine.state.active_trade
    trade.direction, trade.entry_price = direction, 100.
    trade.sl_price, trade.tp1_price, trade.tp2_price = (95., 105., 110.) if direction == Direction.LONG else (105., 95., 90.)
    first = _candle(13, 104., 106., 104., 105.) if direction == Direction.LONG else _candle(13, 96., 96., 94., 95.)
    result = engine.process_candle(first, 'HTF-1', bar_features=bar_features_for_test())
    assert result['action'] == 'TRADE_TP1'
    assert any(row['from'] == 'EXECUTION' and row['to'] == 'RESOLUTION' for row in engine.state.transition_log)
    assert trade.status == 'TP1' and trade.closed_at is None
    assert engine.state.current_state == CRTState.RANGE
    second = _candle(14, 106., 111., 106., 110.) if direction == Direction.LONG else _candle(14, 94., 94., 89., 90.)
    result = engine.process_candle(second, 'HTF-1', bar_features=bar_features_for_test())
    assert result['action'] == 'TRADE_TP2' and trade.status == 'TP2'
    assert trade.closed_at is None
    assert any(event.event == 'TRADE_TP2' and event.timestamp == second.timestamp for event in engine.state.event_log)


def test_a_resting_fill_can_exist_while_the_display_is_still_retest():
    engine, bar = _pending(resting=True)
    assert engine.state.current_state == CRTState.RETEST
    assert engine.state.active_trade.status == 'OPEN'
    assert engine.state.active_trade.opened_at == bar.timestamp
    assert engine.state.evaluating_soft_conf
