r"""fm_input_selection.py - FM walk-through step 3: which per-candle inputs separate better trades from worse.

Two phases, each one study run (at most 3 months of `--source`). Rule: `research.study.input_selection`.

  Inputs (once per option-B TRAIN window; --source is that window of a corpus that carries `spread`):
    venv\Scripts\python.exe scripts\research\fm_input_selection.py --phase inputs ^
        --source corpus:data/mt5/XAUUSD_M15_spread_20261124/XAUUSD_M15.csv@2024-11-21..2025-02-20 ^
        --train-run results/studies/timeframe_stack/20261122T202959Z-452fce --point 0.01

  Select (once; --source is the reserved holdout window and is NOT read, as in timeframe_stack_pooled):
    venv\Scripts\python.exe scripts\research\fm_input_selection.py --phase select ^
        --source corpus:data/mt5/XAUUSD_M15_spread_20261124/XAUUSD_M15.csv@2026-08-21..2026-11-20 ^
        --entry-set every_bar --input-runs results/studies/fm_input_selection/<run1> ...

  Combine (step 3b, inputs scored together; same --source rule as select):
    venv\Scripts\python.exe scripts\research\fm_input_selection.py --phase combine ^
        --source corpus:data/mt5/XAUUSD_M15_spread_20261124/XAUUSD_M15.csv@2026-08-21..2026-11-20 ^
        --entry-set crt --input-runs results/studies/fm_input_selection/<run1> ...

Inputs runs carry both entry sets (crt = the engine's entries, every_bar = the spaced control set).
Only train runs named in the stack contract's train freeze are accepted; the holdout is never touched.
Research only; no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

from research.study import StudyData, StudyRun, StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("fm_input_selection", workflow="W4",
                 title="FM walk-through step 3: per-candle inputs vs trade outcome on the stack train windows")


def _freeze() -> dict:
    from research.study import stack_pooled as sp
    path = sp.claim_dir() / sp.FREEZE_NAME
    if not path.exists():
        raise SystemExit(f"{path}: no train freeze; step 3 reads only frozen train windows")
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = study_parser(SPEC, __doc__.splitlines()[0])
    parser.add_argument("--phase", required=True, choices=("inputs", "select", "combine"))
    parser.add_argument("--entry-set", choices=("crt", "every_bar"),
                        help="select / combine: which entry set (each is its own BH family)")
    parser.add_argument("--train-run", help="inputs: one COMPLETED timeframe_stack train run folder")
    parser.add_argument("--point", type=float, help="inputs: FM-289 symbol point of the instrument")
    parser.add_argument("--input-runs", nargs="+", help="select: COMPLETED fm_input_selection inputs runs")

    def body(run: StudyRun, data: StudyData, args) -> dict:
        import pandas as pd

        from research.study import input_selection as isel
        from research.study import stack_pooled as sp
        from runtime.backtest_v2 import CandleLoader

        fz = _freeze()
        w = data.identity["window"]
        instrument = data.instrument.upper()
        if args.phase == "inputs":
            if not args.train_run or args.point is None or args.input_runs or args.entry_set:
                raise isel.InputSelectionError("--phase inputs needs --train-run and --point only")
            tr = Path(args.train_run)
            named = {Path(r["dir"]).as_posix(): r for r in fz["train_runs"]}
            if tr.as_posix() not in named:
                raise isel.InputSelectionError(f"{tr} is not a train run of {fz['contract_id']}'s freeze")
            rec = named[tr.as_posix()]
            if (rec["start"], rec["end"]) != (w["start"], w["end"]):
                raise isel.InputSelectionError(f"--source window {w['start']}..{w['end']} != train run window "
                                               f"{rec['start']}..{rec['end']}")
            if isel.BAR_SPREAD_COLUMN not in data.frame.columns:
                raise isel.InputSelectionError("--source corpus has no spread column (use the spread corpus version)")
            from datetime import date
            eng_path = tr / "entry_walk" / "engines.json"
            # V2: walk on into later train bars (all of the freeze's train runs), never past the cutoff
            cutoff = sp.train_cutoff(date.fromisoformat(fz["holdout_window"]["start"]))
            forward = sp.forward_candles([Path(r["dir"]) / "entry_walk" / "engines.json" for r in fz["train_runs"]],
                                         instrument, cutoff)
            loaded = sp.load_window_rows(eng_path, date.fromisoformat(rec["start"]), date.fromisoformat(rec["end"]),
                                         instrument, forward=forward)
            eng = json.loads(eng_path.read_text(encoding="utf-8"))
            from execution.primitives.costs import xau_measured_cost_model
            from research.study.stack_walk import geometry, horizons_for
            g, cost = geometry(), xau_measured_cost_model()
            d0, d1 = date.fromisoformat(rec["start"]), date.fromisoformat(rec["end"])
            rows_by_tf, every_bar = {}, {}
            for tf, (rows, bars) in loaded.items():
                ctrl, drops = isel.every_bar_rows(bars, d0, d1, g, cost, horizons_for(tf))
                every_bar[tf] = {"rows": len(ctrl), "drops": drops}
                rows_by_tf[tf] = (rows + ctrl, bars,
                                  list(CandleLoader(str(eng[tf]["bars_path"]), instrument, timeframe=tf).stream()))
            spread = data.frame[["timestamp", isel.BAR_SPREAD_COLUMN]].copy()
            spread["timestamp"] = pd.to_datetime(spread["timestamp"], utc=True).dt.tz_localize(None)
            table, report = isel.window_inputs(rows_by_tf, data.calendar, spread_frame=spread, point=args.point)
            table["window"] = f"{rec['start']}..{rec['end']}"
            table.to_csv(run.path("inputs.csv"), index=False)
            cands, excluded = isel.candidate_inputs()
            report.update({"train_run": tr.as_posix(), "window": rec, "point": args.point,
                           "contract_id": fz["contract_id"], "walk_rule": fz.get("walk_rule"),
                           "every_bar_entries": every_bar,
                           "candidates": [c.__dict__ for c in cands], "excluded": excluded})
            run.path("inputs_report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
            for tf, st in report["timeframes"].items():
                print(f"[inputs] {tf:>3}: {st['status']:<20} rows {st['rows']:>6} (every-bar "
                      f"{every_bar[tf]['rows']:>5})  measured {st.get('measured', 0)}", flush=True)
            return {"phase": "INPUTS", "window": rec, "rows": int(len(table)),
                    "timeframes": {tf: {k: v for k, v in st.items() if k != "columns"}
                                   for tf, st in report["timeframes"].items()}}
        if not args.input_runs or args.train_run or not args.entry_set:
            raise isel.InputSelectionError(f"--phase {args.phase} needs --input-runs and --entry-set only")
        if (w["start"], w["end"]) != (fz["holdout_window"]["start"], fz["holdout_window"]["end"]):
            raise isel.InputSelectionError("--source must be the freeze's reserved holdout window (it is not read)")
        parts, windows = [], set()
        for d in args.input_runs:
            rep = json.loads((Path(d) / "inputs_report.json").read_text(encoding="utf-8"))
            key = f"{rep['window']['start']}..{rep['window']['end']}"
            if key in windows:
                raise isel.InputSelectionError(f"window {key} given twice")
            windows.add(key)
            parts.append(pd.read_csv(Path(d) / "inputs.csv", parse_dates=["entry_ts"]))
        want = {f"{r['start']}..{r['end']}" for r in fz["train_runs"]}
        if windows != want:
            raise isel.InputSelectionError(f"inputs runs cover {sorted(windows)}, train freeze has {sorted(want)}")
        pooled = isel.entry_set(pd.concat(parts, ignore_index=True), args.entry_set)
        cands, excluded = isel.candidate_inputs()
        fm_ids = [c.fm_id for c in cands if c.fm_id in pooled.columns]
        if args.phase == "combine":
            scored, tests, summary = isel.combine(pooled, fm_ids)
            keep = isel.CELL + ["window", "entry_ts", "y_net", "y_gross", "cost_r"] + \
                [f"score_{m}" for m in isel.MODELS]
            scored[keep].to_csv(run.path("scores.csv"), index=False)
            tests.to_csv(run.path("combine_tests.csv"), index=False)
            summary.update({"entry_set": args.entry_set, "inputs": fm_ids, "train_windows": sorted(windows),
                            "pooled_rows": {tf: int((pooled["timeframe"] == tf).sum()) for tf in isel.STACK},
                            "economic_claims_allowed": False})
            run.path("combination.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
            for k, v in summary["spearman"].items():
                print(f"[combine] {k:<16} n {v['n']:>6}  spearman {v['spearman']:+.4f}", flush=True)
            print(f"[combine] family {summary['family_size']}  survivors {summary['survivors']}", flush=True)
            return summary
        tests, summary = isel.select(pooled, fm_ids)
        summary["entry_set"] = args.entry_set
        tests.to_csv(run.path("tests.csv"), index=False)
        summary.update({"candidates": len(cands), "measured_somewhere": len(fm_ids),
                        "never_measured": [c.fm_id for c in cands if c.fm_id not in pooled.columns],
                        "excluded": excluded, "train_windows": sorted(windows),
                        "pooled_rows": {tf: int((pooled["timeframe"] == tf).sum()) for tf in isel.STACK},
                        "economic_claims_allowed": False})
        run.path("selection.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
        print(f"[select] family {summary['family_size']}  survivors {summary['survivors']}  "
              f"inputs with a survivor {len(summary.get('inputs_with_a_survivor', []))}", flush=True)
        return summary

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
