"""FRB-078: positive policy geometry must reject non-finite inputs."""
from dataclasses import replace
from types import SimpleNamespace

import pytest

from research.episodes.builder import build_episode
from research.episodes.policy import PolicyEvaluator
from research.episodes.schema import EntrySnapshot


@pytest.mark.xfail(strict=True, reason="FRB-078")
@pytest.mark.parametrize("bad_field", ["risk", "tp_multiple"])
def test_evaluate_rejects_nan_geometry(bad_field):
    bars = [SimpleNamespace(index=i, timestamp=str(i), open=100.0,
                            high=101.0, low=99.5, close=100.5, volume=1.0)
            for i in range(2)]
    ep = build_episode(instrument="T", population="CUSTOM", candles=bars,
                       entry=EntrySnapshot(0, "0", "long", 100.0, 98.0, 104.0),
                       max_forward=1, protocol_hash="synthetic")
    kwargs = {}
    if bad_field == "risk":
        ep = replace(ep, entry=replace(ep.entry, sl_price=float("nan")))
    else:
        kwargs["tp_reward_mult"] = float("nan")
    with pytest.raises(ValueError, match="(?i)(finite|nan|risk|geometry|positive)"):
        PolicyEvaluator(max_forward=1).evaluate(ep, "intrabar_fixed", **kwargs)
