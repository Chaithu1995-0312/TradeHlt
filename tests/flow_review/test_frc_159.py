"""FRC-159: graph attribution must stay inside the selected repository src."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-159", raises=AssertionError)
def test_foreign_src_path_has_no_repo_module(sandbox):
    from src.control_plane.dot_graph_context import _file_to_module
    repo = sandbox / "repo"
    assert _file_to_module(str(repo / "src/core/engine.py"), repo) == "core.engine"
    # _file_to_module docs: files outside src/ have no graph node.
    assert _file_to_module(str(sandbox / "foreign/src/core/engine.py"), repo) is None
