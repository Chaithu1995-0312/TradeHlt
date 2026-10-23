"""Tier D batch planner + packer (EPIC-86, owned by the tier-D session).

  plan_D.py plan           -> (re)write batch_plan_D.json + ledger_D.jsonl (status never moves backwards)
  plan_D.py pack NN        -> write packets/D_batchNN.md from the clean worktree, mark flows PACKET_ISSUED
  plan_D.py status         -> flows by status

Reads flows.json/functions.json; source is read from --root (clean BASE worktree). Never runs a reviewed script.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FR = REPO / "flow_review"
ROOT_DEFAULT = "C:/Tradelatest-wt-fr86-d"
LINES_PER_BATCH = 1500
RANK = {"PENDING": 0, "PACKET_ISSUED": 1, "GROK_DONE": 2, "CROSSCHECKED": 3, "TESTED": 4, "SKIPPED_TRIVIAL": 9}

STRONG_WRITE = re.compile(r"write_text|write_bytes|\.dump\(|to_csv|to_parquet|open\([^)]*['\"][wa]b?['\"]|shutil\.|os\.replace|\.rename\(|\.unlink\(")
SENSITIVE = re.compile(r"configs/|configs\\|promot|registry|models/|ACTIVE_VERSION|current-findings|jsonl")
GOV_FAMILIES = ("scripts/governance", "scripts/maintenance", "scripts/data", "scripts/training", "scripts/control_plane",
                "scripts/live", "scripts/export", "scripts/portfolio", "scripts/backtest")


FAM_ORDER = ["scripts/governance", "scripts/maintenance", "scripts/data", "scripts/training"]


def famkey(f: str):
    return (FAM_ORDER.index(f) if f in FAM_ORDER else len(FAM_ORDER), f)


def family(path: str) -> str:
    p = path.split("/")
    return "/".join(p[:2]) if len(p) > 2 else path


def load():
    flows = [f for f in json.load(open(FR / "flows.json", encoding="utf-8")) if f["tier"] == "D"]
    fn = json.load(open(FR / "functions.json", encoding="utf-8"))
    return flows, fn


def cited_scripts() -> set[str]:
    txt = (REPO / "docs" / "current-findings.md").read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"((?:scripts|tools)/[\w/\.\-]+\.py)", txt))


def wave_of(files: set[str], writes: bool, sens: bool, cited: bool) -> int:
    fams = {family(f) for f in files}
    if any(f.startswith(GOV_FAMILIES) for f in files) and (writes or sens):
        return 1
    if writes and sens:
        return 1
    if cited and (writes or sens):
        return 1
    if any(f.startswith("tools/") for f in files) or any("/_tmp" in f or f.startswith("scripts/_tmp") or "/tmp" in f for f in files):
        return 3
    if writes or sens or cited:
        return 2
    return 3


def old_ledger() -> dict:
    p = FR / "ledger_D.jsonl"
    out = {}
    if p.exists():
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                out[r["flow"]] = r
    return out


def plan():
    flows, fn = load()
    cited = cited_scripts()
    old = old_ledger()
    rows = []
    for f in flows:
        fs = [fn[q] for q in f["functions"] if q in fn]
        nt = [x for x in fs if not x["skip"]]
        files = {x["file"] for x in fs}
        if not nt:
            rows.append({"flow": f["id"], "wave": 4, "lines": 0, "fam": family(fs[0]["file"]) if fs else "?", "file": sorted(files)[0] if files else "", "reviewable": False})
            continue
        txt = ""
        for x in nt:
            txt += "\n".join((REPO / x["file"]).read_text(encoding="utf-8", errors="replace").splitlines()[x["line"] - 1:x["end"]]) + "\n"
        lines = sum(x["end"] - x["line"] + 1 for x in nt)
        w = wave_of(files, bool(STRONG_WRITE.search(txt)), bool(SENSITIVE.search(txt)), bool(files & cited))
        rows.append({"flow": f["id"], "wave": w, "lines": lines, "fam": family(nt[0]["file"]), "file": nt[0]["file"], "reviewable": True})
    rev = sorted((r for r in rows if r["reviewable"]), key=lambda r: (r["wave"], famkey(r["fam"]), r["file"], r["flow"]))
    batches, cur, n = [], [], 0
    for r in rev:
        newwave = cur and cur[0]["wave"] != r["wave"]
        if cur and (newwave or n + r["lines"] > LINES_PER_BATCH or len(cur) >= 12):
            batches.append(cur); cur, n = [], 0
        cur.append(r); n += r["lines"]
    if cur:
        batches.append(cur)
    plan_ = []
    bmap = {}
    for i, b in enumerate(batches):
        plan_.append({"batch": i, "file": f"D_batch{i:02d}.md", "wave": b[0]["wave"], "lines": sum(r["lines"] for r in b),
                      "families": sorted({r["fam"] for r in b}), "flows": [r["flow"] for r in b]})
        for r in b:
            bmap[r["flow"]] = i
    (FR / "batch_plan_D.json").write_text(json.dumps(plan_, indent=1), encoding="utf-8")
    out = []
    for r in sorted(rows, key=lambda r: r["flow"]):
        prev = old.get(r["flow"], {})
        st = "PENDING" if r["reviewable"] else "SKIPPED_TRIVIAL"
        if prev.get("status") == "PACKET_ISSUED" and not prev.get("handed"):
            prev = {}   # a packet is only sticky once the user has pasted it (not tracked) -> re-plan may renumber
        if RANK.get(prev.get("status", "PENDING"), 0) > RANK[st]:
            st = prev["status"]
        out.append({"flow": r["flow"], "tier": "D", "family": r["fam"], "wave": r["wave"], "lines": r["lines"],
                    "reviewable": r["reviewable"], "status": st, "batch": bmap.get(r["flow"]),
                    "packet": prev.get("packet"), "issued": prev.get("issued"), "grok_done": prev.get("grok_done"),
                    "crosschecked": prev.get("crosschecked"), "bugs": prev.get("bugs", [])})
    (FR / "ledger_D.jsonl").write_text("\n".join(json.dumps(r) for r in out) + "\n", encoding="utf-8")
    print(f"flows {len(rows)} reviewable {len(rev)} batches {len(batches)}")
    for w in (1, 2, 3):
        bs = [p for p in plan_ if p["wave"] == w]
        print(f"wave D{w}: {len(bs)} batches, {sum(len(p['flows']) for p in bs)} flows, {sum(p['lines'] for p in bs)} lines")


def pack(nn: int, root: str):
    plan_ = json.load(open(FR / "batch_plan_D.json", encoding="utf-8"))
    b = plan_[nn]
    sys.path.insert(0, str(REPO / "scripts" / "analysis"))
    import pack_flow_review as pf
    p = pf.Pack(Path(root).resolve(), FR)
    header = (f"EPIC-86 TIER D batch {nn:02d} (wave D{b['wave']}): {len(b['flows'])} flows, ~{b['lines']} lines.\n"
              "TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, "
              "wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions "
              "outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.\n")
    buf = io.StringIO()
    with redirect_stdout(buf):
        for fid in b["flows"]:
            pf._emit(p, fid, True, 350)
    text = header + "\n" + buf.getvalue()
    (FR / "packets" / b["file"]).write_bytes(text.encode("utf-8"))
    rows = [json.loads(l) for l in (FR / "ledger_D.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        if r["flow"] in b["flows"] and RANK[r["status"]] < RANK["PACKET_ISSUED"]:
            r["status"], r["packet"], r["issued"] = "PACKET_ISSUED", b["file"], str(date.today())
    (FR / "ledger_D.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    print(b["file"], len(text), "chars")


def status():
    rows = [json.loads(l) for l in (FR / "ledger_D.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    c = {}
    for r in rows:
        c[r["status"]] = c.get(r["status"], 0) + 1
    print("TIER D flows by status:", " · ".join(f"{k} {c.get(k, 0)}" for k in ["PENDING", "PACKET_ISSUED", "GROK_DONE", "CROSSCHECKED", "TESTED", "SKIPPED_TRIVIAL"]), f"(total {len(rows)})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "pack", "status"])
    ap.add_argument("n", nargs="?", type=int)
    ap.add_argument("--root", default=ROOT_DEFAULT)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    {"plan": plan, "status": status}.get(a.cmd, lambda: pack(a.n, a.root))()
