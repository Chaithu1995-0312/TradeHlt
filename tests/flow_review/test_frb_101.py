"""FRB-101: backup/text suffixes are not canonical CSV filenames."""
from datetime import datetime

import pytest

from data_ingestion import clock_registry
from data_ingestion.dataset_integrity import validate_dataset


@pytest.mark.xfail(strict=True, reason="FRB-101")
@pytest.mark.parametrize("suffix", [".csv.bak", ".txt"])
def test_non_csv_filename_is_not_approved(tmp_path, suffix):
    data = tmp_path / "data"
    data.mkdir()
    path = data / ("BTCUSDT_M15" + suffix)
    path.write_text("timestamp,open,high,low,close,volume\n"
                    "2024-05-22 00:00:00,100,101,99,100,1\n"
                    "2024-05-22 00:15:00,100,101,99,100,1\n"
                    "2024-05-22 00:30:00,100,101,99,100,1\n", encoding="utf-8")
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="test")
    try:
        report = validate_dataset(str(path), now=datetime(2024, 5, 22, 0, 30),
                                  write_report=False, raise_on_fail=False)
    finally:
        clock_registry.clear_in_process_declarations()
    assert report["decision"] != "APPROVE", f"invalid canonical filename approved: {path.name}"
