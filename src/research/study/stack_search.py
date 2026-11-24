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
    geometry, PRIMARY arm, horizon ``HORIZON`` (one day of wall clock), walked with the production
    kernel and the measured cost model (`state_entry.walk.walk_all`) -> track B outcomes; and the
    engine's CRT entries on that timeframe at the same horizon and arm, structural geometry -> track A.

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
  * test: one-sample, mean net R vs 0, two-sided normal p, n >= N_MIN; one BH family (q = BH_Q) PER
    TRACK (design §2.3). Entries of one candidate can overlap in time (neighbouring bars), so the test
    overstates independence; the top candidates are re-measured one trade at a time (below);
  * payout (design §2.4): the top ``PAYOUT_TOP`` candidates per track by p (positive mean only) and every
    survivor: entries taken one at a time (no new entry before the previous exit), P/L = net R x the
    account's stop budget, run through `core.firm_rules.payout_goal` on account D.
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
PAYOUT_SURVIVORS_MAX = 200             # survivors beyond this (by p) are counted, not payout-simulated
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
    return pd.DataFrame({
        "entry_ts": _ts([bars[r["entry_row"]].timestamp for r in rows]),
        "direction": [r["direction"] for r in rows],
        "y_net": [float(r["y_net"]) for r in rows], "y_gross": [float(r["y_gross"]) for r in rows],
        "cost_r": [float(r["cost_r"]) for r in rows],
        "exit_ts": _ts([bars[min(r["entry_row"] + int(r["duration"]), last)].timestamp for r in rows]),
        "entry_kind": [r["entry_kind"] for r in rows]})


def every_bar_outcomes(bars, start, end, g, cost_model, horizon: int) -> tuple[pd.DataFrame, dict]:
    """Track B entries of one trigger timeframe: every in-window bar, long and short, at its close."""
    from research.state_entry.extract import EntryUnit
    from research.state_entry.walk import ATR_PERIOD, GEOM_FIXED_ATR, PRIMARY_ARM, walk_all
    from research.study.stack_pooled import _utc

    idx = [i for i, b in enumerate(bars) if i >= ATR_PERIOD and start <= _utc(b.timestamp).date() <= end]
    units = [EntryUnit(entry_kind="EVERY_BAR", direction=d, entry_row=i, entry_price=bars[i].close,
                       setup_sweep_row=i, sweep_row=i, displacement_row=None, engine_atr=None,
                       event_ts=str(bars[i].timestamp)) for i in idx for d in ("long", "short")]
    rows, drops = walk_all(units, bars, g, cost_model, horizons=(horizon,), arms=(PRIMARY_ARM,),
                           geometries=(GEOM_FIXED_ATR,))
    return walk_rows_frame(rows, bars), {"bars": len(idx), "rows": len(rows), "drops": drops}


def window_frames(loaded: dict, candles_by_tf: dict, calendar, roles: dict, *, start, end,
                  spread_frame: pd.DataFrame | None, point: float) -> tuple[dict, dict]:
    """One train window -> ({name: DataFrame}, report). ``loaded`` = `stack_pooled.load_window_rows`
    output {tf: (in-window rows, walked bars)}; ``candles_by_tf`` = each timeframe's window bars with volume."""
    from execution.primitives.costs import xau_measured_cost_model
    from features.registry import load_ontology
    from research.state_entry.walk import PRIMARY_ARM
    from research.study.input_selection import candidate_inputs, tf_feature_frame
    from research.study.stack_walk import geometry
    from research.study.timeframe_stack import STACK

    ont = load_ontology()
    cands, _ = candidate_inputs(ont)
    want = role_fms(roles)
    g, cost = geometry(), xau_measured_cost_model()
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
            eb, rep = every_bar_outcomes(bars, start, end, g, cost, h)
            out[f"every_bar_{tf}"] = eb
            crt = [r for r in rows if r["arm"] == PRIMARY_ARM and r["horizon"] == h and r["geometry"] == CRT_GEOMETRY]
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
    """mean, p (two-sided normal) per cell; NaN where n < n_min or the variance is 0."""
    n = n.astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = s1 / n
        var = (s2 - n * mean * mean) / (n - 1)
        se = np.sqrt(var / n)
        z = mean / se
    p = np.full(n.shape, np.nan)
    ok = (n >= n_min) & np.isfinite(z) & (se > 0)
    p[ok] = np.array([math.erfc(abs(v) / math.sqrt(2.0)) for v in z[ok]]) if ok.any() else []
    mean = np.where(n > 0, mean, np.nan)
    return mean, p


