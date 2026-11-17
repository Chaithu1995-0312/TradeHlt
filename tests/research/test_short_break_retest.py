"""Causal and economic conformance fixtures for frozen SEM-040, not market edge tests."""
from copy import deepcopy
from datetime import datetime, timedelta
import math
from pathlib import Path

import pytest

from config_layer.crt_engine_v2 import Candle, RangeDetector
from research.short_break_retest import BAR, ShortBreakRetest, frozen_package, replay

ROOT = Path(__file__).resolve().parents[2]
SPEC, PLAN = frozen_package(ROOT)
START = datetime(2026, 1, 5, 8)
END = datetime(2026, 1, 6)
BASE = PLAN["cost_scenarios"][0]


def c(at, o=104, h=105, l=103, close=104):
    return Candle(at, o, h, l, close)


def candles():
    zero = START - timedelta(hours=8)
    first = [c(zero+i*BAR, 105, 110, 100, 105) for i in range(16)]
    second = [c(zero+(i+16)*BAR, 108, 112, 101, 104) for i in range(16)]
    return first + second + [
        c(START, 104, 104.5, 100.5, 100.8),
        c(START+BAR, 100.9, 101.2, 99.8, 100.4)]


def runner(arm="SBR", scenario=None, account=None):
    return ShortBreakRetest(SPEC, scenario or BASE, account or SPEC["risk"]["accounts"][0],
                            arm, START, END, END+timedelta(days=5))


def feed(r, bars):
    for bar in bars:
        r.on_quote(bar.timestamp, bar.open)
        r.on_close(bar)
    return r


def pending(arm="SBR"):
    r = feed(runner(arm), candles())
    assert r.pending
    return r


def opened():
    r = pending()
    r.on_quote(START+2*BAR, 100.3)
    assert r.position
    return r


def test_hash_freeze_and_new_semantics_pin():
    assert SPEC["strategy_id"] == "SBR-XAUUSD-M15-V1"
    assert SPEC["prices"]["net_rr"] == 1.5
    assert PLAN["cell_count_per_window"] == 18


def test_break_never_fills_on_own_bar():
    r = feed(runner(), candles()[:-1])
    assert r.episode and not r.position and not r.pending
    assert [x["event"] for x in r.audit] == ["CANDIDATE"]


def test_approval_close_then_next_quote_prices_frozen():
    r = pending()
    order = r.pending
    atr = RangeDetector.compute_atr(None, r.history, period=14)
    assert order.atr == atr
    assert order.stop == pytest.approx(101.2 + .09 + .2*atr)
    assert order.available_at == START+2*BAR
    r.on_quote(order.available_at, 100.3)
    p = r.position
    assert p.entry == pytest.approx(100.21)
    assert p.stop == order.stop
    profit_net = p.entry-p.target-BASE["market_exit_slip"]-2*BASE["commission_per_side"]
    assert profit_net/p.ordinary_loss_price == pytest.approx(1.5)
    assert p.planned_exposure_inr <= p.risk_budget_inr


@pytest.mark.parametrize("mutant", [(100.3, 500, 1, 400), (100.3, 100.4, 100.1, 100.2)])
def test_fill_hlc_cannot_change_admission(mutant):
    r = pending()
    r.on_quote(START+2*BAR, mutant[0])
    fill = deepcopy(r.audit[-1])
    clean = pending()
    clean.on_quote(START+2*BAR, 100.3)
    assert fill == clean.audit[-1]
    # Outcomes may differ only once HLC becomes available.
    r.on_close(c(START+2*BAR, *mutant))


def test_closed_reclaim_cancels_before_retest():
    r = feed(runner(), candles()[:-1])
    feed(r, [c(START+BAR, 102, 103, 100, 101)])
    assert not r.pending and not r.episode
    assert r.audit[-1]["reason"] == "CLOSED_RECLAIM"


def test_wick_alone_is_not_invalidation():
    r = feed(runner(), candles()[:-1])
    feed(r, [c(START+BAR, 100.8, 120, 100, 100.7)])
    assert r.episode
    assert not r.pending


