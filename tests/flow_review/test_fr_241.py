"""FR-241: concurrent pipeline contexts retain their own session configuration."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread

import pandas as pd
import pytest

from features import session_classifier as sc
from features.feature_pipeline import FeaturePipeline
from features.market_calendar import UTC_CALENDAR


def _pipeline(windows):
    # Isolate the real compute_context stage; indicators and OHLCV are unrelated.
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline.df = pd.DataFrame({
        "timestamp": pd.to_datetime(["2026-10-26T13:00:00Z"]),
    })
    pipeline.calendar = UTC_CALENDAR
    pipeline._fp_cfg = {"session_windows_utc": windows}
    return pipeline


def _wait(event):
    assert event.wait(10), "FR-241 synchronization timed out"


@pytest.mark.parametrize("interleaving", ["overwrite", "clear"])
def test_concurrent_context_uses_its_own_config(monkeypatch, interleaving):
    a = _pipeline({"ASIA": [0, 2], "LONDON": [3, 5], "NEWYORK": [6, 8]})
    b = _pipeline({"ASIA": [0, 2], "LONDON": [12, 15], "NEWYORK": [18, 20]})
    expected_a = sc.classify_session_feature(13, a._fp_cfg)
    expected_b = sc.classify_session_feature(13, b._fp_cfg)
    # Sequential control verifies the fixtures before forcing either interleaving.
    a.compute_context()
    b.compute_context()
    assert int(a.df["session"].iloc[0]) == expected_a
    assert int(b.df["session"].iloc[0]) == expected_b

    a_entered, b_entered, a_done, b_done = Event(), Event(), Event(), Event()
    original = sc.classify_session_feature_series

    def controlled_classifier(hours, cfg=None):
        if current_thread().name.endswith("_0"):
            a_entered.set()
            _wait(b_entered if interleaving == "overwrite" else b_done)
        else:
            b_entered.set()
            if interleaving == "overwrite":
                _wait(a_done)
        # Also runs against the original one-argument implementation for red proof.
        return original(hours) if cfg is None else original(hours, cfg=cfg)

    def run_a():
        try:
            a.compute_context()
        finally:
            a_done.set()

    def run_b():
        _wait(a_entered)
        try:
            b.compute_context()
        finally:
            b_done.set()

    monkeypatch.setattr(sc, "classify_session_feature_series", controlled_classifier)
    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="fr241") as executor:
        future_a = executor.submit(run_a)
        _wait(a_entered)
        future_b = executor.submit(run_b)
        future_a.result(timeout=15)
        future_b.result(timeout=15)

    assert int(a.df["session"].iloc[0]) == expected_a
    assert int(b.df["session"].iloc[0]) == expected_b
