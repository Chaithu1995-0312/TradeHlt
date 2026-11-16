"""Historical soft-confirmation probe evidence.

The local EMA recurrence was retired on 2026-10-21 when CRT adopted canonical
FM-043/FM-044. Its former mechanism tests are replaced by the consumption and
missing-input regressions in test_crt_canonical_ema.py. The optional probe/artifact
checks below retain historical score-arithmetic evidence.
"""
from __future__ import annotations
from tests.helpers.crt_config import crt_config_for_test

import importlib.util
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from config_layer.crt_engine_v2 import (
    Candle, CRTConfig, Direction, EngineState, Range, UltronRiskEngine,
)

_REPO = Path(__file__).resolve().parents[1]
_PROBE = _REPO / "scripts" / "analysis" / "soft_conf_ema_double_update_probe.py"
_ARTIFACT = _REPO / "results" / "analysis" / "soft_conf_ema_double_update.LATEST.json"


def _load_probe():
    spec = importlib.util.spec_from_file_location("soft_conf_ema_double_update_probe", _PROBE)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["soft_conf_ema_double_update_probe"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def probe():
    if not _PROBE.exists():
        pytest.skip("soft_conf_ema_double_update_probe.py not present")
    return _load_probe()


def _ts(i: int) -> datetime:
    return datetime(2026, 1, 1, tzinfo=timezone.utc).replace(minute=(i * 15) % 60, hour=(i // 4) % 24)


def test_legacy_ema_recurrence_is_retired():
    """The live state cannot originate a second EMA trajectory."""
    assert not hasattr(EngineState, "update_emas")


def _make_fixture(direction=Direction.LONG, atr=2.0, ema_fast=101.0, ema_slow=100.0):
    cfg = crt_config_for_test()
    risk = UltronRiskEngine(cfg)

    rng = Range(
        h_ref=110.0, l_ref=90.0, equilibrium=100.0,
        formed_at=_ts(0), htf_candle_id="HTF-1", session="LONDON",
    )
    disp = Candle(timestamp=_ts(1), open=100.0, high=106.0, low=99.0, close=105.0)
    conf_candle = Candle(timestamp=_ts(2), open=103.0, high=104.0, low=101.5, close=102.5)

    state = EngineState()
    state.direction = direction
    state.active_range = rng
    state.displacement_candle = disp
    state.atr_abs = atr
    state.ema_fast_val = ema_fast
    state.ema_slow_val = ema_slow
    return risk, conf_candle, state


@pytest.mark.parametrize("direction,atr,ema_fast,ema_slow", [
    (Direction.LONG, 2.0, 101.0, 100.0),
    (Direction.SHORT, 2.0, 101.0, 100.0),
    (Direction.LONG, 0.5, 99.7, 100.4),
    (Direction.SHORT, 5.0, 100.0, 100.0),  # zero spread edge case
    (Direction.LONG, 3.3, 103.2, 98.9),
])
def test_probe_recompute_matches_real_function_exactly(probe, direction, atr, ema_fast, ema_slow):
    risk, conf_candle, state = _make_fixture(direction, atr, ema_fast, ema_slow)

    C_real = risk.compute_soft_confirmation(conf_candle, state)
    check = probe._recompute_C(risk, conf_candle, state, state.ema_fast_val, state.ema_slow_val)

    assert check["C"] == C_real  # exact, not approx — byte-parity self-consistency


def test_tier_bucket_matches_approve_with_soft_conf_semantics(probe):
    """Mirrors the >=, >= (not >) boundary semantics at crt_engine_v2.py:2018-2026."""
    t1, t2 = 0.75, 0.30
    assert probe._tier_bucket(0.75, t1, t2) == "TIER1"
    assert probe._tier_bucket(0.7499999999, t1, t2) == "TIER2"
    assert probe._tier_bucket(0.30, t1, t2) == "TIER2"
    assert probe._tier_bucket(0.2999999999, t1, t2) == "REJECT"


# ─────────────────────────────────────────────────────────────────────────────
# 3. Artifact schema — only runs against a real generated artifact; skipped if absent.
# ─────────────────────────────────────────────────────────────────────────────

def test_artifact_schema_and_self_consistency():
    if not _ARTIFACT.exists():
        pytest.skip("probe artifact not yet generated")
    import json
    with open(_ARTIFACT, "r", encoding="utf-8") as f:
        art = json.load(f)

    for key in ("artifact", "instrument", "csv_path", "csv_sha256", "config_version",
                "provenance", "summary", "records", "exactness_boundary"):
        assert key in art

    s = art["summary"]
    for key in ("n_evaluations", "n_flipped", "n_post_divergence", "first_divergence_idx",
                "max_c_self_consistency_err", "n_compute_soft_confirmation_calls"):
        assert key in s

    assert s["n_evaluations"] == len(art["records"])
    assert s["n_flipped"] == sum(1 for r in art["records"] if r["flipped"])
    # The artifact's own runtime self-check (see probe's patched_compute_soft_confirmation)
    # must show the reimplementation tracked the real function within float noise.
    assert s["max_c_self_consistency_err"] < 1e-9

    fdi = s["first_divergence_idx"]
    for r in art["records"]:
        assert "post_divergence" in r
        if fdi is None:
            assert r["post_divergence"] is False
        else:
            assert r["post_divergence"] == (r["candle_index"] > fdi)
