#!/usr/bin/env python3
"""CLI: Rare-zone x CRT context filter evaluation.

Runs on the study envelope (src/research/study):

    python scripts/research/build_rare_zone_context_filter_eval.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30
    python scripts/research/build_rare_zone_context_filter_eval.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output goes to
results/studies/zone_rare_context_filter/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_rare_context_filter", workflow="W5", title="Rare-zone x CRT context filter evaluation.", family="zone_mapping")


def body(run, data, args) -> dict:
    inst = args.instrument or data.instrument
    from research.zone_mapping.rare_zone_context_filter_eval import context_eval_to_markdown, run_from_csv

    k_values = [int(x.strip()) for x in args.K.split(",") if x.strip()]
    print(f"Context-filter eval on {data.identity['spec']} K={k_values} …", flush=True)
    ev = run_from_csv(data.frame, instrument=inst, calendar=data.calendar, K_values=k_values)
    ev["meta"]["source"] = data.identity
    run.write_json(f"{args.stem}.json", ev)
    run.write_text(f"{args.stem}.md", context_eval_to_markdown(ev, title=f"Rare-zone × CRT context — {inst}"))
    print("context counts:", ev.get("signal_counts_by_crt_context"))
    for k in k_values:
        inter = ev["by_K"][str(k)]["interaction_RANGE_vs_SWEEP"]
        print(f"K={k}: ΔP(SWEEP-RANGE)={inter.get('precision_SWEEP_minus_RANGE')} "
              f"ratio={inter.get('precision_ratio_SWEEP_over_RANGE')} "
              f"keep_SWEEP P={inter['filter_keep_SWEEP_only'].get('precision')} "
              f"R={inter['filter_keep_SWEEP_only'].get('recall')} "
              f"retain={inter['filter_keep_SWEEP_only'].get('signal_retention')}")
    return {"n_labels": ev["meta"]["n_labels"], "K": k_values}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--instrument", default=None, help="CRT config lookup key; default: the source instrument (a synthetic source needs one, e.g. XAUUSD)")
    parser.add_argument("--K", default="1,2,3,5,10", help="comma-separated horizons")
    parser.add_argument("--stem", default="rare_zone_context_filter", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
