"""Immutable typed founding run input; execution remains the engine's authority."""
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
from typing import Mapping
from config_layer.setup import CONFIRMED_ENTRY_SEMANTICS

from config_layer.crt_constructor import PROFILE_ENGINE_COMPATIBLE, strict_source_policy_identity
from config_layer.crt_construction_inputs import _utc, _index
from config_layer.crt_setup_handover import SetupHandover, HandoverError, execution_snapshot, _encode


@dataclass(frozen=True)
class TypedFoundingSchedule:
    packets: Mapping[datetime, SetupHandover]
    source_policy_id: str


def build_typed_schedule(host, foundings, *, source_policy_id):
    if (host.decider != "resolver" or host.constructor.profile != PROFILE_ENGINE_COMPATIBLE
            or host.constructor._host is not host or host.entry_semantics not in CONFIRMED_ENTRY_SEMANTICS):
        raise HandoverError("unsupported typed founding schedule recipient")
    if (host._founding_map is not None or host._typed_founding_schedule is not None
            or host.state.construction_handover is not None or host._last_typed_replay_index is not None
            or host.state.evaluating_soft_conf
            or (host.state.active_trade is not None and host.state.active_trade.status in {"OPEN", "TP1"})):
        raise HandoverError("founding source already selected or in use")
    expected = strict_source_policy_identity(host.constructor.policy, decider="engine")
    if source_policy_id != expected:
        raise HandoverError("typed schedule source policy mismatch")
    if not isinstance(foundings, Mapping):
        raise HandoverError("typed founding schedule requires a mapping")
    execution = execution_snapshot(host)
    packets = {}
    try:
        for timestamp, packet in dict(foundings).items():
            if not isinstance(packet, SetupHandover) or SetupHandover.from_dict(packet.to_dict()) != packet:
                raise HandoverError("invalid typed schedule packet")
            payload = packet.to_dict()["payload"]
            retest = payload["locked"]["retest"]
            ts = datetime.fromisoformat(timestamp)
            if (not _utc(ts) or timestamp != retest["timestamp"] or ts in packets
                    or not _index(retest["index"]) or payload["policy_id"] != source_policy_id):
                raise HandoverError("ambiguous typed schedule bar or policy")
            if _encode(execution) != _encode({k: payload["locked"][k] for k in execution}):
                raise HandoverError("typed schedule execution configuration mismatch")
            packets[ts] = packet
        ordered = sorted(packets)
        indices = [packets[ts].to_dict()["payload"]["locked"]["retest"]["index"] for ts in ordered]
        if any(after <= before for before, after in zip(indices, indices[1:])):
            raise HandoverError("typed schedule indices must follow timestamp order")
    except (TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc
    return TypedFoundingSchedule(MappingProxyType(packets), source_policy_id)


def note_busy_typed_founding(host, candle):
    """Record due input before trade-management early returns can hide it."""
    from config_layer.state_identity import CRTState
    if host._typed_skip_bar_index == host.state.current_candle_index:
        return True
    schedule = host._typed_founding_schedule
    packet = schedule.packets.get(candle.timestamp)
    if packet is None:
        return False
    st = host.state
    trade_live = st.active_trade is not None and st.active_trade.status in {"OPEN", "TP1"}
    if trade_live or st.evaluating_soft_conf or st.current_state in {CRTState.RETEST, CRTState.EXECUTION, CRTState.RESOLUTION}:
        host.ev_log.record("RESOLVER_FOUNDING_SKIPPED", candle, reason="resolver_founding_engine_busy",
                           metadata={"handover_id": packet.handover_id, "source_policy_id": schedule.source_policy_id})
        host._typed_skip_bar_index = st.current_candle_index
        return True
    return False


def dispatch_typed_founding(host, candle, action):
    """True consumes this bar; False leaves ordinary maintenance/confirmation."""
    schedule = host._typed_founding_schedule
    if note_busy_typed_founding(host, candle):
        return False
    packet = schedule.packets.get(candle.timestamp)
    if packet is None:
        return False
    try:
        action.update(host.commit_recorded_founding(packet, candle, source_policy_id=schedule.source_policy_id))
    except HandoverError as exc:
        host._reject_handover(candle, action, str(exc))
    return True
