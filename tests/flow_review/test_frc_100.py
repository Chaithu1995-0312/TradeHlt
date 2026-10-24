"""FRC-100: the RAG command advertises building/querying, not successful help-only work."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-100", raises=AssertionError)
def test_default_rag_job_requests_work(sandbox):
    from src.control_plane.registry import command_map, render_command
    argv = render_command(command_map()["knowledge.rag_index"])
    assert argv[2:], "no RAG action: rag_index.main prints its docstring and returns"
