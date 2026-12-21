"""stack_search: the full-grid strategy search over the timeframe stack (context -> setup -> trigger).

Design: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md (owner approved the
four decisions and the FM role list 2026-11-24, and chose the FULL GRID 2026-11-25). Roles and stacks come
from ``configs/research/fm_strategy_roles.yaml`` (`fm_roles.require_approved`). Train windows only: the
option-B train freeze of the stack contract; the reserved holdout is never read.

Phase ``frames`` (one study run per train window, `window_frames`):
  * every stack timeframe's features (`input_selection.tf_feature_frame`, the same pipeline and
    scale-free forms as step 3), kept for the FMs that carry a context / setup / trigger role, with
    ``avail`` = bar open + the timeframe's length (a bar is used only once it is closed; for a bar that
    closes early, e.g. before a weekend, this is later than the true close, never earlier);
  * trigger timeframes (M15, H1): every in-window bar entered long and short at its close, fixed_atr
    geometry, the stack contract's arm (`stack_walk.STACK_ARM`: resting stop, TP2 only), horizon
    ``HORIZON`` (one day of wall clock), walked with the production kernel and the active config's
    measured cost model with overnight swap (`state_entry.walk.walk_all`) -> track B outcomes; and the
    CRT EVENT POOL of that timeframe at the same horizon and arm, structural geometry -> track A: every
    entry kind of `state_entry.extract.extract_units` (sweep, shadow pending, displacement, expansion,
    retest, opened trade, rejected at confirmation), NOT only trades the engine opened. `build_universe`
    keeps one row per (time, direction), the first in walk order, so an opened trade keeps its
    EXECUTION_LEGACY price and its EXECUTION_AT_APPROVAL row is dropped. "CRT entry" below means a row
    of this pool.

Phase ``search`` (once, on the pooled frames runs, `search`):
  * states: per (timeframe, FM), cut on the pooled train values: at most 3 distinct values -> each value
    is a state; otherwise train terciles T1 < T2 < T3. A context option is one state. A setup or trigger
    FM is ACTIVE when its value is not neutral (not 0 / False / "none" / "neutral") for a value-state FM,
    or in T3 for a tercile FM (T1 for ``candles_since_*``, where small = recent);
  * point in time: a trigger bar decides at its close; context and setup read the latest bar of their
    timeframe whose ``avail`` is at or before that moment, inside the same window;
  * candidate = (context FM, timeframe, state) x (setup FM, timeframe) x trigger x direction, per stack
    of the role file; track A's trigger is the CRT entry (its own direction must match), track B's is a
    trigger FM active on the trigger bar;
  * test (corrected grid, owner 2026-11-25, design §8.5; it replaces the F-139 test vs 0): the outcome is
    EXCESS net R over a baseline of the same window, timeframe and direction (track B: the every-bar
    mean; track A: the mean of the whole CRT event pool), so cost and window-level drift cancel; standard errors
    are clustered by (window, UTC day), so entries that share a day count as one cluster; n >= N_MIN and
    at least CLUSTER_MIN_DAYS days, p from Student's t with (days - 1) degrees of freedom (audit 2026-11-25
    M5: a normal p on 2-3 day clusters gave p = 0 on 8 candidates); one BH family (q = BH_Q) PER TRACK
    (design §2.3);
  * FM forms that give the same state codes on the trigger bars (FM-021 / FM-311 ...) are tested once;
  * a candidate PASSES only if it survives BH with a positive excess mean, meets the window rule (at least
    WINDOW_MIN_ENTRIES entries in at least WINDOW_MIN_COUNT windows, excess > 0 in at least
    WINDOW_POSITIVE_SHARE of them) and, taken one trade at a time (no new entry before the previous exit),
    keeps a positive excess with plain p at or under the family's BH critical value (survivors x q /
    tests). All fixed before the run;
  * payout (design §2.4): every passing candidate plus the top ``PAYOUT_TOP`` positive-excess candidates
    per track by p, one trade at a time, P/L = net R x the account's stop budget, `core.firm_rules.payout_goal`.
Descriptive, train only, no holdout, no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import math
from datetime import timedelta

import numpy as np
import pandas as pd

HORIZON = {"M15": 96, "H1": 24}         # one day of wall clock, the sealed M15 96 in each trigger timeframe
TRIGGER_TFS = tuple(HORIZON)
CRT_GEOMETRY = "structural"
PAYOUT_TOP = 50
CONFIRM_MAX = 1000                     # positive survivors meeting the window rule checked one at a time (by p)
WINDOW_MIN_ENTRIES = 5                 # a window counts as traded with at least this many entries
WINDOW_MIN_COUNT = 3                   # traded in at least this many windows
WINDOW_POSITIVE_SHARE = 2 / 3          # excess > 0 in at least this share of the traded windows
CLUSTER_MIN_DAYS = 20                  # a clustered test needs at least this many day clusters (audit M5)
NEUTRAL_TEXT = {"none", "neutral", "", "nan"}
MAX_LEVELS = 3


class StackSearchError(ValueError):
    pass


def _ts(values) -> pd.Series:
    s = pd.to_datetime(pd.Series(values), utc=True)
    return s.dt.tz_convert(None)


def _minutes(tf: str) -> int:
    from data_ingestion.dataset_integrity import _TF_MINUTES
    return int(_TF_MINUTES[tf])


def role_fms(roles: dict) -> list[str]:
    from research.study.fm_roles import by_role
    return sorted(set(by_role(roles, "context")) | set(by_role(roles, "setup")) | set(by_role(roles, "trigger")),
                  key=lambda x: int(x[3:]))


# ── phase: frames ─────────────────────────────────────────────────────────────────────────────────────────
def walk_rows_frame(rows: list, bars) -> pd.DataFrame:
    """Walk rows -> (entry_ts, direction, y_net, y_gross, cost_r, exit_ts[, entry_kind])."""
    if not rows:
        return pd.DataFrame(columns=["entry_ts", "direction", "y_net", "y_gross", "cost_r", "exit_ts", "entry_kind"])
    last = len(bars) - 1
    from research.state_entry.extract import ts_key
    late = [r for r in rows if r.get("entry_ts") and ts_key(r["entry_ts"]) != ts_key(bars[r["entry_row"]].timestamp)]
    if late:
        # the entry kind is decided by its own event; that event must be on the entry bar (no later knowledge)
        r = late[0]
        raise StackSearchError(f"{len(late)} walk rows have an event time != entry bar time (entry_kind not known "
                               f"at entry): first {r.get('entry_kind')} event {r['entry_ts']} vs bar "
                               f"{bars[r['entry_row']].timestamp}")
    return pd.DataFrame({
        "entry_ts": _ts([bars[r["entry_row"]].timestamp for r in rows]),
        "direction": [r["direction"] for r in rows],
        "y_net": [float(r["y_net"]) for r in rows], "y_gross": [float(r["y_gross"]) for r in rows],
        "cost_r": [float(r["cost_r"]) for r in rows],
        "exit_ts": _ts([bars[min(r["entry_row"] + int(r["duration"]), last)].timestamp for r in rows]),
        "entry_kind": [r["entry_kind"] for r in rows]})


def every_bar_outcomes(bars, start, end, g, cost_model, horizon: int, calendar) -> tuple[pd.DataFrame, dict]:
    """Track B entries of one trigger timeframe: every in-window bar, long and short, at its close, walked on
    the stack contract's arm with overnight swap (`stack_walk.STACK_ARM`, `walk.swap_nights`)."""
    from research.state_entry.extract import EntryUnit
    from research.state_entry.walk import ATR_PERIOD, GEOM_FIXED_ATR, walk_all
    from research.study.stack_pooled import _utc
    from research.study.stack_walk import STACK_ARM

    idx = [i for i, b in enumerate(bars) if i >= ATR_PERIOD and start <= _utc(b.timestamp).date() <= end]
    units = [EntryUnit(entry_kind="EVERY_BAR", direction=d, entry_row=i, entry_price=bars[i].close,
                       setup_sweep_row=i, sweep_row=i, displacement_row=None, engine_atr=None,
                       event_ts=str(bars[i].timestamp)) for i in idx for d in ("long", "short")]
    rows, drops = walk_all(units, bars, g, cost_model, horizons=(horizon,), arms=(STACK_ARM,),
                           geometries=(GEOM_FIXED_ATR,), calendar=calendar)
    return walk_rows_frame(rows, bars), {"bars": len(idx), "rows": len(rows), "drops": drops}


