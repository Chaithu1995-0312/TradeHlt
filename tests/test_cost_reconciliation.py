"""Cost-to-account reconciliation (2026-10-29, docs/architecture/execution_state_equation.md §13).

On backtest.cost_basis = measured_component the ledger books fills from the SAME measured
cost block the min-net-target admission prices with, deducts commission and the declared tax,
charges exit cost by order type, and flags overnight carry it cannot price. Pins: a same-session
TP2 trade books exactly its admission estimate.
"""
from __future__ import annotations

import json
import os
from datetime import datetime

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, Trade
from core.position_sizing import NetTargetPolicy
from execution.primitives.costs import ComponentCostModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACTIVE = os.path.join(ROOT, "configs", "production", "v2_htfcrt_2026_08.json")
RATE = 84.0
with open(ACTIVE, encoding="utf-8") as _fh:
    _CFG = json.load(_fh)
SPECS = {"XAUUSD": _CFG["instrument_specs"]["XAUUSD"]}
POLICY = NetTargetPolicy.from_capital_management(_CFG["capital_management"], consumer="test")
MODEL = ComponentCostModel.from_spec_block(dict(SPECS["XAUUSD"]["round_trip_cost"]),
                                           instrument="XAUUSD")
TAX = float(_CFG["capital_management"]["tax_rate_on_profit"])
TAX_BASIS = _CFG["capital_management"]["tax_basis"]


def _no_swap_model():
    """The active XAUUSD block with its swap declaration removed (a block that declares no swap)."""
    block = {k: v for k, v in SPECS["XAUUSD"]["round_trip_cost"].items() if k not in ComponentCostModel.SWAP_BLOCK_KEYS}
    return ComponentCostModel.from_spec_block(block, instrument="XAUUSD")


def _journal(measured: bool = True, model=None, policy=None):
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
    cap = CapitalCurve(100_000.0, 0.03, True, instrument="XAUUSD",
                       instrument_specs=SPECS, usd_inr_rate=RATE)
    return TradeJournal("XAUUSD", 0.01, SlippageModel(0.0, 42), cap, sl_atr_buffer=0.2,
                        net_target_policy=policy or POLICY, instrument_specs=SPECS, usd_inr_rate=RATE,
                        tp1_fraction=0.0,
                        cost_model=(model or MODEL) if measured else None,
                        tax_rate=TAX if measured else None,
                        tax_basis=TAX_BASIS if measured else None)


def _bar(ts: datetime, price: float = 2000.0) -> Candle:
    return Candle(timestamp=ts, open=price, high=price + 1, low=price - 1, close=price)


def _trade(direction=Direction.LONG) -> Trade:
    if direction == Direction.LONG:
        return Trade(id="T", direction=direction, entry_price=2000.0, sl_price=1990.0,
                     tp1_price=2010.0, tp2_price=2020.0)
    return Trade(id="T", direction=direction, entry_price=2000.0, sl_price=2010.0,
                 tp1_price=1990.0, tp2_price=1980.0)


def _open(j, t, ts=datetime(2026, 3, 2, 10, 0)):
    from features.feature_schema import CANONICAL_FEATURES
    j.on_trade_opened(t, _bar(ts), 1, 0.5, ["RETEST"], "H1", "LONDON", atr=5.0, spread_half=0.0,
                      feature_vector=[0.0] * len(CANONICAL_FEATURES))
    assert j.open_trade is not None, j.rejections


def _close(j, t, price, reason, ts=datetime(2026, 3, 2, 14, 0)):
    return j.on_trade_closed(t, price, reason, _bar(ts, price), 17, atr=5.0, spread_half=0.0)


@pytest.mark.parametrize("direction,tp2", [(Direction.LONG, 2020.0), (Direction.SHORT, 1980.0)])
def test_tp2_trade_books_exactly_its_admission_estimate(direction, tp2):
    j = _journal()
    t = _trade(direction)
    _open(j, t)
    rec = _close(j, t, tp2, "TP2")
    assert rec.exit_order == "limit"
    assert rec.admission_net_inr == pytest.approx(rec.pnl_inr_net, abs=1e-6)
    # (20 - 0.26) USD/oz x 3 oz x 84 x (1 - 0.312)
    assert rec.position_size == pytest.approx(0.03)
    assert rec.pnl_inr_net == pytest.approx((20.0 - 0.26) * 3 * RATE * (1 - TAX), abs=1e-6)
    assert rec.tax_inr == pytest.approx(rec.pnl_inr_pre_tax * TAX)
    assert rec.capital_after == pytest.approx(100_000.0 + rec.pnl_inr_net)
    assert rec.commission_pips == pytest.approx(2 * MODEL.commission / 0.01)


