"""FRB-088: episode parity must use the ledger's interpolated percentiles."""
import pytest

from research.episodes.projectors.spine import aggregate_path_parity
from research.episodes.schema import (EntrySnapshot, EpisodeProvenance, EpisodeStep,
                                      Observation, OpportunityEpisode)
from runtime.backtest_v2 import _v2_percentile


@pytest.mark.xfail(strict=True, reason="FRB-088")
def test_aggregate_path_parity_uses_runtime_percentile():
    episodes, rows = [], []
    for i, excursion in enumerate([0.0, 10.0]):
        entry = EntrySnapshot(0, "2024-05-22 00:00:00", "long", 100, 99, 120)
        steps = [EpisodeStep(Observation(0, 0, entry.timestamp, 100, 100, 100, 100, 1)),
                 EpisodeStep(Observation(1, 1, "2024-05-22 00:15:00", 100,
                                         100 + excursion, 100, 100, 1))]
        episodes.append(OpportunityEpisode(str(i), "DETECTION_STREAM", "BTCUSDT", "M15",
            entry, steps, EpisodeProvenance(), metadata={"trade_id": str(i)}))
        rows.append({"trade_id": str(i), "duration_candles": "1"})
    survival = {"mfe_rr_p90": _v2_percentile([0.0, 10.0], 90)}
    assert survival["mfe_rr_p90"] == 9.0
    result = aggregate_path_parity(episodes, rows, survival)
    assert result["n"] == 2
    comparison = result["comparison"]["mfe_rr_p90"]
    assert comparison["delta"] == 0, f"episode estimator disagrees with runtime p90: {comparison}"
