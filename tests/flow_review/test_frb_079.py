"""FRB-079: the P2 floor permits incumbent rounding and absolute MAE heat.

tests/research/episodes/test_policy_parity_corpus.py compares net returns within
1e-6 and compares path_mae_r_heat to abs(LabelSet.mae_r). Exact equality and
equal MAE signs are therefore not the established acceptance contract.
"""
from types import SimpleNamespace

import pytest

from research.clean_labels.protocol import EXIT_MODEL
from research.episodes.builder import build_episode
from research.episodes.policy import PolicyEvaluator
from research.episodes.schema import EntrySnapshot


def test_net_return_and_signed_mae_meet_p2_comparison_contract():
    bars = [SimpleNamespace(index=i, timestamp=str(i), open=100.0,
                            high=100.4, low=99.8, close=100.1234567, volume=1.0)
            for i in range(2)]
    ep = build_episode(instrument="T", population="CUSTOM", candles=bars,
                       entry=EntrySnapshot(0, "0", "long", 100.0, 98.0, 104.0),
                       max_forward=1, protocol_hash="synthetic")
    label = PolicyEvaluator(max_forward=1, cost_bps=1.1234567).evaluate(ep, EXIT_MODEL)
    # Frozen synthetic expectation at the incumbent's six decimal places.
    assert abs(label.rr_net - 0.056083) < 1e-6
    assert label.mae_r < 0
    assert abs(label.mae_r) == pytest.approx(0.1, abs=1e-6)