def test_stop_exit_charges_stop_slippage_and_no_tax():
    j = _journal()
    t = _trade()
    _open(j, t)
    rec = _close(j, t, 1990.0, "STOPPED")
    assert rec.exit_order == "stop"
    per_unit = -(10.0 + MODEL.entry_leg_price() + MODEL.exit_leg_price("stop"))
    assert rec.pnl_inr_pre_tax == pytest.approx(per_unit * 3 * RATE)
    assert rec.tax_inr == 0.0 and rec.pnl_inr_net == rec.pnl_inr_pre_tax


def test_close_priced_exit_charges_market_slippage():
    j = _journal()
    t = _trade()
    _open(j, t)
    rec = _close(j, t, 2005.0, "TIMEOUT")
    assert rec.exit_order == "market"
    assert rec.exit_price_fill == pytest.approx(2005.0 - MODEL.exit_leg_price("market"))


def test_overnight_hold_is_flagged_not_priced():
    # A cost block that declares no swap (EPIC-87: the active XAUUSD block now does; see test_overnight_swap.py).
    j = _journal(model=_no_swap_model())
    t = _trade()
    _open(j, t)
    rec = _close(j, t, 2020.0, "TP2", ts=datetime(2026, 3, 3, 10, 0))
    assert rec.nights_held == 1 and rec.carry_status == "UNMEASURED"
    assert rec.reconciliation_status == "NOT_APPLICABLE"   # estimate assumed 0 nights


def test_rollovers_follow_the_market_day_and_skip_the_weekend():
    from features.market_calendar import get_calendar
    j = _journal()
    j.calendar = get_calendar("fx_metals")             # day starts 17:00 New York
    # Mon 2026-03-02 15:00 UTC (10:00 NY) -> 23:00 UTC same day (18:00 NY): one rollover.
    assert j._rollovers_crossed(datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 2, 23, 0)) == 1
    # Fri 2026-03-06 10:00 NY -> Mon 2026-03-09 10:00 NY: only Friday's 17:00 close rolls over.
    assert j._rollovers_crossed(datetime(2026, 3, 6, 15, 0), datetime(2026, 3, 9, 14, 0)) == 1
    # Mon 10:00 NY -> Wed 10:00 NY: Mon and Tue closes.
    assert j._rollovers_crossed(datetime(2026, 3, 9, 14, 0), datetime(2026, 3, 11, 14, 0)) == 2
    assert j._rollovers_crossed(datetime(2026, 3, 2, 15, 0), datetime(2026, 3, 2, 20, 0)) == 0


def test_tp2_exit_is_automatically_reconciled():
    j = _journal()
    t = _trade()
    _open(j, t)
    rec = _close(j, t, 2020.0, "TP2")
    assert rec.reconciliation_status == "MATCH"
    assert abs(rec.reconciliation_diff_inr) <= 0.01


def test_a_mismatch_is_flagged():
    j = _journal()
    t = _trade()
    _open(j, t)
    j.open_trade.admission_net_inr += 50.0               # estimate disagrees with booking
    rec = _close(j, t, 2020.0, "TP2")
    assert rec.reconciliation_status == "MISMATCH"
    assert rec.reconciliation_diff_inr == pytest.approx(-50.0)


def test_admission_priced_before_tax_reconciles_at_its_own_rate():
    # C8a.5 (firm_balance versions): the account admission is judged before tax while the
    # ledger still books tax at capital_management's rate. The check compares costs at the
    # admission's rate, so a same-session TP2 trade still MATCHes (it used to MISMATCH by its tax).
    import dataclasses
    j = _journal(policy=dataclasses.replace(POLICY, tax_rate_on_profit=0.0))
    t = _trade()
    _open(j, t)
    assert j.open_trade.admission_tax_rate == 0.0
    rec = _close(j, t, 2020.0, "TP2")
    assert rec.tax_inr == pytest.approx(rec.pnl_inr_pre_tax * TAX) and TAX > 0
    assert rec.reconciliation_status == "MATCH"
    assert abs(rec.reconciliation_diff_inr) <= 0.01


def test_rr_labels_pre_tax_and_after_tax():
    j = _journal()
    t = _trade()
    _open(j, t)
    rec = _close(j, t, 2020.0, "TP2")
    assert rec.pnl_rr_after_tax == pytest.approx(rec.pnl_rr_net * (1 - TAX))
    j2 = _journal()
    _open(j2, t)
    loss = _close(j2, t, 1990.0, "STOPPED")
    assert loss.pnl_rr_after_tax == loss.pnl_rr_net
    assert loss.reconciliation_status == "NOT_APPLICABLE"


