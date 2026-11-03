"""One backtest arm on a gold slice: active config + optional CRTConfig / BacktestConfig overrides.

argv: <csv> <out_dir> <json overrides or '{}'>   (gate OFF arm: set BACKTEST_ENGINE_GATE=0 in env)
Overrides: CRTConfig fields at the top level; BacktestConfig fields under "__bt" (set on the
config object after from_prod_config, exactly as backtest_v2's CLI sets --htf / --no-gap-reset).
Prints a one-line JSON result incl. every booked trade (direction, exit, R net, INR net).
"""
import csv as _csv
import json
import sys
from pathlib import Path

sys.path.insert(0, r"D:\Tradelatest\src")
from config_layer.production_config import PROD_VERSION  # noqa: E402
from config_layer.config_builder import ConfigBuilder  # noqa: E402
from runtime import backtest_v2 as bt  # noqa: E402

csv, out, ov = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
bt_ov = ov.pop("__bt", {})
instr, pip = bt._resolve_single_instrument(Path(csv), "XAUUSD")
crt = bt.load_prod_config_from_registry(PROD_VERSION, instr)
if ov:
    crt = ConfigBuilder.from_existing(instr, crt, extra_overrides=ov)
cfg = bt.BacktestConfig.from_prod_config(instrument=instr, pip_size=pip, crt_config=crt,
                                         scorer_mode="calibrated", allow_router_crt_config=False,
                                         strategy_id="")
for k, v in bt_ov.items():
    if not hasattr(cfg, k):
        raise SystemExit(f"BacktestConfig has no field {k}")
    setattr(cfg, k, v)
if not bt._preflight_dataset(csv, cfg.instrument, bt.bt_log):
    raise SystemExit("dataset rejected")
loader = bt.CandleLoader(csv, cfg.instrument)
bt._validate_htf_clock(cfg, loader.filepath, bt.bt_log)
runner = bt.BacktestRunner(cfg, csv_path=csv, overrides={"sweep": json.dumps({**ov, "__bt": bt_ov})})
m = runner.run(loader.stream(), loader.count(), out)
d = m.to_dict()
trades = []
for f in Path(out).rglob("*_trades.csv"):
    for r in _csv.DictReader(open(f, encoding="utf-8")):
        first_two = dict(list(r.items())[:2])   # trade id + entry time columns
        trades.append(first_two | {k: r.get(k) for k in (
            "direction", "exit_reason", "pnl_rr_net", "pnl_inr_net", "pnl_rr_after_tax")})
print("RESULT " + json.dumps({**{k: d.get(k) for k in (
    "approved_trades", "rejected_trades", "win_rate", "total_pnl_rr_net", "tp2_hits",
    "trades_per_month", "rejection_reasons", "funnel_counts", "total_setups")},
    "applied_bt": {k: getattr(cfg, k) for k in bt_ov}, "trades": trades}, default=str))
