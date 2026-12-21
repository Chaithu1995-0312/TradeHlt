"""Tests for research.setup_similarity (SCR-551): causality, cold start, scaler freeze, backends."""
from __future__ import annotations

import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from research.setup_similarity.evaluate import AccountReplay, evaluate, random_baseline, r_stats
from research.setup_similarity.gate import (
    COLD,
    SCORED,
    Candidate,
    SetupMemory,
    SimilarityConfig,
    SimilarityGate,
    in_windows,
    load_candidates,
    replay,
)

ROOT = Path(__file__).resolve().parents[2]
T0 = datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc)
FEATS = ["a", "b"]


def _cfg(**kw) -> SimilarityConfig:
    d = {"mode": "replace_session_filter", "k": 3, "min_history": 4, "scaler_fit_n": 4,
         "admit_threshold_r": 0.0, "distance_weighting": "uniform", "backend": "numpy",
         "features": FEATS, "direction_signed_features": ["b"]}
    d.update(kw)
    return SimilarityConfig.from_dict(d)


def _cand(i: int, a: float, b: float, r: float, *, hold_h: float = 1.0, gap_h: float = 2.0,
          session_ok: bool = True, direction: int = 1) -> Candidate:
    o = T0 + timedelta(hours=gap_h * i)
    return Candidate(f"T{i:03d}", direction, o, o + timedelta(hours=hold_h), r, {"a": a, "b": b}, session_ok)


def test_repo_config_loads():
    raw = json.loads((ROOT / "configs/research/setup_similarity.json").read_text(encoding="utf-8"))
    cfg = SimilarityConfig.from_dict(raw)
    assert cfg.k <= cfg.min_history and cfg.scaler_fit_n <= cfg.min_history


@pytest.mark.parametrize("bad", [{"mode": "x"}, {"backend": "faiss"}, {"k": 0}, {"min_history": 2},
                                 {"direction_signed_features": ["zzz"]}])
def test_config_rejects_bad_values(bad):
    with pytest.raises(ValueError):
        _cfg(**bad)


def test_config_requires_keys():
    with pytest.raises(KeyError):
        SimilarityConfig.from_dict({"mode": "veto_only"})


def test_label_invisible_until_closed_strictly_before_open():
    gate = SimilarityGate(_cfg(min_history=4, scaler_fit_n=4))
    past = [_cand(i, i, i, 1.0) for i in range(4)]          # closes at +1h, +3h, +5h, +7h
    for c in past:
        gate.memory.submit(c)
    # opens exactly when T003 closes: T003 must NOT be visible (closed_at < opened_at is strict)
    probe = Candidate("P", 1, past[3].closed_at, past[3].closed_at + timedelta(hours=1), 0.0,
                      {"a": 0.0, "b": 0.0}, True)
    d = gate.decide(probe)
    assert len(gate.memory) == 3 and d.status == COLD
    later = Candidate("Q", 1, past[3].closed_at + timedelta(minutes=15), past[3].closed_at + timedelta(hours=2),
                      0.0, {"a": 0.0, "b": 0.0}, False)
    d2 = gate.decide(later)
    assert len(gate.memory) == 4 and d2.status == SCORED


def test_long_open_trade_does_not_leak_into_later_scores():
    # T000 is a huge winner that closes far in the future; nothing opened before then may see it
    cands = [_cand(0, 0, 0, 50.0, hold_h=1000)] + [_cand(i, 0, 0, -1.0) for i in range(1, 12)]
    decs = replay(cands, _cfg(k=3))
    for d in decs:
        assert "T000" not in d.neighbour_ids
        if d.status == SCORED:
            assert d.score == pytest.approx(-1.0)


def test_cold_start_falls_back_to_session_filter():
    cands = [_cand(i, i, 0, 1.0, session_ok=(i % 2 == 0)) for i in range(6)]
    decs = replay(cands, _cfg())
    cold = [d for d in decs if d.status == COLD]
    assert cold and all(d.admit == (int(d.trade_id[1:]) % 2 == 0) for d in cold)


def test_modes_admit_and_veto():
    good = [_cand(i, 0, 0, 1.0) for i in range(5)]
    probe_off = _cand(10, 0, 0, 0.0, session_ok=False)
    assert replay(good + [probe_off], _cfg(mode="replace_session_filter"))[-1].admit is True
    assert replay(good + [probe_off], _cfg(mode="veto_only"))[-1].admit is False
    bad = [_cand(i, 0, 0, -1.0) for i in range(5)]
    probe_on = _cand(10, 0, 0, 0.0, session_ok=True)
    assert replay(bad + [probe_on], _cfg(mode="veto_only"))[-1].admit is False


def test_nearest_neighbours_drive_the_score():
    # cluster near a=0 wins, cluster near a=10 loses; probe at a=9.5 must score negative
    cands = [_cand(i, 0.0 + 0.1 * i, 0, 1.0) for i in range(5)] + [_cand(5 + i, 10.0 + 0.1 * i, 0, -1.0) for i in range(5)]
    probe = _cand(20, 9.5, 0, 0.0)
    d = replay(cands + [probe], _cfg(k=3, min_history=4))[-1]
    assert d.status == SCORED and d.score == pytest.approx(-1.0)