def test_unknown_exit_reason_fails_closed():
    from runtime.backtest_v2 import exit_order_for_reason
    with pytest.raises(ValueError):
        exit_order_for_reason("SOMETHING_NEW")


def test_measured_basis_needs_tax_and_inr_curve():
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
    cap = CapitalCurve(100_000.0, 0.03, True, instrument="XAUUSD",
                       instrument_specs=SPECS, usd_inr_rate=RATE)
    with pytest.raises(ValueError):
        TradeJournal("XAUUSD", 0.01, SlippageModel(0.0, 42), cap, sl_atr_buffer=0.2,
                     cost_model=MODEL, tax_rate=None)


def test_simulated_basis_has_no_commission_or_tax():
    j = _journal(measured=False)
    t = _trade()
    _open(j, t)
    rec = _close(j, t, 2020.0, "TP2")
    assert rec.cost_basis == "simulated"
    assert rec.tax_inr == 0.0 and rec.commission_pips == 0.0


def test_leg_prices_sum_to_the_admission_cost():
    assert MODEL.entry_leg_price() + MODEL.exit_leg_price("limit") == pytest.approx(
        MODEL.cost_price(exit_kind="TP_HIT"))
    assert MODEL.entry_leg_price() + MODEL.exit_leg_price("stop") == pytest.approx(
        MODEL.cost_price(exit_kind="SL_HIT"))


def test_active_config_books_on_the_measured_basis():
    assert _CFG["backtest"]["cost_basis"] == "measured_component"
    assert _CFG["capital_management"]["net_target_check_enabled"] is True


def test_every_ledger_exit_reason_has_an_order_type():
    import inspect
    import re
    from runtime import backtest_v2
    src = inspect.getsource(backtest_v2._resolve_exit)
    reasons = set(re.findall(r'return [^,]+, "([A-Z0-9_]+)"', src)) | {"TP1"}
    reasons |= {"RESET_CLOSE", "TP1_BE_RESET", "GAP_RESET_CLOSE", "BACKTEST_END"}
    for r in reasons:
        backtest_v2.exit_order_for_reason(r)



# ── Fixed Rs 3,000 stop budget (user 2026-10-29) ──────────────────────────────

def test_full_stop_never_loses_more_than_the_fixed_budget():
    """Stop 4.85 below entry: sizing on the fill distance alone would buy 0.07 lot and a full
    stop would lose Rs 3,057.60; adding the stop exit cost buys 0.06 and loses Rs 2,620.80."""
    j = _journal()
    t = Trade(id="T", direction=Direction.LONG, entry_price=2000.0, sl_price=1995.15,
              tp1_price=2010.0, tp2_price=2030.0)
    _open(j, t)
    fill = j.open_trade.entry_price_fill
    assert j.cap.position_size(fill, 1995.15, 0.01) == pytest.approx(0.07)   # cost-blind sizing
    assert j.open_trade.position_size == pytest.approx(0.06)
    rec = _close(j, t, 1995.15, "STOPPED")
    assert rec.pnl_inr_net == pytest.approx(-(4.85 + 0.35) * 6 * RATE)
    assert rec.pnl_inr_net >= -3000.0


def test_ultron_sizes_with_the_stop_round_trip_cost():
    from tests.core.test_net_target_rule import _PORT, _gate, _trade as _ultron_trade
    r = _gate().evaluate(_ultron_trade(stop_loss=1995.15, take_profit_2=2030.0), dict(_PORT))
    assert r["decision"] == "approve", r
    assert r["final_position_size"] == pytest.approx(0.06)   # 0.07 without the stop cost


def test_stop_round_trip_cost_is_entry_plus_stop_exit():
    from core.position_sizing import stop_round_trip_cost_per_unit
    assert stop_round_trip_cost_per_unit(SPECS, "XAUUSD", consumer="t") == pytest.approx(
        MODEL.entry_leg_price() + MODEL.exit_leg_price("stop"))
    assert stop_round_trip_cost_per_unit({}, "XAUUSD", consumer="t") is None


def test_compounding_is_refused_and_off_in_every_config():
    import glob
    from core.position_sizing import require_fixed_account_budget
    with pytest.raises(ValueError, match="fixed rupees"):
        require_fixed_account_budget(True, consumer="t")
    for path in glob.glob(os.path.join(ROOT, "configs", "production", "*.json")):
        if "_archived_" in path:
            continue
        with open(path, encoding="utf-8") as fh:
            cfg = json.load(fh)
        if "backtest" in cfg:
            assert cfg["backtest"]["use_compounding"] is False, path
