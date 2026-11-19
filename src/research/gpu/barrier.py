"""SEM-017 array port; authority: execution.primitives.multi_tp_walk.multi_tp_walk.

Production/optimistic paths batch observations and sides on the chosen device.
observable_only uses the canonical CPU branch enumerator explicitly: branch-set
semantics are preserved, with no claim of GPU acceleration for that mode.
Cost accounting, validation, provenance and outcome encoding use L-D authorities.
"""
import hashlib
import json
import numpy as np
from research.trade_trace.kernel import BarrierBatch, barrier_reference
from execution.primitives.multi_tp_walk import OracleOutcome
from execution.primitives.costs import ComponentCostModel
from .arrays import get_backend


def barrier_backend(ohlc, specs, levels, horizon_ends, *, backend="numpy", device="auto",
                    registered_geometry_ids, cost_model, nights_held,
                    observation_indices=None, eligible=None, adverse_fill=None):
    """Same host BarrierBatch contract as barrier_reference; no automatic search.

    Each spec owns an independent vector state. Bars advance in canonical order.
    All cost calculations use the canonical model on host, after exit rounding.
    """
    xp = get_backend(backend, device)
    specs = tuple(specs)
    x = np.array(ohlc, dtype=float, copy=True)
    obs = np.arange(len(x), dtype=int) if observation_indices is None else np.array(observation_indices)
    shape = (len(specs), len(obs), 2)
    mask = np.ones(shape, dtype=bool) if eligible is None else np.array(eligible, copy=True)
    if mask.shape != shape or mask.dtype != bool:
        raise ValueError("eligible must be boolean [P,N,2]")
    branch_mask = mask.copy()
    for p, spec in enumerate(specs):
        if spec.tie_break != "observable_only":
            branch_mask[p] = False
    # The authority validates shape, OHLC, ids, costs, horizons and nights even
    # when no observations are eligible. Only observable_only walks on the host.
    base = barrier_reference(x, specs, levels, horizon_ends,
                             registered_geometry_ids=registered_geometry_ids,
                             cost_model=cost_model, nights_held=nights_held,
                             observation_indices=obs, eligible=branch_mask,
                             adverse_fill=adverse_fill)
    geometry = np.array(levels, dtype=float, copy=True)
    ends = np.array(horizon_ends, copy=True)
    nights = np.array(nights_held, copy=True)
    outcomes, status, net = base.outcomes.copy(), base.status.copy(), base.rr_net.copy()
    entries = base.entry_indices.copy()
    for p, spec in enumerate(specs):
        if spec.tie_break == "observable_only":
            continue
        entry_i = obs + (spec.entry_mode == "next_open")
        entries[p] = entry_i
        present = entry_i < len(x)
        entry_h = x[np.minimum(entry_i, len(x) - 1), 0] if spec.entry_mode == "next_open" else x[obs, 3]
        # [N,2] arrays: columns long/short. Validate only executable geometry,
        # matching the reference's ineligible / unavailable-entry behavior.
        e = xp.array(np.repeat(entry_h[:, None], 2, axis=1))
        sl, tp1, tp2 = [xp.array(geometry[p, :, :, j]) for j in range(3)]
        d = xp.array(np.tile([1., -1.], (len(obs), 1)))
        valid = xp.host((d * (e - sl) > 0) & (d * (tp1 - e) >= 0) & (d * (tp2 - tp1) >= 0))
        active_h = mask[p] & present[:, None]
        if (~valid & active_h).any():
            raise ValueError("invalid barrier geometry")
        active = xp.array(active_h) > 0
        reached = xp.array(np.zeros((len(obs), 2))) > 0
        risk = abs(e - sl)
        # Invalid but ineligible levels must never introduce divide-by-zero.
        risk = xp.where(risk > 0, risk, xp.array(np.ones((len(obs), 2))))
        zero = xp.array(np.zeros((len(obs), 2)))
        mfe, mae, duration, btp = zero + 0, zero + 0, zero + 0, zero + 0
        code, exit_px, gross = zero + 0, e + 0, zero + 0
        gap = zero > 0
        f = spec.partial_fraction
        trail = None if spec.trail_fraction is None else e + spec.trail_fraction * (tp1 - e)
        last_close = e + 0
        max_steps = int(np.max(np.minimum(ends[p], len(x) - 1) - obs, initial=0))
        for step in range(1, max_steps + 1):
            indices = obs + step
            walking = active & (xp.array((indices < len(x)) & (indices <= ends[p]))[:, None] > 0)
            candle = x[np.minimum(indices, len(x) - 1)]
            op, hi, lo, close = [xp.array(np.repeat(candle[:, j, None], 2, axis=1)) for j in range(4)]
            fav = xp.where(d > 0, hi - e, e - lo)
            adv = xp.where(d > 0, lo - e, e - hi)
            mfe = xp.where(walking & (fav > mfe), fav, mfe)
            mae = xp.where(walking & (adv < mae), adv, mae)
            duration = xp.where(walking, zero + step, duration)
            last_close = xp.where(walking, close, last_close)
            stop = xp.where(d > 0, lo <= sl, hi >= sl)
            hit1 = xp.where(d > 0, hi >= tp1, lo <= tp1)
            hit2 = xp.where(d > 0, hi >= tp2, lo <= tp2)
            if spec.tie_break == "production":
                stopping = walking & stop
                taking = walking & ~stop & hit2 & (reached | (zero + f == 0))
                transition = walking & ~stop & ~reached & hit1 & (zero + f > 0)
            else:
                taking = walking & hit2
                stopping = walking & ~hit2 & stop
                transition = walking & ~hit2 & ~stop & ~reached & hit1 & (zero + f > 0)
            fill = sl
            gp = zero > 0
            if adverse_fill is not None:
                gp = xp.where(d > 0, op <= sl, op >= sl) & bool(adverse_fill.model_gaps)
                fill = xp.where(gp, op, sl - d * float(adverse_fill.stop_slippage))
            blend_stop = f * tp1 + (1 - f) * fill
            if spec.runner_stop_pricing == "engine_pnl":
                stop_rr = xp.where(reached, f * d * (tp1 - e) / risk, d * (fill - e) / risk)
                stop_px = xp.where(reached, f * tp1 + (1 - f) * e, fill)
            else:
                stop_px = xp.where(reached, blend_stop, fill)
                stop_rr = d * (stop_px - e) / risk
            target_px = f * tp1 + (1 - f) * tp2
            # Preserve the production single-target arithmetic when f == 0.
            if f == 0:
                target_px = tp2
            exit_px = xp.where(stopping, stop_px, xp.where(taking, target_px, exit_px))
            gross = xp.where(stopping, stop_rr, xp.where(taking, d * (target_px - e) / risk, gross))
            code = xp.where(stopping, xp.where(reached, zero + 2, zero + 1), xp.where(taking, zero + 3, code))
            gap = xp.where(stopping, gp, gap)
            if spec.tie_break == "optimistic" and f > 0:
                transition = transition | (taking & ~reached)
            btp = xp.where(transition, duration, btp)
            reached = reached | transition
            if trail is not None:
                sl = xp.where(transition, trail, sl)
            active = active & ~(stopping | taking)
        runner_px = last_close if spec.timeout_pricing == "mark_to_close" else sl
        timeout_px = xp.where(reached, f * tp1 + (1 - f) * runner_px, last_close)
        # Empty future: canonical returns entry and zero even if no bar is read.
        timeout_px = xp.where(duration > 0, timeout_px, e)
        exit_px = xp.where(active, timeout_px, exit_px)
        gross = xp.where(active, d * (timeout_px - e) / risk, gross)
        host = [xp.host(a) for a in (code, exit_px, gross, duration, reached, btp, mfe, mae, risk, gap)]
        for n in range(len(obs)):
            for side, direction in enumerate(("long", "short")):
                if not mask[p, n, side]:
                    continue
                if not present[n]:
                    status[p, n, side] = "ENTRY_UNAVAILABLE"
                    continue
                c, px, rr, dur, r1, b1, mf, ma, rk, gp = [a[n, side].item() for a in host]
                outcome = ("TIMEOUT", "STOPPED", "TP1_BE_STOP", "TP1_TP2")[int(c)]
                kind = "TIMEOUT" if c == 0 else "TP_HIT" if c == 3 else "SL_HIT"
                o = OracleOutcome(outcome, round(rr, 6), round(px, 8), int(dur), bool(r1),
                                  int(b1) if r1 else None, round(mf, 8), round(ma, 8), rk, kind, bool(gp))
                outcomes[p, n, side] = o
                status[p, n, side] = "CENSORED" if c == 0 and ends[p, n] >= len(x) else "OBSERVED"
                if status[p, n, side] == "OBSERVED":
                    kw = dict(exit_kind=kind, direction=direction, nights_held=int(nights[p, n, side])) if isinstance(cost_model, ComponentCostModel) else {}
                    net[p, n, side] = cost_model.net_rr(o.rr_gross, float(entry_h[n]), o.risk_distance, **kw)
    specification = json.loads(base.specification_json)
    specification["inputs"]["eligible"] = {"shape": list(mask.shape), "dtype": str(mask.dtype),
                                              "sha256": hashlib.sha256(mask.tobytes()).hexdigest()}
    for a in (outcomes, status, net, entries):
        a.setflags(write=False)
    return BarrierBatch(base.candidate_ids, base.observation_indices, outcomes, status, net,
                        entries, base.horizon_end_indices, json.dumps(specification, sort_keys=True))
