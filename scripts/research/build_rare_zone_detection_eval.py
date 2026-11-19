#!/usr/bin/env python3
"""CLI: Rare-zone to DISPLACEMENT detection evaluation.

Runs on the study envelope (src/research/study):

    python scripts/research/build_rare_zone_detection_eval.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30
    python scripts/research/build_rare_zone_detection_eval.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output goes to
results/studies/zone_rare_detection/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_rare_detection", workflow="W5", title="Rare-zone to DISPLACEMENT detection evaluation.", family="zone_mapping")


def body(run, data, args) -> dict:
    inst = args.instrument or data.instrument
    from research.zone_mapping.rare_zone_detection_eval import detection_eval_to_markdown, run_eval_from_csv

    k_values = [int(x.strip()) for x in args.K.split(",") if x.strip()]
    print(f"Evaluating rare-zone detection on {data.identity['spec']} K={k_values} …", flush=True)
    ev = run_eval_from_csv(data.frame, instrument=inst, calendar=data.calendar,
                           K_values=k_values, n_random_trials=args.random_trials)
    ev["meta"]["source"] = data.identity
    run.write_json(f"{args.stem}.json", ev)
    run.write_text(f"{args.stem}.md", detection_eval_to_markdown(
        ev, title=f"Rare-zone → DISPLACEMENT detection — {inst}"))
    for k in k_values:
        pack = ev["by_K"][str(k)]
        r, rnd, p = pack["rare_zone_entry"], pack["random_timing"], pack["persistent_zone_entry"]
        print(f"K={k}: rare P={r['precision']:.3f} R={r['recall']:.3f} | random P={rnd['precision_mean']:.3f} "
              f"| persistent P={p['precision']:.3f} | ΔP_rand={pack['precision_delta_vs_random']:+.3f}")
    return {"n_labels": ev["meta"]["n_labels"], "K": k_values}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--instrument", default=None, help="CRT config lookup key; default: the source instrument (a synthetic source needs one, e.g. XAUUSD)")
    parser.add_argument("--K", default="1,2,3,5,10", help="comma-separated horizons")
    parser.add_argument("--random-trials", type=int, default=50)
    parser.add_argument("--stem", default="rare_zone_detection_eval", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
