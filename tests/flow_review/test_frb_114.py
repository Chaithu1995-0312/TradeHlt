"""FRB-114: naive-UTC lattice checks must be independent of host DST rules."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest


@pytest.mark.xfail(strict=True, reason="FRB-114")
def test_h4_lattice_is_independent_of_host_dst(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import corpus_gate, dataset_integrity, clock_registry

    # Windows has no time.tzset(). Model only datetime.timestamp's documented
    # host-local interpretation; production CSV parsing and lattice logic run intact.
    class NewYorkHostDatetime(datetime):
        def timestamp(self):
            return datetime.timestamp(self.replace(tzinfo=ZoneInfo("America/New_York")))

    original_parse = dataset_integrity.parse_ohlcv_timestamp

    def parse_on_dst_host(cell):
        return NewYorkHostDatetime.fromisoformat(original_parse(cell).isoformat())

    monkeypatch.setattr(dataset_integrity, "parse_ohlcv_timestamp", parse_on_dst_host)
    path = tmp_path / "TEST_H4.csv"
    path.write_text("timestamp,open,high,low,close,volume\n"
                    "2024-01-02 00:00,1,2,0,1,1\n2024-07-02 00:00,1,2,0,1,1\n", encoding="utf-8")
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="synthetic test")
    try:
        metrics, hard, _ = corpus_gate._plausibility(path, 240, {})
    finally:
        clock_registry.clear_in_process_declarations()
    assert metrics["lattice_phase_constant"], f"host DST split a constant UTC H4 phase: {hard}"
