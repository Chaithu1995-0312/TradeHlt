"""Study envelope (src/research/study): sources, window limit, run manifest. Synthetic data only."""
from __future__ import annotations

import json
from datetime import date

import pandas as pd
import pytest

from research.study import (MANIFEST_NAME, StudySourceError, StudySpec, add_months, check_window,
                            load_corpus, load_source, run_study, synthetic_bars)
from research.study.config import StudyConfigError, study_config

CFG = study_config()


class TestSyntheticSource:
    def test_same_arguments_give_identical_frames(self):
        a = synthetic_bars(seed=3, bars=200)
        b = synthetic_bars(seed=3, bars=200)
        pd.testing.assert_frame_equal(a.frame, b.frame)
        assert a.identity["sha256"] == b.identity["sha256"]

    def test_different_seed_changes_the_bars(self):
        assert synthetic_bars(seed=3, bars=50).identity["sha256"] != synthetic_bars(seed=4, bars=50).identity["sha256"]

    def test_bars_are_valid_ohlcv_on_a_fixed_grid(self):
        f = synthetic_bars(seed=1, bars=300, timeframe="H1").frame
        assert list(f.columns) == ["timestamp", "open", "high", "low", "close", "volume"]
        assert (f["high"] >= f[["open", "close"]].max(axis=1)).all()
        assert (f["low"] <= f[["open", "close"]].min(axis=1)).all()
        assert (f["volume"] > 0).all()
        assert f["timestamp"].diff().dropna().eq(pd.Timedelta(hours=1)).all()
        assert (f["open"].iloc[1:].values == f["close"].iloc[:-1].values).all()

    def test_identity_says_synthetic_and_carries_utc_calendar(self):
        d = synthetic_bars(seed=1, bars=10)
        assert d.identity["kind"] == "SYNTHETIC" and d.instrument == "SYNTHETIC"
        assert "NONE" in d.identity["evidence"]
        assert d.calendar.name == "utc"

    @pytest.mark.parametrize("bars", [0, CFG["synthetic"]["max_bars"] + 1])
    def test_bar_count_outside_limits_is_refused(self, bars):
        with pytest.raises(StudySourceError):
            synthetic_bars(seed=1, bars=bars)

    def test_unknown_timeframe_is_refused(self):
        with pytest.raises(StudySourceError):
            synthetic_bars(seed=1, bars=10, timeframe="M7")

    def test_spec_string_round_trips(self):
        d = load_source("synthetic:seed=9,bars=40,start=2026-02-02,timeframe=M5")
        assert d.identity["bars"] == 40 and d.timeframe == "M5"
        assert d.frame["timestamp"].iloc[0] == pd.Timestamp("2026-02-02", tz="UTC")

    @pytest.mark.parametrize("spec", [
        "synthetic:bars=10", "synthetic:seed=1", "synthetic:seed=x,bars=10",
        "synthetic:seed=1,bars=10,colour=red", "synthetic:", "csv:data/x.csv", "",
    ])
    def test_malformed_specs_are_refused(self, spec):
        with pytest.raises(StudySourceError):
            load_source(spec)


class TestWindowLimit:
    def test_add_months_clamps_month_end(self):
        assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
        assert add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)
        assert add_months(date(2026, 11, 15), 3) == date(2027, 2, 15)

    def test_window_of_exactly_the_limit_is_allowed(self):
        months = CFG["max_window_months"]
        end_exclusive = add_months(date(2026, 1, 1), months)
        check_window(date(2026, 1, 1), date.fromordinal(end_exclusive.toordinal() - 1))

    def test_window_one_day_over_the_limit_is_refused(self):
        months = CFG["max_window_months"]
        end = add_months(date(2026, 1, 1), months)
        with pytest.raises(StudySourceError, match="longer than"):
            check_window(date(2026, 1, 1), date.fromordinal(end.toordinal() + 1))

    def test_reversed_window_is_refused(self):
        with pytest.raises(StudySourceError, match="before it starts"):
            check_window(date(2026, 3, 1), date(2026, 2, 1))

    def test_limit_comes_from_config(self):
        check_window(date(2026, 1, 1), date(2026, 12, 31), cfg={"max_window_months": 12})
        with pytest.raises(StudySourceError):
            check_window(date(2026, 1, 1), date(2026, 2, 15), cfg={"max_window_months": 1})


