"""The honesty gate: bad inputs are refused, trades are filled honestly, and cheating does not pass."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pydantic")
pytest.importorskip("scipy")
pytest.importorskip("sklearn")

from pydantic import ValidationError

from config_layer.crt_engine_v2 import Candle
from research.honesty_gate import telemetry
from research.honesty_gate.__main__ import main
from research.honesty_gate.contracts import (
    BacktestInput, BacktestOutput, CostModel, Evidence, PositionSizing, SizingPlan,
)
from research.honesty_gate.engine import Engine, Signals, net_r
from research.honesty_gate.gate import GatePolicy, assert_admissible, judge
from research.honesty_gate.significance import breakeven_slippage_bps, deflated_sharpe
from research.honesty_gate.walk_forward import LookaheadError, run

START = datetime(2024, 1, 1)          # a Monday; candles are timezone-naive UTC, as the loader gives them
SHA = "0" * 64
COSTS = dict(spread_bps=1.0, slippage_bps=0.5, commission_per_lot=4.0, contract_size=100.0, swap_long_per_night=1.0,
             swap_short_per_night=0.5, triple_swap_weekday=2, source="test")


def make_input(**changes) -> dict:
    base = dict(
        strategy_id="T", instrument="XAUUSD", timeframe="H1", calendar="fx_metals", entry_offset=1, costs=dict(COSTS),
        sizing=dict(risk_per_trade_currency=45.0, unit_step=None),
        session=dict(excluded_hours_utc=[], excluded_weekdays=[], max_hold_candles=6),
        search=dict(rules_tried_total=1, rule_frozen_at=None),
        walk_forward=dict(n_splits=3, test_candles=800, min_train_trades=20))
    for key, value in changes.items():
        base[key] = {**base[key], **value} if isinstance(value, dict) else value
    return base


def candles_from(closes, *, wick=0.5, opens=None) -> list[Candle]:
    closes = np.asarray(closes, float)
    opens = np.r_[closes[0], closes[:-1]] if opens is None else np.asarray(opens, float)
    return [Candle(START + timedelta(hours=i), o, max(o, c) + wick, min(o, c) - wick, c, 1.0, i)
            for i, (o, c) in enumerate(zip(opens, closes))]


def random_walk(n=4000, seed=1) -> list[Candle]:
    return candles_from(2000 + np.random.default_rng(seed).normal(0, 2, n).cumsum())


def signal_at(n, **sides) -> Signals:
    side = np.zeros(n, int)
    for i, s in sides.items():
        side[int(i[1:])] = s
    return Signals(side, np.full(n, 10.0), 2.0)


def noise_family(candles, names=None):
    """Rules with no edge that use only the current candle."""
    c = np.array([x.close for x in candles])
    out = {}
    for k in range(8):
        if names is None or f"n{k}" in names:
            pick = (np.floor(c * 100).astype(np.int64) * 2654435761 + k * 7919) % 97
            out[f"n{k}"] = Signals(np.where(pick < 12, 1, np.where(pick > 84, -1, 0)), np.full(len(c), 6.0), 1.5)
    return out


def planted(n=6000):
    """A market with a real pattern: after a marked candle (tiny jump in volume-free price) it trends for 5 candles."""
    rng = np.random.default_rng(3)
    step, i = rng.normal(0, 1.0, n), 10
    while i < n - 10:
        sign = rng.choice([-1, 1])
        step[i] = sign * 9.0
        step[i + 1:i + 6] = sign * np.abs(rng.normal(3.0, 2.0, 5)) * rng.choice([1, 1, -0.4])
        i += int(rng.integers(12, 30))
    return candles_from(2000 + step.cumsum() * 0.5)


def jump_family(candles, names=None):
    c = np.array([x.close for x in candles])
    move = np.diff(c, prepend=c[0])
    out = {"follow": Signals(np.where(move > 4, 1, np.where(move < -4, -1, 0)), np.full(len(c), 4.0), 1.5),
           "fade": Signals(np.where(move > 4, -1, np.where(move < -4, 1, 0)), np.full(len(c), 4.0), 1.5)}
    return {k: v for k, v in out.items() if names is None or k in names}


def go(tmp_path, candles, family, name="run", **changes):
    return run(candles, family, BacktestInput(**make_input(**changes)), corpus_sha256=SHA, out_dir=tmp_path / name,
               use_mlflow=False)


@pytest.fixture(autouse=True)
def counted_candles(tmp_path, monkeypatch):
    """The made-up candles of these tests start at 0 rules tried, and no test touches the real log."""
    from research.honesty_gate import __main__ as cli, gate
    from tradehlt_research import rule_count

    doc = json.loads(rule_count.STARTING_COUNTS.read_text(encoding="utf-8"))
    doc["data_sets"].append({"name": "synthetic", "instrument": "XAUUSD", "files": [{"sha256": "0" * 64}],
                             "rules_tried_before_counting": 0, "source": "test", "not_included": "nothing",
                             "runs_included": [], "separate_because": "made-up candles"})
    path = tmp_path / "counts" / "rules_tried.json"
    path.parent.mkdir()
    path.write_text(json.dumps(doc))
    monkeypatch.setattr(rule_count, "STARTING_COUNTS", path)
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(gate, "ROOT", tmp_path)


# ── inputs ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("offset", [0, 2, -1])
def test_entry_offset_must_be_one(offset):
    with pytest.raises(ValidationError):
        BacktestInput(**make_input(entry_offset=offset))


@pytest.mark.parametrize("missing", sorted(COSTS))
def test_no_cost_can_be_left_out(missing):
    with pytest.raises(ValidationError, match=missing):
        CostModel(**{k: v for k, v in COSTS.items() if k != missing})


def test_optimistic_slippage_and_zero_spread_are_refused():
    with pytest.raises(ValidationError, match="optimistic"):
        CostModel(**{**COSTS, "slippage_bps": 0.4})
    with pytest.raises(ValidationError):
        CostModel(**{**COSTS, "spread_bps": 0.0})


@pytest.mark.parametrize("section", ["session", "search", "sizing", "costs", "walk_forward"])
def test_every_section_is_required(section):
    data = make_input()
    del data[section]
    with pytest.raises(ValidationError, match=section):
        BacktestInput(**data)


def test_hold_limit_is_in_hours_so_it_follows_the_timeframe():
    BacktestInput(**make_input(timeframe="M30", session=dict(max_hold_candles=96)))
    with pytest.raises(ValidationError, match="limit is 48"):
        BacktestInput(**make_input(timeframe="H1", session=dict(max_hold_candles=96)))


def test_sizing_refuses_uneven_risk():
    assert SizingPlan(risk_per_trade_currency=45, unit_step=None).size_for(8.0).size == pytest.approx(5.625)
    with pytest.raises(ValidationError, match="deviates"):
        SizingPlan(risk_per_trade_currency=45, unit_step=1.0).size_for(8.0)      # 5 oz risks $40, not $45
    with pytest.raises(ValidationError, match="deviates"):
        PositionSizing(risk_per_trade_currency=45, size=10, actual_risk=90)


def test_example_input_in_the_docs_is_valid():
    text = (Path(__file__).resolve().parents[2] / "docs/research/honesty-gate/example_input.json").read_text(encoding="utf-8")
    assert BacktestInput.model_validate_json(text).timeframe == "M30"


# ── fills and costs ──────────────────────────────────────────────────────────

def test_entry_is_next_open_not_signal_close():
    n = 30
    closes, opens = np.full(n, 2000.0), np.full(n, 2000.0)
    opens[6] = 2003.0
    engine = Engine(candles_from(closes, opens=opens), BacktestInput(**make_input()))
    [b], _ = engine.book(signal_at(n, i5=1), 0, n)
    assert (b.trade.entry, b.trade.entry_at) == (2003.0, START + timedelta(hours=6))


def test_costs_by_hand():
    n = 30
    engine = Engine(candles_from(np.full(n, 2000.0)), BacktestInput(**make_input()))
    [b], _ = engine.book(signal_at(n, i5=1), 0, n)
    # 1 bps spread = 0.20, slippage 0.5 bps = 0.10 on entry and on the time exit, commission 0.04 a leg, no night
    assert b.trade.exit_kind == "TIMEOUT" and b.trade.swap_nights == 0
    assert b.net_r == pytest.approx(-(0.20 + 0.20 + 0.08) / 10)


def test_wednesday_night_costs_three():
    # 17:00 New York is 22:00 UTC in January. Signals at 20:00 enter at 21:00 and are open across it.
    engine = Engine(candles_from(np.full(96, 2000.0)), BacktestInput(**make_input()))
    [tuesday], _ = engine.book(signal_at(96, i44=1), 0, 96)
    [wednesday], _ = engine.book(signal_at(96, i68=1), 0, 96)
    assert (tuesday.trade.swap_nights, wednesday.trade.swap_nights) == (1, 3)
    assert wednesday.net_r == pytest.approx(tuesday.net_r - 2 * 1.0 / 10)


def test_candle_touching_both_levels_is_reported_both_ways():
    bars = candles_from(np.full(30, 2000.0))
    bars[8] = Candle(bars[8].timestamp, 2000, 2025, 1985, 2000, 1.0, 8)
    inp = BacktestInput(**make_input())
    [b], _ = Engine(bars, inp).book(signal_at(30, i5=1), 0, 30)
    t = b.trade
    assert t.ambiguous and (t.gross_r, t.optimistic_gross_r) == (-1.0, 2.0)
    assert net_r(t, inp) < -1 and net_r(t, inp, optimistic=True) > 1.9


def test_session_filter_and_one_trade_at_a_time():
    n = 200
    engine = Engine(candles_from(np.full(n, 2000.0)), BacktestInput(**make_input(
        session=dict(excluded_hours_utc=list(range(7, 24)), excluded_weekdays=[4]))))
    booked, unfinished = engine.book(Signals(np.ones(n, int), np.full(n, 10.0), 2.0), 0, n)
    assert booked and all(b.trade.signal_at.hour < 7 and b.trade.signal_at.weekday() != 4 for b in booked)
    assert all(b.signal_index > a.exit_index for a, b in zip(booked, booked[1:]))


def test_trade_still_open_at_the_end_is_counted_not_scored():
    booked, unfinished = Engine(candles_from(np.full(30, 2000.0)), BacktestInput(**make_input())).book(
        signal_at(30, i27=1), 0, 30)
    assert booked == [] and unfinished == 1


def test_uneven_risk_stops_the_run():
    with pytest.raises(ValidationError, match="deviates"):
        Engine(candles_from(np.full(30, 2000.0)), BacktestInput(**make_input(sizing=dict(unit_step=1.0)))).book(
            signal_at(30, i5=1), 0, 30)


# ── statistics ───────────────────────────────────────────────────────────────

def test_breakeven_slippage_is_a_real_crossing(tmp_path):
    good = go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=2)).evidence
    level = good.output.breakeven_slippage_bps
    assert np.mean([net_r(t, good.input, slippage_bps=level) for t in good.trades]) == pytest.approx(0, abs=1e-6)
    losing = [t.model_copy(update={"gross_r": -1.0, "exit_kind": "SL_HIT"}) for t in good.trades]
    assert breakeven_slippage_bps(losing, good.input) is None       # minimising abs(mean) would return a number


def test_deflated_sharpe_falls_as_more_rules_are_counted():
    r = np.random.default_rng(0).normal(0.24, 1.4, 292)
    scores = [deflated_sharpe(r, n) for n in (1, 50, 3854)]
    assert scores[0] > scores[1] > scores[2]


# ── walk-forward ─────────────────────────────────────────────────────────────

def test_real_pattern_passes_and_the_right_rule_is_picked(tmp_path):
    result = go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=2))
    assert result.verdict.status == "PASS", result.verdict
    assert result.verdict.evidence_kind == "NESTED"
    assert {f.picked for f in result.evidence.folds} == {"follow"}
    assert assert_admissible(result.path).status == "PASS"


def test_no_training_trade_can_end_in_the_test_fold(tmp_path):
    ev = go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=2)).evidence
    for f in ev.folds:
        assert f.test_from - f.train_to > timedelta(hours=ev.input.session.max_hold_candles)
    assert all(a.exit_at < b.signal_at for a, b in zip(ev.trades, ev.trades[1:]))


def test_trade_from_the_last_training_candle_held_to_the_limit_ends_before_the_test_fold(tmp_path):
    candles = candles_from(2000 + np.random.default_rng(0).normal(0, 0.05, 4000), wick=0.0)     # no level is ever hit
    first_test, hold = 4000 - 3 * 800, 6
    last_train = first_test - hold - 1
    side = np.zeros(4000, int)
    side[last_train - 30 * 10:last_train + 1:10] = 1          # 31 signals, the last on the last training candle
    family = lambda c, names=None: {"r": Signals(side[:len(c)], np.full(len(c), 10.0), 2.0)}
    fold = go(tmp_path, candles, family).evidence.folds[0]
    assert (fold.train_to, fold.test_from) == (candles[last_train].timestamp, candles[first_test].timestamp)
    assert fold.is_trades == 31
    booked, _ = Engine(candles, BacktestInput(**make_input())).book(family(candles)["r"], last_train, last_train + 1)
    assert booked[0].trade.exit_kind == "TIMEOUT" and booked[0].exit_index == first_test - 1


def test_rules_without_an_edge_do_not_pass(tmp_path):
    passed = sum(go(tmp_path, random_walk(seed=s), noise_family, name=str(s),
                    search=dict(rules_tried_total=8)).verdict.status == "PASS" for s in range(8))
    assert passed == 0


def test_fixed_rule_on_seen_data_is_never_out_of_sample(tmp_path):
    follow = lambda candles, names=None: {"follow": jump_family(candles)["follow"]}
    seen = go(tmp_path, planted(), follow)
    assert seen.verdict.status == "IN_SAMPLE" and seen.evidence.output.significance.ci_low > 0
    late = go(tmp_path, planted(), follow, name="late", search=dict(rule_frozen_at=datetime(2024, 6, 15, tzinfo=timezone.utc)))
    assert late.verdict.status == "IN_SAMPLE"      # frozen after the first test fold began
    forward = go(tmp_path, planted(), follow, name="forward",
                 search=dict(rules_tried_total=3854, rule_frozen_at=datetime(2023, 12, 1, tzinfo=timezone.utc)))
    assert any("pre-registered" in w for w in forward.verdict.warnings)
    assert forward.verdict.evidence_kind == "FORWARD" and forward.evidence.output.significance.rules_counted == 1


def test_rules_dropped_before_the_run_still_count(tmp_path):
    ev = go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=3854)).evidence
    assert ev.output.significance.rules_counted == 3853
    with pytest.raises(ValueError, match="rules_tried_total"):
        go(tmp_path, planted(), jump_family, name="understated", search=dict(rules_tried_total=1))


def test_family_that_peeks_is_caught(tmp_path):
    def peek(candles, names=None):
        c = np.array([x.close for x in candles])
        ahead = np.r_[c[3:], np.full(min(3, len(c)), c[-1])] - c
        return {"peek": Signals(np.where(ahead > 4, 1, np.where(ahead < -4, -1, 0)), np.full(len(c), 4.0), 1.5)}

    with pytest.raises(LookaheadError, match="future"):
        go(tmp_path, random_walk(), peek)


def test_family_that_scales_by_the_whole_file_is_caught(tmp_path):
    def scaled(candles, names=None):
        c = np.array([x.close for x in candles])
        move = np.diff(c, prepend=c[0])
        return {"scaled": Signals(np.where(move > 3, 1, 0), np.full(len(c), 4 * move.std()), 1.5)}

    with pytest.raises(LookaheadError):
        go(tmp_path, random_walk(), scaled)


# ── the gate ─────────────────────────────────────────────────────────────────

def test_edited_evidence_does_not_pass(tmp_path):
    bad = go(tmp_path, random_walk(), noise_family, search=dict(rules_tried_total=8)).path
    data = json.loads(bad.read_text())
    data["output"]["mean_r"] = data["output"]["conservative_mean_r"] = 0.5
    data["output"]["significance"].update(ci_low=0.2, ci_high=0.8, ttest_p=0.001, deflated_sharpe=0.99)
    verdict = judge(Evidence.model_validate(data))
    assert verdict.status == "FAIL" and "does not match" in verdict.reasons[0]
    assert any("lower end of the backtest interval" in r for r in verdict.reasons)      # judged on the recomputed numbers


def test_trades_added_or_moved_do_not_pass(tmp_path):
    good = go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=2)).evidence
    doubled = good.model_copy(update={"trades": good.trades + good.trades[-1:]})
    assert any("overlap" in r for r in judge(doubled).reasons)
    unchecked = good.model_copy(update={"lookahead_checks": 0})
    assert judge(unchecked).status == "FAIL"


def test_output_must_show_ties_and_constant_risk(tmp_path):
    out = go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=2)).evidence.output.model_dump()
    with pytest.raises(ValidationError, match="ambiguous"):
        BacktestOutput(**{**out, "ambiguous_bar_count": 3, "optimistic_mean_r": None})
    with pytest.raises(ValidationError, match="risk not constant"):
        BacktestOutput(**{**out, "risk_constancy_std": 0.02})
    with pytest.raises(ValidationError, match="risk not constant"):
        BacktestOutput(**{**out, "risk_ratio_mean": 2.0})       # every trade doubled: the spread is still 0


def test_policy_can_only_be_tightened():
    policy = GatePolicy.load().model_dump()
    for change in (dict(confidence_level=0.8), dict(max_ttest_p=0.2), dict(min_deflated_sharpe=0.5), dict(min_trades=5)):
        with pytest.raises(ValidationError):
            GatePolicy(**{**policy, **change})


def test_same_run_gives_the_same_evidence_and_never_overwrites(tmp_path):
    a = go(tmp_path, random_walk(), noise_family, name="a", search=dict(rules_tried_total=8))
    b = go(tmp_path, random_walk(), noise_family, name="b", search=dict(rules_tried_total=8))
    assert a.path.read_bytes() == b.path.read_bytes()
    with pytest.raises(FileExistsError):
        go(tmp_path, random_walk(), noise_family, name="a", search=dict(rules_tried_total=8))


def test_check_command_exit_codes(tmp_path, capsys):
    good = go(tmp_path, planted(), jump_family, name="good", search=dict(rules_tried_total=2)).path
    bad = go(tmp_path, random_walk(), noise_family, name="bad", search=dict(rules_tried_total=8)).path
    assert main(["check", str(good)]) == 0
    assert main(["check", str(bad)]) == 1
    assert "FAIL (NESTED)" in capsys.readouterr().out
    with pytest.raises(AssertionError):
        assert_admissible(bad)


# ── MLflow and OpenTelemetry ─────────────────────────────────────────────────

def test_run_without_the_tracking_packages_is_the_same(tmp_path, monkeypatch):
    import sys
    want = go(tmp_path, random_walk(), noise_family, name="with", search=dict(rules_tried_total=8)).path.read_bytes()
    for module in ("opentelemetry.sdk.trace", "mlflow.tracking"):
        monkeypatch.setitem(sys.modules, module, None)
    result = run(random_walk(), noise_family, BacktestInput(**make_input(search=dict(rules_tried_total=8))),
                 corpus_sha256=SHA, out_dir=tmp_path / "without")
    assert result.path.read_bytes() == want and result.mlflow.status == "UNAVAILABLE"


def test_spans_cover_every_fold(tmp_path):
    pytest.importorskip("opentelemetry.sdk")
    result = go(tmp_path, random_walk(), noise_family, search=dict(rules_tried_total=8))
    names = [s["name"] for s in json.loads((result.path.parent / "spans.json").read_text())]
    assert {"walk_forward.fold_0", "walk_forward.fold_2", "significance", "honesty_gate.run"} <= set(names)


def test_mlflow_gets_the_run_and_one_child_per_fold(tmp_path):
    pytest.importorskip("mlflow")
    from mlflow.tracking import MlflowClient
    uri = "sqlite:///" + (tmp_path / "ml" / "mlflow.db").as_posix()
    result = run(random_walk(), noise_family, BacktestInput(**make_input(search=dict(rules_tried_total=8))),
                 corpus_sha256=SHA, out_dir=tmp_path / "out", tracking_uri=uri)
    assert result.mlflow.status == "LOGGED", result.mlflow.reason
    client = MlflowClient(tracking_uri=uri)
    parent = client.get_run(result.mlflow.run_id)
    assert parent.data.params["entry_offset"] == "1" and parent.data.tags["verdict"] == "FAIL"
    assert parent.data.metrics["ci_low"] == pytest.approx(result.evidence.output.significance.ci_low)
    exp = client.get_experiment_by_name(telemetry.EXPERIMENT).experiment_id
    assert {a.path for a in client.list_artifacts(result.mlflow.run_id)} == {"evidence.json", "verdict.json", "spans.json"}
    assert (tmp_path / "ml" / "artifacts").is_dir()
    assert len(client.search_runs([exp], f"tags.`mlflow.parentRunId` = '{result.mlflow.run_id}'")) == 3


def test_mlflow_fault_does_not_lose_the_run(tmp_path):
    pytest.importorskip("mlflow")
    result = run(random_walk(), noise_family, BacktestInput(**make_input(search=dict(rules_tried_total=8))),
                 corpus_sha256=SHA, out_dir=tmp_path / "out", tracking_uri="no-such-store://x")
    assert result.mlflow.status == "FAILED" and result.path.exists()
