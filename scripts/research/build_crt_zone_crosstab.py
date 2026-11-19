#!/usr/bin/env python3
"""CLI: CRT state x zone geometry relevance cross-tab.

Runs on the study envelope (src/research/study):

    python scripts/research/build_crt_zone_crosstab.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30
    python scripts/research/build_crt_zone_crosstab.py --source synthetic:seed=1,bars=800

Corpus windows are limited to max_window_months (configs/research/study_envelope.json). Output goes to
results/studies/zone_crt_crosstab/<run_id>/ with study_manifest.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from research.study import StudySpec, run_study, study_parser  # noqa: E402

SPEC = StudySpec("zone_crt_crosstab", workflow="W5", title="CRT state x zone geometry relevance cross-tab.", family="zone_mapping")


def body(run, data, args) -> dict:
    inst = args.instrument or data.instrument
    from research.zone_mapping.build_corpus_zone_map import _registry_zone_ids
    from research.zone_mapping.crt_zone_crosstab import (
        collect_crt_zone_joint_labels, compute_crt_zone_crosstab, crosstab_to_markdown)
    from research.zone_mapping.historical_zone_mapper import ZoneMapConfig

    zcfg = ZoneMapConfig.from_prod_engine_runner()
    print(f"Collecting CRT×Zone joint labels on {data.identity['spec']} ({len(data.frame)} bars) …", flush=True)
    labels = collect_crt_zone_joint_labels(data.frame, instrument=inst, calendar=data.calendar,
                                           zone_config=zcfg)
    print(f"joint bars={len(labels)}", flush=True)
    xt = compute_crt_zone_crosstab(labels, registry_zone_ids=_registry_zone_ids(zcfg.registry_path))
    xt["meta"] = {"instrument": inst, "source": data.identity, "registry_path": zcfg.registry_path,
                  "feature_cluster_similarity_cluster_threshold": zcfg.feature_cluster_similarity_cluster_threshold,
                  "n_labels": len(labels)}
    run.write_json(f"{args.stem}.json", xt)
    run.write_text(f"{args.stem}.md", crosstab_to_markdown(xt, title=f"CRT State × Zone — {inst}"))
    print("Top concentrations:")
    for r in (xt.get("concentrations") or [])[:10]:
        print(f"  {r['crt_state']:16s} × {r['zone_id']}: n={r['count']} lift={r['lift']:.2f} "
              f"P(z|s)={r['p_zone_given_state']:.3f}")
    return {"n_labels": len(labels)}


def main(argv=None) -> int:
    parser = study_parser(SPEC)
    parser.add_argument("--instrument", default=None, help="CRT config lookup key; default: the source instrument (a synthetic source needs one, e.g. XAUUSD)")
    parser.add_argument("--stem", default="crt_zone_crosstab", help="artifact file stem")
    return run_study(SPEC, body, argv, parser)


if __name__ == "__main__":
    raise SystemExit(main())
