"""Min-net-target rule (user account rules, 2026-10-17).

A COMPLETED trade's profit -- tp1_fraction of the lots at TP1 plus the runner at TP2 (user
2026-10-29; was TP2 on the full position) -- after the measured round-trip cost and tax, must reach
min_net_target_fraction_of_trade x per_trade_investment_pct x account capital
(3,000 INR on a 1 lakh account). One function (core.position_sizing.evaluate_net_target)
is called by the backtest journal and by UltronRiskGate; these tests pin the arithmetic,
the fail-closed paths, both wirings, and the config invariant that the rule is only ON
where the config can price a trade.
"""
from __future__ import annotations

import glob
import json
import math
import os
from datetime import datetime, timedelta, timezone

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, Trade
from config_layer.strict_config import ConfigKeyMissingError
from core.position_sizing import (
    REASON_NET_TARGET_BELOW_MIN,
    REASON_NET_TARGET_UNPRICED,
    REASON_SIZE_BELOW_MIN_LOT,
    NetTargetPolicy,
    completed_trade_target,
    evaluate_net_target,
    net_profit_at_target_inr,
    size_trade_lots,
    target_exit_round_trip_cost_per_unit,
    tp1_fraction_from_execution_planner,
)
from core.ultron_risk_gate import UltronRiskGate
from execution.primitives.costs import UnmeasuredCostError, xau_measured_cost_model

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ACTIVE = os.path.join(ROOT, "configs", "production", "v2_htfcrt_2026_08.json")
RATE = 84.0


def _active() -> dict:
    with open(ACTIVE, encoding="utf-8") as fh:
        return json.load(fh)


# The arithmetic below is account B's (1 lakh). Pinned explicitly: the active account may be
# another one (2026-11-02: account C, with its own per-account limits).
CM = {**_active()["capital_management"], "active_account": "B"}
SPECS = {"XAUUSD": _active()["instrument_specs"]["XAUUSD"]}
POLICY = NetTargetPolicy.from_capital_management(CM, consumer="test")
F = tp1_fraction_from_execution_planner(_active()["execution_planner"], consumer="test")
#: The rule's arithmetic is pinned with the legacy half-at-TP1 split, independent of the
#: active switch (which is asserted separately).
HALF = 0.5


# ── policy ────────────────────────────────────────────────────────────────────

def test_active_config_declares_the_user_rule():
    assert POLICY == NetTargetPolicy(0.1, 0.3, 0.312)
    assert POLICY.min_net_target_inr(100_000) == pytest.approx(3_000)
    assert POLICY.min_net_target_inr(1_000_000) == pytest.approx(30_000)


def test_policy_is_strict_and_can_be_declared_off():
    for k in ("net_target_check_enabled", "per_trade_investment_pct",
              "min_net_target_fraction_of_trade", "tax_rate_on_profit"):
        cm = {key: v for key, v in CM.items() if key != k}
        with pytest.raises(ConfigKeyMissingError):
            NetTargetPolicy.from_capital_management(cm, consumer="test")
    assert NetTargetPolicy.from_capital_management(
        {**CM, "net_target_check_enabled": False}, consumer="test") is None
    with pytest.raises(ValueError):
        NetTargetPolicy(0.1, 0.3, 1.2)


# ── cost: one authority ──────────────────────────────────────────────────────

def test_round_trip_cost_is_the_research_cost_authority():
    cost = target_exit_round_trip_cost_per_unit(SPECS, "XAUUSD", consumer="test")
    assert cost == pytest.approx(xau_measured_cost_model().cost_price(exit_kind="TP_HIT"))
    assert cost == pytest.approx(0.26)   # 0.045 + 0.04 + 0.09 entry, 0.045 + 0.04 exit


