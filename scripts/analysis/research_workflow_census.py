"""Regenerate / check the study registry (docs/governance/study_registry.json).

    python scripts/analysis/research_workflow_census.py           # print counts
    python scripts/analysis/research_workflow_census.py --write   # regenerate (keeps hand fields)
    python scripts/analysis/research_workflow_census.py --check   # non-zero if stale or invalid

Static analysis only: every script in scripts/research, scripts/training and scripts/analysis is
parsed, its imports traced through research-owned code, and assigned one workflow (W1..W10).
Logic lives in src/research/study/registry.py; this is a thin CLI.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from research.study.registry import REGISTRY_RELPATH, build, validate, write  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = p.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help="regenerate the registry file")
    g.add_argument("--check", action="store_true", help="fail if the file is stale or invalid")
    args = p.parse_args(argv)

    doc = build()
    errs = validate(doc)
    if args.write:
        print(f"wrote {write(doc)}")
    elif args.check:
        path = REPO / REGISTRY_RELPATH
        current = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        if current != doc:
            print(f"{REGISTRY_RELPATH} is stale; run with --write", file=sys.stderr)
            return 1
    print(json.dumps(doc["counts"], indent=1))
    print(f"{len(doc['rows'])} scripts; envelope: {sum(r.get('envelope') == 'ENVELOPE' for r in doc['rows'])}")
    for e in errs:
        print("INVALID", e, file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
