"""Four-engine numerics: replay the 7 M15 train-window backtests recording the gate, then score the pool.

Part 1: the gate's real inputs and outputs on every candidate it saw (consensus included).
Part 2: the four engines on every M15 pool entry (engine_exit_pool.csv, engine stop). No strategy consensus
        there (it is a stateful per-candidate input), so Part 2 judges the single scores and a no-consensus fusion.
Run from the repository root: venv\\Scripts\\python.exe userinvestigation\\backtest_audit_20261125\\engine_numerics.py <scratch dir>
Research only; places no orders.
"""
import json
import sys
from datetime import timezone
from pathlib import Path

sys.path.insert(0, "src")
import numpy as np
import pandas as pd

import config_layer.production_config as pc
import core.engine_runner as er_mod
import runtime.backtest_v2 as bt
from features.feature_schema import CANONICAL_FEATURES
from research.bar_pipeline.config_scope import registry_version
from research.study.stack_engine import overrides_for, run_engine

OUT = Path(__file__).resolve().parent
SCRATCH = Path(sys.argv[1]).resolve()
FZ = json.load(open("results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json"))

calls, runners, features = [], [], {}
_orig_er_run = er_mod.EngineRunner.run
_orig_bt_run = bt.BacktestRunner.run


def _er_run(self, input_data, context, *a, **k):
    seen = {}
    original = self.fusion.compute

    def spy(engine_results, *fa, **fk):
        out = original(engine_results, *fa, **fk)
        seen["engines"] = {n: float(v.get("score", float("nan"))) for n, v in engine_results.items()}
        seen["regime"] = fk.get("regime")
        seen["final"] = float(out.get("final_score", float("nan")))
        return out

    self.fusion.compute = spy
    try:
        result = _orig_er_run(self, input_data, context, *a, **k)
    finally:
        self.fusion.compute = original
    calls.append({"ts": str(input_data.get("timestamp")), "direction": input_data.get("direction"),
                  "decision": result.get("decision") or result.get("status"), "reason": result.get("reason"), **seen})
    return result


def _bt_run(self, *a, **k):
    runners.append(self)
    return _orig_bt_run(self, *a, **k)


er_mod.EngineRunner.run = _er_run
bt.BacktestRunner.run = _bt_run

for i, run in enumerate(FZ["train_runs"]):
    bars = json.loads((Path(run["dir"]) / "entry_walk" / "engines.json").read_text(encoding="utf-8"))["M15"]["bars_path"]
    res = run_engine("M15", Path(bars), SCRATCH / f"w{i}", "XAUUSD")
    r = runners[-1]
    for key, idx in r.feature_ts_to_idx.items():
        features[(i, key)] = r.feature_vectors[idx].tolist()
    print("window", i, "trades", res["funnel"].get("trades", res["funnel"]), flush=True)

er_mod.EngineRunner.run = _orig_er_run
bt.BacktestRunner.run = _orig_bt_run
(OUT / "engine_gate_calls.json").write_text(json.dumps(calls, indent=2, default=str), encoding="utf-8")

# ── Part 2: score every pool entry ─────────────────────────────────────────
pool = pd.read_csv(OUT / "engine_exit_pool.csv")
pool = pool[(pool.tf == "M15") & (pool.stop == "engine")].reset_index(drop=True)
bars_by_window = {}
for i, run in enumerate(FZ["train_runs"]):
    path = json.loads((Path(run["dir"]) / "entry_walk" / "engines.json").read_text(encoding="utf-8"))["M15"]["bars_path"]
    for c in bt.CandleLoader(path, "XAUUSD", timeframe="M15").stream():
        bars_by_window[(i, c.timestamp.strftime("%Y-%m-%d %H:%M:%S"))] = c

rows, missing = [], 0
with registry_version(None) as version, pc.config_overrides(version, overrides_for("M15", SCRATCH / "score")):
    cfg = dict(pc.get_prod_section("engine_runner"))
    cfg.setdefault("fusion_engine", dict(pc.get_prod_section("fusion_engine")))
    for key, value in dict(pc.get_prod_section("decision_engine")).items():
        cfg.setdefault(key, value)
    cfg["instrument"] = "XAUUSD"
    runner = er_mod.EngineRunner(cfg)
    spy_calls_before = len(calls)
    er_mod.EngineRunner.run = _er_run
    for _, p in pool.iterrows():
        key = (int(p.window), pd.Timestamp(p.entry_ts).tz_convert(None).strftime("%Y-%m-%d %H:%M:%S"))
        if key not in features or key not in bars_by_window:
            missing += 1
            continue
        candle = bars_by_window[key]
        fmap = dict(zip(CANONICAL_FEATURES, features[key]))
        sign = 1 if p.direction == "long" else -1
        fmap.update(close=candle.close, high=candle.high, low=candle.low, open=candle.open, volume=candle.volume,
                    atr=fmap["atr_relative"] * candle.close, timestamp=str(candle.timestamp),
                    _data_integrity="real", direction=sign, signal_dir=sign, trade_direction=sign)
        runner.run(fmap, context={"instrument": "XAUUSD", "timeframe": "M15"})
        last = calls[-1]
        e = last.get("engines", {})
        rows.append({"window": p.window, "day": p.day, "kind": p.kind, "net": p.net,
                     "crt": e.get("crt"), "ema_kernel": e.get("ema_momentum_kernel"),
                     "zone": e.get("feature_cluster_similarity"), "candle": e.get("candle_commitment"),
                     "regime": last.get("regime"), "fused": last.get("final"),
                     "decision": last["decision"], "reason": last["reason"]})
    er_mod.EngineRunner.run = _orig_er_run
    d_cfg = pc.get_prod_section("decision_engine")
    pd.DataFrame(rows).to_csv(OUT / "engine_scores_pool.csv", index=False)
print("gate calls in replay", spy_calls_before, "| pool rows scored", len(rows), "| missing", missing)
