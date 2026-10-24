"""FRC-097: auto_train_from_opportunities requires --trace-id and --analysis-id."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-097", raises=AssertionError)
def test_auto_train_forwards_required_identity(sandbox):
    from src.control_plane.registry import command_map, render_command
    argv = render_command(command_map()["training.auto_train"], {"trace_id": "TR-synthetic", "analysis_id": "AN-synthetic"})
    assert {"--trace-id", "--analysis-id"}.issubset(argv), argv
