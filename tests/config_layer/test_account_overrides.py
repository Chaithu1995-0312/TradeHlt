"""Per-account limits (user decision 2026-11-02).

An account entry in ``capital_management.accounts`` may declare its own stop share,
minimum-profit share, investment share, tax rate and risk-gate limits. An account that
declares none must read exactly the shared values; unknown keys are refused.
"""
from __future__ import annotations

import pytest

from core.position_sizing import AccountRules, NetTargetPolicy, active_account_view

_CM = {
    "active_account": "B",
    "accounts": {
        "A": {"label": "10 lakh", "total_capital_inr": 1_000_000},
        "B": {"label": "1 lakh", "total_capital_inr": 100_000},
        "C": {"label": "funded", "total_capital_inr": 504_000, "_comment": "ignored",
              "max_sl_fraction_of_trade": 0.15, "min_net_target_fraction_of_trade": 0.15,
              "max_daily_loss_pct": 4.5, "max_portfolio_risk_pct": 1.5, "source": "test"},
    },
    "per_trade_investment_pct": 0.1,
    "max_sl_fraction_of_trade": 0.3,
    "min_net_target_fraction_of_trade": 0.3,
    "tax_rate_on_profit": 0.312,
    "net_target_check_enabled": True,
}
_GATE = {"max_daily_loss_pct": 9.0, "max_portfolio_risk_pct": 5.0}


def _cm(account: str, **extra) -> dict:
    return {**_CM, "active_account": account, **extra}


@pytest.mark.parametrize("account,capital,stop", [("A", 1_000_000, 30_000), ("B", 100_000, 3_000)])
def test_account_without_overrides_reads_the_shared_values(account, capital, stop):
    rules = AccountRules.from_capital_management(_cm(account), consumer="test")
    policy = NetTargetPolicy.from_capital_management(_cm(account), consumer="test")
    assert (rules.capital_inr, rules.max_sl_inr, rules.max_sl_fraction_of_capital) == (capital, stop, 0.03)
    assert policy.min_net_target_inr(rules.capital_inr) == pytest.approx(stop)
    assert policy.tax_rate_on_profit == 0.312
    assert rules.gate_limit("max_daily_loss_pct", _GATE) == 9.0
    assert rules.gate_limit("max_portfolio_risk_pct", _GATE) == 5.0
    assert active_account_view(_cm(account), consumer="test") == _cm(account)


def test_account_overrides_reach_sizing_net_target_and_gate():
    rules = AccountRules.from_capital_management(_cm("C"), consumer="test")
    policy = NetTargetPolicy.from_capital_management(_cm("C"), consumer="test")
    assert rules.investment_inr == pytest.approx(50_400)
    assert rules.max_sl_inr == pytest.approx(7_560)            # 1.5 % of capital = $90 at 84
    assert rules.max_sl_fraction_of_capital == pytest.approx(0.015)
    assert policy.min_net_target_inr(rules.capital_inr) == pytest.approx(7_560)
    assert policy.tax_rate_on_profit == 0.312                   # not overridden -> shared value
    assert rules.gate_limit("max_daily_loss_pct", _GATE) == 4.5
    assert rules.gate_limit("max_portfolio_risk_pct", _GATE) == 1.5
    # the flat section itself is untouched
    assert _CM["max_sl_fraction_of_trade"] == 0.3


def test_unknown_account_key_is_refused():
    cm = _cm("C")
    cm["accounts"] = {**cm["accounts"], "C": {**cm["accounts"]["C"], "max_sl_fracton_of_trade": 0.1}}
    with pytest.raises(ValueError, match="unknown key"):
        AccountRules.from_capital_management(cm, consumer="test")
    with pytest.raises(ValueError, match="unknown key"):
        NetTargetPolicy.from_capital_management(cm, consumer="test")


def test_gate_limit_rejects_a_non_gate_key_and_out_of_range_percent():
    rules = AccountRules.from_capital_management(_cm("C"), consumer="test")
    with pytest.raises(KeyError):
        rules.gate_limit("max_trades_per_day", _GATE)
    with pytest.raises(ValueError, match="percent"):
        AccountRules("X", 1.0, 0.1, 0.3, max_daily_loss_pct=0.0)


def test_active_config_account_c_matches_the_user_decision():
    """The active config's account C: $6,000 FundedNext trial, $90 stop, 4.5 % day, one trade open."""
    from config_layer.production_config import get_prod_section

    cm = get_prod_section("capital_management")
    if "C" not in cm.get("accounts", {}):
        pytest.skip("active config declares no account C")
    rules = AccountRules.from_capital_management({**cm, "active_account": "C"}, consumer="test")
    fx = float(cm["usd_to_inr_rate"])
    assert rules.capital_inr / fx == pytest.approx(6_000)
    assert rules.max_sl_inr / fx == pytest.approx(90)
    gate = get_prod_section("ultron_risk_gate")
    assert rules.gate_limit("max_daily_loss_pct", gate) * rules.capital_inr / 100 / fx == pytest.approx(270)
    assert rules.gate_limit("max_portfolio_risk_pct", gate) == pytest.approx(rules.max_sl_fraction_of_capital * 100)
