"""data_ingestion.corpus_window: one window rule for the dashboard and `backtest_v2 --start/--end`.

The window tests use the real XAUUSD corpus and skip cleanly when this clone lacks it.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "mt5" / "XAUUSD_M15.csv"


def _parent():
    if not CORPUS.exists():
        pytest.skip("no XAUUSD M15 corpus in this clone")
    from data_ingestion.corpus_store import load
    return load(str(CORPUS), "XAUUSD", sequence_check=False)


def test_window_pulls_back_warmup_and_keeps_source_rows(tmp_path):
    # Catches: the window starting at --start with no warmup, or rows rewritten instead of copied.
    from data_ingestion.corpus_window import derive_window
    parent = _parent()
    cut = derive_window(parent, "XAUUSD", datetime(2026, 4, 21), datetime(2026, 5, 21), warmup_bars=78,
                        htf_bars=16, htf_clock_basis="calendar", out_dir=tmp_path, selection_rule="test")
    assert cut["warmup_bars"] == 78
    assert cut["first_utc"] < "2026-04-21" <= cut["last_utc"][:10] and cut["last_utc"][:10] <= "2026-05-21"
    lines = Path(cut["path"]).read_text(encoding="utf-8").splitlines()
    assert len(lines) - 1 == cut["rows"]
    src_lines = parent.source_text.replace("\r\n", "\n").splitlines()
    body = set(src_lines[1:])
    assert all(ln in body for ln in lines[1:])           # a true sub-range of the parent's source rows
    meta = json.loads(Path(cut["path"]).with_suffix(".parent.json").read_text(encoding="utf-8"))
    assert meta["derived_from"]["corpus_sha256"] == parent.sha256 and meta["rows"] == cut["rows"]


def test_count_clock_aligns_start_to_htf_grid(tmp_path):
    from data_ingestion.corpus_window import derive_window
    cut = derive_window(_parent(), "XAUUSD", datetime(2026, 4, 21), datetime(2026, 4, 30), warmup_bars=78,
                        htf_bars=16, htf_clock_basis="count", out_dir=tmp_path, selection_rule="test")
    assert cut["row0"] % 16 == 0 and cut["warmup_bars"] >= 78


@pytest.mark.parametrize("d0,d1,match", [
    (datetime(2026, 5, 2), datetime(2026, 5, 1), "after end"),
    (datetime(2030, 1, 1), datetime(2030, 1, 31), "no XAUUSD bars"),
])
def test_bad_period_is_refused(tmp_path, d0, d1, match):
    from data_ingestion.corpus_window import WindowError, derive_window
    with pytest.raises(WindowError, match=match):
        derive_window(_parent(), "XAUUSD", d0, d1, warmup_bars=78, htf_bars=16, htf_clock_basis="calendar",
                      out_dir=tmp_path, selection_rule="test")


def test_negative_warmup_is_refused(tmp_path):
    from data_ingestion.corpus_window import WindowError, derive_window
    with pytest.raises(WindowError, match="warmup"):
        derive_window(_parent(), "XAUUSD", datetime(2026, 5, 1), datetime(2026, 5, 2), warmup_bars=-1,
                      htf_bars=16, htf_clock_basis="calendar", out_dir=tmp_path, selection_rule="test")


def _provenance_for(csv_path, corpus_sha, overrides):
    from types import SimpleNamespace
    from runtime.backtest_v2 import BacktestRunner
    stub = SimpleNamespace(csv_path=str(csv_path), corpus=SimpleNamespace(sha256=corpus_sha), _overrides=overrides,
                           _layer_trace_code_sha=lambda: "abc", _layer_trace_tree_dirty=lambda: False)
    return BacktestRunner._run_provenance(stub)


def test_run_provenance_names_the_window_parent(tmp_path):
    # Catches: a windowed run whose manifest names only the slice, not the corpus it was cut from.
    slice_csv = tmp_path / "XAUUSD_W2026-05-01-to-2026-05-02-r0.csv"
    slice_csv.write_text("timestamp,open\n", encoding="utf-8")
    slice_csv.with_suffix(".parent.json").write_text(json.dumps({
        "derived_from": {"corpus_identity": "PARENT_ID", "corpus_sha256": "p" * 64, "corpus_path": "data/x.csv"},
        "parent_dataset_id": "PARENT_ID", "derived_corpus_sha256": "s" * 64,
        "window_start_utc": "a", "window_end_utc": "b", "selection_rule": "rule"}), encoding="utf-8")
    p = _provenance_for(slice_csv, "s" * 64, {"--start": "2026-05-01"})
    assert p["code"] == {"git_head": "abc", "tree_dirty": False}
    assert p["cli_overrides"] == {"--start": "2026-05-01"}
    assert p["window"]["parent_corpus_identity"] == "PARENT_ID" and p["window"]["sidecar_matches"] is True
    # a sidecar bound to other bytes is reported, not trusted
    assert _provenance_for(slice_csv, "x" * 64, {})["window"]["sidecar_matches"] is False


def test_run_provenance_has_no_window_for_a_whole_corpus(tmp_path):
    csv = tmp_path / "XAUUSD_M15.csv"
    csv.write_text("timestamp,open\n", encoding="utf-8")
    assert _provenance_for(csv, "s" * 64, {})["window"] is None


def test_cli_needs_both_start_and_end(monkeypatch, capsys):
    # Catches: --start alone silently running the whole corpus.
    import sys
    from runtime import backtest_v2
    monkeypatch.setattr(sys, "argv", ["backtest_v2", "--csv", str(CORPUS), "--instrument", "XAUUSD",
                                      "--start", "2026-05-01"])
    if not CORPUS.exists():
        pytest.skip("no XAUUSD M15 corpus in this clone")
    with pytest.raises(SystemExit):
        backtest_v2.main()
    assert "--start and --end go together" in capsys.readouterr().err
