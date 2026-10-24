"""FR-028: candidate sessions must retain the engine-facing canonical labels.

CRTConfig.allowed_sessions explicitly requires uppercase session-window keys.
This tests a supplied candidate, not whether a tuner currently emits that key.
"""
import pytest
from test_fr_027 import isolate_imports


@pytest.mark.xfail(strict=True, reason="FR-028")
def test_candidate_session_override_is_canonical(tmp_path, monkeypatch):
    prod = isolate_imports(monkeypatch, tmp_path)
    from config_layer.config_validator import _params_to_crt_config

    candidate = ["london", "new_york"]
    cfg = _params_to_crt_config({"allowed_sessions": candidate}, "XAUUSD")
    expected = prod.resolve_allowed_sessions(
        {"allowed_sessions": candidate, "allowed_sessions_overrides": {}}, "XAUUSD"
    )
    assert tuple(cfg.allowed_sessions) == expected, (cfg.allowed_sessions, expected)
