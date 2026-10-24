"""FR-109: the planner's price-sanity validator must reject NaN extrema."""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-109")
@pytest.mark.parametrize("field", ["high", "low"])
def test_nan_price_extremum_is_invalid(tmp_path, monkeypatch, field):
    monkeypatch.chdir(tmp_path)
    from config_layer.execution_planner import ExecutionPlannerV1_2

    planner = ExecutionPlannerV1_2.__new__(ExecutionPlannerV1_2)
    prices = dict(close=100.0, high=101.0, low=99.0, atr=1.0)
    assert planner._validate_prices(prices) is None
    prices[field] = float("nan")
    error = planner._validate_prices(prices)
    assert error is not None, f"price-sanity validation accepted NaN {field}"
