r"""stack_search.py - full-grid strategy search over the timeframe stack (context -> setup -> trigger), payout goal.

Rule: `research.study.stack_search`. Design: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md
(owner: decisions approved, role list approved, FULL GRID, 2026-11-24/25). Two phases, each one study run
(at most 3 months of `--source`).

  Frames (once per option-B TRAIN window; --source is that window of the spread corpus version):
    venv\Scripts\python.exe scripts\research\stack_search.py --phase frames ^
        --source corpus:data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv@2024-11-21..2025-02-20 ^
        --train-run results/studies/timeframe_stack/20261122T202959Z-452fce --point 0.01

  Search (once; --source is the freeze's reserved holdout window and is NOT read):
    venv\Scripts\python.exe scripts\research\stack_search.py --phase search ^
        --source corpus:data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv@2026-08-21..2026-11-20 ^
        --frames-runs results/studies/stack_search/<run1> ...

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

SPEC = StudySpec("stack_search", workflow="W4",
                 title="Full-grid stack strategy search (context/setup/trigger FM roles), payout goal on account D")
ACCOUNT_RECORD = _ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json"


def _freeze() -> dict:
    from research.study import stack_pooled as sp
    path = sp.claim_dir() / sp.FREEZE_NAME
    if not path.exists():
        raise SystemExit(f"{path}: no train freeze; the search reads only frozen train windows")
    return json.loads(path.read_text(encoding="utf-8"))


def _account():
    """Firm rules + own limits of the ACTIVE account (must be D) and the payout rules of D's record."""
    from config_layer.production_config import get_prod_section
    from core.firm_rules import FirmRules, PayoutRules, account_limits_usd

    lim = account_limits_usd(get_prod_section("capital_management"), get_prod_section("ultron_risk_gate"),
                             consumer="stack_search")
    if lim is None or lim["account_id"] != "D":
        raise SystemExit("stack_search: the active account must be D with firm rules")
    rec = json.loads(ACCOUNT_RECORD.read_text(encoding="utf-8"))
    rec_firm = FirmRules.from_account(rec, account_id="D", consumer="stack_search")
    firm = lim["firm"]
    for k in ("initial_balance_usd", "profit_target_usd", "daily_loss_limit_usd", "max_loss_usd",
              "min_trading_days", "reward_share_fraction", "day_calendar"):
        if getattr(firm, k) != getattr(rec_firm, k):
            raise SystemExit(f"stack_search: active account D and {ACCOUNT_RECORD.name} disagree on {k}")
    return firm, PayoutRules.from_account_record(rec, firm, consumer="stack_search"), lim