def window_frames(loaded: dict, candles_by_tf: dict, calendar, roles: dict, *, start, end,
                  spread_frame: pd.DataFrame | None, point: float) -> tuple[dict, dict]:
    """One train window -> ({name: DataFrame}, report). ``loaded`` = `stack_pooled.load_window_rows`
    output {tf: (in-window rows, walked bars)}; ``candles_by_tf`` = each timeframe's window bars with volume."""
    from features.market_calendar import calendar_for_instrument
    from features.registry import load_ontology
    from research.study.input_selection import candidate_inputs, tf_feature_frame
    from research.study.stack_walk import STACK_ARM, cost_model, geometry
    from research.study.timeframe_stack import STACK

    ont = load_ontology()
    cands, _ = candidate_inputs(ont)
    want = role_fms(roles)
    g, cost, swap_cal = geometry(), cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
    out, report = {}, {"timeframes": {}}
    for tf in STACK:
        rows, bars = loaded[tf]
        frame, measured, status = tf_feature_frame(tf, candles_by_tf[tf], bars, calendar, spread_frame=spread_frame,
                                                   point=point, ontology=ont, candidates=cands)
        st = report["timeframes"][tf] = {"status": status}
        if frame is not None:
            keep = {fm: col for fm, col in measured.items() if fm in want}
            ts = _ts(frame["timestamp"])
            f = pd.DataFrame({"ts": ts, "avail": ts + timedelta(minutes=_minutes(tf)),
                              **{fm: frame[col].to_numpy() for fm, col in keep.items()}})
            out[f"frame_{tf}"] = f
            st.update(rows=len(f), role_fms_measured=len(keep), role_fms_unmeasured=sorted(set(want) - set(keep)))
        if tf in TRIGGER_TFS:
            h = HORIZON[tf]
            eb, rep = every_bar_outcomes(bars, start, end, g, cost, h, swap_cal)
            out[f"every_bar_{tf}"] = eb
            crt = [r for r in rows if r["arm"] == STACK_ARM and r["horizon"] == h and r["geometry"] == CRT_GEOMETRY]
            out[f"crt_{tf}"] = walk_rows_frame(crt, bars)
            st.update(every_bar=rep, crt_rows=len(crt), horizon=h)
    return out, report


