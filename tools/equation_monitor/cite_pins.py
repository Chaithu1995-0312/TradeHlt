"""Pinned code citations for docs/architecture/execution_state_equation.md.

Every `path:N` citation in the equation document (and each short `:N` that follows one on the same
line) is pinned to the text of the line it cites (and its two neighbours, used only to tell repeated
lines apart when relocating). tests/test_equation_citation_pins.py fails when a
cited line no longer holds its pinned text, so a citation cannot drift while the page reports
"drift 0". The repo-wide tests/test_doc_citations.py only reads the `path:N · Symbol` form and allows
30 lines of slack, so it never saw this document's citations (43 of 89 were stale on 2026-11-11).

  python tools/equation_monitor/cite_pins.py            check, print problems (exit 1 if any)
  python tools/equation_monitor/cite_pins.py --repoint  move each drifted citation to the line that
                                                        now holds its pinned text (only when that
                                                        text occurs exactly once in the file)
  python tools/equation_monitor/cite_pins.py --write    pin every cited line as it is now; prints
                                                        each new or changed pin for review

--write records whatever the cited line holds, so read what it prints: a citation pointing at the
wrong line gets pinned wrong. It refuses to pin a blank line or a lone bracket.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
DOC = "docs/architecture/execution_state_equation.md"
PINS = Path(__file__).with_name("citation_pins.json")

FULL_RE = re.compile(r"`((?:src|scripts|tests|tools|userinvestigation)/[\w./-]+\.py):(\d+)`")
SHORT_RE = re.compile(r"`:(\d+)`")
#: A cited line must carry code; these hold nothing a reader can check against.
EMPTY_LINES = {"", ")", "]", "}", "(", '"""', "'''"}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def collect(doc_lines: list[str]) -> list[dict]:
    """Every citation: doc line, path, cited line, and the span of its number in the doc line."""
    out = []
    for i, line in enumerate(doc_lines, start=1):
        fulls = list(FULL_RE.finditer(line))
        for j, m in enumerate(fulls):
            out.append({"doc_line": i, "path": m.group(1), "line": int(m.group(2)), "span": m.span(2)})
            stop = fulls[j + 1].start() if j + 1 < len(fulls) else len(line)
            for s in SHORT_RE.finditer(line, m.end(), stop):
                out.append({"doc_line": i, "path": m.group(1), "line": int(s.group(1)), "span": s.span(1)})
    return out


def key(c: dict) -> str:
    return f"{c['path']}:{c['line']}"


def pin_of(src: list[str], line: int) -> dict:
    """The cited line's text, plus its neighbours (used only to tell repeated lines apart)."""
    at = lambda k: norm(src[k - 1]) if 1 <= k <= len(src) else ""
    return {"text": at(line), "before": at(line - 1), "after": at(line + 1)}


def locate(src: list[str], pin: dict) -> list[int]:
    """Lines holding the pinned text; when several do, those whose neighbours also match."""
    hits = [k + 1 for k, t in enumerate(src) if norm(t) == pin["text"]]
    if len(hits) > 1:
        ctx = [k for k in hits if pin_of(src, k) == pin]
        hits = ctx or hits
    return hits


def read_repo_file(path: str) -> list[str] | None:
    f = ROOT / path
    return f.read_text(encoding="utf-8", errors="replace").splitlines() if f.is_file() else None