def test_control_removes_only_touch_requirement():
    bars = candles()
    bars[-1] = c(START+BAR, 100.9, 100.95, 99.8, 100.4)
    sbr = feed(runner(), bars)
    control = feed(runner("NO_TOUCH_CONTROL"), bars)
    assert sbr.episode and not sbr.pending
    assert control.pending


def test_body_friction_gate():
    bars = candles()
    bars[-1] = c(START+BAR, 100.6, 101.2, 99.8, 100.4)
    assert not feed(runner(), bars).pending


def test_body_equality_passes():
    scenario = dict(BASE, spread=.25, entry_slip=.125, stop_slip=.125,
                    market_exit_slip=.125, commission_per_side=0)
    bars = candles()
    bars[-1] = c(START+BAR, 101, 101.2, 99.8, 100.5)
    assert feed(runner(scenario=scenario), bars).pending


@pytest.mark.parametrize("bid,reason", [(101, "QUOTE_RECLAIM"), (1, "size_below_min_lot")])
def test_first_failed_order_cancels_episode(bid, reason):
    r = pending()
    r.on_quote(START+2*BAR, bid)
    assert not r.position and not r.pending and not r.episode
    assert r.audit[-1]["reason"] == reason


def test_fill_time_friction_rechecked():
    r = pending()
    r.cost = type(r.cost)(**{**r.cost.__dict__, "entry_slippage": 2})
    r.on_quote(START+2*BAR, 100.3)
    assert r.audit[-1]["reason"] == "FRICTION_BODY"


def test_no_widening_when_quote_has_crossed_stop():
    r = pending()
    # Quote still below L but signal-time spread replaced by a stress spread at fill.
    r.cost = type(r.cost)(**{**r.cost.__dict__, "half_spread": 5})
    r.on_quote(START+2*BAR, 100.3)
    assert r.audit[-1]["reason"] == "INVERTED_STOP"
    assert not r.position


@pytest.mark.parametrize("minutes,expected", [(120, True), (135, False), (2955, False)])
def test_gap_threshold_inclusive_and_weekend(minutes, expected):
    r = pending()
    at = START+BAR+timedelta(minutes=minutes)
    r.on_quote(at, 100.3)
    assert bool(r.position) is expected
    if not expected:
        assert r.audit[-1]["reason"] == "GAP_RESET"


def test_parent_expiry_at_retest_close_precedes_order():
    r = feed(runner(), candles()[:-1])
    bars = [c(START+i*BAR, 100.8, 100.9, 100, 100.7) for i in range(1,15)]
    bars.append(c(START+15*BAR, 100.9, 101.3, 99.5, 100.4))
    feed(r, bars)
    assert not r.pending and not r.episode
    assert any(x["reason"] == "PARENT_EXPIRED" for x in r.audit)


def test_parent_boundary_before_pending_fill():
    r = pending()
    # Move the available quote to a parent boundary without a large-gap reset.
    r.last_label = datetime(2026,1,5,11,45)
    r.on_quote(datetime(2026,1,5,12), 100.3)
    assert not r.position
    assert r.audit[-1]["reason"] == "PARENT_EXPIRED"


@pytest.mark.parametrize("removed", [0, 15, 16, 31])
def test_incomplete_parent_never_used(removed):
    bars = candles()
    del bars[removed]
    r = feed(runner(), bars)
    assert not r.pending and not r.episode and not r.position


def test_ordinary_stop_is_minus_one_net_r():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, p.stop, 100, 100.2))
    t = r.trades[0]
    assert t["reason"] == "SL_HIT"
    assert t["net_r"] == pytest.approx(-1)
    assert t["net_inr"] == pytest.approx(-p.planned_exposure_inr)
    assert t["commission_price"] == .08
    assert t["exit_fill"] == pytest.approx(p.stop+.09)


def test_target_is_one_point_five_net_r():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, 100.5, p.target-.1, 100.2))
    assert r.trades[0]["reason"] == "TP_HIT"
    assert r.trades[0]["net_r"] == pytest.approx(1.5)


def test_stop_wins_same_bar_ambiguity():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, p.stop+1, p.target-1, 100.2))
    assert r.trades[0]["reason"] == "SL_HIT"


