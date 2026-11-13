"""ledger_reward_split.py -- the reward-share view of a finished backtest ledger (firm_rules C0.5).

Reads a run's ``<INSTR>_trades.csv`` (INR pre-tax result per closed trade), converts to the account's
USD at its declared rate, and writes ``<INSTR>_reward_split.json`` NEXT TO the run. The run's own
artifacts (summary, trades, report, manifest) are never modified, so run identity and every recorded
hash stay valid and R, admission and breach logic are untouched.

What it states, and what it does not:
  * gross USD of the run and the firm/trader split of that net profit (``FirmRules.payout_split_usd``;
    a net loss pays nothing). The split is on the run's NET result, because a payout is paid on the
    account's profit, not trade by trade.
  * the challenge check for the declared phase: net target reached AND enough distinct firm trading days
    (``firm_rules.trial_status``). A run of two trades cannot pass a 5-day phase however large the gain.
  * NOT tax: the ledger's tax column is booked on 100% of each winning trade; the rate FundedNext
    traders actually pay is not established (2026-11-09), so tax on the trader's part is not computed here.
Usage: python -m core.ledger_reward_split --run-dir <run folder> --account configs/research/accounts/<file>.json
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from core.firm_rules import FirmRules, replay_trials  # noqa: F401  (replay_trials: same module family)
from core.firm_rules import trial_status


def split_run(run_dir: Path, account_record: dict) -> dict:
    run_dir = Path(run_dir)
    firm = FirmRules.from_account(account_record, account_id=str(account_record["account_id"]),
                                  consumer="ledger_reward_split")
    if firm is None:
        raise ValueError("account record declares no firm_rules")
    rate = float(account_record["usd_to_inr_rate"])
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("usd_to_inr_rate must be > 0")
    trades_csv = next(run_dir.glob("*_trades.csv"), None)
    if trades_csv is None:
        raise FileNotFoundError(f"no *_trades.csv in {run_dir}")
    rows = []
    # The run's own trade ledger (INR results), not an OHLCV corpus. The ledger writer never quotes a
    # field, so a plain split is exact; a quote or a short/long row means the file is not what this
    # reader expects and it refuses rather than mis-reading it.
    lines = trades_csv.read_text(encoding="utf-8").splitlines()
    header = lines[0].split(",") if lines else []
    for ln in lines[1:]:
        cells = ln.split(",")
        if '"' in ln or len(cells) != len(header):
            raise ValueError(f"{trades_csv.name}: not a plain unquoted trade ledger")
        r = dict(zip(header, cells))
        if not r.get("closed_at"):
            continue
        rows.append((r["opened_at"], r["closed_at"], float(r["pnl_inr_pre_tax"]) / rate, r["trade_id"]))
    pnl_usd = math.fsum(p for _, _, p, _ in rows)
    split = firm.payout_split_usd(pnl_usd)
    days = sorted({firm.day(o).isoformat() for o, _, _, _ in rows})
    status = trial_status(firm, now=max((c for _, c, _, _ in rows), default="1970-01-01T00:00:00+00:00"),
                          trades=[(o, c, p) for o, c, p, _ in rows]) if rows else None
    return {
        "schema": "ledger_reward_split.v1",
        "run_dir": run_dir.name,
        "trades_csv": trades_csv.name,
        "account": {"id": account_record["account_id"], "label": account_record.get("label"),
                    "program": firm.program, "usd_to_inr_rate": rate,
                    "assumed": "ASSUMED" in str(account_record.get("label", ""))},
        "trades_closed": len(rows),
        "gross_pre_tax_usd": round(pnl_usd, 2),
        "gross_pre_tax_inr": round(pnl_usd * rate, 2),
        "reward_split": None if split is None else {
            "reward_share_fraction": split["reward_share_fraction"],
            "to_trader_usd": round(split["to_trader_usd"], 2), "to_firm_usd": round(split["to_firm_usd"], 2),
            "to_trader_inr": round(split["to_trader_usd"] * rate, 2),
            "applies_to": "funded-account payout; challenge phases carry no reward share"},
        "challenge_check": {
            "phase_target_usd": firm.profit_target_usd, "target_reached": pnl_usd >= firm.profit_target_usd,
            "firm_trading_days": len(days), "min_trading_days": firm.min_trading_days,
            "days_met": len(days) >= firm.min_trading_days,
            "status": status or "NOT_PASSED", "trading_day_dates": days},
        "tax": "not computed: ledger tax_inr is booked on 100% of each win; FundedNext tax rate not established",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--account", required=True)
    a = ap.parse_args(argv)
    rec = json.loads(Path(a.account).read_text(encoding="utf-8"))
    out = split_run(Path(a.run_dir), rec)
    inst = next(Path(a.run_dir).glob("*_trades.csv")).name.split("_trades.csv")[0]
    path = Path(a.run_dir) / f"{inst}_reward_split.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    print(f"written: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
