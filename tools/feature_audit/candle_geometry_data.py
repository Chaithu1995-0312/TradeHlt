"""Candle geometry group on XAUUSD H4 (UTC via declared clock): FM-001 body_size, FM-002 candle_range, FM-010 body_ratio.

These three are the only report-missing slots with live consumers (body_ratio: EngineRunner, GateIntelligence
BREAKOUT score, ExecutionPlanner/CRT trade intent; body_size + candle_range under the old name wick_size: the
38-dim ZoneGate vector). Trunk = plain float64 recompute from OHLC; a third path = the scalar registry function
`features.candle_math` that the CRT engine uses (F-046). Branches open only where a decision reading changes.
Merges into results/divergence_h4.json.
"""
import sys, os, re, json, logging
_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, _HERE)
logging.disable(logging.WARNING)
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd
import yaml
from features.feature_pipeline import FeaturePipeline
from features import candle_math as cm
from h4_loader import load_h4_utc

raw, CLOCK_ID = load_h4_utc()
enr, _ = FeaturePipeline(raw.copy(), timeframe="H4").run(); enr = enr.reset_index(drop=True)
n = len(raw); NE = len(enr); TSU = enr["timestamp"].astype(str).to_numpy()
ROWS = pd.Series(np.arange(n), index=raw["timestamp"]).reindex(pd.to_datetime(enr["timestamp"])).to_numpy().astype(int)
OUTP = os.path.join(ROOT, "results", "divergence_h4.json")
D = json.load(open(OUTP, encoding="utf-8"))
WIN = pd.Series(np.arange(NE), index=pd.to_datetime(enr["timestamp"])).reindex(pd.to_datetime(pd.Series(D["window"]["ts"]))).to_numpy().astype(int)
CFG = json.load(open(os.path.join(ROOT, "configs", "production",
                                  open(os.path.join(ROOT, "configs", "production", "ACTIVE_VERSION"), encoding="utf-8").read().strip() + ".json"), encoding="utf-8"))

onto = yaml.safe_load(open(os.path.join(ROOT, "configs", "formulas", "market_ontology.yaml"), encoding="utf-8"))
REG = {"body_size": onto["primitives"]["body_size"].get("formula"), "candle_range": onto["primitives"]["candle_range"].get("formula"),
       "body_ratio": "body_size / candle_range, 0 when candle_range = 0 (FM-010 = candle_math.body_ratio)"}
SRC = []
for dp, _, fs in os.walk(os.path.join(ROOT, "src")):
    for f in fs:
        if f.endswith(".py"):
            p = os.path.join(dp, f); SRC.append((os.path.relpath(p, os.path.join(ROOT, "src")).replace("\\", "/"), open(p, encoding="utf-8", errors="ignore").read()))
def refs(name):
    pat = re.compile(r"[\"']" + re.escape(name) + r"[\"']")
    return sorted(p for p, t in SRC if pat.search(t) and not p.startswith("features/feature_pipeline.py"))
pct = lambda k_, d=NE: f"{k_:,} of {d:,} bars ({k_ / d * 100:.1f}%)"

# ---- trunk: plain float64 loop, no features.* import ----
o, h, l, c = (raw[k].to_numpy(float)[ROWS] for k in ("open", "high", "low", "close"))
mine = {"body_size": np.empty(NE), "candle_range": np.empty(NE), "body_ratio": np.empty(NE)}
for i in range(NE):
    b = abs(c[i] - o[i]); r = h[i] - l[i]
    mine["body_size"][i] = b; mine["candle_range"][i] = r; mine["body_ratio"][i] = b / r if r > 0 else 0.0
engine = {"body_size": np.array([cm.body_size(o[i], c[i]) for i in range(NE)]),
          "candle_range": np.array([cm.candle_range(h[i], l[i]) for i in range(NE)]),
          "body_ratio": np.array([cm.body_ratio(o[i], h[i], l[i], c[i]) for i in range(NE)])}
PLAIN = {"body_size": ("FM-001", "Size of the candle body in dollars: |close − open|."),
         "candle_range": ("FM-002", "Full candle size in dollars: high − low. Old name wick_size (renamed at schema v4.0)."),
         "body_ratio": ("FM-010", "Share of the candle that is body: body ÷ range, 0 to 1. Read by the live entry gate and trade-intent rules.")}
