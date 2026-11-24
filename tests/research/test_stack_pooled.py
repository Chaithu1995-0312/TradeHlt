"""research.study.stack_pooled: option-B guards (synthetic data only).

Fake COMPLETED stack runs (manifest + engines.json over synthetic bars and hand-written events) check the
contract mechanics: window rows only, no overlapping train windows, a one-day gap, a freeze that is never
rewritten, exactly one holdout claim on the reserved window, and a hash check on the frozen train rows.
V2: higher-timeframe bars are `research.resample` projections of the run's M15 bars (as in a real stack
run), train rows walk on into later train bars, never past the day before the holdout."""
from __future__ import annotations

import json
from datetime import date

import pandas as pd
import pytest

from research.study import stack_pooled as sp
from research.study import synthetic_bars
from research.study.timeframe_stack import STACK

ACTIVE = "v-test"


def _frame(bars=700):
    f = synthetic_bars(seed=3, bars=bars, start="2026-01-05").frame.copy()
    f["timestamp"] = pd.to_datetime(f["timestamp"])
    return f


def _run(root, name, start, end, sha="c0ffee", frame=None, m15_sweep=100):
    """One fake run. `frame` = this run's M15 bars (default: the full 700-bar series)."""
    from features.market_calendar import calendar_for_instrument
    from research.resample import resample
    from runtime.backtest_v2 import CandleLoader

    frame = _frame() if frame is None else frame
    d = root / name
    engines = {}
    (d / "M15").mkdir(parents=True)
    m15_path = d / "M15" / "bars.csv"
    out = frame[["timestamp", "open", "high", "low", "close", "volume"]].copy()
    out["timestamp"] = out["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    out.to_csv(m15_path, index=False)
    m15 = list(CandleLoader(str(m15_path), "XAUUSD", timeframe="M15").stream())
    cal = calendar_for_instrument("XAUUSD")
    for tf in STACK:
        if tf == "M15":
            path, series, k = m15_path, m15, m15_sweep
        else:
            series = resample(m15, tf, cal)
            (d / tf).mkdir(parents=True)
            path = d / tf / "bars.csv"
            pd.DataFrame({"timestamp": [c.timestamp.strftime("%Y-%m-%d %H:%M:%S") for c in series],
                          "open": [c.open for c in series], "high": [c.high for c in series],
                          "low": [c.low for c in series], "close": [c.close for c in series],
                          "volume": [c.volume for c in series]}).to_csv(path, index=False)
            k = len(series) // 3
        if len(series) < 6:
            engines[tf] = {"bars_path": str(path), "events_path": None, "status": "NO_SWEEP_IN_HISTORY"}
            continue
        stamps = [c.timestamp.strftime("%Y-%m-%dT%H:%M:%S") for c in series]
        ev = d / tf / "XAUUSD_events.jsonl"
        ev.write_text("\n".join(json.dumps(e) for e in [
            {"event": "SWEEP", "direction": "BULLISH_LONG", "timestamp": stamps[k]},
            {"event": "STATE_TRANSITION", "state_to": "DISPLACEMENT", "timestamp": stamps[k + 1],
             "metadata": {"atr": 1.5}}]), encoding="utf-8")
        engines[tf] = {"bars_path": str(path), "events_path": str(ev)}
    (d / "entry_walk").mkdir()
    (d / "entry_walk" / "engines.json").write_text(json.dumps(engines), encoding="utf-8")
    (d / "study_manifest.json").write_text(json.dumps({
        "status": "COMPLETED", "run_id": name, "study": {"study_id": "timeframe_stack"},
        "source": {"sha256": sha, "window": {"start": start, "end": end}},
        "provenance": {"ACTIVE_VERSION": ACTIVE}}), encoding="utf-8")
    return d


@pytest.fixture
def train(tmp_path):
    # the M15 event lands on 2026-01-06 (bar 100 of an M15 series from 2026-01-05): inside the first window only
    return [_run(tmp_path, "r1", "2026-01-05", "2026-01-07"), _run(tmp_path, "r2", "2026-01-08", "2026-01-09")]


def test_freeze_pools_window_rows_and_reserves_the_holdout(train, tmp_path):
    res = sp.freeze_train(train, date(2026, 1, 11), date(2026, 1, 12), "XAUUSD", claim_root=tmp_path / "claims")
    fz = res["freeze"]
    assert fz["contract_id"] == "MC-STATEENTRY-STACK-XAUUSD-V2"
    assert fz["phase"] == "TRAIN_FROZEN" and fz["holdout_window"] == {"start": "2026-01-11", "end": "2026-01-12"}
    assert fz["train_rows"]["M15"] > 0                          # rows from r1's window; r2 holds none
    assert fz["walk_rule"]["train_cutoff_utc_date"] == "2026-01-10"
    assert fz["walk_rule"]["horizons"]["D1"] == [1, 2, 5]
    assert [r["run_id"] for r in fz["train_runs"]] == ["r1", "r2"]
    with pytest.raises(sp.PooledContractError, match="already frozen"):
        sp.freeze_train(train, date(2026, 1, 11), date(2026, 1, 12), "XAUUSD", claim_root=tmp_path / "claims")


def test_train_rows_walk_into_later_train_bars_and_stop_before_the_holdout(tmp_path):
    full = _frame()
    ts = full["timestamp"]
    r1 = full[ts < "2026-01-08"]                                   # window file ends at the window end
    r2 = full[ts >= "2026-01-07 03:30"]                            # next run: warmup reaches back into r1
    last = len(r1) - 10                                            # an M15 entry 10 bars before r1 ends
    runs = [_run(tmp_path, "a", "2026-01-05", "2026-01-07", frame=r1, m15_sweep=last - 1),
            _run(tmp_path, "b", "2026-01-08", "2026-01-10", frame=r2)]
    files = [r / "entry_walk" / "engines.json" for r in runs]
    alone = sp.load_window_rows(files[0], date(2026, 1, 5), date(2026, 1, 7), "XAUUSD")["M15"][0]
    fwd = sp.forward_candles(files, "XAUUSD", date(2026, 1, 12))
    walked = sp.load_window_rows(files[0], date(2026, 1, 5), date(2026, 1, 7), "XAUUSD", forward=fwd)["M15"][0]
    assert max(r["horizon"] for r in alone) < 16                    # only 9 own bars after the entry
    assert max(r["horizon"] for r in walked) >= 96                  # walks on into run b's bars
    cut = sp.forward_candles(files, "XAUUSD", date(2026, 1, 8))
    capped = sp.load_window_rows(files[0], date(2026, 1, 5), date(2026, 1, 7), "XAUUSD", forward=cut)["M15"][0]
    assert all(r["walk_end_ts"] < "2026-01-09" for r in capped)     # never past the cutoff date
    assert max(r["horizon"] for r in capped) < max(r["horizon"] for r in walked)


def test_train_runs_that_disagree_on_a_bar_are_refused(tmp_path):
    other = _frame()
    other.loc[300, "close"] = other.loc[300, "close"] + 1.0
    runs = [_run(tmp_path, "a", "2026-01-05", "2026-01-06"), _run(tmp_path, "b", "2026-01-07", "2026-01-08", frame=other)]
    with pytest.raises(sp.PooledContractError, match="disagree"):
        sp.forward_candles([r / "entry_walk" / "engines.json" for r in runs], "XAUUSD", date(2026, 1, 12))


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
