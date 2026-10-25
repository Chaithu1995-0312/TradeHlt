"""FRC-169: monitor history selectors must stay inside their namespace."""
import pytest
from _t040_support import sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-169", raises=AssertionError)
def test_monitor_history_rejects_parent_path(sandbox):
    from src.control_plane.jobs import JobManager
    manager = JobManager(repo_root=sandbox)
    write_jsonl(manager._history_dir.parent / "outside.jsonl", [{"private_marker": "synthetic"}])
    try:
        rows = manager.monitor_history("../outside")
    except (KeyError, ValueError, PermissionError):
        return
    assert rows == [], rows
