"""FR-012: forced exceptions through the real runner's extracted drift gate (F-105 class)."""
from unittest.mock import Mock
import pytest
from drift_probe import blocks, environment


@pytest.mark.xfail(strict=True, reason="FR-012")
@pytest.mark.parametrize("method", ["update", "detect_drift_severity"])
def test_monitor_exception_is_visible_or_fails_closed(monkeypatch, method):
    from features.feature_monitor import FeatureMonitor
    monitor = FeatureMonitor()
    fault = Mock(side_effect=RuntimeError("FR-012 injected monitor failure"))
    monkeypatch.setattr(monitor, method, fault)
    gate, _ = blocks()
    env = environment(monitor)
    exec(gate, env)
    fault.assert_called_once()
    log = env["self"].log
    visible = any(getattr(log, level).called for level in ("info", "warning", "error", "exception", "critical"))
    visible = visible or any(call.args and call.args[0] > 10 for call in log.log.call_args_list)
    assert visible or env["_drift_vetoed"] or env["_p5_rejected"], (
        f"F-105 silent-except class: {method} raised; log={log.method_calls}; "
        f"drift_veto={env['_drift_vetoed']}; p5_veto={env['_p5_rejected']}")
