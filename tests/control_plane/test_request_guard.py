"""Localhost-only access rules and /ui_kits/ containment for the control plane."""
from __future__ import annotations

import http.client
import json

import pytest

from src.control_plane import request_guard
from src.control_plane.jobs import JobManager
from src.control_plane.server import ControlPlaneServer, find_free_port


@pytest.fixture(scope="module")
def port(tmp_path_factory):
    state = tmp_path_factory.mktemp("guard_state")
    number = find_free_port()
    server = ControlPlaneServer(
        port=number, manager=JobManager(specs=(), state_dir=state, repo_root=state)
    )
    server.start()
    yield number
    server.stop()


def _call(port, method, path, headers=None, body=None):
    # http.client sends the path as written, so ".." is not normalised away.
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        # HTTPMessage: header names are case-insensitive (uvicorn sends them lower-case).
        return response.status, response.headers, response.read()
    finally:
        connection.close()


@pytest.mark.parametrize("path", [
    "/ui_kits/../configs/production/ACTIVE_VERSION",
    "/ui_kits/crt_dashboard/../../configs/production/ACTIVE_VERSION",
    "/ui_kits/..\\configs\\production\\ACTIVE_VERSION",
    "/ui_kits/../README.md",
    "/ui_kits/..",
])
def test_static_route_never_leaves_ui_kits(port, path):
    status, _, _ = _call(port, "GET", path)
    assert status == 404


def test_static_route_still_serves_dashboard(port):
    status, _, body = _call(port, "GET", "/ui_kits/crt_dashboard/")
    assert status == 200 and b"<html" in body.lower()
    status, headers, _ = _call(port, "GET", "/ui_kits/crt_dashboard")
    assert status == 302 and headers["Location"] == "/ui_kits/crt_dashboard/"


@pytest.mark.parametrize("origin", [
    "https://example.com",
    "null",
    "http://localhost.example.com:{port}",
    "http://127.0.0.1:1",
    "http://localhost:{port}@example.com",
])
@pytest.mark.parametrize("method,path", [
    ("GET", "/commands"),
    ("OPTIONS", "/commands/any/runs"),
    ("POST", "/commands/any/runs"),
    ("POST", "/api/promote_model"),
])
def test_foreign_origin_is_refused(port, origin, method, path):
    # text/plain POSTs skip the browser preflight, so the server itself must refuse.
    status, headers, body = _call(
        port, method, path,
        headers={"Origin": origin.format(port=port), "Content-Type": "text/plain"},
        body='{"args": {}, "version": "x"}' if method == "POST" else None,
    )
    assert status == 403
    assert "Access-Control-Allow-Origin" not in headers
    if method != "OPTIONS":
        assert json.loads(body)["ok"] is False


@pytest.mark.parametrize("page,called", [
    ("localhost", "localhost"),
    ("127.0.0.1", "127.0.0.1"),
    # The dashboard is opened on 127.0.0.1 and some pages call "localhost".
    ("127.0.0.1", "localhost"),
])
def test_loopback_pages_keep_access(port, page, called):
    headers = {"Host": f"{called}:{port}", "Origin": f"http://{page}:{port}"}
    for method, expected in (("GET", 200), ("OPTIONS", 204)):
        status, response, _ = _call(port, method, "/commands", headers=headers)
        assert status == expected
        assert response["Access-Control-Allow-Origin"] == headers["Origin"]


def test_request_without_origin_is_allowed_without_cors_header(port):
    status, headers, _ = _call(port, "GET", "/commands")
    assert status == 200 and "Access-Control-Allow-Origin" not in headers


@pytest.mark.parametrize("host", ["example.com", "localhost.example.com:8787", "10.0.0.5:8787"])
def test_non_loopback_host_is_refused(port, host):
    status, _, _ = _call(port, "GET", "/commands", headers={"Host": host})
    assert status == 403


def test_host_and_origin_rules():
    assert request_guard.refusal("[::1]:8787", "http://[::1]:8787", 8787) is None
    # A container port mapping: the browser's port differs from the listening one.
    assert request_guard.refusal("localhost:9000", "http://localhost:9000", 8787) is None
    assert request_guard.refusal(None, None, 8787)
    assert request_guard.refusal("localhost:bad", None, 8787)
    assert request_guard.refusal("localhost:8787", "", 8787)


@pytest.mark.parametrize("pattern", ["../*", "../**/*", "ui_kits/../../*", "..\\*", "/etc/*", "C:/*", ""])
def test_file_listing_never_leaves_the_repo(tmp_path, pattern):
    repo = tmp_path / "repo"
    (repo / "data").mkdir(parents=True)
    (repo / "data" / "a.csv").write_text("x", encoding="utf-8")
    (tmp_path / "outside.csv").write_text("x", encoding="utf-8")
    assert request_guard.glob_files(repo, pattern) == []


def test_file_listing_skips_symlinks_out_of_the_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "data").mkdir(parents=True)
    (repo / "data" / "a.csv").write_text("x", encoding="utf-8")
    (tmp_path / "secret.csv").write_text("x", encoding="utf-8")
    try:
        (repo / "data" / "link.csv").symlink_to(tmp_path / "secret.csv")
    except OSError:
        pytest.skip("symlinks not available")
    assert request_guard.glob_files(repo, "data/*.csv") == ["data/a.csv"]


def test_files_route_refuses_parent_patterns(port):
    status, _, body = _call(port, "GET", "/files?glob=..%2F*")
    assert status == 200 and json.loads(body) == {"files": []}


def test_request_log_masks_secret_fields():
    payload = {"ok": True, "token": "abc", "nested": [{"API_KEY": "k", "keep": 1}]}
    assert request_guard.redact(payload) == {
        "ok": True, "token": "<redacted>", "nested": [{"API_KEY": "<redacted>", "keep": 1}],
    }
    assert payload["token"] == "abc"
