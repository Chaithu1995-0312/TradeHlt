"""FRC-068: an empty run id must not select an unrelated finding."""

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

import json


@pytest.mark.xfail(strict=True, reason="FRC-068", raises=AssertionError)
def test_empty_id_does_not_match_any_finding(sandbox, monkeypatch):
    from agent import findings_synthesizer as f
    log = sandbox / "findings.jsonl"
    finding = {"run_id": "12345678abcd", "summary": "unrelated"}
    log.write_text(json.dumps(finding) + "\n", encoding="utf-8")
    monkeypatch.setattr(f, "_FINDINGS_LOG", str(log))
    assert f.explain(finding["run_id"]) == finding
    assert f.explain("") is None, "empty id selected an unrelated newest finding"

