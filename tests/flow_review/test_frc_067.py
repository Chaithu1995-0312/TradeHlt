"""FRC-067: findings.explain tool schema accepts a prefix of at least eight chars."""
import pytest
from _t037_support import sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-067", raises=AssertionError)
def test_longer_finding_prefix_disambiguates(sandbox, monkeypatch):
    from agent import findings_synthesizer as f
    target = {"run_id": "12345678aaaa"}
    path = write_jsonl(sandbox / "findings.jsonl", [target, {"run_id": "12345678bbbb"}])
    monkeypatch.setattr(f, "_FINDINGS_LOG", str(path))
    assert f.explain("12345678a") == target