def build_universe(windows: list, roles: dict) -> dict:
    """State codes and, per trigger timeframe, the pooled trigger bars with both directions' outcomes."""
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
            piv = eb.pivot_table(index="entry_ts", columns="direction", values=["y_net", "exit_ts"], aggfunc="first")
            b = pd.DataFrame({"entry_ts": piv.index})
            for d in ("long", "short"):
                b[f"y_{d}"] = piv[("y_net", d)].to_numpy() if ("y_net", d) in piv else np.nan
                b[f"exit_{d}"] = piv[("exit_ts", d)].to_numpy() if ("exit_ts", d) in piv else pd.NaT
            b["window"] = k
            bars.append(b)
            c = w[f"crt_{T}"].drop_duplicates(["entry_ts", "direction"]).copy()
            c["window"] = k
            crt.append(c)
        B = pd.concat(bars, ignore_index=True)
        decide = [(B.loc[B.window == k, "entry_ts"] + timedelta(minutes=_minutes(T))).to_numpy("datetime64[ns]")
                  for k in range(len(windows))]
        C = pd.concat(crt, ignore_index=True)
        key = {(int(k), t): i for i, (k, t) in enumerate(zip(B["window"], B["entry_ts"]))}
        C["bar"] = [key.get((int(k), t), -1) for k, t in zip(C["window"], C["entry_ts"])]
        uni["trig"][T] = {"bars": B, "crt": C[C["bar"] >= 0].reset_index(drop=True),
                          "crt_unmatched": int((C["bar"] < 0).sum()), "decide": decide}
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
    """Masks over the stack's trigger bars: context options, setup options, trigger options (track B)."""
    T = stack["trigger"]
    ctx, setup, trig = [], [], []
    for tf in stack["context"]:
        for fm in uni["roles"]["context"]:
            c = _layer(uni, windows, T, tf, fm)
            if c is None:
                continue
            for s, lab in enumerate(uni["codes"][(tf, fm)].labels):
                ctx.append(((fm, tf, lab), c == s))
    for tf in stack["setup"]:
        for fm in uni["roles"]["setup"]:
            c = _layer(uni, windows, T, tf, fm)
            if c is not None:
                setup.append(((fm, tf), np.isin(c, uni["codes"][(tf, fm)].active)))
    for fm in uni["roles"]["trigger"]:
        c = _layer(uni, windows, T, T, fm)
        if c is not None:
            trig.append(((fm, T), np.isin(c, uni["codes"][(T, fm)].active)))
    return {"context": ctx, "setup": setup, "trigger": trig}


def grid(uni: dict, windows: list, stack: dict, n_min: int) -> dict:
    """Every candidate of one stack, both tracks: {track: {direction: (n, mean, p) arrays}} + option keys."""
    T = stack["trigger"]
    opts = stack_options(uni, windows, stack)
    B, C = uni["trig"][T]["bars"], uni["trig"][T]["crt"]
    Cm = np.array([m for _, m in opts["context"]], dtype=np.float32).reshape(len(opts["context"]), len(B))
    Um = np.array([m for _, m in opts["setup"]], dtype=np.float32).reshape(len(opts["setup"]), len(B))
    Tm = np.array([m for _, m in opts["trigger"]], dtype=np.float32).reshape(len(opts["trigger"]), len(B))
    res = {"options": {k: [o for o, _ in v] for k, v in opts.items()}, "B": {}, "A": {}}
    for d in ("long", "short"):
        y = B[f"y_{d}"].to_numpy(float)
        v = np.isfinite(y).astype(np.float32)
        y0 = np.where(np.isfinite(y), y, 0.0).astype(np.float32)
        An, A1, A2 = (Tm * v).T, (Tm * v * y0).T, (Tm * v * y0 * y0).T
        shape = (len(Cm), len(Um), len(Tm))
        n, s1, s2 = (np.zeros(shape, np.float64) for _ in range(3))
        for i in range(len(Cm)):
            M = Um * Cm[i]
            n[i], s1[i], s2[i] = M @ An, M @ A1, M @ A2
        mean, p = _test(n, s1, s2, n_min)
        res["B"][d] = (n.astype(np.int32), mean, p)
        # track A: the CRT entries of this direction on this trigger timeframe
        cd = C[C["direction"] == d]
        bi = cd["bar"].to_numpy(int)
        ya = cd["y_net"].to_numpy(float)
        Cs, Us = Cm[:, bi].astype(np.float64), Um[:, bi].astype(np.float64)
        na, a1, a2 = Cs @ Us.T, Cs @ (Us * ya).T, Cs @ (Us * ya * ya).T
        mean_a, p_a = _test(na, a1, a2, n_min)
        res["A"][d] = (na.astype(np.int32)[..., None], mean_a[..., None], p_a[..., None])
    return res


