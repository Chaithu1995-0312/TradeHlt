"""Mode-C admission and explicit commit of an engine-founded packet.

The strict source keeps its engine policy identity. The recipient remains the
engine-compatible resolver arm. No index rebasing, indicator substitution or
geometry reconstruction occurs. A successful inspection is not an execution grant.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from copy import copy, deepcopy
from datetime import datetime
from types import SimpleNamespace
from config_layer.setup import CONFIRMED_ENTRY_SEMANTICS

from config_layer.crt_constructor import (
    PROFILE_ENGINE_COMPATIBLE, PROFILE_STRICT_FOUNDING, strict_source_policy_identity,
)
from config_layer.crt_construction_inputs import (
    ATRObservation, ConstructionInputs, _index, _utc, inspect_construction_inputs,
    inspect_founding_inputs,
)
from config_layer.crt_setup_handover import HandoverError, SetupHandover, _candle, _encode, _locked


@dataclass(frozen=True)
class ReplayAdmission:
    packet: SetupHandover
    source_policy_id: str
    bar_index: int
    timestamp: datetime


def inspect_replay_admission(host, candle, packet: SetupHandover, *, source_policy_id: str) -> ReplayAdmission:
    """Point-in-time inspection only; commit always prepares again."""
    return _prepare_replay(host, candle, packet, source_policy_id=source_policy_id)[0]


def _prepare_replay(host, candle, packet: SetupHandover, *, source_policy_id: str):
    """Validate against the current recipient feed without touching its setup.

    Caller must inspect at the source RETEST bar, after its feed/index/ATR have
    been assigned. Future installation must repeat admission against current
    state; this frozen result is a diagnostic, not a reusable commit token.
    """
    from config_layer.crt_engine_v2 import Candle, Range, SweepEvent
    from config_layer.state_identity import CRTState, Direction

    try:
        st = host.state
        if (host.decider != "resolver" or host.constructor._host is not host
                or host.constructor.profile != PROFILE_ENGINE_COMPATIBLE
                or host.entry_semantics not in CONFIRMED_ENTRY_SEMANTICS):
            raise HandoverError("unsupported typed replay recipient or entry semantics")
        if (st.evaluating_soft_conf or st.current_state in {CRTState.RETEST, CRTState.EXECUTION, CRTState.RESOLUTION}
                or st.construction_handover is not None
                or st.replay_source_policy_id is not None
                or (st.active_trade is not None and st.active_trade.status in {"OPEN", "TP1"})):
            raise HandoverError("typed replay recipient is busy")
        if not isinstance(packet, SetupHandover) or SetupHandover.from_dict(packet.to_dict()) != packet:
            raise HandoverError("invalid typed replay packet")
        payload = packet.to_dict()["payload"]
        expected = strict_source_policy_identity(host.constructor.policy, decider="engine")
        if source_policy_id != expected or payload["policy_id"] != source_policy_id:
            raise HandoverError("typed replay source policy mismatch")
        profiles = host.constructor.policy["profiles"]
        if profiles[PROFILE_ENGINE_COMPATIBLE]["atr_producer"] != profiles[PROFILE_STRICT_FOUNDING]["atr_producer"]:
            raise HandoverError("typed replay receiving ATR contract differs from source")
        locked = payload["locked"]
        if _encode(_candle(candle)) != _encode(locked["retest"]):
            raise HandoverError("typed replay must identify this exact founding bar; no rebasing")

        def stored_bar(record):
            if set(record) != {"timestamp", "index", "open", "high", "low", "close"}:
                raise HandoverError("unsupported stored candle fields")
            data = dict(record, timestamp=datetime.fromisoformat(record["timestamp"]))
            return Candle(**data)  # packet stores OHLC/index/UTC, not volume

        rng = dict(locked["range"])
        rng["formed_at"] = datetime.fromisoformat(rng["formed_at"])
        sweep = locked["sweep"]
        if set(sweep) != {"direction", "price", "candle_index", "double_confirmed", "candle", "founding_reference", "founding_range_size"}:
            raise HandoverError("unsupported stored sweep fields")
        if not isinstance(sweep["double_confirmed"], bool):
            raise HandoverError("invalid stored sweep confirmation")
        candidate = SimpleNamespace(
            active_range=Range(**rng),
            sweep_event=SweepEvent(direction=Direction(sweep["direction"]), price=sweep["price"],
                                   candle=stored_bar(sweep["candle"]), candle_index=sweep["candle_index"],
                                   double_confirmed=sweep["double_confirmed"],
                                   founding_reference=sweep['founding_reference'],
                                   founding_range_size=sweep['founding_range_size']),
            displacement_candle=stored_bar(locked["displacement"]), retest_candle=stored_bar(locked["retest"]),
            direction=Direction(locked["direction"]), cached_features=dict(locked["cache"]),
            retest_candle_index=locked["retest"]["index"],
            _displacement_entry_idx=locked["displacement_entry_index"],
            _expansion_entry_idx=locked["expansion_entry_index"],
            _expansion_entry_ts=(datetime.fromisoformat(locked["expansion_entry_timestamp"])
                                 if locked["expansion_entry_timestamp"] is not None else None),
            _came_from_shadow=locked["came_from_shadow"], _shadow_htf_alignment=locked["shadow_htf_alignment"],
        )
        if (not isinstance(candidate._came_from_shadow, bool)
                or (candidate._shadow_htf_alignment is not None and not isinstance(candidate._shadow_htf_alignment, bool))
                or any(not _index(i) or i > candle.index for i in
                       (candidate._displacement_entry_idx, candidate._expansion_entry_idx))
                or (candidate._expansion_entry_ts is not None and
                    (not _utc(candidate._expansion_entry_ts) or candidate._expansion_entry_ts > candle.timestamp))):
            raise HandoverError("invalid recorded setup lifecycle fields")
        # Reuse the canonical lock serializer against a transient projection;
        # no second SetupContext is installed or retained by the observer.
        projection = SimpleNamespace(state=candidate, config=host.config, risk=host.risk,
                                     executor=host.executor, sm=host.sm, detector=host.detector,
                                     entry_semantics=host.entry_semantics, _retest_stop_guard=host._retest_stop_guard)
        if _encode(_locked(projection)) != _encode(locked):
            raise HandoverError("typed replay execution configuration or selectors mismatch")
        contract = host.constructor.policy["profiles"][PROFILE_STRICT_FOUNDING]["atr_producer"]
        inputs = ConstructionInputs(
            state_name="RETEST", direction=candidate.direction,
            candle_open=candle.open, candle_high=candle.high, candle_low=candle.low, candle_close=candle.close,
            candle_index=candle.index, engine_index=st.current_candle_index, candle_timestamp=candle.timestamp,
            engine_atr_abs=st.atr_abs, atr=st.atr_observation,
        )
        admission = inspect_construction_inputs(inputs, atr_contract=contract,
                                                atr_period=host.config.atr_period, phase="confirmation")
        issues = inspect_founding_inputs(admission, required_inputs=["setup.active_range", "setup.sweep_event",
                                         "setup.displacement_candle"], setup=candidate, handler="execution_handover")
        if admission.issues or issues:
            raise HandoverError("invalid typed replay inputs: " + ", ".join(
                sorted({i.code + ":" + i.field for i in (*admission.issues, *issues)})))
        # At the exact source founding bar, the receiving producer must agree.
        # Historical ATR never becomes the recipient's current ATR by assignment.
        historical = dict(payload["founding_atr"])
        historical["bar_timestamp"] = datetime.fromisoformat(historical["bar_timestamp"])
        observation = ATRObservation(**historical)
        if _encode(asdict(observation)) != _encode(asdict(st.atr_observation)):
            raise HandoverError("typed replay founding ATR differs from receiving producer")
        references = [candidate.sweep_event.candle, candidate.displacement_candle, candidate.retest_candle]
        for ref in references:
            matches = [bar for bar in host.candle_buffer if bar.index == ref.index]
            if len(matches) != 1 or _encode(_candle(matches[0])) != _encode(_candle(ref)):
                raise HandoverError("typed replay stored candle differs from receiving feed")
        return ReplayAdmission(packet, source_policy_id, candle.index, candle.timestamp), candidate
    except (AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc


def validate_replay_binding(host, payload):
    """Pending replay keeps source identity; it does not become native construction."""
    if (host.decider != "resolver" or host.constructor._host is not host
            or host.constructor.profile != PROFILE_ENGINE_COMPATIBLE
            or host.entry_semantics not in CONFIRMED_ENTRY_SEMANTICS
            or host.state.replay_source_policy_id != payload["policy_id"]
            or strict_source_policy_identity(host.constructor.policy, decider="engine") != payload["policy_id"]):
        raise HandoverError("typed replay source or receiving policy changed during confirmation")
    profiles = host.constructor.policy["profiles"]
    if profiles[PROFILE_ENGINE_COMPATIBLE]["atr_producer"] != profiles[PROFILE_STRICT_FOUNDING]["atr_producer"]:
        raise HandoverError("typed replay receiving ATR contract changed during confirmation")


def commit_replay_founding(host, candle, packet: SetupHandover, *, source_policy_id: str) -> dict:
    """Revalidate, stage canonical cache/edge, then install in the one live context.

    Runtime memory, event lists and telemetry roll back on a service exception.
    External logs/observers are not an I/O transaction. No approval/trade opens
    here, and callers must invoke this synchronously at the assigned feed bar.
    """
    from config_layer.crt_setup_context import SetupContext
    from config_layer.state_identity import CRTState

    admission, candidate = _prepare_replay(host, candle, packet, source_policy_id=source_policy_id)
    if host._last_typed_replay_index is not None and candle.index <= host._last_typed_replay_index:
        raise HandoverError("typed replay founding bar was already consumed")
    if host._founding_map:
        raise HandoverError("typed replay cannot compete with a nonempty legacy founding map")
    if CRTState.RETEST not in host.sm.valid_transitions.get(CRTState.RANGE, ()):
        raise HandoverError("typed replay RANGE-to-RETEST edge is not declared")
    staged = copy(host.state)
    staged.setup = SetupContext()
    for key, value in vars(candidate).items():
        setattr(staged, key, value)
    staged.transition_log, staged.event_log = [], []
    staged.current_state = CRTState.RANGE
    staged.bar_features = deepcopy(host.state.bar_features)
    stage_sm = copy(host.sm)
    stage_sm.telemetry = stage_sm.trace_hooks = None
    try:
        if not stage_sm._commit_retest(staged, candle, None, reason="typed replay preflight", guard_operands=[]):
            raise HandoverError("canonical typed replay retest/cache preparation rejected")
        projection = SimpleNamespace(state=staged, config=host.config, risk=host.risk,
                                     executor=host.executor, sm=host.sm, detector=host.detector,
                                     entry_semantics=host.entry_semantics, _retest_stop_guard=host._retest_stop_guard)
        if _encode(_locked(projection)) != _encode(packet.to_dict()["payload"]["locked"]):
            raise HandoverError("typed replay cache differs from current canonical inputs")
    except Exception as exc:
        raise HandoverError(str(exc)) from exc

    st, setup = host.state, host.state.setup
    before, setup_before = dict(vars(st)), dict(vars(setup))
    event_count, transition_count = len(st.event_log), len(st.transition_log)
    telemetry_before = deepcopy(vars(host.telemetry))
    try:
        if st.current_state != CRTState.RANGE:
            host.sm.reset_to_range(st, "typed_replay_founding", candle, host.ev_log)
        for field in fields(SetupContext):
            setattr(setup, field.name, getattr(staged.setup, field.name))
        # Reference the recipient's admitted candles, retaining their full feed objects.
        by_index = {bar.index: bar for bar in host.candle_buffer}
        st.sweep_event.candle = by_index[st.sweep_event.candle_index]
        st.displacement_candle = by_index[st.displacement_candle.index]
        st.retest_candle = candle
        st.cached_features = dict(staged.cached_features)
        st.construction_handover = admission.packet
        st.replay_source_policy_id = admission.source_policy_id
        if not host.sm._transition(st, CRTState.RETEST, "Typed founding replay " + packet.handover_id,
                                   candle, host.ev_log):
            raise HandoverError("typed replay transition rejected after preflight")
        action = {"action": "RETEST_CONFIRMED", "state_after": "RETEST"}
        host._begin_confirmation(candle, action)
        host._last_typed_replay_index = candle.index
        return action
    except Exception as exc:
        del before["event_log"][event_count:]
        del before["transition_log"][transition_count:]
        vars(st).clear()
        vars(st).update(before)
        vars(setup).clear()
        vars(setup).update(setup_before)
        vars(host.telemetry).clear()
        vars(host.telemetry).update(telemetry_before)
        raise HandoverError("typed replay commit rolled back: " + str(exc)) from exc
