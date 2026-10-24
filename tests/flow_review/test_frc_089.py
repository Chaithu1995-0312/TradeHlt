"""FRC-089: from-report's real CLI requires --data-dir for revalidation."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-089", raises=AssertionError)
def test_from_report_forwards_required_data_dir(sandbox):
    from src.control_plane.registry import command_map, render_command
    argv = render_command(command_map()["promotion.manager"], {
        "subcommand": "from-report", "report": "synthetic.json", "data_dir": "synthetic_data"})
    assert "--data-dir" in argv, argv
    assert argv[argv.index("--data-dir") + 1] == "synthetic_data"
