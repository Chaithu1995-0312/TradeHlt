"""T-codex-040 isolation; production entry points run against temporary artifacts."""
import csv
import io
import logging

import pytest
from _t037_support import sandbox, dashboard, write_jsonl


@pytest.fixture
def run(dashboard, sandbox, monkeypatch):
    d = dashboard
    run = d.RunContext(sandbox / "results/run_20261024_120000_EURUSD", "EURUSD")
    run.run_dir.mkdir(parents=True)
    monkeypatch.setattr(d, "_resolve_run", lambda *a, **kw: run)
    from utils import run_linkage
    monkeypatch.setattr(run_linkage, "resolve_artifacts", lambda *a: {})
    return run


def trades(run, rows):
    with run.trades_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["trade_id", "opened_at", "pnl_rr_net"])
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def server_module(sandbox, monkeypatch):
    from src.control_plane import server
    monkeypatch.setattr(server, "REPO_ROOT", sandbox)
    # create_handler owns two file loggers. Close only handlers created by this fixture.
    before = {n: list(logging.getLogger(n).handlers) for n in ("crt.requests", "crt.polling")}
    yield server
    for name, old in before.items():
        logger = logging.getLogger(name)
        for handler in list(logger.handlers):
            if handler not in old:
                logger.removeHandler(handler)
                handler.close()


def get_request(server, path, context_api=None):
    """Invoke the actual HTTP handler with raw request bytes, without a socket."""
    handler = server.create_handler(None, None, context_api=context_api)

    class Connection:
        def __init__(self):
            self.output = io.BytesIO()

        def makefile(self, mode, *args, **kwargs):
            if mode == "rb":
                return io.BytesIO(f"GET {path} HTTP/1.0\r\nHost: localhost\r\n\r\n".encode())
            return self.output

    class TestHandler(handler):
        def setup(self):
            self.rfile = self.request.makefile("rb")
            self.wfile = self.request.output

        def finish(self):
            pass

    connection = Connection()
    TestHandler(connection, ("127.0.0.1", 12345), None)
    response = connection.output.getvalue()
    headers, body = response.split(b"\r\n\r\n", 1)
    return int(headers.split()[1]), body
