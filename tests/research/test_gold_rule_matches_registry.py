"""The frozen gold rule has its own code for ATR, yesterday's high and low, and the target. These tests fail if
that code ever differs from the registered FMs (FM-051, 074, 149, 150) or from the wording of FM-245."""
import numpy as np
import pandas as pd
import pytest

import research.asian_continuation as ac
from features.feature_pipeline import FeaturePipeline
from features.registry import load_ontology
from tests.research.test_equation_words import CAL, SPEC, random_feed


class Recorded(ac.AsianContinuation):
    """The locked rule, writing down what it reads on every finished 30-minute candle."""

    def __init__(self):
        super().__init__(SPEC)
        self.rows = []

    def _finish(self):
        opened = self.position
        events = super()._finish()
        bar, day = self._history[-1], self._days.parent_candle
        self.rows.append(dict(timestamp=bar.timestamp, open=bar.open, high=bar.high, low=bar.low, close=bar.close,
                              volume=bar.volume, hour=bar.timestamp.hour,
                              atr=ac.RangeDetector.compute_atr(None, list(self._history), SPEC["exit"]["atr_period"]),
                              day_high=day.high if day else np.nan, day_low=day.low if day else np.nan,
                              position=self.position if self.position is not opened else None))
        return events


@pytest.fixture(scope="module")
def both():
    """The rule's own values beside the feature pipeline's, on the same candles."""
    rule = Recorded()
    for candle in random_feed(1):
        rule.on_candle(candle)
    own = pd.DataFrame(rule.rows)
    frame = own[["timestamp", "open", "high", "low", "close", "volume"]].copy()
    registered = FeaturePipeline(frame, calendar=CAL, timeframe="M30").run()[0]
    merged = registered.merge(own.drop(columns=["open", "high", "low", "close", "volume"]), on="timestamp")
    assert len(merged) == len(registered) > 1000
    return merged


def test_the_pipeline_columns_are_the_registered_words():
    rows = {r["id"]: r for s in load_ontology().values() if isinstance(s, dict)
            for r in s.values() if isinstance(r, dict) and "id" in r}
    assert rows["FM-074"]["impl"] == "feature_pipeline.compute_indicators"
    assert [rows[i]["impl"].rsplit(".", 1)[1] for i in ("FM-149", "FM-150")] == ["pdh_level", "pdl_level"]
    assert rows["FM-245"]["producer"]["qualname"] == "ExecutionEngine.build_trade"


def test_atr_is_fm_074(both):
    np.testing.assert_allclose(both["atr"], both["atr_14_raw"], rtol=1e-9)


def test_hour_is_fm_051(both):
    assert (both["hour"] == both["hour_of_day"]).all()


def test_yesterdays_high_and_low_are_fm_149_and_150(both):
    # FM-256 and FM-257 are the pipeline's distances to these two levels, in ATR.
    high = both["close"] + both["pdh_distance_direct_atr"] * both["atr_14_raw"]
    low = both["close"] - both["pdl_distance_direct_atr"] * both["atr_14_raw"]
    assert high.notna().sum() > 1000 and high.nunique() > 20
    np.testing.assert_allclose(high, both["day_high"], atol=1e-3)
    np.testing.assert_allclose(low, both["day_low"], atol=1e-3)


def test_entry_stop_and_target_come_from_those_values(both):
    opened = both[both["position"].notna()]
    assert len(opened) > 3 and set(p.direction for p in opened["position"]) == {"long", "short"}
    for _, row in opened.iterrows():
        p, side = row["position"], 1 if row["position"].direction == "long" else -1
        stop = row["close"] - side * SPEC["exit"]["stop_atr"] * row["atr_14_raw"]
        multiple = SPEC["exit"]["target_atr"] / SPEC["exit"]["stop_atr"]
        assert (p.entry, p.stop) == pytest.approx((row["close"], stop))
        assert p.target == pytest.approx(p.entry + side * multiple * abs(p.entry - p.stop))      # FM-245, first target