def test_thesis_reclaim_exits_next_quote_not_closed_price():
    r = opened()
    r.on_close(c(START+2*BAR, 100.3, 101.5, 100, 101.1))
    assert r.position and r.thesis_exit
    r.on_quote(START+3*BAR, 101.4)
    assert r.trades[0]["reason"] == "THESIS_RECLAIM"
    assert r.trades[0]["exit_fill"] == pytest.approx(101.4+.09+.09)


def test_hard_stop_precedes_queued_thesis_exit():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, 101.5, 100, 101.1))
    r.on_quote(START+3*BAR, p.stop+2)
    assert r.trades[0]["reason"] == "SL_HIT"
    assert r.trades[0]["exit_fill"] == pytest.approx(p.stop+2+.09+.09)
    assert r.trades[0]["gap_budget_excess"]


def test_open_position_survives_weekend_gap():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, 100.5, 100, 100.2))
    r.end = datetime(2026,1,12)
    r.grace_end = r.end+timedelta(days=5)
    r.on_quote(datetime(2026,1,8,1), p.stop+3)
    assert r.trades[0]["reason"] == "SL_HIT"
    assert r.trades[0]["net_r"] < -1
    assert r.trades[0]["weighted_nights"] == 5  # Mon, Tue, Wed triple.


def test_carry_reuses_existing_authority_and_once():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, 100.5, 100, 100.2))
    r.settle(datetime(2026,1,8,1), p.stop, "SL_HIT")
    t = r.trades[0]
    assert t["carry_price"] == pytest.approx(5*.39793)
    assert t["net_inr"] == pytest.approx(t["gross_inr"]-t["commission_inr"]+t["carry_inr"])
    assert t["net_without_swap_credit_inr"] == pytest.approx(-p.planned_exposure_inr)


def test_no_retroactive_signal_from_position_bar():
    r = opened()
    p = r.position
    r.on_close(c(START+2*BAR, 100.3, p.stop+1, 98, 99))
    assert not r.position and not r.episode and not r.pending
    assert len([x for x in r.audit if x["event"] == "CANDIDATE"]) == 1


@pytest.mark.parametrize("account", SPEC["risk"]["accounts"])
@pytest.mark.parametrize("scenario", PLAN["cost_scenarios"])
def test_all_declared_account_and_cost_cells(account, scenario):
    r = feed(runner(scenario=scenario, account=account), candles()[:-1])
    # Eligible body even under the diagnostic joint tail.
    feed(r, [c(START+BAR, 102, 102.2, 99, 100.4)])
    assert r.pending
    r.on_quote(START+2*BAR, 100.3)
    p = r.position
    assert p
    assert p.planned_exposure_inr <= p.risk_budget_inr
    assert p.lots >= .01 and p.lots <= 10
    assert p.lots/.01 == pytest.approx(round(p.lots/.01))
    assert (p.entry-p.target-r.market_slip-2*r.cost.commission)/p.ordinary_loss_price == pytest.approx(1.5)


def test_all_sessions_are_admitted_no_hour_filter():
    reference = pending()
    for hour in range(24):
        r = pending()
        at = START.replace(hour=hour) + timedelta(days=1)
        r.end = at + timedelta(days=1)
        r.grace_end = r.end+timedelta(days=5)
        r.pending = type(r.pending)(r.pending.episode, at-BAR, at, r.pending.stop,
                                    r.pending.atr, r.pending.body)
        r.last_label = at-BAR
        r.last_parent_at = None
        # Synthetic context pin isolates execution admission from parent expiry.
        r.advance_parents = lambda *args: None
        r.on_quote(at, 100.3)
        assert r.position


def test_admin_liquidation_uses_open_only():
    r = opened()
    r.on_close(c(START+2*BAR, 100.3, 100.5, 100, 100.2))
    r.on_quote(END, 100.4)
    assert r.trades[0]["reason"] == "ADMIN_CUTOFF"
    assert r.trades[0]["exit_fill"] == pytest.approx(100.58)
    r.on_close(c(END, 100.4, 900, 1, 500))
    assert len(r.trades) == 1