def check(doc_lines: list[str], pins: dict[str, dict],
          read: Callable[[str], list[str] | None] = read_repo_file) -> list[dict]:
    """One problem per citation that does not hold: missing file, out of range, empty line,
    unpinned, or drifted (with the lines where the pinned text now sits)."""
    cache: dict[str, list[str] | None] = {}
    problems = []
    for c in collect(doc_lines):
        src = cache.setdefault(c["path"], read(c["path"]))
        where = f"{DOC}:{c['doc_line']} -> {key(c)}"
        if src is None:
            problems.append({**c, "kind": "missing_file", "msg": f"{where}: file not found"})
            continue
        if not 1 <= c["line"] <= len(src):
            problems.append({**c, "kind": "out_of_range", "msg": f"{where}: file has {len(src)} lines"})
            continue
        now = norm(src[c["line"] - 1])
        pin = pins.get(key(c))
        pinned = pin["text"] if pin else None
        if (pinned is None or pinned == now) and now in EMPTY_LINES:
            problems.append({**c, "kind": "empty_line", "msg": f"{where}: cites {now or 'a blank line'!r}"})
        elif pinned is None:
            problems.append({**c, "kind": "unpinned",
                             "msg": f"{where}: not pinned (holds {now[:80]!r}); review, then --write"})
        elif pinned != now:
            at = locate(src, pin)
            problems.append({**c, "kind": "drift", "found_at": at,
                             "msg": f"{where}: pinned {pinned[:70]!r} is now at {at or 'no line'}; "
                                    f"the line holds {now[:60]!r}"})
    return problems


def load_pins() -> dict[str, dict]:
    return json.loads(PINS.read_text(encoding="utf-8"))["pins"] if PINS.is_file() else {}


def write_pins(doc_lines: list[str], old: dict[str, dict]) -> int:
    pins, refused = {}, []
    for c in collect(doc_lines):
        src = read_repo_file(c["path"])
        if src is None or not 1 <= c["line"] <= len(src) or norm(src[c["line"] - 1]) in EMPTY_LINES:
            refused.append(f"{DOC}:{c['doc_line']} -> {key(c)}")
            continue
        pin = pin_of(src, c["line"])
        was = old.get(key(c))
        was = was.get("text") if isinstance(was, dict) else was
        if was != pin["text"] and key(c) not in pins:
            print(f"{'NEW' if key(c) not in old else 'CHANGED'} {key(c)}: {pin['text'][:100]}")
        pins[key(c)] = pin
    if refused:
        print("refused (file missing, out of range, or empty line):\n  " + "\n  ".join(refused))
        return 1
    PINS.write_text(json.dumps({"doc": DOC, "pins": dict(sorted(pins.items()))}, indent=1, ensure_ascii=False)
                    + "\n", encoding="utf-8")
    print(f"pinned {len(pins)} cited lines -> {PINS.relative_to(ROOT)}")
    return 0


def repoint(doc_path: Path, pins: dict[str, dict]) -> int:
    raw = doc_path.read_bytes().decode("utf-8")
    nl = "\r\n" if raw.count("\r\n") > raw.count("\n") / 2 else "\n"
    lines = raw.split(nl)
    moved, stuck = 0, []
    # right to left within a line, so earlier spans stay valid
    for p in sorted(check(lines, pins, read_repo_file), key=lambda p: (p["doc_line"], -p["span"][0])):
        if p["kind"] != "drift":
            continue
        if len(p["found_at"]) != 1:
            stuck.append(p["msg"])
            continue
        new = p["found_at"][0]
        a, b = p["span"]
        i = p["doc_line"] - 1
        lines[i] = lines[i][:a] + str(new) + lines[i][b:]
        pins[f"{p['path']}:{new}"] = pin_of(read_repo_file(p["path"]), new)
        print(f"{DOC}:{p['doc_line']}: {key(p)} -> :{new}")
        moved += 1
    doc_path.write_bytes(nl.join(lines).encode("utf-8"))
    used = {key(c) for c in collect(lines)}
    PINS.write_text(json.dumps({"doc": DOC, "pins": dict(sorted((k, v) for k, v in pins.items() if k in used))},
                               indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"moved {moved}")
    if stuck:
        print("not moved (pinned text found 0 or several times; fix by hand):\n  " + "\n  ".join(stuck))
    return 1 if stuck else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true")
    g.add_argument("--repoint", action="store_true")
    a = ap.parse_args(argv)
    doc_path = ROOT / DOC
    lines = doc_path.read_text(encoding="utf-8").splitlines()
    if a.write:
        return write_pins(lines, load_pins())
    if a.repoint:
        return repoint(doc_path, load_pins())
    probs = check(lines, load_pins())
    for p in probs:
        print(p["msg"])
    print(f"{len(collect(lines))} citations, {len(probs)} problems")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
