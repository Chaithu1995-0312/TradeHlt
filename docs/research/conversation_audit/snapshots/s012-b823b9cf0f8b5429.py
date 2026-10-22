"""Research value producers; all mathematics dispatches through the public registry.

MKT-C08 inputs end strictly before the signal. TRS-09 is a gross eventual null,
not a jump-aware or conditional-on-settlement forecast. No orders, no feature
pipeline mutation, no volatility-scaling producer, no censored edge comparison.
An optional validated ontology snapshot avoids repeated loader copies; default calls
retain the existing loader and identities.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from features.derived_math import EventualBarrierNull, TrailingPriceChangeMoments
from features.formula_registry import compute_research, validate_research_registry
from semantics.identity import parameterization_id

_MOMENT_PARAMS = {
    "lookback_changes": 256, "exclude_signal_bar": True, "ddof": 1,
    "price_basis": "price_changes", "provider": "mt5", "instrument": "BTCUSD",
}


@dataclass(frozen=True)
class MomentReading:
    concept_id: str
    parameterization_id: str
    available_at: int
    signal_index: int
    timeframe: str
    clock_id: str
    value: TrailingPriceChangeMoments


@dataclass(frozen=True)
class NullReading:
    concept_id: str
    parameterization_id: str
    available_at: int
    signal_index: int
    timeframe: str
    clock_id: str
    direction: str
    value: EventualBarrierNull
    horizon: str = "eventual"
    claim_mode: str = "diagnostic_only"
    net_expected_r: None = None


def produce_moments(
    closes: Sequence[float], signal_index: int, *, timeframe: str, clock_id: str, ontology=None,
) -> MomentReading | None:
    if timeframe not in ("M1", "M5", "M15", "H1", "H4", "D1", "W1"):
        raise ValueError("timeframe is outside the approved grid")
    if clock_id != "mt5_icmarkets_xau":
        raise ValueError("clock_id is not the user-reviewed BTCUSD corpus clock")
    if ontology is not None and validate_research_registry(ontology):
        raise ValueError("invalid research ontology snapshot")
    result = compute_research(
        "trailing_price_change_moments", ontology=ontology, closes=closes, signal_index=signal_index,
    )
    if result is None:
        return None
    identity = parameterization_id("MKT-C08", _MOMENT_PARAMS, _MOMENT_PARAMS)
    return MomentReading(
        "MKT-C08", identity, result.latest_input_index, signal_index,
        timeframe, clock_id, result,
    )


def produce_eventual_null(
    moments: MomentReading | None, *, stop_distance: float, target_distance: float,
    direction: str, ontology=None,
) -> NullReading | None:
    if moments is None:
        return None
    if moments.concept_id != "MKT-C08" or moments.value.n_changes != 256:
        raise ValueError("moments must carry the registered causal input identity")
    if moments.available_at != moments.signal_index - 1:
        raise ValueError("moment availability must be the prior bar")
    if moments.value.latest_input_index != moments.available_at:
        raise ValueError("moment input watermark disagrees with availability")
    if moments.clock_id != "mt5_icmarkets_xau" or moments.timeframe not in (
        "M1", "M5", "M15", "H1", "H4", "D1", "W1",
    ):
        raise ValueError("moment corpus identity is outside the approved experiment")
    identity = parameterization_id("MKT-C08", _MOMENT_PARAMS, _MOMENT_PARAMS)
    if moments.parameterization_id != identity:
        raise ValueError("moments carry an unregistered parameterization")
    if ontology is not None and validate_research_registry(ontology):
        raise ValueError("invalid research ontology snapshot")
    result = compute_research(
        "eventual_brownian_barrier_null", ontology=ontology,
        mean_change=moments.value.mean_change,
        sample_variance=moments.value.sample_variance,
        stop_distance=stop_distance, target_distance=target_distance, direction=direction,
    )
    if result is None:
        return None
    params = {
        "direction": direction, "horizon": "eventual", "basis": "gross",
        "claim_mode": "diagnostic_only", "lookback_changes": 256,
        "variance_ddof": 1, "censoring_policy": "split_boundary_censored",
    }
    identity = parameterization_id("TRS-09", params, params)
    return NullReading(
        "TRS-09", identity, moments.signal_index, moments.signal_index,
        moments.timeframe, moments.clock_id, direction, result,
    )
