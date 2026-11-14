"""Stable keys for the equation-card rows of docs/architecture/execution_state_equation.md.

Key = C<card number><table letter when the card has several tables>.<row id>. The row id is the
row's first cell when it is a short label (1, 4a, 7, —, an output name), else the row's position.
Card 8: C8a = admission, C8b = position life, C8c = the two outputs.
The hash is of the row as written (whitespace collapsed), so a target row can record which current
row text it was written against and the audit can tell when that text has changed since.
"""
from __future__ import annotations

import hashlib
import re

from build import plain, sections, tables   # same directory

CARD_RE = re.compile(r"^Card (\d+)\b")


def row_hash(cells: list[str]) -> str:
    return hashlib.sha256(" | ".join(re.sub(r"\s+", " ", c.strip()) for c in cells).encode("utf-8")).hexdigest()[:8]


def card_rows(lines: list[str]) -> dict[str, dict]:
    secs, tbls = sections(lines), tables(lines)
    by_card: dict[int, list] = {}
    for t in tbls:
        sec = next((s for s in secs if s["start"] <= t["line"] <= s["end"] and CARD_RE.match(s["title"])), None)
        if sec:
            by_card.setdefault(int(CARD_RE.match(sec["title"]).group(1)), []).append((sec, t))
    out = {}
    for n, items in sorted(by_card.items()):
        multi = len(items) > 1
        for ti, (sec, t) in enumerate(items):
            prefix = f"C{n}{'abcdefgh'[ti] if multi else ''}"
            for ri, (line_no, cells) in enumerate(t["rows"], start=1):
                first = plain(cells[0]) if cells else ""
                rid = first if re.fullmatch(r"[\w—-]{1,24}", first) else str(ri)
                key = f"{prefix}.{rid}"
                out[key] = {"key": key, "card": sec["title"], "slug": sec["slug"], "line": line_no,
                            "header": [plain(h) for h in t["header"]], "cells": cells, "hash": row_hash(cells)}
    return out


if __name__ == "__main__":
    from pathlib import Path
    doc = Path(__file__).resolve().parents[2] / "docs/architecture/execution_state_equation.md"
    rows = card_rows(doc.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"))
    for k, r in rows.items():
        print(k, r["hash"], plain(" | ".join(r["cells"][:2]))[:110])
