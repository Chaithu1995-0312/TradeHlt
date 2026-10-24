"""FRB-097: all price channels must be invariant under a long/short mirror."""
import numpy as np
import pytest

from research.episodes.schema import (EntrySnapshot, EpisodeProvenance, EpisodeStep,
                                      Observation, OpportunityEpisode)
from research.episodes.tensors import TensorSpec, build_tensor


@pytest.mark.xfail(strict=True, reason="FRB-097")
def test_mirrored_episodes_have_identical_price_channels():
    def episode(direction, sl, tp, high, low, close):
        entry = EntrySnapshot(0, "2024-05-22 00:00:00", direction, 100, sl, tp)
        steps = [EpisodeStep(Observation(0, 0, entry.timestamp, 100, 100, 100, 100, 1)),
                 EpisodeStep(Observation(1, 1, "2024-05-22 00:15:00", 100, high, low, close, 1))]
        return OpportunityEpisode(direction, "DETECTION_STREAM", "BTCUSDT", "M15",
                                  entry, steps, EpisodeProvenance())
    episodes = [episode("long", 99, 104, 103, 99.5, 102),
                episode("short", 101, 96, 100.5, 97, 98)]
    spec = TensorSpec(channels=("open_r", "high_r", "low_r", "close_r", "range_r"), max_steps=1)
    batch = build_tensor(episodes, spec)
    assert batch.mask.tolist() == [[1], [1]]
    np.testing.assert_allclose(batch.X[0], batch.X[1], err_msg="mirrored high_r/low_r must agree")
