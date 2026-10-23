"""FRC-002: monitor templates must resolve to the job's actual combined log."""
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-002", raises=AssertionError)
def test_monitor_resolves_job_log(tmp_path, monkeypatch):
    from src.control_plane import jobs, monitors
    from src.control_plane.cp_types import CommandSpec

    monkeypatch.setattr(jobs.threading, "Thread", lambda **kw: SimpleNamespace(start=lambda: None))
    spec = CommandSpec("probe", "probe", "probe", "test", "module", "probe")
    manager = jobs.JobManager(specs=(spec,), repo_root=tmp_path)
    run = manager.create_run("probe", {})
    resolved = monitors.resolve_path("{log_dir}/combined.log", run.args, run.run_id,
                                     tmp_path, manager._state_dir)
    assert resolved == Path(run.log_paths["combined"]).resolve()