for col, (fm, plain) in PLAIN.items():
    pipe = enr[col].to_numpy(float); m_ = mine[col]
    diff = np.abs(m_ - pipe); tol = np.maximum(1e-6 * np.abs(m_), 1e-6); bad = np.where(diff > tol)[0]
    eng_bad = int((np.abs(engine[col] - m_) > tol).sum())
    D["features"][col] = {"group": "candle", "fm": fm, "plain": plain, "registered": REG[col],
                          "trunk": {"bars": NE, "mismatch_count": int(len(bad)), "max_abs_diff": float(diff.max()),
                                    "mismatch_first": [{"ts": TSU[r], "mine": float(m_[r]), "pipe": float(pipe[r])} for r in bad[:25]],
                                    "engine_path_mismatch": eng_bad},
                          "window_pipe": [float(x) for x in pipe[WIN]], "window_mine": [float(x) for x in m_[WIN]],
                          "refs": refs(col), "branches": [], "dtype": str(enr[col].dtype)}

def add(col, b):
    b.setdefault("follows", None); b.setdefault("note", None); D["features"][col]["branches"].append(b)

# ---- branch 1 (implementation): body_ratio stored as float32; does any threshold reading flip? ----
p32 = enr["body_ratio"].to_numpy(float); m64 = mine["body_ratio"]
TH = {"ExecutionPlanner / CRT BREAKOUT intent (> 0.6)": (0.6, ">"),
      f"CRT displacement gate (>= params.body_ratio_min {CFG['params']['body_ratio_min']})": (CFG["params"]["body_ratio_min"], ">="),
      f"S10 trap reversal (>= strategy_engine.s10_trap.reversal_body_ratio {CFG['strategy_engine']['s10_trap']['reversal_body_ratio']})":
          (CFG["strategy_engine"]["s10_trap"]["reversal_body_ratio"], ">=")}
from decimal import Decimal
def exact_ratio(r):   # prices are 2-decimal quotes: decimal arithmetic gives the true ratio
    O, H_, L_, C_ = (Decimal(repr(float(v[r]))) for v in (o, h, l, c))
    return abs(C_ - O) / (H_ - L_) if H_ > L_ else Decimal(0)
flips = {}; tot = 0; where = []; f64_wrong = 0
for name, (t, op) in TH.items():
    a = (p32 > t) if op == ">" else (p32 >= t); b_ = (m64 > t) if op == ">" else (m64 >= t)
    for r in np.where(a != b_)[0]:
        e = exact_ratio(r); te = Decimal(repr(t)); truth = (e > te) if op == ">" else (e >= te)
        if bool(a[r]) != truth:
            flips[name] = flips.get(name, 0) + 1; tot += 1
        else:
            f64_wrong += 1
        where.append(f"{TSU[r]} UTC: exact {e}, float64 {m64[r]:.17g}, stored float32 {p32[r]:.9g} at threshold {t}: stored side is {'right' if bool(a[r]) == truth else 'wrong'}")
    flips.setdefault(name, 0)
ties = {f"Bars within 1e-12 of {t}": str(int((np.abs(m64 - t) < 1e-12).sum())) for t, _ in TH.values()}
add("body_ratio", {"id": "body_ratio-float32", "kind": "implementation", "title": "Stored as float32: does rounding move a bar across a threshold?",
    "formula": "pipeline body_ratio (float32) vs the float64 recompute, at every threshold a consumer reads",
    "stats": {**{f"Stored value on the wrong side, {k}": pct(v) for k, v in flips.items()},
              "Bars where float32 and float64 disagree but float32 is right (exact decimal)": f"{f64_wrong}",
              "Largest difference": f"{float(np.abs(p32 - m64).max()):.1e}", **ties,
              "CRT engine scalar path (candle_math) vs recompute": f"{D['features']['body_ratio']['trunk']['engine_path_mismatch']} bars differ"},
    "decision_label": "threshold side flips", "decision_count": tot, "open": bool(tot > 0),
    "note": ("; ".join(where) + ". Prices are 2-decimal quotes, so the exact ratio is computed in decimal arithmetic; binary floats (64- or 32-bit) only approximate it.") if where else None})

