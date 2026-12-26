"""chart_parity.py — bar-by-bar check of what the chart shows against what TradeHlt computes.

Owner request (2026-12-26): make the code and the charts match before merging the CRT fixes, so
that any later difference between chart and code is visible and explained. Read-only research
check: no engine, config or registry is changed, and no trading claim is made.

Inputs are the chart captures already in the repository (``DEFAULT_SOURCES``):
  * TradingView OANDA:XAUUSD M15, 2026-07-07 01:00 .. 08-06 23:45 broker time, 2,116 bars
    (docs/analysis/evidence/tradingview-2026-10-12/candle-comparison.csv, ``tv_*`` columns), and
    the MT5 bars TradeHlt ran on for the same slots (``engine_*`` columns);
  * MT5 ICMarketsSC-Demo native H4 and M15, 2026-06-29 .. 08-07 raw server time
    (docs/analysis/evidence/tradingview-replay-day1-2026-10-12/mt5-refetch-*.csv).

All timestamps are broker labels. For IC Markets the server clock is New York + 7 h, which is the
fx_metals market-calendar wall clock (configs/data_provenance/market_calendar.json), so the H4/D1
grid is taken from the labels as given (``calendar=None``).

Checks (each row: timestamp, chart value, code value, status, and the intended-difference id and
reason when one applies):
  1. M15 candles, TradingView vs the MT5 bars the code ran on.
  2. H4 candles, MT5's own H4 chart vs H4 built by the code from MT5 M15.
  3. H4 and D1 candles, TradingView-built vs code-built (MT5).
  4. H4 and D1 CRT labels (ParentCRTTrack: C1/C2/C3, swept side, bias) computed on the chart's
     candles vs on the code's candles. The rule is the same on both sides, so a difference here is
     a candle difference that changed a CRT reading.
Labels drawn by a person on a chart are not in the repository; ``compare_labels`` takes them too
(columns ``crt``, ``side``) once exported.

Aggregation reuses ``features.parent_candle._aggregate`` and the period grid of
``features.calendar_periods.period_key``; CRT labels reuse ``config_layer.parent_crt``. No price
formula is defined here: a difference is ``chart - code`` per OHLC field.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, Optional, Sequence

from config_layer.crt_engine_v2 import Candle
from config_layer.parent_crt import ParentCRTTrack
from config_layer.state_identity import CRTState
from features.calendar_periods import BAR_MINUTES, period_key, period_start
from features.parent_candle import _aggregate

ROOT = Path(__file__).resolve().parents[2]
#: Chart captures are committed evidence, not the trading corpus; inputs are read only from here
#: (a later chart export goes into its own folder under it).
_EVIDENCE_DIR = "docs/analysis/evidence"
DEFAULT_SOURCES = {
    "tv_vs_engine_m15": "tradingview-2026-10-12/candle-comparison.csv",
    "mt5_h4": "tradingview-replay-day1-2026-10-12/mt5-refetch-H4.csv",
    "mt5_m15": "tradingview-replay-day1-2026-10-12/mt5-refetch-M15.csv",
}
FIELDS = ("open", "high", "low", "close")
#: Largest |chart - code| per field still reported OK. Feeds quote to 0.005; MT5 to 0.01.
DEFAULT_TOLERANCE = 0.01

#: Closed list of known, intended differences. A mismatch that fits one is reported INTENDED with
#: this reason; anything else stays MISMATCH and has to be fixed or added here with a reason.
INTENDED = {
    "FEED_SESSION_OPEN": (
        "Different price feeds at the daily session open: TradingView OANDA prints the 01:00 broker "
        "candle (18:00 New York) from OANDA's own first ticks, MT5 IC Markets from its own (F-080). "
        "Both are correct for their broker; the code follows the MT5 feed it trades on."),
    "FEED_PRICE": (
        "Small quote differences between two brokers' feeds (OANDA vs IC Markets) inside the "
        "feed tolerance of 3.0 on the sum of |O|+|H|+|L|+|C| used by tools/tv_forensic "
        "(engine_data.MATCH_TOLERANCE). Not a code difference."),
    "PARTIAL_PERIOD": (
        "The chart shows a period that is still open or cut by the capture window; the code only "
        "builds a parent candle once all of its bars exist."),
    "FEED_FLIPS_LABEL": (
        "The same CRT rule read on two brokers' candles: a feed difference (often cents) moved a "
        "candle across C1's high or low, so one feed shows a sweep and the other does not. The code "
        "follows the MT5 feed it trades on."),
    "ATR_SMOOTHING": (
        "Engine ATR is the simple mean of 14 true ranges (MT5's ATR); TradingView's ATR uses "
        "Wilder smoothing. Not compared bar by bar here; values will differ on TradingView."),
}
FEED_SUM_TOLERANCE = 3.0   # tools/tv_forensic/engine_data.MATCH_TOLERANCE (sum of 4 abs deltas)


# ── loading ────────────────────────────────────────────────────────────────────────────────────

def _ts(raw: str) -> datetime:
    raw = raw.strip().replace("T", " ")
    return datetime.fromisoformat(raw[:19] if len(raw) > 16 else raw)


def _bar(ts: datetime, o, h, l, c, i: int) -> Candle:
    return Candle(timestamp=ts, open=float(o), high=float(h), low=float(l), close=float(c),
                  volume=0.0, index=i)


def _evidence_rows(rel: str) -> list[dict]:
    """Rows of a CSV under docs/analysis/evidence (``rel`` is relative to it; nothing outside)."""
    base = (ROOT / _EVIDENCE_DIR).resolve()
    if not (ROOT / _EVIDENCE_DIR / rel).resolve().is_relative_to(base):
        raise ValueError(f"chart_parity reads chart captures under {_EVIDENCE_DIR} only: {rel!r}")
    with open(ROOT / _EVIDENCE_DIR / rel, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_tv_and_engine_m15(rel: str) -> tuple[list[Candle], list[Candle]]:
    """(TradingView bars, engine/MT5 bars) from the tv_forensic comparison CSV, broker labels."""
    tv, eng = [], []
    for i, r in enumerate(_evidence_rows(rel)):
        ts = _ts(r["broker"])
        tv.append(_bar(ts, r["tv_O"], r["tv_H"], r["tv_L"], r["tv_C"], i))
        eng.append(_bar(ts, r["engine_O"], r["engine_H"], r["engine_L"], r["engine_C"], i))
    return tv, eng


def load_ohlc_csv(rel: str, ts_col: str = "raw_server_timestamp") -> list[Candle]:
    """A plain OHLC CSV (MT5 export shape: timestamp,open,high,low,close,...)."""
    rows = _evidence_rows(rel)
    col = ts_col if ts_col in rows[0] else ("timestamp" if "timestamp" in rows[0] else "time")
    return [_bar(_ts(r[col]), r["open"], r["high"], r["low"], r["close"], i) for i, r in enumerate(rows)]


# ── building parent candles (reuses the canonical aggregation) ─────────────────────────────────

def build_parents(children: Sequence[Candle], rule: str, child_minutes: int = 15) -> list[Candle]:
    """Group children by calendar period (labels taken as the market wall clock) and aggregate with
    ``features.parent_candle._aggregate``. A period whose last expected child is absent from the
    input (the input ends or starts inside it) is dropped as partial — the same rule the code's
    ``ParentCandleBuilder`` follows, made explicit so both ends of a capture window are handled."""
    groups: dict = {}
    for c in children:
        groups.setdefault(period_key(c.timestamp, rule), []).append(c)
    if not groups:
        return []
    keys = sorted(groups)
    first_ts, last_ts = children[0].timestamp, children[-1].timestamp
    out = []
    for key in keys:
        kids = groups[key]
        start = period_start(key, rule)
        end = start + timedelta(minutes=BAR_MINUTES[rule]) if rule in BAR_MINUTES else None
        cut_at_end = (key == keys[-1] and end is not None
                      and last_ts + timedelta(minutes=child_minutes) < end and _could_trade_after(last_ts, end))
        cut_at_start = key == keys[0] and first_ts > start and _could_trade_before(start, first_ts)
        if cut_at_end or cut_at_start:
            continue
        out.append(_aggregate(kids, start, len(out)))
    return out


def _could_trade_after(last_ts: datetime, end: datetime) -> bool:
    """True unless the rest of the period is the daily break or the weekend (wall 23:45 is the last
    M15 bar of the trading day; Friday's last bar closes the week)."""
    return not (last_ts.hour == 23 and last_ts.minute == 45)


def _could_trade_before(start: datetime, first_ts: datetime) -> bool:
    """The day opens at wall 01:00 (00:00-01:00 is the daily break), so a period whose first child is
    01:00 is complete at its start."""
    return not (first_ts.hour == 1 and first_ts.minute == 0 and first_ts - start <= timedelta(hours=1))


# ── candle comparison ──────────────────────────────────────────────────────────────────────────

def compare_candles(chart: Sequence[Candle], code: Sequence[Candle], *, check: str,
                    tol: float = DEFAULT_TOLERANCE, feeds_differ: bool = False,
                    child_rows: Sequence[dict] = (), rule: Optional[str] = None) -> list[dict]:
    """One row per timestamp in either series. Status OK / MISMATCH / MISSING_IN_CODE /
    MISSING_IN_CHART / INTENDED (with id and reason).

    For parent candles (``rule`` and the child rows given) a difference is INTENDED only when every
    child bar of that period that differs is itself INTENDED; it carries the children's ids."""
    by_period: dict = {}
    for r in child_rows:
        by_period.setdefault(period_key(_ts(r["timestamp"]), rule), []).append(r)
    a = {c.timestamp: c for c in chart}
    b = {c.timestamp: c for c in code}
    rows = []
    for ts in sorted(set(a) | set(b)):
        x, y = a.get(ts), b.get(ts)
        row = {"check": check, "timestamp": ts.isoformat(sep=" ")}
        for f in FIELDS:
            row[f"chart_{f}"] = getattr(x, f) if x else ""
            row[f"code_{f}"] = getattr(y, f) if y else ""
        if x is None or y is None:
            row["status"] = "MISSING_IN_CHART" if x is None else "MISSING_IN_CODE"
            row["diff_fields"] = ""
            _intend(row, "PARTIAL_PERIOD" if _at_window_edge(ts, a, b) else None)
            rows.append(row)
            continue
        deltas = {f: round(getattr(x, f) - getattr(y, f), 6) for f in FIELDS}
        for f in FIELDS:
            row[f"delta_{f}"] = deltas[f]
        off = [f for f in FIELDS if abs(deltas[f]) > tol]
        row["diff_fields"] = "|".join(off)
        row["status"] = "OK" if not off else "MISMATCH"
        if off and feeds_differ and rule is not None:
            kids = [k for k in by_period.get(period_key(ts, rule), []) if k["status"] != "OK"]
            if kids and all(k["status"] == "INTENDED" for k in kids):
                _intend(row, "|".join(sorted({k["intended_id"] for k in kids})))
        elif off and feeds_differ:
            if _session_open_bar(ts) and sum(abs(d) for d in deltas.values()) > FEED_SUM_TOLERANCE:
                _intend(row, "FEED_SESSION_OPEN")
            elif sum(abs(d) for d in deltas.values()) <= FEED_SUM_TOLERANCE:
                _intend(row, "FEED_PRICE")
        _intend(row, None)
        rows.append(row)
    return rows


def _session_open_bar(ts: datetime) -> bool:
    """The M15 bar that opens the trading day (wall 01:00 = 18:00 New York)."""
    return (ts.hour, ts.minute) == (1, 0)


def _at_window_edge(ts, a: dict, b: dict) -> bool:
    both = sorted(set(a) & set(b))
    return bool(both) and (ts < both[0] or ts > both[-1])


def _intend(row: dict, rule_id: Optional[str]) -> None:
    if rule_id is None:
        row.setdefault("intended_id", "")
        row.setdefault("reason", "")
        return
    row["status"] = "INTENDED"
    row["intended_id"] = rule_id
    row["reason"] = " / ".join(INTENDED[i] for i in rule_id.split("|"))


# ── CRT labels ─────────────────────────────────────────────────────────────────────────────────

_ROLE = {CRTState.RANGE_C1: "C1", CRTState.MANIPULATION_C2: "C2", CRTState.DISTRIBUTION_C3: "C3"}


def crt_labels(parents: Iterable[Candle], *, bias_start: str = "c3_close") -> dict:
    """Role of each closed parent candle in the 3-candle CRT (C1 / C2 / C3), the swept side for
    C2/C3, and the bias the code holds after it closes (it applies during the next candle)."""
    track = ParentCRTTrack(bias_start=bias_start)
    out = {}
    for p in parents:
        state = track.on_parent_close(p)
        side = track.sweep.direction.name if track.sweep is not None else ""
        out[p.timestamp] = {"crt": _ROLE[state], "side": side, "bias_next": track.bias.name}
    return out


def compare_labels(chart: dict, code: dict, *, check: str, candle_rows: Sequence[dict] = ()) -> list[dict]:
    """One row per parent candle labelled on both sides. A label difference whose candle also
    differs is attributed to that candle difference (cause column)."""
    candle_status = {r["timestamp"]: r for r in candle_rows}
    rows = []
    for ts in sorted(set(chart) & set(code)):
        x, y = chart[ts], code[ts]
        key = ts.isoformat(sep=" ")
        same = all(x.get(k, "") == y.get(k, "") for k in ("crt", "side") if k in x)
        row = {"check": check, "timestamp": key,
               "chart_crt": x.get("crt", ""), "code_crt": y["crt"],
               "chart_side": x.get("side", ""), "code_side": y["side"],
               "chart_bias_next": x.get("bias_next", ""), "code_bias_next": y["bias_next"],
               "status": "AGREE" if same else "DIFFER", "cause": ""}
        if not same:
            prev = rows[-1] if rows else None
            c = candle_status.get(key)
            if prev is not None and prev["status"] != "AGREE":
                row["cause"] = f"follows the earlier difference at {prev['timestamp']}"
            elif c is not None and c["status"] != "OK":
                row["cause"] = f"this candle differs in {c.get('diff_fields') or c['status']}"
                if prev is not None:
                    pc = candle_status.get(prev["timestamp"])
                    if pc is not None and pc["status"] != "OK":
                        row["cause"] += (f"; the candle before it ({prev['timestamp']}, the C1 it is "
                                         f"read against) differs in {pc.get('diff_fields') or pc['status']}")
            else:
                row["cause"] = "candles agree; the CRT readings differ"
            if c is not None and c["status"] == "INTENDED":
                row["status"] = "INTENDED"
                row["intended_id"] = "FEED_FLIPS_LABEL"
                row["reason"] = INTENDED["FEED_FLIPS_LABEL"]
        rows.append(row)
    return rows


# ── run ────────────────────────────────────────────────────────────────────────────────────────

def run(out_dir: Path, sources: Optional[dict] = None, tol: float = DEFAULT_TOLERANCE,
        bias_start: str = "c3_close") -> dict:
    src = {**DEFAULT_SOURCES, **(sources or {})}
    tv_m15, eng_m15 = load_tv_and_engine_m15(src["tv_vs_engine_m15"])
    mt5_h4 = load_ohlc_csv(src["mt5_h4"])
    mt5_m15 = load_ohlc_csv(src["mt5_m15"])

    candle_rows: dict[str, list[dict]] = {}
    candle_rows["m15_tv_vs_code"] = compare_candles(tv_m15, eng_m15, check="m15_tv_vs_code", tol=tol,
                                                    feeds_differ=True)
    # MT5's own H4 chart vs the code's H4 over the full MT5 M15 refetch (same feed).
    code_h4_full = build_parents(mt5_m15, "H4")
    lo, hi = code_h4_full[0].timestamp, code_h4_full[-1].timestamp
    candle_rows["h4_mt5chart_vs_code"] = compare_candles(
        [c for c in mt5_h4 if lo <= c.timestamp <= hi], code_h4_full, check="h4_mt5chart_vs_code", tol=tol)
    label_rows: dict[str, list[dict]] = {}
    label_rows["h4_mt5chart_vs_code"] = compare_labels(
        crt_labels(mt5_h4, bias_start=bias_start), crt_labels(code_h4_full, bias_start=bias_start),
        check="h4_mt5chart_vs_code", candle_rows=candle_rows["h4_mt5chart_vs_code"])
    for rule in ("H4", "D1"):
        name = f"{rule.lower()}_tv_vs_code"
        tv_p, code_p = build_parents(tv_m15, rule), build_parents(eng_m15, rule)
        candle_rows[name] = compare_candles(tv_p, code_p, check=name, tol=tol, feeds_differ=True,
                                            child_rows=candle_rows["m15_tv_vs_code"], rule=rule)
        label_rows[name] = compare_labels(crt_labels(tv_p, bias_start=bias_start),
                                          crt_labels(code_p, bias_start=bias_start),
                                          check=name, candle_rows=candle_rows[name])

    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {"sources": {k: f"{_EVIDENCE_DIR}/{v}" for k, v in src.items()},
               "tolerance": tol, "bias_start": bias_start, "candles": {}, "labels": {},
               "intended": INTENDED}
    for name, rows in candle_rows.items():
        _write(out_dir / f"candles_{name}.csv", rows)
        summary["candles"][name] = dict(Counter(r["status"] for r in rows), bars=len(rows),
                                        by_intended=dict(Counter(r["intended_id"] for r in rows if r.get("intended_id"))))
    for name, rows in label_rows.items():
        _write(out_dir / f"labels_{name}.csv", rows)
        summary["labels"][name] = dict(Counter(r["status"] for r in rows), candles=len(rows))
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")
    return summary


def _write(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tol", type=float, default=DEFAULT_TOLERANCE)
    ap.add_argument("--bias-start", default="c3_close", choices=("c3_close", "c2_close"))
    args = ap.parse_args(argv)
    print(json.dumps(run(args.out, tol=args.tol, bias_start=args.bias_start), indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
