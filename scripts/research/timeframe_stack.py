"""timeframe_stack.py - the five-timeframe bar and feature set (W1 D1 H4 H1 M15) of ONE study window.

Owner rulings 2026-11-20 (docs/implementation_plan/w4-timeframe-stack-linked-design-2026-11-20.md):
a study run covers ALL five timeframes, mandatory, no partial runs. This script is layer L0 (bars)
and L1 (features) of that design; the engine run per timeframe (L2) and the entry walk (L3) are
later slices. A timeframe with no feature row fails the whole run and names the timeframe.

    venv\Scripts\python.exe scripts\research\timeframe_stack.py ^
        --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30 --instrument XAUUSD

Research only; no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

from research.study import StudyData, StudyRun, StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("timeframe_stack", workflow="W4", title="Five-timeframe bar and feature stack (W1 D1 H4 H1 M15)")


def main(argv=None) -> int:
    parser = study_parser(SPEC, __doc__.splitlines()[0])
    parser.add_argument("--instrument", default=None, help="instrument (default the source's instrument)")

    def body(run: StudyRun, data: StudyData, args) -> dict:
        from research.study.backtest import backtest_window, default_window_cfg
        from research.study.timeframe_stack import build_stack, lead_in_candles, write_stack
        from runtime.backtest_v2 import CandleLoader

        instrument = (args.instrument or data.instrument).upper()
        window = backtest_window(run, data, default_window_cfg(instrument))
        candles = list(CandleLoader(window["path"], instrument).stream())
        print(f"[stack] {instrument}: window {window['first_utc']} .. {window['last_utc']} "
              f"({window['rows']} rows incl. {window['warmup_bars']} warmup)", flush=True)
        w1_candles = lead_in_candles(run, data, default_window_cfg(instrument))
        frames, stats = build_stack(candles, data.calendar, w1_candles=w1_candles)
        for rel in write_stack(run.dir, frames, stats):
            run.path(rel)
        for tf, st in stats.items():
            print(f"[stack] {tf:>3}: {st['candles']:>5} candles  {st['rows_with_features']:>5} with features  "
                  f"warmup {st['derived_warmup_rows']:>3}  {st['window_identity']['id']}", flush=True)
        return {"instrument": instrument, "window": {k: window[k] for k in ("first_utc", "last_utc", "rows", "sha256")},
                "timeframes": {tf: {k: st[k] for k in ("candles", "rows_with_features", "derived_warmup_rows",
                                                       "through_first_sweep", "lead_in_weeks", "first", "last")}
                               for tf, st in stats.items()}}

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
