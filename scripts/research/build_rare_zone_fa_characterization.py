#!/usr/bin/env python3
"""CLI: Rare-zone false-alarm characterization.

Runs on the study envelope (src/research/study):

    python scripts/research/build_rare_zone_fa_characterization.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30
    python scripts/research/build_rare_zone_fa_characterization.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output goes to
results/studies/zone_rare_fa_characterization/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_rare_fa_characterization", workflow="W5", title="Rare-zone false-alarm characterization.", family="zone_mapping")


def body(run, data, args) -> dict:
    inst = args.instrument or data.instrument
    from research.zone_mapping.rare_zone_fa_characterization import fa_char_to_markdown, run_from_csv

    print(f"FA characterization on {data.identity['spec']} K={args.K} follow={args.follow} …", flush=True)
    rep = run_from_csv(data.frame, instrument=inst, calendar=data.calendar, K=args.K, follow=args.follow)
    rep["meta"]["source"] = data.identity
    run.write_json(f"{args.stem}.json", rep)
    run.write_text(f"{args.stem}.md", fa_char_to_markdown(
        rep, title=f"Rare-zone FA characterization — {inst} (K={args.K})"))
    print(f"n_sig={rep['n_signals']} TP={rep['n_tp']} FA={rep['n_fa']}")
    print("FA top evolutions:", list((rep['overall']['FA']['by_primary'] or {}).items())[:6])
    print("TP top evolutions:", list((rep['overall']['TP']['by_primary'] or {}).items())[:6])
    return {"n_signals": rep["n_signals"], "n_tp": rep["n_tp"], "n_fa": rep["n_fa"]}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--instrument", default=None, help="CRT config lookup key; default: the source instrument (a synthetic source needs one, e.g. XAUUSD)")
    parser.add_argument("--K", type=int, default=5)
    parser.add_argument("--follow", type=int, default=20)
    parser.add_argument("--stem", default="rare_zone_fa", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
