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
    out: dict[str, list[str]] = {"deprecated": [], "price_unit_replaced_by_scale_free_form": []}
    for sec in INPUT_SECTIONS:
        for name, e in (ont.get(sec) or {}).items():
            if not (isinstance(e, dict) and str(e.get("id", "")).startswith("FM-")):
                continue
            if e.get("lifecycle") == "deprecated" or e.get("deprecated"):
                out["deprecated"].append(e["id"])
            elif _price_unit(str(e.get("units"))):
                out["price_unit_replaced_by_scale_free_form"].append(e["id"])
            else:
                keep.append(Candidate(e["id"], name, sec, str(e.get("units"))))
    keep.sort(key=lambda c: c.fm_id)
    return keep, {k: sorted(v) for k, v in out.items()}


def _column_for(c: Candidate, ontology, columns) -> str | None:
    if c.name in columns:
        return c.name
    vk = (ontology[c.section][c.name].get("lineage") or {}).get("vector_key")
    return vk if isinstance(vk, str) and vk in columns else None


def window_inputs(rows_by_tf: dict, calendar, *, spread_frame: pd.DataFrame | None, point: float,
                  ontology=None) -> tuple[pd.DataFrame, dict]:
    """One train window. ``rows_by_tf`` = {tf: (rows, bars, candles)}: rows and bars from
    `stack_pooled.load_window_rows`, candles = the same bars file streamed with volume (CandleLoader).

    Returns (one row per PRIMARY-arm train row with the cell, y_net and every measured input;
    {tf: status, measured: {fm_id: column}, unmeasured: [fm ids]})."""
    from features.feature_pipeline import FeaturePipeline, NoSweepInFrameError
    from features.registry import load_ontology
    from features.scale_free import scale_free_frame
    from research.state_entry.evaluate import PRIMARY_ARM
    from research.study.timeframe_stack import feature_cfg

    ont = ontology or load_ontology()
    cands, _ = candidate_inputs(ont)
    parts, report = [], {"timeframes": {}}
    for tf in STACK:
        rows, bars, candles = rows_by_tf[tf]
        prim = [r for r in rows if r["arm"] == PRIMARY_ARM]
        st = {"rows": len(prim), "status": "OK"}
        report["timeframes"][tf] = st
        if not prim:
            st["status"] = "NO_ROWS"
            continue
        if len(candles) != len(bars) or any(c.timestamp != b.timestamp or c.close != b.close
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
            st["status"] = "NO_SWEEP_IN_HISTORY"
            continue
        if tf == "M15" and spread_frame is not None:
            enriched = enriched.merge(spread_frame[["timestamp", BAR_SPREAD_COLUMN]], on="timestamp",
                                      how="left", validate="one_to_one")
        sf = scale_free_frame(enriched, swing_window=int(cfg["swing_window"]),
                              point=point if BAR_SPREAD_COLUMN in enriched.columns else None, ontology=ont)
        frame = pd.concat([enriched.reset_index(drop=True), sf.reset_index(drop=True)], axis=1)
        frame = frame.loc[:, ~frame.columns.duplicated()]
        measured = {c.fm_id: col for c in cands if (col := _column_for(c, ont, frame.columns))}
        st["measured"] = len(measured)
        st["unmeasured"] = [c.fm_id for c in cands if c.fm_id not in measured]
        report["timeframes"][tf]["columns"] = measured
        by_ts = frame.set_index("timestamp")
        ts = [bars[r["entry_row"]].timestamp for r in prim]
        vals = by_ts.reindex(ts)
        cols = {"timeframe": tf, "entry_ts": ts,
                "entry_kind": [r["entry_kind"] for r in prim], "direction": [r["direction"] for r in prim],
                "geometry": [r["geometry"] for r in prim], "horizon": [r["horizon"] for r in prim],
                "y_net": [float(r["y_net"]) for r in prim]}
        for fid, col in measured.items():
            v = vals[col]
            cols[fid] = v.to_numpy() if v.dtype == object else pd.to_numeric(v, errors="coerce").to_numpy(dtype=float)
        st["rows_without_feature_row"] = int((~vals.index.isin(by_ts.index)).sum())
        parts.append(pd.DataFrame(cols))
    return (pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()), report


def _welch_p(a: np.ndarray, b: np.ndarray) -> float:
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = math.sqrt(va + vb)
    if se == 0.0:
        return 1.0 if a.mean() == b.mean() else 0.0
    return math.erfc(abs(a.mean() - b.mean()) / se / math.sqrt(2.0))


def _parts(x: pd.Series) -> pd.Series | None:
    """Part label per row: by value when <= MAX_LEVELS distinct values, else train terciles."""
    vals = x.dropna()
    if vals.empty:
        return None
    if vals.dtype == object or vals.nunique() <= MAX_LEVELS:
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
                              "p_two_sided": _welch_p(a, b)})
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
