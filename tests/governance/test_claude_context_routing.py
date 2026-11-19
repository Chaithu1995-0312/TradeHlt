"""Regression guards for reviewed harness authority and conditional lookup failures.

These check the written contract and link destinations, not live model compliance.
"""
from pathlib import Path
import re
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["CLAUDE.md", "docs/memory/ARCHITECTURE_MEMORY_POLICY.md"])
def test_navigation_does_not_make_implementation_semantic_authority(name):
    text = (ROOT / name).read_text(encoding="utf-8").lower()
    assert "source code (always wins)" not in text
    assert "source code always wins" not in text
    assert "current behavior" in text and "intended meaning" in text
    assert "truthconflict" in text


def test_trigger_resume_and_audit_stay_scoped():
    text = (ROOT / "docs/architecture/trigger-vocabulary.md").read_text(encoding="utf-8")
    assert "the newest file in" not in text
    assert "latest `docs/plans/*.md`" not in text
    assert "all `docs/architecture/*.md`" not in text
    assert "read all docs/architecture/*.md" not in text
    assert "Do not select a task by file recency" in text
    assert "Global audits require explicit scope" in text
    assert "matching that task" in text


@pytest.mark.parametrize("name", ["CLAUDE.md", "docs/reference/claude-operating-details.md"])
def test_local_lookup_destinations_and_explicit_detail_anchors_exist(name):
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    checked = 0
    for match in re.finditer(r"\]\(([^\s)]+)\)", text):
        target, _, anchor = unquote(match[1]).partition("#")
        if not target or re.match(r"^[a-zA-Z][\w+.-]*:", target):
            continue
        destination = (path.parent / target).resolve()
        assert destination.is_relative_to(ROOT), (name, match[1])
        assert destination.exists(), (name, match[1])
        if destination.name == "claude-operating-details.md" and anchor:
            assert f'<a id="{anchor}"></a>' in destination.read_text(encoding="utf-8")
        checked += 1
    assert checked > 0


def test_discussion_only_exception_also_applies_to_response_ritual():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    ritual = text.split("### 7.4 SELF-DOCUMENT", 1)[1].split("### 7.5", 1)[0]
    assert "End EVERY response" not in ritual
    assert "no-write" in ritual and "not mandatory" in ritual
    assert "defer both log and artifact writes" in ritual


def test_each_extra_load_has_a_budget_and_evidence_question():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    rule = text.split("## 8. Token Control Rules", 1)[1].split("## 9.", 1)[0]
    assert "Before each additional load" in rule
    assert "expected size" in rule and "missing" in rule and "evidence" in rule
    assert "fresh" in rule and "required section/symbol" in rule
