"""walk.py — vectorised fixed stop/target walks, parity-bound to the repo's scalar kernels.

Two entry objects, each the exact single-target reduction of an existing kernel:

  close_entry  (B1, every M15 bar)  == `execution.primitives.multi_tp_walk` with partial_fraction=0,
               trail_fraction=None, adverse_fill=None, tie_break="production": enter at bar i's
               CLOSE, walk bars i+1..i+H, stop tested before target on every bar, stop fills at
               the stop, target at the target, open at the horizon -> marked to bar i+H's close.

  open_entry   (B2, HTF signals)    == `research.bar_pipeline.fixed_rr._walk`, plus a horizon:
               enter at bar e's OPEN, walk bars e..e+H-1 (the entry bar's own range counts), on
               every later bar a level already crossed at the OPEN settles first (stop at the
               open, target at the target), then stop-first on the high/low; open at the horizon
               -> marked to the last bar's close (fixed_rr itself has no horizon).

Why vectorised: the B1 grid is ~120 cells x ~237k bars. Scalar walking is hours; this is seconds.
Being a re-implementation, it is bound to the scalar kernels by
`tests/research/test_btc_exit_fit.py` (random-sample exact parity), and must not diverge.
All prices are float64; R is (exit - entry) * d / risk, unrounded.
"""
from __future__ import annotations

import numpy as np

INF = np.iinfo(np.int64).max


def _first_touch_close(high, low, entry, levels, d, kind, hmax):
    """First k in 1..hmax where bar entry_idx+k touches each level. levels: (n, L)."""
    n = len(entry)
    first = np.full(levels.shape, INF, dtype=np.int64)
    for k in range(1, hmax + 1):
        hi = high[k:k + n]
        lo = low[k:k + n]
        m = min(len(hi), n)
        if m == 0:
            break
        if kind == "stop":
            hit = (lo[:m, None] <= levels[:m]) if d > 0 else (hi[:m, None] >= levels[:m])
        else:
            hit = (hi[:m, None] >= levels[:m]) if d > 0 else (lo[:m, None] <= levels[:m])
        sub = first[:m]
        new = hit & (sub == INF)
        sub[new] = k
    return first


def close_entry_grid(o, h, l, c, atr_abs, *, direction, stops, targets, horizons):
    """Every bar as an entry at its close. Returns dict keyed (stop, target, horizon) ->
    dict(pos, r, passive, exit_k). `pos` are entry indices with pos + H <= n-1 and atr > 0."""
    d = 1.0 if direction == "long" else -1.0
    n = len(c)
    hmax = max(horizons)
    ok = np.isfinite(atr_abs) & (atr_abs > 0)
    out = {}
    stops = np.asarray(stops, float)
    sl = c[:, None] - d * stops[None, :] * atr_abs[:, None]                     # (n, S)
    first_sl = _first_touch_close(h, l, c, sl, d, "stop", hmax)
    for t in targets:
        tp = c[:, None] + d * t * stops[None, :] * atr_abs[:, None]             # (n, S)
        first_tp = _first_touch_close(h, l, c, tp, d, "target", hmax)
        for H in horizons:
            valid = ok & (np.arange(n) + H <= n - 1)
            pos = np.nonzero(valid)[0]
            close_H = c[pos + H]
            for si, s in enumerate(stops):
                risk = s * atr_abs[pos]
                fs, ft = first_sl[pos, si], first_tp[pos, si]
                stop_hit = (fs <= H) & (fs <= ft)
                tgt_hit = (~stop_hit) & (ft <= H)
                r = d * (close_H - c[pos]) / risk
                r = np.where(tgt_hit, float(t), r)
                r = np.where(stop_hit, -1.0, r)
                exit_k = np.where(stop_hit, fs, np.where(tgt_hit, ft, H))
                passive = d * (close_H - c[pos]) / risk
                out[(float(s), float(t), int(H))] = {"pos": pos, "r": r, "passive": passive, "exit_k": exit_k}
    return out


def open_entry_grid(o, h, l, c, entries, atr_abs, *, direction, stops, targets, horizons):
    """Sparse entries at bar OPENs (`entries` = execution-bar indices). Stop/target off the
    entry open by stop x atr_abs (per entry). Returns same shape as close_entry_grid; `pos` are
    entry bar indices; passive = d * (close at horizon end - entry) / risk."""
    d = 1.0 if direction == "long" else -1.0
    n = len(c)
    entries = np.asarray(entries, dtype=np.int64)
    atr_abs = np.asarray(atr_abs, float)
    hmax = max(horizons)
    out = {}
    for s in stops:
        for t in targets:
            for H in horizons:
                valid = (entries + H - 1 <= n - 1) & np.isfinite(atr_abs) & (atr_abs > 0)
                e = entries[valid]
                a = atr_abs[valid]
                entry = o[e]
                risk = s * a
                sl = entry - d * risk
                tp = entry + d * t * risk
                r = np.full(len(e), np.nan)
                exit_k = np.full(len(e), H, dtype=np.int64)
                live = np.ones(len(e), bool)
                for k in range(H):
                    if not live.any():
                        break
                    j = e + k
                    if k > 0:
                        oj = o[j]
                        gap_sl = live & ((oj <= sl) if d > 0 else (oj >= sl))
                        r[gap_sl] = d * (oj[gap_sl] - entry[gap_sl]) / risk[gap_sl]
                        exit_k[gap_sl] = k
                        live &= ~gap_sl
                        gap_tp = live & ((oj >= tp) if d > 0 else (oj <= tp))
                        r[gap_tp] = float(t)
                        exit_k[gap_tp] = k
                        live &= ~gap_tp
                    hit_sl = live & ((l[j] <= sl) if d > 0 else (h[j] >= sl))
                    r[hit_sl] = -1.0
                    exit_k[hit_sl] = k
                    live &= ~hit_sl
                    hit_tp = live & ((h[j] >= tp) if d > 0 else (l[j] <= tp))
                    r[hit_tp] = float(t)
                    exit_k[hit_tp] = k
                    live &= ~hit_tp
                last = c[e + H - 1]
                r[live] = d * (last[live] - entry[live]) / risk[live]
                passive = d * (last - entry) / risk
                out[(float(s), float(t), int(H))] = {"pos": e, "r": r, "passive": passive, "exit_k": exit_k}
    return out


def move_sizes(h, l, c, atr_abs, horizons, *, entries=None, entry_price=None, include_entry_bar=False):
    """Max favourable / adverse move over each horizon in ATR units, long-oriented
    (mfe_up = max high above entry, mae_down = entry minus min low). Percentiles only."""
    n = len(c)
    if entries is None:
        entries = np.arange(n)
        entry_price = c
        start = 1
    else:
        entries = np.asarray(entries, np.int64)
        start = 0 if include_entry_bar else 1
    ep = np.asarray(entry_price, float)
    out = {}
    for H in horizons:
        valid = entries + H <= n - 1 if start == 1 else entries + H - 1 <= n - 1
        e = entries[valid]
        p = ep[valid] if len(ep) == len(entries) else ep[e]
        a = atr_abs[e]
        hi = np.full(len(e), -np.inf)
        lo = np.full(len(e), np.inf)
        rng = range(1, H + 1) if start == 1 else range(0, H)
        for k in rng:
            hi = np.maximum(hi, h[e + k])
            lo = np.minimum(lo, l[e + k])
        ok = np.isfinite(a) & (a > 0)
        up = (hi[ok] - p[ok]) / a[ok]
        dn = (p[ok] - lo[ok]) / a[ok]
        q = [10, 25, 50, 75, 90]
        out[int(H)] = {"n": int(ok.sum()),
                       "up_atr_pct": dict(zip(map(str, q), np.percentile(up, q).round(3).tolist())),
                       "down_atr_pct": dict(zip(map(str, q), np.percentile(dn, q).round(3).tolist()))}
    return out
