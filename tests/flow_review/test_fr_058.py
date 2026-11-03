"""FR-058: count must agree with the loader's yielded rows at blank EOF."""
import pytest
from data_ingestion.clock_registry import declare_tree_in_process
from data_ingestion import dataset_registry
from data_ingestion.ohlcv_schema import DatasetIntegrityError
from runtime.backtest_v2 import CandleLoader


@pytest.mark.parametrize("trailing", [
    "\n", "  \t\n", ",,,,,\n", '"","","","","",""\n',
    '" ","\t","","","",""\n', '"\n",,,,,\n',
    '\n,,,,,\n"","","","","",""\n\n',
], ids=["empty", "whitespace", "commas", "quoted-empty", "quoted-whitespace",
        "quoted-newline", "multiple"])
def test_trailing_blank_line_count_matches_yielded_rows(tmp_path, monkeypatch, trailing):
    # Synthetic unbound corpus; do not validate unrelated on-disk XAUUSD artifacts.
    monkeypatch.setattr(dataset_registry, "load_bound_datasets", lambda **kwargs: {})
    path = tmp_path / "TEST_M15.csv"
    path.write_text("timestamp,open,high,low,close,volume\n2026-01-05 00:00:00,100,101,99,100,10\n" + trailing, encoding="utf-8")
    declare_tree_in_process(tmp_path, "constructed_utc", reason="FR-058 synthetic UTC fixture")
    loader = CandleLoader(str(path), "TEST")
    rows = list(loader.stream())
    assert len(rows) == 1
    assert loader.count() == len(rows)


@pytest.mark.parametrize("blank", ["\n", ",,,,,\n", '"","","","","",""\n'])
def test_internal_blank_record_is_still_rejected(tmp_path, monkeypatch, blank):
    monkeypatch.setattr(dataset_registry, "load_bound_datasets", lambda **kwargs: {})
    path = tmp_path / "TEST_M15.csv"
    path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "2026-01-05 00:00:00,100,101,99,100,10\n" + blank +
        "2026-01-05 00:15:00,100,101,99,100,10\n", encoding="utf-8")
    declare_tree_in_process(tmp_path, "constructed_utc", reason="FR-058 internal blank fixture")
    with pytest.raises(DatasetIntegrityError, match="Blank line"):
        list(CandleLoader(str(path), "TEST").stream())
