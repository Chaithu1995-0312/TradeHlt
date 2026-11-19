"""research.study.backtest: BacktestRunner over a study source (synthetic data only, per owner ruling).

The CORPUS branch is exercised on a synthetic corpus file written into the pytest tmp tree (which
tests/conftest.py declares `constructed_utc`), so the real derive_window + sidecar path runs without
reading the repository corpus. The full BacktestRunner run is the slow class (time recorded in
docs/reference/test-class-timings.json)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.study import MANIFEST_NAME, StudySpec, StudySourceError, load_source, run_study, synthetic_bars
from research.study.backtest import backtest_window, run_backtest
from research.study.envelope import StudyRun
from research.study.sources import StudyData

SPEC = StudySpec("backtest_harness_test", workflow="W4", title="harness test")


class _Cfg:
    """The three BacktestConfig fields the window cut reads."""
    def __init__(self, warmup=40, htf=16, basis="count"):
        self.warmup_candles, self.htf_candles_per_range, self.htf_clock_basis = warmup, htf, basis


def _corpus_data(tmp_path: Path, start: str, end: str) -> StudyData:
    syn = synthetic_bars(seed=2, bars=2000, start="2026-01-05")
    frame = syn.frame.copy()
    frame["timestamp"] = frame["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    parent = tmp_path / "SYNTHPARENT_M15.csv"
    frame.to_csv(parent, index=False)
    ident = {"kind": "CORPUS", "spec": f"corpus:{parent.name}@{start}..{end}", "path": str(parent),
             "window": {"start": start, "end": end}}
    return StudyData(syn.frame, "XAUUSD", "M15", syn.calendar, ident)


class TestBacktestWindow:
    def test_corpus_window_pulls_back_warmup_and_writes_sidecar(self, tmp_path):
        data = _corpus_data(tmp_path, "2026-01-10", "2026-01-20")
        run = StudyRun(SPEC, tmp_path / "run", "r1")
        win = backtest_window(run, data, _Cfg(warmup=40, htf=16, basis="count"))
        path = Path(win["path"])
        assert path.parent == (tmp_path / "run" / "inputs") and path.with_suffix(".parent.json").exists()
        assert win["warmup_bars"] >= 40 and win["first_utc"] < "2026-01-10" <= win["last_utc"][:10] <= "2026-01-20"
        assert {"inputs/" + path.name, "inputs/" + path.with_suffix(".parent.json").name} <= set(run._artifacts)
        meta = json.loads(path.with_suffix(".parent.json").read_text(encoding="utf-8"))
        assert meta["derived_from"]["corpus_sha256"] == win["parent_sha256"]

    def test_window_outside_the_corpus_is_a_source_error(self, tmp_path):
        data = _corpus_data(tmp_path, "2027-01-01", "2027-01-31")
        with pytest.raises(StudySourceError):
            backtest_window(StudyRun(SPEC, tmp_path / "run", "r1"), data, _Cfg())

    def test_synthetic_source_is_written_as_a_csv(self, tmp_path):
        run = StudyRun(SPEC, tmp_path / "run", "r1")
        win = backtest_window(run, synthetic_bars(seed=1, bars=50), _Cfg())
        assert win["kind"] == "SYNTHETIC" and win["rows"] == 50 and Path(win["path"]).name.startswith("SYNTH_")


class TestSyntheticOnlyInTests:
    def test_refused_outside_pytest(self, monkeypatch):
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        with pytest.raises(StudySourceError, match="synthetic bars are for tests"):
            load_source("synthetic:seed=1,bars=10")

    def test_accepted_under_pytest(self):
        assert load_source("synthetic:seed=1,bars=10").identity["kind"] == "SYNTHETIC"


@pytest.mark.slow
class TestRunBacktestOnSynthetic:
    def test_runner_completes_and_manifest_records_config(self, tmp_path):
        from runtime.backtest_v2 import BacktestConfig

        def body(run, data, args):
            cfg = BacktestConfig.from_prod_config(instrument="XAUUSD", pip_size=0.01, scorer_mode="calibrated",
                                                  allow_router_crt_config=False, strategy_id="")
            metrics, _runner, window = run_backtest(run, data, cfg)
            return {"rows": window["rows"], "has_metrics": metrics is not None}

        assert run_study(SPEC, body, ["--source", "synthetic:seed=5,bars=900", "--out", str(tmp_path)]) == 0
        m = json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert m["status"] == "COMPLETED" and m["summary"] == {"rows": 900, "has_metrics": True}
        bt = m["notes"]["backtests"][0]
        assert bt["instrument"] == "XAUUSD" and bt["pinned"] is False and bt["config_version"] == bt["active_version"]
