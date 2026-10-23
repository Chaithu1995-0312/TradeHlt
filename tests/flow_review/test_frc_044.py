"""FRC-044: checkpoint promotion must use the real manager's csv_paths API."""
import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-044", raises=AssertionError)
def test_promotion_handler_calls_supported_api(production_sandbox):
    from agent.modes.pipeline_mode import _promotion_promote

    result = _promotion_promote(version="frc_test")
    # Missing-checkpoint/validation errors are legitimate here; argument binding is not.
    assert "unexpected keyword argument 'data_dir'" not in result.get("error", ""), result