# ── phase: search ─────────────────────────────────────────────────────────────────────────────────────────
def _neutral(v) -> bool:
    if isinstance(v, (bool, np.bool_)):
        return not bool(v)
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v) == 0.0
    return str(v).strip().lower() in NEUTRAL_TEXT


class StateCode:
    """How one (timeframe, FM) is cut into states on the pooled train values."""

    def __init__(self, values: pd.Series, name: str):
        vals = values.dropna()
        self.name = name
        if vals.empty:
            self.kind, self.labels = "empty", []
            return
        if not pd.api.types.is_numeric_dtype(vals) or vals.nunique() <= MAX_LEVELS:
            self.kind = "levels"
            self.levels = sorted(vals.unique().tolist(), key=lambda x: str(x))
            self.labels = [f"={v}" for v in self.levels]
            self.active = [i for i, v in enumerate(self.levels) if not _neutral(v)]
        else:
            self.kind = "terciles"
            self.cuts = tuple(float(x) for x in np.quantile(vals.to_numpy(float), [1 / 3, 2 / 3]))
            self.labels = ["T1", "T2", "T3"]
            self.active = [0] if name.startswith("candles_since") else [2]

    def codes(self, values: pd.Series) -> np.ndarray:
        """int8 state index per value, -1 = missing."""
        out = np.full(len(values), -1, dtype=np.int8)
        if self.kind == "empty":
            return out
        v = values.reset_index(drop=True)
        ok = v.notna().to_numpy()
        if self.kind == "levels":
            pos = {lv: i for i, lv in enumerate(self.levels)}
            out[ok] = [pos.get(x, -1) for x in v[ok]]
        else:
            x = v[ok].to_numpy(float)
            out[ok] = np.where(x <= self.cuts[0], 0, np.where(x <= self.cuts[1], 1, 2))
        return out


def _layer_codes(windows: list, tf: str, fm: str, code: StateCode, decide_by_window: list) -> np.ndarray:
    parts = []
    for w, decide in zip(windows, decide_by_window):
        f = w.get(f"frame_{tf}")
        if f is None or fm not in f:
            parts.append(np.full(len(decide), -1, dtype=np.int8))
            continue
        c = code.codes(f[fm])
        pos = np.searchsorted(f["avail"].to_numpy("datetime64[ns]"), decide, side="right") - 1
        got = np.where(pos >= 0, c[np.clip(pos, 0, None)], -1).astype(np.int8)
        parts.append(got)
    return np.concatenate(parts) if parts else np.zeros(0, dtype=np.int8)


def _test(n, s1, s2, n_min):
    """Plain one-sample test (non-overlapping trades): mean, p (two-sided normal); NaN p where n < n_min
    or the variance is 0. Used for the one-trade-at-a-time confirmation."""
    from scipy.special import erfc
    n = np.asarray(n, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = s1 / n
        var = (s2 - n * mean * mean) / (n - 1)
        se = np.sqrt(var / n)
        z = mean / se
    ok = (n >= n_min) & np.isfinite(z) & (se > 0)
    p = np.where(ok, erfc(np.abs(np.where(ok, z, 0.0)) / math.sqrt(2.0)), np.nan)
    return np.where(n > 0, mean, np.nan), p


def _cluster_test(Nd, Sd, n_min: int, min_days: int = CLUSTER_MIN_DAYS):
    """Day-clustered test of mean excess R vs 0 over the last axis (days). Nd = entries per day, Sd = excess
    R summed per day. var(mean) = G/(G-1) x sum_d (S_d - n_d x mean)^2 / n^2 (cluster-robust), so entries
    that share a day (and a walk) count as one cluster. Two-sided p from Student's t with G - 1 degrees of
    freedom (the cluster count, not the entry count, is the sample size); NaN p (not tested) unless
    n >= n_min and G >= min_days. Returns (n, mean, p, G)."""
    from scipy.stats import t as student_t
    n = Nd.sum(-1).astype(np.float64)
    S = Sd.sum(-1).astype(np.float64)
    G = (Nd > 0).sum(-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = S / n
        ss = (Sd.astype(np.float64) ** 2).sum(-1) - 2.0 * mean * (Sd.astype(np.float64) * Nd).sum(-1) \
            + mean * mean * (Nd.astype(np.float64) ** 2).sum(-1)
        var = ss / (n * n) * G / (G - 1)
        z = mean / np.sqrt(var)
    ok = (n >= n_min) & (G >= max(2, int(min_days))) & np.isfinite(z) & (var > 0)
    df = np.where(ok, G - 1, 1).astype(np.float64)
    p = np.where(ok, 2.0 * student_t.sf(np.abs(np.where(ok, z, 0.0)), df), np.nan)
    return n.astype(np.int32), np.where(n > 0, mean, np.nan), p, G.astype(np.int32)   # mean float64


def _window_rule(Nw, Sw):
    """WINDOW_MIN_ENTRIES / WINDOW_MIN_COUNT / WINDOW_POSITIVE_SHARE over the last axis (windows)."""
    active = Nw >= WINDOW_MIN_ENTRIES
    cnt = active.sum(-1)
    pos = (active & (Sw > 0)).sum(-1)
    return (cnt >= WINDOW_MIN_COUNT) & (pos >= np.ceil(WINDOW_POSITIVE_SHARE * cnt - 1e-9)), cnt.astype(np.int8)


def _groups(window: np.ndarray, ts: pd.Series):
    """Starts of contiguous (window, UTC day) groups and of windows over those groups (rows sorted)."""
    day = pd.to_datetime(pd.Series(ts)).dt.normalize().to_numpy("datetime64[D]").astype("int64")
    key = np.asarray(window).astype("int64") * 100000 + day
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]) if len(key) else np.zeros(0, int)
    gw = np.asarray(window)[starts]
    wstarts = np.flatnonzero(np.r_[True, gw[1:] != gw[:-1]]) if len(gw) else np.zeros(0, int)
    return starts, wstarts


