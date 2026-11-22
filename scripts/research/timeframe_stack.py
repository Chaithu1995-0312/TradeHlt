"""timeframe_stack.py - the five-timeframe bar and feature set (W1 D1 H4 H1 M15) of ONE study window.

Owner rulings 2026-11-20 (docs/implementation_plan/w4-timeframe-stack-linked-design-2026-11-20.md):
a study run covers ALL five timeframes, mandatory, no partial runs. This script is layer L0 (bars),
L1 (features) and L2 (the CRT engine on each timeframe, `research.study.stack_engine`) and L3 (the engine's
events walked as entries, `research.study.stack_walk`). A timeframe with no feature row, or whose engine cannot run, fails the
whole run and names the timeframe.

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
        from research.study.stack_engine import run_stack_engines
        from research.study.stack_walk import walk_stack
        from research.study.timeframe_stack import build_stack, lead_in_window, write_stack
        from runtime.backtest_v2 import CandleLoader

        instrument = (args.instrument or data.instrument).upper()
        window = backtest_window(run, data, default_window_cfg(instrument))
        candles = list(CandleLoader(window["path"], instrument).stream())
        print(f"[stack] {instrument}: window {window['first_utc']} .. {window['last_utc']} "
              f"({window['rows']} rows incl. {window['warmup_bars']} warmup)", flush=True)
        lead = lead_in_window(run, data, default_window_cfg(instrument))
        w1_candles = list(CandleLoader(lead["path"], instrument).stream()) if lead else None
        frames, stats = build_stack(candles, data.calendar, w1_candles=w1_candles)
        for rel in write_stack(run.dir, frames, stats):
            run.path(rel)
        for tf, st in stats.items():
            print(f"[stack] {tf:>3}: {st['candles']:>5} candles  {st['rows_with_features']:>5} with features  "
                  f"warmup {st['derived_warmup_rows']:>3}  {st['window_identity']['id']}", flush=True)
        parents = {tf: window["path"] for tf in frames}
        if lead:
            parents["W1"] = lead["path"]
        engines = run_stack_engines(run.dir, frames, parents, window["path"], instrument)
        for tf, res in engines.items():
            print(f"[stack] {tf:>3} engine: {res['bars']:>5} bars  {res['funnel']}", flush=True)
        walk = walk_stack(run.dir, engines, instrument)
        print(f"[stack] entry walk ({walk['contract_id_draft']}, draft): {walk['rows']} rows, units {walk['units']}", flush=True)
        for rel in walk["files"]:
            run.path(rel)
        for p in sorted(run.dir.rglob("*")):
            if p.is_file() and p.relative_to(run.dir).parts[0] in {"W1", "D1", "H4", "H1", "M15"}:
                run.path(p.relative_to(run.dir).as_posix())
        return {"instrument": instrument, "window": {k: window[k] for k in ("first_utc", "last_utc", "rows", "sha256")},
                "engine_funnel": {tf: res["funnel"] for tf, res in engines.items()},
                "entry_walk": {k: walk[k] for k in ("contract_id_draft", "rows", "units", "verdicts")},
                "timeframes": {tf: {k: st[k] for k in ("candles", "rows_with_features", "derived_warmup_rows",
                                                       "through_first_sweep", "lead_in_weeks", "first", "last")}
                               for tf, st in stats.items()}}

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
