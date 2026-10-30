"""FRB-071 v2: only POWERED cells enter the pooled bias claim; the selection caveat travels."""
import pytest

from research.path.ambiguity_census import (
    MIN_CELL_N,
    pool_census,
    pool_census_v2,
    stop_gate,
)


def _cell(n_signals, n_p1, swing=3.0):
    return dict(n_signals=n_signals, n_p1=n_p1, mean_r_swing=swing,
                power="INSUFFICIENT" if n_p1 < MIN_CELL_N else "POWERED")


def test_insufficient_only_cell_cannot_drive_stop_gate():
    """The FRB-071 strict-xfail scenario, run against v2."""
    pooled = pool_census_v2({"BTCUSDT": {"1.0x2.0": _cell(10, 1)}}, [1.0], [2.0])
    rec = pooled["1.0x2.0"]
    assert rec["max_bias_R"] is None and rec["ambiguity_rate"] is None
    assert stop_gate(pooled)["verdict"] == "INSUFFICIENT"
    assert rec["ambiguity_rate_all_cells"] == 0.1           # still reported, not claimed
    assert rec["max_bias_R_all_cells"] == pytest.approx(0.3)
    assert (rec["instruments_powered"], rec["instruments_insufficient"]) == (0, 1)


def test_mixed_cell_pools_powered_only():
    per = {"A": {"1.0x2.0": _cell(200, 40)}, "B": {"1.0x2.0": _cell(10, 1)}}
    rec = pool_census_v2(per, [1.0], [2.0])["1.0x2.0"]
    assert (rec["n_signals"], rec["n_p1"]) == (200, 40)
    assert rec["ambiguity_rate"] == pytest.approx(0.2)
    assert rec["max_bias_R"] == pytest.approx(0.6)
    assert rec["max_bias_R"] == pytest.approx(rec["ambiguity_rate"] * rec["mean_r_swing"])
    assert (rec["n_signals_all_cells"], rec["n_p1_all_cells"]) == (210, 41)
    assert rec["ambiguity_rate_all_cells"] == pytest.approx(41 / 210, abs=1e-6)
    assert rec["max_bias_R_all_cells"] == pytest.approx(3 * 41 / 210, abs=1e-6)
    assert stop_gate({"1.0x2.0": rec})["verdict"] == "PROCEED_TO_0B"


def test_selection_caveat_names_numerator_conditioning_and_sign_is_not_fixed():
    # Excluding a small HIGH-rate INSUFFICIENT instrument moves the powered rate DOWN,
    # so the caveat must not promise a direction on any one dataset.
    per = {"A": {"1.0x2.0": _cell(200, 40)}, "B": {"1.0x2.0": _cell(10, 9)}}
    rec = pool_census_v2(per, [1.0], [2.0])["1.0x2.0"]
    assert rec["ambiguity_rate"] < rec["ambiguity_rate_all_cells"]
    assert "n_p1" in rec["power_definition"] and str(MIN_CELL_N) in rec["power_definition"]
    caveat = rec["selection_caveat"]
    assert "NUMERATOR" in caveat and "not guaranteed" in caveat and "_all_cells" in caveat


def test_missing_instrument_cell_is_skipped():
    per = {"A": {"1.0x2.0": _cell(100, 30)}, "B": {}}
    rec = pool_census_v2(per, [1.0], [2.0])["1.0x2.0"]
    assert rec["instruments_powered"] + rec["instruments_insufficient"] == 1
    assert rec["ambiguity_rate"] == pytest.approx(0.3)


def test_v1_output_unchanged():
    """Golden value captured from the pre-v2 code: v1 still pools INSUFFICIENT cells."""
    per = {"A": {"1.0x2.0": _cell(200, 40)}, "B": {"1.0x2.0": _cell(10, 1)}}
    assert pool_census(per, [1.0], [2.0]) == {"1.0x2.0": {
        "sl": 1.0, "tp": 2.0, "n_signals": 210, "n_p1": 41,
        "ambiguity_rate": 0.195238, "mean_r_swing": 3.0, "max_bias_R": 0.585714,
        "instruments_powered": 1, "instruments_insufficient": 1,
    }}
