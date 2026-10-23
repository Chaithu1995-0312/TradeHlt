"""FRC-005: the registered comparator defaults must be accepted at runtime."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-005", raises=ValueError)
def test_comparator_defaults_are_valid():
    from src.control_plane.registry import core_command_specs, merge_command_args

    spec = next(s for s in core_command_specs() if s.id == "analysis.sl_tp_comparator")
    merge_command_args(spec, {"csv": "unused_M15.csv"})