def build_universe(windows: list, roles: dict) -> dict:
    """State codes and, per trigger timeframe, the pooled trigger bars with both directions' outcomes and
    their EXCESS over the baseline: track B = the same-direction every-bar mean of the same window and
    timeframe; track A = the same-direction mean of the whole CRT event pool of the same window and timeframe."""
    from research.study.fm_roles import by_role
    from research.study.timeframe_stack import STACK

    names = {fm: (roles["fms"][fm].get("name") or fm) for fm in roles["fms"]}
    codes = {}
    for tf in STACK:
        fr = [w[f"frame_{tf}"] for w in windows if f"frame_{tf}" in w]
        if not fr:
            continue
        pooled = pd.concat(fr, ignore_index=True)
        for fm in role_fms(roles):
            if fm in pooled:
                codes[(tf, fm)] = StateCode(pooled[fm], names[fm])
    uni = {"codes": codes, "trig": {}, "roles": {r: by_role(roles, r) for r in ("context", "setup", "trigger")}}
    for T in TRIGGER_TFS:
        bars, crt = [], []
        for k, w in enumerate(windows):
            eb = w[f"every_bar_{T}"]
            piv = eb.pivot_table(index="entry_ts", columns="direction", values=["y_net", "exit_ts", "cost_r"],
                                 aggfunc="first")
            b = pd.DataFrame({"entry_ts": piv.index})
            for d in ("long", "short"):
                b[f"y_{d}"] = piv[("y_net", d)].to_numpy() if ("y_net", d) in piv else np.nan
                b[f"cost_{d}"] = piv[("cost_r", d)].to_numpy() if ("cost_r", d) in piv else np.nan
                b[f"exit_{d}"] = piv[("exit_ts", d)].to_numpy() if ("exit_ts", d) in piv else pd.NaT
            b["window"] = k
            b = b.sort_values("entry_ts").reset_index(drop=True)
            b["valid"] = np.isfinite(b["y_long"].to_numpy(float)) & np.isfinite(b["y_short"].to_numpy(float))
            for d in ("long", "short"):
                base = float(b.loc[b["valid"], f"y_{d}"].mean()) if b["valid"].any() else np.nan
                b[f"x_{d}"] = b[f"y_{d}"] - base
                b[f"base_{d}"] = base
            bars.append(b)
            c = w[f"crt_{T}"].drop_duplicates(["entry_ts", "direction"]).copy()
            c["window"] = k
            c["x"] = c["y_net"] - c.groupby("direction")["y_net"].transform("mean") if len(c) else c["y_net"]
            crt.append(c)
        B = pd.concat(bars, ignore_index=True)
        decide = [(B.loc[B.window == k, "entry_ts"] + timedelta(minutes=_minutes(T))).to_numpy("datetime64[ns]")
                  for k in range(len(windows))]
        C = pd.concat(crt, ignore_index=True)
        key = {(int(k), t): i for i, (k, t) in enumerate(zip(B["window"], B["entry_ts"]))}
        C["bar"] = [key.get((int(k), t), -1) for k, t in zip(C["window"], C["entry_ts"])]
        n_all = len(C)
        C = C[C["bar"] >= 0].sort_values(["window", "entry_ts"]).reset_index(drop=True)
        uni["trig"][T] = {"bars": B, "crt": C, "decide": decide, "crt_unmatched": int(n_all - len(C)),
                          "invalid_bars": int((~B["valid"]).sum()),
                          "baseline": {k: {d: round(float(b[f"base_{d}"].iloc[0]), 4) for d in ("long", "short")}
                                       for k, b in enumerate(bars) if len(b)}}
    return uni


def _layer(uni: dict, windows: list, T: str, tf: str, fm: str) -> np.ndarray | None:
    cache = uni.setdefault("_cache", {})
    k = (T, tf, fm)
    if k not in cache:
        code = uni["codes"].get((tf, fm))
        cache[k] = None if code is None or code.kind == "empty" else \
            _layer_codes(windows, tf, fm, code, uni["trig"][T]["decide"])
    return cache[k]


