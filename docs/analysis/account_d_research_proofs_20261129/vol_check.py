import sys; sys.path.insert(0, "src")
import pandas as pd
from data_ingestion import corpus_store
a = corpus_store.load("data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv", "XAUUSD", "M15", sequence_check=False)
print(type(a).__name__, [x for x in dir(a) if not x.startswith("_")][:20])
df = a.frame() if callable(a.frame) else a.frame; print("clock", a.clock_state)
print(df.columns.tolist(), df.index[:2] if not "timestamp" in df else df["timestamp"].iloc[:2].tolist())
ts = pd.to_datetime(df["timestamp"]); ts = ts.dt.tz_localize(None) if ts.dt.tz is not None else ts
df = df.assign(t=ts).set_index("t")
for t in ["2024-11-21 11:30","2025-01-22 16:15","2025-03-31 15:00","2025-08-20 01:30","2025-11-03 15:15",
          "2026-01-14 13:00","2026-03-27 14:00","2026-08-16 22:45"]:
    r = df.loc[pd.Timestamp(t)]
    print(t, r["open"], r["high"], r["low"], r["close"], r["volume"])
h1 = df[["open","high","low","close","volume"]].resample("1h").agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum"})
for t in ["2025-05-27 04:00","2026-06-12 05:00"]:
    print("H1", t, h1.loc[pd.Timestamp(t)].tolist())
