"""Causal SEM-042 scenarios; synthetic setup/score fixtures are not market profitability."""
from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
import pytest

from config_layer.reviewed_lifecycle import ReviewedExecution, MODE
from config_layer.crt_engine_v2 import CRTState, Direction, RiskScore
from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
from tests.test_entry_chain import _engine, _c, _step, _APPROVE, _RETEST_BAR, _BENIGN
from tests.helpers.crt_config import bar_features_for_test

PROFILE = json.loads((Path(__file__).parents[2] /
                      "configs/research/reviewed_lifecycle_20261013.json").read_text())
SPEC = {"XAUUSD": dict(contract_size=100., lot_step=.01, lot_min=.01, lot_max=10.)}


def policy_engine(**cfg):
    engine = _engine(approve=_APPROVE)
    # build_trade now refuses a missing structural score (RISK_SCORE_OR_POLICY_UNAVAILABLE); the stubbed
    # approval stands in for the soft-confirmation that would have set it.
    _stub_approve = engine.risk.approve_with_soft_conf

    def _approve_with_score(state, candle):
        state.risk_score = RiskScore(0.8, 0.8, 0.8, 0.8, 1.0)
        return _stub_approve(state, candle)
    engine.risk.approve_with_soft_conf = _approve_with_score
    engine.config = replace(engine.config, **cfg) if cfg else engine.config
    engine.entry_semantics = MODE
    engine.executor.sl_anchor = "sweep_extreme"
    engine.executor.target_policy = "structural_tp2"
    engine.reviewed_execution = ReviewedExecution(PROFILE)
    engine._parent_crt_enabled = False
    engine._objective_gate_enabled = False
    engine.state.atr_abs = 2.
    engine.state._expansion_entry_ts = _c(-2, *_BENIGN).timestamp
    engine.reviewed_execution.capture(engine, engine.state.displacement_candle)
    return engine


def capital(amount=100000., risk=.03):
    return CapitalCurve(amount, risk, False, instrument="XAUUSD",
                        instrument_specs=SPEC, usd_inr_rate=84.)


def submit(engine):
    assert _step(engine, _c(0, *_RETEST_BAR))["action"] == "RETEST_CONFIRMED"
    result = _step(engine, _c(1, *_BENIGN))
    assert result["action"] == "ORDER_READY", result
    assert engine.state.current_state == CRTState.RETEST
    assert engine.state.active_trade is None
    # Caller approval stands for downstream gate pass in these unit scenarios only.
    engine.reviewed_execution.pending["journal_kwargs"] = {}
    return result


def fill(engine, bar=None, cap=None):
    return engine.reviewed_execution.fill(engine, bar or _c(2, 94., 94.5, 93.5, 94.),
                                         None, None, cap or capital())


def test_frozen_stop_and_target_survive_atr_and_clock_changes():
    engine = policy_engine()
    saved = engine.reviewed_execution.setup
    assert saved.stop == pytest.approx(88.1)
    engine.state.atr_abs = 100.
    _step(engine, _c(0, *_RETEST_BAR), htf="NEW-CLOCK")
    assert engine.reviewed_execution.setup == saved
    assert engine.state.current_state == CRTState.RETEST


def test_close_at_stop_latches_death_and_cannot_resurrect():
    engine = policy_engine()
    r = _step(engine, _c(0, 90., 91., 87., 88.1))
    assert r["reason"] == "closed_structural_breach"
    assert engine.state.current_state == CRTState.RANGE
    assert engine.reviewed_execution.setup is None
    assert engine.state.pending_displacement_candle is None
    _step(engine, _c(1, *_RETEST_BAR))
    assert engine.state.active_trade is None
    assert any(r["status"] == "INVALIDATED" for r in engine.reviewed_execution.audit)


def test_wick_only_is_diagnostic_not_close_invalidation():
    engine = policy_engine()
    _step(engine, _c(0, 92., 93., 87., 92.5))
    assert engine.reviewed_execution.setup is not None
    assert any(r["status"] == "WICK_BREACH" for r in engine.reviewed_execution.audit)


def test_expiry_precedes_retest_and_approval():
    engine = policy_engine(max_expansion_age_candles=1)
    r = _step(engine, _c(0, *_RETEST_BAR))
    assert r["reason"] == "declared_expansion_expiry"
    assert engine.state.current_state == CRTState.RANGE


def test_disabled_expiry_does_not_expire():
    engine = policy_engine(max_expansion_age_candles=0, max_expansion_age_hours=0)
    assert not engine.reviewed_execution.expiry(engine, _c(1000, *_BENIGN).timestamp, 10000)


