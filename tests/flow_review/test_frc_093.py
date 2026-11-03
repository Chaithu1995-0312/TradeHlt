"""FRC-093: output-path discovery covers the validator's default report."""

from pathlib import Path
import shutil
import pytest


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path


def test_validator_default_report_is_discovered(sandbox):
    from src.control_plane.registry import command_map, merge_command_args, render_command
    from src.control_plane.jobs import JobManager
    spec = command_map()["validation.config_validator"]
    args = merge_command_args(spec, {})
    command = render_command(spec)
    assert command[command.index("--output") + 1] == args["output"]
    report = sandbox / args["output"]
    report.parent.mkdir(parents=True)
    report.write_text("{}", encoding="utf-8")
    jobs = JobManager.__new__(JobManager)
    jobs._repo_root = sandbox
    assert str(report.resolve()) in jobs._discover_artifacts(spec, args)

