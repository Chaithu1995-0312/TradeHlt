"""FRB-092: selected episodes must retain their own policy labels."""
from types import SimpleNamespace

import pytest

from research.episodes.builder import build_episode
from research.episodes.policy import PolicyEvaluator
from research.episodes.query import EpisodeQuery
from research.episodes.schema import EntrySnapshot


@pytest.mark.xfail(strict=True, reason="FRB-092")
def test_label_join_does_not_replace_first_duplicate_id_label():
    bars = [SimpleNamespace(index=i, timestamp=str(i), open=100.0,
                            high=103.0, low=99.5, close=101.0, volume=1.0)
            for i in range(2)]
    episodes = [build_episode(
        instrument="T", population="CUSTOM", candles=bars,
        entry=EntrySnapshot(0, "0", "long", 100.0, 98.0, tp),
        max_forward=1, protocol_hash="synthetic") for tp in (102.0, 104.0)]
    assert episodes[0].episode_id == episodes[1].episode_id
    evaluator = PolicyEvaluator(max_forward=1)
    expected = [evaluator.evaluate(ep, "intrabar_fixed").outcome for ep in episodes]
    assert expected == ["TP_HIT", "TIMEOUT"]
    result = EpisodeQuery(episodes).join_labels("intrabar_fixed", evaluator).run()
    assert result.label_values("outcome") == expected, (
        "duplicate ID caused the second geometry's label to overwrite the first"
    )
