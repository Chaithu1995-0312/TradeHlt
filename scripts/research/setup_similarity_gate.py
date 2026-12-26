"""
setup_similarity_gate.py — measure the causal similar-setup gate on two backtest trades files.

Thin CLI over `src/research/setup_similarity/` (all logic lives there). Inputs are two runs of
the same config on the same corpus: the BASELINE run (session filter on, the engine as it is) and
the HARVEST run (session filter off, so every retest that reaches a trade is a labelled
candidate). Writes a JSON report; optionally copies it into MLflow (default store:
results/mlflow/mlflow.db, experiment tradehlt-setup-similarity).

USAGE:
  python scripts/research/setup_similarity_gate.py \
      --baseline results/full/base/XAUUSD_trades.csv --harvest results/full/harvest/XAUUSD_trades.csv \
      --account configs/research/accounts/account_d_stellar_2step_6k.json --policy firm_legal \
      --risk-usd 90 --out results/setup_similarity/report.json --mlflow

Exit codes: 0 report written, 1 bad input.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from research.setup_similarity.evaluate import (  # noqa: E402
    AccountReplay,
    evaluate,
    file_sha256,
    log_to_mlflow,
)
from research.setup_similarity.gate import DEFAULT_CONFIG_PATH, SimilarityConfig, load_candidates  # noqa: E402
from utils.console_safe import safe_print  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--baseline", required=True, help="trades CSV of the run with the session filter on")
    ap.add_argument("--harvest", required=True, help="trades CSV of the run with the session filter off")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    ap.add_argument("--account", default=None, help="account record JSON for the prop-firm replay")
    ap.add_argument("--policy", default="firm_legal")
    ap.add_argument("--risk-usd", type=float, default=None, help="$ risk per trade (required with --account)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mlflow", action="store_true", help="also copy the report into MLflow")
    ap.add_argument("--tracking-uri", default=None)
    ap.add_argument("--label", default=None)
    args = ap.parse_args(argv)

    raw = json.loads(Path(args.config).read_text(encoding="utf-8"))
    cfg = SimilarityConfig.from_dict(raw)
    try:
        base = load_candidates(args.baseline, cfg.features, session_ok_ids=set())
        base_open = {c.opened_at for c in base}
        harvest = load_candidates(args.harvest, cfg.features, session_ok_ids=base_open)
    except (KeyError, ValueError) as exc:
        safe_print(f"  [FAIL] {exc}")
        return 1
    if args.account and args.risk_usd is None:
        safe_print("  [FAIL] --risk-usd is required with --account")
        return 1
    acct = AccountReplay(args.account, args.policy, args.risk_usd) if args.account else None

    report = evaluate(base, harvest, cfg, acct=acct, draws=int(raw["random_baseline_draws"]),
                      seed=int(raw["random_seed"]), grid=raw.get("exploratory_grid"))
    report["inputs"] = {
        "baseline_csv": args.baseline, "baseline_sha256": file_sha256(args.baseline),
        "harvest_csv": args.harvest, "harvest_sha256": file_sha256(args.harvest),
        "config": args.config, "config_sha256": file_sha256(args.config),
        "account": args.account, "policy": args.policy if acct else None, "risk_usd": args.risk_usd,
        "harvest_in_baseline": sum(c.session_ok for c in harvest), "baseline_trades": len(base),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")

    for v in report["variants"] + report["preregistered"]:
        t, a, tw = v["trades"], v.get("account") or {}, v.get("account_twin") or {}
        safe_print(f"  {v['variant']:<32} n={t.get('n', 0):>3} meanR={t.get('mean_R', 0):+.3f} "
                   f"t={t.get('t')} pass={a.get('PASS')}/{a.get('starts')} twin={tw.get('PASS')}/{tw.get('starts')}"
                   + (f" p_random={v['random_baseline_scored'].get('p_random_ge')}" if "random_baseline_scored" in v else ""))
    if args.mlflow:
        from utils.mlflow_mirror import default_tracking_uri
        run_id = log_to_mlflow(report, tracking_uri=args.tracking_uri or default_tracking_uri(),
                               label=args.label or f"setup-similarity-{report['inputs']['harvest_sha256'][:8]}")
        safe_print(f"  MLflow parent run: {run_id}")
    safe_print(f"  Report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
