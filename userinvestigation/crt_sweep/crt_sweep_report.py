"""Summarise the CRT sweep: per knob x value, both windows, vs the gate-on baselines."""
import json
import sys
from collections import defaultdict
from pathlib import Path

S = Path(__file__).parent / "sweep"
base = {}
for w in "AB":
    line = next(l for l in (S / f"{w}_base_gateon.log").read_text(encoding="utf-8", errors="replace").splitlines()
                if l.startswith("RESULT ")) if (S / f"{w}_base_gateon.log").exists() else None
    base[w] = json.loads(line[7:])
rows = [json.loads(l) for l in (S / "results.jsonl").read_text(encoding="utf-8").splitlines() if l]
by = defaultdict(dict)
for r in rows:
    by[(r["knob"], r["value"])][r["window"]] = r


def cell(r):
    if "error" in r:
        return "ERROR " + r["error"][-120:].replace("\n", " ")
    f = r.get("funnel_counts") or {}
    return (f'setups={r["total_setups"]} trades={r["approved_trades"]} rej={r["rejected_trades"]} '
            f'netR={r["total_pnl_rr_net"]} tp2={r["tp2_hits"]} RETEST={f.get("RETEST")} '
            f'EXPANSION={f.get("EXPANSION")} DISP={f.get("DISPLACEMENT")} rej_reasons={r["rejection_reasons"]}')


print("BASE A:", cell(base["A"]))
print("BASE B:", cell(base["B"]))
same = []
for (k, v), d in sorted(by.items()):
    a, b = d.get("A", {}), d.get("B", {})
    ident = all(x.get("funnel_counts") == base[w].get("funnel_counts") and
                x.get("approved_trades") == base[w].get("approved_trades") for w, x in (("A", a), ("B", b)))
    if ident:
        same.append(f"{k}={v}")
        continue
    print(f"\n{k} = {v}")
    print("  A:", cell(a))
    print("  B:", cell(b))
print("\nIDENTICAL TO BASELINE IN BOTH WINDOWS:", same)
tot = defaultdict(lambda: [0, 0, 0.0, 0])
for (k, v), d in by.items():
    for w, x in d.items():
        if "error" not in x:
            t = tot[(k, v)]
            t[0] += x["total_setups"]; t[1] += x["approved_trades"]; t[2] += x["total_pnl_rr_net"]; t[3] += x["tp2_hits"]
print("\nPOOLED (A+B, ~3.6 months): knob=value setups trades netR tp2")
for (k, v), t in sorted(tot.items(), key=lambda kv: -kv[1][1]):
    print(f"  {k}={v}: {t[0]} {t[1]} {round(t[2], 3)} {t[3]}")
