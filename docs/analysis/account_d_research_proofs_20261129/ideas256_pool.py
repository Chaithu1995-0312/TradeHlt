"""Ideas #256-#275 (scratch, read-only, training windows only). 2026-11-28.
Same two pools as ideas236_pool.py (CRT structural stop; RANDOM every-bar pick, rnd seed 20261127, fixed 1.0 x ATR stop), plus:
  #273  next-bar fill: entry at the OPEN of the bar after the signal bar; CRT keeps its stop price, RANDOM re-anchors 1 ATR;
        target 2 x the new risk; walk starts on that bar.  y_nb / c_nb / x_nb (NaN when the open is beyond the stop).
  #272  entry-bar features known at the signal close (range/ATR, close location, body, 24h move/ATR; volume not on the bars,
        hour) for CRT and for every every-bar entry; each CRT trade gets its 3 nearest every-bar entries (same window, timeframe,
        direction, 4h session block), scored two ways: stored fixed-ATR y_net, and re-walked with CRT's own stop in ATR units
        (the stop-matched twin).  Canonical multi_tp_walk, partial 0, production ties, TP2 = 2R."""
import json, random, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from execution.primitives.multi_tp_walk import TIE_BREAK_PRODUCTION, multi_tp_walk
from features.market_calendar import calendar_for_instrument
from research.state_entry.extract import EntryUnit
from research.state_entry.walk import _CLOSE_ONLY_FILL, GEOM_FIXED_ATR, swap_nights, unit_levels, atr_at
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM, cost_model, geometry

HERE = Path(__file__).parent
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
g, cost, cal = geometry(), cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
naive = lambda t: _utc(t).replace(tzinfo=None)
LAG = {"M15": 96, "H1": 24}
FEAT = ["rng", "cl", "body", "mv24"]  # bars carry OHLC only (no volume field)


def walk(entry, side, sl, tp, fut, H, idx, bars, last, t0):
    risk = abs(entry - sl)
    o = multi_tp_walk(entry, side, sl, tp, tp, fut, partial_fraction=0.0, tie_break=TIE_BREAK_PRODUCTION, trail_fraction=0.5,
                      max_forward=H, adverse_fill=_CLOSE_ONLY_FILL, entry_index=idx)
    xb = bars[min(idx + int(o.duration_candles), last)]
    c = cost.cost_r(entry, risk, exit_kind=o.exit_kind, direction=side, nights_held=swap_nights(cal, cost, t0, xb.timestamp))
    return o.rr_gross - c, c, naive(xb.timestamp), o.exit_kind


def feats(bars, s, atr, T):
    b = bars[s]
    r = max(b.high - b.low, 1e-9)
    v0 = [getattr(x, "volume", np.nan) for x in bars[max(0, s - 96): s]]
    return dict(rng=r / atr, cl=(b.close - b.low) / r, body=abs(b.close - b.open) / r,
                volr=getattr(b, "volume", np.nan) / (np.nanmean(v0) if v0 else np.nan),
                mv24=(b.close - bars[max(0, s - LAG[T])].close) / atr, hour=naive(b.timestamp).hour)


