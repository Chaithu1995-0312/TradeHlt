"""H4 swing-leg measurement (scratch, read-only, TRAINING bars only, cut 2026-08-20). 2026-11-28.

Owner asked: decode the up/down swing sequence seen on the Sep-Oct 2026 chart, measured on training data.
Pre-registered here before running:
  Swing = causal ATR zigzag on H4 (research.resample of the train M15 join, stack_pooled.forward_candles).
  A turn is CONFIRMED at the first bar whose low (high) is theta*ATR14 beyond the running extreme;
  a bar that makes a new extreme is not also checked for a reversal (no same-bar ambiguity).
  theta in {2, 3, 4}. ATR = research.indicators.atr (simple mean TR, 14), trailing, known at the bar.
Questions:
  Q1 sizes: up vs down leg size (ATR units, $), duration.
  Q2 memory: Spearman(size_i, size_{i+1}) vs 2,000 shuffles of the size order.
  Q3 tradable part: at confirmation close, enter in the new leg's direction, stop at the pivot extreme,
     target 2R, max 60 H4 bars, canonical walk_prices (intrabar_fixed, production tie-break). GROSS, no cost.
     Null: random H4 bars, random direction, stop distance drawn from the same stop-in-ATR distribution.
     Split: with the swing trend (last two pivots of each type stepping the same way) vs against.
"""
import json, random, sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, "src")
from scipy.stats import spearmanr
from execution.primitives.forward_walk import walk_prices
from research.indicators import atr
from research.study import stack_pooled as sp

HERE = Path(__file__).parent
log = open(HERE / "swing_legs.log", "w", encoding="utf-8")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()

FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
ENG = [Path(json.loads((d / "frames_report.json").read_text(encoding="utf-8"))["train_run"]) / "entry_walk" / "engines.json" for d in FR]
CUT = sp.train_cutoff(date(2026, 8, 21))
bars = sp.forward_candles(ENG, "XAUUSD", CUT)["H4"]
H = np.array([b.high for b in bars]); L = np.array([b.low for b in bars]); C = np.array([b.close for b in bars])
A = np.array([atr(bars[max(0, i - 14): i + 1], 14) for i in range(len(bars))])
say(f"H4 bars {len(bars)}  {bars[0].timestamp} .. {bars[-1].timestamp}  (cut {CUT}); median ATR ${np.median(A[14:]):.1f}")
MAXF, RR = 60, 2.0


def zigzag(theta):
    piv = []  # (idx, price, kind, confirm_idx)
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


def summ(rs):
    r = np.array([x[0] for x in rs]); w = np.array([x[1] for x in rs])
    return f"n {len(r):4d}  2R rate {w.mean():.3f} ±{w.std() / np.sqrt(len(w)):.3f}  mean R {r.mean():+.3f} ±{r.std() / np.sqrt(len(r)):.3f}"


rng = random.Random(7)
for theta in (2, 3, 4):
    piv = zigzag(theta)
    legs = []
    for (i1, p1, k1, c1), (i2, p2, k2, c2) in zip(piv, piv[1:]):
        legs.append(dict(dir="up" if k1 == "L" else "down", usd=abs(p2 - p1), atr=abs(p2 - p1) / A[i1], bars=i2 - i1))
    say(f"\n=== theta {theta} ATR: {len(piv)} pivots, {len(legs)} legs ===")
    for dname in ("up", "down"):
        g = [l for l in legs if l["dir"] == dname]
        say(f"  {dname:4s} legs {len(g):3d}  size ${np.mean([l['usd'] for l in g]):6.1f}  {np.mean([l['atr'] for l in g]):.2f} ATR"
            f" (median {np.median([l['atr'] for l in g]):.2f})  bars median {np.median([l['bars'] for l in g]):.0f}")
    s = np.array([l["atr"] for l in legs]); rho = spearmanr(s[:-1], s[1:]).correlation
    null = [spearmanr(p[:-1], p[1:]).correlation for p in (np.random.default_rng(k).permutation(s) for k in range(2000))]
    say(f"  Q2 size memory: rho(next, this) {rho:+.3f}; shuffle null 95% [{np.percentile(null, 2.5):+.3f}, {np.percentile(null, 97.5):+.3f}]")
    ext = s[1:] - theta  # part of the next leg beyond the confirmation distance (roughly what is tradable)
    say(f"  next leg beyond theta: median {np.median(ext):.2f} ATR; share >= {2 * theta} ATR (a 2R move at a theta stop) {np.mean(ext >= 2 * theta):.3f}")
    # Q3 trades at confirmation
    trades = {"with": [], "against": [], "all": []}; stops = []
    for j, (pi, pp, pk, ci) in enumerate(piv):
        direction = "short" if pk == "H" else "long"; stop = abs(C[ci] - pp)
        if stop <= 0: continue
        r = walk(ci, direction, stop)
        if r is None: continue
        stops.append(stop / A[ci]); trades["all"].append(r)
        same = [q for q in piv[:j] if q[2] == pk][-1:] ; other = [q for q in piv[:j] if q[2] != pk][-2:]
        if same and len(other) == 2:
            down = pp < same[0][1] and other[1][1] < other[0][1]; up = pp > same[0][1] and other[1][1] > other[0][1]
            trend = "down" if down else "up" if up else None
            if trend: trades["with" if (trend == "down") == (direction == "short") else "against"].append(r)
    nul = []
    while len(nul) < 4000:
        i = rng.randrange(15, len(bars) - MAXF - 1); r = walk(i, rng.choice(("long", "short")), rng.choice(stops) * A[i])
        if r: nul.append(r)
    say(f"  Q3 enter at the turn, stop at the pivot, 2R (gross): stop median {np.median(stops):.2f} ATR")
    for k in ("all", "with", "against"): say(f"     {k:8s} {summ(trades[k])}")
    say(f"     random   {summ(nul)}")
log.close()
