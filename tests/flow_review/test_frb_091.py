"""FRB-091: stacked label joins must execute their captured policies."""
import pytest

from research.episodes.query import EpisodeQuery
from research.episodes.schema import EntrySnapshot, EpisodeProvenance, OpportunityEpisode


@pytest.mark.xfail(strict=True, reason="FRB-091")
def test_first_label_join_keeps_its_policy():
    episode = OpportunityEpisode("test", "DETECTION_STREAM", "BTCUSDT", "M15",
        EntrySnapshot(0, "2024-05-22 00:00:00", "long", 100, 99, 102), [], EpisodeProvenance())
    calls, filtered = [], []

    class Recorder:
        def evaluate(self, ep, policy):
            calls.append(policy)
            return policy

    def accept(label):
        filtered.append(label)
        return True

    EpisodeQuery([episode]).join_labels("intrabar_fixed", evaluator=Recorder()).where_label(
        accept, name="record-first-label").join_labels("trailing").run()
    assert (calls, filtered) == (["intrabar_fixed", "trailing"], ["intrabar_fixed"]), (
        f"first join consumed final policy: calls={calls}, filtered={filtered}")
