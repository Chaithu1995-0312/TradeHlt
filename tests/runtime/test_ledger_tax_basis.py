"""Ledger tax basis (capital_management.tax_basis, user 2026-11-02 "Tax net profit").

net_profit_india_fy taxes each Indian financial year's NET profit: a trade books the change in
that year's tax due, so a later loss credits tax back and the year's total is rate * max(net, 0).
per_winning_trade (legacy) taxes every winning trade and never offsets a loss.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import pytest

from runtime.backtest_v2 import (
    TAX_BASES, TAX_BASIS_NET_PROFIT_INDIA_FY, TAX_BASIS_PER_WINNING_TRADE,
    CapitalCurve, india_financial_year, ledger_tax_basis,
)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROD = os.path.join(ROOT, "configs", "production")
RATE = 0.312
SPEC = {"XAUUSD": {"contract_size": 100.0, "lot_step": 0.01, "lot_min": 0.01, "lot_max": 100.0}}


def _curve():
    return CapitalCurve(100_000.0, 0.03, False, instrument="XAUUSD",
                        instrument_specs=SPEC, usd_inr_rate=84.0)


def _book(curve, inr, when, basis=TAX_BASIS_NET_PROFIT_INDIA_FY):
    # 1 lot x 100 oz x 84 INR: pnl_per_unit = inr / 8400
    curve.apply_trade(inr / 8400.0, 1.0, tax_rate=RATE, tax_basis=basis, closed_at=when)
    return curve.last_tax


def test_year_total_is_rate_times_net_profit():
    c = _curve()
    taxes = [_book(c, v, datetime(2025, 5, d)) for d, v in ((1, 10_000.0), (2, -4_000.0), (3, 2_000.0))]
    assert taxes[0] == pytest.approx(3_120.0)
    assert taxes[1] == pytest.approx(-1_248.0)          # the loss credits tax back
    assert sum(taxes) == pytest.approx(RATE * 8_000.0)
    assert c.current_capital == pytest.approx(100_000.0 + 8_000.0 * (1 - RATE))


def test_a_net_losing_year_pays_no_tax():
    c = _curve()
    taxes = [_book(c, v, datetime(2025, 6, d)) for d, v in ((1, 5_000.0), (2, -9_000.0), (3, 1_000.0))]
    assert sum(taxes) == pytest.approx(0.0)
    assert taxes[2] == pytest.approx(0.0)               # still below zero for the year
    assert c.current_capital == pytest.approx(100_000.0 - 3_000.0)


def test_losses_do_not_carry_into_the_next_financial_year():
    c = _curve()
    _book(c, -10_000.0, datetime(2025, 3, 20))          # FY 2024-25
    assert _book(c, 4_000.0, datetime(2025, 4, 2)) == pytest.approx(RATE * 4_000.0)   # FY 2025-26


def test_financial_year_boundary_is_dated_in_ist():
    assert india_financial_year(datetime(2025, 3, 31, 18, 29)) == 2024       # 23:59 IST 31 Mar
    assert india_financial_year(datetime(2025, 3, 31, 18, 30)) == 2025       # 00:00 IST 1 Apr
    assert india_financial_year(datetime(2025, 3, 31, 18, 30, tzinfo=timezone.utc)) == 2025


def test_per_winning_trade_never_offsets_a_loss():
    c = _curve()
    w = TAX_BASIS_PER_WINNING_TRADE
    assert _book(c, 10_000.0, datetime(2025, 5, 1), w) == pytest.approx(3_120.0)
    assert _book(c, -4_000.0, datetime(2025, 5, 2), w) == 0.0


def test_net_basis_needs_a_close_time_and_a_known_basis():
    c = _curve()
    with pytest.raises(ValueError):
        c.apply_trade(1.0, 1.0, tax_rate=RATE, tax_basis=TAX_BASIS_NET_PROFIT_INDIA_FY, closed_at=None)
    with pytest.raises(ValueError):
        c.apply_trade(1.0, 1.0, tax_rate=RATE, tax_basis="per_year", closed_at=datetime(2025, 5, 1))
    with pytest.raises(ValueError):
        c.apply_trade(1.0, 1.0, tax_rate=RATE, tax_basis=None, closed_at=datetime(2025, 5, 1))


def test_strict_config_read():
    from config_layer.strict_config import ConfigKeyMissingError
    with pytest.raises(ConfigKeyMissingError):
        ledger_tax_basis({"tax_rate_on_profit": RATE}, consumer="test")
    with pytest.raises(ValueError):
        ledger_tax_basis({"tax_basis": "yearly"}, consumer="test")


def test_every_config_with_a_tax_rate_declares_the_net_basis():
    seen = 0
    for name in sorted(os.listdir(PROD)):
        if not name.endswith(".json") or "archived" in name:
            continue
        with open(os.path.join(PROD, name), encoding="utf-8") as fh:
            cm = json.load(fh).get("capital_management")
        if isinstance(cm, dict) and "tax_rate_on_profit" in cm:
            seen += 1
            assert cm.get("tax_basis") in TAX_BASES, name
            assert cm["tax_basis"] == TAX_BASIS_NET_PROFIT_INDIA_FY, name
    assert seen > 0
