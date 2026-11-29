"""stack_staged_tree: track A staged search, context -> setup -> CRT entry kind, all train windows, whole-tree null.

Design: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md §11 (owner 2026-11-26:
"Context first"; trigger = CRT entry kind; "All 7, charged threshold"; W1 gap run and recorded; rules approved).
Track A only. Reuses `stack_search` (states, point-in-time joins, excess outcomes, the day-clustered Student-t
test, one trade at a time, payout) and `stack_staged` (rotations, segment roll, mask evaluation).
Rules, all fixed before the run:

  * rows: the CRT event pool of each stack's trigger timeframe (`stack_search.build_universe`: one row per
    (time, direction), the first in walk order), every train window, per direction;
  * stage 1 candidate = context option (FM, timeframe, state) x direction, per pair; stage 2 = stage-1 kept
    x setup option (FM, timeframe); stage 3 = stage-2 kept x CRT entry kind (`entry_kind` of the pool row);
    a candidate keeps its direction;
  * test at every stage: `stack_search._cluster_test` on excess net R (same window and direction pool
    baseline), clustered by (window, UTC day), n >= N_MIN and >= `stack_search.CLUSTER_MIN_DAYS` days,
    Student t with days - 1 degrees of freedom;
  * keep rule (stages 1 and 2): the ``KEEP_MAX`` positive-mean candidates with the smallest p per
    (pair, direction); no threshold, so the same rule runs unchanged under the null;
  * charged pass bar (all stages on the same windows, design §7.2 B): ``NULL_ROTATIONS`` rotations of the
    pool outcomes within window and direction (`stack_staged.rotation_shifts`: every row's partner at least
    ``SHIFT_DAYS[0]`` days of wall clock away; states and entry kinds stay on their rows; a missing outcome
    is masked with its validity, never counted as 0R; sums in float64); each rotation reruns the WHOLE tree (stage 1 -> keep -> stage 2 -> keep -> stage 3)
    and records its smallest positive-mean stage-3 p over every pair and direction; threshold = the
    ``NULL_ALPHA`` quantile of those minima (a rotation with none counts as p = 1). The selection in
    stages 1-2 is therefore charged to the final test;
  * final pass = a stage-3 candidate with positive mean and p <= threshold that, one trade at a time over
    all train windows, keeps excess mean > 0; payout (`core.firm_rules.payout_goal`) on those trades;
  * W1 gap: where a window has no W1 state the W1 context options are simply false there; the summary
    records, per pair and direction, the rows per window on which any W1 context option is defined.
Descriptive, train only, no holdout, no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.study import stack_search as ss
from research.study import stack_staged as st

STAGES = ("context", "setup", "trigger")
KEEP_MAX = 25
NULL_ROTATIONS = 200
NULL_ALPHA = 0.10
SEED = 20261126
DIRECTIONS = st.DIRECTIONS


class _Rows:
    """Track A rows of one (pair, direction): context / setup / kind masks over the CRT pool rows."""

    def __init__(self, uni: dict, stack: dict, opts: dict, d: str, kinds: list):
        T = stack["trigger"]
        C, B = uni["trig"][T]["crt"], uni["trig"][T]["bars"]
        cd = C[C["direction"] == d].reset_index(drop=True)
        bi = cd["bar"].to_numpy(int)
        bvalid = B["valid"].to_numpy()[bi]
        n = len(cd)
        self.pair, self.d, self.T, self.rows, self.kinds = stack["pair"], d, T, cd, kinds
        self.ctx = np.array([m[bi] & bvalid for _, m in opts["context"]], bool).reshape(len(opts["context"]), n)
        self.setup = np.array([m[bi] for _, m in opts["setup"]], bool).reshape(len(opts["setup"]), n)
        ek = cd["entry_kind"].astype(str).to_numpy() if n else np.array([], str)
        self.kind = np.array([ek == k for k in kinds], bool).reshape(len(kinds), n)
        xr = cd["x"].to_numpy(float)
        self.valid = np.isfinite(xr)                           # a missing outcome is masked, not 0R
        self.x = np.where(self.valid, xr, 0.0)                  # float64
        win = cd["window"].to_numpy()
        self.segs, sw = st._segments(win)
        self.shift_keys = [("A", T, int(k), d) for k in sw]
        self.starts = ss._groups(win, cd["entry_ts"])[0] if n else np.zeros(0, int)

    def mask(self, key: tuple) -> np.ndarray:
        m = self.ctx[key[0]]
        if len(key) > 1:
            m = m & self.setup[key[1]]
        if len(key) > 2:
            m = m & self.kind[key[2]]
        return m

    def extend(self, stage: str, prefixes: list) -> list:
        if stage == "context":
            return [(c,) for c in range(self.ctx.shape[0])]
        width = self.setup.shape[0] if stage == "setup" else self.kind.shape[0]
        return [p + (j,) for p in prefixes for j in range(width)]

    def rolled(self, sh: dict, r: int) -> tuple:
        """(outcomes, validity) of rotation ``r``; validity travels with its outcome."""
        s = [sh[k][r] for k in self.shift_keys]
        return st.roll_segments(self.x, self.segs, s), st.roll_segments(self.valid, self.segs, s)


def _tree(R: _Rows, x: np.ndarray, valid: np.ndarray, n_min: int, keep_max: int, record=None):
    """Run stage 1 -> keep -> stage 2 -> keep -> stage 3 on outcomes ``x``. Returns the stage-3
    (keys, n, mean, p); ``record(stage, keys, n, mean, p, kept)`` sees every stage."""
    pre = [()]
    for stage in STAGES:
        keys = R.extend(stage, pre)
        if not keys or not len(R.x):
            return [], np.zeros(0, np.int32), np.zeros(0, np.float32), np.zeros(0)
        M = np.array([R.mask(k) for k in keys], dtype=np.float32).reshape(len(keys), len(R.x))
        n, mean, p = st._eval(M, x, valid, R.starts, n_min)
        ok = np.isfinite(p) & (mean > 0)
        order = np.argsort(np.where(ok, p, np.inf))[:keep_max]
        kept = [keys[i] for i in order if ok[i]]
        if record is not None:
            record(stage, keys, n, mean, p, kept)
        if stage == "trigger":
            return keys, n, mean, p
        pre = kept


def _label(opts: dict, R: _Rows, key: tuple) -> dict:
    out = st._label(opts, key[:2], "B")
    out["trigger"] = R.kinds[key[2]] if len(key) > 2 else None
    return out


def staged_tree(windows: list, roles: dict, *, firm, pay, own_daily_cap_usd: float, stop_budget_usd: float,
                n_min: int, rotations: int = NULL_ROTATIONS, alpha: float = NULL_ALPHA, keep_max: int = KEEP_MAX,
                seed: int = SEED, payout: bool = True) -> dict:
    """Run the track A tree on all windows. Returns {summary, stages (every tested candidate), final, payout}."""
    from core.firm_rules import payout_goal

    uni = ss.build_universe(windows, roles)
    stacks = {s["pair"]: s for s in roles["stacks"]}
    opts = {p: ss.stack_options(uni, windows, s) for p, s in stacks.items()}
    kinds = {T: sorted(uni["trig"][T]["crt"]["entry_kind"].astype(str).unique().tolist()) for T in ss.TRIGGER_TFS}
    blocks = [_Rows(uni, stacks[p], opts[p], d, kinds[stacks[p]["trigger"]]) for p in stacks for d in DIRECTIONS]
    rot_report = {}
    sh = st.rotation_shifts(uni, len(windows), np.random.default_rng(seed), rotations, rot_report)

    rows, tested = [], {s: 0 for s in STAGES}
    real = []
    for R in blocks:
        def rec(stage, keys, n, mean, p, kept, R=R):
            tested[stage] += int(np.isfinite(p).sum())
            for i, key in enumerate(keys):
                if np.isfinite(p[i]):
                    rows.append({"stage": stage, "pair": R.pair, "direction": R.d, "key": key,
                                 **_label(opts[R.pair], R, key), "n": int(n[i]), "mean_excess_r": float(mean[i]),
                                 "p": float(p[i]), "kept": key in kept})
        real.append(_tree(R, R.x, R.valid, n_min, keep_max, rec))

    null = np.ones(rotations)
    for r in range(rotations):
        for R in blocks:
            x_r, v_r = R.rolled(sh, r)
            _, _, mean, p = _tree(R, x_r, v_r, n_min, keep_max)
            null[r] = min(null[r], st._min_positive_p(mean, p))
    thr = float(np.quantile(null, alpha))
    real_min = min([st._min_positive_p(m, p) for _, _, m, p in real], default=1.0)

    data_end = max(w[f"every_bar_{T}"]["exit_ts"].max() for w in windows for T in ss.TRIGGER_TFS)
    final, pays = [], []
    for R, (keys, n, mean, p) in zip(blocks, real):
        ok = np.isfinite(p) & (mean > 0) & (p <= thr)
        for i in np.flatnonzero(ok):
            key = keys[i]
            e = R.rows.loc[R.mask(key) & R.valid, ["entry_ts", "exit_ts", "y_net", "x", "window", "cost_r"]]
            seq = ss.one_at_a_time(e.sort_values("entry_ts").reset_index(drop=True))
            good = bool(len(seq) and seq["x"].mean() > 0)
            row = {"pair": R.pair, "direction": R.d, **_label(opts[R.pair], R, key), "key": key,
                   "n": int(n[i]), "mean_excess_r": float(mean[i]), "p": float(p[i]), "seq_trades": len(seq),
                   "seq_mean_excess_r": float(seq["x"].mean()) if len(seq) else None,
                   "seq_mean_net_r": float(seq["y_net"].mean()) if len(seq) else None, "final_pass": good}
            final.append(row)
            if good and payout:
                trades = ss.payout_trades(seq, stop_budget_usd)
                pays.append({**row, **ss._payout_row(payout_goal(
                    firm, pay, trades, own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd,
                    data_end=data_end))})

    w1 = {}
    for R in blocks:
        idx = [i for i, (lab, _) in enumerate(opts[R.pair]["context"]) if lab[1] == "W1"]
        any_w1 = R.ctx[idx].any(0) if idx else np.zeros(len(R.x), bool)
        win = R.rows["window"].to_numpy()
        w1[f"{R.pair}:{R.d}"] = {"w1_context_options": len(idx),
                                 "rows_per_window": [int((win == k).sum()) for k in range(len(windows))],
                                 "rows_with_w1_state_per_window": [int((any_w1 & (win == k)).sum())
                                                                   for k in range(len(windows))]}
    stages_df = pd.DataFrame(rows, columns=["stage", "pair", "direction", "key", "context", "setup", "trigger", "n",
                                            "mean_excess_r", "p", "kept"])
    final_df = pd.DataFrame(final, columns=["pair", "direction", "context", "setup", "trigger", "key", "n",
                                            "mean_excess_r", "p", "seq_trades", "seq_mean_excess_r",
                                            "seq_mean_net_r", "final_pass"])
    summary = {
        "track": "A", "windows": len(windows), "entry_kinds": kinds,
        "pool_rows": {f"{R.pair}:{R.d}": int(len(R.x)) for R in blocks},
        "stage_tests": tested,
        "stage_kept": {s: int(((stages_df["stage"] == s) & stages_df["kept"]).sum()) for s in STAGES[:2]},
        "threshold_p": thr,
        "null_min_p_quantiles": {q: float(np.quantile(null, q)) for q in (0.05, 0.10, 0.50)},
        "real_min_positive_p": real_min,
        "stage3_passing_bar": int(len(final_df)),
        "final_pass": int(final_df["final_pass"].sum()) if len(final_df) else 0,
        "w1_gap": w1,
        "aliases": {p: o["aliases"] for p, o in opts.items()},
        "rotation_infeasible": rot_report["rotation_infeasible"],
        "rules": {"rotations": rotations, "alpha": alpha, "keep_max": keep_max, "seed": seed, "n_min": n_min,
                  "min_shift_days": st.SHIFT_DAYS[0],
                  "min_days": ss.CLUSTER_MIN_DAYS, "test": "day-clustered Student t on excess net R vs 0, positive "
                  "mean; whole-tree rotation null, threshold = alpha quantile of the null's best stage-3 p"},
    }
    print(f"[tree] tests {tested}  null threshold {thr:.3g}  real min p {real_min:.3g}  "
          f"stage-3 under bar {summary['stage3_passing_bar']}  final {summary['final_pass']}", flush=True)
    return {"summary": summary, "stages": stages_df, "final": final_df, "payout": pd.DataFrame(pays)}
