"""Study registry (src/research/study/registry.py): rules on a synthetic repo tree + the committed file."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.study.config import REPO_ROOT
from research.study.registry import REGISTRY_RELPATH, STUDY_DIRS, build, classify, scan, validate

FACTS = {"uses_ast": False, "reads_source": False, "reads_results": False, "reads_logs": False}


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    stubs = tmp_path / "docs/governance/script_registry_stubs.jsonl"
    stubs.parent.mkdir(parents=True, exist_ok=True)
    stubs.write_text("".join(json.dumps({"path": rel, "id": f"SCR-{i:03d}"}) + "\n"
                             for i, rel in enumerate(sorted(files)) if rel.startswith("scripts/")), encoding="utf-8")
    return tmp_path


class TestClassifyRules:
    @pytest.mark.parametrize("path,stages,facts,expected", [
        ("scripts/training/t.py", [], FACTS, "W1"),
        ("scripts/research/a.py", ["TRAIN", "FEATURES"], FACTS, "W1"),
        ("scripts/research/a.py", ["FRAMEWORK", "BACKTEST"], FACTS, "W2"),
        ("scripts/research/a.py", ["CONTRACT", "WALK", "BACKTEST"], FACTS, "W3"),
        ("scripts/research/a.py", ["WALK"], FACTS, "W3"),
        ("scripts/research/a.py", ["BACKTEST", "WALK"], FACTS, "W4"),
        ("scripts/analysis/a.py", ["SCORING"], FACTS, "W4"),
        ("scripts/analysis/a.py", ["FEATURES", "LOAD"], FACTS, "W5"),
        ("scripts/analysis/a.py", ["LOAD"], FACTS, "W6"),
        ("scripts/research/fetch_x.py", [], FACTS, "W7"),
        ("scripts/analysis/a.py", [], {**FACTS, "uses_ast": True}, "W9"),
        ("scripts/analysis/a.py", [], {**FACTS, "reads_logs": True}, "W10"),
        ("scripts/analysis/a.py", [], FACTS, "W8"),
    ])
    def test_first_matching_rule_wins(self, path, stages, facts, expected):
        assert classify(path, stages, facts) == expected


class TestScanSyntheticRepo:
    def test_traces_through_research_packages_and_sibling_scripts(self, tmp_path):
        root = _repo(tmp_path, {
            "src/research/__init__.py": "",
            "src/research/pkg/__init__.py": "",
            "src/research/pkg/core.py": "from runtime.backtest_v2 import BacktestRunner\n",
            "scripts/research/driver.py": "from research.pkg.core import x\nimport helper\n"
                                          "if __name__ == '__main__':\n    pass\n",
            "scripts/research/helper.py": "from data_ingestion.corpus_store import load\n",
            "scripts/analysis/lint.py": "import ast\n",
            "scripts/analysis/broken.py": "def (:\n",
        })
        rows = {r["path"]: r for r in scan(root)}
        d = rows["scripts/research/driver.py"]
        assert d["stages"] == ["BACKTEST", "LOAD"] and d["workflow"] == "W4"
        assert d["research_packages"] == ["pkg"] and d["sibling_scripts"] == ["helper.py"]
        assert d["has_main"] and d["envelope"] == "LEGACY" and d["scr_id"]
        assert rows["scripts/analysis/lint.py"]["workflow"] == "W9"
        assert rows["scripts/analysis/broken.py"] == {"path": "scripts/analysis/broken.py", "parse_error": True}

    def test_envelope_scripts_are_marked(self, tmp_path):
        root = _repo(tmp_path, {"scripts/research/s.py": "from research.study import run_study\n"})
        assert scan(root)[0]["envelope"] == "ENVELOPE"

    def test_hand_fields_survive_regeneration(self, tmp_path):
        root = _repo(tmp_path, {"scripts/research/s.py": "import ast\n"})
        prev = {"rows": [{"path": "scripts/research/s.py", "status": "ONE_OFF", "workflow_override": "W8",
                          "notes": "finished study"}]}
        row = build(root, previous=prev)["rows"][0]
        assert (row["status"], row["workflow_override"], row["effective_workflow"], row["notes"]) == \
            ("ONE_OFF", "W8", "W8", "finished study")

    def test_validate_reports_bad_rows(self, tmp_path):
        root = _repo(tmp_path, {"scripts/research/s.py": "import ast\n", "scripts/research/bad.py": "x = (\n"})
        doc = build(root, previous={"rows": [{"path": "scripts/research/s.py", "status": "MAYBE"}]})
        errs = validate(doc)
        assert any("status 'MAYBE'" in e for e in errs) and any("does not parse" in e for e in errs)
        next(r for r in doc["rows"] if r["path"] == "scripts/research/s.py")["scr_id"] = None
        assert any("no SITS id" in e for e in validate(doc))


class TestCommittedRegistry:
    """The committed file covers every entry script on disk and is valid. Staleness of derived fields
    is checked by `research_workflow_census.py --check` (a full scan, too slow for a unit test)."""

    DOC = json.loads((REPO_ROOT / REGISTRY_RELPATH).read_text(encoding="utf-8"))

    def test_every_entry_script_has_a_row(self):
        on_disk = {p.relative_to(REPO_ROOT).as_posix() for d in STUDY_DIRS
                   for p in (REPO_ROOT / d).glob("*.py") if p.name != "__init__.py"}
        assert {r["path"] for r in self.DOC["rows"]} == on_disk

    def test_registry_is_valid(self):
        assert validate(self.DOC) == []

    def test_counts_match_rows(self):
        assert sum(self.DOC["counts"].values()) == len(self.DOC["rows"])