def stack_options(uni: dict, windows: list, stack: dict) -> dict:
    """Masks over the stack's trigger bars: context options, setup options, trigger options (track B).
    An FM whose state codes on these bars equal an earlier FM's (same layer and timeframe) is the same
    test in another form (e.g. FM-021 / FM-311): it is counted once, under the lower id, and listed in
    ``aliases``."""
    T = stack["trigger"]
    ctx, setup, trig, aliases = [], [], [], []

    def unique(tf, fms):
        seen = {}
        for fm in fms:
            c = _layer(uni, windows, T, tf, fm)
            if c is None:
                continue
            h = c.tobytes()
            if h in seen:
                aliases.append({"tf": tf, "fm": fm, "same_as": seen[h]})
                continue
            seen[h] = fm
            yield fm, c

    for tf in stack["context"]:
        for fm, c in unique(tf, uni["roles"]["context"]):
            for s, lab in enumerate(uni["codes"][(tf, fm)].labels):
                ctx.append(((fm, tf, lab), c == s))
    for tf in stack["setup"]:
        for fm, c in unique(tf, uni["roles"]["setup"]):
            setup.append(((fm, tf), np.isin(c, uni["codes"][(tf, fm)].active)))
    for fm, c in unique(T, uni["roles"]["trigger"]):
        trig.append(((fm, T), np.isin(c, uni["codes"][(T, fm)].active)))
    return {"context": ctx, "setup": setup, "trigger": trig, "aliases": aliases}