def test_cost_block_must_be_declared_complete_and_measured():
    with pytest.raises(ConfigKeyMissingError):
        target_exit_round_trip_cost_per_unit({"XAUUSD": {"contract_size": 100.0}}, "XAUUSD",
                                             consumer="test")
    blk = dict(SPECS["XAUUSD"]["round_trip_cost"])
    del blk["commission"]
    with pytest.raises(KeyError):
        target_exit_round_trip_cost_per_unit({"XAUUSD": {**SPECS["XAUUSD"], "round_trip_cost": blk}},
                                             "XAUUSD", consumer="test")
    blk = {**SPECS["XAUUSD"]["round_trip_cost"], "status": "UNKNOWN"}
    with pytest.raises(UnmeasuredCostError):
        target_exit_round_trip_cost_per_unit({"XAUUSD": {**SPECS["XAUUSD"], "round_trip_cost": blk}},
                                             "XAUUSD", consumer="test")


# ── arithmetic ───────────────────────────────────────────────────────────────

def test_net_profit_charges_cost_then_tax_and_never_taxes_a_loss():
    net = net_profit_at_target_inr(target_move_per_unit=20.0, round_trip_cost_per_unit=0.26,
                                   contract_size=100.0, lots=0.03, usd_inr_rate=RATE, tax_rate=0.312)
    assert net == pytest.approx((20.0 - 0.26) * 100 * 0.03 * RATE * 0.688)
    loss = net_profit_at_target_inr(target_move_per_unit=0.1, round_trip_cost_per_unit=0.26,
                                    contract_size=100.0, lots=1.0, usd_inr_rate=RATE, tax_rate=0.312)
    assert loss == pytest.approx((0.1 - 0.26) * 100 * RATE)   # negative, untaxed


@pytest.mark.parametrize("tp1_move,tp2_move,passes",
                         [(15.0, 25.0, True), (10.0, 20.0, False), (20.0, 20.0, True)])
def test_one_lakh_account_ten_dollar_stop(tp1_move, tp2_move, passes):
    # 3,000 INR risk at a $10 stop buys 0.0357 lots -> floored to 0.03 (2,520 INR at risk).
    lots, _ = size_trade_lots(3_000, RATE, 10.0, 100.0, 0.01, 0.01, 10.0)
    assert lots == pytest.approx(0.03)
    ok, reason, detail = evaluate_net_target(
        POLICY, instrument_specs=SPECS, instrument="XAUUSD", entry=2000.0,
        tp1=2000.0 + tp1_move, tp2=2000.0 + tp2_move, tp1_fraction=HALF, lots=lots, capital_inr=100_000, usd_inr_rate=RATE,
        consumer="test")
    assert ok is passes
    assert reason == (None if passes else REASON_NET_TARGET_BELOW_MIN)
    assert detail["min_net_target_inr"] == pytest.approx(3_000)


def test_short_trade_is_judged_on_the_distance_to_its_target():
    ok, _, d = evaluate_net_target(POLICY, instrument_specs=SPECS, instrument="XAUUSD",
                                   entry=2000.0, tp1=1990.0, tp2=1970.0, tp1_fraction=HALF, lots=0.03, capital_inr=100_000,
                                   usd_inr_rate=RATE, consumer="test")
    assert ok and d["net_inr"] > 3_000


def test_undeclared_instrument_is_rejected_not_passed():
    ok, reason, _ = evaluate_net_target(POLICY, instrument_specs=SPECS, instrument="BTCUSD",
                                        entry=1.0, tp1=2.0, tp2=3.0, tp1_fraction=HALF, lots=1.0, capital_inr=100_000,
                                        usd_inr_rate=RATE, consumer="test")
    assert not ok and reason.startswith(REASON_NET_TARGET_UNPRICED)


# ── live wiring: UltronRiskGate Check 8 ──────────────────────────────────────

_GATE_CFG = {
    "disabled": False, "max_portfolio_risk_pct": 5.0,
    "max_trades_per_day": 10, "max_daily_loss_pct": 9.0, "min_rr_ratio": 1.5,
    "spread_pips": 0.0, "slippage_pips": 0.0, "pip_size": 0.0001, "min_sl_pips": 0.0,
}


def _gate(policy=POLICY) -> UltronRiskGate:
    # Account rules (2026-10-21): account B = 100,000 INR, 10 % invested, stop = 30 % of the trade
    # -> SL_max = 3,000 INR = the 3 % risk these cases were written against.
    from core.position_sizing import AccountRules
    return UltronRiskGate(_GATE_CFG, instrument_specs=SPECS, usd_inr_rate=RATE,
                          net_target_policy=policy, tp1_fraction=HALF,
                          account_rules=AccountRules("B", 100_000.0, 0.1, 0.3))


