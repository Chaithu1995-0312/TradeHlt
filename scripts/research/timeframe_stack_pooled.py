"""timeframe_stack_pooled.py - option-B train/holdout for the five-timeframe stack (owner ruling 2026-11-23).

`--source` is always the HOLDOUT window (at most 3 months).

  Train (reads only the train runs; reserves the holdout window, never runs it):
    venv\Scripts\python.exe scripts\research\timeframe_stack_pooled.py --phase train ^
        --source corpus:data/mt5/XAUUSD_M15_2024-05-22_to_2026-11-20/XAUUSD_M15.csv@2026-08-21..2026-11-20 ^
        --train-runs results/studies/timeframe_stack/<run1> results/studies/timeframe_stack/<run2> ...

  Holdout (once per contract; claims first, then runs the stack on the holdout window and evaluates):
    venv\Scripts\python.exe scripts\research\timeframe_stack_pooled.py --phase holdout ^
        --source corpus:data/mt5/XAUUSD_M15_2024-05-22_to_2026-11-20/XAUUSD_M15.csv@2026-08-21..2026-11-20

Rule and guards: `research.study.stack_pooled`. Research only; no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

from research.study import StudyData, StudyRun, StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("timeframe_stack_pooled", workflow="W4",
                 title="Five-timeframe stack: pooled train windows + one-shot holdout (option B)")


def main(argv=None) -> int:
    parser = study_parser(SPEC, __doc__.splitlines()[0])
    parser.add_argument("--phase", required=True, choices=("train", "holdout"))
    parser.add_argument("--train-runs", nargs="+", default=None, help="train: COMPLETED timeframe_stack run folders")

    def body(run: StudyRun, data: StudyData, args) -> dict:
        from research.study import stack_pooled as sp

        w = data.identity["window"]
        start, end = date.fromisoformat(w["start"]), date.fromisoformat(w["end"])
        instrument = data.instrument.upper()
        if args.phase == "train":
            if not args.train_runs:
                raise sp.PooledContractError("--phase train needs --train-runs")
            res = sp.freeze_train(args.train_runs, start, end, instrument)
            fz = res["freeze"]
            run.path("train_freeze.json").write_text(json.dumps(fz, indent=2, default=str), encoding="utf-8")
            run.path("train_metrics.json").write_text(json.dumps(res["metrics"], indent=2, default=str), encoding="utf-8")
            print(f"[pooled] TRAIN FROZEN {fz['contract_id']}: rows {fz['train_rows']}, family {fz['family_size']}, "
                  f"survivors {len(fz['survivors'])}; holdout reserved {start}..{end}", flush=True)
            return {k: fz[k] for k in ("contract_id", "phase", "train_runs", "holdout_window", "train_rows",
                                       "family_size", "survivors", "train_verdicts", "train_rows_sha256")}
        if args.train_runs:
            raise sp.PooledContractError("--train-runs is for --phase train only")
        from research.study.stack_run import run_stack_window

        claimed = sp.claim_holdout(start, end, run.run_id)                    # before any holdout bar is walked
        print(f"[pooled] HOLDOUT CLAIMED {sp.CONTRACT_ID} {start}..{end} (one shot)", flush=True)
        stack = run_stack_window(run, data, instrument)
        res = sp.evaluate_holdout(claimed["freeze"], run.dir / "entry_walk" / "engines.json", instrument)
        run.path("holdout_metrics.json").write_text(json.dumps(res["metrics"], indent=2, default=str), encoding="utf-8")
        print(f"[pooled] HOLDOUT verdicts {res['verdicts']}", flush=True)
        return {"contract_id": sp.CONTRACT_ID, "phase": "HOLDOUT_SPENT", "claim": claimed["claim"],
                "holdout_rows": res["holdout_rows"], "verdicts": res["verdicts"], "stack": stack["summary"]}

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
