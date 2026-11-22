"""research.study.stack_engine: the engine run on each timeframe of the stack (synthetic data only).

Fast classes check the declared knob sets and the bars-file lineage; the slow class runs the real
BacktestRunner on one projected timeframe and checks the run-scoped outputs."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import pytest

from config_layer.crt_engine_v2 import Candle
from research.study import synthetic_bars
from research.study import stack_engine as se
from research.study import timeframe_stack as ts

warnings.filterwarnings("ignore")


@pytest.fixture(scope="module")
def synth_csv(tmp_path_factory):
    """Synthetic M15 window written under the pytest tmp tree (clock-declared by tests/conftest.py)."""
    s = synthetic_bars(seed=3, bars=2500, start="2026-01-05")
    frame = s.frame.copy()
    frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    path = tmp_path_factory.mktemp("stack_engine") / "XAUUSD_M15.csv"
    frame.to_csv(path, index=False)
    return path, s


class TestDeclaredKnobs:
    def test_every_timeframe_has_a_knob_set_and_the_parent_chain_is_the_plan_chain(self):
        assert set(se.TF_KNOBS) == set(ts.STACK)
        assert se.PARENT_TF == {"M15": "H4", "H1": "H4", "H4": "D1", "D1": "W1", "W1": "W1"}
        for tf in ts.STACK:
            if tf != "M15":
                assert se.TF_KNOBS[tf]["parent_crt.timeframe"] == se.PARENT_TF[tf]

    def test_m15_runs_the_active_version_unchanged(self):
        from config_layer.production_config import get_prod_section

        assert se.TF_KNOBS["M15"] == {}
        assert get_prod_section("parent_crt")["timeframe"] == se.PARENT_TF["M15"]

    def test_overrides_never_touch_params_and_name_the_trace_dir(self, tmp_path):
        for tf in ts.STACK:
            over = se.overrides_for(tf, tmp_path / tf)
            assert not any(k.split(".")[0] == "params" for k in over)
            assert over["layer_trace.output_dir"] == str(tmp_path / tf)

    def test_d1_w1_warmup_is_derived_from_their_own_feature_windows(self, tmp_path):
        from features.feature_pipeline import required_warmup_rows
        for tf in ("D1", "W1"):
            over = se.overrides_for(tf, tmp_path)
            assert over["backtest.warmup_candles"] == required_warmup_rows(ts.feature_cfg(tf))
        assert "backtest.warmup_candles" not in se.overrides_for("H1", tmp_path)

    def test_every_override_key_exists_in_the_active_version(self, tmp_path):
        """config_overrides adds no key: loading the active version with each timeframe's set must not raise."""
        import config_layer.production_config as pc
        version = pc.get_active_version()
        for tf in ts.STACK:
            with pc.config_overrides(version, se.overrides_for(tf, tmp_path)):
                pc.get_prod_section("backtest")


class TestBarsFileLineage:
    def test_bars_file_names_the_parent_and_loads_back_to_the_same_bars(self, synth_csv, tmp_path):
        from data_ingestion.corpus_store import load
        from runtime.backtest_v2 import CandleLoader
        parent, s = synth_csv
        frame = s.frame.iloc[:200].copy()
        path = se.write_tf_bars(tmp_path, "H1", frame, parent, "XAUUSD")
        meta = json.loads(path.with_suffix(".parent.json").read_text(encoding="utf-8"))
        assert Path(meta["derived_from"]["corpus_path"]).name == parent.name
        assert meta["derived_corpus_sha256"] == load(str(path), "XAUUSD", "H1", sequence_check=False).sha256
        got = [c.timestamp for c in CandleLoader(str(path), "XAUUSD", timeframe="H1").stream()]
        assert got == [t.to_pydatetime().replace(tzinfo=None) for t in frame["timestamp"]]

    def test_a_missing_frame_fails_the_whole_run_naming_the_timeframe(self, synth_csv, tmp_path):
        parent, _ = synth_csv
        with pytest.raises(se.StackEngineError, match="W1"):
            se.run_stack_engines(tmp_path, {}, {}, parent, "XAUUSD")


@pytest.mark.slow
class TestEngineOnAProjectedTimeframe:
    def test_h1_engine_runs_and_writes_its_own_trace(self, synth_csv, tmp_path):
        from research.bar_pipeline.htf import build_htf_frame
        parent, s = synth_csv
        candles = [Candle(timestamp=r.timestamp.to_pydatetime(), open=r.open, high=r.high, low=r.low,
                          close=r.close, volume=float(r.volume), index=i) for i, r in enumerate(s.frame.itertuples())]
        frame, _ = build_htf_frame(candles, "H1", s.calendar, cfg=ts.feature_cfg("H1"))
        bars = se.write_tf_bars(tmp_path, "H1", frame, parent, "XAUUSD")
        res = se.run_engine("H1", bars, tmp_path / "H1" / "engine", "XAUUSD")
        assert res["timeframe"] == "H1" and res["bars"] == len(frame)
        assert {"SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "TRADE_OPENED", "journal_trades"} <= set(res["funnel"])
        assert list((tmp_path / "H1" / "engine" / "layer_trace").glob("*.jsonl"))


def test_only_d1_and_w1_may_carry_no_sweep(tmp_path):
    with pytest.raises(se.StackEngineError, match="may carry no sweep"):
        se.run_stack_engines(tmp_path, {}, {}, tmp_path / "x.csv", "XAUUSD", no_sweep=frozenset({"H4"}))
