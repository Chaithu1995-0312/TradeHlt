r"""stack_staged.py - staged stack search: window split, null-calibrated pass bars, payout goal on account D.

Rule: `research.study.stack_staged`. Design: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md
§10 (owner 2026-11-25: staged with window split + null-calibrated). Reads the seven `stack_search` frames
runs of the train freeze; --source is the freeze's reserved holdout window and is NOT read:

    venv\Scripts\python.exe scripts\research\stack_staged.py ^
        --source corpus:data/mt5/XAUUSD_M15_spread_20261124/XAUUSD_M15.csv@2026-08-21..2026-11-20 ^
        --frames-runs results/studies/stack_search/<run1> ...

Research only; no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

from research.study import StudyData, StudyRun, StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("stack_staged", workflow="W4",
                 title="Staged stack search (window split, null-calibrated pass bars), payout goal on account D")


def _grid_script():
    """The full-grid script's train-freeze and account checks (one definition, reused)."""
    spec = importlib.util.spec_from_file_location("_stack_search_script", Path(__file__).with_name("stack_search.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    parser = study_parser(SPEC, __doc__.splitlines()[0])
    parser.add_argument("--frames-runs", nargs="+", required=True, help="COMPLETED stack_search frames runs")

    def body(run: StudyRun, data: StudyData, args) -> dict:
        import pandas as pd

        from research.state_entry.evaluate import N_MIN
        from research.study import fm_roles
        from research.study import stack_search as ss
        from research.study import stack_staged as st

        grid = _grid_script()
        roles = fm_roles.require_approved(fm_roles.load())
        fz = grid._freeze()
        w = data.identity["window"]
        if (w["start"], w["end"]) != (fz["holdout_window"]["start"], fz["holdout_window"]["end"]):
            raise ss.StackSearchError("--source must be the freeze's reserved holdout window (it is not read)")
        windows, keys = [], []
        for d in args.frames_runs:
            rep = json.loads((Path(d) / "frames_report.json").read_text(encoding="utf-8"))
            key = f"{rep['window']['start']}..{rep['window']['end']}"
            if key in keys:
                raise ss.StackSearchError(f"window {key} given twice")
            keys.append(key)
            windows.append({n: pd.read_parquet(Path(d) / f"{n}.parquet") for n in rep["files"]})
        want = {f"{r['start']}..{r['end']}" for r in fz["train_runs"]}
        if set(keys) != want:
            raise ss.StackSearchError(f"frames runs cover {sorted(keys)}, train freeze has {sorted(want)}")
        order = sorted(range(len(keys)), key=lambda i: keys[i])
        windows, keys = [windows[i] for i in order], [keys[i] for i in order]
        firm, pay, lim = grid._account()
        out = st.staged(windows, roles, firm=firm, pay=pay, own_daily_cap_usd=lim["own_daily_cap_usd"],
                        stop_budget_usd=lim["stop_budget_usd"], n_min=N_MIN)
        out["stages"].to_csv(run.path("stages.csv"), index=False)
        out["final"].to_csv(run.path("final.csv"), index=False)
        out["payout"].to_csv(run.path("payout.csv"), index=False)
        summary = out["summary"]
        summary.update({"train_windows": keys,
                        "stage_window_dates": {s: [keys[k] for k in st.STAGE_WINDOWS[s]] for s in st.STAGES},
                        "horizon": ss.HORIZON, "roles_approved": roles["approved"],
                        "account": {"id": "D", "own_daily_cap_usd": lim["own_daily_cap_usd"],
                                    "stop_budget_usd": lim["stop_budget_usd"]},
                        "economic_claims_allowed": False})
        run.path("staged_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
        print(f"[staged] final passes: {summary['final']}", flush=True)
        return summary

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
