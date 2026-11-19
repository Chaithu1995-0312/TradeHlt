"""Owner-run XAUUSD evidence for L-D; no BTC clock-gate bypass.

Run explicitly with --run-measurement. Numeric parity tolerance is ZERO because
the batch reference delegates the registered SEM-017 authority unchanged.
"""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from execution.primitives.costs import CostModel
from execution.primitives.multi_tp_walk import multi_tp_walk
from research.trade_trace import BarrierSpec, barrier_reference, write_trace

ROOT = Path(__file__).resolve().parents[2]


def slice_candles():
    from runtime.backtest_v2 import CandleLoader
    loader = CandleLoader(str(ROOT / "data/mt5/XAUUSD_M15.csv"), "XAUUSD")
    candles = [b for i, b in enumerate(loader.stream())
               if i >= 8624 and str(b.timestamp) < "2024-12-01"]
    assert candles, "authorized real slice must be present"
    print("REAL_SOURCE", loader.filepath, "rows", len(candles),
          "corpus_sha256", loader.corpus.sha256)
    return loader, candles


@pytest.mark.measurement
def test_real_slice_exact_kernel_parity():
    _, candles = slice_candles()
    x = np.array([[b.open, b.high, b.low, b.close] for b in candles])
    # Fixed test geometry, declared before measurement; not a trading hypothesis,
    # recommendation or a new registered production-level formula.
    obs = np.arange(len(x), dtype=int)
    specs = [BarrierSpec("real_close", "SEM-017", "signal_close", "bars", .5, .5,
                         "production", "ledger_blend", "mark_to_close"),
             BarrierSpec("real_open", "SEM-017", "next_open", "bars", 0., None,
                         "observable_only", "ledger_blend", "mark_to_close")]
    levels = np.empty((2, len(obs), 2, 3))
    ends = np.tile(obs + 32, (2, 1))
    for p, s in enumerate(specs):
        for n, origin in enumerate(obs):
            entry = x[origin, 3] if p == 0 or origin + 1 == len(x) else x[origin + 1, 0]
            levels[p, n, 0] = (entry - 5, entry + 5, entry + 10)
            levels[p, n, 1] = (entry + 5, entry - 5, entry - 10)
    batch = barrier_reference(x, specs, levels, ends, registered_geometry_ids={"SEM-017"},
                              cost_model=CostModel(round_trip_bps=0),
                              nights_held=np.zeros((2, len(obs), 2), dtype=int))
    bars = [SimpleNamespace(open=b.open, high=b.high, low=b.low, close=b.close, index=i)
            for i, b in enumerate(candles)]
    compared = 0
    for p, s in enumerate(specs):
        for n, origin in enumerate(obs):
            if p == 1 and origin + 1 == len(x):
                assert (batch.status[p, n] == "ENTRY_UNAVAILABLE").all()
                continue
            entry = x[origin, 3] if p == 0 else x[origin + 1, 0]
            for side, direction in enumerate(("long", "short")):
                expected = multi_tp_walk(
                    entry, direction, *levels[p, n, side], bars[origin + 1:origin + 33],
                    entry_index=int(origin), max_forward=32, partial_fraction=s.partial_fraction,
                    trail_fraction=s.trail_fraction, tie_break=s.tie_break)
                assert batch.outcomes[p, n, side] == expected
                compared += 1
    print("REAL_PARITY", compared, "outcomes; tolerance=0; max_abs_difference=0")


@pytest.mark.measurement
def test_real_backtest_export_is_observation_only(tmp_path):
    from config_layer.production_config import load_prod_config_from_registry, PROD_VERSION
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner
    from features.feature_pipeline import FeaturePipeline

    loader, candles = slice_candles()
    crt = load_prod_config_from_registry(PROD_VERSION, "XAUUSD")
    cfg = BacktestConfig.from_prod_config(
        "XAUUSD", .01, crt, scorer_mode="calibrated", allow_router_crt_config=False,
        strategy_id="")
    # Real admitted corpus for features, authorized bounded slice for engine replay.
    frame = loader.corpus.frame().iloc[8624:8624 + len(candles)].copy()
    frame.columns = [str(c).strip().lower() for c in frame.columns]
    enriched, vectors = FeaturePipeline(frame, calendar=loader.corpus.calendar,
                                        timeframe=cfg.timeframe).run()
    import pandas as pd
    mapping = {ts.strftime("%Y-%m-%d %H:%M:%S"): i
               for i, ts in enumerate(pd.to_datetime(enriched["timestamp"]))}
    extras = {name: enriched[name].to_numpy() if name in enriched else None
              for name in ("displacement_flag", "retest_flag", "rsi_state")}
    runner = BacktestRunner(cfg, csv_path=loader.filepath,
                            prebuilt_features=(vectors, mapping, extras))
    runner.run(iter(candles), len(candles), output_dir=str(tmp_path / "run"))
    manifests = list((tmp_path / "run").rglob("run_manifest.json"))
    assert len(manifests) == 1
    directory = manifests[0].parent
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in directory.iterdir() if p.is_file()}
    rows = write_trace(directory, tmp_path / "trace.jsonl")
    assert all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p, h in before.items())
    assert rows, "slice must exercise a real trade; empty export is not sufficient proof"
    assert all(r.identity_status == "UNVERIFIED" for r in rows)
    print("REAL_WRITER", len(rows), "trades; original artifact hashes unchanged", str(directory))
