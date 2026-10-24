"""FRC-063: a zero-line tail must be empty."""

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


@pytest.mark.xfail(strict=True, reason="FRC-063", raises=AssertionError)
def test_zero_line_tail_is_empty(sandbox):
    from agent.findings_synthesizer import _tail_text
    log = sandbox / "synthetic.log"
    log.write_text("first\nsecond\n", encoding="utf-8")
    assert _tail_text(str(log), 1) == "second\n"
    assert _tail_text(str(log), 0) == "", "zero-line tail returned the entire log"

