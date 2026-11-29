"""S1 (post-entry design, plan file): does the path in the first k bars after entry tell which trades will reach 2R,
and is holding worth more or less than exiting at bar k's close? Scratch, read-only, training windows only. 2026-11-28.

Population: CRT pool (ideas256_pool.parquet, set CRT, own structural stop) and every-bar entries from the same frames
(fixed 1 ATR stop, close fill), sampled to ~20,000 per timeframe. Canonical `level_touches` (forward_walk.py) for the
stop / 2R order over the horizon (96 M15, 24 H1) and for MFE/MAE inside the first k bars; no new bar loop.
Outcome (gross R, sl_first): +2 if 2R touched before the stop, -1 if the stop came first (same bar = stop, production
tie), else the horizon-end close in R. At k (k in 1, 2, 4, 8) only trades still open (neither touched in bars 1..k)
are kept; state = close_R at bar k (and MFE_R so far). For each state: P(2R), and hold - exit = mean final R minus
mean close_R at k. A no-edge (martingale) path gives hold - exit ~ 0; |value| > 2 errors flags a separation.
Usage: s1_post_entry.py [window indexes, e.g. 0]   (default: all 7)"""
import json, random, sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from execution.primitives.forward_walk import level_touches
from research.state_entry.walk import atr_at
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import geometry

HERE = Path(__file__).parent
WIN = [int(x) for x in sys.argv[1:]] or list(range(7))
TAG = "w" + "".join(map(str, WIN)) if sys.argv[1:] else "all"
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
g = geometry(); naive = lambda t: _utc(t).replace(tzinfo=None)
POOL = pd.read_parquet(HERE / "ideas256_pool.parquet"); POOL = POOL[POOL.set == "CRT"]
KS = (1, 2, 4, 8); EB_PER = 20000 // 7
rnd = random.Random(20261128)
log = open(HERE / f"s1_post_entry_{TAG}.log", "w", encoding="utf-8")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()


def trade(bars, s, side, entry, risk, H):
    fut = bars[s + 1: s + 1 + H]
    sg = 1.0 if side == "long" else -1.0
    full = level_touches(side, entry, risk, fut, [2.0], entry_index=s, max_forward=H, caller="s1")
    t2, st = full.levels[0], full.stop
    if t2.production_fill:
        final, kind = 2.0, "WIN"
    elif st.bar is not None:
        final, kind = -1.0, "STOPPED_FIRST" if t2.bar is not None else "LOSS"
    else:
        final, kind = sg * (fut[-1].close - entry) / risk, "TIMEOUT"
    rec = dict(final=final, kind=kind, win=kind == "WIN")
    first = min(b for b in (t2.bar, st.bar) if b is not None) if (t2.bar or st.bar) else H + 1
    for k in KS:
        if first <= k:                     # resolved inside the first k bars: no decision left at bar k
            rec[f"open{k}"] = False; continue
        e = level_touches(side, entry, risk, fut, [2.0], entry_index=s, max_forward=k, caller="s1_k")
        rec[f"open{k}"] = True
        rec[f"c{k}"] = sg * (fut[k - 1].close - entry) / risk
        rec[f"mfe{k}"], rec[f"mae{k}"] = e.mfe / risk, e.mae / risk
    return rec


rows = []
for wi in WIN:
    d = FR[wi]; w = REP[d]["window"]
    L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    for T in ("M15", "H1"):
        _, bars = L[T]; H = ss.HORIZON[T]
        pos = {naive(b.timestamp): i for i, b in enumerate(bars)}
        for r in POOL[(POOL.w == wi) & (POOL["T"] == T)].itertuples():
            s = int(r.row)
            if s + 1 + H > len(bars): continue
            rows.append(dict(set="CRT", T=T, w=wi, k_prod=r.k_prod, **trade(bars, s, r.direction, r.entry, r.risk, H)))
        eb = pd.read_parquet(d / f"every_bar_{T}.parquet")
        t = pd.to_datetime(eb.entry_ts); eb["entry_ts"] = t.dt.tz_localize(None) if t.dt.tz is not None else t
        idx = rnd.sample(range(len(eb)), min(EB_PER, len(eb)))
        for r in eb.iloc[idx].itertuples():
            s = pos.get(r.entry_ts)
            if s is None or s + 1 + H > len(bars): continue
            a = atr_at(bars, s)
            if not a or a <= 0: continue
            rows.append(dict(set="EVERY_BAR", T=T, w=wi, k_prod=None,
                             **trade(bars, s, r.direction, bars[s].close, g.fixed_sl_atr_mult * a, H)))
    say(f"window {wi} done, rows {len(rows)}")

D = pd.DataFrame(rows); D.to_parquet(HERE / f"s1_post_entry_{TAG}.parquet")
say("\n== sanity: outcome kinds by set / timeframe")
say(D.groupby(["set", "T"]).kind.value_counts().unstack(fill_value=0).to_string())
c = D[D.set == "CRT"]
say(f"CRT M15 WIN vs production TP_HIT: {(c[c['T'] == 'M15'].win).sum()} vs {(c[c['T'] == 'M15'].k_prod == 'TP_HIT').sum()}")
for (st, T), gg in D.groupby(["set", "T"]):
    say(f"{st} {T}: n {len(gg)}  2R rate {gg.win.mean():.3f}  stopped-first share {(gg.kind == 'STOPPED_FIRST').mean():.3f}  mean final gross R {gg.final.mean():+.3f}")

CB = [-1.0, -0.5, -0.25, 0.0, 0.25, 0.5, 1.0, 2.0]
MB = [0.0, 0.25, 0.5, 1.0, 2.0]
flags = []


def table(gg, k, col, bins, label):
    o = gg[gg[f"open{k}"]].copy()
    if len(o) < 30: return
    o["bin"] = pd.cut(o[f"{col}{k}"], bins, include_lowest=True)
    base = o.win.mean()
    say(f"  {label} k={k}: open {len(o)} ({len(o) / len(gg):.2f} of trades), P(2R) open {base:.3f}, hold-exit all {np.mean(o.final - o[f'c{k}']):+.3f}")
    for b, x in o.groupby("bin", observed=True):
        if len(x) < 20: continue
        p = x.win.mean(); sep = np.sqrt(base * (1 - base) / len(x))
        he = x.final - x[f"c{k}"]; hs = he.std() / np.sqrt(len(x))
        f = "  <-- hold-exit" if abs(he.mean()) > 2 * hs else ""
        if f: flags.append((label, k, col, str(b), len(x), round(he.mean(), 3), round(hs, 3)))
        say(f"     {col} {str(b):15s} n {len(x):6d}  P(2R) {p:.3f} ({(p - base) / sep:+5.1f} err)  hold-exit {he.mean():+.3f} ±{hs:.3f}{f}")


for (st, T), gg in D.groupby(["set", "T"]):
    say(f"\n== {st} {T}")
    for k in KS:
        table(gg, k, "c", CB, f"{st} {T}")
        table(gg, k, "mfe", MB, f"{st} {T}")
say("\n== flagged cells (|hold - exit| > 2 errors): " + str(len(flags)))
for f in flags: say("  ", f)
