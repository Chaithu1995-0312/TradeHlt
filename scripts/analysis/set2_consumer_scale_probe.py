"""set2_consumer_scale_probe.py — OBSERVE-ONLY measurement of the Set-2 consumer unit contract.

Runs one study source (study envelope: a <=3-month corpus window or synthetic bars) through
FeaturePipeline once per
`feature_pipeline.normalization_basis` and feeds the REAL consumers
(engine_runner.detect_regime / breakout_engine, GateIntelligence._vol_score,
EmaMomentumKernel.compute), reporting how degenerate each is under each basis
(F-061 / F-064 / F-109). Writes JSON into the study run folder
(results/studies/set2_consumer_scale/<run_id>/). Changes no config,
no code, no authority (§6.5): a distribution report, not a verdict.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from config_layer.production_config import get_prod_section               # noqa: E402
from core import engine_runner as er                                       # noqa: E402
from core.gate_intelligence import GateIntelligence                        # noqa: E402
from engines.ema_momentum_kernel import EmaMomentumKernel                  # noqa: E402
from features.feature_pipeline import FeaturePipeline                      # noqa: E402
from research.study import StudySpec, run_study, study_parser              # noqa: E402

SPEC = StudySpec("set2_consumer_scale", workflow="W4", family="set2_consumer",
                 title="Set-2 consumer unit-contract probe per normalization basis")


def _frac(mask) -> float:
    mask = np.asarray(mask)
    return float(mask.mean()) if mask.size else float("nan")


def measure(df: pd.DataFrame, cfg: dict, basis: str, calendar=None) -> dict:
    fp_cfg = {**cfg["feature_pipeline"], "normalization_basis": basis}
    out, _ = FeaturePipeline(df, cfg=fp_cfg, calendar=calendar).run()
    dual = dict(cfg["engine_runner"]["dual_engine"])
    rows = out.to_dict("records")
    n = len(rows)

    arms = {
        "legacy_regime": dual,
        "z_confirm_regime": {**dual, "regime_trend_confirmation": "ma_slope_z",
                             "regime_trend_strength_z_threshold": 1.5},
    }
    regimes = {k: {"trend": 0, "range": 0, "neutral": 0} for k in arms}
    for r in rows:
        for k, a in arms.items():
            regimes[k][er.detect_regime(r, a)] += 1
    regime_share = {k: {s: c / n for s, c in v.items()} for k, v in regimes.items()}

    bscore = np.array([er.breakout_engine(r, dual)["score"] for r in rows])

    vol = {}
    for gb in ("legacy_relative", "absolute"):
        gi = GateIntelligence({**cfg.get("gate_intelligence", {}), "gate_vol_atr_basis": gb})
        try:
            vs = np.array([gi._vol_score(r) for r in rows])
        except ValueError as exc:          # a basis the gate now refuses is reported, not crashed on
            vol[gb] = {"refused": str(exc)}
            continue
        vol[gb] = {"nonzero_frac": _frac(vs > 0), "mean": float(vs.mean()),
                   "pctl_5_25_50_75_95": [float(x) for x in np.percentile(vs, [5, 25, 50, 75, 95])],
                   "frac_ge_0.55": _frac(vs >= 0.55)}

    kernel = EmaMomentumKernel({"instrument": "XAUUSD"})
    ks = np.array([kernel.compute(r)["score"] for r in rows])
    mom = out["momentum_score"].to_numpy(np.float64)
    spr = out["ema_spread"].to_numpy(np.float64)
    return {
        "basis": basis,
        "rows": n,
        "median_abs_ema_spread": float(np.nanmedian(np.abs(spr))),
        "median_abs_momentum_score": float(np.nanmedian(np.abs(mom))),
        "tanh_saturated_gt_0.999": _frac(np.abs(np.tanh(mom)) > 0.999),
        "regime_share": regime_share,
        "breakout_score_pinned_1.0": _frac(bscore >= 1.0),
        "vol_score": vol,
        "kernel_score_std": float(ks.std()),
        "kernel_score_mean": float(ks.mean()),
        "kernel_pctl_5_25_50_75_95": [float(x) for x in np.percentile(ks, [5, 25, 50, 75, 95])],
    }


def body(run, data, args) -> dict:
    df = data.frame.head(args.rows) if args.rows else data.frame
    print(f"source={data.identity['spec']} rows={len(df)}")
    cfg = {k: get_prod_section(k) for k in ("feature_pipeline", "engine_runner", "gate_intelligence")}
    result = {"source": data.identity, "rows_in": len(df),
              "active_basis": cfg["feature_pipeline"]["normalization_basis"],
              "arms": [measure(df, cfg, b, calendar=data.calendar) for b in ("atr_relative", "atr_absolute")]}
    p = run.write_json(f"{args.label}.json", result)
    print(json.dumps(result, indent=2))
    print(f"wrote {p}")
    return {"rows_in": len(df), "arms": [a["basis"] for a in result["arms"]]}


def main(argv=None) -> int:
    parser = study_parser(SPEC, description=__doc__)
    parser.add_argument("--rows", type=int, default=0, help="first N rows only (0 = all)")
    parser.add_argument("--label", default="probe")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
