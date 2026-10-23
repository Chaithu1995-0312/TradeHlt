"""FRC-014: write roots must contain the normalized destination."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-014", raises=AssertionError)
def test_write_root_rejects_traversal():
    from agent.executor import _path_allowed

    assert not _path_allowed("results/../../.env")