def candidate_entries(uni: dict, windows: list, stack: dict, track: str, ci: int, ui: int, ti: int,
                      direction: str) -> pd.DataFrame:
    """The entries of one candidate, time-ordered: (entry_ts, exit_ts, y_net)."""
    T = stack["trigger"]
    opts = stack_options(uni, windows, stack)
    mask = opts["context"][ci][1] & opts["setup"][ui][1]
    B = uni["trig"][T]["bars"]
    if track == "B":
        m = mask & opts["trigger"][ti][1] & np.isfinite(B[f"y_{direction}"].to_numpy(float))
        e = pd.DataFrame({"entry_ts": B["entry_ts"][m], "exit_ts": B[f"exit_{direction}"][m],
                          "y_net": B[f"y_{direction}"][m]})
    else:
        C = uni["trig"][T]["crt"]
        cd = C[(C["direction"] == direction) & mask[C["bar"].to_numpy(int)]]
        e = cd[["entry_ts", "exit_ts", "y_net"]]
    return e.sort_values("entry_ts").reset_index(drop=True)


def one_at_a_time(entries: pd.DataFrame) -> pd.DataFrame:
    """No new entry before the previous trade's exit."""
    keep, free = [], None
    for i, (o, c) in enumerate(zip(entries["entry_ts"], entries["exit_ts"])):
        if free is None or o >= free:
            keep.append(i)
            free = c
    return entries.iloc[keep].reset_index(drop=True)


