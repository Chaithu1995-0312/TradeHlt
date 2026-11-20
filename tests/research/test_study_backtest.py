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


class TestLegacyBacktestScriptAdapter:
    """run_legacy_backtest_script: the envelope owns the data, the script's own logic runs unchanged."""

    def _run(self, tmp_path, legacy_main, extra=(), **kw):
        from research.study.backtest import run_legacy_backtest_script
        argv = ["--source", "synthetic:seed=3,bars=120", "--out", str(tmp_path / "run"), "--instrument", "XAUUSD",
                *extra]
        return run_legacy_backtest_script(SPEC, legacy_main, argv, **kw)

    def test_script_receives_window_csv_instrument_and_its_own_args(self, tmp_path):
        seen = {}

        def legacy(argv):
            seen["argv"] = list(argv)
            out = Path(argv[argv.index("--output-dir") + 1])
            (out / "trades.csv").write_text("a,b\n1,2\n", encoding="utf-8")
            return 0

        assert self._run(tmp_path, legacy, ["--variants", "V1,V2"], output_flag="--output-dir") == 0
        argv = seen["argv"]
        assert argv[:2] == ["--variants", "V1,V2"]
        csv = Path(argv[argv.index("--csv") + 1])
        assert csv.exists() and csv.parent == tmp_path / "run" / "inputs"
        assert argv[argv.index("--instrument") + 1] == "XAUUSD"
        man = json.loads((tmp_path / "run" / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert man["status"] == "COMPLETED" and man["summary"]["instrument"] == "XAUUSD"
        assert any(a["path"] == "backtest/trades.csv" and a["sha256"] for a in man["artifacts"])
        assert man["notes"]["backtests"][0]["legacy_argv"] == ["--variants", "V1,V2"]

    def test_nonzero_return_marks_the_run_failed(self, tmp_path):
        with pytest.raises(RuntimeError, match="returned 3"):
            self._run(tmp_path, lambda argv: 3)
        man = json.loads((tmp_path / "run" / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert man["status"] == "FAILED"

    def test_script_owned_out_flag_is_not_swallowed(self, tmp_path):
        seen = {}

        def legacy(argv):
            seen["argv"] = list(argv)
            return 0

        from research.study.backtest import run_legacy_backtest_script
        argv = ["--source", "synthetic:seed=3,bars=120", "--run-dir", str(tmp_path / "run"), "--out", "x.json",
                "--instrument", "XAUUSD"]
        run_legacy_backtest_script(SPEC, legacy, argv, run_dir_flag="--run-dir")
        assert seen["argv"][:2] == ["--out", "x.json"] and (tmp_path / "run" / MANIFEST_NAME).exists()

    def test_missing_source_is_refused(self):
        from research.study.backtest import run_legacy_backtest_script
        with pytest.raises(SystemExit):
            run_legacy_backtest_script(SPEC, lambda argv: 0, ["--instrument", "XAUUSD"])


class TestSpinePin:
    """ProductionSpineSource reads the envelope's window while pinned, and fails closed otherwise."""

    def test_pinned_window_is_used_and_other_instruments_fail_closed(self):
        from research.adapters.spine_signal_source import ProductionSpineSource, pinned_spine_csv

        src = ProductionSpineSource(config_path="not-read-while-pinned.json")
        with pinned_spine_csv({"XAUUSD": "window.csv"}):
            assert src._resolve_csv("XAUUSD") == "window.csv"
            with pytest.raises(KeyError, match="no pinned window for 'BNBUSDT'"):
                src._resolve_csv("BNBUSDT")

    def test_pin_ends_with_the_block(self):
        from research.adapters.spine_signal_source import ProductionSpineSource, pinned_spine_csv

        src = ProductionSpineSource(config_path="not-read-while-pinned.json")
        with pinned_spine_csv({"XAUUSD": "window.csv"}):
            pass
        with pytest.raises(FileNotFoundError):          # back to the config's universe resolution
            src._resolve_csv("XAUUSD")

    def test_adapter_pins_the_window_and_passes_instruments_and_output_file(self, tmp_path):
        from research.adapters.spine_signal_source import ProductionSpineSource
        from research.study.backtest import run_legacy_backtest_script

        seen = {}

        def legacy(argv):
            seen["argv"] = list(argv)
            seen["csv"] = ProductionSpineSource(config_path="x.json")._resolve_csv("XAUUSD")
            Path(argv[argv.index("--out") + 1]).write_text("{}", encoding="utf-8")
            return 0

        argv = ["--source", "synthetic:seed=3,bars=120", "--run-dir", str(tmp_path / "run"), "--instrument", "XAUUSD",
                "--label", "x"]
        assert run_legacy_backtest_script(SPEC, legacy, argv, csv_flag=None, instrument_flag=None, pin_spine=True,
                                          instruments_flag="--instruments", output_flag="--out",
                                          output_name="report.json", run_dir_flag="--run-dir") == 0
        a = seen["argv"]
        assert a[:2] == ["--label", "x"] and a[a.index("--instruments") + 1] == "XAUUSD"
        assert "--csv" not in a and Path(a[a.index("--out") + 1]) == tmp_path / "run" / "backtest" / "report.json"
        assert Path(seen["csv"]).parent == tmp_path / "run" / "inputs"
        man = json.loads((tmp_path / "run" / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert any(x["path"] == "backtest/report.json" and x["sha256"] for x in man["artifacts"])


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


class TestStrictCorpusWindow:
    """strict_corpus=True: the window sits under a data/ root with a {SYMBOL}_{TF}.csv name (corpus_store.load admission)."""

    def test_window_is_written_under_data_with_a_conforming_name(self, tmp_path, monkeypatch):
        import research.study.backtest as bt

        monkeypatch.setattr(bt, "STRICT_WINDOW_ROOT", tmp_path / "data" / "study_windows")
        data = _corpus_data(tmp_path, "2026-01-10", "2026-01-20")
        run = StudyRun(SPEC, tmp_path / "run", "r9")
        win = backtest_window(run, data, _Cfg(warmup=40, htf=16, basis="count"), strict_corpus=True)
        path = Path(win["path"])
        assert path == tmp_path / "data" / "study_windows" / SPEC.study_id / "r9" / "XAUUSD_M15.csv"
        assert path.exists() and path.with_suffix(".parent.json").exists()
        assert "data" in {p.lower() for p in path.parts}
        assert not (tmp_path / "run" / "inputs").exists() or not list((tmp_path / "run" / "inputs").glob("*.csv"))
        meta = json.loads(path.with_suffix(".parent.json").read_text(encoding="utf-8"))
        assert meta["derived_corpus_sha256"] == win["sha256"]
