"""FRB-069: label permutation must preserve complete source blocks."""
import pandas as pd
import pytest

from research.oracle import scan


@pytest.mark.xfail(strict=True, reason="FRB-069")
def test_unequal_blocks_are_permuted_intact(monkeypatch):
    df = pd.DataFrame({"_pos": [0, 1, 2, 4, 5], "state": [0, 1, 0, 1, 0],
                       "y_R_net": [10, 11, 20, 30, 31], "y_win": [0, 1, 0, 1, 1]})
    received = []

    def recorder(frame, *args, **kwargs):
        received.append(frame.copy())
        return pd.DataFrame()

    monkeypatch.setattr(scan, "l3_conjunctions", recorder)
    scan.l3_permutation_null(df, ["state"], horizon=2, n_perm=5, n_boot=1, seed=0)
    source = {tuple(zip(g.y_R_net, g.y_win)) for _, g in df.groupby(df._pos // 2)}
    assert len(received) == 6
    for permuted in received[1:]:
        for block_id, group in permuted.groupby(permuted._pos // 2):
            labels = tuple(zip(group.y_R_net, group.y_win))
            assert labels in source, f"destination block {block_id} splices source labels: {labels}"
