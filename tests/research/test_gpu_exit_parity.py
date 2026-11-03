"""GPU/array parity against the frozen confirmed-position CPU exit vectors.

Tolerance is declared here, before the walk is called. The frozen JSON and its
sha256 sidecar are the oracle and are not rewritten.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from research.gpu.exit_parity import (
    FROZEN_RELATIVE,
    FROZEN_SHA256,
    backend_status,
    compare_frozen,
    require_backend,
    walk_cases,
)

# Declared before any parity call. Float fields use this absolute band.
EXIT_ABS_TOL = 1e-9
RR_ABS_TOL = 1e-9
_FROZEN_SHA = "358e2863061fddffa66e82b7f8e627515ef9d3eb7675428e713cb0df71d45837"
_REPO = Path(__file__).resolve().parents[2]
_FROZEN = _REPO / FROZEN_RELATIVE


def _numeric_ok(report: dict) -> None:
    # 29 partial-ON vectors compared; the 1 partial-OFF vector was frozen under close-at-TP1
    # and is superseded by TP2-final (2026-10-29) — covered live in test_gpu_exit_parity_current.
    assert report["n_compared"] == 29
    assert report["n_superseded"] == 1
    assert report["n_categorical_mismatches"] == 0, report["mismatches"]
    assert report["mismatches"] == []
    assert report["max_abs_rr"] <= RR_ABS_TOL
    assert report["max_abs_exit"] <= EXIT_ABS_TOL
    assert report["max_abs_mfe"] <= EXIT_ABS_TOL
    assert report["max_abs_mae"] <= EXIT_ABS_TOL
    assert report["max_abs_risk"] <= EXIT_ABS_TOL
    assert report["max_abs_ledger_sl"] <= EXIT_ABS_TOL
    assert report["max_abs_step_sl"] <= EXIT_ABS_TOL
    assert report["economic_claims_allowed"] is False
    assert report["dtype"] == "float64"
    assert report["n_closed"] + report["n_open"] + report["n_feed_end"] == 29


def test_frozen_sha_matches_sidecar_constant():
    digest = hashlib.sha256(_FROZEN.read_bytes()).hexdigest()
    assert digest == _FROZEN_SHA
    assert FROZEN_SHA256 == _FROZEN_SHA
    sidecar = _FROZEN.with_suffix(".sha256").read_text(encoding="utf-8").split()[0]
    assert sidecar == _FROZEN_SHA
    document = json.loads(_FROZEN.read_text(encoding="utf-8"))
    assert document["gpu_executed"] is False
    assert len(document["vectors"]) == 30


def test_torch_matches_frozen_cpu_vectors():
    before = _FROZEN.read_bytes()
    report = compare_frozen(backend="torch", exit_abs_tol=EXIT_ABS_TOL, rr_abs_tol=RR_ABS_TOL)
    assert _FROZEN.read_bytes() == before
    _numeric_ok(report)
    assert report["backend"] == "torch"
    assert report["device"] in ("cpu", "cuda")
    assert report["frozen_sha256"] == _FROZEN_SHA
    assert report["frozen_gpu_executed"] is False


def test_numpy_matches_torch_on_the_same_vectors():
    document = json.loads(_FROZEN.read_text(encoding="utf-8"))
    cases = [{**row["inputs"], "direction": row["direction"]} for row in document["vectors"]]
    torch_rows = walk_cases(cases, backend="torch")
    numpy_rows = walk_cases(cases, backend="numpy")
    report = compare_frozen(backend="numpy", exit_abs_tol=EXIT_ABS_TOL, rr_abs_tol=RR_ABS_TOL)
    _numeric_ok(report)
    assert report["backend"] == "numpy"
    assert report["device"] == "cpu"
    for torch_row, numpy_row in zip(torch_rows, numpy_rows):
        assert torch_row["status"] == numpy_row["status"]
        assert torch_row["steps"] == numpy_row["steps"] or _steps_close(torch_row["steps"], numpy_row["steps"])
        if torch_row["outcome"] is None:
            assert numpy_row["outcome"] is None
        else:
            for key in ("outcome", "exit_kind", "duration_candles", "reached_tp1", "bars_to_tp1",
                        "gapped_stop", "ambiguous", "rr_band", "n_branches", "rr_gross_basis"):
                assert torch_row["outcome"][key] == numpy_row["outcome"][key]
            for key in ("rr_gross", "exit_price", "mfe", "mae", "risk_distance"):
                assert abs(torch_row["outcome"][key] - numpy_row["outcome"][key]) <= EXIT_ABS_TOL


def _steps_close(left, right) -> bool:
    if len(left) != len(right):
        return False
    for a, b in zip(left, right):
        for key in ("index", "timestamp", "before", "result", "after", "tp1_filled_this_bar"):
            if a[key] != b[key]:
                return False
        if abs(float(a["sl"]) - float(b["sl"])) > EXIT_ABS_TOL:
            return False
    return True


def test_float32_is_refused():
    with pytest.raises(ValueError, match="float64"):
        walk_cases([], dtype="float32")


def test_cupy_absent_does_not_block_torch():
    """Missing CuPy is an import fact. Torch CUDA is torch.cuda.is_available()."""
    status = backend_status()
    if status["cupy_available"]:
        report = compare_frozen(backend="cupy", exit_abs_tol=EXIT_ABS_TOL, rr_abs_tol=RR_ABS_TOL)
        _numeric_ok(report)
        assert report["backend"] == "cupy"
        return
    with pytest.raises(ImportError, match="cupy"):
        require_backend("cupy")
    report = compare_frozen(backend="torch", exit_abs_tol=EXIT_ABS_TOL, rr_abs_tol=RR_ABS_TOL)
    _numeric_ok(report)
    assert report["backend"] == "torch"
    assert report["cupy_available"] is False
    assert report["cuda_available"] is status["cuda_available"]
    assert report["device"] == ("cuda" if status["cuda_available"] else "cpu")
