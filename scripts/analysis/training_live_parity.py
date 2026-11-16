"""Training/live feature parity probe (read-only; writes only the --out report).

The batch FeaturePipeline is the training producer; the live path is
live_engine_hook._build_ohlcv_and_auxiliary -> core.feature_store.FeatureStore. Semantic alignment
is a hard constraint: given the same closed bars, the live path must publish the same value for
every canonical feature on every bar. This probe feeds each batch row through the live boundary
as an idealised upstream (trade_data == the batch row, presented under the feeder's declared
pre-v6 field names) and reports every per-feature difference at identical timestamps.

Like-for-like rules (each one removes a false difference, none hides a real one):
  * the live store is WARMED with the raw bars the batch pipeline dropped as warm-up, so both
    level books start at the same bar (F-131);
  * categorical `session` is compared through the declared FM-052 encoder, not coerced to NaN;
  * a value that is finite on one side and NaN on the other is a mismatch.

Ported from origin/claude/happy-carson-hkmu2c (2026-10-11) and adapted to the current corpus SSOT,
schema v8 and feeder aliases.

    python scripts/analysis/training_live_parity.py --csv data/mt5/XAUUSD_M15.csv --last-bars 3000
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from features.feature_pipeline import FeaturePipeline  # noqa: E402
from features.feature_schema import CANONICAL_FEATURES, SCHEMA_V3_ALIASES, SCHEMA_V5_ALIASES  # noqa: E402

CATEGORICAL = ("session",)
REL_TOL, ABS_TOL = 1e-6, 1e-9


def load_ohlcv(path: str, last_bars: int = 0) -> pd.DataFrame:
    """Corpus SSOT read (F-119); keeps the frame attrs (instrument/calendar) the pipeline needs."""
    from data_ingestion.corpus_store import load as _corpus_load
    df = _corpus_load(path, sequence_check=False).frame()
    attrs = dict(df.attrs)
    df.columns = [c.strip().lower() for c in df.columns]
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    out = df[["timestamp", "open", "high", "low", "close", "volume"]].reset_index(drop=True)
    if last_bars:
        out = out.tail(last_bars).reset_index(drop=True)
    out.attrs.update(attrs)
    return out


def live_frame(batch: pd.DataFrame, warm: list, max_history: int) -> pd.DataFrame:
    """Feed batch rows through the live boundary. A store failure raises (no NaN row is invented)."""
    from core.feature_store import FeatureStore
    from runtime.live_engine_hook import _build_ohlcv_and_auxiliary

    store = FeatureStore(max_history=max_history)
    store.warm(warm)
    feeder_names = {**SCHEMA_V3_ALIASES, **SCHEMA_V5_ALIASES}
    rows = []
    for i, rec in enumerate(batch.to_dict("records")):
        for legacy, canonical in feeder_names.items():
            if legacy not in rec and canonical in rec:
                rec[legacy] = rec[canonical]
        ohlcv, aux = _build_ohlcv_and_auxiliary(rec)
        fr = store.process(i, rec.get("timestamp"), ohlcv, aux)
        rows.append({k: fr.features.get(k, np.nan) for k in CANONICAL_FEATURES})
    return pd.DataFrame(rows)


def _numeric(name: str, values) -> np.ndarray:
    if name in CATEGORICAL:
        from features.session_classifier import encode_session_ordinal
        # .item(): numpy integer scalars are not `int`, and the encoder maps them to -1.
        return np.array([float(encode_session_ordinal(v.item() if hasattr(v, "item") else v))
                         for v in values])
    return pd.to_numeric(pd.Series(values), errors="raise").to_numpy(float)


def compare(batch: pd.DataFrame, live: pd.DataFrame) -> list[dict]:
    res = []
    for k in CANONICAL_FEATURES:
        b, l = _numeric(k, batch[k].to_numpy()), _numeric(k, live[k].to_numpy())
        both_nan = np.isnan(b) & np.isnan(l)
        close = np.isclose(b, l, rtol=REL_TOL, atol=ABS_TOL) | both_nan
        bad = np.where(~close)[0]
        diff = np.abs(l - b)
        res.append({
            "feature": k,
            "mismatch_rows": int(len(bad)),
            "nan_one_side_rows": int((np.isnan(b) ^ np.isnan(l)).sum()),
            "max_abs_diff": float(np.nanmax(diff[bad])) if len(bad) and np.isfinite(diff[bad]).any() else 0.0,
            "first_rows": bad[:10].tolist(),
            "first_timestamps": [str(batch["timestamp"].iloc[i]) for i in bad[:3]],
        })
    return res


def run_parity(raw: pd.DataFrame, max_history: int) -> dict:
    """Batch vs live over `raw` (OHLCV frame carrying the corpus attrs)."""
    batch, _ = FeaturePipeline(raw.copy()).run()
    batch = batch.reset_index(drop=True)
    first_ts = pd.to_datetime(batch["timestamp"].iloc[0])
    pre = raw[pd.to_datetime(raw["timestamp"]) < first_ts]
    warm = [{"high": float(r.high), "low": float(r.low), "close": float(r.close)}
            for r in pre.itertuples(index=False)]
    inp = batch.copy()
    r = raw.set_index("timestamp").reindex(pd.to_datetime(batch["timestamp"]))
    for c in ("open", "high", "low", "close", "volume"):
        inp[c] = r[c].to_numpy()
    live = live_frame(inp, warm, max_history)
    per_feature = compare(batch, live)
    return {
        "raw_bars": len(raw), "warm_bars": len(warm), "compared_rows": len(batch),
        "first_ts": str(batch["timestamp"].iloc[0]), "last_ts": str(batch["timestamp"].iloc[-1]),
        "max_history": max_history, "features": len(per_feature),
        "mismatching_features": [f["feature"] for f in per_feature if f["mismatch_rows"]],
        "per_feature": per_feature,
    }


def _configured_max_history() -> int:
    from config_layer.production_config import get_prod_section
    return int(get_prod_section("feature_store")["max_history"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", default=str(ROOT / "data/mt5/XAUUSD_M15.csv"))
    ap.add_argument("--last-bars", type=int, default=3000, help="last N corpus bars (0 = whole file)")
    ap.add_argument("--max-history", type=int, default=None,
                    help="live FeatureStore ring size (default: active config feature_store.max_history)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    raw = load_ohlcv(a.csv, a.last_bars)
    report = {"csv": a.csv, "last_bars": a.last_bars,
              **run_parity(raw, a.max_history or _configured_max_history())}
    txt = json.dumps(report, indent=2, default=str)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(txt, encoding="utf-8")
    print(json.dumps({k: report[k] for k in report if k != "per_feature"}, indent=2, default=str))
    sys.exit(1 if report["mismatching_features"] else 0)


if __name__ == "__main__":
    main()
