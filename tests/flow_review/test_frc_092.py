"""FRC-092: promotion.manager promote's CLI requires --checkpoint."""
import pytest
from _t037_support import sandbox


def test_promote_rejects_missing_checkpoint(sandbox):
    from src.control_plane.registry import command_map, merge_command_args
    rejected = False
    try:
        merge_command_args(command_map()["promotion.manager"], {"subcommand": "promote", "version": "synthetic"})
    except ValueError as exc:
        rejected = "checkpoint" in str(exc)
    assert rejected, "missing CLI-required checkpoint accepted"