def test_direction_signed_feature_flips_for_shorts():
    mem = SetupMemory(_cfg())
    long_ = _cand(0, 1.0, 2.0, 0.0, direction=1)
    short = _cand(1, 1.0, 2.0, 0.0, direction=-1)
    assert list(mem.vector(long_)) == [1.0, 2.0] and list(mem.vector(short)) == [1.0, -2.0]


def test_scaler_frozen_after_fit_window():
    gate = SimilarityGate(_cfg(scaler_fit_n=4, min_history=4))
    for i in range(4):
        gate.memory.submit(_cand(i, float(i), float(i), 0.0))
    gate.memory.flush_until(T0 + timedelta(days=1))
    center = gate.memory._center.copy()
    for i in range(4, 10):
        gate.memory.submit(_cand(i, 1000.0, 1000.0, 0.0))
    gate.memory.flush_until(T0 + timedelta(days=2))
    assert (gate.memory._center == center).all()


def test_nan_feature_maps_to_median():
    cands = [_cand(i, float(i), float(i), 1.0) for i in range(5)]
    probe = Candidate("N", 1, T0 + timedelta(days=1), T0 + timedelta(days=1, hours=1), 0.0,
                      {"a": float("nan"), "b": 1.0}, True)
    d = replay(cands + [probe], _cfg())[-1]
    assert d.status == SCORED and d.score == pytest.approx(1.0)


def test_chroma_backend_matches_numpy():
    pytest.importorskip("chromadb")
    rng = random.Random(3)
    cands = [_cand(i, rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1), hold_h=rng.uniform(0.5, 30),
                   direction=rng.choice([1, -1])) for i in range(60)]
    a = replay(cands, _cfg(backend="numpy", k=5, min_history=8, scaler_fit_n=8, distance_weighting="inverse"))
    b = replay(cands, _cfg(backend="chroma", k=5, min_history=8, scaler_fit_n=8, distance_weighting="inverse"))
    assert [d.neighbour_ids for d in a] == [d.neighbour_ids for d in b]
    assert [d.admit for d in a] == [d.admit for d in b]


def _write_trades(path: Path, rows: list[dict]) -> None:
    cols = ["trade_id", "direction", "opened_at", "closed_at", "pnl_rr_net"] + FEATS
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def test_load_candidates_and_naive_timestamp_rejected(tmp_path):
    p = tmp_path / "t.csv"
    _write_trades(p, [{"trade_id": "X1", "direction": "SHORT", "opened_at": "2024-01-02T08:00:00+00:00",
                       "closed_at": "2024-01-02T09:00:00+00:00", "pnl_rr_net": "-0.5", "a": "1", "b": ""}])
    c = load_candidates(p, FEATS, session_windows=[("07:00", "09:59")])
    assert c[0].direction == -1 and c[0].session_ok and c[0].features["b"] != c[0].features["b"]  # NaN
    _write_trades(p, [{"trade_id": "X1", "direction": "LONG", "opened_at": "2024-01-02T08:00:00",
                       "closed_at": "2024-01-02T09:00:00", "pnl_rr_net": "1", "a": "1", "b": "1"}])
    with pytest.raises(ValueError):
        load_candidates(p, FEATS, session_windows=[("07:00", "09:59")])


def test_in_windows_inclusive_minutes():
    w = [("07:00", "09:59")]
    assert in_windows(datetime(2024, 1, 1, 9, 59, tzinfo=timezone.utc), w)
    assert not in_windows(datetime(2024, 1, 1, 10, 0, tzinfo=timezone.utc), w)


def test_random_baseline_and_stats():
    pool = [_cand(i, 0, 0, float(i % 3 - 1)) for i in range(30)]
    a = random_baseline(pool, 10, 0.5, 200, 7)
    assert a == random_baseline(pool, 10, 0.5, 200, 7) and 0 <= a["p_random_ge"] <= 1
    assert r_stats([]) == {"n": 0} and r_stats([1.0, -1.0])["mean_R"] == 0.0


def test_evaluate_end_to_end_with_account_replay():
    rng = random.Random(11)
    harvest = [_cand(i, rng.gauss(0, 1), rng.gauss(0, 1), rng.choice([1.8, -1.0]), gap_h=20,
                     session_ok=rng.random() < 0.5) for i in range(80)]
    base = [c for c in harvest if c.session_ok]
    acct = AccountReplay(ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json", "firm_legal", 90.0)
    rep = evaluate(base, harvest, _cfg(k=5, min_history=10, scaler_fit_n=10), acct=acct, draws=50, seed=1,
                   grid={"k": [3, 5], "admit_threshold_r": [0.0]})
    names = [v["variant"] for v in rep["variants"]]
    assert names == ["baseline_run", "harvest_all", "harvest_session"]
    assert rep["variants"][0]["trades"]["n"] == rep["variants"][2]["trades"]["n"]
    pre = rep["preregistered"]
    assert {p["variant"] for p in pre} == {"knn_replace_session_filter", "knn_veto_only"}
    for p in pre:
        assert p["cold_decisions"] + p["scored_decisions"] == len(harvest)
        assert "account" in p and "account_twin" in p
    assert len(rep["exploratory_grid"]) == 4


def test_chroma_backend_survives_many_gates_in_one_process():
    pytest.importorskip("chromadb")
    cands = [_cand(i, float(i % 7), float(i % 3), 1.0 if i % 2 else -1.0) for i in range(12)]
    for _ in range(5):   # the evaluator builds one gate per variant; collection names must not collide
        replay(cands, _cfg(backend="chroma"))
