#!/usr/bin/env python3
"""CLI: HistoricalZoneMapper census (occupancy / dwell / transitions) over one study source.

Runs on the study envelope (src/research/study):

    python scripts/research/build_zone_census.py --source corpus:data/XAUUSD_M15.csv@2026-06-01..2026-08-31
    python scripts/research/build_zone_census.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output
goes to results/studies/zone_census/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_census", workflow="W5", title="Zone geometry census over one study source",
                 family="zone_mapping")


def body(run, data, args) -> dict:
    from research.zone_mapping.build_corpus_zone_map import map_frame, write_census_artifacts

    print(f"Mapping {data.identity['spec']} ({len(data.frame)} bars) …", flush=True)
    _records, census = map_frame(data.frame, instrument=data.instrument, calendar=data.calendar,
                                 source_meta={"source": data.identity})
    paths = write_census_artifacts(census, run.dir, stem=args.stem)
    for p in paths.values():
        run.path(Path(p).name)
    print(f"n_bars={census['n_bars']} passed_pct={census['passed_threshold_pct']:.2f}")
    for z, row in (census.get("per_zone") or {}).items():
        print(f"  {z}: n={row['n_bars']} cov={row['coverage_pct']:.2f}% "
              f"mean_score={row['mean_cluster_score']} mean_dwell={row['mean_dwell_length']}")
    print(f"wrote {run.dir}")
    return {"n_bars": census["n_bars"], "passed_threshold_pct": census["passed_threshold_pct"],
            "zones": sorted((census.get("per_zone") or {}).keys())}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--stem", default="zone_census", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
