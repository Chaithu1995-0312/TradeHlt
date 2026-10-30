"""FRB-069 v2: size-stratified whole-block label permutation (v1 kept byte-identical)."""
import numpy as np
import pandas as pd
import pytest

from research.oracle import scan


def _recorder(monkeypatch):
    received = []

    def recorder(frame, *args, **kwargs):
        received.append(frame.copy())
        return pd.DataFrame()

    monkeypatch.setattr(scan, "l3_conjunctions", recorder)
    return received


def _block_labels(frame, horizon):
    frame = frame.sort_values("_pos", kind="stable")
    return {int(b): tuple(zip(g.y_R_net, g.y_win)) for b, g in frame.groupby(frame._pos // horizon)}


def _unequal_frame():
    # horizon 3: block 0 -> 3 rows, block 1 -> 2 rows (pos 4 missing), block 2 -> 3 rows,
    # block 3 -> 2 rows, block 4 -> 3 rows, block 5 -> 1 row (final partial block).
    pos = [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15]
    df = pd.DataFrame({"_pos": pos, "state": [i % 2 for i in range(len(pos))],
                       "y_R_net": [100 + p for p in pos], "y_win": [p % 2 for p in pos]})
    # Rows deliberately NOT in _pos order: v2 must not depend on frame order.
    return df.sample(frac=1.0, random_state=3).reset_index(drop=True)


def test_v2_moves_whole_blocks_between_equal_sizes_only(monkeypatch):
    received = _recorder(monkeypatch)
    df = _unequal_frame()
    scan.l3_permutation_null_v2(df, ["state"], horizon=3, n_perm=40, n_boot=1, seed=0)
    assert len(received) == 41
    source = _block_labels(df, 3)
    moved = False
    for permuted in received[1:]:
        dest = _block_labels(permuted, 3)
        assert sorted(dest.values()) == sorted(source.values())  # bijection over blocks
        for b, labels in dest.items():
            assert labels in source.values(), f"block {b} splices labels: {labels}"
            donor = next(k for k, v in source.items() if v == labels)
            assert len(source[donor]) == len(source[b])  # equal-size stratum only
            moved |= donor != b
        # states never move
        assert (permuted.sort_values("_pos").state.to_numpy()
                == df.sort_values("_pos").state.to_numpy()).all()
    assert moved, "40 draws never moved a block: the null is the identity"


def test_v2_xfail_scenario_now_holds(monkeypatch):
    """The exact FRB-069 strict-xfail scenario, run against v2."""
    received = _recorder(monkeypatch)
    df = pd.DataFrame({"_pos": [0, 1, 2, 4, 5], "state": [0, 1, 0, 1, 0],
                       "y_R_net": [10, 11, 20, 30, 31], "y_win": [0, 1, 0, 1, 1]})
    scan.l3_permutation_null_v2(df, ["state"], horizon=2, n_perm=5, n_boot=1, seed=0)
    source = {tuple(zip(g.y_R_net, g.y_win)) for _, g in df.groupby(df._pos // 2)}
    for permuted in received[1:]:
        for _, group in permuted.groupby(permuted._pos // 2):
            assert tuple(zip(group.y_R_net, group.y_win)) in source


def test_singleton_size_stratum_is_fixed_and_reported():
    blocks = np.array([0, 0, 1, 1, 2, 2, 2, 3])          # sizes 2, 2, 3, 1
    pos = np.arange(blocks.size)
    src, diag = scan.size_stratified_block_label_index(blocks, pos, np.random.default_rng(1))
    assert sorted(src.tolist()) == list(range(blocks.size))
    assert src[4:].tolist() == [4, 5, 6, 7]                # size-3 and size-1 blocks fixed
    assert diag == {"n_blocks": 4, "n_size_strata": 3,
                    "blocks_fixed_singleton": 2, "rows_fixed_singleton": 4}


def test_within_block_offset_alignment():
    blocks = np.array([1, 0, 1, 0])                        # interleaved rows
    pos = np.array([3, 1, 2, 0])
    seen = set()
    for s in range(20):
        src, _ = scan.size_stratified_block_label_index(blocks, pos, np.random.default_rng(s))
        # destination position offset k must receive the source block's offset k
        for i in range(4):
            assert pos[src[i]] % 2 == pos[i] % 2
        seen.add(tuple(src.tolist()))
    assert len(seen) == 2                                  # identity and the swap


def test_v2_deterministic_and_end_to_end():
    rng = np.random.default_rng(7)
    pos = np.array([p for p in range(130) if p % 17 != 3])
    df = pd.DataFrame({"_pos": pos, "a": rng.integers(0, 3, pos.size),
                       "b": rng.integers(0, 2, pos.size),
                       "y_R_net": np.round(rng.normal(-0.1, 1.0, pos.size), 4),
                       "y_win": rng.integers(0, 2, pos.size)})
    kw = dict(horizon=4, max_depth=2, min_eff_n=5, n_perm=3, n_boot=20, seed=11)
    a = scan.l3_permutation_null_v2(df, ["a", "b"], **kw)
    b = scan.l3_permutation_null_v2(df, ["a", "b"], **kw)
    assert a == b
    assert a["version"] == "v2" and a["n_perm"] == 3 and len(a["perm_beating_base"]) == 3
    assert 1 / 4 <= a["mc_p_base"] <= 1.0
    assert a["n_rows"] == len(df) and 0.0 <= a["rows_fixed_fraction"] < 1.0


# ── v1 must stay byte-identical (golden values captured from the pre-v2 code) ────────
_V1_SMALL_GOLDEN = [
    [[20, 0], [30, 1], [31, 1], [10, 0], [11, 1]],
    [[30, 1], [31, 1], [20, 0], [10, 0], [11, 1]],
    [[20, 0], [30, 1], [31, 1], [10, 0], [11, 1]],
    [[30, 1], [31, 1], [10, 0], [11, 1], [20, 0]],
    [[10, 0], [11, 1], [30, 1], [31, 1], [20, 0]],
]


def test_v1_permuted_labels_unchanged_on_fixed_seed(monkeypatch):
    received = _recorder(monkeypatch)
    df = pd.DataFrame({"_pos": [0, 1, 2, 4, 5], "state": [0, 1, 0, 1, 0],
                       "y_R_net": [10, 11, 20, 30, 31], "y_win": [0, 1, 0, 1, 1]})
    scan.l3_permutation_null(df, ["state"], horizon=2, n_perm=5, n_boot=1, seed=0)
    got = [f[["y_R_net", "y_win"]].to_numpy().tolist() for f in received[1:]]
    assert got == _V1_SMALL_GOLDEN


def test_v1_full_output_unchanged_on_fixed_seed():
    rng = np.random.default_rng(7)
    pos = np.array([p for p in range(130) if p % 17 != 3])
    df = pd.DataFrame({"_pos": pos, "a": rng.integers(0, 3, pos.size),
                       "b": rng.integers(0, 2, pos.size),
                       "y_R_net": np.round(rng.normal(-0.1, 1.0, pos.size), 4),
                       "y_win": rng.integers(0, 2, pos.size)})
    out = scan.l3_permutation_null(df, ["a", "b"], horizon=4, max_depth=2, min_eff_n=5,
                                   n_perm=3, n_boot=20, seed=11)
    out.pop("interpretation")
    assert out == {
        "n_perm": 3, "real_scored": 11, "real_beating_base": 2, "real_beating_zero": 0,
        "perm_scored": [11, 11, 11], "perm_beating_base": [1, 1, 0],
        "perm_beating_zero": [0, 0, 0], "perm_beating_base_mean": 0.7,
        "perm_beating_zero_mean": 0.0, "excess_ratio_base": 3.0,
    }
    assert "version" not in out


@pytest.mark.parametrize("n_perm", [0])
def test_v2_zero_perms_still_reports_diagnostics(monkeypatch, n_perm):
    _recorder(monkeypatch)
    out = scan.l3_permutation_null_v2(_unequal_frame(), ["state"], horizon=3,
                                      n_perm=n_perm, n_boot=1, seed=0)
    assert out["mc_p_base"] is None
    assert out["n_blocks"] == 6 and out["blocks_fixed_singleton"] == 1
