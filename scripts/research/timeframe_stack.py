"""timeframe_stack.py - the five-timeframe bar and feature set (W1 D1 H4 H1 M15) of ONE study window.

Owner rulings 2026-11-20 (docs/implementation_plan/w4-timeframe-stack-linked-design-2026-11-20.md):
a study run covers ALL five timeframes, mandatory, no partial runs. This script is layer L0 (bars),
L1 (features) and L2 (the CRT engine on each timeframe, `research.study.stack_engine`) and L3 (the engine's
events walked as entries, `research.study.stack_walk`). A timeframe with no feature row, or whose engine cannot run, fails the
whole run and names the timeframe, except a D1 / W1 timeframe with no sweep in its whole history (owner ruling 2026-11-23):
it stays in the stack as PRESENT with status NO_SWEEP_IN_HISTORY and 0 entry units, its engine not run.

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
        from research.study.stack_run import run_stack_window

        return run_stack_window(run, data, (args.instrument or data.instrument).upper())["summary"]

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
