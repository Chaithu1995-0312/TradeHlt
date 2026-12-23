"""The pass equation: limits it must meet, each added firm rule, and agreement with the firm-rule replay."""
import json
import math
from dataclasses import replace
from pathlib import Path

import pytest

import research.account_pass_equation as eq
from core.firm_rules import FirmRules, PayoutRules, TrialPolicy, simulate_pass

ROOT = Path(__file__).resolve().parents[2]
RECORD = json.loads((ROOT / eq.ACCOUNT_RECORD).read_text(encoding="utf-8"))
FIRM = FirmRules.from_account(RECORD, account_id="D", consumer="test")
PAY = PayoutRules.from_account_record(RECORD, FIRM, consumer="test")
POLICY = TrialPolicy.from_account_record(RECORD, eq.POLICY, consumer="test")
TRADES = eq.load_trades(ROOT / "docs/analysis/account_d_pass_equation_20261223/realistic_trades.json")
RULE = eq.TradeProfile.from_trades(TRADES, FIRM)
ONE_A_DAY = replace(RULE, trades_per_day={1: 1.0})


def test_profile_is_read_from_the_trades():
    assert RULE.mean_r == pytest.approx(sum(t[2] for t in TRADES) / len(TRADES))
    assert max(RULE.trades_per_day) == 2 and 6.5 < RULE.trades_per_month < 7.5
    assert RULE.with_mean(0.05).mean_r == pytest.approx(0.05)


def test_zero_average_is_the_limit_of_a_tiny_average():
    zero, tiny = (eq.phase(ONE_A_DAY.with_mean(m), FIRM, 60) for m in (0.0, 1e-5))
    assert zero.chance == pytest.approx(tiny.chance, abs=1e-4)
    assert zero.trades == pytest.approx(tiny.trades, rel=1e-3)


@pytest.mark.parametrize("risk", [45, 60, 90])
def test_a_better_rule_passes_more_often(risk):
    p = [eq.phase(RULE.with_mean(m), FIRM, risk).chance for m in (-0.1, 0.0, 0.024, 0.12, 0.239)]
    assert p == sorted(p) and 0 < p[0] and p[-1] < 1


def test_daily_limit_needs_more_losses_than_the_rule_trades_in_a_day():
    assert [eq.phase(RULE, FIRM, r).losses_to_daily_limit for r in (45, 60, 90)] == [7, 5, 4]
    assert eq.phase(RULE, FIRM, 90).daily_breach_chance == 0
    assert eq.phase(RULE, FIRM, 160).losses_to_daily_limit == 2
    assert eq.phase(RULE, FIRM, 160).daily_breach_chance > 0


def test_landing_on_the_daily_limit_is_not_a_breach():
    p = replace(RULE, avg_loss_r=1.0)
    assert eq.phase(p, FIRM, 100).losses_to_daily_limit == 4       # three losses are exactly $300


def test_daily_breach_chance_matches_simulated_days_without_a_personal_cap():
    # one day, three trades of $160, target out of reach: a breach needs two losses before the day turns
    firm = replace(FIRM, profit_target_usd=1e6, max_loss_usd=5000.0)
    sim = simulate_pass(firm, win_rate=0.4, win_usd=1.0, loss_usd=160.0, trades_per_day=3, trading_days=1,
                        own_daily_cap_usd=1e9, stop_budget_usd=160.0, runs=20000, seed=1)
    assert sim["share"]["DAILY_BREACH"] == pytest.approx(eq._at_least(2, 3, 0.6), abs=0.015)


def test_minimum_days_only_matter_when_few_wins_reach_the_target():
    waits = {r: [eq.phase(RULE, f, r).minimum_day_wait for f in eq.phases_of(FIRM, PAY)] for r in (45, 90)}
    assert waits[45][0] == 0                       # $480 at $45 takes six wins
    assert 0 < waits[45][1] < waits[90][1] < 1
    one = replace(FIRM, profit_target_usd=80.0)
    sure = replace(ONE_A_DAY, win_rate=1.0)
    assert eq._minimum_day_wait(sure, 80 / 45, 13, one.min_trading_days) == 4      # won on day 1, four more days


def test_equation_agrees_with_the_replay():
    p = RULE.with_mean(0.12)
    got = eq.replay(TRADES, p, FIRM, PAY, POLICY, risk_usd=90, runs=400, seed=3)
    for firm, seen in zip(eq.phases_of(FIRM, PAY), got["phases"]):
        want = eq.phase(p, firm, 90)
        assert seen["chance"] == pytest.approx(want.chance, abs=0.09)
        assert seen["months"] == pytest.approx(want.months, rel=0.25)
    assert not any("DAILY" in k for s in got["phases"] for k in s["ends"])


def test_command_line_prints_the_caveat(capsys):
    path = ROOT / "docs/analysis/account_d_pass_equation_20261223/realistic_trades.json"
    assert eq.main([str(path), "--risk", "45", "--mean", "0", "--account", str(ROOT / eq.ACCOUNT_RECORD)]) == 0
    out = capsys.readouterr().out
    assert "not evidence" in out and out.count("both phases") == 2


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        eq.phase(RULE, FIRM, 0)
    with pytest.raises(ValueError):
        replace(RULE, trades_per_day={1: 0.5})
    assert math.isfinite(eq.phase(RULE.with_mean(0.0), FIRM, 45).trades)
