"""FRC-352: Compact context footer must count undisplayed chunks rather than a different configurable cap."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-352", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval import retriever as r
    cfg = retrieval_config(sandbox)
    monkeypatch.setattr(r, "_RT", dict(r._RT, display_chunks=2))
    chunks = [r.HybridResult(str(i), "text", 1., filepath=f"p{i}.py") for i in range(8)]
    ctx = r.ContextAssembly("probe", chunks, len(chunks))
    text = r.Retriever(config=cfg).format_compact(ctx)
    import re
    shown = len(re.findall(r"(?m)^\d+\.", text))
    assert f"and {len(chunks) - shown} more" in text, text