def test_fill_uses_next_open_not_old_retest_or_approval_close():
    engine = policy_engine()
    submit(engine)
    filled, reason = fill(engine)
    assert reason is None
    trade, _ = filled
    assert trade.entry_price == pytest.approx(94.18)  # Ask94.09 + adverse0.09
    assert trade.entry_price != pytest.approx(92.5)
    assert trade.execution["decision_available_at"] == _c(2, *_BENIGN).timestamp.isoformat()
    assert trade.execution["signal_to_quote_move"] == pytest.approx(1.7)
    assert trade.sl_price == pytest.approx(88.1)
    assert trade.tp1_price == trade.tp2_price == 110.
    assert trade.execution["planned_net_rr"] >= 1.5


def test_fill_prefix_invariant_to_future_bar_high_low_close():
    outcomes = []
    for values in [(94., 95., 93., 94.), (94., 120., 70., 72.)]:
        engine = policy_engine()
        submit(engine)
        (trade, _), reason = fill(engine, _c(2, *values))
        assert reason is None
        outcomes.append((trade.entry_price, trade.sl_price, trade.execution["lots"],
                         trade.execution["planned_net_rr"]))
    assert outcomes[0] == outcomes[1]


@pytest.mark.parametrize("opened,reason", [(108., "net_rr_below_min"), (87., "quote_beyond_stop")])
def test_quote_drift_cancels_without_manufacturing_target(opened, reason):
    engine = policy_engine()
    submit(engine)
    result, why = fill(engine, _c(2, opened, opened+1, opened-1, opened))
    assert result is None and why == reason
    assert engine.state.active_trade is None


def test_minimum_lot_is_rejected_not_rounded_up():
    engine = policy_engine()
    submit(engine)
    result, why = fill(engine, cap=capital(amount=100., risk=.01))
    assert result is None and why == "size_below_min_lot"


def test_first_fill_bar_sl_wins_tie_without_widening():
    engine = policy_engine()
    submit(engine)
    (trade, _), _ = fill(engine)
    r = _step(engine, _c(2, 94., 112., 87., 100.))
    assert r["action"] == "TRADE_STOPPED"
    assert trade.sl_price == pytest.approx(88.1)
    assert trade.execution["exit"]["fill"] == pytest.approx(88.01)
    assert trade.execution["exit"]["kind"] == "SL_HIT"


def test_gap_stop_is_adverse_and_slippage_charged_once():
    engine = policy_engine()
    submit(engine)
    (trade, _), _ = fill(engine)
    _step(engine, _c(2, 94., 95., 93., 94.))
    _step(engine, _c(3, 85., 86., 84., 85.))
    assert trade.execution["exit"]["reference"] == 85.
    assert trade.execution["exit"]["fill"] == pytest.approx(84.91)


def test_short_stops_trigger_on_ask():
    engine = policy_engine()
    engine.state.direction = Direction.SHORT
    setup = engine.reviewed_execution.setup
    engine.reviewed_execution.setup = replace(setup, direction=Direction.SHORT, stop=100., target=70.)
    # Exercise management with a filled SHORT even though seeded fixture is LONG geometry.
    from config_layer.crt_engine_v2 import Trade
    trade = Trade("SHORT", Direction.SHORT, 90., 100., 70., 70., status="OPEN", execution={})
    engine.state.active_trade = trade
    assert engine.reviewed_execution.manage(engine, _c(2, 99., 99.95, 98., 99.)) == "STOPPED"
    assert trade.execution["exit"]["fill"] == pytest.approx(100.09)


def test_journal_engine_stop_size_and_net_cash_match_without_legacy_draws():
    engine = policy_engine()
    result = submit(engine)
    cap = capital()
    bar = _c(2, 94., 112., 93., 109.)
    (trade, _), _ = fill(engine, bar, cap)
    journal = TradeJournal("XAUUSD", .01, SlippageModel(.1, 42), cap, .2,
                           cost_model_id="reviewed_component_proxy_v1")
    journal.reviewed_execution = engine.reviewed_execution
    # Legacy random model must never draw or widen this filled stop.
    journal.slip.entry_slip = lambda *args: pytest.fail("legacy entry draw")
    journal.slip.exit_slip = lambda *args: pytest.fail("legacy exit draw")
    from features.feature_schema import CANONICAL_FEATURES
    journal.on_trade_opened(trade, bar, 23, .6, [], "HTF", "LONDON", 100.,
                            50., [0.] * len(CANONICAL_FEATURES), result["live_metrics"])
    assert journal.open_trade.sl_price == trade.sl_price == pytest.approx(88.1)
    assert not journal.open_trade.sl_refloored
    _step(engine, bar)
    record = journal.on_trade_closed(trade, 110., "TP2", bar, 23, 100., 50.)
    assert record.exit_price_fill == pytest.approx(109.91)
    net = 109.91 - 94.18 - .08
    assert record.pnl_rr_net == pytest.approx(net / trade.execution["ordinary_loss"])
    assert record.capital_after - record.capital_before == pytest.approx(
        net * 100 * trade.execution["lots"] * 84)
    assert record.execution["commission_price"] == .08
    assert json.loads(journal.to_csv_rows()[0]["execution_trace"])["actual_broker_fill"] is None


