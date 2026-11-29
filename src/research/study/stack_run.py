"""stack_run: one study window through the whole five-timeframe stack (L0 bars/features, L2 engine, L3 walk).

The body of `scripts/research/timeframe_stack.py`, shared with `scripts/research/timeframe_stack_pooled.py`
(the option-B holdout phase runs its window through exactly this). Prints the same progress lines.
"""
from __future__ import annotations

from research.study.timeframe_stack import STACK


def run_stack_window(run, data, instrument: str) -> dict:
    """Window -> stack -> engine on every timeframe -> entry walk. Returns {summary, engines, walk, window}."""
    from research.study.backtest import backtest_window, default_window_cfg
    from research.study.stack_engine import run_stack_engines
    from research.study.stack_walk import walk_stack
    from research.study.timeframe_stack import LEAD_IN_WEEKS, build_stack, lead_in_window, write_stack
    from runtime.backtest_v2 import CandleLoader

    window = backtest_window(run, data, default_window_cfg(instrument))
    candles = list(CandleLoader(window["path"], instrument).stream())
    print(f"[stack] {instrument}: window {window['first_utc']} .. {window['last_utc']} "
          f"({window['rows']} rows incl. {window['warmup_bars']} warmup)", flush=True)
    leads = {tf: lead_in_window(run, data, default_window_cfg(instrument), weeks, tf)
             for tf, weeks in LEAD_IN_WEEKS.items()}
    leads = {tf: cut for tf, cut in leads.items() if cut}
    lead_candles = {tf: list(CandleLoader(cut["path"], instrument).stream()) for tf, cut in leads.items()}
    frames, stats = build_stack(candles, data.calendar, lead_candles=lead_candles)
    for rel in write_stack(run.dir, frames, stats):
        run.path(rel)
    for tf, st in stats.items():
        print(f"[stack] {tf:>3}: {st['candles']:>5} candles  {st['rows_with_features']:>5} with features  "
              f"warmup {st['derived_warmup_rows']:>3}  {st['window_identity']['id']}", flush=True)
    parents = {tf: window["path"] for tf in frames}
    for tf, cut in leads.items():
        parents[tf] = cut["path"]
    no_sweep = frozenset(tf for tf, st in stats.items() if st["status"] != "OK")
    engines = run_stack_engines(run.dir, frames, parents, window["path"], instrument, no_sweep=no_sweep)
    for tf, res in engines.items():
        print(f"[stack] {tf:>3} engine: {res['bars']:>5} bars  {res['status']}  {res['funnel']}", flush=True)
    walk = walk_stack(run.dir, engines, instrument)
    print(f"[stack] entry walk ({walk['contract_id_draft']}, draft): {walk['rows']} rows, units {walk['units']}",
          flush=True)
    for rel in walk["files"]:
        run.path(rel)
    for p in sorted(run.dir.rglob("*")):
        if p.is_file() and p.relative_to(run.dir).parts[0] in set(STACK):
            run.path(p.relative_to(run.dir).as_posix())
    summary = {"instrument": instrument, "window": {k: window[k] for k in ("first_utc", "last_utc", "rows", "sha256")},
               "engine_funnel": {tf: res["funnel"] for tf, res in engines.items()},
               "timeframe_status": {tf: res["status"] for tf, res in engines.items()},
               "entry_walk": {k: walk[k] for k in ("contract_id_draft", "rows", "units", "verdicts")},
               "timeframes": {tf: {k: st[k] for k in ("candles", "rows_with_features", "status", "derived_warmup_rows",
                                                      "through_first_sweep", "lead_in_weeks", "first", "last")}
                              for tf, st in stats.items()}}
    return {"summary": summary, "engines": engines, "walk": walk, "window": window}
