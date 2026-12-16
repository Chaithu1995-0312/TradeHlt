"""Descriptive pattern scan of live XAUUSD bars AFTER the sealed holdout (entries > 2026-11-20 23:59 UTC).
Read-only: fetch from MT5, convert with the canonical clock contract, print tables. No repo writes."""
import json, os, sys
os.chdir(r"D:\Tradelatest"); sys.path.insert(0, "src"); sys.path.insert(0, ".")
from datetime import datetime, timedelta, timezone
import numpy as np, pandas as pd
import MetaTrader5 as mt5
from data_ingestion.clock_contract import parse_clock_defs, to_utc_series

reg = json.load(open("configs/data_provenance/ohlcv_clock_registry.json", encoding="utf-8"))
clock = parse_clock_defs(reg["clocks"])["mt5_icmarkets_xau"]
CUT = pd.Timestamp("2026-11-21 00:00", tz="UTC")   # holdout ends 2026-11-20
HO = pd.Timestamp("2026-08-21 00:00", tz="UTC")    # holdout start: never read 08-21..11-20

assert mt5.initialize(), mt5.last_error()
mt5.symbol_select("XAUUSD", True)
info = mt5.account_info(); print("server", info.server if info else None)
end = datetime.now(timezone.utc) + timedelta(days=1)
frames = {}
for name, tf, days in [("M15", mt5.TIMEFRAME_M15, 30), ("H1", mt5.TIMEFRAME_H1, 60), ("H4", mt5.TIMEFRAME_H4, 120),
                       ("D1", mt5.TIMEFRAME_D1, 400), ("W1", mt5.TIMEFRAME_W1, 900)]:
    r = mt5.copy_rates_range("XAUUSD", tf, end - timedelta(days=days), end)
    d = pd.DataFrame(r)
    d["server"] = pd.to_datetime(d.time, unit="s")
    d["ts"] = pd.DatetimeIndex(to_utc_series(d["server"], clock))
    if d["ts"].dt.tz is None: d["ts"] = d["ts"].dt.tz_localize("UTC")
    frames[name] = d.iloc[:-1].reset_index(drop=True)   # drop forming bar
mt5.shutdown()
for k, d in frames.items():
    print(k, len(d), d.ts.iloc[0], "->", d.ts.iloc[-1])

m = frames["M15"].copy()
# market day = server date (server 00:00 = 17:00 NY)
m["day"] = m.server.dt.date
live = m[m.ts >= CUT].copy()
print("M15 bars with ts in 11-20..11-23:", m[(m.ts>="2026-11-20")&(m.ts<"2026-11-23")].groupby(m.ts.dt.date).size().to_dict())
print("\nlive M15 bars", len(live), live.ts.iloc[0], "->", live.ts.iloc[-1])

# ATR14 on D1 (completed days, from history) for scale
D = frames["D1"].copy(); D["day"] = D.server.dt.date
tr = np.maximum(D.high - D.low, np.maximum(abs(D.high - D.close.shift()), abs(D.low - D.close.shift())))
D["atr14_prev"] = D.open * 0.01   # scale = 1% of open (no holdout-based ATR)
D["sma50_prev"] = np.nan
D["pdh"] = D.high.shift(1); D["pdl"] = D.low.shift(1); D["pdc"] = D.close.shift(1)
Dl = D[D.ts >= CUT].copy()
Dl["range_atr"] = (Dl.high - Dl.low) / Dl.atr14_prev
Dl["ret_atr"] = (Dl.close - Dl.open) / Dl.atr14_prev
Dl["close_loc"] = (Dl.close - Dl.low) / (Dl.high - Dl.low)
Dl.loc[Dl.index[0], ["pdh","pdl"]] = np.nan  # prior day is a holdout day
Dl["swept_pdh"] = (Dl.high > Dl.pdh).where(Dl.pdh.notna()); Dl["swept_pdl"] = (Dl.low < Dl.pdl).where(Dl.pdl.notna())
Dl["inside"] = (Dl.high <= Dl.pdh) & (Dl.low >= Dl.pdl)
Dl["trend_up"] = Dl.pdc > Dl.sma50_prev
pd.set_option("display.width", 200)
print("\nD1 live days")
print(Dl[["day", "open", "high", "low", "close", "range_atr", "ret_atr", "close_loc", "swept_pdh", "swept_pdl", "inside"]].round(2).to_string(index=False))
hist = D[(D.ts < HO)].dropna(subset=["atr14_prev"]).tail(250)
print("\nreference 250 days before 2026-08-21: mean range/1%% %.2f, up-day share %.2f, sweep PDH %.2f PDL %.2f, inside %.2f" % (
    ((hist.high - hist.low) / hist.atr14_prev).mean(), (hist.close > hist.open).mean(),
    (hist.high > hist.pdh).mean(), (hist.low < hist.pdl).mean(), ((hist.high <= hist.pdh) & (hist.low >= hist.pdl)).mean()))