def test_carry_is_explicit_signed_proxy_with_wednesday_triple():
    policy = ReviewedExecution(PROFILE)
    from datetime import datetime
    nights, swap = policy.carry(datetime(2026, 10, 7, 23), datetime(2026, 10, 8, 1), Direction.LONG)
    assert nights == 3 and swap == pytest.approx(-.5759 * 3)
    policy.cost = replace(policy.cost, swap_long_per_night=None)
    with pytest.raises(ValueError, match="UNKNOWN"):
        policy.carry(datetime(2026, 10, 7, 23), datetime(2026, 10, 8, 1), Direction.LONG)

def test_pending_needs_downstream_admission_before_fill():
    engine = policy_engine()
    _step(engine, _c(0, *_RETEST_BAR))
    _step(engine, _c(1, *_BENIGN))
    result, reason = fill(engine)
    assert result is None and reason == "not_admitted"
    assert engine.state.active_trade is None


def test_fill_rechecks_session_and_expiry():
    engine = policy_engine()
    submit(engine)
    engine.config = replace(engine.config, allowed_sessions=("NEWYORK",))
    result, reason = fill(engine)
    assert result is None and reason == "fill_session_rejected"
    engine = policy_engine()
    submit(engine)
    engine.config = replace(engine.config, max_expansion_age_candles=1)
    result, reason = fill(engine)
    assert result is None and reason == "declared_expansion_expiry"


def test_fill_rechecks_parent_and_missing_context():
    engine = policy_engine()
    submit(engine)
    engine._parent_crt_enabled = True
    result, reason = fill(engine)
    assert result is None and reason == "fill_parent_context_missing"
    engine = policy_engine()
    submit(engine)
    engine._parent_crt_enabled = True
    result, reason = engine.reviewed_execution.fill(engine, _c(2, 94., 95., 93., 94.),
                                                    Direction.SHORT, None, capital())
    assert result is None and reason == "fill_parent_bias"


def test_fill_cannot_precede_approval_availability():
    engine = policy_engine()
    submit(engine)
    with pytest.raises(RuntimeError, match="precedes"):
        fill(engine, _c(1, *_BENIGN))


def test_expired_order_keeps_reason_and_has_no_fill():
    engine = policy_engine()
    submit(engine)
    engine.reviewed_execution.cancel(engine, _c(2, *_BENIGN), "end_of_data_unfilled", "UNFILLED")
    assert engine.reviewed_execution.pending is None
    assert engine.state.active_trade is None
    assert any(x["status"] == "UNFILLED" for x in engine.reviewed_execution.audit)


def test_short_profit_is_market_exit_with_adverse_slip():
    engine = policy_engine()
    from config_layer.crt_engine_v2 import Trade
    trade = Trade("SHORT-TP", Direction.SHORT, 90., 100., 70., 70., status="OPEN", execution={})
    engine.state.active_trade = trade
    assert engine.reviewed_execution.manage(engine, _c(2, 80., 85., 69.8, 72.)) == "TP2"
    assert trade.execution["exit"] == pytest.approx(
        dict(kind="TP_MARKET", reference=70., fill=70.09, slippage=.09))

def test_quote_parent_uses_canonical_clock_without_future_hlc_or_mutation():
    from runtime.parent_crt_feed import ParentCRTFeed
    from config_layer.htf_state import HTFStateThresholds
    from copy import deepcopy
    feed = ParentCRTFeed("H4", HTFStateThresholds(1.2, .8, 1.0))
    # Prior saved window; next timestamp closes that window on canonical push.
    prior = _c(0, 92., 93., 91., 92.)
    prior.timestamp = prior.timestamp.replace(hour=7, minute=45)
    feed.push(prior)
    quote = _c(2, 94., 120., 70., 72.)
    quote.timestamp = prior.timestamp.replace(hour=8, minute=0)
    expected = deepcopy(feed)
    expected.push(replace(quote, high=94., low=94., close=94., volume=0))
    context = ReviewedExecution.context_at_quote(feed, quote)
    assert context == (expected.bias, expected.objective.status)
    assert feed._prev_parent is None
    assert expected._prev_parent is not None
    assert expected._prev_parent.high == 93.
    changed_future = replace(quote, high=200., low=10., close=190.)
    assert ReviewedExecution.context_at_quote(feed, changed_future) == context

def test_reviewed_constructor_rejects_legacy_drifting_stop_guard():
    from tests.helpers.crt_config import crt_engine_for_test
    with pytest.raises(ValueError, match="retest_stop_guard=False"):
        crt_engine_for_test(entry_semantics=MODE, sl_anchor="sweep_extreme",
                            target_policy="structural_tp2", retest_stop_guard=True,
                            reviewed_execution=ReviewedExecution(PROFILE))


