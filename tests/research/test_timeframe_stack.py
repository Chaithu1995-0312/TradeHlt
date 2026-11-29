"""research.study.timeframe_stack: the five-timeframe set of one window (synthetic data only).

Invariants: M15/H1/H4 use the ACTIVE feature windows; D1/W1 declare their own identity; the
stack is all-or-nothing (a timeframe without a feature row raises StackError naming it)."""
from __future__ import annotations

import warnings

import pytest

from config_layer.crt_engine_v2 import Candle
from research.study import synthetic_bars
from research.study import timeframe_stack as ts

warnings.filterwarnings("ignore")


@pytest.fixture(scope="module")
def synth():
    s = synthetic_bars(seed=3, bars=6500, start="2026-01-05")
    candles = [Candle(timestamp=r.timestamp.to_pydatetime(), open=r.open, high=r.high, low=r.low,
                      close=r.close, volume=float(r.volume), index=i) for i, r in enumerate(s.frame.itertuples())]
    return candles, s.calendar


class TestWindowIdentity:
    def test_active_timeframes_carry_no_override(self):
        for tf in ("M15", "H1", "H4"):
            ident = ts.window_identity(tf)
            assert ident["overrides"] == {} and ident["id"] == f"FW-{tf}-ACTIVE"

    def test_d1_w1_declare_their_own_identity_and_a_smaller_derived_warmup(self):
        from features.feature_pipeline import required_warmup_rows
        active = required_warmup_rows(ts.feature_cfg("M15"))
        for tf in ("D1", "W1"):
            assert ts.window_identity(tf)["id"] == f"FW-{tf}-V1"
            assert required_warmup_rows(ts.feature_cfg(tf)) < active
        assert ts.window_identity("D1")["sha256"] != ts.window_identity("W1")["sha256"]


@pytest.mark.slow          # ~28 s measured 2026-11-20 (three FeaturePipeline runs)
class TestStack:
    def test_the_stack_order_is_the_owner_order(self):
        assert ts.STACK == ("W1", "D1", "H4", "H1", "M15")

    def test_m15_h1_h4_build_with_features(self, synth, monkeypatch):
        candles, cal = synth
        monkeypatch.setattr(ts, "STACK", ("H4", "H1", "M15"))
        frames, stats = ts.build_stack(candles, cal)
        assert set(frames) == {"H4", "H1", "M15"}
        assert all(stats[tf]["rows_with_features"] > 0 and stats[tf]["derived_warmup_rows"] == 78 for tf in frames)
        h1 = frames["H1"]
        assert (h1["available_at"].dt.tz_localize(None) > h1["timestamp"].dt.tz_localize(None)).all()

    def test_d1_starts_at_its_first_sweep_row(self, synth, monkeypatch):
        """F-131 kept: pre-sweep candles_since_sweep stays undefined, D1 warmup runs through the first sweep."""
        candles, cal = synth
        monkeypatch.setattr(ts, "STACK", ("D1",))
        frames, stats = ts.build_stack(candles, cal)
        st = stats["D1"]
        assert st["through_first_sweep"] and st["rows_with_features"] > 0
        assert st["rows_with_features"] <= st["candles"] - st["derived_warmup_rows"]

    def test_a_w1_with_no_sweep_is_present_with_status_no_sweep(self, synth):
        """Owner ruling 2026-11-23: this synthetic window (about 9 W1 bars) has no sweep on W1; W1 stays in
        the stack, bars kept, no feature row, status NO_SWEEP_IN_HISTORY. No timeframe is dropped."""
        candles, cal = synth
        frames, stats = ts.build_stack(candles, cal)
        assert set(frames) == set(ts.STACK)
        assert stats["W1"]["status"] == ts.NO_SWEEP_STATUS and stats["W1"]["rows_with_features"] == 0
        assert stats["W1"]["candles"] > 0
        assert all(stats[tf]["status"] == "OK" for tf in ("H4", "H1", "M15"))

    def test_any_other_missing_feature_row_still_fails_the_whole_stack(self, synth, monkeypatch):
        """Only a D1 / W1 frame with no sweep is carried; H4 without a feature row for any reason fails."""
        import research.bar_pipeline.htf as htf
        candles, cal = synth
        real = htf.build_htf_frame

        def broken(c, tf, calendar, **kw):
            frame, st = real(c, tf, calendar, **kw)
            if tf == "H4":
                frame = frame.drop(columns=["atr_14_raw"])
                st["features"] = f"{ts.NO_SWEEP_STATUS}: pretend"        # even claiming no sweep: H4 may not
            return frame, st

        monkeypatch.setattr(htf, "build_htf_frame", broken)
        with pytest.raises(ts.StackError, match=r"H4"):
            ts.build_stack(candles, cal)

    def test_the_default_pipeline_still_refuses_a_pre_sweep_frame(self, synth):
        """warmup_through_first_sweep is opt-in: without it D1 keeps the pre-sweep refusal."""
        from research.bar_pipeline.htf import build_htf_frame
        candles, cal = synth
        _, st = build_htf_frame(candles, "D1", cal, cfg=ts.feature_cfg("D1"))
        assert str(st["features"]).startswith("FEATURES_UNAVAILABLE")


class TestW1LeadIn:
    def test_a_synthetic_source_has_no_lead_in(self, synth):
        from research.study.sources import StudyData
        from research.study.envelope import StudyRun, StudySpec
        candles, cal = synth
        s = synthetic_bars(seed=3, bars=50)
        run = StudyRun(StudySpec("t", workflow="W4", title="t"), __import__("pathlib").Path("unused"), "r")
        assert ts.lead_in_candles(run, s, object()) is None

    def test_w1_reads_the_longer_history_when_given(self, synth, monkeypatch):
        """W1 is built from w1_candles (not the window candles) and records its lead-in weeks."""
        candles, cal = synth
        seen = {}
        import research.bar_pipeline.htf as htf
        real = htf.build_htf_frame

        def spy(c, tf, calendar, **kw):
            seen[tf] = len(c)
            return real(c, tf, calendar, **kw)

        monkeypatch.setattr(htf, "build_htf_frame", spy)
        monkeypatch.setattr(ts, "STACK", ("W1",))
        _, stats = ts.build_stack(candles[:2000], cal, lead_candles={"W1": candles})   # synthetic W1: no sweep, carried
        assert seen["W1"] == len(candles) and stats["W1"]["status"] == ts.NO_SWEEP_STATUS
        assert stats["W1"]["lead_in_weeks"] == ts.LEAD_IN_WEEKS["W1"] == 78

    def test_d1_reads_its_own_lead_in_and_others_do_not(self, synth, monkeypatch):
        """V4: D1 also gets a longer history (26 weeks); H4/H1/M15 stay on the window candles."""
        candles, cal = synth
        seen = {}
        import research.bar_pipeline.htf as htf
        real = htf.build_htf_frame

        def spy(c, tf, calendar, **kw):
            seen[tf] = len(c)
            return real(c, tf, calendar, **kw)

        monkeypatch.setattr(htf, "build_htf_frame", spy)
        monkeypatch.setattr(ts, "STACK", ("D1", "H4"))
        _, stats = ts.build_stack(candles[:3000], cal, lead_candles={"D1": candles})
        assert seen == {"D1": len(candles), "H4": 3000}
        assert stats["D1"]["lead_in_weeks"] == 26 and stats["H4"]["lead_in_weeks"] == 0
