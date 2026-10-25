"""FRC-445: setup_logging must handle non-flow root records."""
import io
import logging
import pytest
from _t044_support import fr006_temp_patch, sandbox


@pytest.mark.xfail(strict=True, reason="FRC-445", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from utils import logging_config as m
    root = logging.RootLogger(logging.WARNING)
    monkeypatch.setattr(logging, "root", root)
    monkeypatch.setattr(m, "get_flow_logger", lambda name: None)
    errors = []
    monkeypatch.setattr(logging.Handler, "handleError", lambda self, record: errors.append(record))
    stream = io.StringIO()
    monkeypatch.setattr("sys.stderr", stream)
    try:
        m.setup_logging()
        root.warning("ordinary-root-probe")
        assert not errors and "ordinary-root-probe" in stream.getvalue(), "Root record dropped during formatting"
    finally:
        for handler in list(root.handlers):
            root.removeHandler(handler)
            handler.close()
