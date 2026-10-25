"""FRC-129: discovery must recognize the run shapes its own resolver accepts."""
import pytest
from _t040_support import sandbox, dashboard


@pytest.mark.xfail(strict=True, reason="FRC-129", raises=AssertionError)
def test_instrument_discovery_accepts_range_run(dashboard, sandbox):
    folder = sandbox / "results/run_20261024_120000_NZDUSD__range_1_20"
    folder.mkdir(parents=True)
    (folder / "NZDUSD_trades.csv").write_text("opened_at\n", encoding="utf-8")
    assert list(dashboard._iter_run_dirs("NZDUSD"))
    assert "NZDUSD" in dashboard._instruments_from_disk()
