"""CRT-SWEEP-XAUUSD-V1: textbook H4 CRT setups taken only while TradeHlt's CRT engine is in SWEEP.

Inputs: an MT5 XAUUSD M15 CSV (server time, columns timestamp,open,high,low,close,volume,spread) and the
per-bar engine trace (bars.jsonl from hlt_cases.py: one row per bar index with "before" = engine state
when the bar arrived). Output: JSON with every setup, the filter decision, the account-rule simulation
and net R after the bar's spread.

Setup rules are scan.py's (missed_trades_real_gold), unchanged:
  C1 = an H4 candle (server clock buckets). C2 = next H4 wicks beyond exactly one side of C1 and closes
  back inside it. C3 = next H4; no gap > 8 h between the three. Entry = open of the first M15 bar of C3
  whose UTC open is in London 07:00-09:59 or NY 13:00-15:59, price still between SL and TP.
  SL = C2 extreme +/- 0.50, TP = C1's other extreme, skip if RR < 1.5 at entry.
Filter (the hypothesis): the engine state before the entry bar is SWEEP.
Account rules (as scan.py): one trade open, at most 2 per UTC day, stop for the day after -2R,
flat at Fri 20:00 UTC; SL first if SL and TP fall in the same bar.
Net R = gross R - spread at entry (points x 0.01 USD) / stop distance.
Usage: crt_sweep_rule.py CSV BARS_JSONL OUT_JSON [--from YYYY-MM-DD] [--no-filter]
"""
import csv, json, sys
from datetime import datetime, timedelta

args = sys.argv[1:]
F, BARS, OUT = args[:3]
START = datetime.fromisoformat(args[args.index("--from") + 1]) if "--from" in args else None
FILTER = "--no-filter" not in args


def to_utc(ts):  # IC Markets-style server: UTC+3 during US DST, else UTC+2
    y = ts.year
    mar = datetime(y, 3, 8); mar += timedelta(days=(6 - mar.weekday()) % 7)
    nov = datetime(y, 11, 1); nov += timedelta(days=(6 - nov.weekday()) % 7)
    return ts - timedelta(hours=3 if mar <= ts < nov else 2)


bars = []
for r in csv.DictReader(open(F)):
    ts = datetime.fromisoformat(r["timestamp"])
    bars.append(dict(ts=ts, utc=to_utc(ts), o=float(r["open"]), h=float(r["high"]), l=float(r["low"]),
                     c=float(r["close"]), spread=float(r.get("spread") or 0) * 0.01))
state = {}
for line in open(BARS):
    row = json.loads(line)
    state[row["i"]] = row["before"]

h4 = {}
for i, b in enumerate(bars):
    k = b["ts"].replace(hour=b["ts"].hour // 4 * 4, minute=0)
    d = h4.setdefault(k, dict(k=k, o=b["o"], h=b["h"], l=b["l"], c=b["c"], i0=i, i1=i))
    d["h"] = max(d["h"], b["h"]); d["l"] = min(d["l"], b["l"]); d["c"] = b["c"]; d["i1"] = i
H = sorted(h4.values(), key=lambda d: d["k"])


def in_sess(u):
    t = u.hour * 60 + u.minute
    return "London" if 420 <= t < 600 else "NY" if 780 <= t < 960 else None


cands = []
for a, b2, c3 in zip(H, H[1:], H[2:]):
    if (b2["k"] - a["k"]) > timedelta(hours=8) or (c3["k"] - b2["k"]) > timedelta(hours=8):
        continue
    up, dn = b2["h"] > a["h"], b2["l"] < a["l"]
    if up == dn or not a["l"] < b2["c"] < a["h"]:
        continue
    side = "SHORT" if up else "LONG"
    sl = b2["h"] + 0.5 if up else b2["l"] - 0.5
    tp = a["l"] if up else a["h"]
    for i in range(c3["i0"], c3["i1"] + 1):
        s = in_sess(bars[i]["utc"])
        if not s:
            continue
        e = bars[i]["o"]
        risk = (sl - e) if up else (e - sl); rew = (e - tp) if up else (tp - e)
        if risk <= 0 or rew <= 0:
            break
        cands.append(dict(side=side, c1=str(a["k"]), entry_i=i, entry_server=str(bars[i]["ts"]),
                          entry_utc=str(bars[i]["utc"]), session=s, entry=e, sl=round(sl, 2), tp=tp,
                          rr=round(rew / risk, 2), stop=round(risk, 2), spread=bars[i]["spread"],
                          engine_state=state.get(i, "NO_TRACE")))
        break

out, busy_until, day = [], None, {}
for c in cands:
    i = c["entry_i"]; u = bars[i]["utc"]
    if START and u < START:
        continue
    if FILTER and c["engine_state"] != "SWEEP":
        c["skip"] = f"engine {c['engine_state']}"; out.append(c); continue
    if busy_until and bars[i]["ts"] <= busy_until:
        c["skip"] = "already in a trade"; out.append(c); continue
    dd = day.setdefault(u.date(), dict(n=0, r=0.0))
    if c["rr"] < 1.5:
        c["skip"] = f"RR {c['rr']} < 1.5"; out.append(c); continue
    if dd["n"] >= 2 or dd["r"] <= -2:
        c["skip"] = "daily cap"; out.append(c); continue
    res = None
    for j in range(i, len(bars)):
        b = bars[j]; uj = b["utc"]
        if uj.weekday() == 4 and uj.hour >= 20 or uj.weekday() > 4:
            res, xi, px = "FRI_CLOSE", j, b["o"]; break
        hit_sl = b["h"] >= c["sl"] if c["side"] == "SHORT" else b["l"] <= c["sl"]
        hit_tp = b["l"] <= c["tp"] if c["side"] == "SHORT" else b["h"] >= c["tp"]
        if hit_sl:
            res, xi, px = "SL", j, c["sl"]; break
        if hit_tp:
            res, xi, px = "TP", j, c["tp"]; break
    if res is None:
        c["skip"] = "open at end of data"; out.append(c); continue
    r = ((c["entry"] - px) if c["side"] == "SHORT" else (px - c["entry"])) / c["stop"]
    c.update(exit=res, exit_utc=str(bars[xi]["utc"]), R=round(r, 3), R_net=round(r - c["spread"] / c["stop"], 3))
    busy_until = bars[xi]["ts"]; dd["n"] += 1; dd["r"] += c["R_net"]
    out.append(c)
json.dump(out, open(OUT, "w"), indent=1)
taken = [c for c in out if "R" in c]
if taken:
    import math
    def st(rs):
        n = len(rs); mu = sum(rs) / n
        sd = math.sqrt(sum((x - mu) ** 2 for x in rs) / (n - 1)) if n > 1 else 0
        return f"n={n} mean={mu:+.3f}R total={sum(rs):+.2f}R t={mu / (sd / math.sqrt(n)) if sd else 0:.2f}"
    print("gross", st([c["R"] for c in taken]))
    print("net  ", st([c["R_net"] for c in taken]))
