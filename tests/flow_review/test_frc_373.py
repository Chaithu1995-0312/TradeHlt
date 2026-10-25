"""FRC-373: Lexical file-route filters must admit eligible matching files within max_files."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-373", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.lexical import LexicalIndex
    index = LexicalIndex(retrieval_config(sandbox))
    index._chunks = {
        "bad": {"filepath": "src/bad.py", "ids": "F-048", "truth_class": "HISTORICAL", "lifecycle_status": "LIVE"},
        "good": {"filepath": "src/good.py", "ids": "F-048", "truth_class": "CURRENT", "lifecycle_status": "LIVE"}}
    extra, routed = index._file_route_from_memory([], ["F-048"], "CURRENT", True, 1, 1)
    assert "good" in extra, (extra, routed)