def grid(uni: dict, windows: list, stack: dict, n_min: int, opts: dict | None = None) -> dict:
    """Every candidate of one stack, both tracks: {track: {direction: dict of arrays}} + option keys.
    Arrays are shaped (context, setup, trigger) (track A: trigger axis of length 1)."""
    T = stack["trigger"]
    opts = opts or stack_options(uni, windows, stack)
    B, C = uni["trig"][T]["bars"], uni["trig"][T]["crt"]
    valid = B["valid"].to_numpy()
    Cm = np.array([m for _, m in opts["context"]], dtype=np.float32).reshape(len(opts["context"]), len(B)) * valid
    Um = np.array([m for _, m in opts["setup"]], dtype=np.float32).reshape(len(opts["setup"]), len(B))
    Tm = np.array([m for _, m in opts["trigger"]], dtype=np.float32).reshape(len(opts["trigger"]), len(B))
    starts, wstarts = _groups(B["window"].to_numpy(), B["entry_ts"])
    X = {d: np.where(valid, B[f"x_{d}"].to_numpy(float), 0.0) for d in ("long", "short")}   # float64 R
    shape = (len(Cm), len(Um), len(Tm))
    res = {"options": {k: [o for o, _ in v] for k, v in opts.items() if k != "aliases"},
           "aliases": opts["aliases"], "B": {}, "A": {}}
    out = {d: {"n": np.zeros(shape, np.int32), "mean": np.zeros(shape), "p": np.zeros(shape),
               "G": np.zeros(shape, np.int32), "wpass": np.zeros(shape, bool), "wcount": np.zeros(shape, np.int8)}
           for d in ("long", "short")}
    kc = max(1, min(max(1, len(Tm)), int(1.25e7 // max(1, len(Um) * len(B)))))   # float64 products: half the chunk
    for i in range(len(Cm)):
        base = Um * Cm[i]
        for k0 in range(0, len(Tm), kc):
            Xm = base[:, None, :] * Tm[None, k0:k0 + kc, :]
            Nd = np.add.reduceat(Xm, starts, axis=2)
            Nw = np.add.reduceat(Nd, wstarts, axis=2)
            for d in ("long", "short"):
                Sd = np.add.reduceat(Xm * X[d], starts, axis=2)
                n, mean, p, G = _cluster_test(Nd, Sd, n_min)
                wp, wc = _window_rule(Nw, np.add.reduceat(Sd, wstarts, axis=2))
                o = out[d]
                for key, val in (("n", n), ("mean", mean), ("p", p), ("G", G), ("wpass", wp), ("wcount", wc)):
                    o[key][i, :, k0:k0 + kc] = val
    res["B"] = out
    for d in ("long", "short"):
        cd = C[C["direction"] == d]
        bi = cd["bar"].to_numpy(int)
        xa = cd["x"].to_numpy(float)
        ok_x = np.isfinite(xa)                                    # a missing outcome is masked, not 0R
        Xa = Cm[:, None, bi] * Um[None, :, bi] * ok_x.astype(np.float32)   # (context, setup, rows)
        if Xa.shape[-1] == 0:
            Nd = Sd = Nw = Sw = np.zeros(Xa.shape[:2] + (1,), np.float32)
        else:
            st, wst = _groups(cd["window"].to_numpy(), cd["entry_ts"])
            Nd = np.add.reduceat(Xa, st, axis=2)
            Sd = np.add.reduceat(Xa * np.where(ok_x, xa, 0.0), st, axis=2)   # float64 R
            Nw, Sw = np.add.reduceat(Nd, wst, axis=2), np.add.reduceat(Sd, wst, axis=2)
        n, mean, p, G = _cluster_test(Nd, Sd, n_min)
        wp, wc = _window_rule(Nw, Sw)
        res["A"][d] = {k: v[..., None] for k, v in (("n", n), ("mean", mean), ("p", p), ("G", G),
                                                     ("wpass", wp), ("wcount", wc))}
    return res


def candidate_entries(uni: dict, windows: list, stack: dict, track: str, ci: int, ui: int, ti: int,
                      direction: str, opts: dict | None = None) -> pd.DataFrame:
    """The entries of one candidate, time-ordered: (entry_ts, exit_ts, y_net, x = excess over baseline, window,
    cost_r = the trade's round-trip cost in R, used only for the payout dollars)."""
    T = stack["trigger"]
    opts = opts or stack_options(uni, windows, stack)
    B = uni["trig"][T]["bars"]
    mask = opts["context"][ci][1] & opts["setup"][ui][1] & B["valid"].to_numpy()
    if track == "B":
        m = mask & opts["trigger"][ti][1]
        e = pd.DataFrame({"entry_ts": B["entry_ts"][m], "exit_ts": B[f"exit_{direction}"][m],
                          "y_net": B[f"y_{direction}"][m], "x": B[f"x_{direction}"][m], "window": B["window"][m],
                          "cost_r": B[f"cost_{direction}"][m]})
    else:
        C = uni["trig"][T]["crt"]
        cd = C[(C["direction"] == direction) & mask[C["bar"].to_numpy(int)] & np.isfinite(C["x"].to_numpy(float))]
        e = cd[["entry_ts", "exit_ts", "y_net", "x", "window", "cost_r"]]
    return e.sort_values("entry_ts").reset_index(drop=True)


def payout_trades(seq: pd.DataFrame, stop_budget_usd: float) -> list:
    """(entry_ts, exit_ts, usd) for core.firm_rules, with the cost INSIDE the stop budget as production sizes
    (research.hand_execution.size_for_account: lots on stop distance + stop cost). One R of risk plus the
    trade's round-trip cost is the budget, so usd = y_net x budget / (1 + cost_r) and a stop loses the budget.
    Exact for a stop exit without swap; other exits carry their own cost_r (no stop slippage on a target,
    swap on a held trade), which is the documented approximation of the stored frames (no risk distance)."""
    cost = seq["cost_r"].to_numpy(float)
    if len(cost) and not (np.isfinite(cost).all() and (cost >= 0).all()):
        raise ValueError("payout_trades: every trade needs a finite, non-negative cost_r")
    usd = seq["y_net"].to_numpy(float) * float(stop_budget_usd) / (1.0 + cost)
    return list(zip(seq["entry_ts"], seq["exit_ts"], usd))


def one_at_a_time(entries: pd.DataFrame) -> pd.DataFrame:
    """No new entry before the previous trade's exit.

    Rows are walked in entry-time order (stable sort, so already-sorted input and its ties keep
    their order); an unsorted frame would otherwise drop earlier trades. A missing entry or exit
    time raises instead of silently blocking every later trade.
    """
    missing = entries["entry_ts"].isna() | entries["exit_ts"].isna()
    if missing.any():
        raise ValueError(f"one_at_a_time: {int(missing.sum())} row(s) with a missing entry_ts/exit_ts")
    entries = entries.sort_values("entry_ts", kind="stable").reset_index(drop=True)
    keep, free = [], None
    for i, (o, c) in enumerate(zip(entries["entry_ts"], entries["exit_ts"])):
        if free is None or o >= free:
            keep.append(i)
            free = c
    return entries.iloc[keep].reset_index(drop=True)


def _payout_row(goal: dict) -> dict:
    return {k: goal[k] for k in ("paths", "phase_1_pass_paths", "funded_paths", "min_payout_pass", "min_payout_paths",
                                 "min_payout_path_share", "breach_paths", "breach_path_share",
                                 "max_single_payout_usd", "max_total_paid_usd", "days_to_first_payout_min")}


def search(windows: list, roles: dict, *, firm, pay, own_daily_cap_usd: float, stop_budget_usd: float,
           n_min: int, q: float, payout_top: int = PAYOUT_TOP) -> dict:
    """The corrected full grid (design §8.5). Returns {summary, top, confirm, payout} (DataFrames but the
    summary). A candidate PASSES when, all fixed before the run: (1) it survives BH on the day-clustered
    excess test; (2) its excess mean is > 0; (3) it meets the window rule; (4) taken one trade at a time,
    its excess mean is > 0 and its plain p is at or under the family's BH critical value at the last
    surviving rank (survivors x q / tests)."""
    from core.firm_rules import payout_goal
    from research.evidence.context_attribution import benjamini_hochberg_array
    from research.study.fm_roles import search_size

    uni = build_universe(windows, roles)
    planned = {(r["pair"], r["track"]): r["candidates"] for r in search_size(roles)["rows"]}
    flat = {"A": [], "B": []}
    per_stack, opts_by_pair, aliases = [], {}, {}
    for s in roles["stacks"]:
        opts = opts_by_pair[s["pair"]] = stack_options(uni, windows, s)
        g = grid(uni, windows, s, n_min, opts)
        print(f"[search] grid {s['pair']}: {len(opts['context'])} context x {len(opts['setup'])} setup x "
              f"{len(opts['trigger'])} trigger options, {len(g['aliases'])} duplicate forms dropped", flush=True)
        aliases[s["pair"]] = g["aliases"]
        for track in ("A", "B"):
            eff = 0
            for d in ("long", "short"):
                a = g[track][d]
                eff += a["n"].size
                ci, ui, ti = np.unravel_index(np.arange(a["n"].size), a["n"].shape)
                flat[track].append(pd.DataFrame({
                    "pair": s["pair"], "direction": d, "ci": ci.astype(np.int32), "ui": ui.astype(np.int32),
                    "ti": ti.astype(np.int32), "n": a["n"].ravel(), "days": a["G"].ravel(),
                    "mean_excess_r": a["mean"].ravel(), "p": a["p"].ravel(),
                    "window_rule": a["wpass"].ravel(), "windows_traded": a["wcount"].ravel()}))
            per_stack.append({"pair": s["pair"], "track": track, "planned": planned[(s["pair"], track)],
                              "effective": eff, "context_options": len(opts["context"]),
                              "setup_options": len(opts["setup"]),
                              "trigger_options": 1 if track == "A" else len(opts["trigger"]),
                              "aliases_dropped": len(g["aliases"])})
    stacks = {s["pair"]: s for s in roles["stacks"]}
    data_end = max(w[f"every_bar_{T}"]["exit_ts"].max() for w in windows for T in TRIGGER_TFS)

    def label(r, track):
        o = opts_by_pair[r.pair]
        c, u = o["context"][int(r.ci)][0], o["setup"][int(r.ui)][0]
        trig = "CRT" if track == "A" else "@".join(o["trigger"][int(r.ti)][0])
        return {"context": f"{c[0]}@{c[1]}{c[2]}", "setup": f"{u[0]}@{u[1]}", "trigger": trig}

    def seq_of(r, track):
        return one_at_a_time(candidate_entries(uni, windows, stacks[r.pair], track, int(r.ci), int(r.ui),
                                               int(r.ti), r.direction, opts_by_pair[r.pair]))

    summary, tops, confirms, pays = {"stacks": per_stack, "tracks": {}, "aliases": aliases}, [], [], []
    for track in ("A", "B"):
        t = pd.concat(flat[track], ignore_index=True)
        t["survives"] = benjamini_hochberg_array(t["p"].to_numpy(), q)
        tested = t["p"].notna()
        k_surv, m_tested = int(t["survives"].sum()), int(t["p"].notna().sum())
        cut = k_surv * q / m_tested if k_surv else None      # BH critical value at the last surviving rank
        pv = t.loc[tested, "p"].to_numpy()
        stage = t[t["survives"] & (t["mean_excess_r"] > 0) & t["window_rule"]]
        rows = []
        for r in stage.nsmallest(CONFIRM_MAX, "p").itertuples():
            seq = seq_of(r, track)
            x = seq["x"].to_numpy(float)
            m, p = _test(np.array([len(x)]), np.array([x.sum()]), np.array([(x * x).sum()]), n_min)
            ok = bool(len(x) and m[0] > 0 and np.isfinite(p[0]) and cut is not None and p[0] <= cut)
            rows.append({"track": track, "pair": r.pair, "direction": r.direction, **label(r, track),
                         "ci": r.ci, "ui": r.ui, "ti": r.ti, "n": int(r.n), "days": int(r.days),
                         "mean_excess_r": float(r.mean_excess_r), "p": float(r.p),
                         "windows_traded": int(r.windows_traded), "seq_trades": len(x),
                         "seq_mean_excess_r": float(m[0]) if len(x) else None,
                         "seq_mean_net_r": float(seq["y_net"].mean()) if len(x) else None,
                         "seq_p": None if not len(x) or not np.isfinite(p[0]) else float(p[0]),
                         "seq_windows": int(seq["window"].nunique()) if len(x) else 0, "passes": ok})
        conf = pd.DataFrame(rows, columns=["track", "pair", "direction", "context", "setup", "trigger", "ci", "ui",
                                           "ti", "n", "days", "mean_excess_r", "p", "windows_traded", "seq_trades",
                                           "seq_mean_excess_r", "seq_mean_net_r", "seq_p", "seq_windows", "passes"])
        confirms.append(conf)
        summary["tracks"][track] = {
            "candidates": int(len(t)), "tested": int(tested.sum()), "not_tested": int((~tested).sum()),
            "bh_survivors": int(t["survives"].sum()),
            "bh_survivors_positive": int((t["survives"] & (t["mean_excess_r"] > 0)).sum()),
            "bh_survivors_negative": int((t["survives"] & (t["mean_excess_r"] < 0)).sum()),
            "bh_cutoff_p": cut, "bh_first_rank_threshold": q / int(tested.sum()) if tested.any() else None,
            "min_p": float(pv.min()) if len(pv) else None,
            "p_le_0_05": int((pv <= 0.05).sum()), "expected_p_le_0_05_if_null": round(0.05 * len(pv), 1),
            "positive_survivors_meeting_window_rule": int(len(stage)),
            "confirmed_one_at_a_time": int(conf["passes"].sum()), "confirm_checked": int(len(conf)),
            "confirm_cap": CONFIRM_MAX}
        tt = t[tested].assign(track=track)
        topp = tt[tt["mean_excess_r"] > 0].nsmallest(200, "p")
        top = pd.concat([tt.nsmallest(200, "p"), topp]).drop_duplicates(["pair", "direction", "ci", "ui", "ti"])
        top = pd.concat([top.reset_index(drop=True),
                         pd.DataFrame([label(r, track) for r in top.itertuples()])], axis=1)
        tops.append(top)
        pick = pd.concat([conf[conf["passes"]].assign(passes=True),
                          topp.head(payout_top).assign(passes=False)]).drop_duplicates(
            ["pair", "direction", "ci", "ui", "ti"])
        print(f"[search] track {track}: {summary['tracks'][track]['bh_survivors']} survivors "
              f"({summary['tracks'][track]['bh_survivors_positive']} positive), {len(stage)} meet the window rule, "
              f"{summary['tracks'][track]['confirmed_one_at_a_time']} confirmed; payout for {len(pick)}", flush=True)
        for r in pick.itertuples():
            seq = seq_of(r, track)
            trades = payout_trades(seq, stop_budget_usd)
            row = {"track": track, "pair": r.pair, "direction": r.direction, **label(r, track),
                   "passes": bool(r.passes), "p": float(r.p), "mean_excess_r": float(r.mean_excess_r),
                   "seq_trades": len(seq), "seq_mean_net_r": float(seq["y_net"].mean()) if len(seq) else None,
                   "seq_mean_excess_r": float(seq["x"].mean()) if len(seq) else None,
                   "seq_windows": int(seq["window"].nunique()) if len(seq) else 0}
            if trades:
                row.update(_payout_row(payout_goal(firm, pay, trades, own_daily_cap_usd=own_daily_cap_usd,
                                                   stop_budget_usd=stop_budget_usd, data_end=data_end)))
            pays.append(row)
    payout = pd.DataFrame(pays)

    def _share_stats(col):
        if col not in payout or not payout[col].notna().any():
            return None
        s = payout[col].dropna().astype(float)
        return {"median": round(float(s.median()), 4), "max": round(float(s.max()), 4), "min": round(float(s.min()), 4)}

    summary["payout"] = {
        "measured_candidates": len(payout),
        # M6 (audit 2026-11-25): "any one start date paid" is true for almost every trade list (157 of 218);
        # it is kept for continuity but is not a pass count. Judge by the per-candidate path shares.
        "any_path_paid_candidates": int(payout["min_payout_pass"].fillna(False).sum()) if "min_payout_pass" in payout else 0,
        "paid_path_share": _share_stats("min_payout_path_share"),
        "breach_path_share": _share_stats("breach_path_share"),
        "candidates_paid_share_above_breach_share": (
            int((payout["min_payout_path_share"].fillna(0) > payout["breach_path_share"].fillna(0)).sum())
            if "breach_path_share" in payout else 0),
        "max_single_payout_usd": float(payout["max_single_payout_usd"].max()) if "max_single_payout_usd" in payout else 0.0,
        "data_end": str(data_end),
        "basis": f"every passing candidate plus the top {payout_top} positive-excess candidates per track by p; "
                 "one trade at a time; P/L = net R x stop budget; one account path per trading day"}
    summary["trigger_bars"] = {T: int(len(uni["trig"][T]["bars"])) for T in TRIGGER_TFS}
    summary["invalid_bars"] = {T: uni["trig"][T]["invalid_bars"] for T in TRIGGER_TFS}
    summary["crt_entries"] = {T: int(len(uni["trig"][T]["crt"])) for T in TRIGGER_TFS}
    summary["crt_unmatched"] = {T: uni["trig"][T]["crt_unmatched"] for T in TRIGGER_TFS}
    summary["every_bar_baseline_net_r"] = {T: uni["trig"][T]["baseline"] for T in TRIGGER_TFS}
    summary["rules"] = {"test": "day-clustered one-sample test of mean excess net R vs 0",
                        "baseline": {"A": "same-direction mean of the whole CRT event pool, same window and timeframe",
                                     "B": "same-direction every-bar mean, same window and timeframe"},
                        "window_rule": {"min_entries": WINDOW_MIN_ENTRIES, "min_windows": WINDOW_MIN_COUNT,
                                        "positive_share": WINDOW_POSITIVE_SHARE},
                        "confirmation": "one trade at a time: excess mean > 0 and plain p <= survivors x q / tests"}
    summary["state_codes"] = {f"{tf}:{fm}": {"kind": c.kind, "labels": c.labels,
                                             "active": [c.labels[i] for i in getattr(c, "active", [])]}
                              for (tf, fm), c in uni["codes"].items()}
    return {"summary": summary, "top": pd.concat(tops, ignore_index=True),
            "confirm": pd.concat(confirms, ignore_index=True), "payout": payout}
