"""Parity for the cost-rules research version (scratch, read-only, training windows only). 2026-11-28.
1. ACTIVE walk (version None) through the canonical load_window_rows: the CRT pool rows must equal the scratch pool's
   y_prod / c_prod (the unchanged path).
2. Version walk (research_cost_rules: 0.10R, 0 rollovers): the same pool selection, then account D (one at a time,
   $90 stop, firm rules, 1,000 worlds seed 7), next to the scratch A+B result (paid 0.237, net +0.047R)."""
import json, random, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import FirmRules, PayoutRules, payout_path
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM

V = "v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_cost_2026_11"
HERE = Path(__file__).parent; STOP = 90.0
log = open(HERE / "cost_version_parity.log", "w", encoding="utf-8")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()

naive = lambda t: _utc(t).replace(tzinfo=None)
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
POOL = pd.read_parquet(HERE / "ideas256_pool.parquet"); POOL = POOL[POOL.set == "CRT"]


def pool_rows(version):
    out, drops = [], Counter()
    for wi, d in enumerate(FR):
        w = REP[d]["window"]
        L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD",
                                forward=fwd, version=version)
        for T in ("M15", "H1"):
            rows, bars = L[T]; H = ss.HORIZON[T]; seen = set()
            for r in rows:
                if r["arm"] != STACK_ARM or r["horizon"] != H or r["geometry"] != ss.CRT_GEOMETRY:
                    continue
                s = r["entry_row"]; key = (naive(bars[s].timestamp), r["direction"])
                if key in seen or len(bars[s + 1: s + 1 + H]) < H:
                    continue
                seen.add(key)
                xb = bars[min(s + int(r["duration"]), len(bars) - 1)]
                out.append(dict(w=wi, T=T, row=s, entry_ts=key[0], direction=r["direction"], y=r["y_net"], c=r["cost_r"],
                                x=naive(xb.timestamp), k=r["exit_kind"], cause=r.get("exit_cause"), ecr=r.get("entry_cost_r")))
        say(f"  {version or 'ACTIVE'} window {wi} done, pool rows {len(out)}")
    return pd.DataFrame(out)


A = pool_rows(None)
m = A.merge(POOL[["w", "T", "row", "direction", "y_prod", "c_prod"]], on=["w", "T", "row", "direction"], how="outer", indicator=True)
both = m[m._merge == "both"]
say(f"\n1. ACTIVE parity: canonical {len(A)} vs scratch pool {len(POOL)}; matched {len(both)}; "
    f"max |dy| {np.abs(both.y - both.y_prod).max():.2e}; max |dc| {np.abs(both.c - both.c_prod).max():.2e}; "
    f"only one side {dict(m._merge.value_counts())}")

B = pool_rows(V)
B.to_parquet(HERE / "cost_version_rows.parquet")
say(f"\n2. version {V}: pool rows {len(B)}; exit causes {B.cause.value_counts().to_dict()}; mean net {B.y.mean():+.3f}; "
    f"mean cost {B.c.mean():.3f}; max entry cost R {B.ecr.max():.3f}")

rec = json.loads(Path("configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
firm = FirmRules.from_account(rec, account_id="D", consumer="cost_version_parity")
pay = PayoutRules.from_account_record(rec, firm, consumer="cost_version_parity"); CAP = firm.daily_loss_limit_usd


def worlds(tr, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in tr: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, u) for a, b, u in by[src]]
        yield sorted(o)


for lab, df in (("ACTIVE (canonical)", A), ("cost version (canonical)", B)):
    f = pd.DataFrame({"entry_ts": df.entry_ts.values, "exit_ts": pd.to_datetime(df.x.values), "y_net": df.y.values,
                      "cost_r": df.c.values, "T": df["T"].values}).sort_values("entry_ts").reset_index(drop=True)
    f["usd"] = f.y_net * STOP / (1 + f.cost_r)
    k = ss.one_at_a_time(f)
    tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
    pa = pd_ = 0; paid = []
    for wl in worlds(tr, 1000, 7):
        p = payout_path(firm, pay, wl, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=max(b for _, b, _ in wl))
        g = [z for z in ((p["funded"] or {}).get("payouts") or []) if z["status"] == "PAID"]
        pa += p["reached_funded"]; pd_ += bool(g); paid.append(sum(z["paid_usd"] for z in g))
    say(f"  {lab:26s} trades {len(k)}  net R {k.y_net.mean():+.3f} ±{k.y_net.std() / np.sqrt(len(k)):.3f}  cost R {k.cost_r.mean():.3f}"
        f"  $/trade {k.usd.mean():+.2f}  passed_all {pa / 1000:.3f}  paid {pd_ / 1000:.3f}  mean paid ${np.mean(paid):.0f}")
