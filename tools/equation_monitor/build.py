"""Build the Equation Monitor page from docs/architecture/execution_state_equation.md.

usage: venv/Scripts/python.exe tools/equation_monitor/build.py [--out HtmlArtifacts/equation_monitor.html]

Read-only over the repo. Reads the document and, for each `path:line` code citation in it, the cited
source file; writes one HTML page and a small state file (section fingerprints of the last build, so
the page can show what changed since then). Nothing is recomputed from trading data: every number on
the page is a count over the document's own text or a check of a citation against the file it names.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/architecture/execution_state_equation.md"
STATE = Path(__file__).resolve().parent / "last_build.json"
TEMPLATE = Path(__file__).resolve().parent / "template.html"
DRIFT_WINDOW = 30   # same window as tests/test_doc_citations.py

CITE_RE = re.compile(r"`((?:src|scripts|tests|tools|userinvestigation)/[\w./-]+\.py):(\d+)`(?:\s*`([A-Za-z_][\w.]*)`)?")
HEAD_RE = re.compile(r"^(#{2,4})\s+(.*)$")
CLOSED = ("FIXED", "DONE", "CLOSED", "RESOLVED", "DECIDED", "SUPERSEDED", "RETIRED", "VALIDATED", "VERIFIED", "PASS")
OPENISH = ("OPEN", "BLOCKED", "PENDING", "IN PROGRESS", "NOT_REACHED", "FAIL", "UNVERIFIED")


def git(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def plain(cell: str) -> str:
    """Table-cell text without markdown emphasis, for short display."""
    return re.sub(r"[*`]", "", cell).strip()


def split_row(line: str) -> list[str]:
    """Split a table row on `|`, keeping pipes inside backtick code (`|C − O|`) and escaped `\\|`."""
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    cells, cur, in_code, prev = [], [], False, ""
    for ch in body:
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code and prev != "\\":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        prev = ch
    cells.append("".join(cur).strip())
    return cells


def sections(lines: list[str]) -> list[dict]:
    out, stack = [], []
    for i, line in enumerate(lines):
        m = HEAD_RE.match(line)
        if m and not line.startswith("#####"):
            out.append({"level": len(m.group(1)), "title": m.group(2).strip(), "start": i + 1})
    for n, s in enumerate(out):
        end = out[n + 1]["start"] - 1 if n + 1 < len(out) else len(lines)
        s["end"] = end
        body = "\n".join(lines[s["start"] - 1:end])
        s["sha"] = hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]
        s["slug"] = re.sub(r"[^a-z0-9]+", "-", s["title"].lower()).strip("-")[:80] or f"s{n}"
        date = re.search(r"\((\d{4}-\d{2}-\d{2})\)", s["title"])
        s["date"] = date.group(1) if date else None
    del stack
    return out


def section_of(secs: list[dict], line_no: int) -> dict | None:
    best = None
    for s in secs:
        if s["start"] <= line_no <= s["end"]:
            if best is None or s["level"] >= best["level"]:
                best = s
    return best


def tables(lines: list[str]) -> list[dict]:
    """Every markdown table: header cells, rows, first line number."""
    found, i = [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            header = split_row(lines[i])
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append((j + 1, split_row(lines[j])))
                j += 1
            found.append({"line": i + 1, "header": header, "rows": rows})
            i = j
        else:
            i += 1
    return found


def status_class(status: str) -> str:
    s = plain(status).upper()
    head = s.split(":")[0].split("(")[0].split(";")[0].strip()
    if head.startswith("PARTLY") or (("OPEN" in s) and any(w in s for w in CLOSED)):
        return "other"   # part decided, part open: shown as written, counted in neither
    if any(head.startswith(w) for w in CLOSED):
        return "closed"
    if any(head.startswith(w) for w in OPENISH):
        return "open"
    if any(w in s for w in ("OPEN", "BLOCKED")):
        return "open"
    if any(w in s for w in CLOSED):
        return "closed"
    return "other"


def issues(secs, tbls) -> list[dict]:
    out = []
    for t in tbls:
        hdr = [plain(h).lower() for h in t["header"]]
        if "id" not in hdr or "status" not in hdr:
            continue
        ci = {name: hdr.index(name) for name in hdr}
        sec = section_of(secs, t["line"])
        for line_no, cells in t["rows"]:
            if len(cells) < len(hdr):
                cells = cells + [""] * (len(hdr) - len(cells))
            get = lambda k: cells[ci[k]] if k in ci else ""
            issue_text = get("issue") or get("change tested") or get("what the equation says today") or ""
            out.append({"id": plain(get("id")), "status": plain(get("status")), "class": status_class(get("status")),
                        "mandatory": plain(get("mandatory")), "category": plain(get("category")),
                        "goal": plain(get("goal") or get("term")), "issue": plain(issue_text)[:320],
                        "section": sec["title"] if sec else "", "slug": sec["slug"] if sec else "", "line": line_no})
    return out


def cards(secs, tbls) -> list[dict]:
    out = []
    for t in tbls:
        sec = section_of(secs, t["line"])
        if not sec or not sec["title"].startswith("Card "):
            continue
        hdr = [plain(h).lower() for h in t["header"]]
        if "registry" not in hdr:
            continue
        r = hdr.index("registry")
        reg = [plain(cells[r]) if r < len(cells) else "" for _, cells in t["rows"]]
        out.append({"title": sec["title"], "slug": sec["slug"], "rows": len(reg),
                    "registered": sum(1 for v in reg if re.search(r"\bSP-\d+", v)),
                    "unregistered": sum(1 for v in reg if "UNREGISTERED" in v.upper()),
                    "none": sum(1 for v in reg if v in ("—", "-", ""))})
    return out


def _pins() -> dict:
    f = Path(__file__).with_name("citation_pins.json")
    return json.loads(f.read_text(encoding="utf-8"))["pins"] if f.is_file() else {}


def citations(lines, secs) -> list[dict]:
    cache, out, seen = {}, [], set()
    for i, line in enumerate(lines, start=1):
        for m in CITE_RE.finditer(line):
            path, ln, sym = m.group(1), int(m.group(2)), m.group(3)
            key = (path, ln, sym)
            if key in seen:
                continue
            seen.add(key)
            f = ROOT / path
            if path not in cache:
                cache[path] = f.read_text(encoding="utf-8", errors="replace").splitlines() if f.is_file() else None
            src = cache[path]
            sec = section_of(secs, i)
            row = {"path": path, "line": ln, "symbol": sym, "doc_line": i, "section": sec["title"] if sec else "",
                   "slug": sec["slug"] if sec else ""}
            if src is None:
                row.update(state="missing_file", note="file not found")
            elif ln > len(src):
                row.update(state="out_of_range", note=f"file has {len(src)} lines")
            elif not sym:
                row.update(state="line_only", note=plain(src[ln - 1])[:110])
            else:
                name = sym.split(".")[-1]
                pat = re.compile(rf"\b(def|class)\s+{re.escape(name)}\b|\b{re.escape(name)}\b")
                lo, hi = max(0, ln - 1 - DRIFT_WINDOW), min(len(src), ln + DRIFT_WINDOW)
                if any(pat.search(src[k]) for k in range(lo, hi)):
                    row.update(state="ok", note="symbol within 30 lines")
                else:
                    defs = [k + 1 for k, t in enumerate(src) if re.search(rf"\b(def|class)\s+{re.escape(name)}\b", t)]
                    hits = defs or [k + 1 for k, t in enumerate(src) if re.search(rf"\b{re.escape(name)}\b", t)][:6]
                    row.update(state="drift" if hits else "symbol_missing",
                               note=(f"found at line {', '.join(map(str, hits[:6]))}" if hits else "symbol not in file"))
            if src is not None and ln <= len(src):
                # Pinned-line check (cite_pins.py): the cited line must still hold its pinned text.
                pin = _pins().get(f"{path}:{ln}")
                if pin is not None and pin["text"] != re.sub(r"\s+", " ", src[ln - 1].strip()):
                    row.update(state="drift", note="pinned line moved; run tools/equation_monitor/cite_pins.py")
                elif pin is not None and row["state"] == "line_only":
                    row.update(state="ok", note="pinned line holds")
            out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "HtmlArtifacts/equation_monitor.html"))
    a = ap.parse_args()
    raw = DOC.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    secs = sections(lines)
    tbls = tables(lines)
    prev = json.loads(STATE.read_text(encoding="utf-8")) if STATE.is_file() else {}
    prev_secs = prev.get("sections", {})
    now_secs = {s["title"]: s["sha"] for s in secs}
    changes = []
    if prev_secs:
        for s in secs:
            if s["title"] not in prev_secs:
                changes.append({"kind": "added", "title": s["title"], "slug": s["slug"]})
            elif prev_secs[s["title"]] != s["sha"]:
                changes.append({"kind": "changed", "title": s["title"], "slug": s["slug"]})
        for t in prev_secs:
            if t not in now_secs:
                changes.append({"kind": "removed", "title": t, "slug": ""})
    rel = DOC.relative_to(ROOT).as_posix()
    last = git("log", "-1", "--format=%h|%ad|%s", "--date=format:%Y-%m-%d %H:%M", "--", rel).split("|", 2)
    dirty = bool(git("status", "--porcelain", "--", rel))
    sha = hashlib.sha256(raw).hexdigest()
    data = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "doc": {"path": rel, "sha256": sha, "lines": len(lines), "bytes": len(raw),
                "modified_local": datetime.fromtimestamp(DOC.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                "last_commit": {"hash": last[0], "date": last[1], "subject": last[2]} if len(last) == 3 else None,
                "uncommitted_changes": dirty},
        "previous_build": {"built_utc": prev.get("built_utc"), "sha256": prev.get("sha256")} if prev else None,
        "changes": changes, "doc_changed_since_last_build": bool(prev) and prev.get("sha256") != sha,
        "sections": [{k: s[k] for k in ("level", "title", "slug", "start", "end", "date")} for s in secs],
        "issues": issues(secs, tbls), "cards": cards(secs, tbls), "citations": citations(lines, secs),
        "markdown": text,
    }
    page = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = page.replace("/*__DATA__*/null", payload, 1)
    Path(a.out).write_text(page, encoding="utf-8", newline="\n")
    STATE.write_text(json.dumps({"built_utc": data["built_utc"], "sha256": sha, "sections": now_secs}, indent=1) + "\n",
                     encoding="utf-8", newline="\n")
    c = data["citations"]
    print(f"built {a.out}: {len(lines)} lines, sha {sha[:12]}, sections {len(secs)}, issues {len(data['issues'])} "
          f"(open {sum(1 for i in data['issues'] if i['class'] == 'open')}), cards {len(data['cards'])}, citations {len(c)} "
          f"(drift {sum(1 for x in c if x['state'] in ('drift', 'symbol_missing', 'missing_file', 'out_of_range'))}), "
          f"changed sections since last build {len(changes)}, doc changed {data['doc_changed_since_last_build']}")


if __name__ == "__main__":
    main()
