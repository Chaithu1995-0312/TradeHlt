"""Ideas #236-#255 (scratch, read-only, training windows only). 2026-11-28.
Re-walks the SAME two pools as rules216_235_checks.py (CRT = structural stop, RANDOM = every-bar pick with the
same rnd seed 20261127 -> fixed_atr stop, 1.0 x ATR) with the canonical multi_tp_walk, partial 0, TP2 = 2R:
  y_prod   tie_break production (stop first on a bar touching both)  -- must reproduce stored y_net
  y_opt    tie_break optimistic (target first)                       -- #236/#238/#248
  tie      y_opt != y_prod (a bar touched both stop and target)
  S{s}     CRT only, production ties, stop distance scaled by s (target 2 x new risk), cost on the new risk (#241/#251)
  m15 close map per window so a later signal can close an open trade at market (#240 causal replace)."""
import json, random, sys, pickle
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from execution.primitives.multi_tp_walk import TIE_BREAK_OPTIMISTIC, TIE_BREAK_PRODUCTION, multi_tp_walk
from features.market_calendar import calendar_for_instrument
from research.state_entry.extract import EntryUnit
from research.state_entry.walk import _CLOSE_ONLY_FILL, GEOM_FIXED_ATR, swap_nights, unit_levels
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM, cost_model, geometry

FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
g, cost, cal = geometry(), cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
naive = lambda t: _utc(t).replace(tzinfo=None)
SCALES = (0.5, 0.75, 1.5, 2.0)
print("dirs", len(FR), "geometry", g, flush=True)

def walk(entry, side, sl, tp, fut, horizon, idx, bars, last, tie):
    risk = abs(entry - sl)
    o = multi_tp_walk(entry, side, sl, tp, tp, fut, partial_fraction=0.0, tie_break=tie, trail_fraction=0.5,
                      max_forward=horizon, adverse_fill=_CLOSE_ONLY_FILL, entry_index=idx)
    xb = bars[min(idx + int(o.duration_candles), last)]
    c = cost.cost_r(entry, risk, exit_kind=o.exit_kind, direction=side, nights_held=swap_nights(cal, cost, bars[idx].timestamp, xb.timestamp))
    return o.rr_gross - c, c, naive(xb.timestamp), o.rr_gross

rnd = random.Random(20261127)
out, chk, m15 = [], [], {}
for wi, d in enumerate(FR):
    w = REP[d]["window"]; L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    mb = L["M15"][1]; m15[wi] = pd.Series([b.close for b in mb], index=pd.DatetimeIndex([naive(b.timestamp) for b in mb]))
    for T in ("M15", "H1"):
        rows, bars = L[T]; last = len(bars) - 1; H = ss.HORIZON[T]
        pos = {naive(b.timestamp): i for i, b in enumerate(bars)}
        # CRT (same rows as the crt_{T}.parquet frames: arm, horizon, geometry; dedup on entry_ts + direction)
        seen = set()
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != H or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            s = r["entry_row"]; key = (naive(bars[s].timestamp), r["direction"])
            if key in seen:
                continue
            seen.add(key); side = r["direction"]; sgn = 1.0 if side == "long" else -1.0
            fut = bars[s + 1: s + 1 + H]
            if len(fut) < H:
                continue
            risk = abs(r["entry"] - r["sl"])
            yp, cp, xp, gp = walk(r["entry"], side, r["sl"], r["tp2"], fut, H, s, bars, last, TIE_BREAK_PRODUCTION)
            yo, co, xo, go = walk(r["entry"], side, r["sl"], r["tp2"], fut, H, s, bars, last, TIE_BREAK_OPTIMISTIC)
            chk.append(("CRT", abs(yp - r["y_net"])))
            rec = dict(set="CRT", T=T, w=wi, entry_ts=key[0], direction=side, entry=r["entry"], risk=risk, atr=r["atr_abs"],
                       y_prod=yp, c_prod=cp, x_prod=xp, g_prod=gp, y_opt=yo, c_opt=co, x_opt=xo, g_opt=go)
            for sc in SCALES:
                sl2 = r["entry"] - sgn * sc * risk
                y2, c2, x2, _ = walk(r["entry"], side, sl2, r["entry"] + sgn * 2 * sc * risk, fut, H, s, bars, last, TIE_BREAK_PRODUCTION)
                rec.update({f"y_S{sc}": y2, f"c_S{sc}": c2, f"x_S{sc}": x2})
            out.append(rec)
        # RANDOM: identical pick to dir_fm054_payout_pools.py
        c = pd.read_parquet(d / f"crt_{T}.parquet").drop_duplicates(["entry_ts", "direction"])
        eb = pd.read_parquet(d / f"every_bar_{T}.parquet")
        for f in (c, eb):
            for k in ("entry_ts", "exit_ts"):
                t = pd.to_datetime(f[k]); f[k] = t.dt.tz_localize(None) if t.dt.tz is not None else t
        pool = defaultdict(list)
        for i, r in enumerate(eb.itertuples()):
            pool[(r.entry_ts.date(), r.direction)].append(i)
        pick = [rnd.choice(pool[(r.entry_ts.date(), r.direction)]) for r in c.itertuples() if pool.get((r.entry_ts.date(), r.direction))]
        for _, r in eb.iloc[pick].iterrows():
            s = pos[r.entry_ts]; side = r.direction
            u = EntryUnit(entry_kind="EVERY_BAR", direction=side, entry_row=s, entry_price=bars[s].close, setup_sweep_row=s, sweep_row=s,
                          displacement_row=None, engine_atr=None, event_ts=str(bars[s].timestamp))
            lv = unit_levels(u, bars, GEOM_FIXED_ATR, g); fut = bars[s + 1: s + 1 + H]
            yp, cp, xp, gp = walk(lv.entry, side, lv.sl, lv.tp2, fut, H, s, bars, last, TIE_BREAK_PRODUCTION)
            yo, co, xo, go = walk(lv.entry, side, lv.sl, lv.tp2, fut, H, s, bars, last, TIE_BREAK_OPTIMISTIC)
            chk.append(("RANDOM", abs(yp - r.y_net)))
            out.append(dict(set="RANDOM", T=T, w=wi, entry_ts=r.entry_ts, direction=side, entry=lv.entry, risk=lv.risk if hasattr(lv, "risk") else abs(lv.entry - lv.sl),
                            atr=lv.atr_abs, y_prod=yp, c_prod=cp, x_prod=xp, g_prod=gp, y_opt=yo, c_opt=co, x_opt=xo, g_opt=go))
    print(f"dir {wi + 1}/{len(FR)} rows {len(out)}", flush=True)
D = pd.DataFrame(out)
for k in ("CRT", "RANDOM"):
    v = [x for s, x in chk if s == k]; print(f"{k}: n {len(v)}  y_prod reproduces stored y_net, max |diff| {max(v):.2e}")
D.to_parquet(Path(__file__).with_suffix(".parquet"))
pickle.dump(m15, open(Path(__file__).with_name("ideas236_m15.pkl"), "wb"))
