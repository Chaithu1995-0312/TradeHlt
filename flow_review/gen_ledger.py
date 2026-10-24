"""Build flow_review/ledger.jsonl (one status row per flow) and the next Tier-A Grok batches.

Usage: venv\\Scripts\\python.exe flow_review/gen_ledger.py [--packets N]
Status ladder (never moves backwards on a rerun): PENDING < PACKET_ISSUED < GROK_DONE < CROSSCHECKED < TESTED.
SKIPPED_TRIVIAL = every function in the flow is marked skip (nothing to review).
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parent
REPO = R.parent
BASE = Path(r"C:\Tradelatest-wt-fr86-base")
RANK = {"PENDING": 0, "PACKET_ISSUED": 1, "GROK_DONE": 2, "CROSSCHECKED": 3, "TESTED": 4}
PRIORITY = ["runtime", "core", "engines", "execution", "strategies", "features", "config_layer",
            "inout", "live", "regime", "portfolio", "structure"]
# batches whose Grok reply has been received and cross-checked
REPLIED = {"A_batch0.md": "CROSSCHECKED", "A_batch1.md": "CROSSCHECKED", "A_batch2.md": "CROSSCHECKED", "A_batch3.md": "CROSSCHECKED", "A_batch4.md": "CROSSCHECKED", "A_batch5.md": "CROSSCHECKED", "A_batch7.md": "CROSSCHECKED", "A_batch8.md": "CROSSCHECKED", "A_batch6.md": "CROSSCHECKED", "A_batch9.md": "CROSSCHECKED", "A_batch10.md": "CROSSCHECKED", "A_batch11.md": "CROSSCHECKED", "A_batch12.md": "CROSSCHECKED", "A_batch13.md": "CROSSCHECKED", "A_batch14.md": "CROSSCHECKED", "A_batch15.md": "CROSSCHECKED", "A_batch16.md": "CROSSCHECKED", "A_batch17.md": "CROSSCHECKED", "A_batch18.md": "CROSSCHECKED", "A_batch19.md": "CROSSCHECKED", "A_batch20.md": "CROSSCHECKED", "A_batch21.md": "CROSSCHECKED"}


TASK = """id: {tid}
to: grok
created: 2026-10-24
reply_to: flow_review/handoff/outbox/{tid}.reply.md

