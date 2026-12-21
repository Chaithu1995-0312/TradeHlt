"""asgi_app.py — the control plane served by FastAPI + uvicorn.

Owner decision 2026-12-21: switch the control panel to FastAPI. This module is the FastAPI
front; the route logic stays in ONE place, `server.create_handler`, so the stdlib server and
the FastAPI server answer every request byte-for-byte alike and every existing handler test
keeps covering the code that FastAPI runs. Each request is replayed into that handler over an
in-memory connection (the same seam `tests/flow_review/_t040_support.get_request` uses), and
its raw HTTP response is returned as a Starlette response.

What FastAPI adds on top:
  * uvicorn as the server (HTTP/1.1 keep-alive, h11 request parsing) instead of http.server;
  * every route in `ROUTES` is declared as a FastAPI path operation, so `/docs` and
    `/openapi.json` list the whole control plane; `tests/control_plane/test_asgi_app.py`
    fails when a route is added to the handler but not here;
  * the request_guard Host / Origin refusal runs as middleware, so it also covers `/docs` and
    `/openapi.json`, which the handler never sees.

Localhost-only (CLAUDE.md §4) is unchanged: no auth layer, no TLS, loopback binds only.
fastapi and uvicorn are optional (`pip install tradelatest[control_plane]`); `available()`
says whether this backend can run, and `server.ControlPlaneServer` falls back to stdlib.
"""
from __future__ import annotations

import http.client
import io
from typing import Any, Callable

try:  # optional-import guard (conventions.md 3.2)
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse, Response

    _IMPORT_ERROR: Exception | None = None
except Exception as _exc:  # noqa: BLE001 - absence is a supported state
    FastAPI = Request = JSONResponse = Response = None  # type: ignore[assignment,misc]
    _IMPORT_ERROR = _exc

from src.control_plane import request_guard

