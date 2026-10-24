"""FRB-071: insufficient cells describe frequency, not a powered bias bound."""
import pytest

from research.path.ambiguity_census import pool_census, stop_gate


@pytest.mark.xfail(strict=True, reason="FRB-071")
def test_insufficient_cell_cannot_drive_stop_gate():
    cell = dict(n_signals=10, n_p1=1, mean_r_swing=3.0, power="INSUFFICIENT")
    pooled = pool_census({"BTCUSDT": {"1.0x2.0": cell}}, [1.0], [2.0])
    assert pooled["1.0x2.0"]["ambiguity_rate"] == 0.1
    actual = (pooled["1.0x2.0"]["max_bias_R"], stop_gate(pooled)["verdict"])
    assert actual == (None, "INSUFFICIENT"), f"insufficient cell entered powered bias claim: {actual}"
