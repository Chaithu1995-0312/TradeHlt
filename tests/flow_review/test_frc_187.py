"""FRC-187: stopping a restored active record must clear its active status."""
import dataclasses
import json
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-187", raises=AssertionError)
def test_restored_run_can_be_stopped(sandbox):
    from src.control_plane.jobs import JobManager
    from src.control_plane.cp_types import RunRecord
    folder = sandbox / "results/EURUSD"
    folder.mkdir(parents=True)
    record = RunRecord("restored1", "analysis.test", {}, ["python", "fake.py"], "running", pid=999999)
    (folder / "EURUSD_restored.json").write_text(json.dumps({**dataclasses.asdict(record), "_run_record": True}), encoding="utf-8")
    manager = JobManager(repo_root=sandbox)
    assert manager.get_run(record.run_id) is not None
    assert not manager._processes
    stopped = manager.stop_run(record.run_id)
    assert stopped.status not in ("running", "queued"), dataclasses.asdict(stopped)