@pytest.fixture(autouse=True)
def _reset_kill_switch():
    g = _gate()
    g.reset_kill_switch()
    yield
    g.reset_kill_switch()


def _trade(**kw) -> dict:
    base = {
        "execution_id": "EX_nt", "symbol": "XAUUSD", "direction": 1, "entry_price": 2000.0, "stop_loss": 1990.0,
        "take_profit_1": 2015.0, "take_profit_2": 2025.0, "rr_ratio": 2.0,
        "position_size_hint": None,
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
    }
    return {**base, **kw}


_PORT = {"account_balance": 100_000.0, "total_open_risk_pct": 0.0, "trades_today": 0,
         "daily_loss_pct": 0.0, "open_positions": 0}


def test_gate_approves_a_completed_trade_that_clears_the_net_target():
    r = _gate().evaluate(_trade(), dict(_PORT))
    assert r["decision"] == "approve", r
    assert r["final_position_size"] == pytest.approx(0.03)


def test_gate_rejects_a_completed_trade_below_the_net_target():
    r = _gate().evaluate(_trade(take_profit_1=2010.0, take_profit_2=2020.0), dict(_PORT))
    assert r["decision"] == "reject" and r["risk_reason"] == REASON_NET_TARGET_BELOW_MIN


def test_gate_fails_closed_without_take_profit_1():
    t = _trade()
    del t["take_profit_1"]
    r = _gate().evaluate(t, dict(_PORT))
    assert r["decision"] == "reject" and "take_profit_1" in r["risk_reason"]


def test_gate_without_a_policy_is_unchanged():
    r = _gate(policy=None).evaluate(_trade(take_profit_1=2010.0, take_profit_2=2020.0), dict(_PORT))
    assert r["decision"] == "approve", r


# ── backtest wiring: TradeJournal.on_trade_opened ────────────────────────────

def _journal(policy=POLICY, specs=SPECS, rate=RATE):
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
    cap = CapitalCurve(100_000.0, 0.03, True, instrument="XAUUSD",
                       instrument_specs=specs, usd_inr_rate=rate)
    return TradeJournal("XAUUSD", 0.01, SlippageModel(0.0, 42), cap, sl_atr_buffer=0.2,
                        net_target_policy=policy, instrument_specs=specs, usd_inr_rate=rate,
                        tp1_fraction=HALF)


def _open(j, tp1: float, sl: float = 1990.0):
    t = Trade(id="T1", direction=Direction.LONG, entry_price=2000.0, sl_price=sl,
              tp1_price=tp1, tp2_price=tp1 + 10.0)   # completed move = tp1 - 2000 + 5
    c = Candle(timestamp=datetime(2026, 3, 2, 10, 0), open=2000.0, high=2001.0, low=1999.0,
               close=2000.0)
    from features.feature_schema import CANONICAL_FEATURES
    j.on_trade_opened(t, c, 1, 0.5, ["RETEST"], "H1", "LONDON", atr=5.0, spread_half=0.0,
                      feature_vector=[0.0] * len(CANONICAL_FEATURES))


def test_journal_opens_a_trade_that_clears_the_target():
    j = _journal()
    _open(j, tp1=2015.0)
    assert j.open_trade is not None and j.rejections == []


def test_journal_rejects_a_trade_below_the_target():
    j = _journal()
    _open(j, tp1=2010.0)
    assert j.open_trade is None
    assert [r.reason for r in j.rejections] == [REASON_NET_TARGET_BELOW_MIN]


