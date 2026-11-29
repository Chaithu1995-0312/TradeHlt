"""Account E (Stellar 1-Step 6K) payout run vs D (scratch, read-only, training windows only). 2026-11-28.
Same CRT kept book and RANDOM book as ideas256 (close fill, one trade at a time), dollars = y_net x $90 / (1 + cost_r).
Firm rules only: own daily cap = the firm's daily limit, max_loss_buffer 0. 1,000 day-block worlds, seed 7."""
import json, random, sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import FirmRules, PayoutRules, _rows, _trial, payout_path
from research.study import stack_search as ss

HERE = Path(__file__).parent; N = 1000; STOPS = {"D": 90.0, "E": 54.0, "F": 60.0}
D = pd.read_parquet(HERE / "ideas256_pool.parquet")
ACC = {}
for n in ("d_stellar_2step_6k", "e_stellar_1step_6k", "f_stellar_lite_5k"):
    rec = json.loads(Path(f"configs/research/accounts/account_{n}.json").read_text(encoding="utf-8"))
    f = FirmRules.from_account(rec, account_id=rec["account_id"], consumer="account_def_payout")
    ACC[rec["account_id"]] = (f, PayoutRules.from_account_record(rec, f, consumer="account_def_payout"))


def book(s, STOP):
    d = D[D.set == s]
    f = pd.DataFrame({"entry_ts": d.entry_ts.values, "exit_ts": pd.to_datetime(d.x_prod.values), "y_net": d.y_prod.values,
                      "cost_r": d.c_prod.values, "T": d["T"].values}).sort_values("entry_ts").reset_index(drop=True)
    f["usd"] = f.y_net * STOP / (1 + f.cost_r)
    return ss.one_at_a_time(f)


def worlds(tr, firm, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in tr: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, u) for a, b, u in by[src]]
        yield sorted(o)


rows = []
for s in ("CRT", "RANDOM"):
    for aid, (firm, pay) in ACC.items():
        STOP = STOPS[aid]; k = book(s, STOP)
        tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
        cap = firm.daily_loss_limit_usd
        c = defaultdict(float); paid_usd, n_pay = [], []
        for w in worlds(tr, firm, N, 7):
            res, _ = _trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=STOP); c["p1_" + res] += 1
            p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=STOP, data_end=max(b for _, b, _ in w))
            ph = [x["result"] for x in p["phases"]]; fu = p["funded"] or {}
            end = fu.get("end", "") if p["funded"] else ""
            pays = [x for x in (fu.get("payouts") or []) if x["status"] == "PAID"]
            c["passed_all"] += bool(p["reached_funded"]); c["breach_any"] += any("BREACH" in e for e in ph + [end])
            c["paid"] += bool(pays); n_pay.append(len(pays))
            paid_usd.append(sum(x.get("paid_usd", 0.0) for x in pays))
        row = dict(book=s, account=aid, stop=STOP, trades=len(k), daily_cap=cap, max_loss=firm.max_loss_usd,
                   **{a: b / N for a, b in c.items()}, mean_paid_usd=float(np.mean(paid_usd)),
                   paid_usd_if_paid=float(np.mean([x for x in paid_usd if x > 0])) if any(paid_usd) else 0.0,
                   payouts_if_paid=float(np.mean([x for x in n_pay if x > 0])) if any(n_pay) else 0.0)
        print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in row.items()}, flush=True); rows.append(row)
pd.DataFrame(rows).to_csv(HERE / "account_def_payout.csv", index=False)
