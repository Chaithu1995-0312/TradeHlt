"""Account D: where do worlds fail and why the payout does not build (scratch, read-only, training windows only). 2026-11-28.
Same CRT kept book / RANDOM book as account_def_payout.py ($90 stop, one trade at a time, firm rules only, 1,000 worlds seed 7).
Part 1: trade-level stats (win rate, net/gross/cost R, $ per trade, trades per 14 days) by book, timeframe, direction.
Part 2: per world, the stage where the path ends and why: STUCK (admission refuses every later trade: equity
        within one stop of the max-loss floor), DAILY / OVERALL breach, DATA_END; days and trades per phase; funded cycles.
Part 3: edge sweep on the CRT book: every trade's $ shifted by d x $90 (d = demeaned, 0, +0.05 ... +0.30 R) -> pass / paid."""
import json, random, sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import FirmRules, PayoutRules, _rows, _trial, admission, payout_path, REASON_OVERALL
from research.study import stack_search as ss

HERE = Path(__file__).parent; STOP = 90.0
D = pd.read_parquet(HERE / "ideas256_pool.parquet")
rec = json.loads(Path("configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
firm = FirmRules.from_account(rec, account_id="D", consumer="account_d_funnel")
pay = PayoutRules.from_account_record(rec, firm, consumer="account_d_funnel")
CAP = firm.daily_loss_limit_usd
out = open(HERE / "account_d_funnel.log", "w", encoding="utf-8")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.write(s + "\n"); out.flush()


def book(s):
    d = D[D.set == s]
    f = pd.DataFrame({"entry_ts": d.entry_ts.values, "exit_ts": pd.to_datetime(d.x_prod.values), "y_net": d.y_prod.values,
                      "cost_r": d.c_prod.values, "T": d["T"].values, "dir": d.direction.values, "kind": d.k_prod.values}
                     ).sort_values("entry_ts").reset_index(drop=True)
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


def stuck(taken, later, phase_firm):
    """True when admission refuses the remaining trades for lack of max-loss room."""
    if not later: return False
    rs = Counter(admission(phase_firm, now=o, trades=taken, floating_usd=0.0, stop_budget_usd=STOP,
                           own_daily_cap_usd=CAP)[0] for o, _, _, _ in later[-20:])
    return rs.most_common(1)[0][0] == REASON_OVERALL


def phase_detail(w):
    """Re-run the phases to label how each ended (payout_path does not keep the taken list)."""
    from dataclasses import replace
    rows = _rows(w); i = 0; det = []
    for k, (target, mind) in enumerate(zip(pay.phase_targets_usd, pay.phase_min_trading_days), start=1):
        st = replace(firm, profit_target_usd=float(target), min_trading_days=int(mind))
        res, taken = _trial(st, rows[i:], own_daily_cap_usd=CAP, stop_budget_usd=STOP)
        net = sum(p for _, _, p in taken)
        if res == "TIMEOUT":
            later = [r for r in rows[i:] if not taken or r[0] > taken[-1][0]]
            res = "STUCK_AT_FLOOR" if stuck(taken, later, st) else "DATA_END"
        span = (taken[-1][1] - rows[i][0]).days if taken else 0
        det.append(dict(phase=k, res=res, trades=len(taken), net=net, days=span,
                        peak=max(np.cumsum([p for _, _, p in taken])) if taken else 0.0))
        if res != "PASS": break
        pa = taken[-1][1]
        while i < len(rows) and rows[i][0] < pa: i += 1
    return det


def run(tr, n, label, detail=True):
    c = Counter(); ph = defaultdict(list); fund = Counter(); paid_usd = []; cyc = Counter(); fdays = []
    for w in worlds(tr, n, 7):
        p = payout_path(firm, pay, w, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=max(b for _, b, _ in w))
        pays = [x for x in ((p["funded"] or {}).get("payouts") or [])]
        good = [x for x in pays if x["status"] == "PAID"]
        paid_usd.append(sum(x["paid_usd"] for x in good)); c["paid"] += bool(good); c["passed_all"] += p["reached_funded"]
        if detail:
            det = phase_detail(w)
            last = det[-1]
            c[f"end_p{last['phase']}_{last['res']}"] += 1 if last["res"] != "PASS" else 0
            for d in det: ph[(d["phase"], d["res"])].append(d)
        if p["funded"]:
            f = p["funded"]; end = f["end"]
            if end == "DATA_END" and f.get("unsettled_profit_usd", 0) <= -(firm.max_loss_usd - STOP): end = "STUCK_AT_FLOOR"
            fund[end] += 1
            for x in pays: cyc[x["status"]] += 1
            if f.get("start"): fdays.append((max(b for _, b, _ in w) - pd.Timestamp(f["start"]).to_pydatetime().replace(tzinfo=None)).days)
    row = dict(label=label, passed_all=c["passed_all"] / n, paid=c["paid"] / n, mean_paid=float(np.mean(paid_usd)))
    if detail:
        p1 = sum(len(v) for (k, _), v in ph.items() if k == 1)
        say(f"\n[{label}] worlds {n}")
        for (k, r), v in sorted(ph.items()):
            say(f"  phase {k} {r:15s} share of all worlds {len(v) / n:.3f}  trades med {np.median([x['trades'] for x in v]):.0f}"
                f"  days med {np.median([x['days'] for x in v]):.0f}  net med {np.median([x['net'] for x in v]):+.0f}"
                f"  peak med {np.median([x['peak'] for x in v]):+.0f}")
        say(f"  reached funded {c['passed_all'] / n:.3f}; funded ends {dict((a, round(b / n, 3)) for a, b in fund.items())}")
        say(f"  funded cycles {dict(cyc)}  funded days available med {np.median(fdays) if fdays else 0:.0f}")
        say(f"  paid {c['paid'] / n:.3f}  mean paid per world ${np.mean(paid_usd):.1f}")
    return row


tr_all = {}
for s in ("CRT", "RANDOM"):
    k = book(s); tr_all[s] = k
    span = (k.exit_ts.max() - k.entry_ts.min()).days
    win = (k.kind == "TP_HIT").mean(); gross = (k.y_net + k.cost_r)
    say(f"\n== {s} book: {len(k)} trades over {span} calendar days in the source windows -> {len(k) / span * 14:.1f} per 14 days")
    say(f"   win rate {win:.3f}  mean net R {k.y_net.mean():+.3f} (se {k.y_net.std() / np.sqrt(len(k)):.3f})  mean gross R {gross.mean():+.3f}"
        f"  mean cost R {k.cost_r.mean():.3f}  mean $ {k.usd.mean():+.2f}  sd $ {k.usd.std():.1f}")
    say(f"   avg win $ {k.usd[k.usd > 0].mean():+.1f}  avg loss $ {k.usd[k.usd <= 0].mean():+.1f}  break-even win rate at these sizes "
        f"{-k.usd[k.usd <= 0].mean() / (k.usd[k.usd > 0].mean() - k.usd[k.usd <= 0].mean()):.3f}")
    for g, gg in k.groupby(["T", "dir"]):
        say(f"   {g}: n {len(gg)} win {(gg.kind == 'TP_HIT').mean():.3f} net R {gg.y_net.mean():+.3f} cost R {gg.cost_r.mean():.3f}")
    say(f"   exit kinds {k.kind.value_counts().to_dict()}")

res = []
for s, k in tr_all.items():
    tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
    res.append(run(tr, 1000, s))

k = tr_all["CRT"]; mu = k.usd.mean()
say("\n== edge sweep on the CRT book (every trade $ + d x $90), 400 worlds each")
for lab, sh in [("demeaned (edge 0)", -mu)] + [(f"+{d:.2f}R", d * STOP) for d in (0.05, 0.10, 0.15, 0.20, 0.30)]:
    tr = [(a.to_pydatetime(), b.to_pydatetime(), u + sh) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
    r = run(tr, 400, lab, detail=False); res.append(r)
    say(f"  {lab:18s} mean $/trade {mu + sh if lab.startswith('+') else 0.0:+6.2f}  passed_all {r['passed_all']:.3f}  paid {r['paid']:.3f}  mean paid ${r['mean_paid']:.0f}")
pd.DataFrame(res).to_csv(HERE / "account_d_funnel.csv", index=False)