rnd = random.Random(20261127)
out, ebf = [], []
for wi, d in enumerate(FR):
    w = REP[d]["window"]
    L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    for T in ("M15", "H1"):
        rows, bars = L[T]
        last = len(bars) - 1
        H = ss.HORIZON[T]
        pos = {naive(b.timestamp): i for i, b in enumerate(bars)}

        def nb(sl_fn, s, side):
            if s + 1 + H > len(bars):
                return (np.nan,) * 4
            e2 = bars[s + 1].open
            sl = sl_fn(e2)
            sg = 1.0 if side == "long" else -1.0
            if sg * (e2 - sl) <= 0:
                return (np.nan,) * 4
            return walk(e2, side, sl, e2 + sg * 2 * abs(e2 - sl), bars[s + 1: s + 1 + H], H, s, bars, last, bars[s + 1].timestamp)

        seen = set()
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != H or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            s = r["entry_row"]
            key = (naive(bars[s].timestamp), r["direction"])
            if key in seen:
                continue
            seen.add(key)
            side = r["direction"]
            if len(bars[s + 1: s + 1 + H]) < H:
                continue
            yn, cn, xn, kn = nb(lambda e2: r["sl"], s, side)
            yp, cp, xp, kp = walk(r["entry"], side, r["sl"], r["tp2"], bars[s + 1: s + 1 + H], H, s, bars, last, bars[s].timestamp)
            out.append(dict(set="CRT", T=T, w=wi, row=s, entry_ts=key[0], direction=side, entry=r["entry"], risk=abs(r["entry"] - r["sl"]),
                            atr=r["atr_abs"], y_prod=yp, c_prod=cp, x_prod=xp, k_prod=kp, y_nb=yn, c_nb=cn, x_nb=xn, k_nb=kn,
                            **feats(bars, s, r["atr_abs"], T)))
        c = pd.read_parquet(d / f"crt_{T}.parquet").drop_duplicates(["entry_ts", "direction"])
        eb = pd.read_parquet(d / f"every_bar_{T}.parquet")
        for f in (c, eb):
            for k in ("entry_ts", "exit_ts"):
                t = pd.to_datetime(f[k])
                f[k] = t.dt.tz_localize(None) if t.dt.tz is not None else t
        pool = defaultdict(list)
        for i, r in enumerate(eb.itertuples()):
            pool[(r.entry_ts.date(), r.direction)].append(i)
        pick = [rnd.choice(pool[(r.entry_ts.date(), r.direction)]) for r in c.itertuples() if pool.get((r.entry_ts.date(), r.direction))]
        for r in eb.itertuples():
            s = pos[r.entry_ts]
            a = atr_at(bars, s)
            if a and a > 0 and s + 1 + H <= len(bars):
                ebf.append(dict(T=T, w=wi, row=s, entry_ts=r.entry_ts, direction=r.direction, y_net=r.y_net, y_gross=r.y_gross,
                                atr=a, **feats(bars, s, a, T)))
        for _, r in eb.iloc[pick].iterrows():
            s = pos[r.entry_ts]
            side = r.direction
            sg = 1.0 if side == "long" else -1.0
            u = EntryUnit(entry_kind="EVERY_BAR", direction=side, entry_row=s, entry_price=bars[s].close, setup_sweep_row=s, sweep_row=s,
                          displacement_row=None, engine_atr=None, event_ts=str(bars[s].timestamp))
            lv = unit_levels(u, bars, GEOM_FIXED_ATR, g)
            yp, cp, xp, kp = walk(lv.entry, side, lv.sl, lv.tp2, bars[s + 1: s + 1 + H], H, s, bars, last, bars[s].timestamp)
            yn, cn, xn, kn = nb(lambda e2: e2 - sg * g.fixed_sl_atr_mult * lv.atr_abs, s, side)
            out.append(dict(set="RANDOM", T=T, w=wi, row=s, entry_ts=r.entry_ts, direction=side, entry=lv.entry, risk=abs(lv.entry - lv.sl),
                            atr=lv.atr_abs, y_prod=yp, c_prod=cp, x_prod=xp, k_prod=kp, y_nb=yn, c_nb=cn, x_nb=xn, k_nb=kn,
                            stored=r.y_net, **feats(bars, s, lv.atr_abs, T)))
        # #272 matched twins for this window / timeframe
        E = pd.DataFrame([e for e in ebf if e["w"] == wi and e["T"] == T]).dropna(subset=FEAT)
        sd = E[FEAT].std()
        for rec in [o for o in out if o["w"] == wi and o["T"] == T and o["set"] == "CRT"]:
            Q = E[(E.direction == rec["direction"]) & (E.hour // 4 == rec["hour"] // 4) & (E.row != rec["row"])]
            if len(Q) < 3 or not all(np.isfinite(rec[k]) for k in FEAT):
                continue
            dist = (((Q[FEAT] - pd.Series({k: rec[k] for k in FEAT})) / sd) ** 2).sum(axis=1)
            nn = Q.loc[dist.nsmallest(3).index]
            rec["m_stored"], rec["m_stored_g"], rec["m_dist"] = nn.y_net.mean(), nn.y_gross.mean(), dist.nsmallest(3).mean()
            k = rec["risk"] / rec["atr"]
            ys, gs = [], []
            for e in nn.itertuples():
                s = e.row
                sg = 1.0 if e.direction == "long" else -1.0
                en = bars[s].close
                sl = en - sg * k * e.atr
                y, cc, _, _ = walk(en, e.direction, sl, en + sg * 2 * k * e.atr, bars[s + 1: s + 1 + H], H, s, bars, last, bars[s].timestamp)
                ys.append(y)
                gs.append(y + cc)
            rec["m_stopmatch"], rec["m_stopmatch_g"] = np.mean(ys), np.mean(gs)
    print(f"dir {wi + 1}/{len(FR)} rows {len(out)} every-bar {len(ebf)}", flush=True)

D = pd.DataFrame(out)
D.to_parquet(HERE / "ideas256_pool.parquet")
pd.DataFrame(ebf).to_parquet(HERE / "ideas256_everybar.parquet")
old = pd.read_parquet(HERE / "ideas236_pool.parquet")
print("reproduces ideas236 y_prod:", np.abs(D.y_prod.values - old.y_prod.values).max() if len(D) == len(old) else f"len {len(D)} vs {len(old)}")
print("random stored y_net reproduced:", np.abs(D[D.set == "RANDOM"].y_prod - D[D.set == "RANDOM"].stored).max())
