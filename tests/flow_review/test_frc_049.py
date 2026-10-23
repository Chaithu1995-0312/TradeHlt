"""FRC-049: a missing citation check must not be reported as passed."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-049", raises=AssertionError)
def test_missing_citation_floor_fails_closed(tmp_path, monkeypatch):
    from agent.modes import truth_mode

    monkeypatch.setattr(truth_mode, "_REPO", tmp_path)
    result = truth_mode._citation_floor()
    assert not result["passed"], result
