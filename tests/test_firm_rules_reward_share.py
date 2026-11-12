"""Reward share: declared on the assumed account D, absent (UNKNOWN) on account C, payouts only."""
import json
from pathlib import Path

import pytest

from core.firm_rules import FirmRules

ROOT = Path(__file__).resolve().parents[1]
D_PATH = ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json"
ACTIVE = (ROOT / "configs/production/ACTIVE_VERSION").read_text().strip()


def _d():
    rec = json.loads(D_PATH.read_text(encoding="utf-8"))
    return FirmRules.from_account(rec, account_id="D", consumer="test"), rec


def test_account_d_matches_stellar_two_step_rules():
    firm, rec = _d()
    assert (firm.initial_balance_usd, firm.profit_target_usd) == (6000, 480)     # Phase 1: 8%
    assert (firm.daily_loss_limit_usd, firm.max_loss_usd) == (300, 600)          # 5% / 10%
    assert firm.min_trading_days == 5
    assert firm.reward_share_fraction == 0.80
    assert rec["phases"]["phase_2"]["profit_target_usd"] == 300                  # 5%
    # one stop of $90 plus the buffer fits the firm's overall limit; capital matches the balance
    assert firm.check_account(capital_inr=rec["total_capital_inr"], usd_inr_rate=rec["usd_to_inr_rate"],
                              own_daily_cap_usd=270, stop_budget_usd=90) == []


def test_payout_split_only_shares_profit():
    firm, _ = _d()
    win = firm.payout_split_usd(300.0)
    assert win["to_trader_usd"] == pytest.approx(240.0)
    assert win["to_firm_usd"] == pytest.approx(60.0)
    loss = firm.payout_split_usd(-120.0)
    assert loss["to_trader_usd"] == 0.0 and loss["to_firm_usd"] == 0.0


def test_undeclared_reward_share_is_unknown_not_full():
    cfg = json.loads((ROOT / f"configs/production/{ACTIVE}.json").read_text(encoding="utf-8"))
    cm = cfg["capital_management"]
    firm = FirmRules.from_account(cm["accounts"]["C"], account_id="C", consumer="test")
    assert firm is not None and firm.reward_share_fraction is None
    assert firm.payout_split_usd(300.0) is None


@pytest.mark.parametrize("bad", [0, -0.1, 1.5])
def test_reward_share_must_be_a_fraction(bad):
    _, rec = _d()
    rec["firm_rules"]["reward_share_fraction"] = bad
    with pytest.raises(ValueError):
        FirmRules.from_account(rec, account_id="D", consumer="test")
