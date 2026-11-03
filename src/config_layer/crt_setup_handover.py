"""Strict RETEST handover: immutable evidence, not a second setup owner.

Identity reuses the constructor identity authority. It detects consistency drift,
not malicious changes. Current confirmation inputs are inspected independently;
the founding ATR observation is historical evidence and never replaces live ATR.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, time
from enum import Enum
from numbers import Integral, Real
from typing import Any

from config_layer.crt_construction_inputs import (
    ConstructionInputs, _finite, _index, _utc, inspect_candle_inputs, inspect_founding_inputs,
)
from config_layer.crt_constructor import PROFILE_STRICT_FOUNDING
from config_layer.crt_identity_schema import derive_constructor_id

HANDOVER_SCHEMA_VERSION = "1.1"


class HandoverError(ValueError):
    """Setup cannot safely enter or continue strict confirmation."""


def _primitive(value: Any) -> Any:
    if isinstance(value, Enum):
        return _primitive(value.value)
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, (datetime, time)):
        return value.isoformat()
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Real) and _finite(value):
        return float(value)
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        return {k: _primitive(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_primitive(v) for v in value]
    raise HandoverError("handover contains unsupported or nonfinite data")


def _encode(value: Any) -> str:
    return json.dumps(_primitive(value), sort_keys=True, separators=(",", ":"), allow_nan=False)


def _identity(payload: dict) -> str:
    return derive_constructor_id({"construction": payload,
                                  "invocation": {"stage": "retest_to_confirmation_v1"}})


@dataclass(frozen=True)
class SetupHandover:
    payload_json: str
    handover_id: str
    schema_version: str = HANDOVER_SCHEMA_VERSION

    def to_dict(self) -> dict:
        return {"schema_version": self.schema_version, "handover_id": self.handover_id,
                "payload": json.loads(self.payload_json)}

    @classmethod
    def from_dict(cls, record: dict) -> "SetupHandover":
        """Decode recorded evidence; this does NOT admit it to a live engine.

        Canonical shape/hash checks detect storage drift. They cannot prove the
        origin of a rehashed packet or replace live input/setup/config admission.
        """
        try:
            if (not isinstance(record, dict)
                    or set(record) != {"schema_version", "handover_id", "payload"}
                    or record["schema_version"] != HANDOVER_SCHEMA_VERSION):
                raise HandoverError("unsupported handover envelope")
            payload = record["payload"]
            if (not isinstance(payload, dict)
                    or set(payload) != {"schema_version", "policy_id", "locked", "founding_atr"}
                    or payload["schema_version"] != HANDOVER_SCHEMA_VERSION
                    or not isinstance(payload["policy_id"], str) or not payload["policy_id"]):
                raise HandoverError("invalid recorded handover payload")
            locked = payload["locked"]
            fields = {"range", "sweep", "displacement", "retest", "direction", "cache",
                      "displacement_entry_index", "expansion_entry_index", "expansion_entry_timestamp",
                      "came_from_shadow", "shadow_htf_alignment", "config", "selectors"}
            if (not isinstance(locked, dict) or set(locked) != fields
                    or any(not isinstance(locked[k], dict) for k in
                           ("range", "sweep", "displacement", "retest", "cache", "config", "selectors"))
                    or not isinstance(payload["founding_atr"], dict)):
                raise HandoverError("invalid recorded handover snapshot")
            encoded = _encode(payload)
            if not isinstance(record["handover_id"], str) or _identity(payload) != record["handover_id"]:
                raise HandoverError("recorded handover identity mismatch")
            return cls(encoded, record["handover_id"])
        except (AttributeError, TypeError, ValueError, KeyError) as exc:
            raise HandoverError(str(exc)) from exc


def _candle(bar: Any) -> dict:
    if bar is None:
        raise HandoverError("missing stored candle")
    return {k: getattr(bar, k) for k in ("open", "high", "low", "close", "index", "timestamp")}


def execution_snapshot(host: Any) -> dict:
    """Canonical execution config/selectors, independently of setup availability."""
    config = _primitive(asdict(host.config))
    if any(_primitive(asdict(service.config)) != config
           for service in (host.risk, host.executor, host.sm, host.detector)):
        raise HandoverError("engine services disagree with the declared configuration")
    return {"config": config, "selectors": {
        "entry_semantics": host.entry_semantics, "retest_stop_guard": host._retest_stop_guard,
        "sl_anchor": host.executor.sl_anchor, "target_policy": host.executor.target_policy}}


def _locked(host: Any) -> dict:
    st = host.state
    execution = execution_snapshot(host)
    rng, sweep = st.active_range, st.sweep_event
    if rng is None or sweep is None:
        raise HandoverError("missing locked range or sweep")
    cache = st.cached_features
    numeric = {"displacement_retrace", "body_ratio", "displacement_atr_ratio",
               "candles_since_sweep", "momentum_score"}
    expected = numeric | {"session", "double_sweep", "sweep_detected", "retest_index"}
    if not isinstance(cache, dict) or set(cache) != expected:
        raise HandoverError("incomplete or unknown retest cache fields")
    if (any(not _finite(cache[k]) for k in numeric) or
            any(not isinstance(cache[k], bool) for k in ("double_sweep", "sweep_detected")) or
            not isinstance(cache["session"], str) or not _index(cache["retest_index"]) or
            not _index(st.retest_candle_index) or
            cache["retest_index"] != st.retest_candle_index or
            st.retest_candle_index != getattr(st.retest_candle, "index", None)):
        raise HandoverError("invalid retest cache or index binding")
    return _primitive({
        "range": asdict(rng),
        "sweep": {"direction": sweep.direction, "price": sweep.price,
                  "candle_index": sweep.candle_index, "double_confirmed": sweep.double_confirmed,
                  "founding_reference": sweep.founding_reference, "founding_range_size": sweep.founding_range_size,
                  "candle": _candle(sweep.candle)},
        "displacement": _candle(st.displacement_candle),
        "retest": _candle(st.retest_candle), "direction": st.direction,
        "cache": cache, "displacement_entry_index": st._displacement_entry_idx,
        "expansion_entry_index": st._expansion_entry_idx,
        "expansion_entry_timestamp": st._expansion_entry_ts,
        "came_from_shadow": st._came_from_shadow, "shadow_htf_alignment": st._shadow_htf_alignment,
        **execution,
    })


def _inspect(host: Any, candle: Any) -> None:
    admission = host.constructor.inspect_inputs(candle, phase="confirmation")
    issues = inspect_founding_inputs(
        admission, required_inputs=["setup.active_range", "setup.sweep_event",
                                    "setup.displacement_candle"],
        setup=host.state.setup, handler="execution_handover")
    if admission.issues or issues:
        raise HandoverError("invalid confirmation inputs: " + ", ".join(
            sorted({i.code + ":" + i.field for i in (*admission.issues, *issues)})))


def capture_handover(host: Any, candle: Any, step: Any) -> SetupHandover:
    """Accept only this constructor's actual, committed strict RETEST result."""
    try:
        policy_id = host.constructor.policy_identity()
        if (step is None or step is not host.constructor.last_step or
                step.profile != PROFILE_STRICT_FOUNDING or not policy_id or step.policy_id != policy_id or
                not step.retest_confirmed or step.state_after != "RETEST" or
                step.fired_rule != "CR-EXPANSION-RETEST"):
            raise HandoverError("missing current strict retest decision")
        _inspect(host, candle)
        locked = _locked(host)
        if locked["retest"] != _primitive(_candle(candle)):
            raise HandoverError("retest commit does not identify the founding bar")
        payload = _primitive({"schema_version": HANDOVER_SCHEMA_VERSION, "policy_id": policy_id,
                              "locked": locked, "founding_atr": asdict(host.state.atr_observation)})
        return SetupHandover(_encode(payload), _identity(payload))
    except (AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc


def inspect_pending_bar(host: Any, candle: Any) -> None:
    """Inspect the next bar before ingestion; its index is assigned by the engine.

    Raises without resetting or pricing a live order: an unusable bar cannot
    supply a legitimate close. The caller can retry with a valid bar.
    """
    try:
        st = host.state
        if not _index(st.current_candle_index):
            raise HandoverError("invalid engine decision index")
        next_index = st.current_candle_index + 1
        issues = inspect_candle_inputs(ConstructionInputs(
            state_name=st.current_state.name, direction=st.direction,
            candle_open=candle.open, candle_high=candle.high, candle_low=candle.low,
            candle_close=candle.close, candle_timestamp=candle.timestamp,
            candle_index=next_index, engine_index=next_index,
            engine_atr_abs=st.atr_abs, atr=st.atr_observation))
        if issues:
            raise HandoverError("invalid incoming confirmation bar: " + ", ".join(
                i.code + ":" + i.field for i in issues))
    except (AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc


def inspect_confirmed_position_inputs(host: Any, candle: Any) -> None:
    """Reject unusable live-position inputs before ingestion, resets or exit pricing.

    Reuse the existing candle contract. Check the actual position rather than the
    mutable founding setup: a TP1 trailing stop is legitimate, so no founding lock
    or fresh stop/target formula is imposed on a confirmed position.
    """
    inspect_pending_bar(host, candle)
    try:
        from config_layer.state_identity import Direction
        st, trade = host.state, host.state.active_trade
        if trade is None or trade.status not in ("OPEN", "TP1"):
            raise HandoverError("confirmed position requires a live trade")
        if trade.direction not in (Direction.LONG, Direction.SHORT):
            raise HandoverError("invalid confirmed position direction")
        for name in ("entry_price", "sl_price", "tp1_price", "tp2_price", "risk_pct", "pnl", "partial_pnl"):
            if not _finite(getattr(trade, name)):
                raise HandoverError("invalid confirmed position value: " + name)
        if trade.displacement_origin is not None and not _finite(trade.displacement_origin):
            raise HandoverError("invalid confirmed position value: displacement_origin")
        if (not _index(trade.open_candle_index) or trade.open_candle_index > st.current_candle_index):
            raise HandoverError("invalid confirmed position opening index")
        if not _utc(trade.opened_at) or trade.opened_at > candle.timestamp:
            raise HandoverError("invalid confirmed position opening timestamp")
        if not host.candle_buffer:
            raise HandoverError("confirmed position requires a preceding admitted bar")
        previous = host.candle_buffer[-1]
        if not _utc(previous.timestamp) or candle.timestamp <= previous.timestamp:
            raise HandoverError("confirmed position bar must follow the previous admitted bar")
    except (AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc


def validate_handover_lock(host: Any) -> None:
    """Check immutable evidence before any service consumes mutable setup data."""
    try:
        packet = host.state.construction_handover
        if not isinstance(packet, SetupHandover) or packet.schema_version != HANDOVER_SCHEMA_VERSION:
            raise HandoverError("missing or unsupported strict handover")
        payload = json.loads(packet.payload_json)
        if (_identity(payload) != packet.handover_id or
                payload.get("schema_version") != HANDOVER_SCHEMA_VERSION):
            raise HandoverError("handover identity mismatch")
        if host.state.replay_source_policy_id is not None:
            from config_layer.crt_replay_admission import validate_replay_binding
            validate_replay_binding(host, payload)
        elif (host.constructor.profile != PROFILE_STRICT_FOUNDING or
                host.constructor.policy_identity() != payload["policy_id"]):
            raise HandoverError("construction policy changed during confirmation")
        if _encode(_locked(host)) != _encode(payload["locked"]):
            raise HandoverError("locked setup, cache or execution configuration changed")
    except (AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc


def validate_handover(host: Any, candle: Any) -> None:
    """Before approval, repeat the lock check and inspect current producer inputs."""
    try:
        validate_handover_lock(host)
        _inspect(host, candle)
    except (AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc
