"""stack_staged: staged stack search with a window split and null-calibrated pass bars.

Design: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md §10 (owner 2026-11-25
chose "staged search with a window split" and "null-calibrated grid"). Reuses `stack_search` for the
states, point-in-time joins, excess outcomes, day-clustered test, one-trade-at-a-time and payout.
Rules, all fixed before the run:

  * window split, train windows in date order (``STAGE_WINDOWS``): stage 1 *context* on windows 1-3,
    stage 2 *setup* on windows 4-5, stage 3 *trigger* on windows 6-7, so each stage tests rows the earlier
    selection never saw;
  * stage 1 candidate = context option x direction, per pair and track; stage 2 = stage-1 survivor x setup
    option; stage 3 = stage-2 survivor x trigger FM (track B) or the stage-2 survivor itself on the
    stage-3 windows (track A, trigger = a row of the CRT event pool, see `stack_search`). A survivor keeps its direction;
  * test: `stack_search._cluster_test` on excess net R (same window / timeframe / direction baseline),
    clustered by (window, UTC day), n >= N_MIN, >= 2 days, positive mean only;
  * pass bar from the null (it replaces BH): ``NULL_ROTATIONS`` rotations of the stage's outcomes (each
    window's trigger-bar outcomes and validity rolled by a random ``SHIFT_DAYS`` x the window's measured bars
    per UTC day (`bars_per_day`, about 75 M15 bars on gold; 2026-11-26 pre-run fix, it was a nominal 96),
    and never less than ``SHIFT_DAYS[0]`` days of wall clock, shared by every pair and direction on that
    timeframe; CRT outcomes rolled within window and direction by a row shift that keeps every row at least
    ``SHIFT_DAYS[0]`` days of wall clock from its partner (`min_row_shift`; it was any shift >= 1 row);
    a missing outcome is masked out of n and the mean (it was counted as 0R); sums in float64; states
    stay in place). Threshold = the ``NULL_ALPHA`` quantile of the null's smallest positive-mean p over
    the whole stage family of the track (family-wise error NULL_ALPHA per stage and track); a rotation
    with no positive-mean test counts as p = 1. Pass = p <= threshold, at most ``KEEP_MAX`` per
    (pair, track, direction), best p first;
  * final pass = passes stage 3 and, one trade at a time on the stage-3 windows, keeps excess mean > 0;
    payout (`core.firm_rules.payout_goal`, P/L = net R x stop budget) on those trades (descriptive).
Descriptive, train only, no holdout, no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.study import stack_search as ss

STAGES = ("context", "setup", "trigger")
STAGE_WINDOWS = {"context": (0, 1, 2), "setup": (3, 4), "trigger": (5, 6)}
NULL_ROTATIONS = 200
NULL_ALPHA = 0.10
SHIFT_DAYS = (5, 25)
KEEP_MAX = 25
SEED = 20261125
DIRECTIONS = ("long", "short")


def bars_per_day(ts) -> float:
    """Bars per UTC calendar day that has bars, measured on the window itself (gold: about 75 M15 bars, not 96)."""
    t = pd.to_datetime(pd.Series(ts))
    days = t.dt.normalize().nunique()
    return len(t) / days if days else 0.0


def min_row_shift(ts, days: float) -> int:
    """Smallest circular row shift k that puts every row's partner at least ``days`` of wall clock away:
    k >= the largest number of rows inside any half-open ``days`` span starting at a row (rows sorted)."""
    t = pd.to_datetime(pd.Series(ts)).to_numpy("datetime64[ns]")
    if not len(t):
        return 0
    end = np.searchsorted(t, t + np.timedelta64(int(days * 86400), "s"), side="left")
    return int((end - np.arange(len(t))).max())


def rotation_shifts(uni: dict, n_windows: int, rng, rotations: int, report: dict | None = None) -> dict:
    """Shift per rotation: ("B", T, window) -> bars; ("A", T, window, direction) -> CRT pool rows.

    Track B: a random whole number of days in ``SHIFT_DAYS`` x the window's measured bars per day
    (`bars_per_day`), folded into [k_min, n - k_min] (k_min = the bar shift that is ``SHIFT_DAYS[0]`` days of
    wall clock), so no shift wraps round to (almost) zero on a short window.
    Track A: a row shift drawn from [k_min, m - k_min], k_min = `min_row_shift` at ``SHIFT_DAYS[0]`` days, so
    every pool row is paired with a row at least that far away in both roll directions. A pool too short for
    that (m < 2 k_min + 1) gets shift 0, i.e. the null equals the real outcomes there (conservative), and is
    listed in ``report["rotation_infeasible"]``; ``report["bars_per_day"]`` records the measured counts."""
    out = {}
    rep = report if report is not None else {}
    rep.setdefault("rotation_infeasible", [])
    rep.setdefault("bars_per_day", {})
    lo_days = SHIFT_DAYS[0]
    for T, tr in uni["trig"].items():
        B, C = tr["bars"], tr["crt"]
        for k in range(n_windows):
            bw = B["window"].to_numpy() == k
            n = int(bw.sum())
            ts_b = B.loc[bw, "entry_ts"]
            bpd = bars_per_day(ts_b)
            rep["bars_per_day"][f"{T}:{k}"] = round(bpd, 2)
            days = rng.integers(SHIFT_DAYS[0], SHIFT_DAYS[1] + 1, rotations)
            kmin_b = max(1, min_row_shift(ts_b, lo_days))
            kb = np.rint(days * bpd).astype(int)
            if n >= 2 * kmin_b + 1:
                # fold into [kmin, n - kmin]: a shift near a whole window length would wrap to ~0 (same rows)
                out[("B", T, k)] = kmin_b + (np.maximum(kb, kmin_b) - kmin_b) % (n - 2 * kmin_b + 1)
            else:
                out[("B", T, k)] = np.zeros(rotations, int)
                if n:
                    rep["rotation_infeasible"].append(f"B:{T}:{k}")
            for d in DIRECTIONS:
                cw = ((C["window"] == k) & (C["direction"] == d)).to_numpy()
                m = int(cw.sum())
                kmin = max(1, min_row_shift(C.loc[cw, "entry_ts"], lo_days))
                if m >= 2 * kmin + 1:
                    out[("A", T, k, d)] = rng.integers(kmin, m - kmin + 1, rotations)
                else:
                    out[("A", T, k, d)] = np.zeros(rotations, int)
                    if m:
                        rep["rotation_infeasible"].append(f"A:{T}:{k}:{d}")
    return out


def _segments(window: np.ndarray):
    w = np.asarray(window)
    if not len(w):
        return [], []
    s = np.flatnonzero(np.r_[True, w[1:] != w[:-1]])
    e = np.r_[s[1:], len(w)]
    return list(zip(s.tolist(), e.tolist())), w[s].tolist()


def roll_segments(a: np.ndarray, segs: list, shifts: list) -> np.ndarray:
    """Roll each contiguous segment of ``a`` by its own shift (values never leave their window)."""
    out = np.empty_like(a)
    for (s, e), k in zip(segs, shifts):
        out[s:e] = np.roll(a[s:e], int(k))
    return out


def _eval(M: np.ndarray, x: np.ndarray, valid, starts: np.ndarray, n_min: int):
    """(n, mean, p) per mask row; p NaN where untestable."""
    k = M.shape[0]
    if k == 0 or M.shape[1] == 0 or not len(starts):
        return np.zeros(k, np.int32), np.full(k, np.nan, np.float32), np.full(k, np.nan)
    W = M if valid is None else M * valid.astype(M.dtype)
    xx = np.asarray(x, np.float64) if valid is None else np.where(valid, x, 0.0).astype(np.float64)
    Nd = np.add.reduceat(W, starts, axis=1)
    Sd = np.add.reduceat(W * xx, starts, axis=1)
    n, mean, p, _ = ss._cluster_test(Nd, Sd, n_min)
    return n, mean, p


def _min_positive_p(mean, p) -> float:
    ok = np.isfinite(p) & (mean > 0)
    return float(p[ok].min()) if ok.any() else 1.0


class _Block:
    """One (pair, track, direction) slice of a stage family on that stage's rows."""

    def __init__(self, pair, track, d, keys, masks, x, valid, starts, segs, shift_keys):
        self.pair, self.track, self.d, self.keys = pair, track, d, keys
        self.M, self.x, self.valid, self.starts = masks, x, valid, starts
        self.segs, self.shift_keys = segs, shift_keys

    def real(self, n_min):
        return _eval(self.M, self.x, self.valid, self.starts, n_min)

    def null_min(self, sh: dict, r: int, n_min: int) -> float:
        s = [sh[k][r] for k in self.shift_keys]
        x = roll_segments(self.x, self.segs, s)
        v = None if self.valid is None else roll_segments(self.valid, self.segs, s)
        n, mean, p = _eval(self.M, x, v, self.starts, n_min)
        return _min_positive_p(mean, p)


def _mask(opts: dict, key: tuple) -> np.ndarray:
    m = opts["context"][key[0]][1]
    if len(key) > 1:
        m = m & opts["setup"][key[1]][1]
    if len(key) > 2:
        m = m & opts["trigger"][key[2]][1]
    return m


def _extend(stage: str, track: str, prefixes: list, opts: dict) -> list:
    if stage == "context":
        return [(c,) for c in range(len(opts["context"]))]
    if stage == "setup":
        return [p + (u,) for p in prefixes for u in range(len(opts["setup"]))]
    if track == "A":
        return list(prefixes)
    return [p + (t,) for p in prefixes for t in range(len(opts["trigger"]))]


def _block(uni, stack, opts, track, d, keys, wins) -> _Block:
    T = stack["trigger"]
    B = uni["trig"][T]["bars"]
    bvalid = B["valid"].to_numpy()
    if track == "B":
        idx = np.flatnonzero(np.isin(B["window"].to_numpy(), wins))
        M = np.array([_mask(opts, k)[idx] for k in keys], dtype=np.float32).reshape(len(keys), len(idx))
        xr = B[f"x_{d}"].to_numpy(float)[idx]
        x = np.where(np.isfinite(xr), xr, 0.0)                  # float64; a missing outcome is masked, not 0R
        win, ts, valid = B["window"].to_numpy()[idx], B["entry_ts"].iloc[idx], bvalid[idx] & np.isfinite(xr)
        segs, sw = _segments(win)
        skeys = [("B", T, int(k)) for k in sw]
    else:
        C = uni["trig"][T]["crt"]
        cd = C[(C["direction"] == d) & C["window"].isin(wins)]
        bi = cd["bar"].to_numpy(int)
        M = np.array([(_mask(opts, k) & bvalid)[bi] for k in keys], dtype=np.float32).reshape(len(keys), len(bi))
        xr = cd["x"].to_numpy(float)
        x = np.where(np.isfinite(xr), xr, 0.0)                  # float64; a missing outcome is masked, not 0R
        win, ts, valid = cd["window"].to_numpy(), cd["entry_ts"], np.isfinite(xr)
        segs, sw = _segments(win)
        skeys = [("A", T, int(k), d) for k in sw]
    starts = ss._groups(win, ts)[0] if len(win) else np.zeros(0, int)
    return _Block(stack["pair"], track, d, keys, M, x, valid, starts, segs, skeys)


