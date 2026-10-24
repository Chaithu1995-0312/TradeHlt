"""FRC-087: backtest CLI defaults preserve JSON CRT knobs (backtest_v2.main)."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-087", raises=AssertionError)
def test_backtest_defaults_preserve_production_crt_knobs(sandbox):
    from src.control_plane.registry import command_map, render_command
    argv = render_command(command_map()["backtest.v2"], {"csv": "synthetic.csv"})
    assert not {"--sweep-age", "--decay", "--threshold"}.intersection(argv), argv
