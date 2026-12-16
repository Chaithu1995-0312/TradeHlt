"""input_selection: FM walk-through step 3, which per-candle inputs separate better trades from worse.

Owner rulings 2026-11-24: "Use study book we developed" = the study envelope; candidates = the 142
per-candle inputs of step 2. Price-unit inputs enter through their scale-free forms (owner ruling
2026-11-23, "aim for semantic equivalence"), so the candidate set is the step-2 rule applied to the
registry as it stands (see `candidate_inputs`).

Data: the option-B TRAIN windows of the five-timeframe stack (`stack_pooled`), never the reserved
holdout. Per window (`window_inputs`): the run's recorded bars per timeframe go through FeaturePipeline
with that timeframe's declared feature section (`timeframe_stack.feature_cfg`), then `scale_free_frame`;
the M15 bar spread (FM-334) is joined by timestamp from a corpus version that carries the column.
Each PRIMARY-arm train row gets every input's value at its entry bar (the bar whose close is the
decision, so the value is known then).

Test (`select`): per timeframe and train cell (entry_kind x direction x geometry x horizon, the
contract's cell), each input splits the cell's rows into thirds by the cell's own tercile cuts (or by
value when it takes at most 3 values). A part with n >= N_MIN, whose complement also has n >= N_MIN,
is tested: Welch two-sample, mean net R of the part vs the rest of the cell, two-sided normal p. All
tests form ONE BH family (q = BH_Q) across every input, cell and timeframe. Constants are the sealed
M15 contract's (`research.state_entry.evaluate`). Descriptive: train only, no holdout, no production
authority (CLAUDE.md 6.5).

Step 3b (owner 2026-11-24, "build both parts as described"):

  Entry sets. ``crt`` = the engine's state entries above. ``every_bar`` (`every_bar_rows`) = a control
  set: from every in-window bar of each timeframe, a long and a short entry at its close, walked with
  the same kernel, PRIMARY arm, cost model and horizons, under the ``fixed_atr`` geometry (the CRT
  structural stop needs a sweep candle). Entries are spaced one horizon apart (per horizon), so no two
  entries of one cell are open at once. `select` and `combine` take one entry set at a time, so each
  set is its own BH family.

  Combinations (`combine`). Per timeframe, two models score every input together plus the cell
  descriptors: ``ridge_rank`` (RidgeCV on train-fold rank percentiles; missing -> 0.5; categorical
  inputs one-hot) and ``gbm`` (sklearn HistGradientBoostingRegressor, fixed settings below, native
  missing values). Leave-one-window-out over the 7 train windows: every row is scored by a model that
  never saw its window. Test: per timeframe x model x cell, the top third of out-of-fold scores (cell
  tercile cut) vs the rest of the cell, Welch two-sided, n >= N_MIN on both sides, ONE BH family.
  Spearman(score, y_net) per timeframe x model is reported, not tested (one entry bar appears under
  several horizons, so rows are not independent).

  Stack contract V2 (owner 2026-11-24, "Both"): horizons are wall-clock (`stack_walk.horizons_for`) and
  train entries walk on into later train bars, never past the day before the holdout. Features still come
  from each window's own bars. Each row carries ``walk_end_ts``; `oof_scores` purges training rows whose
  walk reaches into the held-out window.

  Every test row of `select` and `combine` also reports, untested, ``diff_gross`` (the same split on
  R before cost) and ``diff_cost_r`` (on the cost charge), so a net-R split that is only the cost
  model's spread/ATR arithmetic can be told from one in the price path.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from research.study.timeframe_stack import STACK, THROUGH_FIRST_SWEEP

# Step-2 rule: the per-candle sections; source fields and report figures are not candle inputs.
INPUT_SECTIONS = ("primitives", "feature_compositions", "derived_metrics", "rolling_indicators",
                  "temporal_context", "structural_states")
_SCALE_WORDS = ("dimensionless", "fraction", "ratio", "atr")
MAX_LEVELS = 3                     # at most this many distinct values: split by value, not terciles
BAR_SPREAD_COLUMN = "spread"

EVERY_BAR = "EVERY_BAR"            # entry_kind of the control entry set
ENTRY_SETS = ("crt", "every_bar")
MODELS = ("ridge_rank", "gbm")
RIDGE_ALPHAS = tuple(10.0 ** k for k in np.arange(-2.0, 4.5, 0.5))
GBM_PARAMS = {"max_iter": 200, "learning_rate": 0.05, "max_leaf_nodes": 15, "min_samples_leaf": 20,
              "l2_regularization": 1.0, "early_stopping": False, "random_state": 20261124}
CELL = ["timeframe", "entry_kind", "direction", "geometry", "horizon"]


class InputSelectionError(ValueError):
    """A step that would mix windows, corpora or the holdout. Nothing is written."""


@dataclass(frozen=True)
class Candidate:
    fm_id: str
    name: str
    section: str
    units: str


def _price_unit(units: str) -> bool:
    u = units.lower()
    if "points" == u.strip():
        return True                                  # FM-287: terminal points (covered by FM-325 / FM-334)
    return "price" in u and not any(w in u for w in _SCALE_WORDS)


def candidate_inputs(ontology=None) -> tuple[list[Candidate], dict]:
    """(candidates in FM-id order, {excluded reason: [fm ids]})."""
    from features.registry import load_ontology

    ont = ontology or load_ontology()
    keep: list[Candidate] = []
    out: dict[str, list[str]] = {"deprecated": [], "price_unit_replaced_by_scale_free_form": [],
                               "requires_event_binding": []}
    for sec in INPUT_SECTIONS:
        for name, e in (ont.get(sec) or {}).items():
            if not (isinstance(e, dict) and str(e.get("id", "")).startswith("FM-")):
                continue
            if e.get("observation_scope") == "setup_event_bound":
                out["requires_event_binding"].append(e["id"])
            elif e.get("lifecycle") == "deprecated" or e.get("deprecated"):
                out["deprecated"].append(e["id"])
            elif _price_unit(str(e.get("units"))):
                out["price_unit_replaced_by_scale_free_form"].append(e["id"])
            else:
                keep.append(Candidate(e["id"], name, sec, str(e.get("units"))))
    keep.sort(key=lambda c: c.fm_id)
    return keep, {k: sorted(v) for k, v in out.items()}


def input_unavailable_reason(fm_id: str, timeframe: str, *, input_profile="fm_study", ontology=None) -> str | None:
    """Known missing source evidence is exclusion, never a numeric substitute."""
    if timeframe not in STACK:
        raise InputSelectionError(f"unsupported study timeframe: {timeframe!r}")
    if input_profile not in {"fm_study", "lifecycle_round1"}:
        raise InputSelectionError(f"unsupported input profile: {input_profile!r}")
    if input_profile == "lifecycle_round1":
        from research.study.lifecycle_profiles import round1_unavailable_reason
        if reason := round1_unavailable_reason(fm_id, ontology=ontology):
            return reason
    if fm_id == "FM-325":
        return "QUOTE_SPREAD_NOT_ADMITTED: no reviewed same-bar quote-spread source in this study"
    if timeframe == "W1" and fm_id in {"FM-079", "FM-080", "FM-256", "FM-257"}:
        return "D1_REFERENCE_UNAVAILABLE: weekly OHLC cannot supply previous-day high/low"
    return None


def _column_for(c: Candidate, ontology, columns, *, cfg, timeframe: str, input_profile="fm_study") -> str | None:
    """Resolve current-profile identities, never a retired name's newer value.

    Vector ownership comes from ontology lineage. Non-vector retest_flag is
    profile-dependent too: in the admitted E01 profile it belongs to FM-094,
    emitted explicitly as retest_flag_e01, rather than legacy FM-061.
    Historical profiles need their own qualified resolver; do not guess here.
    """
    if cfg.get("normalization_basis") != "atr_absolute" or cfg.get("sweep_semantics") != "e01_lifecycle":
        raise InputSelectionError("FM extraction requires current atr_absolute/e01_lifecycle identities")
    if input_unavailable_reason(c.fm_id, timeframe, input_profile=input_profile, ontology=ontology):
        return None
    if c.fm_id == "FM-061":
        return None
    owners = {}
    from features.registry import _ITERATED_SECTIONS

    for section in _ITERATED_SECTIONS:
        for spec in (ontology.get(section) or {}).values():
            if not isinstance(spec, dict):
                continue
            key = (spec.get("lineage") or {}).get("vector_key")
            if isinstance(key, str):
                owner = spec.get("id")
                if key in owners and owners[key] != owner:
                    raise InputSelectionError(f"ambiguous vector ownership: {key}")
                owners[key] = owner
    vk = (ontology[c.section][c.name].get("lineage") or {}).get("vector_key")
    key = vk if isinstance(vk, str) else c.name
    if key in owners and owners[key] != c.fm_id:
        return None
    return key if key in columns else None


def tf_feature_frame(tf: str, candles: list, bars, calendar, *, spread_frame: pd.DataFrame | None, point: float,
                     ontology, candidates, input_profile="fm_study") -> tuple[pd.DataFrame | None, dict, str]:
    """One timeframe of one window: FeaturePipeline with the timeframe's declared feature section, then
    `scale_free_frame`; the M15 bar spread joined by timestamp. Returns (frame, {fm_id: column}, status);
    frame None with status NO_SWEEP_IN_HISTORY when the pipeline finds no sweep to warm up through.
    ``bars`` (the walked bars, which may run past the window) must start with ``candles``."""
    from features.feature_pipeline import FeaturePipeline, NoSweepInFrameError
    from features.scale_free import scale_free_frame
    from research.study.timeframe_stack import feature_cfg

    # bars may run on past the window (V2 forward walk); features come from the window's own candles
    # only, which must be the leading part of the walked bars
    if len(candles) > len(bars) or any(c.timestamp != b.timestamp or c.close != b.close
                                        for c, b in zip(candles, bars)):
        raise InputSelectionError(f"{tf}: candles do not line up with the walked bars")
    raw = pd.DataFrame({"timestamp": [c.timestamp for c in candles], "open": [c.open for c in candles],
                        "high": [c.high for c in candles], "low": [c.low for c in candles],
                        "close": [c.close for c in candles], "volume": [c.volume for c in candles]})
    cfg = feature_cfg(tf)
    try:
        enriched, _ = FeaturePipeline(raw, calendar=calendar, timeframe=tf, cfg=cfg,
                                      warmup_through_first_sweep=tf in THROUGH_FIRST_SWEEP).run()
    except NoSweepInFrameError:
        return None, {}, "NO_SWEEP_IN_HISTORY"
    if tf == "M15" and spread_frame is not None:
        enriched = enriched.merge(spread_frame[["timestamp", BAR_SPREAD_COLUMN]], on="timestamp",
                                  how="left", validate="one_to_one")
    sf = scale_free_frame(enriched, swing_window=int(cfg["swing_window"]),
                          point=point if BAR_SPREAD_COLUMN in enriched.columns else None, ontology=ontology)
    frame = pd.concat([enriched.reset_index(drop=True), sf.reset_index(drop=True)], axis=1)
    frame = frame.loc[:, ~frame.columns.duplicated()]
    unavailable = {c.fm_id: reason for c in candidates
                   if (reason := input_unavailable_reason(c.fm_id, tf, input_profile=input_profile, ontology=ontology))}
    frame.attrs["research_input_exclusions"] = unavailable
    frame.attrs["research_input_profile"] = input_profile
    measured = {c.fm_id: col for c in candidates
                if (col := _column_for(c, ontology, frame.columns, cfg=cfg, timeframe=tf, input_profile=input_profile))}
    return frame, measured, "OK"


def window_inputs(rows_by_tf: dict, calendar, *, spread_frame: pd.DataFrame | None, point: float,
                  ontology=None, input_profile="fm_study") -> tuple[pd.DataFrame, dict]:
    """One train window. ``rows_by_tf`` = {tf: (rows, bars, candles)}: rows and bars from
    `stack_pooled.load_window_rows`, candles = the same bars file streamed with volume (CandleLoader).

    Returns (one row per stack-arm (`stack_walk.STACK_ARM`) train row with the cell, y_net and every
    measured input; {tf: status, measured: {fm_id: column}, unmeasured: [fm ids]})."""
    from features.registry import load_ontology
    from research.study.stack_walk import STACK_ARM

    ont = ontology or load_ontology()
    cands, _ = candidate_inputs(ont)
    parts, report = [], {"timeframes": {}, "input_profile": input_profile}
    for tf in STACK:
        rows, bars, candles = rows_by_tf[tf]
        prim = [r for r in rows if r["arm"] == STACK_ARM]
        st = {"rows": len(prim), "status": "OK",
              "excluded_inputs": {c.fm_id: reason for c in cands
                                  if (reason := input_unavailable_reason(c.fm_id, tf, input_profile=input_profile, ontology=ont))}}
        report["timeframes"][tf] = st
        if not prim:
            st["status"] = "NO_ROWS"
            continue
        frame, measured, status = tf_feature_frame(tf, candles, bars, calendar, spread_frame=spread_frame,
                                                   point=point, ontology=ont, candidates=cands, input_profile=input_profile)
        if frame is None:
            st["status"] = status
            continue
        st["measured"] = len(measured)
        st["unmeasured"] = [c.fm_id for c in cands if c.fm_id not in measured]
        report["timeframes"][tf]["columns"] = measured
        by_ts = frame.set_index("timestamp")
        ts = [bars[r["entry_row"]].timestamp for r in prim]
        vals = by_ts.reindex(ts)
        cols = {"timeframe": tf, "entry_ts": ts,
                "entry_kind": [r["entry_kind"] for r in prim], "direction": [r["direction"] for r in prim],
                "geometry": [r["geometry"] for r in prim], "horizon": [r["horizon"] for r in prim],
                "walk_end_ts": [bars[r["entry_row"] + r["horizon"]].timestamp for r in prim],
                "y_net": [float(r["y_net"]) for r in prim], "y_gross": [float(r["y_gross"]) for r in prim],
                "cost_r": [float(r["cost_r"]) for r in prim]}
        for fid, col in measured.items():
            v = vals[col]
            cols[fid] = v.to_numpy() if _is_cat(v) else pd.to_numeric(v, errors="coerce").to_numpy(dtype=float)
        st["rows_without_feature_row"] = int((~vals.index.isin(by_ts.index)).sum())
        parts.append(pd.DataFrame(cols))
    return (pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()), report


def every_bar_rows(bars, start, end, g, cost_model, horizons, *, calendar=None) -> tuple[list[dict], dict]:
    """The control entry set of one timeframe: rows shaped like `walk_all`'s, entry_kind EVERY_BAR.

    For each horizon h (the timeframe's, `stack_walk.horizons_for`), the in-window bars (UTC date in
    [start, end], at least ATR_PERIOD bars of history) are taken every h-th bar, long and short,
    fixed_atr geometry, the stack arm (`stack_walk.STACK_ARM`) only; ``calendar`` charges overnight swap
    as `walk.walk_all` does (pass the one the CRT rows used)."""
    from research.state_entry.extract import EntryUnit
    from research.state_entry.walk import ATR_PERIOD, GEOM_FIXED_ATR, walk_all
    from research.study.stack_pooled import _utc
    from research.study.stack_walk import STACK_ARM

    idx = [i for i, b in enumerate(bars) if i >= ATR_PERIOD and start <= _utc(b.timestamp).date() <= end]
    rows, drops = [], {}
    for h in horizons:
        units = [EntryUnit(entry_kind=EVERY_BAR, direction=d, entry_row=i, entry_price=bars[i].close,
                           setup_sweep_row=i, sweep_row=i, displacement_row=None, engine_atr=None,
                           event_ts=str(bars[i].timestamp))
                 for i in idx[::h] for d in ("long", "short")]
        got, dr = walk_all(units, bars, g, cost_model, horizons=(h,), arms=(STACK_ARM,),
                           geometries=(GEOM_FIXED_ATR,), calendar=calendar)
        rows.extend(got)
        for k, v in dr.items():
            drops[k] = drops.get(k, 0) + v
    return rows, drops


def entry_set(pooled: pd.DataFrame, name: str) -> pd.DataFrame:
    """The rows of one entry set (``crt`` or ``every_bar``)."""
    if name not in ENTRY_SETS:
        raise InputSelectionError(f"entry set {name!r} is not one of {ENTRY_SETS}")
    ctrl = pooled["entry_kind"] == EVERY_BAR
    out = pooled[ctrl if name == "every_bar" else ~ctrl]
    if out.empty:
        raise InputSelectionError(f"no {name} rows in the inputs runs (re-run --phase inputs)")
    return out.reset_index(drop=True)


def _welch_p(a: np.ndarray, b: np.ndarray) -> float:
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = math.sqrt(va + vb)
    if se == 0.0:
        return 1.0 if a.mean() == b.mean() else 0.0
    return math.erfc(abs(a.mean() - b.mean()) / se / math.sqrt(2.0))


def _gross_diff(cell: pd.DataFrame, inside, rest) -> dict:
    """Descriptive, not tested: how much of a net-R difference is before cost (y_gross) and how much
    is the cost charge (cost_r). Older inputs runs carry neither column."""
    if "y_gross" not in cell or "cost_r" not in cell:
        return {}
    g, c = cell["y_gross"].to_numpy(float), cell["cost_r"].to_numpy(float)
    return {"diff_gross": float(g[inside].mean() - g[rest].mean()),
            "diff_cost_r": float(c[inside].mean() - c[rest].mean())}


def _parts(x: pd.Series) -> pd.Series | None:
    """Part label per row: by value when <= MAX_LEVELS distinct values, else train terciles."""
    vals = x.dropna()
    if vals.empty:
        return None
    if _is_cat(vals) or vals.nunique() <= MAX_LEVELS:
        return x.map(lambda v: None if pd.isna(v) else f"={v}")
    q1, q2 = np.quantile(vals.to_numpy(dtype=float), [1 / 3, 2 / 3])
    lab = np.where(x <= q1, "T1", np.where(x <= q2, "T2", "T3")).astype(object)
    lab[x.isna().to_numpy()] = None
    return pd.Series(lab, index=x.index)


def select(pooled: pd.DataFrame, fm_ids: list[str]) -> tuple[pd.DataFrame, dict]:
    """Every test, BH-corrected as one family. Returns (tests table, summary)."""
    from research.evidence.context_attribution import benjamini_hochberg
    from research.state_entry.evaluate import BH_Q, N_MIN

    tests = []
    skipped = {"part_or_rest_below_n_min": 0, "no_values": 0}
    for (tf, kind, direc, geom, hor), cell in pooled.groupby(
            ["timeframe", "entry_kind", "direction", "geometry", "horizon"], sort=True):
        if len(cell) < N_MIN:
            continue
        for fid in fm_ids:
            if fid not in cell:
                continue
            lab = _parts(cell[fid])
            if lab is None:
                skipped["no_values"] += 1
                continue
            y = cell["y_net"].to_numpy(dtype=float)
            has = lab.notna().to_numpy()
            for part in sorted(lab.dropna().unique()):
                inside = (lab == part).to_numpy()
                rest = has & ~inside
                if inside.sum() < N_MIN or rest.sum() < N_MIN:
                    skipped["part_or_rest_below_n_min"] += 1
                    continue
                a, b = y[inside], y[rest]
                tests.append({"timeframe": tf, "entry_kind": kind, "direction": direc, "geometry": geom,
                              "horizon": hor, "fm_id": fid, "part": part, "n_part": int(inside.sum()),
                              "n_rest": int(rest.sum()), "mean_part": float(a.mean()),
                              "mean_rest": float(b.mean()), "diff": float(a.mean() - b.mean()),
                              **_gross_diff(cell, inside, rest), "p_two_sided": _welch_p(a, b)})
    table = pd.DataFrame(tests)
    if table.empty:
        return table, {"family_size": 0, "bh_q": BH_Q, "survivors": 0, "skipped": skipped}
    keys = list(range(len(table)))
    survive = benjamini_hochberg({k: p for k, p in zip(keys, table["p_two_sided"])}, q=BH_Q)
    table["bh_survives"] = [bool(survive[k]) for k in keys]
    surv = table[table["bh_survives"]]
    return table, {"family_size": int(len(table)), "bh_q": BH_Q, "n_min": N_MIN,
                   "survivors": int(len(surv)),
                   "inputs_with_a_survivor": sorted(surv["fm_id"].unique().tolist()),
                   "min_p": float(table["p_two_sided"].min()), "skipped": skipped}


def _is_cat(s: pd.Series) -> bool:
    """Text labels (object or pandas-3 str dtype), not numbers or booleans."""
    return not pd.api.types.is_numeric_dtype(s)


def _design(train: pd.DataFrame, test: pd.DataFrame, cols: list[str], model: str):
    """(X_train, X_test, categorical mask) built from the TRAIN fold only."""
    tr_parts, te_parts, cat_mask = [], [], []
    desc = {"is_long": lambda d: (d["direction"] == "long").astype(float).to_numpy(),
            "log_horizon": lambda d: np.log(d["horizon"].astype(float).to_numpy())}
    for f in desc.values():
        tr_parts.append(f(train)), te_parts.append(f(test)), cat_mask.append(False)
    for c in ["entry_kind", "geometry"] + cols:
        a, b = train[c], test[c]
        if c in ("entry_kind", "geometry") or _is_cat(a):
            cats = sorted(a.dropna().astype(str).unique())
            if not cats or len(cats) > 255:          # > 255 labels is an identifier, not a category
                continue
            if model == "gbm" and len(cats) <= 255:
                code = {v: float(i) for i, v in enumerate(cats)}
                tr_parts.append(a.map(lambda v: code.get(str(v), np.nan) if pd.notna(v) else np.nan).to_numpy(float))
                te_parts.append(b.map(lambda v: code.get(str(v), np.nan) if pd.notna(v) else np.nan).to_numpy(float))
                cat_mask.append(True)
            else:
                for v in cats:
                    tr_parts.append((a.astype(str) == v).astype(float).to_numpy())
                    te_parts.append((b.astype(str) == v).astype(float).to_numpy())
                    cat_mask.append(False)
            continue
        x_tr, x_te = a.to_numpy(float), b.to_numpy(float)
        ok = np.isfinite(x_tr)
        if not ok.any():
            continue
        if model == "gbm":
            tr_parts.append(np.where(np.isfinite(x_tr), x_tr, np.nan))
            te_parts.append(np.where(np.isfinite(x_te), x_te, np.nan))
        else:
            ref = np.sort(x_tr[ok])

            def pct(x):
                r = np.searchsorted(ref, x, side="right") / len(ref)
                return np.where(np.isfinite(x), r, 0.5)
            tr_parts.append(pct(x_tr)), te_parts.append(pct(x_te))
        cat_mask.append(False)
    return np.column_stack(tr_parts), np.column_stack(te_parts), np.array(cat_mask, dtype=bool)


def _fit_predict(model: str, xtr, ytr, xte, cat_mask):
    if model == "ridge_rank":
        from sklearn.linear_model import RidgeCV
        return RidgeCV(alphas=RIDGE_ALPHAS).fit(xtr, ytr).predict(xte)
    if model == "gbm":
        from sklearn.ensemble import HistGradientBoostingRegressor
        m = HistGradientBoostingRegressor(categorical_features=cat_mask if cat_mask.any() else None,
                                          **GBM_PARAMS)
        return m.fit(xtr, ytr).predict(xte)
    raise InputSelectionError(f"model {model!r} is not one of {MODELS}")


def _purge(train: pd.DataFrame, window: str, test: pd.DataFrame | None = None) -> tuple[pd.DataFrame, int]:
    """Drop training outcome intervals intersecting the held-out window or its test-label tail.
    `window` is "YYYY-MM-DD..YYYY-MM-DD"; V2 test walks may extend into the next window."""
    start = pd.Timestamp(window.split("..")[0], tz="UTC")
    end = pd.Timestamp(window.split("..")[1], tz="UTC") + pd.Timedelta(days=1)
    if test is not None and not test.empty:
        end = max(end, pd.to_datetime(test["walk_end_ts"], utc=True).max())
    entered = pd.to_datetime(train["entry_ts"], utc=True)
    ended = pd.to_datetime(train["walk_end_ts"], utc=True)
    overlap = (entered <= end) & (ended >= start)
    return train[~overlap], int(overlap.sum())


def oof_scores(rows: pd.DataFrame, fm_ids: list[str], models=MODELS) -> tuple[pd.DataFrame, dict]:
    """Leave-one-window-out scores per timeframe. Returns (rows + one `score_<model>` column each,
    {tf: {window: status}}). Training rows whose outcome reaches into the held-out window are purged
    (`_purge`). A fold whose training part has fewer than N_MIN rows is not scored."""
    from research.state_entry.evaluate import N_MIN

    missing = [c for c in ("entry_ts", "walk_end_ts", "window") if c not in rows.columns]
    if missing:
        raise InputSelectionError(f"rows lack {missing} (inputs runs before V2: re-run --phase inputs)")
    out = rows.copy()
    for m in models:
        out[f"score_{m}"] = np.nan
    folds: dict = {}
    for tf, part in rows.groupby("timeframe", sort=True):
        cols = [c for c in fm_ids if c in part and part[c].notna().any()]
        folds[tf] = {}
        for w in sorted(part["window"].unique()):
            te = part[part["window"] == w]
            tr, purged = _purge(part[part["window"] != w], w, test=te)
            if len(tr) < N_MIN:
                folds[tf][w] = f"TRAIN_BELOW_N_MIN ({len(tr)})"
                continue
            y = tr["y_net"].to_numpy(float)
            for m in models:
                xtr, xte, cat = _design(tr, te, cols, m)
                out.loc[te.index, f"score_{m}"] = _fit_predict(m, xtr, y, xte, cat)
            folds[tf][w] = f"SCORED train {len(tr)} test {len(te)} purged {purged}"
    return out, folds


def combine(pooled: pd.DataFrame, fm_ids: list[str], models=MODELS) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """(scored rows, tests, summary): top third of out-of-fold scores vs the rest, per cell, one BH family."""
    from scipy.stats import spearmanr

    from research.evidence.context_attribution import benjamini_hochberg
    from research.state_entry.evaluate import BH_Q, N_MIN

    scored, folds = oof_scores(pooled, fm_ids, models)
    tests, corr = [], {}
    for m in models:
        sc = f"score_{m}"
        for tf, part in scored.groupby("timeframe", sort=True):
            have = part[part[sc].notna()]
            if len(have) >= N_MIN:
                rho = spearmanr(have[sc], have["y_net"])
                corr[f"{tf}|{m}"] = {"n": int(len(have)), "spearman": float(rho.statistic)}
        for key, cell in scored[scored[sc].notna()].groupby(CELL, sort=True):
            s = cell[sc].to_numpy(float)
            top = s > np.quantile(s, 2 / 3)
            if top.sum() < N_MIN or (~top).sum() < N_MIN:
                continue
            y = cell["y_net"].to_numpy(float)
            a, b = y[top], y[~top]
            tests.append(dict(zip(CELL, key), model=m, n_top=int(top.sum()), n_rest=int((~top).sum()),
                              mean_top=float(a.mean()), mean_rest=float(b.mean()),
                              diff=float(a.mean() - b.mean()), **_gross_diff(cell, top, ~top),
                              p_two_sided=_welch_p(a, b)))
    table = pd.DataFrame(tests)
    summary = {"models": list(models), "folds": folds, "spearman": corr, "bh_q": BH_Q, "n_min": N_MIN,
               "ridge_alphas": list(RIDGE_ALPHAS), "gbm_params": GBM_PARAMS}
    if table.empty:
        summary.update({"family_size": 0, "survivors": 0})
        return scored, table, summary
    keys = list(range(len(table)))
    survive = benjamini_hochberg({k: p for k, p in zip(keys, table["p_two_sided"])}, q=BH_Q)
    table["bh_survives"] = [bool(survive[k]) for k in keys]
    surv = table[table["bh_survives"]]
    summary.update({"family_size": int(len(table)), "survivors": int(len(surv)),
                    "survivors_positive": int((surv["diff"] > 0).sum()),
                    "min_p": float(table["p_two_sided"].min())})
    return scored, table, summary
