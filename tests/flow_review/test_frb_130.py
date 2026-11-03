import pandas as pd
import pytest

from data_ingestion import clock_detector as detector


def test_filled_bins_counts_inferred_bins():
    # FALSE ALARM: the docstring defines filled bins as inferred rather than measured.
    times = pd.date_range("2024-01-01", periods=20 * 4, freq="6h")
    frame = pd.DataFrame(dict(timestamp=times, close=100., low=100.,
                             high=[101., 103., 102., 104.] * 20))
    frame = frame[frame.timestamp.dt.hour != 6]
    result = detector._shift_vs_reference(frame, frame, bins=4)
    assert result["status"] == "OK"
    assert result["filled_bins_candidate"] == 1
    assert result["filled_bins_reference"] == 1
