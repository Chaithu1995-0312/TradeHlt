import pandas as pd
import pytest

from data_ingestion import clock_detector as detector


@pytest.mark.xfail(strict=True, reason="FRB-129")
def test_reference_also_needs_minimum_days():
    # The shared machinery says a subset below _MIN_DAYS_SUBSET is not meaningful.
    times = pd.date_range("2024-01-01", periods=20 * 4, freq="6h")
    candidate = pd.DataFrame(dict(timestamp=times, close=100., low=100.,
                                  high=[101., 103., 102., 104.] * 20))
    reference = candidate[candidate.timestamp.dt.day.isin([1, 20])].copy()
    assert candidate.timestamp.dt.date.nunique() == 20
    assert reference.timestamp.dt.date.nunique() == 2
    result = detector._shift_vs_reference(candidate, reference, bins=4)
    assert result["status"] == "INSUFFICIENT", (
        "reference with only two observed days was accepted: " + str(result))
