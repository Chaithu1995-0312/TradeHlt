"""SB-03 / Wave 2b: declared market closures and calendar-aware contiguity (market_calendar).

fx_metals closes for the daily break (NY 17:00-18:00) and Fri 17:00 -> Sun 18:00 NY; crypto never
closes. A gap that is exactly a declared closure is not a data gap; a holiday early close or a missing
mid-session bar still is. Times below are canonical UTC (naive); NY offsets: EDT -4 (summer), EST -5.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from features.market_calendar import (                                   # noqa: E402
    CALENDAR_RELPATH, CalendarSpec, Closures, calendar_for_instrument, load_calendars,
)

FX = calendar_for_instrument("XAUUSD")
CRYPTO = calendar_for_instrument("BTCUSDT")


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text)


def consecutive(cal, a: str, b: str) -> bool:
    return cal.is_consecutive(utc(a), utc(b), 15)


def test_the_instrument_classifier_picks_the_declared_calendars():
    assert FX.name == "fx_metals" and FX.closures.any
    assert CRYPTO.name == "crypto" and not CRYPTO.closures.any


# ── closures that ARE expected (not gaps) ────────────────────────────────────

@pytest.mark.parametrize("last,first", [
    ("2026-07-14 20:45", "2026-07-14 22:00"),     # EDT: 16:45 NY -> 18:00 NY, Tuesday
    ("2026-01-14 21:45", "2026-01-14 23:00"),     # EST: same wall rule, one hour later in UTC
    ("2026-07-17 20:45", "2026-07-19 22:00"),     # Fri 16:45 NY -> Sun 18:00 NY (EDT)
    ("2026-01-16 21:45", "2026-01-18 23:00"),     # the same weekend in EST
])
def test_daily_break_and_weekend_are_not_gaps(last, first):
    assert consecutive(FX, last, first)


@pytest.mark.parametrize("last,first", [
    ("2026-03-06 21:45", "2026-03-08 22:00"),     # US DST starts Sun 02:00 NY: elapsed gap is 2d00:15
    ("2026-10-30 20:45", "2026-11-01 23:00"),     # US DST ends: elapsed gap is 2d02:15
])
def test_dst_transition_weekends_follow_the_wall_rule_not_the_elapsed_time(last, first):
    assert consecutive(FX, last, first)


def test_a_normal_next_bar_is_consecutive_and_an_hour_in_the_break_is_not_skipped():
    assert consecutive(FX, "2026-07-14 12:00", "2026-07-14 12:15")
    # the first bar after 16:45 NY is NOT 17:00 NY (inside the break) ...
    assert not consecutive(FX, "2026-07-14 20:45", "2026-07-14 21:00")
    # ... and NOT 17:15 either
    assert not consecutive(FX, "2026-07-14 20:45", "2026-07-14 21:15")


# ── wider bars: a bar that opens in the break but trades after it exists ─────

@pytest.mark.parametrize("bar,last,first", [
    (240, "2026-07-14 17:00", "2026-07-14 21:00"),   # H4 wall 20:00 -> wall 00:00 bar (trades 01:00-04:00)
    (240, "2026-07-14 21:00", "2026-07-15 01:00"),   # wall 00:00 -> 04:00
    (240, "2026-07-17 17:00", "2026-07-19 21:00"),   # Fri last H4 -> Mon wall 00:00 (Sun 17:00 NY)
    (1440, "2026-07-13 21:00", "2026-07-14 21:00"),  # D1 Tue -> Wed (both open at wall 00:00)
    (1440, "2026-07-16 21:00", "2026-07-19 21:00"),  # D1 Fri -> Mon across the weekend
    (60, "2026-07-14 20:00", "2026-07-14 22:00"),    # H1 skips the fully-closed 21:00 UTC hour
])
def test_wider_bars_opening_in_the_break_are_expected(bar, last, first):
    assert FX.is_consecutive(utc(last), utc(first), bar)


@pytest.mark.parametrize("bar,last,first", [
    (240, "2026-07-14 17:00", "2026-07-15 01:00"),   # one H4 bar missing
    (1440, "2026-07-13 21:00", "2026-07-15 21:00"),  # one trading day missing
    (60, "2026-07-14 20:00", "2026-07-14 21:00"),    # an H1 bar wholly inside the break
])
def test_wider_bar_gaps_stay_gaps(bar, last, first):
    assert not FX.is_consecutive(utc(last), utc(first), bar)


# ── gaps that stay gaps ──────────────────────────────────────────────────────

@pytest.mark.parametrize("last,first,why", [
    ("2026-07-14 18:15", "2026-07-14 22:00", "holiday early close: 14:15 NY -> 18:00 NY"),
    ("2026-07-14 12:00", "2026-07-14 12:30", "a missing mid-session bar"),
    ("2026-07-16 20:45", "2026-07-19 22:00", "Thu 16:45 -> Sun 18:00: a whole Friday missing"),
    ("2026-07-14 20:45", "2026-07-15 22:00", "the break plus a whole extra session missing"),
    ("2026-07-14 12:15", "2026-07-14 12:00", "out of order"),
    ("2026-07-14 12:00", "2026-07-14 12:00", "the same bar twice"),
])
def test_holidays_holes_and_disorder_remain_gaps(last, first, why):
    assert not consecutive(FX, last, first), why


# ── 24x7 calendars are exact-one-bar ─────────────────────────────────────────

def test_crypto_is_exact_one_bar():
    assert consecutive(CRYPTO, "2026-07-14 12:00", "2026-07-14 12:15")
    assert not consecutive(CRYPTO, "2026-07-14 12:00", "2026-07-14 12:30")
    assert not consecutive(CRYPTO, "2026-07-17 20:45", "2026-07-19 22:00")   # a weekend is NOT a closure here


# ── the declaration is strict, with no silent defaults ───────────────────────

def _write(tmp_path, closures):
    spec = {"timezone": "America/New_York", "day_start": "17:00"}
    if closures is not ...:
        spec["closures"] = closures
    path = tmp_path / "cal.json"
    path.write_text(json.dumps({"schema_version": "1.1.0", "calendars": {"x": spec}}), encoding="utf-8")
    return str(path)


def _load(path):
    return load_calendars.__wrapped__(path)        # bypass the lru_cache


def test_a_calendar_without_closures_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="must declare closures"):
        _load(_write(tmp_path, ...))


@pytest.mark.parametrize("closures,match", [
    ({"daily": None}, "must declare closures"),
    ({"daily": None, "closed_weekdays": ["Funday"]}, "closed_weekdays"),
    ({"daily": None, "closed_weekdays": ["Sat", "Sat"]}, "closed_weekdays"),
    ({"daily": {"start": "01:00", "end": "00:00"}, "closed_weekdays": []}, "before end"),
    ({"daily": {"start": "00:00"}, "closed_weekdays": []}, "HH:MM"),
])
def test_malformed_closures_are_refused(tmp_path, closures, match):
    with pytest.raises(ValueError, match=match):
        _load(_write(tmp_path, closures))


def test_a_valid_declaration_round_trips(tmp_path):
    cal = _load(_write(tmp_path, {"daily": {"start": "00:00", "end": "01:00"},
                                  "closed_weekdays": ["Sun", "Sat"]}))["x"]
    assert cal.closures.closed_weekdays == (5, 6) and cal.closures.any
    assert CalendarSpec("utc", "UTC", "00:00").closures == Closures()


def test_the_shipped_declaration_matches_its_documented_shape():
    raw = json.loads((ROOT / CALENDAR_RELPATH).read_text(encoding="utf-8"))
    assert raw["calendars"]["fx_metals"]["closures"] == {
        "daily": {"start": "00:00", "end": "01:00"}, "closed_weekdays": ["Sat", "Sun"]}
    assert raw["calendars"]["crypto"]["closures"] == {"daily": None, "closed_weekdays": []}


# ── against the real corpus (skipped where the gitignored data file is absent) ────

def test_real_xauusd_corpus_every_normal_pair_is_consecutive_and_holidays_are_gaps():
    corpus = ROOT / "data" / "mt5" / "XAUUSD_M15.csv"
    if not corpus.exists():
        pytest.skip("data/mt5/XAUUSD_M15.csv absent (gitignored)")
    import pandas as pd
    from data_ingestion import corpus_store as cs
    frame = cs.load(str(corpus), "XAUUSD", sequence_check=False).frame()
    ts = pd.to_datetime(frame["timestamp"])
    if ts.dt.tz is not None:
        ts = ts.dt.tz_convert("UTC").dt.tz_localize(None)
    py = [t.to_pydatetime() for t in ts]
    step = pd.Timedelta(minutes=15).to_pytimedelta()
    normal = [FX.is_consecutive(a, b, 15) for a, b in zip(py, py[1:]) if b - a == step]
    gaps = [(a, FX.is_consecutive(a, b, 15)) for a, b in zip(py, py[1:]) if b - a != step]
    assert normal and all(normal)                                     # never splits a real stream
    accepted = sum(ok for _, ok in gaps)
    assert accepted / len(gaps) > 0.9                                 # daily breaks + weekends (+ DST weekends)
    # Memorial Day 2024 (Mon 27 May): the early close is a gap, not a declared closure
    assert any(a == datetime(2024, 5, 27, 18, 15) and not ok for a, ok in gaps)
