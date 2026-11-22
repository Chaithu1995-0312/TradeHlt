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


@pytest.fixture
def engines(tmp_path):
    s = synthetic_bars(seed=3, bars=700, start="2026-01-05")
    frame = s.frame.copy()
    stamps = [t.strftime("%Y-%m-%dT%H:%M:%S") for t in frame["timestamp"]]
    frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    out = {}
    for tf in STACK:
        d = tmp_path / tf
        d.mkdir()
        bars = d / "bars.csv"                                    # under the pytest tmp tree: clock-declared
        frame.to_csv(bars, index=False)
        events = d / "XAUUSD_events.jsonl"
        evs = [{"event": "SWEEP", "direction": "BULLISH_LONG", "timestamp": stamps[100]},
               {"event": "STATE_TRANSITION", "state_to": "DISPLACEMENT", "timestamp": stamps[104],
                "metadata": {"atr": 1.5}}]
        events.write_text("\n".join(json.dumps(e) for e in evs), encoding="utf-8")
        out[tf] = {"bars_path": str(bars), "events_path": str(events)}
    return out


def test_every_timeframe_is_walked_and_outputs_are_written(engines, tmp_path):
    res = sw.walk_stack(tmp_path, engines, "XAUUSD")
    assert res["contract_id_draft"] == sw.CONTRACT_ID_DRAFT
    assert set(res["units"]) == set(STACK) and all(n == 1 for n in res["units"].values())
    out = tmp_path / sw.OUT_DIR
    assert {p.name for p in out.iterdir()} == {"rows.csv", "metrics.json", "population_fingerprint.json"}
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
