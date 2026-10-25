"""FRC-181: static UI routes must not serve files outside ui_kits."""
import pytest
from _t040_support import sandbox, server_module, get_request


@pytest.mark.xfail(strict=True, reason="FRC-181", raises=AssertionError)
def test_static_route_cannot_serve_parent_file(server_module, sandbox):
    (sandbox / "ui_kits").mkdir()
    (sandbox / "private.txt").write_text("synthetic private marker", encoding="utf-8")
    code, body = get_request(server_module, "/ui_kits/../private.txt")
    assert code in (400, 403, 404) and b"synthetic private marker" not in body, (code, body)