def test_data_gap_cancels_old_identity_and_requires_new_founding():
    engine = policy_engine()
    submit(engine)
    engine.reviewed_execution.cancel(engine, _c(10, *_BENIGN), "data gap", "GAP_RESET")
    assert engine.reviewed_execution.pending is None
    assert engine.reviewed_execution.setup is None
    assert engine.state.pending_displacement_candle is None
    assert engine.state.current_state == CRTState.RANGE


# Predeclared comparison policies; these fixtures establish causality, not an edge.
def comparison_engine(mode="structural", k=0., wick="diagnostic"):
    engine = policy_engine()
    declaration = dict(PROFILE, comparison=dict(stop_policy=mode, atr_multiple=k, wick_policy=wick))
    engine.reviewed_execution = ReviewedExecution(declaration)
    engine.reviewed_execution.capture(engine, engine.state.displacement_candle)
    return engine


@pytest.mark.parametrize("mode,k", [("reject_below_atr", 10.), ("widen_to_atr", 10.)])
def test_comparison_rejection_cannot_move_structural_target(mode, k):
    engine = comparison_engine(mode, k)
    policy = engine.reviewed_execution
    policy.approval_atr = 2.
    saved = policy.setup
    plan, reason = policy.plan(94., saved.direction)
    assert reason == ("structural_stop_below_atr_floor" if mode == "reject_below_atr" else "net_rr_below_min")
    assert policy.setup == saved
    if plan:
        assert plan["target"] == saved.target


def test_wick_veto_uses_closed_history_and_does_not_change_close_invalidation():
    engine = comparison_engine(wick="reject_pre_entry")
    _step(engine, _c(0, 92., 93., 87., 92.5))
    assert engine.reviewed_execution.pre_entry_wick_breached
    assert engine.reviewed_execution.setup is not None
    result = _step(engine, _c(1, *_BENIGN))
    assert engine.state.active_trade is None
    assert any(x["reason"] == "pre_entry_structural_wick_breach" for x in engine.reviewed_execution.audit)


def test_widened_fill_is_fixed_and_independent_of_future_hlc_and_atr():
    plans = []
    for values in [(94., 95., 93., 94.), (94., 130., 70., 72.)]:
        engine = comparison_engine("widen_to_atr", 1.5)
        submit(engine)
        atr = engine.reviewed_execution.approval_atr
        original = engine.reviewed_execution.setup
        engine.state.atr_abs = 999.  # Cannot drift after the approval.
        (trade, _), reason = fill(engine, _c(2, *values))
        assert reason is None
        assert trade.sl_price == pytest.approx(trade.entry_price - max(trade.entry_price-original.stop, 1.5*atr))
        assert trade.execution["approval_atr"] == atr
        assert engine.reviewed_execution.setup == original
        plans.append((trade.entry_price, trade.sl_price, trade.execution["lots"], trade.execution["planned_net_rr"]))
    assert plans[0] == plans[1]


def test_widening_cannot_rescue_quote_beyond_structural_stop():
    engine = comparison_engine("widen_to_atr", 1.5)
    engine.reviewed_execution.approval_atr = 2.
    assert engine.reviewed_execution.plan(87., Direction.LONG)[1] == "quote_beyond_stop"


def test_floor_rechecked_after_adverse_quote_drift():
    engine = comparison_engine("reject_below_atr", 1.)
    policy = engine.reviewed_execution
    policy.approval_atr = 2.
    assert policy.plan(94., Direction.LONG)[1] is None
    assert policy.plan(89., Direction.LONG)[1] == "structural_stop_below_atr_floor"


def test_short_stop_floor_has_correct_direction():
    engine = comparison_engine("widen_to_atr", 1.5)
    policy = engine.reviewed_execution
    policy.approval_atr = 2.
    policy.setup = replace(policy.setup, direction=Direction.SHORT, stop=100., target=70.)
    plan, reason = policy.plan(99., Direction.SHORT)
    assert reason is None
    assert plan["stop"] == pytest.approx(plan["entry"] + 3.)


@pytest.mark.parametrize("comparison", [dict(stop_policy="widen_to_atr", atr_multiple=0, wick_policy="diagnostic"), dict(stop_policy="structural", atr_multiple=1, wick_policy="diagnostic"), dict(stop_policy="reject_below_atr", atr_multiple=float("nan"), wick_policy="diagnostic"), dict(stop_policy="structural", atr_multiple=0, wick_policy="unknown")])
def test_invalid_comparison_declarations_fail_closed(comparison):
    with pytest.raises(ValueError):
        ReviewedExecution(dict(PROFILE, comparison=comparison))