def search(windows: list, roles: dict, *, firm, pay, own_daily_cap_usd: float, stop_budget_usd: float,
           n_min: int, q: float, payout_top: int = PAYOUT_TOP) -> dict:
    """The full grid. Returns {summary, top (DataFrame), payout (DataFrame)}."""
    from core.firm_rules import payout_goal
    from research.evidence.context_attribution import benjamini_hochberg_array
    from research.study.fm_roles import search_size

    uni = build_universe(windows, roles)
    planned = {(r["pair"], r["track"]): r["candidates"] for r in search_size(roles)["rows"]}
    flat = {"A": [], "B": []}
    per_stack = []
    for s in roles["stacks"]:
        g = grid(uni, windows, s, n_min)
        o = g["options"]
        for track in ("A", "B"):
            eff = 0
            for d in ("long", "short"):
                n, mean, p = g[track][d]
                eff += n.size
                ci, ui, ti = np.unravel_index(np.arange(n.size), n.shape)
                flat[track].append(pd.DataFrame({"pair": s["pair"], "direction": d, "ci": ci.astype(np.int32),
                                                 "ui": ui.astype(np.int32), "ti": ti.astype(np.int32),
                                                 "n": n.ravel(), "mean_net_r": mean.ravel().astype(np.float32),
                                                 "p": p.ravel()}))
            per_stack.append({"pair": s["pair"], "track": track, "planned": planned[(s["pair"], track)],
                              "effective": eff, "context_options": len(o["context"]),
                              "setup_options": len(o["setup"]),
                              "trigger_options": 1 if track == "A" else len(o["trigger"])})
        s["_options"] = o
    tables, summary = {}, {"stacks": per_stack, "tracks": {}}
    for track in ("A", "B"):
        t = pd.concat(flat[track], ignore_index=True)
        t["survives"] = benjamini_hochberg_array(t["p"].to_numpy(), q)
        tested = t["p"].notna()
        pv = t.loc[tested, "p"].to_numpy()
        summary["tracks"][track] = {
            "candidates": int(len(t)), "tested_n_ge_n_min": int(tested.sum()),
            "not_tested": int((~tested).sum()), "survivors": int(t["survives"].sum()),
            "min_p": float(pv.min()) if len(pv) else None,
            "bh_first_rank_threshold": q / int(tested.sum()) if tested.any() else None,
            "p_le_0_05": int((pv <= 0.05).sum()), "p_le_0_01": int((pv <= 0.01).sum()),
            "p_le_0_001": int((pv <= 0.001).sum()),
            "expected_p_le_0_05_if_null": round(0.05 * len(pv), 1),
            "positive_mean_tested": int(((t["mean_net_r"] > 0) & tested).sum())}
        tables[track] = t
    stacks = {s["pair"]: s for s in roles["stacks"]}
    data_end = max(w[f"every_bar_{T}"]["exit_ts"].max() for w in windows for T in TRIGGER_TFS)

    def label(r):
        o = stacks[r.pair]["_options"]
        c, u = o["context"][r.ci], o["setup"][r.ui]
        trig = "CRT" if r.track == "A" else f"{o['trigger'][r.ti][0]}@{o['trigger'][r.ti][1]}"
        return {"context": f"{c[0]}@{c[1]}{c[2]}", "setup": f"{u[0]}@{u[1]}", "trigger": trig}

    tops, pays = [], []
    for track in ("A", "B"):
        t = tables[track].assign(track=track)
        pos = t[(t["mean_net_r"] > 0) & t["p"].notna()].nsmallest(payout_top, "p")
        surv = t[t["survives"]].nsmallest(PAYOUT_SURVIVORS_MAX, "p")
        pick = pd.concat([pos, surv]).drop_duplicates(["pair", "direction", "ci", "ui", "ti"])
        print(f"[search] track {track}: payout for {len(pick)} candidates "
              f"({int(t['survives'].sum())} survivors, at most {PAYOUT_SURVIVORS_MAX} taken)", flush=True)
        tops.append(t[t["p"].notna()].nsmallest(200, "p"))
        for r in pick.itertuples():
            e = candidate_entries(uni, windows, stacks[r.pair], track, r.ci, r.ui, r.ti, r.direction)
            seq = one_at_a_time(e)
            y = seq["y_net"].to_numpy(float)
            sm, sp = _test(np.array([len(y)]), np.array([y.sum()]), np.array([(y * y).sum()]), n_min)
            trades = list(zip(seq["entry_ts"], seq["exit_ts"], y * stop_budget_usd))
            goal = payout_goal(firm, pay, trades, own_daily_cap_usd=own_daily_cap_usd,
                               stop_budget_usd=stop_budget_usd, data_end=data_end) if trades else None
            row = {"track": track, "pair": r.pair, "direction": r.direction, **label(r), "n": int(r.n),
                   "mean_net_r": float(r.mean_net_r), "p": float(r.p), "survives": bool(r.survives),
                   "seq_trades": len(y), "seq_mean_net_r": float(sm[0]) if len(y) else None,
                   "seq_p": None if not len(y) or np.isnan(sp[0]) else float(sp[0])}
            if goal:
                row.update({k: goal[k] for k in ("paths", "phase_1_pass_paths", "funded_paths", "min_payout_pass",
                                                  "min_payout_paths", "min_payout_path_share",
                                                  "max_single_payout_usd", "max_total_paid_usd",
                                                  "days_to_first_payout_min")})
            pays.append(row)
    top = pd.concat(tops, ignore_index=True)
    top_lab = pd.DataFrame([label(r) for r in top.itertuples()])
    top = pd.concat([top.reset_index(drop=True), top_lab], axis=1)
    payout = pd.DataFrame(pays)
    summary["payout"] = {
        "measured_candidates": len(payout),
        "min_payout_pass": int(payout["min_payout_pass"].fillna(False).sum()) if len(payout) else 0,
        "max_single_payout_usd": float(payout["max_single_payout_usd"].max()) if "max_single_payout_usd" in payout else 0.0,
        "data_end": str(data_end), "basis": f"top {payout_top} positive-mean candidates per track by p, plus survivors; "
                                          "one trade at a time; P/L = net R x stop budget"}
    summary["trigger_bars"] = {T: int(len(uni["trig"][T]["bars"])) for T in TRIGGER_TFS}
    summary["crt_entries"] = {T: int(len(uni["trig"][T]["crt"])) for T in TRIGGER_TFS}
    summary["crt_unmatched"] = {T: uni["trig"][T]["crt_unmatched"] for T in TRIGGER_TFS}
    summary["state_codes"] = {f"{tf}:{fm}": {"kind": c.kind, "labels": c.labels,
                                             "active": [c.labels[i] for i in getattr(c, "active", [])]}
                              for (tf, fm), c in uni["codes"].items()}
    for s in roles["stacks"]:
        s.pop("_options", None)
    return {"summary": summary, "top": top, "payout": payout}