# ---- branch 2 (data/units): body_size + candle_range are dollars; the one model reading them was fit on a different instrument ----
zr = json.load(open(os.path.join(ROOT, "models", "zone_registry.json"), encoding="utf-8"))
fo = zr["feature_order"]; zs = zr["zones"]
def zdist(name_in_model, x):
    j = fo.index(name_in_model)
    mus = np.array([z["mu"][j] for z in zs]); sig = np.array([z["sigma"][j] for z in zs])
    zz = np.abs(x[:, None] - mus[None, :]) / sig[None, :]
    return float(np.median(zz.min(axis=1))), float(np.median(mus)), float(np.median(x))
atr_abs = enr["atr"].to_numpy(float) * enr["close"].to_numpy(float)
ts = pd.to_datetime(enr["timestamp"]); first = ts < ts.iloc[0] + pd.Timedelta(days=182); last = ts > ts.iloc[-1] - pd.Timedelta(days=182)
for col, mname in (("body_size", "body_size"), ("candle_range", "wick_size")):
    x = mine[col]; zmed, mu_med, x_med = zdist(mname, x)
    drift_usd = float(np.median(x[last]) / np.median(x[first]))
    xa = x / atr_abs; drift_atr = float(np.nanmedian(xa[last]) / np.nanmedian(xa[first]))
    add(col, {"id": f"{col}-dollar-units", "kind": "data", "title": "Dollar units: the size grows with the gold price; the model reading it was fit on another market",
        "formula": f"{col} in $ (registered) vs {col} ÷ ATR in $ (scale-free); ZoneGate reads it at slot '{mname}' of its stored feature_order",
        "stats": {"Median, first 6 months → last 6 months ($)": f"${np.median(x[first]):.2f} → ${np.median(x[last]):.2f} (×{drift_usd:.2f})",
                  "Same, divided by ATR": f"{np.nanmedian(xa[first]):.2f} → {np.nanmedian(xa[last]):.2f} ATR (×{drift_atr:.2f})",
                  "ZoneGate zone centres (median mu)": f"{mu_med:.2f} (fit on '{zr.get('source')}'; its open/close mu is {np.median([z['mu'][fo.index('close')] for z in zs]):.0f}, not a gold price)",
                  "XAUUSD H4 median value": f"{x_med:.2f}",
                  "Distance to the nearest zone centre (median)": f"{zmed:.0f} standard deviations"},
        "decision_label": "bars far outside every zone (> 3 sd)", "decision_count": 0, "open": True,
        "note": "No threshold reads these in dollars; the consumer is the ZoneGate model vector (models/zone_registry.json, 38 dims, also raw open/high/low/close). On XAUUSD every one of those price-unit slots is far from the fitted centres, so this is the model's fit (F-036/F-041B), not this formula. Dollar sizes are also not comparable across H4 vs M15 or across years."})
    z_all = 0
    j = fo.index(mname); mus = np.array([z["mu"][j] for z in zs]); sig = np.array([z["sigma"][j] for z in zs])
    z_all = int(((np.abs(x[:, None] - mus[None, :]) / sig[None, :]).min(axis=1) > 3).sum())
    D["features"][col]["branches"][-1]["decision_count"] = z_all
    D["features"][col]["branches"][-1]["stats"]["Bars more than 3 sd from every zone centre"] = pct(z_all)

json.dump(D, open(OUTP, "w"), indent=1, default=float)
for col in PLAIN:
    f = D["features"][col]
    print(f"{f['fm']:7} {col:13} {f['dtype']:8} trunk mism={f['trunk']['mismatch_count']:4} maxdiff={f['trunk']['max_abs_diff']:.2e} engine_path_mism={f['trunk']['engine_path_mismatch']} refs={len(f['refs']):3} " +
          ", ".join(f"{b['id']}({'OPEN' if b['open'] else 'closed'}:{b['decision_count']})" for b in f["branches"]))
    for b in f["branches"]:
        for k_, v_ in b["stats"].items(): print("     ", k_, "=", v_)
