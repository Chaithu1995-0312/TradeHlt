"""research.bar_pipeline: fixed-RR walk rules, HTF point-in-time join, registry scope."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from config_layer.crt_engine_v2 import Candle  # noqa: E402
from research.bar_pipeline.fixed_rr import (  # noqa: E402
    EXIT_STOP, EXIT_STOP_GAP, EXIT_TARGET, EXIT_TARGET_GAP, STATUS_INVALID_GEOMETRY,
    STATUS_RESOLVED, STATUS_UNRESOLVED, FixedRRSpec, label_htf_candidates,
)
from research.bar_pipeline.htf import build_htf_frame, join_htf_to_base  # noqa: E402
from research.oracle.labeler import Bar  # noqa: E402

T0 = datetime(2026, 1, 5, 0, 0)


def _bars(ohlc):
    bars = [Bar(open=o, high=h, low=lo, close=c, index=i) for i, (o, h, lo, c) in enumerate(ohlc)]
    ts = [T0 + timedelta(minutes=15 * i) for i in range(len(ohlc))]
    return bars, ts


def _signal(available_at, *, low=95.0, high=105.0, atr=5.0):
    """One HTF signal candle; long stop = 95 - 0.2*5 = 94, short stop = 105 + 1 = 106."""
    return {"H4": pd.DataFrame([{"timestamp": available_at - timedelta(hours=4), "open": 100.0,
                                 "high": high, "low": low, "close": 100.0,
                                 "available_at": available_at, "atr_14_raw": atr}])}


def _one(ohlc, *, direction="long", target=1.0, **sig):
    bars, ts = _bars(ohlc)
    spec = FixedRRSpec(targets=(target,), rules=("H4",), directions=(direction,))
    labels, stats = label_htf_candidates(bars, ts, _signal(ts[0], **sig), spec)
    assert len(labels) == 1
    return labels.iloc[0], stats


# entry = bar0 open 100, long stop 94 => R = 6, 1R target = 106
def test_entry_bar_is_walked_and_target_hits():
    row, stats = _one([(100, 107, 99, 105)])
    assert (row.status, row.exit, row.r_gross) == (STATUS_RESOLVED, EXIT_TARGET, pytest.approx(1.0))
    assert row.exit_ts == datetime(2026, 1, 5, 0, 0) and stats["twin_disagreements"] == 0


def test_sl_first_on_a_bar_spanning_stop_and_target():
    row, _ = _one([(100, 101, 99, 100), (100, 107, 93, 100)])
    assert (row.exit, row.r_gross) == (EXIT_STOP, pytest.approx(-1.0))


def test_stop_gapped_at_open_fills_at_open():
    row, _ = _one([(100, 101, 99, 100), (91, 92, 90, 91)])
    assert row.exit == EXIT_STOP_GAP and row.r_gross == pytest.approx((91 - 100) / 6)


def test_target_gapped_at_open_is_never_improved():
    row, _ = _one([(100, 101, 99, 100), (110, 111, 109, 110)])
    assert row.exit == EXIT_TARGET_GAP and row.r_gross == pytest.approx(1.0)


def test_open_position_at_file_end_is_unresolved_not_booked():
    row, _ = _one([(100, 101, 99, 100)] * 50)
    assert row.status == STATUS_UNRESOLVED and pd.isna(row.r_gross) and row.bars_held == 50


def test_no_artificial_timeout_far_target_resolves_late():
    ohlc = [(100, 101, 99, 100)] * 200 + [(100, 131, 99, 130)]
    row, _ = _one(ohlc, target=5.0)                       # 5R = 130
    assert row.exit == EXIT_TARGET and row.bars_held == 201


def test_short_mirror():
    row, _ = _one([(100, 101, 93, 94)], direction="short")  # stop 106, R 6, 1R = 94
    assert (row.exit, row.r_gross) == (EXIT_TARGET, pytest.approx(1.0))


def test_entry_already_through_stop_is_invalid_geometry():
    row, _ = _one([(93, 94, 92, 93)])                     # long stop 94 >= entry 93
    assert row.status == STATUS_INVALID_GEOMETRY


def test_entry_waits_for_htf_completion():
    bars, ts = _bars([(100, 101, 99, 100), (100, 101, 99, 100), (100, 107, 99, 105)])
    spec = FixedRRSpec(targets=(1.0,), rules=("H4",), directions=("long",))
    labels, _ = label_htf_candidates(bars, ts, _signal(ts[2]), spec)
    assert labels.iloc[0].entry_ts == ts[2]


# ── HTF layer ────────────────────────────────────────────────────────────────────────
def _m15(n):
    return [Candle(timestamp=T0 + timedelta(minutes=15 * i), open=100 + i, high=101 + i,
                   low=99 + i, close=100.5 + i, volume=1.0, index=i) for i in range(n)]


def test_htf_available_at_is_last_child_close():
    frame, _ = build_htf_frame(_m15(40), "H1", None)
    assert len(frame) == 9                                     # trailing partial bucket dropped
    first = frame.iloc[0]
    assert first.timestamp == T0 and first.available_at == T0 + timedelta(hours=1)
    assert (first.open, first.high, first.low, first.close) == (100, 104, 99, 103.5)


def test_htf_join_is_point_in_time_and_prefix_invariant():
    candles = _m15(40)
    full, _ = build_htf_frame(candles, "H1", None)
    base = pd.DataFrame({"timestamp": [c.timestamp for c in candles]})
    joined = join_htf_to_base(base, full[["timestamp", "open", "high", "low", "close", "available_at"]], "H1")
    known = joined.dropna(subset=["h1__available_at"])
    assert (known["h1__available_at"] <= known["timestamp"]).all()
    assert joined["h1__timestamp"].iloc[3] is pd.NaT or pd.isna(joined["h1__timestamp"].iloc[3])
    assert joined["h1__timestamp"].iloc[4] == T0
    t = 23
    part, _ = build_htf_frame(candles[:t], "H1", None)
    cols = ["timestamp", "open", "high", "low", "close", "available_at"]
    pd.testing.assert_frame_equal(part[cols], full[cols].iloc[: len(part)])


# ── registry scope ───────────────────────────────────────────────────────────────────
def test_registry_version_restores_and_refuses_missing():
    import config_layer.production_config as pc
    from research.bar_pipeline.config_scope import registry_version

    before = pc.PROD_VERSION
    with registry_version("v2_htfcrt_btcusd_shadow_2026_10") as v:
        assert pc.PROD_VERSION == v == "v2_htfcrt_btcusd_shadow_2026_10"
        assert pc.get_prod_section("market_router")["symbol_map"]["BTCUSD"] == "CRYPTO"
    assert pc.PROD_VERSION == before
    with pytest.raises(FileNotFoundError):
        with registry_version("no_such_registry_version"):
            pass


def test_shadow_registry_differs_from_its_base_only_in_router_and_notes():
    import json

    base = json.loads((_ROOT / "configs/production/v2_htfcrt_2026_08.json").read_text(encoding="utf-8"))
    shadow = json.loads((_ROOT / "configs/production/v2_htfcrt_btcusd_shadow_2026_10.json").read_text(encoding="utf-8"))
    # BTCUSD has no instrument_specs contract/cost block, so the shadow must keep two documented
    # deviations: the min-net-target check off (it cannot price a BTC trade in INR) and the legacy
    # simulated cost basis (measured_component fails closed without a round_trip_cost block).
    allowed = {"capital_management": {"net_target_check_enabled", "_comment_net_target_off_2026_10_17"},
               "backtest": {"cost_basis", "_comment_cost_basis_2026_10_29"}}
    assert {k for k in set(base) | set(shadow) if base.get(k) != shadow.get(k)} == {"market_router", "notes", *allowed}
    for section, keys in allowed.items():
        b, s = base[section], shadow[section]
        assert {k for k in set(b) | set(s) if b.get(k) != s.get(k)} == keys, section
    assert shadow["capital_management"]["net_target_check_enabled"] is False
    assert shadow["backtest"]["cost_basis"] == "simulated"
    sm_b, sm_s = base["market_router"]["symbol_map"], shadow["market_router"]["symbol_map"]
    assert {k: v for k, v in sm_s.items() if k != "BTCUSD"} == sm_b and sm_s["BTCUSD"] == "CRYPTO"
    assert (_ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip() != \
        "v2_htfcrt_btcusd_shadow_2026_10"
