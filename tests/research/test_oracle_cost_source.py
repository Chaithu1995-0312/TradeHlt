"""The oracle labeler can take its SEM-015 cost model from the active config's measured block."""
from __future__ import annotations

import pytest

from execution.primitives.costs import xau_measured_cost_model
from research.oracle.labeler import (
    COST_SOURCE_CONFIG,
    COST_SOURCE_MANIFEST,
    resolve_cost_model,
)


def test_config_source_matches_the_shared_measured_xau_numbers():
    model, label = resolve_cost_model("XAUUSD", COST_SOURCE_CONFIG)
    ref = xau_measured_cost_model()
    assert (model.half_spread, model.commission, model.entry_slippage, model.stop_slippage) == (
        ref.half_spread, ref.commission, ref.entry_slippage, ref.stop_slippage)
    assert model.status == "MEASURED"
    assert label == "config:instrument_specs.XAUUSD.round_trip_cost"


def test_config_source_carries_the_declared_swap_so_overnight_trades_are_priced():
    model, _ = resolve_cost_model("XAUUSD", COST_SOURCE_CONFIG)
    assert model.swap_long_per_night < 0 and model.swap_short_per_night < 0
    assert model.cost_r(4000.0, 36.0, exit_kind="SL_HIT", direction="short", nights_held=1) > 0


def test_unknown_instrument_fails_instead_of_guessing():
    with pytest.raises(KeyError):
        resolve_cost_model("NOTASYMBOL", COST_SOURCE_CONFIG)


def test_missing_manifest_is_refused_not_replaced(tmp_path):
    with pytest.raises(FileNotFoundError):
        resolve_cost_model("XAUUSD", COST_SOURCE_MANIFEST, root=tmp_path)
