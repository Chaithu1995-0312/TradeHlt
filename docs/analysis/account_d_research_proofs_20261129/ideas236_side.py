"""#250 kept vs skipped, #253 close position vs tie/hold/R, #243 smallest detectable edge (scratch, 2026-11-28)."""
import sys; sys.path.insert(0, "src")
import numpy as np, pandas as pd
from research.study import stack_search as ss
S = sys.argv[1]
D = pd.read_parquet(S + "/ideas236_pool.parquet"); C = D[D.set == "CRT"].copy()
C["tie"] = (C.y_opt - C.y_prod).abs() > 1e-9; C["hold_h"] = (pd.to_datetime(C.x_prod) - C.entry_ts).dt.total_seconds() / 3600
C["sl_atr"] = C.risk / C.atr; C["hour"] = C.entry_ts.dt.hour; C["g"] = C.y_prod + C.c_prod
f = C.rename(columns={"x_prod": "exit_ts"}).sort_values("entry_ts").reset_index(drop=True)
k = ss.one_at_a_time(f[["entry_ts", "exit_ts", "T", "direction"]].assign(i=range(len(f))))
f["kept"] = f.index.isin(k.i)
F = pd.read_parquet(S + "/ideas196_215_pool.parquet")[["T", "entry_ts", "direction", "rng_ratio", "vol_ratio", "close_pos", "move24"]]
f = f.merge(F, on=["T", "entry_ts", "direction"], how="left")
def se(x): return x.std(ddof=1) / np.sqrt(x.notna().sum())
print("feature join share", f.rng_ratio.notna().mean().round(3))
for lab, q in (("kept", f[f.kept]), ("skipped", f[~f.kept])):
    print(f"{lab:8s} n {len(q)} gross {q.g.mean():+.3f}±{se(q.g):.3f} net {q.y_prod.mean():+.3f} tie {q.tie.mean():.3f} hold_h {q.hold_h.mean():.1f} "
          f"stop/ATR {q.sl_atr.median():.2f} H1 share {(q['T']=='H1').mean():.3f} rng_ratio med {q.rng_ratio.median():.2f} vol_ratio med {q.vol_ratio.median():.2f} "
          f"London(7-12) {q.hour.between(7,12).mean():.3f} NY(13-17) {q.hour.between(13,17).mean():.3f} Asia(0-6) {q.hour.between(0,6).mean():.3f}")
# skipped by TF
for T in ("M15", "H1"):
    q = f[f["T"] == T]; print(f"{T}: kept {q.kept.sum()} gross {q[q.kept].g.mean():+.3f}  skipped {(~q.kept).sum()} gross {q[~q.kept].g.mean():+.3f}")
# #253 close position thirds (kept book)
q = f[f.kept & f.close_pos.notna()].copy(); q["third"] = pd.qcut(q.close_pos.rank(method="first"), 3, labels=["weak close", "mid", "strong close"])
print(q.groupby("third", observed=True).agg(n=("g", "size"), cp_max=("close_pos", "max"), gross=("g", "mean"), gross_se=("g", se), tie=("tie", "mean"), hold_h=("hold_h", "mean")).round(3).to_string())
# #243 smallest detectable gross edge: day-clustered SE of the kept book
kk = f[f.kept]; dm = kk.groupby(kk.entry_ts.dt.date).g.sum(); sez = dm.std(ddof=1) * np.sqrt(len(dm)) / len(kk)
print(f"#243 kept n {len(kk)} days {len(dm)} day-clustered SE {sez:.3f}; MDE 80% power two-sided 5% = {2.80*sez:.3f}R; one-sided = {2.49*sez:.3f}R")
