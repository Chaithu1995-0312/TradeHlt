"""FRC-004: stopping before worker execution must prevent a child launch."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-004", raises=AssertionError)
def test_stop_queued_run_prevents_launch(tmp_path, monkeypatch):
    from src.control_plane import jobs
    from src.control_plane.cp_types import CommandSpec

    monkeypatch.setattr(jobs.threading, "Thread", lambda **kw: SimpleNamespace(start=lambda: None))
    spec = CommandSpec("probe", "probe", "probe", "test", "module", "probe")
    manager = jobs.JobManager(specs=(spec,), repo_root=tmp_path)
    run = manager.create_run("probe")
    launched = []

    def popen(*args, **kwargs):
        launched.append(args)
        raise RuntimeError("sentinel: child launch intercepted")

    monkeypatch.setattr(jobs.subprocess, "Popen", popen)
    manager.stop_run(run.run_id)
    manager._execute_run(run.run_id)
    assert not launched, "stopped queued job still invoked Popen"