Open `flow_review/packets/{packet}`. It holds several review packets; each starts with a banner line
`PACKET <flow id>` and carries its own instructions, code, KNOWN list and reply format. Review EVERY packet in
the file, one after the other, exactly as that packet instructs (semantic review, no style comments, do not
re-report KNOWN items, say "no findings" if there are none). You may read the repo to resolve a "Need to see";
do not edit any file except the reply. Write all replies into the reply file, one section per packet headed
`## PACKET <flow id>`, in the packet's table format. Last line `STATUS: DONE` or `STATUS: BLOCKED - <reason>`.
"""


def pkg(fn, root):
    return fn[root]["file"].split("/")[1]


def packet_flows(name):
    p = R / "packets" / name
    return list(dict.fromkeys(re.findall(r"PACKET (A-\d{4})", p.read_text(encoding="utf-8")))) if p.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--packets", type=int, default=0, help="number of new batch files to pack (6 flows each)")
    ap.add_argument("--first", type=int, default=2, help="index of the first new batch file")
    ap.add_argument("--queue", action="store_true", help="also write a Grok task file per new batch (handoff/inbox/grok)")
    a = ap.parse_args()
    flows = json.load(open(R / "flows.json", encoding="utf-8"))
    fn = json.load(open(R / "functions.json", encoding="utf-8"))
    bugs = [json.loads(l) for l in open(R / "bugs.jsonl", encoding="utf-8") if l.strip()]
    old = {}
    if (R / "ledger.jsonl").exists():
        old = {json.loads(l)["flow"]: json.loads(l) for l in open(R / "ledger.jsonl", encoding="utf-8") if l.strip()}

    derived, where = {}, {}
    for pf in sorted((R / "packets").glob("A_batch*.md")):
        for f in packet_flows(pf.name):
            where.setdefault(f, pf.name)
            derived[f] = REPLIED.get(pf.name, "PENDING")
    # a packet named in a Grok handoff task file counts as issued (reply not yet cross-checked)
    inbox = R / "handoff" / "inbox" / "grok"
    issued = {m for t in inbox.glob("T-grok-*.md")
              for m in re.findall(r"packets/(A_batch\d+\.md)", t.read_text(encoding="utf-8"))}
    for f, name in where.items():
        if name in issued and derived.get(f) == "PENDING":
            derived[f] = "PACKET_ISSUED"
    # a Grok reply whose last line is `checked: <date>` has been cross-checked against source
    outbox = R / "handoff" / "outbox"
    for t in inbox.glob("T-grok-*.md"):
        pk = re.findall(r"packets/(A_batch\d+\.md)", t.read_text(encoding="utf-8"))
        rep = outbox / (t.name.split("_")[0] + ".reply.md")
        if pk and rep.exists() and rep.read_text(encoding="utf-8").rstrip().splitlines()[-1].startswith("checked:"):
            for f, name in where.items():
                if name == pk[0] and RANK.get(derived.get(f), 0) < RANK["CROSSCHECKED"]:
                    derived[f] = "CROSSCHECKED"
    for f in ("A-0311", "A-0312"):            # calibration pilot, full flows
        derived[f] = "CROSSCHECKED"; where[f] = "pilot"
    derived["A-0263"] = "GROK_DONE"; where["A-0263"] = "pilot (part 3 only)"
    by_flow = {}
    for b in bugs:
        for f in re.findall(r"A-\d{4}", b["flow"]):
            by_flow.setdefault(f, []).append(b)
    for f, rows in by_flow.items():
        conf = [r for r in rows if r["verdict"] == "CONFIRMED"]
        if conf and all(r.get("codex_result") or (r.get("fix_status") or "").startswith("FIXED") for r in conf):
            derived[f] = "TESTED"
        elif f not in derived or RANK[derived[f]] < RANK["CROSSCHECKED"]:
            derived[f] = "CROSSCHECKED"

    A = [f for f in flows if f["tier"] == "A"]
    reviewable = lambda f: any(not fn[q]["skip"] for q in f["functions"])
    # new batch files (only flows with no packet yet)
    todo = [f for f in A if reviewable(f) and f["id"] not in where]
    todo.sort(key=lambda f: (PRIORITY.index(pkg(fn, f["root"])) if pkg(fn, f["root"]) in PRIORITY else 99, f["id"]))
    for k in range(a.packets):
        chunk = todo[k * 6:(k + 1) * 6]
        name = f"A_batch{a.first + k}.md"
        out = b""
        for f in chunk:
            r = subprocess.run([sys.executable, str(REPO / "scripts/analysis/pack_flow_review.py"), "--root", str(BASE),
                                "--data", str(R), "--flow", f["id"]], capture_output=True, check=True)
            out += r.stdout.replace(b"\r\n", b"\n")
            where[f["id"]] = name
            derived.setdefault(f["id"], "PENDING")
        (R / "packets" / name).write_bytes(out)
        print(name, [f["id"] for f in chunk])
        if a.queue:
            # lane A owns T-grok-100..299 (other lanes use other ranges)
            nums = [int(m.group(1)) for t in inbox.glob("T-grok-*.md") for m in [re.match(r"T-grok-(\d+)", t.name)]
                    if m and 100 <= int(m.group(1)) <= 299]
            tid = f"T-grok-{max(nums, default=99) + 1:03d}"
            (inbox / f"{tid}_{name[:-3]}.md").write_text(
                TASK.format(tid=tid, packet=name), encoding="utf-8", newline="\n")
            for f in chunk:
                derived[f["id"]] = "PACKET_ISSUED"

    with open(R / "ledger.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for f in sorted(flows, key=lambda f: f["id"]):
            fid = f["id"]
            rev = reviewable(f)
            st = derived.get(fid, "PENDING" if rev else "SKIPPED_TRIVIAL")
            if fid in old and old[fid]["status"] in RANK and RANK[old[fid]["status"]] > RANK.get(st, -1):
                st = old[fid]["status"]
            row = {"flow": fid, "tier": f["tier"], "package": pkg(fn, f["root"]), "root": f["root"],
                   "functions": len(f["functions"]), "reviewable": rev, "status": st,
                   "packet": where.get(fid), "bugs": [b["id"] for b in by_flow.get(fid, [])]}
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    cnt = {}
    for l in open(R / "ledger.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["tier"] == "A":
            cnt[r["status"]] = cnt.get(r["status"], 0) + 1
    print("tier A:", cnt)


if __name__ == "__main__":
    main()
