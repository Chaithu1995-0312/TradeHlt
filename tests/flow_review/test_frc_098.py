"""FRC-098: train_pipeline gaussian's CLI requires nonempty logs and a version."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-098", raises=AssertionError)
def test_gaussian_rejects_missing_logs_and_version(sandbox):
    from src.control_plane.registry import command_map, merge_command_args
    rejected = False
    try:
        merge_command_args(command_map()["training.train_pipeline"], {"subcommand": "gaussian"})
    except ValueError:
        rejected = True
    assert rejected, "CLI-required logs/version omitted without validation"
