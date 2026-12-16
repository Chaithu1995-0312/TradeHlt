"""Audit of leads_test.py: clock, market day, corpus numerics, independent re-computation, null design."""
import os, sys, runpy, io, contextlib
os.chdir(r"D:\Tradelatest"); sys.path.insert(0, "src")
import numpy as np, pandas as pd

from pathlib import Path
SP = str(Path(__file__).with_name("leads_test.py"))  # archived copy (was the session scratchpad path)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    G = runpy.run_path(SP)
D, f, L = G["D"], G["f"], G["L"]
print("== A. clock / corpus")
raw = pd.read_csv(G["CORPUS"])
raw["src"] = pd.to_datetime(raw.timestamp)
fr = G["c"].frame()
print("frame columns:", list(fr.columns))
fr["src"] = pd.to_datetime(fr["source_timestamp"]); fr["utc"] = pd.to_datetime(fr["timestamp"])
d = (fr.src - fr.utc).dt.total_seconds() / 3600
sel = (fr.utc >= "2023-08-01") & (fr.utc < "2023-11-01")
print("source - utc hours in window:", d[sel].value_counts().to_dict(), "(expect 3 in EDT: server = NY+7, NY = UTC-4)")
print("rows raw", len(raw), "frame", len(fr), "| same OHLC by row:",
      bool(np.allclose(raw[["open", "high", "low", "close"]].to_numpy(), fr[["open", "high", "low", "close"]].astype(float).to_numpy())))
w = f[(f.ts >= "2023-08-01") & (f.ts < "2023-11-01")]
print("window bars", len(w), "dup ts", int(w.ts.duplicated().sum()), "bad OHLC", int(((w.high < w[["open", "close"]].max(axis=1)) | (w.low > w[["open", "close"]].min(axis=1))).sum()))
gaps = w.ts.diff().dt.total_seconds().div(60)
print("gaps > 15 min inside weekdays:", int(((gaps > 15) & (gaps < 60 * 24)).sum()), "| largest:", gaps.nlargest(3).tolist())
print("spread points: min/median/max", w.spread.min(), w.spread.median(), w.spread.max(), "| price ~", round(w.close.median(), 1))
print("first bar hour (UTC) per market day:", f.groupby("day").ts.min().dt.hour.value_counts().to_dict(), "(expect 21 in EDT, 22 after 11-05)")
print("last bar hour per day:", f.groupby("day").ts.max().dt.hour.value_counts().to_dict())
print("bars per market day:", f[(f.ts >= "2023-08-01")].groupby("day").size().describe()[["min", "50%", "max"]].to_dict())

print("\n== B. independent L1 recomputation (vectorized)")
f2 = f.copy(); f2["sess"] = (f2.h >= 7) & (f2.h < 17)
out = []
for day, g in f2.groupby("day"):
    s = g[g.sess]
    if not len(s): continue
    a = g[g.ts < s.ts.min()]
    if len(a) < 8 or len(s) < 20 or not (pd.Timestamp("2023-08-01", tz="UTC") <= s.ts.min() < pd.Timestamp("2023-11-01", tz="UTC")): continue
    ah, al = a.high.max(), a.low.min()
    up = s.high.to_numpy() > ah; dn = s.low.to_numpy() < al
    iu = np.argmax(up) if up.any() else 10**9; idn = np.argmax(dn) if dn.any() else 10**9
    if iu == idn == 10**9: out.append((day, "none", np.nan)); continue
    if iu == idn: out.append((day, "skip", np.nan)); continue
    dr, e = (1, ah) if iu < idn else (-1, al)
    out.append((day, "long" if dr > 0 else "short", dr * (s.close.iloc[-1] - e) / (ah - al)))
O = pd.DataFrame(out, columns=["day", "dir", "r"]).set_index("day")
cmp = L.set_index("day")
m = O.join(cmp[["l1"]], how="outer")
print("days:", len(O), "| direction agree:", int((m.dir == m.l1).sum()), "/", int(m.l1.notna().sum()), "| no-break days:", int((O.dir == "none").sum()))
gross = (np.where(L.l1 == "long", 1, -1) * (L.exit - L.l1_entry) / L.arng).to_numpy()
print("gross r max |diff| vs test:", float(np.nanmax(np.abs(O.loc[L.day, "r"].to_numpy() - gross))))
print("gap-through entries (bar opened beyond the Asia level):",
      int(sum(1 for _, x in L.iterrows() if False)))