def test_journal_judges_the_completed_trade_not_tp1_alone():
    """User 2026-10-29: a TP1 that misses the target is rescued by the runner at TP2."""
    j = _journal()
    t = Trade(id="T2", direction=Direction.LONG, entry_price=2000.0, sl_price=1990.0,
              tp1_price=2010.0, tp2_price=2030.0)   # completed move 20 -> clears 3,000 INR
    c = Candle(timestamp=datetime(2026, 3, 2, 10, 0), open=2000.0, high=2001.0, low=1999.0,
               close=2000.0)
    from features.feature_schema import CANONICAL_FEATURES
    j.on_trade_opened(t, c, 1, 0.5, ["RETEST"], "H1", "LONDON", atr=5.0, spread_half=0.0,
                      feature_vector=[0.0] * len(CANONICAL_FEATURES))
    assert j.open_trade is not None and j.rejections == []


def test_journal_rejects_without_the_tp1_split():
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
    cap = CapitalCurve(100_000.0, 0.03, True, instrument="XAUUSD",
                       instrument_specs=SPECS, usd_inr_rate=RATE)
    j = TradeJournal("XAUUSD", 0.01, SlippageModel(0.0, 42), cap, sl_atr_buffer=0.2,
                     net_target_policy=POLICY, instrument_specs=SPECS, usd_inr_rate=RATE)
    _open(j, tp1=2015.0)
    assert j.open_trade is None
    assert j.rejections[0].reason == f"{REASON_NET_TARGET_UNPRICED}:tp1_fraction_missing"


def test_completed_target_and_tp1_split():
    assert F == 0.0   # active config: TP1 partial OFF since 2026-10-29 -> whole trade at TP2
    assert completed_trade_target(2010.0, 2020.0, 0.5) == pytest.approx(2015.0)
    assert completed_trade_target(2010.0, 2020.0, 0.0) == pytest.approx(2020.0)
    assert tp1_fraction_from_execution_planner(
        {"partial_tp_breakeven_enabled": False, "partial_tp_fraction": 0.5}, consumer="t") == 0.0
    with pytest.raises(ConfigKeyMissingError):
        tp1_fraction_from_execution_planner({"partial_tp_fraction": 0.5}, consumer="t")


def test_gate_rejects_without_the_tp1_split():
    from core.position_sizing import AccountRules
    g = UltronRiskGate(_GATE_CFG, instrument_specs=SPECS, usd_inr_rate=RATE,
                       net_target_policy=POLICY,
                       account_rules=AccountRules("B", 100_000.0, 0.1, 0.3))
    r = g.evaluate(_trade(), dict(_PORT))
    assert r["decision"] == "reject" and "partial_tp_fraction" in r["risk_reason"]


def test_journal_names_a_sub_minimum_lot_for_what_it_is():
    j = _journal()
    _open(j, tp1=2200.0, sl=1900.0)   # 3,000 INR cannot buy 0.01 lot at a $100 stop
    assert j.open_trade is None
    assert [r.reason for r in j.rejections] == [REASON_SIZE_BELOW_MIN_LOT]


def test_journal_rejects_when_it_cannot_price_in_inr():
    j = _journal(specs=None)   # legacy ounce basis
    _open(j, tp1=2015.0)
    assert j.open_trade is None
    assert j.rejections[0].reason.startswith(REASON_NET_TARGET_UNPRICED)


def test_journal_without_a_policy_is_unchanged():
    j = _journal(policy=None)
    _open(j, tp1=2010.0)
    assert j.open_trade is not None


# ── config invariant ─────────────────────────────────────────────────────────

def test_rule_is_on_only_where_the_config_can_price_a_trade():
    """Enabled => the config declares a priced XAUUSD contract. A config that cannot price a
    trade must declare the rule off (and say why) instead of rejecting every trade."""
    seen_on = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "configs", "production", "*.json"))):
        name = os.path.basename(path)
        if "_archived_" in name or name == "regime_map.json":
            continue
        with open(path, encoding="utf-8") as fh:
            cfg = json.load(fh)
        cm = cfg.get("capital_management")
        if cm is None:
            continue
        if NetTargetPolicy.from_capital_management(cm, consumer=name) is None:
            assert "_comment_net_target_off_2026_10_17" in cm, name
            continue
        seen_on += 1
        assert "round_trip_cost" in cfg["instrument_specs"]["XAUUSD"], name
        assert math.isclose(cm["tax_rate_on_profit"], 0.312), name
    assert seen_on >= 1
