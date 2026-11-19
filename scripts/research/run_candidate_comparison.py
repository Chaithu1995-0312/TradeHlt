"""run_candidate_comparison.py -- thin CLI over research.candidate_comparison.run.

Research/diagnostic only: gross R, no cost, no authority (§6.5).

    venv\\Scripts\\python.exe scripts\\research\\run_candidate_comparison.py ^
        --csv data/mt5/W2026-08-07_to_2026-11-07_IST/XAUUSD_M15.csv --instrument XAUUSD ^
        --registry v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--instrument", default="XAUUSD")
    ap.add_argument("--timeframe", default="M15")
    ap.add_argument("--registry", default=None, help="registry version; default = ACTIVE_VERSION")
    ap.add_argument("--out-root", default=None)
    a = ap.parse_args(argv)
    from research.candidate_comparison.run import run

    run_dir, manifest, summary = run(Path(a.csv), instrument=a.instrument, timeframe=a.timeframe,
                                     registry=a.registry,
                                     out_root=Path(a.out_root) if a.out_root else None)
    print(f"run_dir={run_dir}")
    print(f"rows={manifest['rows']} atr_parity={manifest['atr_parity_max_abs_diff_vs_true_range_sma']}")
    for k, v in summary.items():
        print(k, v["n"], v["barrier_counts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