def test_missing_admin_quote_is_unresolved():
    r = opened()
    r.on_close(c(START+2*BAR, 100.3, 100.5, 100, 100.2))
    r.on_quote(r.grace_end, 100.4)
    r.on_close(c(r.grace_end, 100.4, 900, 1, 500))
    assert r.result()["unresolved"] is not None
    assert not r.trades


def test_warmup_has_no_candidate_or_orders():
    r = runner()
    r.start = START+timedelta(days=1)
    feed(r, candles())
    assert not r.audit and not r.position and not r.pending and not r.episode


def test_requires_200_warm_bars_for_replay():
    with pytest.raises(ValueError, match="200"):
        replay(candles(), SPEC, BASE, SPEC["risk"]["accounts"][0], "SBR", START, END, END+timedelta(days=5))


def test_quote_close_alternation_and_sequence_fail_closed():
    r = runner()
    with pytest.raises(ValueError):
        r.on_close(c(START))
    r.on_quote(START, 104)
    with pytest.raises(ValueError):
        r.on_quote(START+BAR, 104)
    r.on_close(c(START))
    with pytest.raises(ValueError):
        r.on_quote(START, 104)


def test_feature_math_calls_only_canonical_authorities():
    import ast
    from scripts.analysis import feature_math_lint as lint
    path = ROOT / "src/research/short_break_retest.py"
    violations = lint._scan_module(path, lint._registered_names(lint.load_ontology()))
    # Since schema v13.0 the registered close-relative slot is `atr_relative`, so a local named `atr`
    # (price units, from the class-method authority below) no longer collides with a registered
    # quantity. The call itself is still pinned exactly, never an arithmetic ATR derivation.
    assert [(v["name"], v["enclosing_qualname"]) for v in violations] == []
    tree = ast.parse(path.read_text())
    assignments = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "atr" for t in n.targets)]
    assert len(assignments) == 1
    assert ast.unparse(assignments[0].value) == "RangeDetector.compute_atr(None, self.history, period=14)"
    calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
    assert "body_size" in calls and "ParentCandleBuilder" in calls and "size_trade_lots" in calls


def test_binding_refuses_forward_authority_and_source_drift(monkeypatch):
    import json
    from research import short_break_retest_development as dev
    binding = json.loads((ROOT / "configs/research/short_break_retest_v1.executable-binding.json").read_text())
    dev.validate_binding(ROOT, binding)
    for key, value in [("forward_execution_enabled", True), ("economic_claims_allowed", True),
                       ("scope", "FORWARD"), ("freeze_sha256", "0"*64),
                       ("pipeline", "full_fusion"), ("strategy_id", "CRT")]:
        bad = deepcopy(binding)
        bad[key] = value
        with pytest.raises(ValueError):
            dev.validate_binding(ROOT, bad)
    monkeypatch.setattr(dev, "source_hashes", lambda _: {})
    with pytest.raises(ValueError, match="source binding drift"):
        dev.validate_binding(ROOT, binding)


@pytest.mark.parametrize("arm", ["SBR", "NO_TOUCH_CONTROL"])
@pytest.mark.parametrize("scenario", PLAN["cost_scenarios"])
@pytest.mark.parametrize("account", SPEC["risk"]["accounts"])
def test_integrated_replay_has_nonzero_synthetic_fill(arm, scenario, account):
    from research.short_break_retest_development import audit_cash
    warm = [c(START-(200-i)*BAR, 105, 110, 100, 105) for i in range(168)]
    bars = candles()
    bars[-1] = c(START+BAR, 102, 102.2, 99, 100.4)
    bars += [c(START+2*BAR, 100.3, 100.5, 90, 99.5)]
    result = replay(warm+bars, SPEC, scenario, account, arm,
                    START, END, END+timedelta(days=5))
    assert len(result["trades"]) == 1
    assert result["trades"][0]["reason"] == "TP_HIT"
    assert result["trades"][0]["net_r"] == pytest.approx(1.5)
    assert not result["unresolved"]
    assert audit_cash(result, SPEC)