def _label(opts: dict, key: tuple, track: str) -> dict:
    c = opts["context"][key[0]][0]
    out = {"context": f"{c[0]}@{c[1]}{c[2]}", "setup": None, "trigger": None}
    if len(key) > 1:
        u = opts["setup"][key[1]][0]
        out["setup"] = f"{u[0]}@{u[1]}"
    if len(key) > 2:
        out["trigger"] = "@".join(opts["trigger"][key[2]][0])
    elif track == "A" and len(key) == 2:
        out["trigger"] = "CRT"
    return out


def staged(windows: list, roles: dict, *, firm, pay, own_daily_cap_usd: float, stop_budget_usd: float,
           n_min: int, stage_windows: dict | None = None, rotations: int = NULL_ROTATIONS,
           alpha: float = NULL_ALPHA, keep_max: int = KEEP_MAX, seed: int = SEED, payout: bool = True) -> dict:
    """Run the three stages. Returns {summary, stages (every tested candidate), final, payout}."""
    from core.firm_rules import payout_goal

    sw = stage_windows or STAGE_WINDOWS
    need = max(max(v) for v in sw.values()) + 1
    if len(windows) != need or set(sw) != set(STAGES):
        raise ss.StackSearchError(f"staged search needs {need} windows split as {sw}, got {len(windows)}")
    used = [k for s in STAGES for k in sw[s]]
    if len(set(used)) != len(used):
        raise ss.StackSearchError("a window may serve only one stage")
    uni = ss.build_universe(windows, roles)
    stacks = {s["pair"]: s for s in roles["stacks"]}
    opts = {p: ss.stack_options(uni, windows, s) for p, s in stacks.items()}
    rot_report = {}
    sh = rotation_shifts(uni, len(windows), np.random.default_rng(seed), rotations, rot_report)
    alive = {(p, t, d): [()] for p in stacks for t in ("A", "B") for d in DIRECTIONS}
    rows, summary = [], {"stages": {}, "aliases": {p: o["aliases"] for p, o in opts.items()}}
    for stage in STAGES:
        wins = tuple(sw[stage])
        summary["stages"][stage] = {"windows": list(wins)}
        for track in ("A", "B"):
            blocks = []
            for (p, t, d), pre in alive.items():
                if t != track or not pre:
                    continue
                keys = _extend(stage, track, pre, opts[p])
                if keys:
                    blocks.append(_block(uni, stacks[p], opts[p], track, d, keys, wins))
            real = [b.real(n_min) for b in blocks]
            null = np.ones(rotations)
            for b in blocks:
                for r in range(rotations):
                    null[r] = min(null[r], b.null_min(sh, r, n_min))
            thr = float(np.quantile(null, alpha)) if blocks else None
            tested = int(sum(np.isfinite(p).sum() for _, _, p in real))
            real_min = min([_min_positive_p(m, p) for _, m, p in real], default=1.0)
            passed = 0
            for (p_, t_, d_) in [k for k in alive if k[1] == track]:
                alive[(p_, t_, d_)] = []
            for b, (n, mean, p) in zip(blocks, real):
                ok = np.isfinite(p) & (mean > 0) & (p <= thr)
                order = np.argsort(np.where(ok, p, np.inf))[:keep_max]
                keep = [b.keys[i] for i in order if ok[i]]
                alive[(b.pair, track, b.d)] = keep
                passed += int(ok.sum())
                for i, key in enumerate(b.keys):
                    if not np.isfinite(p[i]):
                        continue
                    rows.append({"stage": stage, "track": track, "pair": b.pair, "direction": b.d,
                                 "key": key, **_label(opts[b.pair], key, track), "n": int(n[i]),
                                 "mean_excess_r": float(mean[i]), "p": float(p[i]),
                                 "passes": bool(ok[i]), "kept": key in keep})
            summary["stages"][stage][track] = {
                "family_tests": tested, "blocks": len(blocks), "threshold_p": thr,
                "null_min_p_quantiles": {q: float(np.quantile(null, q)) for q in (0.05, 0.10, 0.50)},
                "real_min_positive_p": real_min, "passed": passed,
                "kept": sum(len(v) for k, v in alive.items() if k[1] == track)}
            print(f"[staged] {stage:<7} track {track}: {tested:>7} tests  null threshold "
                  f"{thr if thr is None else f'{thr:.3g}'}  real min p {real_min:.3g}  passed {passed}", flush=True)
    wins3 = tuple(sw["trigger"])
    data_end = max(w[f"every_bar_{T}"]["exit_ts"].max() for w in windows for T in ss.TRIGGER_TFS)
    final, pays = [], []
    for (p, track, d), keys in alive.items():
        for key in keys:
            ci, ui = key[0], key[1]
            ti = key[2] if len(key) > 2 else 0
            e = ss.candidate_entries(uni, windows, stacks[p], track, ci, ui, ti, d, opts[p])
            seq = ss.one_at_a_time(e[e["window"].isin(wins3)].reset_index(drop=True))
            ok = bool(len(seq) and seq["x"].mean() > 0)
            row = {"track": track, "pair": p, "direction": d, **_label(opts[p], key, track), "key": key,
                   "seq_trades": len(seq), "seq_mean_excess_r": float(seq["x"].mean()) if len(seq) else None,
                   "seq_mean_net_r": float(seq["y_net"].mean()) if len(seq) else None, "final_pass": ok}
            final.append(row)
            if ok and payout:
                trades = ss.payout_trades(seq, stop_budget_usd)
                pays.append({**row, **ss._payout_row(payout_goal(
                    firm, pay, trades, own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd,
                    data_end=data_end))})
    final_df = pd.DataFrame(final, columns=["track", "pair", "direction", "context", "setup", "trigger", "key",
                                            "seq_trades", "seq_mean_excess_r", "seq_mean_net_r", "final_pass"])
    summary["final"] = {t: int(final_df.loc[final_df["track"] == t, "final_pass"].sum()) for t in ("A", "B")}
    summary["rules"] = {"stage_windows": {s: list(sw[s]) for s in STAGES}, "rotations": rotations,
                        "alpha": alpha, "shift_days": list(SHIFT_DAYS), "min_shift_days": SHIFT_DAYS[0],
                        "bars_per_day": rot_report["bars_per_day"],
                        "rotation_infeasible": rot_report["rotation_infeasible"], "keep_max": keep_max, "seed": seed,
                        "n_min": n_min, "test": "day-clustered excess net R vs 0, positive mean, p <= null threshold"}
    return {"summary": summary, "stages": pd.DataFrame(rows), "final": final_df, "payout": pd.DataFrame(pays)}
