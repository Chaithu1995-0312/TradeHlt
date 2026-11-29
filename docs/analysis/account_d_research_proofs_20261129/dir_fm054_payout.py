"""Long-only vs short-only split + FM-054 (trend_bias) gate, payout probability as the main metric (scratch).
Same V4 train frames, same day-block worlds and one-at-a-time rule as cost_fix_effect.py; dollars via
stack_search.payout_trades (cost inside the $90 stop). Gate: long kept only when trend_bias == +1, short only
when == -1, read point-in-time like stack_search._layer_codes (latest bar of that TF whose avail <= trigger close).
Control: random every-bar entry, same day + direction, same gate on its own decision time."""
import importlib.util, random, sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, payout_path
from research.study import stack_search as ss
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
TFS = ("W1", "D1", "H4", "H1", "M15"); MIN = {"M15": 15, "H1": 60}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
def ts(s):
    t = pd.to_datetime(s); return t.dt.tz_localize(None) if t.dt.tz is not None else t
def bias(frames, tf, decide):
    f = frames[tf]; v = f["FM-054"].to_numpy(float)
    pos = np.searchsorted(f["avail"].to_numpy("datetime64[ns]"), decide.to_numpy("datetime64[ns]"), side="right") - 1
    return np.where(pos >= 0, v[np.clip(pos, 0, None)], np.nan)
rnd = random.Random(20261127)
crt, ctl = [], []
for d in FR:
    frames = {tf: pd.read_parquet(d / f"frame_{tf}.parquet") for tf in TFS}
    for tf in TFS:
        frames[tf]["avail"] = ts(frames[tf]["avail"])
    for T in ("M15", "H1"):
        c = pd.read_parquet(d / f"crt_{T}.parquet").drop_duplicates(["entry_ts", "direction"])
        eb = pd.read_parquet(d / f"every_bar_{T}.parquet")
        for f in (c, eb):
            f["entry_ts"], f["exit_ts"] = ts(f["entry_ts"]), ts(f["exit_ts"])
        pool = defaultdict(list)
        for i, r in enumerate(eb.itertuples()):
            pool[(r.entry_ts.date(), r.direction)].append(i)
        pick = [rnd.choice(pool[(r.entry_ts.date(), r.direction)]) for r in c.itertuples() if pool.get((r.entry_ts.date(), r.direction))]
        e = eb.iloc[pick].reset_index(drop=True)
        for out, f in ((crt, c.reset_index(drop=True)), (ctl, e)):
            g = f[["entry_ts", "exit_ts", "y_net", "cost_r", "direction"]].copy()
            dec = g["entry_ts"] + timedelta(minutes=MIN[T])
            for tf in TFS:
                g[tf] = bias(frames, tf, dec)
            out.append(g)
CRT, CTL = pd.concat(crt, ignore_index=True), pd.concat(ctl, ignore_index=True)
def worlds(trades, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in trades: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); out = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); out += [(o + sh, c + sh, x) for o, c, x in by[src]]
        yield sorted(out)
def score(sel):
    f = ss.one_at_a_time(sel.sort_values("entry_ts").reset_index(drop=True))
    if len(f) < 10:
        return dict(n=len(f))
    tr = [(o.to_pydatetime(), c.to_pydatetime(), u) for o, c, u in ss.payout_trades(f, budget)]
    day = f.entry_ts.dt.date; dm = f.groupby(day)["y_net"].sum(); k = len(dm)
    se = dm.std(ddof=1) * np.sqrt(k) / len(f) if k > 1 else np.nan
    p1, fund, paid = Counter(), 0, 0
    for w in worlds(tr, N, 7):
        p1[_trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=budget)[0]] += 1
        p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(c for _, c, _ in w))
        fund += bool(p["reached_funded"])
        paid += any(c["status"] == "PAID" for c in ((p["funded"] or {}).get("payouts") or []))
    return dict(n=len(f), days=k, meanR=f.y_net.mean(), se=se, win=(f.y_net > 0).mean(),
                p1=p1["PASS"] / N, daily=p1["DAILY_BREACH"] / N, funded=fund / N, payout=paid / N)
rows = []
for direction, want in (("long", 1.0), ("short", -1.0), ("both", None)):
    for gate in ("none",) + TFS:
        for name, P in (("CRT", CRT), ("RANDOM", CTL)):
            s = P if direction == "both" else P[P.direction == direction]
            if gate != "none":
                sgn = np.where(s.direction == "long", 1.0, -1.0)
                s = s[s[gate].to_numpy() == sgn]
            r = dict(direction=direction, gate=gate, pool=name, **score(s)); rows.append(r)
            print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
out = pd.DataFrame(rows)
out.to_csv(Path(__file__).with_suffix(".csv"), index=False)
piv = out.pivot_table(index=["direction", "gate"], columns="pool", values=["n", "payout", "p1", "meanR"])
print("\n", piv.round(3).to_string())
