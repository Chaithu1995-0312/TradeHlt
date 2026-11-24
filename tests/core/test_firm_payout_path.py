"""C0.6 / C10.6: phase 1 -> phase 2 -> funded reward cycles on account D (synthetic trades only)."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from config_layer.strict_config import ConfigKeyMissingError
from core.firm_rules import FirmRules, PayoutRules, payout_goal, payout_path

ROOT = Path(__file__).resolve().parents[2]
D_PATH = ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json"
CAP, STOP = 270.0, 90.0


def _d():
    rec = json.loads(D_PATH.read_text(encoding="utf-8"))
    firm = FirmRules.from_account(rec, account_id="D", consumer="test")
    return firm, PayoutRules.from_account_record(rec, firm, consumer="test"), rec


def _weekday_trades(pnls, start=datetime(2025, 1, 6, 10, 0)):
    """One trade per weekday at 10:00 UTC, closed an hour later."""
    out, day = [], start
    for p in pnls:
        while day.weekday() >= 5:
            day += timedelta(days=1)
        out.append((day, day + timedelta(hours=1), float(p)))
        day += timedelta(days=1)
    return out


class TestPayoutPath:
    def test_account_d_payout_rules(self):
        _, pay, _ = _d()
        assert pay.phase_targets_usd == (480.0, 300.0)
        assert pay.phase_min_trading_days == (5, 5)
        assert (pay.first_reward_after_days, pay.then_every_days) == (21, 14)
        assert (pay.min_withdrawal_usd, pay.payout_fee_fraction, pay.reward_share_fraction) == (20.0, 0.035, 0.8)

    def test_two_phases_then_a_paid_cycle(self):
        firm, pay, _ = _d()
        trades = _weekday_trades([100] * 40)
        out = payout_path(firm, pay, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=trades[-1][1])
        assert [p["result"] for p in out["phases"]] == ["PASS", "PASS"]
        assert [p["trades"] for p in out["phases"]] == [5, 5]
        funded = out["funded"]
        assert out["reached_funded"] and funded["end"] == "DATA_END"
        first = funded["payouts"][0]
        # funded starts at trade 11; its first cycle ends 21 calendar days later = 15 weekday trades closed
        assert first["status"] == "PAID" and first["profit_usd"] == 1500.0
        assert first["paid_usd"] == pytest.approx(1500 * 0.8 * (1 - 0.035), abs=0.01)

    def test_cycle_below_minimum_carries_forward(self):
        firm, pay, _ = _d()
        # phases pass with +100 a day, then funded: +5 a day -> first cycle 15 x 5 = 75 profit? use +1
        trades = _weekday_trades([100] * 10 + [1] * 30)
        out = payout_path(firm, pay, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=trades[-1][1])
        cycles = out["funded"]["payouts"]
        assert cycles[0]["status"] == "CARRIED" and cycles[0]["share_usd"] == pytest.approx(12.0)
        assert cycles[1]["status"] == "PAID"                      # 25 trades x $1 x 0.8 = $20 >= $20
        assert cycles[1]["profit_usd"] == 25.0 and cycles[1]["share_usd"] == pytest.approx(20.0)

    def test_phase_one_breach_ends_the_path(self):
        firm, pay, _ = _d()
        trades = _weekday_trades([-310, 100, 100])
        out = payout_path(firm, pay, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=trades[-1][1])
        assert out["phases"] == [{"phase": 1, "result": "DAILY_BREACH", "trades": 1, "passed_at": None}]
        assert out["funded"] is None and not out["reached_funded"]

    def test_funded_breach_keeps_earlier_payouts(self):
        firm, pay, _ = _d()
        trades = _weekday_trades([100] * 25 + [-310] + [100] * 10)
        out = payout_path(firm, pay, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=trades[-1][1])
        assert out["funded"]["end"] == "DAILY_BREACH"
        assert [c["status"] for c in out["funded"]["payouts"]] == ["PAID"]

    def test_goal_reports_min_and_max_payout(self):
        firm, pay, _ = _d()
        trades = _weekday_trades([100] * 40)
        g = payout_goal(firm, pay, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=trades[-1][1])
        assert g["paths"] == 40 and g["min_payout_pass"] is True
        assert g["max_single_payout_usd"] == pytest.approx(1500 * 0.8 * 0.965, abs=0.01)
        assert g["days_to_first_payout_min"] is not None
        losing = _weekday_trades([-50] * 20)
        g2 = payout_goal(firm, pay, losing, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=losing[-1][1])
        assert g2["min_payout_pass"] is False and g2["max_single_payout_usd"] == 0.0

    @pytest.mark.parametrize("key", ["min_withdrawal_usd", "payout_fee_fraction", "first_reward_after_days"])
    def test_payout_keys_are_required(self, key):
        firm, _, rec = _d()
        del rec["phases"]["funded"][key]
        with pytest.raises(ConfigKeyMissingError):
            PayoutRules.from_account_record(rec, firm, consumer="test")
