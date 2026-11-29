"""#256/#257: resolve tie bars (stop and target touched in one bar) with finer bars. Scratch, training windows only, 2026-11-28.
H1 ties: the 4 M15 bars of the exit hour (pool bars, UTC). M15 ties: the 3 M5 bars (data/mt5/XAUUSD_M5.csv, broker clock,
offset chosen per day by matching M5 closes to the pool's M15 closes). Only bars inside the tie bar are used."""
import sys, json, pickle
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from research.study import stack_pooled as sp
from research.study.stack_pooled import _utc
HERE = Path(__file__).parent
D = pd.read_parquet(HERE / "ideas236_pool.parquet"); D["tie"] = (D.y_opt - D.y_prod).abs() > 1e-9
T = D[D.tie].copy(); naive = lambda t: _utc(t).replace(tzinfo=None)
m15c = pickle.load(open(HERE / "ideas236_m15.pkl", "rb")); allc = pd.concat(m15c.values()); allc = allc[~allc.index.duplicated()].sort_index()
m5 = pd.read_csv("data/mt5/XAUUSD_M5.csv", parse_dates=["timestamp"]).set_index("timestamp")
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
need = sorted(set(T[T["T"] == "H1"].w)); OH = {}
if need:
    fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
    for wi in need:
        d = FR[wi]; w = REP[d]["window"]
        L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
        OH[wi] = pd.DataFrame([(naive(b.timestamp), b.high, b.low) for b in L["M15"][1]], columns=["t", "h", "l"]).set_index("t")
def first_hit(sub, side, sl, tp):
    for t, r in sub.iterrows():
        hs = (r.l <= sl) if side == "long" else (r.h >= sl); ht = (r.h >= tp) if side == "long" else (r.l <= tp)
        if hs and ht: return "BOTH", t
        if hs: return "STOP", t
        if ht: return "TARGET", t
    return "NONE", None
out = []
for r in T.itertuples():
    sg = 1 if r.direction == "long" else -1; sl, tp = r.entry - sg * r.risk, r.entry + sg * 2 * r.risk
    x = pd.Timestamp(r.x_prod)
    if r.T == "H1":
        sub = OH[r.w].loc[x: x + pd.Timedelta(minutes=45)]; src = "M15"
    else:
        best = None
        for h in (2, 3):
            c = pd.Series(m5.close.values, index=m5.index - pd.Timedelta(hours=h))
            k = allc.loc[x - pd.Timedelta(hours=6): x + pd.Timedelta(hours=6)].index
            v = c.reindex(k + pd.Timedelta(minutes=10)); ok = np.isfinite(v.values)
            if ok.sum() >= 10:
                frac = np.mean(np.abs(v.values[ok] - allc.reindex(k).values[ok]) < 1e-6)
                if best is None or frac > best[1]: best = (h, frac)
        if best is None or best[1] < 0.9:
            out.append(dict(i=r.Index, set=r.set, T=r.T, x=x, res="NO_FINE_DATA", src="-")); continue
        mm = m5.copy(); mm.index = mm.index - pd.Timedelta(hours=best[0]); mm = mm.rename(columns={"high": "h", "low": "l"})
        sub = mm.loc[x: x + pd.Timedelta(minutes=10)]; src = f"M5 (offset -{best[0]}h, match {best[1]:.2f})"
    res, t = first_hit(sub, r.direction, sl, tp)
    out.append(dict(i=r.Index, set=r.set, T=r.T, x=x, res=res, src=src, n_sub=len(sub), y_prod=r.y_prod, y_opt=r.y_opt))
O = pd.DataFrame(out); print(O.to_string()); O.to_csv(HERE / "ideas256_tie.csv", index=False)
print(O.groupby(["set", "res"]).size())
