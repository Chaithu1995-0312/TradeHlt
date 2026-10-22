"""
pack_flow_review.py
===================
Render review packets for the flow-by-flow semantic review (EPIC-86) from the output of
`gen_call_flows.py`. Thin wrapper: all graph logic lives in gen_call_flows; this only reads
`flow_review/{flows,functions,callers}.json` and the source files at the checkout given by --root
(use the clean BASE worktree, never a dirty tree).

Modes:
  --flow A-0001                 one Step-1 packet (the review prompt + code)
  --batch A --n 6 [--start 0]   n consecutive reviewable flows of a tier (all-trivial flows skipped)
  --crosscheck A-0001 --reply f Step-2 packet: another reviewer's table (file f) + the same code
  --list A                      reviewable flow ids of a tier with function counts

Options: --no-known (withhold the KNOWN-findings list: calibration pilot), --root, --data.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
_PROJECT = ("Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + "
            "feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, "
            "governance and agent layers on top. File-backed, no database.")

_STEP1 = """Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: {project}
- Flow under review: {fid} (tier {tier}) - root {root}
- Intended behaviour (spec):
{spec}
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): {chain}
- Called from: {callers}
{known}
CODE (only these functions are under review; STUBS are context only)
{code}
{stubs}
UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
{unresolved}

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.
"""

_STEP2 = """Here are bugs another reviewer reported for flow {fid}, plus the code. For each, say CONFIRMED /
FALSE ALARM / UNSURE with a one-line reason. Do not add new issues. Judge only from the code given; if a
verdict needs code not shown, say UNSURE and name it.

SPEC:
{spec}

REPORTED BUGS
{reply}

