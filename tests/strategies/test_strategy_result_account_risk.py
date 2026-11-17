"""Strategy validation and sizing must share the selected AccountRules budget."""
from copy import deepcopy

import pytest

from config_layer import production_config
from config_layer.strict_config import ConfigKeyMissingError
from strategies.strategy_result import StrategyResult


def account_config(account):
    return {
        "active_account": account,
        "accounts": {"A": {"total_capital_inr": 1_000_000}, "B": {"total_capital_inr": 100_000}},
        "per_trade_investment_pct": 0.1,
        "max_sl_fraction_of_trade": 0.3,
    }


def result(risk):
    return StrategyResult(
        score=0.8, intent="BREAKOUT", regime="TRENDING", signal="BUY",
        confidence=0.8, entry=100, sl=90, tp=120, sl_inr=risk,
        tp_inr=2 * risk, roi_min=1, roi_max=2,
        strategy_id="S1", pair="BTCUSDT", timeframe="H4",
    )


@pytest.mark.parametrize("account,limit", [("A", 30_000), ("B", 3_000)])
def test_selected_account_boundary(monkeypatch, account, limit):
    cfg = account_config(account)
    monkeypatch.setattr(production_config, "get_prod_section", lambda section: deepcopy(cfg))
    assert result(limit).validate()
    with pytest.raises(ValueError, match="exceeds max allowed INR"):
        result(limit + 0.01).validate()


def test_same_result_revalidated_under_current_account(monkeypatch):
    cfg = account_config("A")
    monkeypatch.setattr(production_config, "get_prod_section", lambda section: deepcopy(cfg))
    trade = result(28_764.62)  # Previously rejected Account-A candidate.
    assert trade.validate()
    cfg["active_account"] = "B"
    with pytest.raises(ValueError, match="exceeds max allowed INR"):
        trade.validate()


def test_missing_account_does_not_restore_fixed_ceiling(monkeypatch):
    cfg = account_config("UNDECLARED")
    monkeypatch.setattr(production_config, "get_prod_section", lambda section: deepcopy(cfg))
    with pytest.raises(ConfigKeyMissingError):
        result(100).validate()