# sessions (UTC): Asia 00-07, London 07-12, NY 12-17 (approx; ignores DST nuance, label only)
live["h"] = live.ts.dt.hour
live["sess"] = np.select([(live.h>=22)|(live.h<7), live.h<12, live.h<17], ["Asia","London","NY"], "Late")
rows = []
for day, g in live.groupby("day"):
    atr = D.loc[D.day == day, "atr14_prev"]
    atr = float(atr.iloc[0]) if len(atr) else np.nan
    rec = {"day": day}
    for s, gs in g.groupby("sess", observed=True):
        rec[f"{s}_rng"] = (gs.high.max() - gs.low.min()) / atr
        rec[f"{s}_mv"] = (gs.close.iloc[-1] - gs.open.iloc[0]) / atr
    a = g[g.sess == "Asia"]; rest = g[g.sess.isin(["London", "NY"])]
    if len(a) and len(rest):
        ah, al = a.high.max(), a.low.min()
        rec["brk_asia_hi"] = rest.high.max() > ah; rec["brk_asia_lo"] = rest.low.min() < al
        # first side broken
        hi_t = rest[rest.high > ah].ts.min(); lo_t = rest[rest.low < al].ts.min()
        rec["first"] = "hi" if (pd.notna(hi_t) and (pd.isna(lo_t) or hi_t < lo_t)) else ("lo" if pd.notna(lo_t) else "-")
        rec["day_dir"] = "up" if g.close.iloc[-1] > g.open.iloc[0] else "dn"
    rows.append(rec)
S = pd.DataFrame(rows)
print("\nsession ranges / moves in % of price, and Asia-range breaks")
print(S.round(2).to_string(index=False))

# hour-of-day mean abs move and mean signed move (live only) vs prior 60 days
m["h"] = m.ts.dt.hour; m["ret"] = (m.close - m.open)
hh = lambda x: x.groupby("h").ret.agg(["mean", lambda v: v.abs().mean(), "count"])
pre = m[(m.ts < CUT) & (m.ts >= CUT - pd.Timedelta(days=60))]
# NOTE: pre window overlaps the sealed holdout -> only use count/abs scale? No: holdout must stay unread. Skip pre.
live["ret"] = live.close - live.open
H = hh(live); H.columns = ["mean_signed", "mean_abs", "n"]
print("\nlive M15 by UTC hour (price units)")
print(H.round(2).to_string())

# H4/H1 swing structure on live: higher highs / lower lows counts
for k in ["H4", "H1"]:
    d = frames[k]; d = d[d.ts >= CUT]
    hh_ = (d.high > d.high.shift()).mean(); ll_ = (d.low < d.low.shift()).mean()
    print(f"{k}: bars {len(d)}, share higher-high {hh_:.2f}, lower-low {ll_:.2f}, net move {d.close.iloc[-1]-d.open.iloc[0]:.1f}")
# archived copy: the original printed the last 4 W1 bars here; 3 were holdout weeks, so the print is removed
