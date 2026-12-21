"""Account D funnel re-run under the firm_legal trial policy (scratch, read-only, training windows only). 2026-12-21.

Owner 2026-12-21 ("merged rerun"), after TradeHlt PR #7. Same books and world resampler as
docs/analysis/account_d_research_proofs_20261129/account_d_funnel.py (CRT kept book and RANDOM book from
ideas256_pool.parquet, $90 stop, one trade at a time, day-block worlds, seed 7), plus the zero-edge twin of each
book (every trade's $ shifted so the book's mean $ is 0). Each book runs under:
  legacy               the pre-2026-12-20 replay (reproduces the 2026-11-28 funnel)
  firm_legal           target lock with 0.01-lot fillers, size down near the floor (STUCK below $30), overlap summed,
                       daily limit only when exceeded
  firm_legal+on_demand the same, funded payouts on the on_demand option (90%, >= 2% growth, best day < 40%)
Reported per row: phase 1 pass, reached funded, paid (>= 1 PAID cycle), breach, STUCK, mean paid $, and the money
view: mean net $ per account bought (paid - $59.99 fee + fee back with the first reward) and share of worlds with net > 0.
A candidate only counts if it beats ITS OWN zero-edge twin under the same policy (firm_legal lifts every book).

Run from the TradeHlt repo root:
  python docs/analysis/account_d_firm_legal_20261221/funnel_firm_legal.py --pool <ideas256_pool.parquet> [--worlds 1000]
"""
import argparse
import json
import random
import sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from core.firm_rules import LEGACY_POLICY, FirmRules, PayoutRules, TrialPolicy, payout_path  # noqa: E402
from research.study import stack_search as ss  # noqa: E402

HERE = Path(__file__).parent
STOP = 90.0
REC = json.loads(Path("configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
FIRM = FirmRules.from_account(REC, account_id="D", consumer="funnel_firm_legal")
CAP = FIRM.daily_loss_limit_usd          # same cap the 2026-11-28 funnel used
LEGAL = TrialPolicy.from_account_record(REC, "firm_legal", consumer="funnel_firm_legal")
PAY_21 = PayoutRules.from_account_record(REC, FIRM, consumer="funnel_firm_legal")
PAY_OD = PayoutRules.from_account_record(REC, FIRM, consumer="funnel_firm_legal", option="on_demand")
FEE = float(PAY_21.challenge_fee_usd)


def book(pool: pd.DataFrame, name: str) -> pd.DataFrame:
    d = pool[pool.set == name]
    f = pd.DataFrame({"entry_ts": d.entry_ts.values, "exit_ts": pd.to_datetime(d.x_prod.values), "y_net": d.y_prod.values,
                      "cost_r": d.c_prod.values}).sort_values("entry_ts").reset_index(drop=True)
    f["usd"] = f.y_net * STOP / (1 + f.cost_r)
    return ss.one_at_a_time(f)


def trades(k: pd.DataFrame, shift: float = 0.0) -> list:
    return [(a.to_pydatetime(), b.to_pydatetime(), u + shift) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]


def worlds(tr: list, n: int, seed: int):
    """Day-block reshuffle, exactly as account_d_funnel.worlds."""
    r = random.Random(seed)
    by = defaultdict(list)
    for t in tr:
        by[FIRM.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days))
        o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days)
            o += [(a + sh, b + sh, u) for a, b, u in by[src]]
        yield sorted(o)


def run(tr: list, n: int, policy: TrialPolicy, pay: PayoutRules) -> dict:
    c = defaultdict(int)
    paid_usd, net_usd = [], []
    for w in worlds(tr, n, 7):
        p = payout_path(FIRM, pay, w, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                        data_end=max(b for _, b, _ in w), policy=policy)
        ends = [ph["result"] for ph in p["phases"]] + ([p["funded"]["end"]] if p["funded"] else [])
        good = [x for x in ((p["funded"] or {}).get("payouts") or []) if x["status"] == "PAID"]
        total = sum(x["paid_usd"] for x in good)
        c["phase1"] += bool(p["phases"]) and p["phases"][0]["result"] == "PASS"
        c["funded"] += p["reached_funded"]
        c["paid"] += bool(good)
        c["breach"] += any(e in ("DAILY_BREACH", "OVERALL_BREACH") for e in ends)
        c["stuck"] += "STUCK" in ends
        paid_usd.append(total)
        net_usd.append(total - FEE + (FEE if good and PAY_21.fee_refunded_with_first_reward else 0.0))
    return {"phase1_pass": c["phase1"] / n, "reached_funded": c["funded"] / n, "paid": c["paid"] / n,
            "breach": c["breach"] / n, "stuck": c["stuck"] / n, "mean_paid_usd": float(np.mean(paid_usd)),
            "mean_net_per_account_usd": float(np.mean(net_usd)), "net_positive_share": float(np.mean(np.array(net_usd) > 0))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True, help="ideas256_pool.parquet (from ideas256_pool.py)")
    ap.add_argument("--worlds", type=int, default=1000)
    a = ap.parse_args()
    pool = pd.read_parquet(a.pool)
    log = open(HERE / "funnel_firm_legal.log", "w", encoding="utf-8")

    def say(s: str) -> None:
        print(s, flush=True)
        log.write(s + "\n")
        log.flush()

    say(f"pool {a.pool}  worlds {a.worlds}  seed 7  stop ${STOP:.0f}  fee ${FEE}")
    rows = []
    for name in ("CRT", "RANDOM"):
        k = book(pool, name)
        mu = float(k.usd.mean())
        say(f"\n{name}: {len(k)} trades one at a time, mean net ${mu:+.2f} ({k.y_net.mean():+.3f}R)")
        for label, shift in ((name, 0.0), (f"{name} zero-edge twin", -mu)):
            tr = trades(k, shift)
            for pol_name, pol, pay in (("legacy", LEGACY_POLICY, PAY_21), ("firm_legal", LEGAL, PAY_21),
                                       ("firm_legal+on_demand", LEGAL, PAY_OD)):
                r = run(tr, a.worlds, pol, pay)
                r.update(book=label, policy=pol_name)
                rows.append(r)
                say(f"  {label:24s} {pol_name:21s} p1 {r['phase1_pass']:.3f} funded {r['reached_funded']:.3f} "
                    f"paid {r['paid']:.3f} breach {r['breach']:.3f} stuck {r['stuck']:.3f} "
                    f"mean paid ${r['mean_paid_usd']:6.1f} net/account ${r['mean_net_per_account_usd']:+7.1f} "
                    f"net>0 {r['net_positive_share']:.3f}")
    df = pd.DataFrame(rows)
    df.to_csv(HERE / "funnel_firm_legal.csv", index=False)
    say("\nEdge over the zero-edge twin (same policy): paid and net $ per account")
    for name in ("CRT", "RANDOM"):
        for pol in df.policy.unique():
            x = df[(df.book == name) & (df.policy == pol)].iloc[0]
            t = df[(df.book == f"{name} zero-edge twin") & (df.policy == pol)].iloc[0]
            say(f"  {name:7s} {pol:21s} paid {x.paid - t.paid:+.3f}  net/account ${x.mean_net_per_account_usd - t.mean_net_per_account_usd:+.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
