"""Pool run_link.py outputs: walked outcomes by CRT step (overall, by month, by direction) + trade parity.

argv: <dir containing one run_link output folder per window> [out json]
Gross R, TP2 final. Events of one setup overlap (sweep -> displacement -> ... share one move), so the
mean's standard error is shown for scale only, not as a test.
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ORDER = ("SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION")
root = Path(sys.argv[1])
rows, parity, setups = [], [], {}
for d in sorted(p for p in root.iterdir() if (p / "report.json").exists()):
    rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
    setups[d.name] = rep["backtest"]
    parity += [dict(p, window=d.name) for p in rep["trade_parity"]]
    for r in csv.DictReader(open(d / "linked_events.csv", encoding="utf-8")):
        r["window"] = d.name
        rows.append(r)


def _mean_se(w):
    n = len(w)
    mean = sum(w) / n if n else None
    se = (math.sqrt(sum((x - mean) ** 2 for x in w) / (n - 1)) / math.sqrt(n)) if n > 1 else None
    return (None if mean is None else round(mean, 4)), (None if se is None else round(se, 4))


def stats(rs):
    """barrier = plain TP2/stop walk; eng = engine position service (adds structural/TTL exits)."""
    w = [float(r["rr_gross"]) for r in rs if r.get("walk_status") == "WALKED"]
    e = [float(r["eng_rr"]) for r in rs if r.get("eng_rr") not in (None, "")]
    n = len(w)
    tp2 = sum(1 for r in rs if r.get("exit_kind") == "TP_HIT")
    stop = sum(1 for r in rs if r.get("exit_kind") == "SL_HIT")
    mean, se = _mean_se(w)
    emean, ese = _mean_se(e)
    exits = {}
    for r in rs:
        if r.get("eng_exit"):
            exits[r["eng_exit"]] = exits.get(r["eng_exit"], 0) + 1
    return dict(events=len(rs), walked=n, tp2=tp2, stop=stop, timeout=n - tp2 - stop,
                tp2_rate=round(tp2 / n, 4) if n else None, mean_R=mean, se=se, sum_R=round(sum(w), 3),
                eng_walked=len(e), eng_mean_R=emean, eng_se=ese, eng_sum_R=round(sum(e), 3),
                eng_exits=exits)


out = {"break_even_tp2_rate_at_2R": round(1 / 3, 4), "setups_per_window": setups,
       "overall": {}, "by_direction": {}, "by_window": defaultdict(dict), "trade_parity": parity}
for s in ORDER:
    rs = [r for r in rows if r["state"] == s]
    out["overall"][s] = stats(rs)
    for side in ("long", "short"):
        out["by_direction"][f"{s}|{side}"] = stats([r for r in rs if r["direction"] == side])
    for wdw in sorted({r["window"] for r in rows}):
        out["by_window"][wdw][s] = stats([r for r in rs if r["window"] == wdw])
text = json.dumps(out, indent=1, default=str)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(text, encoding="utf-8")
print(text)
