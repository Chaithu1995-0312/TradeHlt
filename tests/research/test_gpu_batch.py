"""G2 fixture parity includes original artifact bytes; no cell outcome analysis."""
from pathlib import Path
import pytest
from research.gpu.batch import EngineFixture, run_single, run_batch, batch_size_from_timing, assert_artifact_parity

ROOT = Path(__file__).resolve().parents[2]


def test_batch_validation():
    with pytest.raises(ValueError):
        EngineFixture("../escape", {})
    with pytest.raises(ValueError):
        batch_size_from_timing(0, 10, max_workers=2)
    assert batch_size_from_timing(3, 6, max_workers=2) == 2
    assert batch_size_from_timing(10, 1, max_workers=2) == 1


@pytest.mark.measurement
def test_complete_xauusd_batch_equals_single(tmp_path):
    fixtures = [EngineFixture("reference", {}), EngineFixture("buffer_fixture", {"sl_atr_buffer": .2})]
    kwargs = dict(repository=ROOT, csv_path=ROOT / "data/mt5/XAUUSD_M15.csv",
                  parity_timestamp="2026-10-18T00:00:00+00:00")
    singles = [run_single(f, tmp_path / ("single_" + f.fixture_id), **kwargs) for f in fixtures]
    measured = max(s["seconds_per_set"] for s in singles)
    size = batch_size_from_timing(measured, 2 * measured, max_workers=2)
    batched = run_batch(fixtures, tmp_path / "batch", batch_size=size, **kwargs)
    for single, batch in zip(singles, batched):
        assert_artifact_parity(single, batch)
        assert single["trace_rows"] > 0 and batch["trace_rows"] > 0
        assert not batch["economic_claims_allowed"]
        print("G2_PARITY", single["fixture_id"], "events+ledger=byte-identical",
              "seconds_per_set", single["seconds_per_set"], "rows", single["rows"], "batch_size", size)
