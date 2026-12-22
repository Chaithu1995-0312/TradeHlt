"""ASIAN-CONT-XAUUSD-M30-V1 (paper only): entries, exits, causality, and that it stays off."""
import copy
import csv
import random
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import research.asian_continuation as ac
from config_layer.crt_engine_v2 import Candle
from features.market_calendar import get_calendar

ROOT = Path(__file__).resolve().parents[2]
SPEC = ac.load_frozen_spec(ROOT)
CAL = get_calendar(SPEC["calendar"])
M15 = timedelta(minutes=15)


def candle(at, o, h, l, c):
    return Candle(timestamp=at, open=o, high=h, low=l, close=c, volume=1.0, index=0)


def flat_days(first=datetime(2024, 1, 8), days=3):
    """Quiet weekdays, 01:00-24:00 market time: every candle 100 +/- 1, closing 100."""
    out = []
    for d in range(days):
        wall = first + timedelta(days=d, hours=1)
        while wall.date() == (first + timedelta(days=d)).date():
            out.append(candle(CAL.to_utc(wall), 100.0, 101.0, 99.0, 100.0))
            wall += M15
    return out


def setup(sign=1):
    """Quiet days, then the quiet start of Thursday and three candles away from 100 past yesterday's extreme."""
    bars = flat_days()
    at = datetime(2024, 1, 11, 1, 0)                                   # UTC, inside the entry hours
    wall = datetime(2024, 1, 11, 1, 0)
    while CAL.to_utc(wall) < at:
        bars.append(candle(CAL.to_utc(wall), 100.0, 101.0, 99.0, 100.0 - 0.1 * sign))
        wall += M15
    price = 100.0
    for _ in range(6):
        nxt = price + 0.25 * sign
        bars.append(candle(at, price, max(price, nxt) + 0.1, min(price, nxt) - 0.1, nxt))
        price, at = nxt, at + M15
    return bars, at


def run(bars, spec=SPEC):
    s = ac.AsianContinuation(spec)
    return s, [e for b in bars for e in s.on_candle(b)]


@pytest.mark.parametrize("sign,direction", [(1, "long"), (-1, "short")])
def test_entry_is_the_mirror_for_buys_and_sells(sign, direction):
    s, events = run(setup(sign)[0])
    assert len(events) == 1 and s.position is events[0]
    p = s.position
    assert p.direction == direction and p.entry == pytest.approx(100 + 1.5 * sign)
    assert p.signal_at == datetime(2024, 1, 11, 2, 0)
    assert (p.entry - p.stop) * sign == pytest.approx(p.risk)
    assert (p.target - p.entry) * sign == pytest.approx(2 * p.risk)


def test_no_entry_when_one_of_three_candles_goes_the_other_way():
    bars, _ = setup()
    bars[-3] = candle(bars[-3].timestamp, 100.75, 101.0, 100.0, 100.4)   # middle candle closes down
    assert run(bars)[1] == []


def test_no_entry_without_a_close_beyond_yesterday_or_outside_the_hours():
    bars, _ = setup()
    bars[-1] = candle(bars[-1].timestamp, 101.0, 101.5, 100.9, 101.0)    # touches past 101, closes at it
    assert run(bars)[1] == []
    spec = copy.deepcopy(SPEC)
    spec["entry"]["utc_open_hour_from"] = 3
    assert run(setup()[0], spec)[1] == []


def _after(bars, at, *ohlc):
    return bars + [candle(at + i * M15, *x) for i, x in enumerate(ohlc)]


@pytest.mark.parametrize("sign", [1, -1])
def test_stop_first_when_one_candle_touches_both(sign):
    bars, at = setup(sign)
    s, events = run(_after(bars, at, (101.5 if sign > 0 else 98.5, 300, -100, 100), (100, 100, 100, 100)))
    trade = events[-1]
    assert trade.exit_kind == "SL_HIT" and trade.exit_price == trade.stop and trade.gross_r == pytest.approx(-1)
    assert trade.net_r == pytest.approx(-1 - 0.35 / abs(trade.entry - trade.stop))
    assert s.position is None


def test_a_gap_through_the_stop_fills_at_the_open():
    bars, at = setup()
    trade = run(_after(bars, at, (80, 81, 79, 80), (80, 80, 80, 80)))[1][-1]
    assert trade.exit_kind == "SL_HIT" and trade.exit_price == 80 and trade.gross_r < -1


def test_target_pays_two_r_less_the_limit_order_cost():
    bars, at = setup()
    trade = run(_after(bars, at, (101.5, 300, 101.4, 200), (200, 200, 200, 200)))[1][-1]
    assert trade.exit_kind == "TP_HIT" and trade.gross_r == pytest.approx(2)
    assert trade.net_r == pytest.approx(2 - 0.26 / abs(trade.entry - trade.stop))


def test_time_exit_after_48_candles_charges_swap_nights():
    bars, at = setup()
    s, events = run(_after(bars, at, *[(101.5, 101.6, 101.4, 101.5)] * 95))
    assert len(events) == 1 and s.position is not None
    trade = s.on_candle(candle(at + 95 * M15, 101.5, 101.6, 101.4, 101.5))[0]
    assert trade.exit_kind == "TIMEOUT" and trade.nights == 1
    assert trade.net_r == pytest.approx((-0.35 - 1.07151) / abs(trade.entry - trade.stop))


