"""Saved account allocation is not broker position sizing."""
import copy
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

ROOT=Path(__file__).resolve().parents[2]
SPEC=importlib.util.spec_from_file_location("account_table",ROOT/"tools/btc_chart/trade_account_table.py")
table=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(table)


def test_declared_account_allocations_and_units():
    report=table.export()
    assert report["account_plan"]["A"]["capital_inr"]==1000000
    assert report["account_plan"]["A"]["planned_investment_inr"]==100000
    assert report["account_plan"]["B"]["capital_inr"]==100000
    assert report["account_plan"]["B"]["planned_investment_inr"]==10000
    assert report["actual_broker_balance_verified"] is False
    assert report["broker_position_size"] is None
    assert report["required_margin"] is None
    assert report["money_pnl"] is None


def test_every_price_and_outcome_is_the_original_saved_label():
    report=table.export()
    h=table.ranges()
    data,_=h.read_inputs()
    labels={r["number"]:r for r in data["hypothetical"]["rows"]}
    candles={r["timestamp"]:r for r in data["bars"]}
    assert len(report["rows"])==23
    assert sum(r["later_segment"] for r in report["rows"])==11
    for row in report["rows"]:
        raw=labels[row["id"]]
        assert [row[k] for k in ("entry_usdt","initial_sl_usdt","tp1_usdt","tp2_usdt")]==[
            raw[k] for k in ("entry","sl","tp1","tp2")]
        assert row["gross_r"]==raw["gross_r"]
        assert row["saved_outcome"]==raw["outcome"]
        assert row["entry_close_utc"]==raw["known_at"]
        candle=candles[row["entry_candle_utc"]]
        assert row["candle_open_usdt"]==candle["open"]
        assert row["candle_close_usdt"]==candle["close"]==row["entry_usdt"]
        assert row["account_A_planned_investment_inr"]==100000
        assert row["account_B_planned_investment_inr"]==10000
    assert report["outcomes"]==dict(TP1_TP2=5,TP1_BE_STOP=11,STOPPED=7)


def test_conflicting_or_disabled_saved_plan_is_not_silently_used():
    p=ROOT/"results/research/h4_confirmation_close_20261019/source_profile.json"
    profile=json.loads(p.read_text(encoding="utf-8"))
    changed=copy.deepcopy(profile)
    changed["capital_management"]["per_trade_investment_inr"]=11000
    with pytest.raises(ValueError,match="explicit base"):
        table.account_plan(changed)
    changed["capital_management"]["net_target_check_enabled"]=False
    with pytest.raises(ValueError,match="not enabled"):
        table.account_plan(changed)


def test_outputs_are_complete_and_links_resolve():
    saved=json.loads((table.OUT/"investment_report.json").read_text(encoding="utf-8"))
    assert saved==table.export()
    with (table.OUT/"investment_table.csv").open(encoding="utf-8",newline="") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==23
    assert {r["account_B_planned_investment_inr"] for r in rows}=={"10000.0"}
    html=table.PAGE.read_text(encoding="utf-8")
    assert "Prices are USDT; planned investment is INR" in html
    assert "full saved 30%-of-margin loss budget" in html
    assert "Actual broker position size" in html
    for title in ["Entry candle UTC","Entry close UTC","Candle open USDT","Candle close USDT"]:
        assert "<th>"+title+"</th>" in html
    for link in re.findall(r'href="([^"]+)"',html):
        assert (table.PAGE.parent/link).resolve().exists()


def test_cash_return_totals_use_fixed_risk_and_include_losses():
    report=table.export()
    model=report["return_illustration"]
    assert model["compounding"] is False
    assert model["fees_deducted"] is False and model["tax_deducted"] is False
    assert model["broker_leverage_verified"] is False
    b=model["totals"]["B"]
    assert b["fixed_margin_per_trade_inr"]==10000
    assert b["fixed_sl_risk_inr"]==3000
    assert b["gross_winning_pnl_inr"]==47250
    assert b["gross_losing_pnl_inr"]==-21000
    assert b["total_gross_pnl_inr"]==26250
    assert b["illustrative_ending_capital_inr"]==126250
    assert b["simple_return_on_starting_capital_pct"]==26.25
    a=model["totals"]["A"]
    assert a["total_gross_pnl_inr"]==262500
    assert a["illustrative_ending_capital_inr"]==1262500
    assert report["money_pnl"] is None  # actual realized account P/L is still unknown


def test_each_outcome_has_correct_illustrative_risk_and_margin_release():
    report=table.export()
    expected={"TP1_TP2":(4500,14500),"TP1_BE_STOP":(2250,12250),"STOPPED":(-3000,7000)}
    for row in report["rows"]:
        profit,released=expected[row["saved_outcome"]]
        assert row["B_illustrative_gross_pnl_inr"]==profit
        assert row["B_illustrative_margin_plus_pnl_inr"]==released
        assert row["A_illustrative_gross_pnl_inr"]==10*profit
        assert row["B_illustrative_risk_at_sl_inr"]==3000
    assert sum(r["B_illustrative_gross_pnl_inr"] for r in report["rows"])==26250
    assert report["return_illustration"]["required_leverage_min_x"]==pytest.approx(21.893971379368384)
    assert report["return_illustration"]["required_leverage_max_x"]==pytest.approx(101.74866150955346)


def test_margin_risk_fraction_must_match_existing_capital_limit():
    report=table.export()
    p=ROOT/"results/research/h4_confirmation_close_20261019/source_profile.json"
    capital=copy.deepcopy(json.loads(p.read_text(encoding="utf-8"))["capital_management"])
    capital["max_sl_fraction_of_trade"]=.2
    with pytest.raises(ValueError,match="risk limits disagree"):
        table.add_return_illustration(copy.deepcopy(report["rows"]),report["account_plan"],capital)
