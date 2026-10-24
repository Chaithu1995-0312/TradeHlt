"""FRC-101: historical_fetcher._main requires pair/timeframe/start/end."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-101", raises=AssertionError)
def test_historical_fetch_rejects_missing_required_inputs(sandbox):
    from src.control_plane.registry import command_map, merge_command_args
    rejected = False
    try:
        merge_command_args(command_map()["data.historical_fetcher"], {})
    except ValueError:
        rejected = True
    assert rejected, "CLI-required pair/start/end accepted as None"
