"""research.study.stack_pooled: option-B guards (synthetic data only).

Fake COMPLETED stack runs (manifest + engines.json over synthetic bars and hand-written events) check the
contract mechanics: window rows only, no overlapping train windows, a one-day gap, a freeze that is never
rewritten, exactly one holdout claim on the reserved window, and a hash check on the frozen train rows."""
from __future__ import annotations

import json
from datetime import date

import pytest

from research.study import stack_pooled as sp
from research.study import synthetic_bars
from research.study.timeframe_stack import STACK

ACTIVE = "v-test"


def _run(root, name, start, end, sweep_at=100, disp_at=104, sha="c0ffee"):
    frame = synthetic_bars(seed=3, bars=700, start="2026-01-05").frame.copy()
    stamps = [t.strftime("%Y-%m-%dT%H:%M:%S") for t in frame["timestamp"]]
    frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    d = root / name
    engines = {}
    for tf in STACK:
        (d / tf).mkdir(parents=True)
        bars = d / tf / "bars.csv"
        frame.to_csv(bars, index=False)
        ev = d / tf / "XAUUSD_events.jsonl"
        ev.write_text("\n".join(json.dumps(e) for e in [
            {"event": "SWEEP", "direction": "BULLISH_LONG", "timestamp": stamps[sweep_at]},
            {"event": "STATE_TRANSITION", "state_to": "DISPLACEMENT", "timestamp": stamps[disp_at],
             "metadata": {"atr": 1.5}}]), encoding="utf-8")
        engines[tf] = {"bars_path": str(bars), "events_path": str(ev)}
    (d / "entry_walk").mkdir()
    (d / "entry_walk" / "engines.json").write_text(json.dumps(engines), encoding="utf-8")
    (d / "study_manifest.json").write_text(json.dumps({
        "status": "COMPLETED", "run_id": name, "study": {"study_id": "timeframe_stack"},
        "source": {"sha256": sha, "window": {"start": start, "end": end}},
        "provenance": {"ACTIVE_VERSION": ACTIVE}}), encoding="utf-8")
    return d


@pytest.fixture
def train(tmp_path):
    # the event lands on 2026-01-06 (bar 100 of an M15 series from 2026-01-05): inside the first window only
    return [_run(tmp_path, "r1", "2026-01-05", "2026-01-07"), _run(tmp_path, "r2", "2026-01-08", "2026-01-09")]


def test_freeze_pools_window_rows_and_reserves_the_holdout(train, tmp_path):
    res = sp.freeze_train(train, date(2026, 1, 11), date(2026, 1, 12), "XAUUSD", claim_root=tmp_path / "claims")
    fz = res["freeze"]
    assert fz["phase"] == "TRAIN_FROZEN" and fz["holdout_window"] == {"start": "2026-01-11", "end": "2026-01-12"}
    assert all(n > 0 for n in fz["train_rows"].values())       # rows from r1's window; r2 holds none
    assert [r["run_id"] for r in fz["train_runs"]] == ["r1", "r2"]
    with pytest.raises(sp.PooledContractError, match="already frozen"):
        sp.freeze_train(train, date(2026, 1, 11), date(2026, 1, 12), "XAUUSD", claim_root=tmp_path / "claims")


def test_overlapping_train_windows_are_refused(tmp_path):
    runs = [_run(tmp_path, "a", "2026-01-05", "2026-01-08"), _run(tmp_path, "b", "2026-01-08", "2026-01-09")]
    with pytest.raises(sp.PooledContractError, match="overlap"):
        sp.freeze_train(runs, date(2026, 1, 12), date(2026, 1, 13), "XAUUSD", claim_root=tmp_path / "c")


def test_train_runs_on_different_corpora_are_refused(tmp_path):
    runs = [_run(tmp_path, "a", "2026-01-05", "2026-01-06"), _run(tmp_path, "b", "2026-01-07", "2026-01-08", sha="other")]
    with pytest.raises(sp.PooledContractError, match="corpus_sha256"):
        sp.freeze_train(runs, date(2026, 1, 12), date(2026, 1, 13), "XAUUSD", claim_root=tmp_path / "c")


def test_a_holdout_without_a_full_day_gap_is_refused(train, tmp_path):
    with pytest.raises(sp.PooledContractError, match="one full day"):
        sp.freeze_train(train, date(2026, 1, 10), date(2026, 1, 12), "XAUUSD", claim_root=tmp_path / "c")


def test_the_holdout_is_claimed_once_and_only_on_the_reserved_window(train, tmp_path):
    root = tmp_path / "claims"
    with pytest.raises(sp.PooledContractError, match="no train freeze"):
        sp.claim_holdout(date(2026, 1, 11), date(2026, 1, 12), "h0", claim_root=root)
    sp.freeze_train(train, date(2026, 1, 11), date(2026, 1, 12), "XAUUSD", claim_root=root)
    with pytest.raises(sp.PooledContractError, match="not the reserved"):
        sp.claim_holdout(date(2026, 1, 11), date(2026, 1, 13), "h1", claim_root=root)
    sp.claim_holdout(date(2026, 1, 11), date(2026, 1, 12), "h2", claim_root=root)
    with pytest.raises(sp.PooledContractError, match="already spent"):
        sp.claim_holdout(date(2026, 1, 11), date(2026, 1, 12), "h3", claim_root=root)


def test_holdout_evaluation_checks_the_frozen_train_rows(train, tmp_path):
    fz = sp.freeze_train(train, date(2026, 1, 11), date(2026, 1, 12), "XAUUSD", claim_root=tmp_path / "c")["freeze"]
    hold = _run(tmp_path, "h", "2026-01-11", "2026-01-12")
    res = sp.evaluate_holdout(fz, hold / "entry_walk" / "engines.json", "XAUUSD")
    assert set(res["verdicts"]) == set(STACK) and set(res["holdout_rows"]) == set(STACK)
    fz["train_rows_sha256"] = "0" * 64
    with pytest.raises(sp.PooledContractError, match="no longer match"):
        sp.evaluate_holdout(fz, hold / "entry_walk" / "engines.json", "XAUUSD")
