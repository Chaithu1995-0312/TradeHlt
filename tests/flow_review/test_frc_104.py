"""FRC-104: an empty registry CSV list is omitted, preserving CLI defaults."""
import argparse
from pathlib import Path
import runpy
import sys

import pytest
import shutil

@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json", "v1_multi_2026_03.json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path


def test_empty_csv_default_preserves_training_cli_defaults(sandbox, monkeypatch):
    from src.control_plane.registry import command_map, render_command

    spec = command_map()["training.train_bitnet"]
    command = render_command(spec)
    assert "--csv" not in command
    root = Path(__file__).resolve().parents[2]
    # Execute the real CLI parser, stopping before main creates an output dir
    # or loads any data. No training or dataset builder runs in this test.
    module = runpy.run_path(str(root / spec.script), run_name="frc104_probe")
    parse_args = argparse.ArgumentParser.parse_args

    class Parsed(Exception):
        pass

    seen = []

    def capture(parser, *args, **kwargs):
        seen.append(parse_args(parser, *args, **kwargs))
        raise Parsed

    monkeypatch.setattr(argparse.ArgumentParser, "parse_args", capture)
    for arguments in ([], command[2:]):
        monkeypatch.setattr(sys, "argv", [spec.script, *arguments])
        with pytest.raises(Parsed):
            module["main"]()
    direct, dashboard = seen
    assert direct.csv
    assert dashboard.csv == direct.csv
    # Different output defaults are real, but the registry explicitly declares
    # model.json as an artifact. This observation does not establish a defect.
    assert direct.out is None
    assert dashboard.out == "model.json"
