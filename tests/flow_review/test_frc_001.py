"""FRC-001: rendered empty string options must remain valid child argv."""
import subprocess

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-001", raises=AssertionError)
def test_empty_default_is_runnable():
    from src.control_plane.registry import core_command_specs, render_command

    spec = next(s for s in core_command_specs() if s.id == "governance.script_census")
    argv = render_command(spec)
    # argparse fails before the census runs: no corpus or output writes.
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
