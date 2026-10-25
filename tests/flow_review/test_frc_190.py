"""FRC-190: the unauthenticated control plane is constrained to localhost."""
import pytest
from _t040_support import sandbox, server_module


@pytest.mark.xfail(strict=True, reason="FRC-190", raises=AssertionError)
def test_run_server_rejects_nonloopback_binding(server_module, sandbox, monkeypatch):
    bindings = []
    manager = server_module.JobManager(repo_root=sandbox)
    monkeypatch.setattr(server_module, "JobManager", lambda: manager)

    def capture_socket(address, handler):
        bindings.append(address)
        raise KeyboardInterrupt

    # Exercise real run_server, ControlPlaneServer.__init__, and start.
    # Intercept only the socket boundary: no listener or worker is launched.
    monkeypatch.setattr(server_module, "ThreadingHTTPServer", capture_socket)
    try:
        server_module.run_server(host="0.0.0.0", port=8787)
    except (ValueError, PermissionError, KeyboardInterrupt):
        pass
    # CLAUDE.md section 4: do not expose localhost:8787 externally.
    assert not bindings, bindings
