"""FRC-070: valid JSON scalars in the log must not crash finding lookup."""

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


@pytest.mark.xfail(strict=True, reason="FRC-070", raises=AttributeError)
def test_explain_skips_non_mapping_json(sandbox, monkeypatch):
    from agent import findings_synthesizer as f
    log = sandbox / "findings.jsonl"
    finding = {"run_id": "12345678abcd", "summary": "valid"}
    log.write_text(json.dumps(finding) + "\n42\n", encoding="utf-8")
    monkeypatch.setattr(f, "_FINDINGS_LOG", str(log))
    assert f.list_recent(2) == [42, finding]
    assert f.explain(finding["run_id"]) == finding