def main(argv=None) -> int:
    parser = study_parser(SPEC, __doc__.splitlines()[0])
    parser.add_argument("--phase", required=True, choices=("frames", "search"))
    parser.add_argument("--train-run", help="frames: one COMPLETED timeframe_stack train run folder")
    parser.add_argument("--point", type=float, help="frames: FM-289 symbol point of the instrument")
    parser.add_argument("--frames-runs", nargs="+", help="search: COMPLETED stack_search frames runs")

    def body(run: StudyRun, data: StudyData, args) -> dict:
        from datetime import date

        import pandas as pd

        from research.study import fm_roles
        from research.study import stack_pooled as sp
        from research.study import stack_search as ss
        from research.study.input_selection import BAR_SPREAD_COLUMN
        from runtime.backtest_v2 import CandleLoader

        roles = fm_roles.require_approved(fm_roles.load())
        fz = _freeze()
        w = data.identity["window"]
        instrument = data.instrument.upper()
        if args.phase == "frames":
            if not args.train_run or args.point is None or args.frames_runs:
                raise ss.StackSearchError("--phase frames needs --train-run and --point only")
            tr = Path(args.train_run)
            named = {Path(r["dir"]).as_posix(): r for r in fz["train_runs"]}
            if tr.as_posix() not in named:
                raise ss.StackSearchError(f"{tr} is not a train run of {fz['contract_id']}'s freeze")
            rec = named[tr.as_posix()]
            if (rec["start"], rec["end"]) != (w["start"], w["end"]):
                raise ss.StackSearchError(f"--source window {w['start']}..{w['end']} != train run window "
                                          f"{rec['start']}..{rec['end']}")
            if BAR_SPREAD_COLUMN not in data.frame.columns:
                raise ss.StackSearchError("--source corpus has no spread column (use the spread corpus version)")
            eng_path = tr / "entry_walk" / "engines.json"
            cutoff = sp.train_cutoff(date.fromisoformat(fz["holdout_window"]["start"]))
            forward = sp.forward_candles([Path(r["dir"]) / "entry_walk" / "engines.json" for r in fz["train_runs"]],
                                         instrument, cutoff)
            d0, d1 = date.fromisoformat(rec["start"]), date.fromisoformat(rec["end"])
            loaded = sp.load_window_rows(eng_path, d0, d1, instrument, forward=forward)
            eng = json.loads(eng_path.read_text(encoding="utf-8"))
            candles = {tf: list(CandleLoader(str(eng[tf]["bars_path"]), instrument, timeframe=tf).stream())
                       for tf in loaded}
            spread = data.frame[["timestamp", BAR_SPREAD_COLUMN]].copy()
            spread["timestamp"] = pd.to_datetime(spread["timestamp"], utc=True).dt.tz_localize(None)
            frames, report = ss.window_frames(loaded, candles, data.calendar, roles, start=d0, end=d1,
                                              spread_frame=spread, point=args.point)
            for name, f in frames.items():
                f.to_parquet(run.path(f"{name}.parquet"), index=False)
            report.update({"train_run": tr.as_posix(), "window": rec, "point": args.point,
                           "contract_id": fz["contract_id"], "roles_approved": roles["approved"],
                           "files": sorted(frames)})
            run.path("frames_report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
            for tf, st in report["timeframes"].items():
                print(f"[frames] {tf:>3}: {st['status']:<20} rows {st.get('rows', 0):>6}  role FMs "
                      f"{st.get('role_fms_measured', 0):>3}" + (f"  every-bar rows {st['every_bar']['rows']:>6}  "
                                                               f"crt rows {st['crt_rows']:>4}" if 'every_bar' in st else ""),
                      flush=True)
            return {"phase": "FRAMES", "window": rec,
                    "timeframes": {tf: {k: v for k, v in st.items() if k != "role_fms_unmeasured"}
                                   for tf, st in report["timeframes"].items()}}
        if not args.frames_runs or args.train_run:
            raise ss.StackSearchError("--phase search needs --frames-runs only")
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
        windows = [windows[i] for i in order]
        from research.state_entry.evaluate import BH_Q, N_MIN
        firm, pay, lim = _account()
        out = ss.search(windows, roles, firm=firm, pay=pay, own_daily_cap_usd=lim["own_daily_cap_usd"],
                        stop_budget_usd=lim["stop_budget_usd"], n_min=N_MIN, q=BH_Q)
        out["top"].to_csv(run.path("top_by_p.csv"), index=False)
        out["payout"].to_csv(run.path("payout.csv"), index=False)
        out["confirm"].to_csv(run.path("confirm_one_at_a_time.csv"), index=False)
        summary = out["summary"]
        summary.update({"train_windows": sorted(keys), "n_min": N_MIN, "bh_q": BH_Q, "horizon": ss.HORIZON,
                        "roles_approved": roles["approved"], "account": {"id": "D",
                        "own_daily_cap_usd": lim["own_daily_cap_usd"], "stop_budget_usd": lim["stop_budget_usd"]},
                        "economic_claims_allowed": False})
        run.path("search_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
        for t, s in summary["tracks"].items():
            print(f"[search] track {t}: candidates {s['candidates']:>9}  tested {s['tested']:>9}  survivors "
                  f"{s['bh_survivors']} (+{s['bh_survivors_positive']} / -{s['bh_survivors_negative']})  window rule "
                  f"{s['positive_survivors_meeting_window_rule']}  confirmed {s['confirmed_one_at_a_time']}  "
                  f"min p {s['min_p']}", flush=True)
        pay_s = summary["payout"]
        print(f"[search] payout measured {pay_s['measured_candidates']}  any path paid "
              f"{pay_s['any_path_paid_candidates']}  paid share {pay_s['paid_path_share']}  breach share "
              f"{pay_s['breach_path_share']}  paid > breach {pay_s['candidates_paid_share_above_breach_share']}  "
              f"max single payout {pay_s['max_single_payout_usd']}", flush=True)
        return {k: v for k, v in summary.items() if k != "state_codes"}

    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
