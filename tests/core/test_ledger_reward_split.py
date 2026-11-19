"""ledger_reward_split: converts a run's INR pre-tax ledger to USD, splits profit, checks the phase."""
import csv
import json
from pathlib import Path

import pytest

from core.ledger_reward_split import split_run

ROOT = Path(__file__).resolve().parents[2]
ACCOUNT = json.loads((ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))


def _run(tmp_path, pnls):
    d = tmp_path / "run_x"
    d.mkdir()
    with open(d / "XAUUSD_trades.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["trade_id", "opened_at", "closed_at", "pnl_inr_pre_tax"])
        w.writeheader()
        for i, p in enumerate(pnls):
            day = 10 + i
            w.writerow({"trade_id": f"T{i}", "opened_at": f"2026-09-{day}T13:00:00+00:00",
                        "closed_at": f"2026-09-{day}T14:00:00+00:00", "pnl_inr_pre_tax": p})
    return d


def test_profit_is_split_and_not_enough_days(tmp_path):
    out = split_run(_run(tmp_path, [12600.0, 12600.0]), ACCOUNT)          # 2 x $150
    assert out["gross_pre_tax_usd"] == pytest.approx(300.0)
    assert out["reward_split"]["to_trader_usd"] == pytest.approx(240.0)
    assert out["reward_split"]["to_firm_usd"] == pytest.approx(60.0)
    assert out["challenge_check"]["days_met"] is False
    assert out["challenge_check"]["status"] == "NOT_PASSED"


def test_target_and_days_pass_the_phase(tmp_path):
    out = split_run(_run(tmp_path, [12600.0 * 1.0] * 5 + [12600.0]), ACCOUNT)   # 6 days, $900
    assert out["challenge_check"]["target_reached"] and out["challenge_check"]["days_met"]
    assert out["challenge_check"]["status"] == "firm_target_reached"


def test_net_loss_pays_nothing(tmp_path):
    out = split_run(_run(tmp_path, [-8400.0, 4200.0]), ACCOUNT)           # -$100 + $50
    assert out["reward_split"]["to_trader_usd"] == 0.0 and out["reward_split"]["to_firm_usd"] == 0.0


def test_account_without_firm_rules_is_refused(tmp_path):
    rec = {k: v for k, v in ACCOUNT.items() if k != "firm_rules"}
    with pytest.raises(ValueError):
        split_run(_run(tmp_path, [1.0]), rec)
