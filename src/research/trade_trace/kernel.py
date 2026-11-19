"""G1 NumPy batch reference; SEM-017 remains the sole exit-math authority.

Geometry is supplied as absolute registered levels, not invented in this adapter.
No parameter search, inference of ATR, calendar or session boundaries occurs here.
The caller supplies inclusive horizon ends and nights held. This is a correctness
reference for a later backend, not a claim of acceleration or independent evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
import numpy as np

from execution.primitives.multi_tp_walk import OracleOutcome, multi_tp_walk
from execution.primitives.costs import ComponentCostModel, CostModel
from execution.primitives.forward_walk import AdverseFill


@dataclass(frozen=True)
class BarrierSpec:
    candidate_id: str
    geometry_id: str
    entry_mode: str
    horizon_clock: str
    partial_fraction: float
    trail_fraction: float | None
    tie_break: str
    runner_stop_pricing: str
    timeout_pricing: str

    def __post_init__(self):
        if (not isinstance(self.candidate_id, str) or not self.candidate_id
                or not isinstance(self.geometry_id, str) or not self.geometry_id
                or self.geometry_id == "NEEDS_ID"):
            raise ValueError("candidate and registered geometry identity required")
        if self.entry_mode not in {"signal_close", "next_open"}:
            raise ValueError("unsupported entry mode")
        if self.horizon_clock not in {"bars", "calendar", "trading_sessions"}:
            raise ValueError("unsupported horizon clock")
        if not np.isfinite(self.partial_fraction) or not 0 <= self.partial_fraction <= 1:
            raise ValueError("invalid partial fraction")
        if self.trail_fraction is not None and (
                not np.isfinite(self.trail_fraction) or not 0 <= self.trail_fraction <= 1):
            raise ValueError("invalid trail fraction")
        if self.tie_break not in {"production", "optimistic", "observable_only"}:
            raise ValueError("unsupported tie break")
        if self.runner_stop_pricing not in {"ledger_blend", "engine_pnl"}:
            raise ValueError("unsupported runner pricing")
        if self.timeout_pricing not in {"mark_to_close", "trail"}:
            raise ValueError("unsupported timeout pricing")


@dataclass(frozen=True)
class _Bar:
    open: float
    high: float
    low: float
    close: float
    index: int


@dataclass(frozen=True)
class BarrierBatch:
    candidate_ids: tuple[str, ...]
    observation_indices: np.ndarray
    outcomes: np.ndarray
    status: np.ndarray
    rr_net: np.ndarray
    entry_indices: np.ndarray
    horizon_end_indices: np.ndarray
    specification_json: str
    walk_id: str = "SEM-017"
    economic_claims_allowed: bool = False

    def field(self, name):
        if name not in {f.name for f in fields(OracleOutcome)}:
            raise KeyError(name)
        result = np.empty(self.outcomes.shape, dtype=object)
        for i, value in enumerate(self.outcomes.flat):
            result.flat[i] = getattr(value, name) if value is not None else None
        return result


def barrier_reference(ohlc, specs, levels, horizon_ends, *, registered_geometry_ids,
                      cost_model, nights_held, observation_indices=None, eligible=None,
                      adverse_fill=None):
    """Return [candidate, observation, long/short] outcomes and explicit censoring.

    levels[P,N,2,3] are SL, TP1, TP2 prices; never formula parameters.
    horizon_ends[P,N] are inclusive original-bar indices, computed by the caller's
    declared clock. Ends outside the data are CENSORED, not full-horizon neither.
    next_open includes that next candle's intrabar exits: the no-lookahead boundary
    passed to SEM-017 is the completed observation candle, preceding the open fill.
    signal_close also starts exits on the next candle. Entry conventions are thus
    explicit and compared on the same observation cohort.
    nights_held[P,N,2] must count actual nights until the observed exit; the caller
    owns its calendar. Component-cost net results with ambiguity are left absent,
    because one compatibility branch cannot price every possible exit kind.
    """
    import json
    import hashlib
    from dataclasses import asdict

    x = np.array(ohlc, dtype=float, copy=True)
    if x.ndim != 2 or x.shape[1] != 4 or not np.isfinite(x).all():
        raise ValueError("ohlc must be finite [T,4] in open/high/low/close order")
    if (x[:, 1] < x[:, 2]).any() or (x[:, 1] < x[:, [0, 3]].max(axis=1)).any() or (
            x[:, 2] > x[:, [0, 3]].min(axis=1)).any():
        raise ValueError("invalid OHLC geometry")
    specs = tuple(specs)
    from .writer import _registry_ids
    declared_ids = set(registered_geometry_ids)
    if declared_ids - _registry_ids():
        raise ValueError("geometry allowlist contains an unknown registry identity")
    if len({s.candidate_id for s in specs}) != len(specs):
        raise ValueError("duplicate candidate id")
    if any(s.geometry_id not in declared_ids for s in specs):
        raise ValueError("unregistered geometry identity")
    if not isinstance(cost_model, (CostModel, ComponentCostModel)):
        raise TypeError("explicit canonical cost model required")
    if isinstance(cost_model, CostModel):
        if not np.isfinite(cost_model.round_trip_bps) or cost_model.round_trip_bps < 0:
            raise ValueError("invalid flat round-trip cost")
    else:
        for name in ("half_spread", "commission", "entry_slippage", "stop_slippage",
                     "swap_long_per_night", "swap_short_per_night"):
            value = getattr(cost_model, name)
            if value is not None and not np.isfinite(value):
                raise ValueError(f"non-finite cost component: {name}")
    if adverse_fill is not None and (not isinstance(adverse_fill, AdverseFill)
                                    or not np.isfinite(adverse_fill.stop_slippage)):
        raise ValueError("invalid adverse fill")
    obs = np.arange(len(x), dtype=int) if observation_indices is None else np.array(observation_indices)
    if obs.ndim != 1 or obs.dtype.kind not in "iu" or (obs < 0).any() or (obs >= len(x)).any():
        raise ValueError("invalid observation indices")
    if len(set(obs.tolist())) != len(obs):
        raise ValueError("duplicate observation index")
    shape = (len(specs), len(obs), 2)
    geometry = np.array(levels, dtype=float, copy=True)
    ends = np.array(horizon_ends, copy=True)
    nights = np.array(nights_held, copy=True)
    if geometry.shape != shape + (3,) or not np.isfinite(geometry).all():
        raise ValueError("levels must be finite [P,N,2,3]")
    if ends.shape != shape[:2] or ends.dtype.kind not in "iu":
        raise ValueError("horizon_ends must be integer [P,N]")
    if nights.shape != shape or nights.dtype.kind not in "iu" or (nights < 0).any():
        raise ValueError("nights_held must be nonnegative integer [P,N,2]")
    mask = np.ones(shape, dtype=bool) if eligible is None else np.array(eligible, copy=True)
    if mask.shape != shape or mask.dtype != bool:
        raise ValueError("eligible must be boolean [P,N,2]")
    outcomes = np.full(shape, None, dtype=object)
    status = np.full(shape, "INELIGIBLE", dtype=object)
    net = np.full(shape, np.nan)
    entries = np.full(shape[:2], -1, dtype=int)
    bars = [_Bar(*map(float, row), i) for i, row in enumerate(x)]
    for p, spec in enumerate(specs):
        for n, origin in enumerate(obs):
            origin = int(origin)
            end = int(ends[p, n])
            entry_i = origin if spec.entry_mode == "signal_close" else origin + 1
            entries[p, n] = entry_i
            if end <= origin:
                raise ValueError("horizon end must follow the observation")
            for side, direction in enumerate(("long", "short")):
                if not mask[p, n, side]:
                    continue
                if entry_i >= len(x):
                    status[p, n, side] = "ENTRY_UNAVAILABLE"
                    continue
                entry = float(x[origin, 3] if spec.entry_mode == "signal_close" else x[entry_i, 0])
                sl, tp1, tp2 = map(float, geometry[p, n, side])
                if not (sl < entry <= tp1 <= tp2 if side == 0 else sl > entry >= tp1 >= tp2):
                    raise ValueError(f"invalid barrier geometry: {spec.candidate_id}/{origin}/{direction}")
                outcome = multi_tp_walk(
                    entry, direction, sl, tp1, tp2, bars[origin + 1:min(end + 1, len(bars))],
                    partial_fraction=spec.partial_fraction, trail_fraction=spec.trail_fraction,
                    tie_break=spec.tie_break, runner_stop_pricing=spec.runner_stop_pricing,
                    timeout_pricing=spec.timeout_pricing, max_forward=end - origin,
                    adverse_fill=adverse_fill, entry_index=origin,
                )
                outcomes[p, n, side] = outcome
                status[p, n, side] = ("AMBIGUOUS" if outcome.ambiguous else
                                      "CENSORED" if outcome.outcome == "TIMEOUT" and end >= len(x)
                                      else "OBSERVED")
                if status[p, n, side] in {"CENSORED", "AMBIGUOUS"}:
                    continue
                if isinstance(cost_model, ComponentCostModel):
                    net[p, n, side] = cost_model.net_rr(
                        outcome.rr_gross, entry, outcome.risk_distance,
                        exit_kind=outcome.exit_kind, direction=direction,
                        nights_held=int(nights[p, n, side]),
                    )
                else:
                    net[p, n, side] = cost_model.net_rr(outcome.rr_gross, entry, outcome.risk_distance)
    for a in (obs, outcomes, status, net, entries, ends):
        a.setflags(write=False)
    inputs = {}
    for name, a in (("ohlc", x), ("levels", geometry), ("horizon_ends", ends),
                    ("observations", obs), ("eligible", mask), ("nights_held", nights)):
        inputs[name] = {"shape": list(a.shape), "dtype": str(a.dtype),
                        "sha256": hashlib.sha256(a.tobytes()).hexdigest()}
    specification = json.dumps({"specs": [asdict(s) for s in specs], "inputs": inputs,
                                "registered_geometry_ids": sorted(declared_ids),
                                "cost": asdict(cost_model),
                                "adverse_fill": asdict(adverse_fill) if adverse_fill else None}, sort_keys=True)
    return BarrierBatch(tuple(s.candidate_id for s in specs), obs, outcomes, status, net,
                        entries, ends, specification)