# (method, FastAPI path, short description). The handler's own if-chain decides the answer;
# these declarations exist so the routes are documented and drift is caught by a test.
ROUTES: tuple[tuple[str, str, str], ...] = (
    # Trading dashboard
    ("GET", "/dashboard", "Trading dashboard page"),
    ("GET", "/api/model_versions", "Model versions"),
    ("GET", "/api/status", "Instrument status"),
    ("GET", "/api/system_health", "Filesystem health observations"),
    ("GET", "/api/run_evidence", "Recorded-run evidence"),
    ("GET", "/api/research_capabilities", "Research capabilities"),
    ("GET", "/api/research_readiness", "Research readiness"),
    ("GET", "/api/research_corpora", "Research corpora"),
    ("GET", "/api/research_execution/list", "Research executions"),
    ("GET", "/api/research_execution/result", "Research execution report"),
    ("GET", "/api/research_execution/chart", "Research execution trade chart"),
    ("GET", "/api/model_evidence", "Model evidence"),
    ("GET", "/api/job_status", "Job status"),
    ("GET", "/api/models", "Gaussian models"),
    ("GET", "/api/zone_gate_models", "Zone gate models"),
    ("GET", "/api/rr_models", "RR models"),
    ("GET", "/api/tradenet_models", "TradeNet models"),
    ("GET", "/api/instruments", "Instruments"),
    ("GET", "/api/opportunities", "Opportunities (paged)"),
    ("GET", "/api/opportunity_stats", "Opportunity stats"),
    ("GET", "/api/scan_jobs", "Scan jobs"),
    ("GET", "/api/opportunity_analytics", "Opportunity analytics"),
    ("GET", "/api/trades", "Trades (paged)"),
    ("GET", "/api/equity_curve", "Equity curve"),
    ("GET", "/api/runs", "Backtest runs for an instrument"),
    ("GET", "/api/executive", "Executive summary"),
    ("GET", "/api/backtest_history", "Backtest history"),
    ("GET", "/api/backtest_lab/options", "Backtest lab options"),
    ("GET", "/api/backtest_lab", "Backtest lab payload"),
    ("GET", "/api/chart_series", "Chart series"),
    ("GET", "/api/run_trace/runs", "Run trace: runs"),
    ("GET", "/api/run_trace/meta", "Run trace: manifest"),
    ("GET", "/api/run_trace/bars", "Run trace: bars"),
    ("GET", "/api/agent/findings", "Agent findings"),
    ("GET", "/api/agent/audit", "Agent audit log"),
    ("GET", "/api/agent/llm_requests", "Agent LLM requests"),
    ("GET", "/api/knowledge/search", "Knowledge search"),
    ("GET", "/api/knowledge/status", "Knowledge index status"),
    ("GET", "/api/operations/{action:path}", "Operations status (operations.handle)"),
    ("POST", "/api/operations/{action:path}", "Operations action (operations.handle)"),
    ("POST", "/api/promote_model", "Promote a Gaussian model"),
    ("POST", "/api/promote_zone_gate", "Promote a zone gate model"),
    ("POST", "/api/promote_rr", "Promote an RR model"),
    ("POST", "/api/promote_tradenet", "Promote a TradeNet model"),
    ("POST", "/api/explain_model", "Explain a model"),
    ("POST", "/api/research_execution/preflight", "Research execution preflight"),
    ("POST", "/api/research_execution/run", "Launch a research execution"),
    ("POST", "/api/backtest_lab/run", "Launch a backtest lab run"),
    ("POST", "/api/agent/synthesize", "Agent findings synthesis"),
    # Control plane pages and runs
    ("GET", "/", "Redirect to the control plane UI"),
    ("GET", "/catalog", "Command catalog"),
    ("GET", "/commands", "Registered commands"),
    ("GET", "/files", "Repository file listing (glob)"),
    ("GET", "/runs", "Job runs"),
    ("GET", "/runs/{run_id}", "One job run"),
    ("GET", "/runs/{run_id}/report/excel", "Run report (Excel)"),
    ("GET", "/runs/{run_id}/logs", "Run logs"),
    ("GET", "/runs/{run_id}/artifacts", "Run artifacts"),
    ("GET", "/runs/{run_id}/monitors", "Run monitors"),
    ("POST", "/runs/{run_id}/report/llm", "Run report (LLM)"),
    ("POST", "/runs/{run_id}/context/report", "Run context report"),
    ("POST", "/runs/{run_id}/stop", "Stop a run"),
    ("POST", "/commands/{name}/runs", "Start a command run"),
    ("GET", "/monitors/dashboard", "Monitors dashboard"),
    ("GET", "/monitors/history/{rest:path}", "Monitor history"),
    ("GET", "/workflow/nodes/{node_id}/context", "Workflow node context"),
    ("GET", "/flows", "Flows"),
    ("GET", "/flows/{flow_id}/context", "Flow context"),
    ("GET", "/ui_kits/{rest:path}", "Static UI files"),
)

# Headers the replayed handler writes that Starlette sets itself.
_DROP_RESPONSE_HEADERS = frozenset({"content-length", "server", "date", "connection",
                                    "transfer-encoding"})


def available() -> bool:
    return _IMPORT_ERROR is None


def import_error() -> Exception | None:
    return _IMPORT_ERROR


class _Connection:
    """In-memory socket stand-in: the handler reads the request from `rfile`, writes to `output`."""

    def __init__(self, raw_request: bytes) -> None:
        self._raw = raw_request
        self.output = io.BytesIO()

    def makefile(self, mode: str, *args: Any, **kwargs: Any):
        return io.BytesIO(self._raw) if "r" in mode else self.output


def _raw_request(method: str, target: str, headers: list[tuple[str, str]], body: bytes) -> bytes:
    lines = [f"{method} {target} HTTP/1.1"]
    for name, value in headers:
        if name.lower() in ("connection", "content-length", "transfer-encoding"):
            continue
        lines.append(f"{name}: {value}")
    lines.append("Connection: close")
    lines.append(f"Content-Length: {len(body)}")
    return ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1") + body