# entry realism: bar open already beyond level
ent = []
for _, x in L.iterrows():
    s = f[(f.day == x.day) & (f.h == x.l1_h)]
    b = s.iloc[0] if len(s) else None
ent_rows = []
for day, g in f2.groupby("day"):
    if day not in set(L.day): continue
    s = g[g.sess]; a = g[g.ts < s.ts.min()]; ah, al = a.high.max(), a.low.min()
    k = int(np.argmax((s.high.to_numpy() > ah) | (s.low.to_numpy() < al))); b = s.iloc[k]
    ent_rows.append((day, b.open > ah or b.open < al, b.ts.hour, len(a)))
E = pd.DataFrame(ent_rows, columns=["day", "gap_open", "hour", "asia_bars"])
print("break bar opened beyond the level:", int(E.gap_open.sum()), "| break-hour counts:", E.hour.value_counts().sort_index().to_dict())
print("Asia bars per day min/median:", E.asia_bars.min(), E.asia_bars.median())

print("\n== C. hand check of 3 days from RAW csv (broker time, independent of the frame)")
raw["utc"] = (raw.src - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York").dt.tz_convert("UTC")
for day in list(L.day.iloc[[0, 30, 65]]):
    x = L[L.day == day].iloc[0]
    # market day = broker date (broker 00:00 = 17:00 NY)
    g = raw[raw.src.dt.date == day]
    s = g[(g.utc.dt.hour >= 7) & (g.utc.dt.hour < 17)]; a = g[g.utc < s.utc.min()]
    print(day, "| test:", x.l1, round(x.l1_entry, 2), "exit", round(x.exit, 2), "rng", round(x.arng, 2),
          "| raw: asia", round(a.high.max(), 2), round(a.low.min(), 2), "exit", round(s.close.iloc[-1], 2))

print("\n== D. null design")
dirv = np.where(L.l1 == "long", 1.0, -1.0)
move = (L.exit - L.l1_entry).to_numpy() / L.arng.to_numpy(); costr = (L.l1_cost / L.arng).to_numpy(); net = dirv * move - costr
rng = np.random.default_rng(1)
sf = np.array([(net * rng.choice([-1, 1], len(net))).mean() for _ in range(10000)])
print("sign-flip p(mean>=obs):", (sf >= net.mean()).mean(), "| t =", round(net.mean() / (net.std(ddof=1) / np.sqrt(len(net))), 2))
# proper alternative trade: the OTHER side's level held to the same exit (both are real resting orders)
alt = []
for _, x in L.iterrows():
    g = f2[f2.day == x.day]; s = g[g.sess]; a = g[g.ts < s.ts.min()]; ah, al = a.high.max(), a.low.min()
    alt.append(((x.exit - ah) / (ah - al), (al - x.exit) / (ah - al)))   # long-from-high, short-from-low
alt = np.array(alt)
print("mean r if ALWAYS long from Asia high: %+.3f | ALWAYS short from Asia low: %+.3f" % (alt[:, 0].mean(), alt[:, 1].mean()))
print("  (these trade even when that side never broke - upper bound reference only)")
# fade (post-hoc reference)
print("fade of first break, net: %+.3f" % ((-dirv * move - costr).mean()))

print("\n== E. L2 recomputation")
T = D[D.get("l2") == True]
chk = []
for _, x in T.iterrows():
    g = f2[f2.day == x.day]; s = g[g.sess]; a = g[g.ts < s.ts.min()]
    below = (a.low < x.pdl).any(); hit = None
    for _, b in s.iterrows():
        below = below or b.low < x.pdl
        if below and b.close > x.pdl: hit = b; break
    chk.append(hit is not None and abs(hit.close - x.l2_entry) < 1e-9)
print("L2 events re-found:", sum(chk), "/", len(T))
# PDL check vs prior market day
days_sorted = sorted(f2.day.unique()); lows = f2.groupby("day").low.min()
bad = [d for d in T.day if lows[days_sorted[days_sorted.index(d) - 1]] != T.set_index("day").loc[d, "pdl"]]
print("PDL = prior market day low mismatches:", len(bad))
print("L2 entries where entry bar is the SAME bar that swept (close>PDL after low<PDL in-bar):",
      int(sum(1 for _, x in T.iterrows() if f2[(f2.ts == x.l2_ts)].low.iloc[0] < x.pdl)))
