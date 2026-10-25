"""FRC-379: _stem_as_path_component explicitly promises component/basename matches."""
import pytest
from _t042_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-379", raises=AssertionError)
def test_contract(sandbox):
    from retrieval.lexical import _stem_as_path_component as matches
    assert matches("docs/architecture/guide.md", "docs/architecture")
    assert not matches("mydocs/architecture_extra/guide.md", "docs/architecture")
