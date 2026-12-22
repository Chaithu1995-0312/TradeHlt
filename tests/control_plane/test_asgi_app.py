"""FastAPI control plane (src/control_plane/asgi_app.py, CH-control-plane-fastapi-20261221).

  * PARITY: the FastAPI backend answers like the stdlib backend (status + body) on the same
    requests, because both run server.create_handler's route logic.
  * DRIFT: every route literal in the handler's do_GET / do_POST is declared in asgi_app.ROUTES,
    so /docs and /openapi.json list the whole control plane.
  * GUARD: request_guard also covers the FastAPI-only pages (/docs, /openapi.json).
  * LOOPBACK: ControlPlaneServer refuses non-loopback hosts (FRC-190) on both backends.
"""
from __future__ import annotations

import ast
import http.client
import json
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("uvicorn")

from starlette.routing import compile_path  # noqa: E402

from src.control_plane import asgi_app  # noqa: E402
from src.control_plane.jobs import JobManager  # noqa: E402
from src.control_plane.server import ControlPlaneServer  # noqa: E402

_SERVER_PY = Path(__file__).resolve().parents[2] / "src" / "control_plane" / "server.py"


def _start(tmp_path_factory, backend):
    state = tmp_path_factory.mktemp(f"cp_{backend}")
    server = ControlPlaneServer(port=0, backend=backend,
                                manager=JobManager(specs=(), state_dir=state, repo_root=state))
    server.start()
    return server


@pytest.fixture(scope="module")
def servers(tmp_path_factory):
    pair = {b: _start(tmp_path_factory, b) for b in ("stdlib", "fastapi")}
    yield pair
    for s in pair.values():
        s.stop()


def _call(server, method, path, headers=None, body=None):
    port = int(server.base_url.rsplit(":", 1)[1])
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        r = conn.getresponse()
        return r.status, r.headers, r.read()
    finally:
        conn.close()


@pytest.mark.parametrize("method,path,body", [
    ("GET", "/commands", None),
    ("GET", "/runs", None),
    ("GET", "/flows", None),
    ("GET", "/api/instruments", None),
    ("GET", "/api/research_capabilities", None),
    ("GET", "/api/job_status?job_id=missing", None),
    ("GET", "/runs/does-not-exist", None),
    ("GET", "/no/such/route", None),
    ("GET", "/ui_kits/../README.md", None),
    ("GET", "/files?glob=../*", None),
    ("POST", "/no/such/route", "{}"),
    ("POST", "/commands/unknown/runs", '{"args": {}}'),
    ("POST", "/runs/does-not-exist/stop", "{}"),
    ("OPTIONS", "/commands/any/runs", None),
])
def test_fastapi_answers_like_stdlib(servers, method, path, body):
    headers = {"Content-Type": "application/json"} if body is not None else {}
    s_status, s_headers, s_body = _call(servers["stdlib"], method, path, headers, body)
    f_status, f_headers, f_body = _call(servers["fastapi"], method, path, headers, body)
    assert f_status == s_status
    assert f_body == s_body
    assert f_headers.get("Content-Type") == s_headers.get("Content-Type")


def test_loopback_preflight_keeps_cors_headers(servers):
    srv = servers["fastapi"]
    port = srv.base_url.rsplit(":", 1)[1]
    status, headers, _ = _call(srv, "OPTIONS", "/commands/any/runs",
                               {"Origin": f"http://127.0.0.1:{port}"})
    assert status == 204
    assert headers["Access-Control-Allow-Origin"] == f"http://127.0.0.1:{port}"
    assert "POST" in headers["Access-Control-Allow-Methods"]


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
def test_fastapi_pages_are_guarded(servers, path):
    srv = servers["fastapi"]
    assert _call(srv, "GET", path)[0] == 200
    assert _call(srv, "GET", path, {"Host": "evil.example"})[0] == 403
    assert _call(srv, "GET", path, {"Origin": "https://evil.example"})[0] == 403


def test_openapi_lists_every_declared_route(servers):
    _, _, body = _call(servers["fastapi"], "GET", "/openapi.json")
    spec = json.loads(body)
    listed = {(m.upper(), p) for p, ops in spec["paths"].items() for m in ops}
    declared = {(m, p.replace(":path}", "}")) for m, p, _ in asgi_app.ROUTES}
    assert declared <= listed


def _handler_route_literals() -> dict[str, set[tuple[str, str]]]:
    """('exact'|'prefix', literal) per method, read from do_GET / do_POST in server.py."""
    tree = ast.parse(_SERVER_PY.read_text(encoding="utf-8"))
    found: dict[str, set] = {"GET": set(), "POST": set()}
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name in ("do_GET", "do_POST")):
            continue
        method = fn.name[3:]
        for node in ast.walk(fn):
            if (isinstance(node, ast.Compare) and isinstance(node.left, ast.Name)
                    and node.left.id == "path"):
                for op, comp in zip(node.ops, node.comparators):
                    if isinstance(op, ast.Eq) and isinstance(comp, ast.Constant):
                        found[method].add(("exact", comp.value))
                    if isinstance(op, ast.In) and isinstance(comp, ast.Tuple):
                        found[method] |= {("exact", e.value) for e in comp.elts
                                          if isinstance(e, ast.Constant)}
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "startswith" and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "path" and node.args
                    and isinstance(node.args[0], ast.Constant)):
                found[method].add(("prefix", node.args[0].value))
    return found


def test_every_handler_route_is_declared():
    literals = _handler_route_literals()
    assert len(literals["GET"]) > 30 and len(literals["POST"]) > 8   # the parser still works
    missing = []
    for method, items in literals.items():
        declared = [p for m, p, _ in asgi_app.ROUTES if m == method]
        regexes = [compile_path(p)[0] for p in declared]
        for kind, lit in items:
            if kind == "exact":
                ok = any(rx.match(lit) for rx in regexes)
            else:
                ok = any(p.startswith(lit) or lit.startswith(p.split("{", 1)[0]) for p in declared)
            if not ok:
                missing.append((method, kind, lit))
    assert not missing, f"handler routes missing from asgi_app.ROUTES: {missing}"


@pytest.mark.parametrize("backend", ["stdlib", "fastapi"])
@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.5", "example.com"])
def test_non_loopback_host_is_refused(tmp_path, backend, host):
    with pytest.raises(ValueError, match="not loopback"):
        ControlPlaneServer(host=host, port=0, backend=backend,
                           manager=JobManager(specs=(), state_dir=tmp_path, repo_root=tmp_path))


def test_unknown_backend_is_refused(tmp_path):
    with pytest.raises(ValueError, match="backend"):
        ControlPlaneServer(port=0, backend="flask",
                           manager=JobManager(specs=(), state_dir=tmp_path, repo_root=tmp_path))
