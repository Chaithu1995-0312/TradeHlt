"""Ideas #196-#215 (scratch, read-only): per-trade pool for the batch test. Pre-registered 2026-11-27.
Same V4 Track A CRT trades and canonical multi_tp_walk as idea181_exits.py (7 train windows, deduped,
sl_first, TP2 = 2R, cost via cost_model.cost_r + swap_nights). Per trade it records:
  R0 walk (must reproduce stored y_net) and features read on the SIGNAL bar s = the bar whose close is the
  entry (checked: entry == bars[entry_row].close), using bars <= s only (point in time):
    rng_ratio   range_s / median(range s-20..s-1)                 (#202 stretched range, #204 range jump)
    vol_ratio   volume_s / median(volume s-20..s-1)               (#204 volume burst)
    spr_ratio   spread_s / median(spread s-20..s-1)               (#204 spread widening; M15 only, H1 file has no spread)
    volume/spread come from the run's own bars_path file, joined on the bar timestamp (match share printed)
    wick_against  long: lower wick / range; short: upper wick / range   (#202/#209 rejection wick)
    close_pos   long: (close-low)/range; short: (high-close)/range       (#202/#209 confirming close)
    move24      side * (close_s - close_{s-24}) / median range20        (#205 a run before entry)
    body_shrink mean body s-2..s / mean body s-12..s-3                  (#205 thinning voice)
    prev bars (s-1, s-2) rng_ratio / wick_against for the 3-bar story version (#202)
  W walk (#206 wait one candle): enter at the close of bar s+1 with the same stop price, TP = 2 x new risk;
    skipped (no trade) when bar s+1 touches the stop or the old TP2, or the new risk <= 0."""
import json, sys
from datetime import date, timedelta
from pathlib import Path
import importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from execution.primitives.multi_tp_walk import TIE_BREAK_PRODUCTION, multi_tp_walk
from features.market_calendar import calendar_for_instrument
from research.state_entry.walk import _CLOSE_ONLY_FILL, swap_nights
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM, cost_model, geometry

FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
reps = sorted(((json.loads((d / "frames_report.json").read_text(encoding="utf-8")), d) for d in FR), key=lambda x: x[0]["window"]["start"])[:7]
eng = [Path(r["train_run"]) / "entry_walk" / "engines.json" for r, _ in reps]
fwd = sp.forward_candles(eng, "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
g, cost, cal = geometry(), cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
naive = lambda t: _utc(t).replace(tzinfo=None)

def walk(entry, side, sl, tp, fut, horizon, idx, bars, last, risk):
    o = multi_tp_walk(entry, side, sl, tp, tp, fut, partial_fraction=0.0, tie_break=TIE_BREAK_PRODUCTION, trail_fraction=0.5,
                      max_forward=horizon, adverse_fill=_CLOSE_ONLY_FILL, entry_index=idx)
    xb = bars[min(idx + int(o.duration_candles), last)]
    nights = swap_nights(cal, cost, bars[idx].timestamp, xb.timestamp)
    c = cost.cost_r(entry, risk, exit_kind=o.exit_kind, direction=side, nights_held=nights)
    return o.rr_gross - c, c, naive(xb.timestamp)

out, check, close_eq = [], [], []
for wi, ((rep, d), e) in enumerate(zip(reps, eng)):
    w = rep["window"]; L = sp.load_window_rows(e, date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    for T in ss.TRIGGER_TFS:
        rows, bars = L[T]; last = len(bars) - 1; seen = set()
        H = np.array([b.high for b in bars]); Lo = np.array([b.low for b in bars]); O = np.array([b.open for b in bars])
        Cl = np.array([b.close for b in bars]); RG = H - Lo; BD = np.abs(Cl - O)
        raw = pd.read_csv(json.loads(e.read_text(encoding="utf-8"))[T]["bars_path"]); raw.index = pd.to_datetime(raw.timestamp)
        tsx = pd.DatetimeIndex([naive(b.timestamp) for b in bars]); j = raw.reindex(tsx)
        V = j["volume"].to_numpy(float); SPR = j["spread"].to_numpy(float) if "spread" in j else np.full(len(bars), np.nan)
        print(f"  {T} volume join match {np.isfinite(V).mean():.3f}", flush=True)
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != ss.HORIZON[T] or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            key = (str(bars[r["entry_row"]].timestamp), r["direction"])
            if key in seen:
                continue
            seen.add(key)
            s = r["entry_row"]; side = r["direction"]; sgn = 1.0 if side == "long" else -1.0
            fut = bars[s + 1: s + 1 + r["horizon"]]
            if len(fut) < r["horizon"] or s < 30:
                continue
            risk = abs(r["entry"] - r["sl"])
            y, c, x = walk(r["entry"], side, r["sl"], r["tp2"], fut, r["horizon"], s, bars, last, risk)
            check.append(abs(y - r["y_net"])); close_eq.append(abs(r["entry"] - Cl[s]) < 1e-6)
            med = np.median(RG[s - 20:s]); medv = np.nanmedian(V[s - 20:s]) if np.isfinite(V[s - 20:s]).any() else np.nan
            def wick(i):
                rg = RG[i] if RG[i] > 0 else np.nan
                return ((min(O[i], Cl[i]) - Lo[i]) if side == "long" else (H[i] - max(O[i], Cl[i]))) / rg
            cp = ((Cl[s] - Lo[s]) if side == "long" else (H[s] - Cl[s])) / (RG[s] if RG[s] > 0 else np.nan)
            rec = dict(T=T, w=wi, entry_ts=naive(bars[s].timestamp), exit_ts=x, y_net=y, cost_r=c, direction=side,
                       rng_ratio=RG[s] / med, rng1=RG[s - 1] / med, rng2=RG[s - 2] / med, vol_ratio=V[s] / medv if medv > 0 else np.nan,
                       spr_ratio=SPR[s] / np.nanmedian(SPR[s - 20:s]) if np.isfinite(SPR[s - 20:s]).any() and np.nanmedian(SPR[s - 20:s]) > 0 else np.nan,
                       wick_against=wick(s), wick1=wick(s - 1), close_pos=cp, move24=sgn * (Cl[s] - Cl[s - 24]) / med,
                       body_shrink=BD[s - 2:s + 1].mean() / max(BD[s - 12:s - 2].mean(), 1e-12))
            # #206 wait one candle
            nb = bars[s + 1]; hit_sl = (nb.low <= r["sl"]) if side == "long" else (nb.high >= r["sl"])
            hit_tp = (nb.high >= r["tp2"]) if side == "long" else (nb.low <= r["tp2"])
            ne = nb.close; nrisk = sgn * (ne - r["sl"])
            fut2 = bars[s + 2: s + 2 + r["horizon"]]
            if hit_sl or hit_tp or nrisk <= 0 or len(fut2) < r["horizon"]:
                rec.update(W_y=np.nan, W_c=np.nan, W_x=pd.NaT, W_entry_ts=pd.NaT, W_skip="sl" if hit_sl else "tp" if hit_tp else "other")
            else:
                wy, wc, wx = walk(ne, side, r["sl"], ne + sgn * 2 * nrisk, fut2, r["horizon"], s + 1, bars, last, nrisk)
                rec.update(W_y=wy, W_c=wc, W_x=wx, W_entry_ts=naive(nb.timestamp), W_skip="")
            out.append(rec)
    print(f"window {wi + 1} done, trades {len(out)}", flush=True)
D = pd.DataFrame(out)
print(f"R0 reproduces stored y_net: max |diff| {max(check):.2e}; entry == signal-bar close share {np.mean(close_eq):.3f}")
print("W skip counts:", D.W_skip.value_counts().to_dict())
D.to_parquet(Path(__file__).with_suffix(".parquet"))
