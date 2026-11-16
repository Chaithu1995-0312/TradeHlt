"""OBSERVATION_ONLY (F-132): bar-level size of the CRT soft-confirmation EMA change (writes nothing).
old = engine's own EMA(2/5) updated ONCE per bar (state after F-067 C6.5), seeded from the first close
new = canonical FM-043/FM-044 (active spans 9/21)
Both feed f_mom = clip((fast-slow)*dir/atr_abs, 0, 1) on the SAME bars; ATR in price units (atr*close)."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
import training_live_parity as t
from features.feature_pipeline import FeaturePipeline

raw = t.load_ohlcv(str(ROOT / "data/mt5/XAUUSD_M15.csv"), 3000)
df, _ = FeaturePipeline(raw.copy()).run()
df = df.reset_index(drop=True)
close = raw.set_index("timestamp").reindex(pd.to_datetime(df["timestamp"]))["close"].to_numpy()
# old EMAs: from the first RAW bar (engine ran every bar), then aligned to the pipeline rows
c_all = raw["close"].to_numpy(float)
def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = x[i] * a + out[i - 1] * (1 - a)
    return out
of, os_ = ema(c_all, 2), ema(c_all, 5)
ts_all = pd.to_datetime(raw["timestamp"]).to_numpy()
idx = pd.Series(range(len(ts_all)), index=ts_all).reindex(pd.to_datetime(df["timestamp"]).to_numpy()).to_numpy()
old_d = (of - os_)[idx.astype(int)]
new_d = (df["ema_fast"] - df["ema_slow"]).to_numpy(float)
atr_abs = (df["atr"] * close).to_numpy(float)
res = {}
for name, dirm in (("LONG", 1.0), ("SHORT", -1.0)):
    fo = np.clip(old_d * dirm / atr_abs, 0, 1); fn = np.clip(new_d * dirm / atr_abs, 0, 1)
    res[name] = dict(
        mean_f_mom_old=float(fo.mean()), mean_f_mom_new=float(fn.mean()),
        mean_abs_delta=float(np.abs(fo - fn).mean()),
        sign_agree=float(((old_d * dirm > 0) == (new_d * dirm > 0)).mean()),
        bars_ema_aligned_flips=int(((old_d * dirm > 0) != (new_d * dirm > 0)).sum()),
        frac_f_mom_zero_old=float((fo == 0).mean()), frac_f_mom_zero_new=float((fn == 0).mean()),
        frac_f_mom_one_old=float((fo == 1).mean()), frac_f_mom_one_new=float((fn == 1).mean()))
print("bars", len(df), df["timestamp"].iloc[0], df["timestamp"].iloc[-1])
for k, v in res.items():
    print(k, {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()})
