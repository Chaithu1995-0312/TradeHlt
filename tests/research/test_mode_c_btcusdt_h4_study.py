"""Bounded H4 research admission guards; no price or feature-math oracle."""
import importlib.util
from pathlib import Path
import pandas as pd
import pytest

FILE = Path(__file__).resolve().parents[2] / "scripts/research/mode_c_btcusdt_h4_study.py"
spec = importlib.util.spec_from_file_location("h4_study", FILE)
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)

def frame(freq="4h"):
    return pd.DataFrame({"timestamp": pd.date_range("2026-07-01", "2026-10-09", freq=freq, inclusive="left")})

def test_two_month_window_preserves_prior_context():
    source = frame()
    selected, offset, count = study.select_window(source, study.START, study.END)
    assert count == 366
    assert len(selected) == 450
    assert selected.iloc[84].timestamp == pd.Timestamp("2026-08-09")
    pd.testing.assert_frame_equal(selected, source.iloc[offset:offset + 450])

@pytest.mark.parametrize("start,end,match", [
    ("2026-08-09", study.END, "UTC-aware"),
    ("2026-07-01T00:00:00Z", study.END, "two calendar months"),
    (study.END, study.START, "two calendar months"),
    ("2026-07-02T00:00:00Z", "2026-07-03T00:00:00Z", "warmup context"),
])
def test_invalid_window_fails_closed(start, end, match):
    with pytest.raises(ValueError, match=match):
        study.select_window(frame(), start, end)

def test_m15_data_cannot_be_relabelled_h4():
    with pytest.raises(ValueError, match="actual H4"):
        study.select_window(frame("15min"), study.START, study.END)

def test_different_corpus_rejected_before_output_creation(tmp_path):
    out = tmp_path / "never_created"
    with pytest.raises(ValueError, match="only accepts"):
        study.main(["--csv", str(tmp_path / "other.csv"), "--output", str(out)])
    assert not out.exists()

