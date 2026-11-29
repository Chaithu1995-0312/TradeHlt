"""Cost per trade check, account D (scratch, read-only, training windows only). 2026-11-28.
Part 1: split each CRT pool trade's cost (c_prod, R) into the fixed round trip (spread + commission + slippage,
        cost_price with nights 0) and overnight swap (the rest), by timeframe, direction, stop size, nights held.
Part 2: rules written before measuring (no tuning):
  A NO_OVERNIGHT  close at the last bar before the first swap rollover (market exit, charged as a stop-leg exit);
                  same stop, same 2R target, same production walk otherwise.
  B MIN_STOP      skip trades whose fixed round trip is above 0.10R (stop < $3.50 per oz).
  A+B             both.
Each book: one at a time, $90 stop, firm rules only, account D payout path, 1,000 worlds seed 7 (as account_d_funnel)."""
import json, random, sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import FirmRules, PayoutRules, payout_path
from execution.primitives.multi_tp_walk import TIE_BREAK_PRODUCTION, multi_tp_walk
from features.market_calendar import calendar_for_instrument
from research.state_entry.walk import _CLOSE_ONLY_FILL, swap_nights
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import cost_model

HERE = Path(__file__).parent; STOP = 90.0
log = open(HERE / "cost_check.log", "w", encoding="utf-8")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()

cost, cal = cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
naive = lambda t: _utc(t).replace(tzinfo=None)
P = pd.read_parquet(HERE / "ideas256_pool.parquet"); P = P[P.set == "CRT"].reset_index(drop=True)
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))

# ---- walk both versions from the bars (production version re-derived as a check) ----
out = []
for wi, d in enumerate(FR):
    w = REP[d]["window"]
    L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    for T in ("M15", "H1"):
        _, bars = L[T]; H = ss.HORIZON[T]; last = len(bars) - 1
        for r in P[(P.w == wi) & (P["T"] == T)].itertuples():
            s = int(r.row); side = r.direction; sg = 1.0 if side == "long" else -1.0
            tp = r.entry + sg * 2 * r.risk; sl = r.entry - sg * r.risk
            fut = bars[s + 1: s + 1 + H]; t0 = bars[s].timestamp
            fixed = cost.cost_price(exit_kind=r.k_prod, direction=side, nights_held=0) / r.risk
            nights = swap_nights(cal, cost, t0, bars[min(s + 1 + len(fut) - 1, last)].timestamp) if False else None
            # cap = bars before the first rollover after entry
            cap = len(fut)
            for j, b in enumerate(fut):
                if swap_nights(cal, cost, t0, b.timestamp) > 0:
                    cap = j; break
            row = dict(i=r.Index, fixed_r=fixed, swap_r=r.c_prod - fixed, cap=cap)
            if cap == 0:                      # entry bar itself closes into the rollover: exit at once (flat)
                row.update(yA=-cost.cost_price(exit_kind="SL_HIT", direction=side) / r.risk, cA=cost.cost_price(exit_kind="SL_HIT", direction=side) / r.risk,
                           xA=naive(t0), kA="NO_TRADE_ROLLOVER")
            else:
                o = multi_tp_walk(r.entry, side, sl, tp, tp, fut, partial_fraction=0.0, tie_break=TIE_BREAK_PRODUCTION, trail_fraction=0.5,
                                  max_forward=cap, adverse_fill=_CLOSE_ONLY_FILL, entry_index=s)
                xb = bars[min(s + int(o.duration_candles), last)]
                ek = o.exit_kind if o.exit_kind in ("TP_HIT", "SL_HIT") else "SL_HIT"   # capped close = market leg
                c = cost.cost_r(r.entry, r.risk, exit_kind=ek, direction=side, nights_held=swap_nights(cal, cost, t0, xb.timestamp))
                row.update(yA=o.rr_gross - c, cA=c, xA=naive(xb.timestamp), kA=o.exit_kind)
            out.append(row)
    say(f"window {wi} done")
A = pd.DataFrame(out).set_index("i"); P = P.join(A)
P["stop_atr"] = P.risk / P.atr; P["gross"] = P.y_prod + P.c_prod
P.to_parquet(HERE / "cost_check.parquet")

