"""ONE-SHOT test of the pre-registered H4 with-trend swing turn on 2023-05..2024-11-19 (unseen by swing_legs.py).
Pre-registration: assistant_project.md entry "PRE-REGISTRATION ... H4 with-trend swing turn" (2026-11-28 IST).
zigzag / walk / trend split are copied unchanged from swing_legs.py; only the data source and theta=3 differ."""
import random, sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, "src")
from execution.primitives.forward_walk import walk_prices
from features.market_calendar import calendar_for_instrument
from research.indicators import atr
from research.resample import resample
from research.study.stack_pooled import _utc
from runtime.backtest_v2 import CandleLoader

HERE = Path(__file__).parent
log = open(HERE / "swing_trend_oos.log", "w", encoding="utf-8")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()

SRC = "data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv"; END = date(2024, 11, 19)
m15 = [c for c in CandleLoader(SRC, "XAUUSD", timeframe="M15").stream() if _utc(c.timestamp).date() <= END]
bars = resample(m15, "H4", calendar_for_instrument("XAUUSD"))
H = np.array([b.high for b in bars]); L = np.array([b.low for b in bars]); C = np.array([b.close for b in bars])
A = np.array([atr(bars[max(0, i - 14): i + 1], 14) for i in range(len(bars))])
say(f"M15 {len(m15)}  H4 bars {len(bars)}  {bars[0].timestamp} .. {bars[-1].timestamp}; median ATR ${np.median(A[14:]):.1f}")
MAXF, RR, THETA = 60, 2.0, 3


def zigzag(theta):
    piv = []
    d = 1 if C[15] >= C[14] else -1; ei, ep = 14, (H[14] if d == 1 else L[14])
    for i in range(15, len(bars)):
        if d == 1:
            if H[i] > ep: ei, ep = i, H[i]; continue
            if ep - L[i] >= theta * A[i]:
                piv.append((ei, ep, "H", i)); d, ei, ep = -1, i, L[i]
        else:
            if L[i] < ep: ei, ep = i, L[i]; continue
            if H[i] - ep >= theta * A[i]:
                piv.append((ei, ep, "L", i)); d, ei, ep = 1, i, H[i]
    return piv


def walk(i, direction, stop):
    e = C[i]; sl = e - stop if direction == "long" else e + stop; tp = e + RR * stop if direction == "long" else e - RR * stop
    fut = bars[i + 1: i + 1 + MAXF]
    if len(fut) < MAXF: return None
    o = walk_prices(direction, e, sl, tp, fut, entry_index=i, max_forward=MAXF).outcome
    return o.rr_achieved, o.outcome == "TP_HIT"


def stats(rs):
    r = np.array([x[0] for x in rs]); w = np.array([x[1] for x in rs])
    return len(r), w.mean(), r.mean(), r.std() / np.sqrt(len(r))


piv = zigzag(THETA)
trades = {"with": [], "against": [], "all": []}; stops = []
for j, (pi, pp, pk, ci) in enumerate(piv):
    direction = "short" if pk == "H" else "long"; stop = abs(C[ci] - pp)
    if stop <= 0: continue
    r = walk(ci, direction, stop)
    if r is None: continue
    stops.append(stop / A[ci]); trades["all"].append(r)
    same = [q for q in piv[:j] if q[2] == pk][-1:]; other = [q for q in piv[:j] if q[2] != pk][-2:]
    if same and len(other) == 2:
        down = pp < same[0][1] and other[1][1] < other[0][1]; up = pp > same[0][1] and other[1][1] > other[0][1]
        trend = "down" if down else "up" if up else None
        if trend: trades["with" if (trend == "down") == (direction == "short") else "against"].append(r)
rng = random.Random(7); nul = []
while len(nul) < 4000:
    i = rng.randrange(15, len(bars) - MAXF - 1); r = walk(i, rng.choice(("long", "short")), rng.choice(stops) * A[i])
    if r: nul.append(r)
say(f"theta {THETA}: {len(piv)} pivots; stop median {np.median(stops):.2f} ATR")
S = {k: stats(v) for k, v in trades.items()}; S["random"] = stats(nul)
for k, (n, w, m, se) in S.items(): say(f"  {k:8s} n {n:4d}  2R rate {w:.3f}  mean R {m:+.3f} ±{se:.3f}")
nw, _, mw, sw = S["with"]; _, _, mn, sn = S["random"]; _, _, ma, sa = S["against"]
d = mw - mn; sd = np.hypot(sw, sn)
say(f"PRIMARY with - random {d:+.3f} ±{sd:.3f} ({d / sd:+.2f} errors); with mean R {mw:+.3f}")
say(f"  -> {'PASS' if d > 2 * sd and mw > 0 else 'FAIL'} (pre-registered: diff > 2 errors AND with mean R > 0)")
say(f"secondary with - against {mw - ma:+.3f} ±{np.hypot(sw, sa):.3f}")
log.close()
