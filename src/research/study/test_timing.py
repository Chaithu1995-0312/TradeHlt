"""Per-test-class run-time ledger, used to filter out slow tests.

Times come from pytest JUnit XML (`time` per test case: setup + call + teardown, excluding module
import/collection). Cases are grouped by file and class (`tests/x.py::TestY`); module-level test
functions group under the file alone. A group whose summed time reaches
`test_timing.slow_class_seconds` (configs/research/study_envelope.json) is flagged slow — a
candidate for `@pytest.mark.slow`, not marked automatically.
"""
from __future__ import annotations

import json
import platform
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from research.study.config import REPO_ROOT, study_config

LEDGER_SCHEMA = "test_class_timings.v1"


def _group_key(classname: str, file_attr: str | None) -> tuple[str, str]:
    """(file path, class name or '') from a JUnit testcase classname like tests.research.test_x.TestY."""
    parts = classname.split(".")
    cls = parts[-1] if parts and parts[-1][:1].isupper() else ""
    mod_parts = parts[:-1] if cls else parts
    path = file_attr.replace("\\", "/") if file_attr else "/".join(mod_parts) + ".py"
    return path, cls


def summarize_junit(xml_path: str | Path) -> list[dict]:
    """Aggregate one JUnit file into per-class rows."""
    root = ET.parse(xml_path).getroot()
    acc: dict[tuple[str, str], dict] = defaultdict(lambda: {"seconds": 0.0, "tests": 0, "failed": 0, "skipped": 0})
    for tc in root.iter("testcase"):
        key = _group_key(tc.get("classname", ""), tc.get("file"))
        row = acc[key]
        row["seconds"] += float(tc.get("time") or 0.0)
        row["tests"] += 1
        if tc.find("failure") is not None or tc.find("error") is not None:
            row["failed"] += 1
        elif tc.find("skipped") is not None:
            row["skipped"] += 1
    out = []
    for (path, cls), row in sorted(acc.items()):
        out.append({"id": f"{path}::{cls}" if cls else path, "file": path, "class": cls,
                    "seconds": round(row["seconds"], 3), "tests": row["tests"],
                    "failed": row["failed"], "skipped": row["skipped"]})
    return out


def merge_into_ledger(rows: Iterable[dict], *, ledger_path: str | Path | None = None,
                      cfg: dict | None = None, commit: str | None = None) -> dict:
    """Replace the ledger rows of every file measured now; keep rows of other files. Returns the ledger."""
    cfg = cfg or study_config()
    timing = cfg["test_timing"]
    path = Path(ledger_path) if ledger_path else REPO_ROOT / timing["ledger_path"]
    threshold = float(timing["slow_class_seconds"])
    rows = list(rows)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ledger = (json.loads(path.read_text(encoding="utf-8")) if path.is_file()
              else {"schema": LEDGER_SCHEMA, "rows": []})
    measured_files = {r["file"] for r in rows}
    kept = [r for r in ledger.get("rows", []) if r["file"] not in measured_files]
    fresh = [{**r, "slow": r["seconds"] >= threshold, "measured_utc": now,
              "python": platform.python_version(), "git_commit": commit} for r in rows]
    ledger = {"schema": LEDGER_SCHEMA, "slow_class_seconds": threshold,
              "basis": "sum of JUnit test-case times per file::class (setup+call+teardown; excludes import/collection)",
              "rows": sorted(kept + fresh, key=lambda r: r["id"])}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
    return ledger


def slow_ids(ledger_path: str | Path | None = None, cfg: dict | None = None) -> list[str]:
    """Ids of ledger groups flagged slow (for `--deselect` / marker review)."""
    cfg = cfg or study_config()
    path = Path(ledger_path) if ledger_path else REPO_ROOT / cfg["test_timing"]["ledger_path"]
    if not path.is_file():
        return []
    return [r["id"] for r in json.loads(path.read_text(encoding="utf-8"))["rows"] if r.get("slow")]
