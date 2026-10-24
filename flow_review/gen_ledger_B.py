"""Build/refresh flow_review/ledger_B.jsonl (one status row per Tier B flow) and print the one-screen status line.

Usage: venv\\Scripts\\python.exe flow_review/gen_ledger_B.py
Status ladder (never moves backwards on a rerun): PENDING < PACKET_ISSUED < GROK_DONE < CROSSCHECKED < TESTED.
SKIPPED_TRIVIAL = every function in the flow is marked skip. Batches: flow_review/packets/B_batchNN.md (flows found by
`PACKET B-xxxx`); GROK_DONE / CROSSCHECKED / TESTED are set by hand in ledger_B.jsonl (this script only raises, never lowers).
Bugs per flow come from bugs_B.jsonl.
"""
import collections
import datetime
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parent
RANK = {"PENDING": 0, "PACKET_ISSUED": 1, "GROK_DONE": 2, "CROSSCHECKED": 3, "TESTED": 4}
TODAY = datetime.date.today().isoformat()
# packets whose Grok reply was received and cross-checked against source
REPLIED = {f"B_batch{n:02d}.md": "CROSSCHECKED" for n in range(1, 13)}
# batches 13+: Grok task T-grok-(300 + batch - 13); checked == its reply file carries a `checked:` line
for _n in range(13, 73):
    _r = R / "handoff" / "outbox" / f"T-grok-{300 + _n - 13:03d}.reply.md"
    if _r.is_file() and any(l.startswith("checked:") for l in _r.read_text(encoding="utf-8", errors="replace").splitlines()):
        REPLIED[f"B_batch{_n:02d}.md"] = "CROSSCHECKED"


def main():
    flows = [f for f in json.loads((R / "flows.json").read_text(encoding="utf-8")) if f["tier"] == "B"]
    funcs = json.loads((R / "functions.json").read_text(encoding="utf-8"))
    old = {}
    lp = R / "ledger_B.jsonl"
    if lp.exists():
        for line in lp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                old[r["flow"]] = r
    batch_of = {}
    for p in sorted((R / "packets").glob("B_batch*.md")):
        for fid in dict.fromkeys(re.findall(r"PACKET (B-\d{4})", p.read_text(encoding="utf-8"))):
            batch_of.setdefault(fid, p.name)
    bugs = collections.defaultdict(list)
    tested = collections.defaultdict(list)
    untested = collections.defaultdict(list)
    bp =R / "bugs_B.jsonl"
    if bp.exists():
        for line in bp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                b = json.loads(line)
                for fid in b["flow"].split("/"):
                    bugs[fid].append(b["id"])
                    if b.get("test_needed"):
                        (tested if b.get("codex_test") else untested)[fid].append(b["id"])
    rows = []
    for f in flows:
        reviewable = any(not funcs[q]["skip"] for q in f["functions"])
        o = old.get(f["id"], {})
        if not reviewable:
            status = "SKIPPED_TRIVIAL"
        else:
            status = "PENDING"
            if f["id"] in batch_of:
                status = REPLIED.get(batch_of[f["id"]], "PACKET_ISSUED")
            if RANK.get(o.get("status"), 0) > RANK[status]:
                status = o["status"]
            if status == "CROSSCHECKED" and tested.get(f["id"]) and not untested.get(f["id"]):
                status = "TESTED"      # every test_needed row of this flow has a recorded failing test
        rows.append({
            "flow": f["id"], "tier": "B", "package": f["functions"][0].split(".")[0], "root": f["root"],
            "functions": len(f["functions"]), "reviewable": reviewable, "status": status,
            "packet": batch_of.get(f["id"]), "issued": o.get("issued") or (TODAY if f["id"] in batch_of else None),
            "bugs": bugs.get(f["id"], []),
        })
    lp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    c = collections.Counter(r["status"] for r in rows)
    print("TIER B  " + "  ".join(f"{k}={c.get(k, 0)}" for k in [*RANK, "SKIPPED_TRIVIAL"]) + f"  total={len(rows)}")


if __name__ == "__main__":
    main()
