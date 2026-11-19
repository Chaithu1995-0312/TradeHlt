#!/usr/bin/env python3
"""CLI: Zone-boundary vs center hypothesis for DISPLACEMENT enrichment.

Runs on the study envelope (src/research/study):

    python scripts/research/build_boundary_hypothesis_eval.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30
    python scripts/research/build_boundary_hypothesis_eval.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output goes to
results/studies/zone_boundary_hypothesis/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_boundary_hypothesis", workflow="W5", title="Zone-boundary vs center hypothesis for DISPLACEMENT enrichment.", family="zone_mapping")


def body(run, data, args) -> dict:
    inst = args.instrument or data.instrument
    from research.zone_mapping.boundary_hypothesis_eval import boundary_eval_to_markdown, run_from_csv

    print(f"Boundary hypothesis eval on {data.identity['spec']} ({len(data.frame)} bars) …", flush=True)
    ev = run_from_csv(data.frame, instrument=inst, calendar=data.calendar)
    ev["meta"]["source"] = data.identity
    run.write_json(f"{args.stem}.json", ev)
    run.write_text(f"{args.stem}.md", boundary_eval_to_markdown(ev, title=f"Boundary hypothesis — {inst}"))
    for ctx, pack in (ev.get("by_context") or {}).items():
        if pack.get("insufficient"):
            continue
        hs = pack.get("hypothesis_support") or {}
        print(f"{ctx}: Δmargin(DISP-other)={pack.get('delta_margin_disp_minus_other')} "
              f"Δscore={pack.get('delta_score_disp_minus_other')} "
              f"boundary_ok={hs.get('boundary_hyp_supported_for_state')} "
              f"score_inv={hs.get('score_inverted_for_state')}")
    return {"n_labels": ev["meta"]["n_labels"]}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--instrument", default=None, help="CRT config lookup key; default: the source instrument (a synthetic source needs one, e.g. XAUUSD)")
    parser.add_argument("--stem", default="boundary_hypothesis", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
