"""research.study.stack_walk: engine events of every stack timeframe walked as entries (synthetic data only).

The events are hand-written (a sweep and a displacement per timeframe) over synthetic bars, so the test
checks the wiring: all five timeframes walked, outputs written, a partial stack refused, drops counted."""
from __future__ import annotations

import json
import warnings

import pytest

from research.study import stack_walk as sw
from research.study import synthetic_bars
from research.study.timeframe_stack import STACK

warnings.filterwarnings("ignore")


def _engine_dir(root, tf, frame, sweep_at, disp_at):
    frame = frame.copy()
    stamps = [t.strftime("%Y-%m-%dT%H:%M:%S") for t in frame["timestamp"]]
    frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    d = root / tf
    d.mkdir()
    bars = d / "bars.csv"                                        # under the pytest tmp tree: clock-declared
    frame.to_csv(bars, index=False)
    events = d / "XAUUSD_events.jsonl"
    evs = [{"event": "SWEEP", "direction": "BULLISH_LONG", "timestamp": stamps[sweep_at]},
           {"event": "STATE_TRANSITION", "state_to": "DISPLACEMENT", "timestamp": stamps[disp_at],
            "metadata": {"atr": 1.5}}]
    events.write_text("\n".join(json.dumps(e) for e in evs), encoding="utf-8")
    return {"bars_path": str(bars), "events_path": str(events)}


@pytest.fixture
def engines(tmp_path):
    frame = synthetic_bars(seed=3, bars=700, start="2026-01-05").frame
    return {tf: _engine_dir(tmp_path, tf, frame, 100, 104) for tf in STACK}


@pytest.fixture
def engines_daily_d1(tmp_path):
    """D1 on 64 daily-spaced bars (a 3-month window's D1 length); the rest on M15 spacing."""
    m15 = synthetic_bars(seed=3, bars=700, start="2026-01-05").frame
    d1 = synthetic_bars(seed=5, bars=64, start="2026-01-05", timeframe="D1").frame
    return {tf: (_engine_dir(tmp_path, tf, d1, 30, 34) if tf == "D1" else _engine_dir(tmp_path, tf, m15, 100, 104))
            for tf in STACK}


def test_embargo_is_one_day_in_each_timeframes_bars():
    assert {tf: sw.embargo_bars_for(tf) for tf in STACK} == {"M15": 96, "H1": 24, "H4": 6, "D1": 1, "W1": 1}


def test_horizons_are_the_m15_wall_clock_spans_in_each_timeframes_bars():
    assert {tf: sw.horizons_for(tf) for tf in STACK} == {
        "M15": (4, 8, 16, 40, 96, 192, 480), "H1": (1, 2, 4, 10, 24, 48, 120), "H4": (1, 3, 6, 12, 30),
        "D1": (1, 2, 5), "W1": (1,)}


def test_forward_bars_extend_the_window_and_a_disagreeing_bar_is_refused():
    from datetime import datetime, timedelta

    from config_layer.crt_engine_v2 import Candle

    t0 = datetime(2026, 1, 5)
    mk = lambda i, c=100.0: Candle(timestamp=t0 + timedelta(hours=i), open=c, high=c + 1, low=c - 1, close=c,
                                   volume=1.0, index=i)
    own = [mk(0, 99.0), mk(1), mk(2)]                              # own[0] may be a partial first bar
    fwd = [mk(0), mk(1), mk(2), mk(3), mk(4)]
    assert [c.timestamp for c in sw.extend_with("H1", own, fwd)] == [t0 + timedelta(hours=i) for i in range(5)]
    with pytest.raises(ValueError, match="differs"):
        sw.extend_with("H1", own, [mk(0), mk(1, 101.0), mk(3)])
    assert len(sw.extend_with("H1", own, [mk(1, 101.0), mk(2), mk(3)])) == 4   # forward[0] may be partial
    with pytest.raises(ValueError, match="gap"):
        sw.extend_with("H1", own, [mk(3), mk(4)])
    assert sw.extend_with("H1", [], fwd) == []


def test_daily_bars_get_a_one_bar_embargo_and_wall_clock_horizons(engines_daily_d1, tmp_path):
    sw.walk_stack(tmp_path, engines_daily_d1, "XAUUSD")
    out = tmp_path / sw.OUT_DIR
    metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    fp = json.loads((out / "population_fingerprint.json").read_text(encoding="utf-8"))
    assert metrics["D1"]["split_manifest"]["embargo_bars"] == 1
    assert metrics["M15"]["split_manifest"]["embargo_bars"] == 96
    assert fp["timeframes"]["D1"]["horizons"] == [1, 2, 5]
    assert not fp["timeframes"]["D1"]["walk_drops"]               # 1, 2 and 5 days fit a 64-bar series


def test_the_bh_family_is_pooled_across_the_five_timeframes(engines, tmp_path):
    sw.walk_stack(tmp_path, engines, "XAUUSD")
    out = tmp_path / sw.OUT_DIR
    fp = json.loads((out / "population_fingerprint.json").read_text(encoding="utf-8"))
    metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert fp["bh_family"]["scope"] == "pooled_across_stack"
    assert {metrics[tf]["family_scope"] for tf in STACK} == {f"stack_pooled:{fp['bh_family']['size']}"}


def test_every_timeframe_is_walked_and_outputs_are_written(engines, tmp_path):
    res = sw.walk_stack(tmp_path, engines, "XAUUSD")
    assert res["contract_id_draft"] == sw.CONTRACT_ID_DRAFT
    assert set(res["units"]) == set(STACK) and all(n == 1 for n in res["units"].values())
    out = tmp_path / sw.OUT_DIR
    assert {p.name for p in out.iterdir()} == {"rows.csv", "metrics.json", "population_fingerprint.json", "engines.json"}
    fp = json.loads((out / "population_fingerprint.json").read_text(encoding="utf-8"))
    assert fp["economic_claims_allowed"] is False and set(fp["timeframes"]) == set(STACK)
    rows = (out / "rows.csv").read_text(encoding="utf-8").splitlines()
    assert rows and "timeframe" in rows[0].split(",")


def test_a_partial_stack_is_refused(engines, tmp_path):
    engines.pop("W1")
    with pytest.raises(ValueError, match="W1"):
        sw.walk_stack(tmp_path, engines, "XAUUSD")


def test_other_instruments_are_refused_the_measured_cost_model_is_xauusd_only(engines, tmp_path):
    with pytest.raises(ValueError, match="XAUUSD only"):
        sw.walk_stack(tmp_path, engines, "EURUSD")


def test_a_no_sweep_timeframe_is_walked_as_present_with_zero_units(engines, tmp_path):
    engines["W1"] = {**engines["W1"], "events_path": None, "status": "NO_SWEEP_IN_HISTORY"}
    res = sw.walk_stack(tmp_path, engines, "XAUUSD")
    assert res["units"]["W1"] == 0 and res["units"]["M15"] == 1
    fp = json.loads((tmp_path / sw.OUT_DIR / "population_fingerprint.json").read_text(encoding="utf-8"))
    assert fp["timeframes"]["W1"]["status"] == "NO_SWEEP_IN_HISTORY" and fp["timeframes"]["W1"]["events_sha256"] is None
    eng = json.loads((tmp_path / sw.OUT_DIR / "engines.json").read_text(encoding="utf-8"))
    assert eng["W1"]["status"] == "NO_SWEEP_IN_HISTORY"
