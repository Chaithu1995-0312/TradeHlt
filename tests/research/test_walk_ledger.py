"""Walk ledger (population tier): rows equal the walk authority, and the stamp never lies.

Three independent checks of the rows: (1) each sampled row equals a direct `walk_prices` +
`level_touches` call; (2) an independent naive twin (its own bar loop, no walk authority) agrees
on outcome, exit bar and R for EVERY row; (3) production alignment: a TP_HIT row's target level
is a production fill on the exit bar. The stamp tests prove FRESH/STALE/ABSENT.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
import pytest

from research.measurement import walk_ledger as wl
from research.measurement.forward_walk import AdverseFill, level_touches, walk_prices
from research.oracle.labeler import Bar
from utils.parquet_store import ABSENT, FRESH, STALE


# ── fixtures ────────────────────────────────────────────────────────────────────

def _frame(n: int = 400, seed: int = 7, gaps: bool = True) -> pd.DataFrame:
    """Random-walk OHLC with occasional overnight gaps (so gap fills occur) and exact ties."""
    rng = np.random.default_rng(seed)
    px = 100.0
    rows = []
    for i in range(n):
        gap = rng.normal(0, 1.5) if (gaps and i % 37 == 0) else 0.0
        o = px + gap
        step = rng.normal(0, 0.8)
        c = o + step
        hi = max(o, c) + abs(rng.normal(0, 0.5))
        lo = min(o, c) - abs(rng.normal(0, 0.5))
        rows.append((pd.Timestamp("2025-01-01") + pd.Timedelta(minutes=15 * i), o, hi, lo, c, 100.0))
        px = c
    return pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])


class FakeCorpus:
    def __init__(self, frame: pd.DataFrame, sha: str = "a" * 64, instrument: str = "TEST",
                 timeframe: str = "M15"):
        self._frame = frame
        self.sha256 = sha
        self.identity = f"sha256:{sha}"
        self.dataset_id = None
        self.instrument = instrument
        self.timeframe = timeframe
        self.n_rows = len(frame)
        self.clock = None

    def frame(self, **_kw) -> pd.DataFrame:
        return self._frame.copy()


def _source(frame: pd.DataFrame, tag: str = "t1", mult: float = 1.0) -> wl.RiskSource:
    """Risk = rolling mean of high-low (NaN for the first 9 bars), scaled. Test-only source."""
    def compute(_corpus, raw):
        return ((raw["high"] - raw["low"]).rolling(10).mean() * mult).to_numpy(dtype="float64")
    return wl.RiskSource("test_range10", {"tag": tag, "mult": mult}, compute)


def _risk(frame: pd.DataFrame, spec: wl.PopulationSpec, src: wl.RiskSource) -> np.ndarray:
    return np.asarray(src.compute(None, frame), dtype="float64") * spec.stop_atr


def _bars(frame: pd.DataFrame) -> list:
    return [Bar(high=float(h), low=float(lo), close=float(c), open=float(o), index=i)
            for i, (o, h, lo, c) in enumerate(zip(frame["open"], frame["high"], frame["low"],
                                                  frame["close"]))]


def _naive(direction, entry, risk, fut, target_r, horizon, model_gaps):
    """An independent walk: its own loop, SL first on a shared bar, adverse gap fill."""
    sgn = 1.0 if direction == "long" else -1.0
    stop = entry - sgn * risk
    tp = entry + sgn * target_r * risk
    bars = fut[:horizon]
    for k, b in enumerate(bars, start=1):
        sl_hit = b.low <= stop if direction == "long" else b.high >= stop
        tp_hit = b.high >= tp if direction == "long" else b.low <= tp
        if sl_hit:
            fill = stop
            if model_gaps and ((direction == "long" and b.open <= stop)
                               or (direction == "short" and b.open >= stop)):
                fill = b.open
            return "SL_HIT", k, sgn * (fill - entry) / risk
        if tp_hit:
            return "TP_HIT", k, target_r
    return "TIMEOUT", len(bars), sgn * (bars[-1].close - entry) / risk


# ── rows equal the walk authority ───────────────────────────────────────────────

def test_rows_equal_direct_walk_calls():
    frame = _frame()
    spec = wl.PopulationSpec()
    src = _source(frame)
    risk = _risk(frame, spec, src)
    led = wl.build_population(frame, risk, spec)
    bars = _bars(frame)
    assert len(led) > 0
    for _, r in led.sample(60, random_state=1).iterrows():
        i, d, rk, e = int(r.bar_index), r.direction, float(r.risk), float(r.entry)
        sgn = 1.0 if d == "long" else -1.0
        fut = bars[i + 1:i + 41]
        pw = walk_prices(d, e, e - sgn * rk, e + sgn * 2.0 * rk, fut, entry_index=i,
                         risk_distance=rk, max_forward=40, adverse_fill=AdverseFill(0.0, True))
        t = level_touches(d, e, rk, fut, (1.0, 1.5, 2.0, 3.0), entry_index=i, max_forward=40,
                          stop_r=-1.0)
        assert r.outcome == pw.outcome.outcome
        assert r.exit_bar == pw.outcome.duration_candles
        assert r.rr == pytest.approx(pw.outcome.rr_achieved, abs=5e-5)
        assert r.exit_price == pytest.approx(pw.exit_price)
        assert bool(r.gapped) == pw.gapped
        assert r.stop_level == pytest.approx(pw.stop_level)
        for lb, lt in zip(("1", "1p5", "2", "3"), t.levels):
            got = r[f"r{lb}_bar"]
            assert (None if pd.isna(got) else int(got)) == lt.bar
            assert r[f"r{lb}_order"] == lt.order
            assert bool(r[f"r{lb}_fill"]) == lt.production_fill
        assert (None if pd.isna(r.stop_bar) else int(r.stop_bar)) == t.stop.bar
        assert r.mfe_h_r == pytest.approx(t.mfe / rk) and r.mae_h_r == pytest.approx(t.mae / rk)


@pytest.mark.parametrize("gaps", [True, False])
def test_every_row_matches_independent_naive_walk(gaps):
    frame = _frame(n=500, seed=11)
    spec = wl.PopulationSpec(model_gaps=gaps)
    src = _source(frame)
    led = wl.build_population(frame, _risk(frame, spec, src), spec)
    bars = _bars(frame)
    bad = []
    for r in led.itertuples():
        i, d = int(r.bar_index), r.direction
        want = _naive(d, float(r.entry), float(r.risk), bars[i + 1:], 2.0, 40, gaps)
        got = (r.outcome, int(r.exit_bar), float(r.rr))
        if not (got[0] == want[0] and got[1] == want[1] and got[2] == pytest.approx(want[2], abs=1e-9)):
            bad.append((i, d, got, want))
    assert not bad, bad[:3]


def test_gap_fill_changes_rr_but_not_outcome_or_bar():
    frame = _frame(n=600, seed=3)
    src = _source(frame)
    on = wl.build_population(frame, _risk(frame, wl.PopulationSpec(), src), wl.PopulationSpec())
    off_spec = wl.PopulationSpec(model_gaps=False)
    off = wl.build_population(frame, _risk(frame, off_spec, src), off_spec)
    assert (on["outcome"].to_numpy() == off["outcome"].to_numpy()).all()
    assert (on["exit_bar"].to_numpy() == off["exit_bar"].to_numpy()).all()
    assert on["gapped"].any() and not off["gapped"].any()
    sl = on["outcome"] == "SL_HIT"
    assert (off.loc[sl, "rr"].round(9) == -1.0).all()            # nominal fixed-stop -1R
    assert (on.loc[sl, "rr"] <= off.loc[sl, "rr"] + 1e-12).all()  # a gap is never favourable


def test_tp_hit_exit_bar_is_the_production_fill_bar():
    frame = _frame(n=600, seed=5)
    spec = wl.PopulationSpec()
    led = wl.build_population(frame, _risk(frame, spec, _source(frame)), spec)
    tp = led[led["outcome"] == "TP_HIT"]
    assert len(tp) > 10
    assert tp["r2_fill"].all()
    assert (tp["r2_bar"].astype(int) == tp["exit_bar"]).all()
    assert (tp["rr"].round(9) == 2.0).all() and (tp["r_nominal"] == 2.0).all()
    assert (tp["r2_order"] == "before_stop").all() or tp["r2_order"].isin(
        ["before_stop", "no_stop_touch"]).all()


def test_same_bar_touch_is_flagged_not_a_fill():
    # one entry bar then a bar spanning both stop and 2R target
    rows = [(0, 100.0, 100.5, 99.5, 100.0)] * 12
    rows.append((12, 100.0, 100.5, 99.5, 100.0))            # decision bar i=12, risk = 1.0
    rows.append((13, 100.0, 103.0, 98.0, 100.0))            # touches 98 (stop) and 102 (2R) at once
    rows.extend([(14 + k, 100.0, 100.4, 99.6, 100.0) for k in range(5)])
    frame = pd.DataFrame(
        [(pd.Timestamp("2025-01-01") + pd.Timedelta(minutes=15 * k), o, h, lo, c, 1.0)
         for k, (_, o, h, lo, c) in enumerate(rows)],
        columns=["timestamp", "open", "high", "low", "close", "volume"])
    spec = wl.PopulationSpec()
    risk = np.full(len(frame), np.nan)
    risk[12] = 1.0
    led = wl.build_population(frame, risk, spec)
    long = led[(led.bar_index == 12) & (led.direction == "long")].iloc[0]
    assert long.outcome == "SL_HIT" and long.exit_bar == 1      # stop first on a shared bar
    assert long.r2_bar == 1 and long.r2_order == "same_bar_as_stop"
    assert not long.r2_fill                                      # production would not fill TP2


def test_tail_rows_are_censored_and_last_bar_has_no_row():
    frame = _frame(n=120, seed=2)
    spec = wl.PopulationSpec()
    led = wl.build_population(frame, _risk(frame, spec, _source(frame)), spec)
    assert led["bar_index"].max() == len(frame) - 2              # last bar has no future
    last_full = len(frame) - 1 - 40          # bar i has 40 future bars iff i + 40 <= n - 1
    tail = led[led["bar_index"] > last_full]
    assert len(tail) > 0 and tail["censored"].all() and (tail["bars_walked"] < 40).all()
    head = led[led["bar_index"] <= last_full]
    assert len(head) > 0 and not head["censored"].any() and (head["bars_walked"] == 40).all()


def test_unpriceable_bars_are_excluded_and_both_directions_present():
    frame = _frame(n=200)
    spec = wl.PopulationSpec()
    risk = _risk(frame, spec, _source(frame))
    led = wl.build_population(frame, risk, spec)
    assert led["bar_index"].min() == 9                           # rolling(10) priceable from bar 9
    counts = led.groupby("bar_index")["direction"].nunique()
    assert (counts == 2).all()
    assert led.duplicated(["bar_index", "direction"]).sum() == 0


def test_no_lookahead_rows_depend_only_on_past_and_future_after_entry():
    frame = _frame(n=300, seed=9)
    spec = wl.PopulationSpec()
    src = _source(frame)
    base = wl.build_population(frame, _risk(frame, spec, src), spec)
    # changing bars at/before bar 100 must not change any row whose entry bar is > 100
    mutated = frame.copy()
    mutated.loc[:100, ["open", "high", "low", "close"]] += 5.0
    # risk (a function of the trailing window) is held identical so only the walk is under test
    other = wl.build_population(mutated, _risk(frame, spec, src), spec)
    # entry price comes from close[i]; rows entering after bar 100+10 are unaffected
    a = base[base.bar_index > 120].reset_index(drop=True)
    b = other[other.bar_index > 120].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_levels_must_contain_target_and_be_valid():
    with pytest.raises(ValueError):
        wl.PopulationSpec(target_r=2.0, levels_r=(1.0, 3.0))
    with pytest.raises(ValueError):
        wl.PopulationSpec(levels_r=(2.0, 1.0))
    with pytest.raises(ValueError):
        wl.PopulationSpec(stop_atr=0.0)


# ── stamp: FRESH / STALE / ABSENT ───────────────────────────────────────────────

def test_ensure_builds_then_serves_without_rebuilding(tmp_path, monkeypatch):
    frame = _frame()
    corpus, spec, src = FakeCorpus(frame), wl.PopulationSpec(), _source(frame)
    assert wl.status(corpus, spec, src, root=tmp_path)[0] == ABSENT
    built = []
    real = wl.build_population
    monkeypatch.setattr(wl, "build_population", lambda *a, **k: built.append(1) or real(*a, **k))
    first = wl.ensure(corpus, spec, risk_source=src, root=tmp_path)
    assert wl.status(corpus, spec, src, root=tmp_path)[0] == FRESH
    second = wl.ensure(corpus, spec, risk_source=src, root=tmp_path)
    assert len(built) == 1                                       # second call read the cache
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(first.drop(columns=[]), wl.read(corpus, spec, src, root=tmp_path))


@pytest.mark.parametrize("what", ["corpus", "spec", "risk_tag", "walk_code", "ledger_code", "tamper"])
def test_stamp_change_makes_the_ledger_stale(tmp_path, monkeypatch, what):
    frame = _frame()
    corpus, spec, src = FakeCorpus(frame), wl.PopulationSpec(), _source(frame)
    wl.ensure(corpus, spec, risk_source=src, root=tmp_path)
    assert wl.status(corpus, spec, src, root=tmp_path)[0] == FRESH
    if what == "corpus":
        corpus = FakeCorpus(frame, sha="b" * 64)
    elif what == "spec":
        # a different horizon is a different slot, so it is ABSENT not STALE; keep the slot and
        # change a stamp field outside the slot instead
        corpus = FakeCorpus(frame.iloc[:-1])
    elif what == "risk_tag":
        src = _source(frame, tag="t2")
    elif what == "walk_code":
        monkeypatch.setattr(wl, "walk_authority_hash", lambda: "0" * 64)
    elif what == "ledger_code":
        monkeypatch.setattr(wl, "ledger_code_hash", lambda: "1" * 64)
    elif what == "tamper":
        pq = next(tmp_path.rglob("population_*.parquet"))
        pq.write_bytes(pq.read_bytes() + b"x")
    state, why = wl.status(corpus, spec, src, root=tmp_path)
    assert state in (STALE, ABSENT), (state, why)
    if what in ("corpus", "walk_code", "ledger_code", "tamper"):
        assert state == STALE, why
    with pytest.raises(wl.LedgerError):
        wl.read(corpus, spec, src, root=tmp_path)


def test_different_geometry_is_its_own_slot_and_both_stay_fresh(tmp_path):
    frame = _frame()
    corpus, src = FakeCorpus(frame), _source(frame)
    a, b = wl.PopulationSpec(), wl.PopulationSpec(target_r=3.0)
    wl.ensure(corpus, a, risk_source=src, root=tmp_path)
    wl.ensure(corpus, b, risk_source=src, root=tmp_path)
    assert wl.status(corpus, a, src, root=tmp_path)[0] == FRESH
    assert wl.status(corpus, b, src, root=tmp_path)[0] == FRESH
    ra, rb = wl.read(corpus, a, src, root=tmp_path), wl.read(corpus, b, src, root=tmp_path)
    assert (ra["r2_bar"].fillna(-1) == rb["r2_bar"].fillna(-1)).all()   # touches are geometry-equal
    assert not (ra["outcome"] == rb["outcome"]).all()                   # the walked target differs


def test_rebuild_after_stale_keeps_the_old_parquet(tmp_path, monkeypatch):
    frame = _frame()
    corpus, spec, src = FakeCorpus(frame), wl.PopulationSpec(), _source(frame)
    wl.ensure(corpus, spec, risk_source=src, root=tmp_path)
    old = set(tmp_path.rglob("population_*.parquet"))
    monkeypatch.setattr(wl, "walk_authority_hash", lambda: "2" * 64)
    wl.ensure(corpus, spec, risk_source=src, root=tmp_path)
    now = set(tmp_path.rglob("population_*.parquet"))
    assert old < now and len(now) == len(old) + 1                # superseded file is kept
    assert wl.status(corpus, spec, src, root=tmp_path)[0] == FRESH


def test_manifest_records_what_the_rows_depend_on(tmp_path):
    import json

    frame = _frame()
    corpus, spec, src = FakeCorpus(frame), wl.PopulationSpec(), _source(frame)
    wl.ensure(corpus, spec, risk_source=src, root=tmp_path)
    ptr = next(tmp_path.rglob("population_*.json"))
    m = json.loads(ptr.read_text(encoding="utf-8"))
    st = m["stamp"]
    assert st["corpus_sha256"] == "a" * 64 and st["risk_basis"] == "test_range10"
    assert st["walk_authority_sha256"] == wl.walk_authority_hash()
    assert st["spec"]["target_r"] == 2.0 and st["spec"]["levels_r"] == [1.0, 1.5, 2.0, 3.0]
    assert m["rows"] > 0 and m["cost_model"].startswith("none")
    assert dataclasses.asdict(spec)["model_gaps"] is True


# ── H4 projection of an admitted M15 corpus ─────────────────────────────────────

class M15Parent(FakeCorpus):
    """A synthetic admitted-M15 stand-in: weekday-only continuous M15 in a fixed-offset winter
    window (no DST change), with the real XAUUSD market calendar."""

    def __init__(self, sha: str = "c" * 64, weeks: int = 6):
        rng = np.random.default_rng(21)
        ts = pd.date_range("2025-01-06 00:00", periods=weeks * 7 * 96, freq="15min")
        ts = ts[ts.weekday < 5]
        px, rows = 2600.0, []
        for t in ts:
            o = px
            c = o + rng.normal(0, 1.2)
            rows.append((t, o, max(o, c) + abs(rng.normal(0, 0.6)), min(o, c) - abs(rng.normal(0, 0.6)),
                         c, 100.0))
            px = c
        super().__init__(pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"]),
                         sha=sha, instrument="XAUUSD", timeframe="M15")

    @property
    def calendar(self):
        from features.market_calendar import calendar_for_instrument
        return calendar_for_instrument(self.instrument)


def test_h4_projection_equals_independent_m15_aggregation():
    parent = M15Parent()
    proj = wl.HtfProjection(parent, "H4")
    h4 = proj.frame()
    m15 = parent.frame()
    assert len(h4) > 100 and proj.frame_rows == len(h4)
    bad = []
    for r in h4.itertuples():
        kids = m15[(m15["timestamp"] >= r.timestamp) & (m15["timestamp"] < r.timestamp + pd.Timedelta(hours=4))]
        if not (len(kids) == r.n_children and r.open == kids["open"].iloc[0]
                and r.close == kids["close"].iloc[-1] and r.high == kids["high"].max()
                and r.low == kids["low"].min()):
            bad.append((r.timestamp, r.n_children, len(kids)))
    assert not bad, bad[:3]
    assert (h4["available_at"] > h4["timestamp"]).all()
    assert h4["atr_14_raw"].notna().sum() > 50


def test_h4_ledger_builds_on_the_projection_and_never_goes_stale_silently(tmp_path, monkeypatch):
    parent = M15Parent()
    proj = wl.HtfProjection(parent, "H4")
    src = wl.pipeline_risk_source()
    spec = wl.PopulationSpec(horizon=10)
    led = wl.ensure(proj, spec, risk_source=src, root=tmp_path)
    assert wl.status(proj, spec, src, root=tmp_path)[0] == FRESH
    assert next(tmp_path.rglob("population_*.json")).parent.name == "XAUUSD_H4"
    assert {"entry_children", "decision_at"} <= set(led.columns) and len(led) > 100
    assert (led["decision_at"] > led["ts"]).all()
    # rows still equal the direct walk on H4 bars
    h4 = proj.frame()
    bars = _bars(h4)
    for _, r in led.sample(25, random_state=3).iterrows():
        i, d, rk, e = int(r.bar_index), r.direction, float(r.risk), float(r.entry)
        sgn = 1.0 if d == "long" else -1.0
        pw = walk_prices(d, e, e - sgn * rk, e + sgn * 2.0 * rk, bars[i + 1:i + 11], entry_index=i,
                         risk_distance=rk, max_forward=10, adverse_fill=AdverseFill(0.0, True))
        assert r.outcome == pw.outcome.outcome and r.exit_bar == pw.outcome.duration_candles
    # a different parent byte-identity is a different derived corpus -> STALE
    other = wl.HtfProjection(M15Parent(sha="d" * 64), "H4")
    assert other.sha256 != proj.sha256
    assert wl.status(other, spec, src, root=tmp_path)[0] == STALE
    # the resampler's source is part of the identity
    monkeypatch.setattr(wl, "_file_sha256_normalized", lambda p: "9" * 64)
    assert wl.HtfProjection(parent, "H4").sha256 != proj.sha256


def test_projection_rejects_a_non_m15_parent_and_unknown_rule():
    parent = M15Parent()
    with pytest.raises(ValueError):
        wl.HtfProjection(parent, "H3")
    parent.timeframe = "H1"
    with pytest.raises(wl.LedgerError):
        wl.HtfProjection(parent, "H4")


def test_hashes_ignore_line_endings(tmp_path):
    a, b = tmp_path / "a.py", tmp_path / "b.py"
    a.write_bytes(b"x = 1\ny = 2\n")
    b.write_bytes(b"x = 1\r\ny = 2\r\n")
    assert wl._file_sha256_normalized(a) == wl._file_sha256_normalized(b)