CODE
{code}
"""


class Pack:
    def __init__(self, root: Path, data: Path):
        self.root = root
        self.flows = json.loads((data / "flows.json").read_text(encoding="utf-8"))
        self.funcs = json.loads((data / "functions.json").read_text(encoding="utf-8"))
        self.callers = json.loads((data / "callers.json").read_text(encoding="utf-8"))
        self.by_id = {f["id"]: f for f in self.flows}
        self.specs = self._specs(data)
        self._findings: list[tuple[str, str, set[str]]] | None = None

    # ---- spec cards -------------------------------------------------------------------------
    def _specs(self, data: Path):
        out = []
        d = data / "specs"
        if d.is_dir():
            import yaml
            for p in sorted(d.glob("*.yaml")):
                out.extend(yaml.safe_load(p.read_text(encoding="utf-8")) or [])
        return out

    def spec_for(self, quals: list[str]) -> str:
        mods = {q.split(":")[0] for q in quals}
        hits = [s for s in self.specs if any(m == s["match"] or m.startswith(s["match"] + ".") for m in mods)]
        if not hits:
            return "  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)"
        lines = []
        for s in hits:
            lines.append(f"  [{s['match']}] (authority: {s.get('authority', 'n/a')})")
            lines.extend(f"  - {b}" for b in s["spec"])
        return "\n".join(lines)

    # ---- known findings ---------------------------------------------------------------------
    def known_for(self, quals: list[str]) -> str:
        if self._findings is None:
            self._findings = []
            fp = self.root / "docs" / "current-findings.md"
            if fp.is_file():
                text = fp.read_text(encoding="utf-8", errors="replace")
                for m in re.finditer(r"^### (F-\d+) . (.*?)\n(.*?)(?=^### |\Z)", text, re.S | re.M):
                    paths = set(re.findall(r"[\w./\\-]+\.py", m.group(3)))
                    self._findings.append((m.group(1), m.group(2)[:140], {Path(p).name for p in paths}))
        names = {Path(self.funcs[q]["file"]).name for q in quals}
        hit = [f"- {i}: {t}" for i, t, ps in self._findings if ps & names]
        if not hit:
            return ""
        return "KNOWN (already recorded - do NOT re-report these):\n" + "\n".join(hit[:12]) + "\n"

    # ---- code -------------------------------------------------------------------------------
    def _lines(self, rel: str) -> list[str]:
        return (self.root / rel).read_text(encoding="utf-8-sig", errors="replace").splitlines()

    def code_for(self, quals: list[str], window: dict | None = None) -> str:
        """Source of the non-trivial functions; `window` {qual: (a, b)} limits a huge function to lines a..b."""
        blocks = []
        for q in quals:
            f = self.funcs[q]
            if f["skip"]:
                continue
            ls = self._lines(f["file"])
            a, b = (window or {}).get(q, (f["line"], f["end"]))
            body = "\n".join(f"{n:>5}| {ls[n - 1]}" for n in range(a, b + 1))
            note = ""
            if (a, b) != (f["line"], f["end"]):
                note = (f"  [WINDOW {a}-{b} of a {f['end'] - f['line'] + 1}-line function: names defined above "
                        f"line {a} are out of view - list them under Need to see, do not guess]")
                if a > f["line"]:       # keep the signature visible
                    head = "\n".join(f"{n:>5}| {ls[n - 1]}" for n in range(f["line"], min(f["line"] + 6, f["end"]) + 1))
                    body = head + "\n  ...\n" + body
            blocks.append(f"### {q}  ({f['file']}:{f['line']}-{f['end']}){note}\n{body}")
        return "\n\n".join(blocks)

    def windows(self, quals: list[str], size: int, overlap: int = 30) -> list[dict]:
        """[] when no function exceeds `size` lines, else one {qual: (a, b)} window per packet part."""
        parts = []
        for q in quals:
            f = self.funcs[q]
            if f["skip"] or f["end"] - f["line"] + 1 <= size:
                continue
            a = f["line"]
            while True:
                b = min(a + size - 1, f["end"])
                parts.append({q: (a, b)})
                if b == f["end"]:
                    break
                a = b - overlap + 1
        return parts

    def stub(self, q: str) -> str:
        f = self.funcs.get(q)
        if not f:
            return f"- {q}"
        ls = self._lines(f["file"])
        sig = ls[f["line"] - 1].strip()
        doc = ""
        try:
            node = ast.parse("\n".join(_dedent(ls[f["line"] - 1:f["end"]]))).body[0]
            d = ast.get_docstring(node)
            doc = (d or "").strip().splitlines()[0][:120] if d else ""
        except Exception:
            pass
        return f"- {q}  {f['file']}:{f['line']}  `{sig}`" + (f"  - {doc}" if doc else "")

    # ---- flow -------------------------------------------------------------------------------
    def reviewable(self, fl) -> bool:
        return any(not self.funcs[q]["skip"] for q in fl["functions"])

    def render_flow(self, fid: str, known: bool = True, window: dict | None = None, label: str = "") -> str:
        fl = self.by_id[fid]
        qs = fl["functions"]
        inset = set(qs)
        chain_parts = []
        for q in qs:
            tag = "" if any(q in self.funcs[o]["calls"] for o in qs if o != q) or q == qs[0] else " [i]"
            chain_parts.append(q.split(":")[1] + tag)
        callers = sorted({c for q in qs for c in self.callers.get(q, []) if c not in inset})[:5]
        stubs, seen = [], set()
        for q in qs:
            for c in self.funcs[q]["calls"] + self.funcs[q]["inferred"]:
                if c not in inset and c not in seen and len(stubs) < 12:
                    seen.add(c)
                    stubs.append(self.stub(c))
        unres = sorted({u for q in qs for u in self.funcs[q]["unresolved"]})[:30]
        skipped = [q for q in qs if self.funcs[q]["skip"]]
        stub_txt = ("STUBS (callees outside this flow - signature + first docstring line only)\n" + "\n".join(stubs)
                    + "\n") if stubs else ""
        if skipped:
            stub_txt += "TRIVIAL (omitted, <= 4 lines): " + ", ".join(q.split(":")[1] for q in skipped) + "\n"
        code = self.code_for(qs, window)
        if window:      # one window of a huge function: other small functions ride on part 1 only
            code = self.code_for([q for q in qs if q in window] + ([] if label.endswith("#1") else []), window)
        return _STEP1.format(
            project=_PROJECT, fid=fid + label, tier=fl["tier"], root=fl["root"], spec=self.spec_for(qs),
            chain=" -> ".join(chain_parts), callers=", ".join(callers) or "(none in repo - entry point or dead code)",
            known=self.known_for(qs) if known else "", code=code, stubs=stub_txt,
            unresolved=", ".join(unres) or "(none)")

    def render_crosscheck(self, fid: str, reply: str) -> str:
        qs = self.by_id[fid]["functions"]
        return _STEP2.format(fid=fid, spec=self.spec_for(qs), reply=reply.strip(), code=self.code_for(qs))


def _emit(p: "Pack", fid: str, known: bool, size: int) -> None:
    parts = p.windows(p.by_id[fid]["functions"], size)
    bar = "=" * 30
    if not parts:
        print("\n" + f"{bar} PACKET {fid} {bar}" + "\n")
        print(p.render_flow(fid, known=known))
        return
    for k, w in enumerate(parts, 1):
        lab = f"#{k}/{len(parts)}"
        print("\n" + f"{bar} PACKET {fid}{lab} {bar}" + "\n")
        print(p.render_flow(fid, known=known, window=w, label=lab))


def _dedent(lines: list[str]) -> list[str]:
    if not lines:
        return lines
    ind = len(lines[0]) - len(lines[0].lstrip())
    return [l[ind:] if l[:ind].strip() == "" else l for l in lines]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--root", default=str(_REPO), help="checkout the source is read from (clean BASE worktree)")
    ap.add_argument("--data", default=None, help="flow_review dir (default <root>/flow_review)")
    ap.add_argument("--flow")
    ap.add_argument("--batch")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--list")
    ap.add_argument("--crosscheck")
    ap.add_argument("--reply")
    ap.add_argument("--no-known", action="store_true")
    ap.add_argument("--max-fn-lines", type=int, default=350, help="functions longer than this are sent in overlapping windows")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")   # packets carry source text; cp1252 consoles choke
    root = Path(a.root).resolve()
    p = Pack(root, Path(a.data) if a.data else root / "flow_review")
    if a.list:
        for fl in p.flows:
            if fl["tier"] == a.list and p.reviewable(fl):
                print(fl["id"], len(fl["functions"]), fl["root"])
    elif a.flow:
        _emit(p, a.flow, not a.no_known, a.max_fn_lines)
    elif a.batch:
        ids = [f["id"] for f in p.flows if f["tier"] == a.batch and p.reviewable(f)][a.start:a.start + a.n]
        for i in ids:
            print(f"\n{'=' * 30} PACKET {i} {'=' * 30}\n")
            print(p.render_flow(i, known=not a.no_known))
    elif a.crosscheck:
        print(p.render_crosscheck(a.crosscheck, Path(a.reply).read_text(encoding="utf-8")))
    else:
        ap.error("one of --flow/--batch/--list/--crosscheck is required")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
