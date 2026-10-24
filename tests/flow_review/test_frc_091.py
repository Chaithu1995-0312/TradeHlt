"""FRC-091: a registered runnable module must exist; tests/conftest.py notes it does not."""
import importlib.util
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-091", raises=AssertionError)
def test_live_runner_module_exists(sandbox):
    from src.control_plane.registry import command_map, render_command
    argv = render_command(command_map()["live.inout_runner"], {"cycles": 1})
    assert argv[1] == "-m"
    assert importlib.util.find_spec(argv[2]) is not None, argv
