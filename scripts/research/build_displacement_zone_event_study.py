#!/usr/bin/env python3
"""CLI: DISPLACEMENT lead/lag x rare zones event study.

Runs on the study envelope (src/research/study):

    python scripts/research/build_displacement_zone_event_study.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30
    python scripts/research/build_displacement_zone_event_study.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output goes to
results/studies/zone_displacement_event_study/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_displacement_event_study", workflow="W5", title="DISPLACEMENT lead/lag x rare zones event study.", family="zone_mapping")


def body(run, data, args) -> dict:
    inst = args.instrument or data.instrument
    from research.zone_mapping.displacement_zone_event_study import event_study_to_markdown, run_study_from_csv

    print(f"Running DISPLACEMENT×zone event study on {data.identity['spec']} ({len(data.frame)} bars) …", flush=True)
    es, _labels = run_study_from_csv(data.frame, instrument=inst, calendar=data.calendar,
                                     half_window=args.half_window)
    es["source"] = data.identity
    run.write_json(f"{args.stem}.json", es)
    run.write_text(f"{args.stem}.md", event_study_to_markdown(
        es, title=f"DISPLACEMENT lead/lag × rare zones — {inst}"))
    print(f"n_displacement_starts={es['n_displacement_starts']}")
    print(f"baseline_rare_rate={es['baseline_rare_zone_rate']:.4f}")
    any_r = es["rare_entry_timing"]["any_rare"]
    print(f"any_rare first-entry: n={any_r.get('n')} mean_lag={any_r.get('mean_lag')} "
          f"P(before)={any_r.get('frac_before')} P(0)={any_r.get('frac_at_0')} P(after)={any_r.get('frac_after')}")
    return {"n_displacement_starts": es["n_displacement_starts"]}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--instrument", default=None, help="CRT config lookup key; default: the source instrument (a synthetic source needs one, e.g. XAUUSD)")
    parser.add_argument("--half-window", type=int, default=10)
    parser.add_argument("--stem", default="displacement_zone_event_study", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
