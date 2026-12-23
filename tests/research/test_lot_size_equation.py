"""Lot rounding in the pass equation: FM-249 sizing, the limits it must meet, and agreement with the firm-rule replay."""
import json
import math
from pathlib import Path

import pytest

import research.account_pass_equation as eq
import research.lot_size_equation as lots
from core.firm_rules import FirmRules, PayoutRules, TrialPolicy

ROOT = Path(__file__).resolve().parents[2]
RECORD = json.loads((ROOT / eq.ACCOUNT_RECORD).read_text(encoding="utf-8"))
FIRM = FirmRules.from_account(RECORD, account_id="D", consumer="test")
PAY = PayoutRules.from_account_record(RECORD, FIRM, consumer="test")
POLICY = TrialPolicy.from_account_record(RECORD, eq.POLICY, consumer="test")
TRADES = eq.load_trades(ROOT / "docs/analysis/account_d_pass_equation_20261223/realistic_trades.json")
STOPS = ROOT / "docs/analysis/account_d_lot_size_20261224/stop_distances.json"
RULE = eq.TradeProfile.from_trades(TRADES, FIRM)
SPEC = {"contract_size": 100.0, "lot_step": 0.01, "lot_min": 0.01, "lot_max": 10.0}


def both(p, risk):
    est = [eq.phase(p, f, risk) for f in eq.phases_of(FIRM, PAY)]
    return math.prod(e.chance for e in est), sum(e.months for e in est)


def test_lots_are_rounded_down_and_a_stop_too_wide_gives_no_trade():
    assert lots.real_risk_share(45, 45.0, SPEC) == pytest.approx(1.0)       # exactly one 0.01 lot
    assert lots.real_risk_share(45, 26.0, SPEC) == pytest.approx(26 / 45)   # 1.7 steps -> 1
    assert lots.real_risk_share(45, 45.01, SPEC) == 0.0


def test_stops_that_fit_exactly_change_nothing():
    p = lots.with_lots(RULE, 45, [45.0, 22.5, 15.0], SPEC)
    for name in ("avg_win_r", "avg_loss_r", "spread_r", "trades_per_month", "mean_r"):
        assert getattr(p, name) == pytest.approx(getattr(RULE, name))


def test_scaled_profile_matches_the_scaled_trades():
    stops = [30.0, 20.0, 50.0]                                              # b = 2/3, 8/9 and no trade
    p = lots.with_lots(RULE, 45, stops, SPEC)
    r = [b * t[2] for b in (30 / 45, 40 / 45) for t in TRADES]
    mean = sum(r) / len(r)
    assert p.mean_r == pytest.approx(mean)
    assert p.spread_r == pytest.approx(math.sqrt(sum((x - mean) ** 2 for x in r) / len(r)), rel=2e-3)
    assert p.trades_per_month == pytest.approx(RULE.trades_per_month * 2 / 3)


def test_no_stop_fits():
    with pytest.raises(ValueError, match="smallest lot"):
        lots.with_lots(RULE, 45, [46.0, 80.0], SPEC)


def test_2026_stops_make_passing_slower():
    stops = lots.load_stops(STOPS, 2026)
    assert (len(lots.load_stops(STOPS)), len(stops)) == (len(TRADES), 86)
    assert sum(lots.real_risk_share(45, d, SPEC) == 0 for d in stops) == 14
    for mean, planned, real in ((0.12, (0.71, 13.7), (0.80, 26.3)), (0.0, (0.34, 15.8), (0.35, 32.9))):
        p = RULE.with_mean(mean)
        for q, (chance, months) in ((p, planned), (lots.with_lots(p, 45, stops, SPEC), real)):
            got = both(q, 45)
            assert got[0] == pytest.approx(chance, abs=0.01) and got[1] == pytest.approx(months, abs=0.2)


def test_replay_through_the_firm_rules_agrees():
    stops, p = lots.load_stops(STOPS, 2026), RULE.with_mean(0.12)
    q = lots.with_lots(p, 60, stops, SPEC)
    got = eq.replay(lots.trades_with_lots(TRADES, 60, stops, SPEC, seed=1), q, FIRM, PAY, POLICY, risk_usd=60, runs=300, seed=1)
    assert got["both_phases"] == pytest.approx(both(q, 60)[0], abs=0.09)