say("\n== Part 1: CRT pool cost split (R per trade), n", len(P))
say(f"all: cost {P.c_prod.mean():.3f} = fixed {P.fixed_r.mean():.3f} + swap {P.swap_r.mean():.3f};  gross {P.gross.mean():+.3f}  net {P.y_prod.mean():+.3f}")
say(f"share holding >= 1 rollover: {(P.swap_r > 1e-9).mean():.3f}; mean swap R when held: {P.swap_r[P.swap_r > 1e-9].mean():.3f}")
for key in ["T", "direction", "k_prod"]:
    say(P.groupby(key).agg(n=("c_prod", "size"), cost=("c_prod", "mean"), fixed=("fixed_r", "mean"), swap=("swap_r", "mean"),
                           gross=("gross", "mean"), net=("y_prod", "mean")).round(3).to_string())
P["band"] = pd.cut(P.risk, [0, 2, 3.5, 5, 8, 1e9])
say("by stop in $/oz:\n" + P.groupby("band", observed=True).agg(n=("c_prod", "size"), cost=("c_prod", "mean"), fixed=("fixed_r", "mean"),
    swap=("swap_r", "mean"), gross=("gross", "mean"), net=("y_prod", "mean")).round(3).to_string())
say(f"$ cost per trade at $90 risk: mean ${(P.c_prod * STOP / (1 + P.c_prod)).mean():.2f}  (fixed ${(P.fixed_r * STOP / (1 + P.c_prod)).mean():.2f}, swap ${(P.swap_r * STOP / (1 + P.c_prod)).mean():.2f})")
say(f"\nRule A re-walk: net {P.yA.mean():+.3f} (prod {P.y_prod.mean():+.3f}); cost {P.cA.mean():.3f}; exit kinds {P.kA.value_counts().to_dict()}")

# ---- Part 2: account D ----
rec = json.loads(Path("configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
firm = FirmRules.from_account(rec, account_id="D", consumer="cost_check")
pay = PayoutRules.from_account_record(rec, firm, consumer="cost_check"); CAP = firm.daily_loss_limit_usd


def book(df, y, c, x):
    f = pd.DataFrame({"entry_ts": df.entry_ts.values, "exit_ts": pd.to_datetime(df[x].values), "y_net": df[y].values,
                      "cost_r": df[c].values, "T": df["T"].values}).sort_values("entry_ts").reset_index(drop=True)
    f["usd"] = f.y_net * STOP / (1 + f.cost_r)
    return ss.one_at_a_time(f)


def worlds(tr, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in tr: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, u) for a, b, u in by[src]]
        yield sorted(o)


B = P[P.fixed_r <= 0.10]
say("\n== Part 2: account D, 1,000 worlds")
rows = []
for lab, df, y, c, x in [("as is", P, "y_prod", "c_prod", "x_prod"), ("A NO_OVERNIGHT", P, "yA", "cA", "xA"),
                         ("B MIN_STOP", B, "y_prod", "c_prod", "x_prod"), ("A+B", B, "yA", "cA", "xA")]:
    k = book(df, y, c, x)
    tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
    pa = pd_ = 0; paid = []
    for wl in worlds(tr, 1000, 7):
        p = payout_path(firm, pay, wl, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=max(b for _, b, _ in wl))
        g = [z for z in ((p["funded"] or {}).get("payouts") or []) if z["status"] == "PAID"]
        pa += p["reached_funded"]; pd_ += bool(g); paid.append(sum(z["paid_usd"] for z in g))
    r = dict(rule=lab, trades=len(k), net_r=float(k.y_net.mean()), net_se=float(k.y_net.std() / np.sqrt(len(k))), cost_r=float(k.cost_r.mean()),
             usd=float(k.usd.mean()), passed_all=pa / 1000, paid=pd_ / 1000, mean_paid=float(np.mean(paid)))
    rows.append(r)
    say(f"  {lab:15s} trades {r['trades']:4d}  net R {r['net_r']:+.3f} ±{r['net_se']:.3f}  cost R {r['cost_r']:.3f}  $/trade {r['usd']:+6.2f}"
        f"  passed_all {r['passed_all']:.3f}  paid {r['paid']:.3f}  mean paid ${r['mean_paid']:.0f}")
pd.DataFrame(rows).to_csv(HERE / "cost_check.csv", index=False)
