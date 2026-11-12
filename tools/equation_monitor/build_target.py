"""Build the Target State Equation page: docs/architecture/target_state_equation.md audited against
docs/architecture/execution_state_equation.md.

usage: venv/Scripts/python.exe tools/equation_monitor/build_target.py [--out HtmlArtifacts/target_state_equation.html]

For every target row it looks up the current row with the same key (tools/equation_monitor/rows.py)
and compares the current row's hash with the hash the target row was written against:
  same      -> the current row is the one the target was written for
  changed   -> the current row changed since; re-check the target row
  missing   -> no current row has that key any more
  new       -> a target-only row (no current counterpart)
It also records each row's status, so the next build lists status changes (the audit trail of the
target). Read-only over the repo apart from the page and tools/equation_monitor/last_target_build.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from build import plain, sections, tables
from rows import card_rows

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "docs/architecture/target_state_equation.md"
CURRENT = ROOT / "docs/architecture/execution_state_equation.md"
HERE = Path(__file__).resolve().parent
STATE = HERE / "last_target_build.json"
HISTORY = HERE / "target_status_history.jsonl"   # append-only: one line per build with status changes
TEMPLATE = HERE / "target_template.html"


def read_lines(p: Path) -> list[str]:
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def git_last(rel: str) -> dict | None:
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%h|%ad", "--date=format:%Y-%m-%d %H:%M", "--", rel],
                             cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT, capture_output=True,
                                    text=True, timeout=30).stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None
    h = out.split("|")
    return {"hash": h[0] if out else None, "date": h[1] if len(h) > 1 else None, "uncommitted": dirty}


def target_rows(lines: list[str]) -> list[dict]:
    secs, tbls, out = sections(lines), tables(lines), []
    for t in tbls:
        hdr = [plain(h).lower() for h in t["header"]]
        if "key" not in hdr or "status" not in hdr:
            continue
        sec = next((s for s in sorted(secs, key=lambda s: -s["level"]) if s["start"] <= t["line"] <= s["end"]), None)
        ix = {h: i for i, h in enumerate(hdr)}
        for line_no, cells in t["rows"]:
            cells = cells + [""] * (len(hdr) - len(cells))
            out.append({"key": plain(cells[ix["key"]]), "target": cells[ix.get("target equation", 1)],
                        "basis": cells[ix.get("basis", 2)], "status": plain(cells[ix["status"]]).upper(),
                        "written_against": plain(cells[ix.get("written against", len(cells) - 1)]),
                        "group": sec["title"] if sec else "", "slug": sec["slug"] if sec else "", "line": line_no})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "HtmlArtifacts/target_state_equation.html"))
    a = ap.parse_args()
    t_lines, c_lines = read_lines(TARGET), read_lines(CURRENT)
    t_raw, c_raw = TARGET.read_bytes(), CURRENT.read_bytes()
    current = card_rows(c_lines)
    rows = target_rows(t_lines)
    keys_seen = set()
    for r in rows:
        keys_seen.add(r["key"])
        cur = current.get(r["key"])
        if r["written_against"].lower() == "new":
            r["audit"] = "new" if cur is None else "new_key_now_exists"
        elif cur is None:
            r["audit"] = "missing"
        else:
            r["audit"] = "same" if cur["hash"] == r["written_against"] else "changed"
        r["current"] = None if cur is None else {"cells": cur["cells"], "header": cur["header"], "hash": cur["hash"],
                                                "card": cur["card"], "slug": cur["slug"], "line": cur["line"]}
    untargeted = [{"key": k, "card": v["card"], "text": " | ".join(v["cells"][:3])} for k, v in current.items() if k not in keys_seen]
    prev = json.loads(STATE.read_text(encoding="utf-8")) if STATE.is_file() else {}
    prev_status = prev.get("status", {})
    status_changes = [{"key": r["key"], "from": prev_status.get(r["key"]), "to": r["status"]} for r in rows
                      if prev_status and prev_status.get(r["key"]) != r["status"]]
    status_changes += [{"key": k, "from": s, "to": None} for k, s in prev_status.items() if k not in keys_seen]
    data = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "target": {"path": TARGET.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(t_raw).hexdigest(),
                   "lines": len(t_lines), "git": git_last(TARGET.relative_to(ROOT).as_posix())},
        "current": {"path": CURRENT.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(c_raw).hexdigest(),
                    "lines": len(c_lines), "rows": len(current), "git": git_last(CURRENT.relative_to(ROOT).as_posix())},
        "previous_build": {"built_utc": prev.get("built_utc"), "target_sha256": prev.get("target_sha256"),
                           "current_sha256": prev.get("current_sha256")} if prev else None,
        "status_changes": status_changes, "rows": rows, "untargeted": untargeted,
        "history": [json.loads(x) for x in HISTORY.read_text(encoding="utf-8").splitlines() if x.strip()] if HISTORY.is_file() else [],
        "markdown": "\n".join(t_lines),
    }
    if status_changes:
        with HISTORY.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"built_utc": data["built_utc"], "changes": status_changes}) + "\n")
        data["history"].append({"built_utc": data["built_utc"], "changes": status_changes})
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"), 1)
    Path(a.out).write_text(page, encoding="utf-8", newline="\n")
    STATE.write_text(json.dumps({"built_utc": data["built_utc"], "target_sha256": data["target"]["sha256"],
                                 "current_sha256": data["current"]["sha256"],
                                 "status": {r["key"]: r["status"] for r in rows}}, indent=1) + "\n", encoding="utf-8", newline="\n")
    from collections import Counter
    print(f"built {a.out}: {len(rows)} target rows {dict(Counter(r['status'] for r in rows))}; audit {dict(Counter(r['audit'] for r in rows))}; "
          f"current rows without a target row {len(untargeted)}; status changes since last build {len(status_changes)}")


if __name__ == "__main__":
    main()