def walk(seed=7, days=60):
    """A drifting random walk with weekends and some missing candles."""
    rng, price, out, wall = random.Random(seed), 2000.0, [], datetime(2024, 1, 8, 1, 0)
    end, drift = wall + timedelta(days=days), 0.0
    while wall < end:
        if wall.weekday() < 5 and wall.hour >= 1 and rng.random() > 0.01:
            if rng.random() < 0.05:
                drift = rng.choice((-0.6, 0.0, 0.6))
            o, c = price, price + drift + rng.gauss(0, 1)
            out.append(candle(CAL.to_utc(wall), o, max(o, c) + rng.random(), min(o, c) - rng.random(), c))
            price = c
        wall += M15
    return out


def plain(bars):
    """The rule written out as a batch over whole lists, sharing no code with the strategy but the calendar."""
    groups = {}
    for b in bars:
        w = CAL.wall(b.timestamp)
        groups.setdefault(w.replace(minute=w.minute // 30 * 30), []).append(b)
    t = sorted(groups)
    o, c = [groups[k][0].open for k in t], [groups[k][-1].close for k in t]
    h, l = [max(b.high for b in groups[k]) for k in t], [min(b.low for b in groups[k]) for k in t]
    days = sorted({k.date() for k in t})
    hi = {d: max(h[i] for i, k in enumerate(t) if k.date() == d) for d in days}
    lo = {d: min(l[i] for i, k in enumerate(t) if k.date() == d) for d in days}
    prev = dict(zip(days[1:], days))
    out, i = [], 101
    while i < len(t):
        up, d = [c[j] >= o[j] for j in (i - 2, i - 1, i)], prev[t[i].date()]
        s = 1 if all(up) and c[i] > hi[d] else -1 if not any(up) and c[i] < lo[d] else 0
        if CAL.to_utc(t[i]).hour >= 7 or not s:
            i += 1
            continue
        atr = sum(max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1])) for j in range(i - 13, i + 1)) / 14
        stop, target = c[i] - s * 2 * atr, c[i] + s * 4 * atr
        for j in range(i + 1, min(i + 49, len(t))):
            bad, good = (l[j], h[j]) if s > 0 else (h[j], l[j])
            if (bad - stop) * s <= 0:
                x = min(stop * s, o[j] * s) * s
            elif (good - target) * s >= 0:
                x = target
            elif j == i + 48:
                x = c[j]
            else:
                continue
            out.append((CAL.to_utc(t[i]), s, c[i], CAL.to_utc(t[j]), (x - c[i]) * s / (2 * atr)))
            break
        else:
            break                                                      # still open when the data ends
        i = j + 1
    return out


def test_equals_a_plain_batch_version_of_the_rule():
    bars = walk()
    got = run(bars)[0].trades
    want = plain(bars)
    assert len(want) >= 10 and len(got) == len(want)
    for g, w in zip(got, want):
        assert (g.signal_at, 1 if g.direction == "long" else -1, g.entry, g.exit_at) == w[:4]
        assert g.gross_r == pytest.approx(w[4])


def test_no_lookahead_later_candles_never_change_earlier_events():
    bars = walk()
    full = run(bars)[1]
    for cut in (len(bars) // 3, len(bars) // 2):
        early = run(bars[:cut])[1]
        assert early and early == full[:len(early)]


def test_candles_out_of_order_are_refused():
    bars, _ = setup()
    with pytest.raises(ValueError, match="in order"):
        run(bars + [bars[-1]])


def test_it_is_off_by_default_and_nothing_else_uses_it(tmp_path, capsys):
    with pytest.raises(SystemExit):
        ac.main(["missing.csv", str(tmp_path / "out")])
    assert "off by default" in capsys.readouterr().err
    for key, value in (("order_placement_allowed", True), ("enabled_by_default", True), ("mode", "LIVE")):
        spec = copy.deepcopy(SPEC)
        spec["authority"][key] = value
        with pytest.raises(ValueError, match="paper-only"):
            ac.AsianContinuation(spec)
    users = [p for folder in ("src", "scripts", "configs") for p in (ROOT / folder).rglob("*")
             if p.suffix in (".py", ".json", ".yaml") and not p.name.startswith("asian_continuation")
             and re.search(r"asian_continuation|ASIAN-CONT", p.read_text(encoding="utf-8", errors="ignore"))]
    assert users == []


def test_changed_rule_files_are_refused(tmp_path):
    folder = tmp_path / ac.PACKAGE
    folder.mkdir(parents=True)
    for p in (ROOT / ac.PACKAGE).iterdir():
        (folder / p.name).write_bytes(p.read_bytes())
    ac.load_frozen_spec(tmp_path)
    spec = folder / "specification.json"
    spec.write_bytes(spec.read_bytes().replace(b'"stop_atr": 2.0', b'"stop_atr": 2.5'))
    with pytest.raises(ValueError, match="hash drift"):
        ac.load_frozen_spec(tmp_path)


def test_compare_reports_a_changed_trade(tmp_path):
    s, _ = run(walk())
    ref = tmp_path / ac.PACKAGE / "reference_trades.csv"
    ref.parent.mkdir(parents=True)
    rows = [[t.signal_at.strftime("%Y-%m-%d %H:%M"), "BUY" if t.direction == "long" else "SELL", t.entry, t.stop,
             t.target, t.exit_at.strftime("%Y-%m-%d %H:%M"), t.net_r] for t in s.trades]
    s.position = None

    def write():
        with open(ref, "w", newline="") as fh:
            csv.writer(fh).writerows([["signal_candle_utc", "side", "entry", "stop", "target",
                                       "exit_candle_utc", "R_after_costs"], *rows])
    write()
    assert ac.compare(s, tmp_path) == []
    rows[0][6] += 0.01
    write()
    assert len(ac.compare(s, tmp_path)) == 1