def test_report_has_static_content_without_javascript(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = dict(start=study.START, end_exclusive=study.END, resolver_occupancy={"RANGE": 366},
                  trades=0, trade_rows=[], event_counts={}, config={}, limitations=["Research only"])
    study.render_report(result, [{"timestamp": "2026-08-09", "resolver_state": "RANGE"}], [], [])
    text = (tmp_path / "mode_c_trace.html").read_text(encoding="utf-8")
    assert "Every H4 resolver state" in text and "RANGE" in text
    assert "<script" not in text and "Actual entry / SL / TP rows" in text


def test_missing_csv_is_valid_only_for_zero_approved_trades():
    assert study.read_trade_rows(None, 0) == []
    with pytest.raises(ValueError, match="nonzero approved"):
        study.read_trade_rows(None, 1)

def test_trade_rows_are_read_verbatim(tmp_path):
    path = tmp_path / "trades.csv"
    path.write_text("entry,sl,tp1,tp2\n100,95,105,110\n", encoding="utf-8")
    assert study.read_trade_rows(path, 1) == [
        {"entry": "100", "sl": "95", "tp1": "105", "tp2": "110"}
    ]

def test_verbatim_window_cache_has_exact_source_rows_and_bound_lineage(tmp_path):
    from types import SimpleNamespace
    raw = b"timestamp,open,high,low,close,volume\r\na,1,2,0,1,3\r\nb,1,2,0,1,3\r\nc,1,2,0,1,3\r\n"
    parent = SimpleNamespace(data=raw, n_rows=3, provenance=lambda: {"corpus_sha256": "a"*64})
    target = study.materialize_window(parent, 1, 2, tmp_path)
    assert target.read_bytes() == b"".join([raw.splitlines(keepends=True)[0], *raw.splitlines(keepends=True)[2:]])
    import json
    lineage = json.loads(target.with_suffix(".parent.json").read_text())
    assert lineage["derived_from"]["corpus_sha256"] == "a"*64
    assert lineage["derived_corpus_sha256"] == study.digest(target)
    assert lineage["source_row_offset"] == 1 and lineage["rows"] == 2

def test_typed_report_is_static_and_distinguishes_refused_replay(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = dict(status="MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE", start=study.START, end_exclusive=study.END,
                  evaluated_bars=366, context_bars=84, typed_foundings=0, legacy_foundings=0,
                  founding_policy_id="fixture", trades=None, replay_refusal="empty strict source",
                  config={}, corpus_provenance={}, limitations=["Research only"])
    study.render_typed_report(result, {"summary": {}, "events": [], "trace": [], "trades": []}, None, [])
    text = (tmp_path/"mode_c_trace.html").read_text(encoding="utf-8")
    assert "strict_founding_v1" in text and "Replay was refused before walking" in text
    assert "<script" not in text


@pytest.mark.parametrize("override,expected", [(None, False), (True, True), (False, False)])
def test_explicit_guard_changes_only_research_copy(tmp_path, override, expected):
    import json
    import hashlib
    source = tmp_path/"frozen.json"
    raw = json.dumps({"version": "frozen", "setup": {
        "retest_stop_guard": False, "entry_semantics": "approval_bar_legacy"},
        "untouched": {"value": 7}}).encode()
    source.write_bytes(raw)
    request = {"base_profile": str(source)}
    if override is not None:
        request["retest_stop_guard"] = override
    config = study.load_study_profile(request)
    assert config["setup"]["retest_stop_guard"] is expected
    assert config["setup"]["entry_semantics"] == "approval_bar_legacy"
    assert config["untouched"] == {"value": 7}
    assert source.read_bytes() == raw
    assert request["base_config"]["sha256"] == hashlib.sha256(raw).hexdigest()
    assert request["effective_retest_stop_guard"] is expected


def test_default_profile_and_guard_are_inherited(tmp_path, monkeypatch):
    import json
    directory = tmp_path/"configs/production"
    directory.mkdir(parents=True)
    (directory/"ACTIVE_VERSION").write_text("fixture")
    (directory/"fixture.json").write_text(json.dumps({
        "version": "fixture", "setup": {"retest_stop_guard": True}}))
    monkeypatch.setattr(study, "ROOT", tmp_path)
    request = {}
    assert study.load_study_profile(request)["setup"]["retest_stop_guard"] is True
    assert request["base_config"]["version"] == "fixture"


@pytest.mark.parametrize("value", ["on", 1, 0, []])
def test_untyped_guard_request_is_refused(tmp_path, value):
    import json
    source = tmp_path/"frozen.json"
    source.write_text(json.dumps({"setup": {"retest_stop_guard": False}}))
    with pytest.raises(ValueError, match="bool or None"):
        study.load_study_profile({"base_profile": str(source), "retest_stop_guard": value})

@pytest.mark.parametrize("mode", ["approval_bar_legacy", "approval_bar_close"])
def test_research_context_declares_entry_mode_without_mutating_base(tmp_path, monkeypatch, mode):
    import json
    root = tmp_path / "repo"
    (root / "configs/production").mkdir(parents=True)
    (root / "configs/production/ACTIVE_VERSION").write_text("fixture")
    (root / "configs/formulas").mkdir()
    (root / "configs/data_provenance").mkdir()
    (root / "configs/formulas/market_crt_states.yaml").write_text("thresholds:\n  lifecycle: {}\n")
    (root / "active_models.yaml").write_text("{}")
    base = root / "base.json"
    raw = json.dumps({"setup": {"entry_semantics": "approval_bar_legacy", "retest_stop_guard": False},
                      "backtest": {}, "parent_crt": {}}).encode()
    base.write_bytes(raw)
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(study, "ROOT", root)
    request = {"base_profile": str(base), "route": "typed_mode_c",
               "entry_semantics": mode, "retest_stop_guard": True}
    study.prepare_context(out, request)
    selected = json.loads((out / "configs/production/research_mode_c_btcusdt_h4_20261019.json").read_text())
    assert selected["setup"]["entry_semantics"] == mode
    assert selected["setup"]["retest_stop_guard"] is True
    assert selected["backtest"]["timeframe"] == "H4"
    assert base.read_bytes() == raw
