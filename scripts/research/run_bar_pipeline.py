"""run_bar_pipeline.py — thin CLI over `research.bar_pipeline.run.run_pipeline`.

Candles -> features -> states (resolver + CRT engine) -> H1/H4/D1 layer -> fixed-RR oracle,
written to results/bar_pipeline/<instrument>_<tf>_<utc>/. Research only (CLAUDE.md 6.5).

Usage (MT5 BTCUSD pool under the non-promoted BTCUSD shadow registry):
    python scripts/research/run_bar_pipeline.py \
        --csv data/research/btc_mt5_pool_20261014/BTCUSD_M15.csv --instrument BTCUSD \
        --registry v2_htfcrt_btcusd_shadow_2026_10
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from research.bar_pipeline.fixed_rr import FixedRRSpec  # noqa: E402
from research.bar_pipeline.run import run_pipeline  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--csv", required=True)
    ap.add_argument("--instrument", required=True)
    ap.add_argument("--timeframe", default="M15")
    ap.add_argument("--registry", default=None,
                    help="registry version to run under (default: ACTIVE_VERSION); never changes the pointer")
    ap.add_argument("--out-root", default=None)
    ap.add_argument("--no-engine-trace", action="store_true",
                    help="skip the CRT backtest; engine_state_after becomes NOT_JOINED")
    ap.add_argument("--targets", default="1.5,3,5", help="fixed-RR target multiples")
    ap.add_argument("--stop-buffer-atr", type=float, default=0.2)
    ap.add_argument("--signal-rules", default="H1,H4", help="HTF frames that emit signal candles")
    args = ap.parse_args(argv)

    spec = FixedRRSpec(
        targets=tuple(float(x) for x in args.targets.split(",")),
        stop_buffer_atr=args.stop_buffer_atr,
        rules=tuple(r.strip().upper() for r in args.signal_rules.split(",")),
    )
    run_dir, manifest = run_pipeline(
        Path(args.csv), instrument=args.instrument, timeframe=args.timeframe,
        registry=args.registry, out_root=Path(args.out_root) if args.out_root else None,
        engine_trace=not args.no_engine_trace, spec=spec,
    )
    print(f"\n  run dir     : {run_dir}")
    print(f"  bar matrix  : {manifest['bar_matrix'].get('rows_emitted')} rows "
          f"(trace join {manifest['bar_matrix'].get('trace_join_status')})")
    print(f"  fixed RR    : {manifest['fixed_rr'].get('status_counts')} "
          f"twin disagreements={manifest['fixed_rr'].get('twin_disagreements')}")
    for w in manifest["warnings"]:
        print(f"  WARNING     : {w}")
    return 0


if __name__ == "__main__":
    # Study envelope: `--source corpus:<path>@YYYY-MM-DD..YYYY-MM-DD` (at most 3 months) is cut into one
    # window under data/study_windows/ (this pipeline admits its input through corpus_store.load, which
    # needs a data/ path) and main() runs on it through --csv; the pipeline output goes under the run folder.
    from research.study import StudySpec
    from research.study.backtest import run_legacy_backtest_script

    SPEC = StudySpec("run_bar_pipeline", workflow="W4", title="Bar pipeline: features, states, HTF layer, fixed-RR oracle")
    raise SystemExit(run_legacy_backtest_script(SPEC, main, output_flag="--out-root", strict_corpus=True))
