"""FRC-189: one malformed extractor must not discard unrelated valid monitors."""
import json
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-189", raises=AssertionError)
def test_bad_extractor_preserves_valid_monitor(sandbox):
    from src.control_plane.jobs import JobManager
    path = sandbox / "monitors.json"
    valid = {"name": "good", "source": "json_file", "path_template": "stats.json", "extractor": {}}
    path.write_text(json.dumps({"valid.command": [valid], "bad.command": [{**valid, "extractor": 42}]}), encoding="utf-8")
    manager = JobManager(repo_root=sandbox, monitors_path=path)
    # load_monitor_specs explicitly skips malformed entries, retaining good specs.
    assert "valid.command" in manager._monitor_specs, manager._monitor_specs
