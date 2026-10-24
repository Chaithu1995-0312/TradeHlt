"""FRC-088: backtest_v2 accepts XAUUSD, the repo's standing probe instrument."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-088", raises=ValueError)
def test_backtest_accepts_explicit_xauusd(sandbox):
    from src.control_plane.registry import command_map, render_command
    argv = render_command(command_map()["backtest.v2"], {"csv": "synthetic.csv", "instrument": "XAUUSD"})
    assert argv[argv.index("--instrument") + 1] == "XAUUSD"