class TestCorpusSourceRefusals:
    """Every refusal happens before any corpus is read; no real data is touched."""

    def test_malformed_spec(self, tmp_path):
        with pytest.raises(StudySourceError, match="corpus:<data path>"):
            load_corpus("corpus:data/XAUUSD_M15.csv", root=tmp_path)

    def test_over_long_window_refused_before_reading(self, tmp_path):
        with pytest.raises(StudySourceError, match="longer than"):
            load_corpus("corpus:data/XAUUSD_M15.csv@2025-01-01..2025-12-31", root=tmp_path)

    def test_badly_named_file(self, tmp_path):
        with pytest.raises(StudySourceError, match="named <INSTRUMENT>_<TF>.csv"):
            load_corpus("corpus:data/xau_dump.csv@2026-01-01..2026-01-31", root=tmp_path)

    def test_missing_file(self, tmp_path):
        with pytest.raises(StudySourceError, match="does not exist"):
            load_corpus("corpus:data/XAUUSD_M15.csv@2026-01-01..2026-01-31", root=tmp_path)

    def test_file_without_reviewed_clock(self, tmp_path):
        (tmp_path / "data").mkdir()
        (tmp_path / "data" / "SYNTHX_M15.csv").write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")
        with pytest.raises(StudySourceError, match="human-reviewed clock"):
            load_corpus("corpus:data/SYNTHX_M15.csv@2026-01-01..2026-01-31", root=tmp_path)


def _spec(**kw):
    return StudySpec(**{"study_id": "unit_study", "workflow": "W5", "title": "unit", **kw})


class TestRunStudy:
    def test_completed_run_writes_manifest_and_hashes_artifacts(self, tmp_path):
        def body(run, data, args):
            run.write_csv("bars.csv", data.frame.head(5))
            run.write_json("nested/summary.json", {"n": len(data.frame)})
            run.notes["checked"] = True
            return {"rows": len(data.frame)}

        assert run_study(_spec(), body, ["--source", "synthetic:seed=2,bars=30", "--out", str(tmp_path)]) == 0
        m = json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert m["schema"] == "study_manifest.v1" and m["status"] == "COMPLETED"
        assert m["summary"] == {"rows": 30} and m["notes"] == {"checked": True}
        assert m["study"]["workflow"] == "W5" and m["source"]["kind"] == "SYNTHETIC"
        assert {a["path"] for a in m["artifacts"]} == {"bars.csv", "nested/summary.json"}
        assert all(len(a["sha256"]) == 64 for a in m["artifacts"])
        assert {"git_commit", "ACTIVE_VERSION", "config_hash"} <= set(m["provenance"])
        assert m["duration_s"] >= 0 and m["started_utc"] <= m["finished_utc"]

    def test_failed_body_is_recorded_and_re_raised(self, tmp_path):
        def body(run, data, args):
            run.write_text("partial.txt", "half")
            raise RuntimeError("study broke")

        with pytest.raises(RuntimeError, match="study broke"):
            run_study(_spec(), body, ["--source", "synthetic:seed=2,bars=10", "--out", str(tmp_path)])
        m = json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert m["status"] == "FAILED" and m["error"]["type"] == "RuntimeError"
        assert [a["path"] for a in m["artifacts"]] == ["partial.txt"]

    def test_bad_source_fails_visibly_before_the_body_runs(self, tmp_path):
        called = []
        with pytest.raises(StudySourceError):
            run_study(_spec(), lambda *a: called.append(1), ["--source", "synthetic:bars=1", "--out", str(tmp_path)])
        assert not called
        assert json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))["status"] == "FAILED"

    def test_artifact_cannot_escape_the_run_folder(self, tmp_path):
        def body(run, data, args):
            run.write_text("../outside.txt", "x")

        with pytest.raises(ValueError, match="escapes"):
            run_study(_spec(), body, ["--source", "synthetic:seed=1,bars=5", "--out", str(tmp_path / "run")])
        assert not (tmp_path / "outside.txt").exists()

    def test_source_flag_is_required(self, tmp_path):
        with pytest.raises(SystemExit):
            run_study(_spec(), lambda *a: None, ["--out", str(tmp_path)])

    def test_run_id_is_recorded(self, tmp_path):
        run_study(_spec(), lambda *a: None, ["--source", "synthetic:seed=1,bars=5", "--out", str(tmp_path),
                                             "--run-id", "r-001"])
        assert json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))["run_id"] == "r-001"

    @pytest.mark.parametrize("kw", [{"workflow": "W99"}, {"study_id": "bad id"}, {"study_id": ""}])
    def test_invalid_spec_is_refused(self, kw):
        with pytest.raises(ValueError):
            _spec(**kw)


class TestConfig:
    def test_missing_key_raises(self, tmp_path):
        p = tmp_path / "cfg.json"
        p.write_text(json.dumps({"max_window_months": 3}), encoding="utf-8")
        with pytest.raises(StudyConfigError, match="missing required key"):
            study_config(p)

    def test_repo_config_sets_three_month_window(self):
        assert CFG["max_window_months"] == 3
