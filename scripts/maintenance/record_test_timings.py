"""Measure per-test-class run time and record it in the timing ledger (to filter slow tests).

    python scripts/maintenance/record_test_timings.py tests/research/test_study_envelope.py
    python scripts/maintenance/record_test_timings.py --from-junit run.xml
    python scripts/maintenance/record_test_timings.py --list-slow

Runs pytest on the given paths with JUnit output (or reads an existing JUnit file), sums times per
file::class, and replaces those files' rows in docs/reference/test-class-timings.json. Groups at or
above test_timing.slow_class_seconds (configs/research/study_envelope.json) are flagged `slow`.
Logic lives in src/research/study/test_timing.py; this is a thin CLI.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from research.provenance import git_commit  # noqa: E402
from research.study.test_timing import merge_into_ledger, slow_ids, summarize_junit  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("paths", nargs="*", help="test files or directories to run")
    p.add_argument("--from-junit", help="ingest an existing JUnit XML file instead of running pytest")
    p.add_argument("--list-slow", action="store_true", help="print ledger ids flagged slow and exit")
    p.add_argument("--ledger", default=None, help="ledger path (default from config)")
    args = p.parse_args(argv)

    if args.list_slow:
        print("\n".join(slow_ids(args.ledger)))
        return 0
    if args.from_junit:
        xml = Path(args.from_junit)
        code = 0
    else:
        if not args.paths:
            p.error("give test paths, --from-junit or --list-slow")
        xml = Path(tempfile.mkdtemp()) / "timing.xml"
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                               f"--junitxml={xml}", *args.paths], cwd=REPO).returncode
        if not xml.is_file():
            print("pytest produced no JUnit file; nothing recorded", file=sys.stderr)
            return code or 1
    rows = summarize_junit(xml)
    ledger = merge_into_ledger(rows, ledger_path=args.ledger, commit=git_commit())
    for r in rows:
        flag = "SLOW" if r["seconds"] >= ledger["slow_class_seconds"] else "    "
        print(f"{flag} {r['seconds']:8.2f}s  {r['tests']:4d} tests  {r['id']}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