def _parse_response(raw: bytes) -> tuple[int, list[tuple[str, str]], bytes]:
    head, _, body = raw.partition(b"\r\n\r\n")
    status_line, _, header_block = head.partition(b"\r\n")
    status = int(status_line.split()[1])
    msg = http.client.parse_headers(io.BytesIO(header_block + b"\r\n\r\n"))
    headers = [(k, v) for k, v in msg.items() if k.lower() not in _DROP_RESPONSE_HEADERS]
    return status, headers, body


def make_dispatcher(handler_cls: type, port_ref: Callable[[], int]):
    """A function that runs one request through `handler_cls` and returns (status, headers, body)."""

    class _Server:
        @property
        def server_address(self):
            return ("127.0.0.1", port_ref())

    server = _Server()

    class _InMemory(handler_cls):  # type: ignore[misc,valid-type]
        def setup(self):
            self.rfile = self.request.makefile("rb")
            self.wfile = self.request.output

        def finish(self):
            pass

    def dispatch(method: str, target: str, headers: list[tuple[str, str]], body: bytes,
                 client: tuple[str, int]) -> tuple[int, list[tuple[str, str]], bytes]:
        conn = _Connection(_raw_request(method, target, headers, body))
        _InMemory(conn, client, server)
        raw = conn.output.getvalue()
        if not raw:
            return 500, [("Content-Type", "application/json")], b'{"error": "handler wrote no response"}'
        return _parse_response(raw)

    return dispatch


def create_app(handler_cls: type, port_ref: Callable[[], int]) -> "FastAPI":
    """FastAPI app answering every control-plane route through `handler_cls`.

    `port_ref()` returns the listening port (request_guard compares Origin ports with it)."""
    if not available():
        raise RuntimeError(f"fastapi is not importable: {_IMPORT_ERROR}. "
                           "Install it with `pip install tradelatest[control_plane]`.")
    dispatch = make_dispatcher(handler_cls, port_ref)
    app = FastAPI(
        title="CRT Control Plane",
        description="Localhost-only control plane (no auth, no TLS). Route logic lives in "
                    "src/control_plane/server.py create_handler.",
        version="1.0",
    )

    @app.middleware("http")
    async def _guard(request: Request, call_next):
        reason = request_guard.refusal(request.headers.get("host"), request.headers.get("origin"),
                                       port_ref())
        if reason is not None:
            return JSONResponse({"ok": False, "error": reason}, status_code=403)
        return await call_next(request)

    def _forward(method: str):
        # Sync endpoint: FastAPI runs it in its threadpool, like ThreadingHTTPServer's threads.
        def endpoint(request: Request, body: bytes) -> Response:
            target = request.url.path + (f"?{request.url.query}" if request.url.query else "")
            client = (request.client.host, request.client.port) if request.client else ("127.0.0.1", 0)
            status, headers, payload = dispatch(method, target, list(request.headers.items()),
                                                body, client)
            return Response(content=payload, status_code=status, headers=dict(headers))
        return endpoint

    async def _read_body(request: Request) -> bytes:
        return await request.body()

    def _route(method: str):
        sync = _forward(method)

        async def endpoint(request: Request):
            body = await _read_body(request)
            from starlette.concurrency import run_in_threadpool
            return await run_in_threadpool(sync, request, body)

        return endpoint

    for method, path, summary in ROUTES:
        app.add_api_route(path, _route(method), methods=[method], summary=summary,
                          name=f"{method} {path}")
    # Unknown paths and CORS preflights go to the handler too, so its 404 / 204 answers stand.
    app.add_api_route("/{unmatched:path}", _route("GET"), methods=["GET"], include_in_schema=False)
    app.add_api_route("/{unmatched:path}", _route("POST"), methods=["POST"], include_in_schema=False)
    app.add_api_route("/{unmatched:path}", _route("OPTIONS"), methods=["OPTIONS"],
                      include_in_schema=False)
    return app
