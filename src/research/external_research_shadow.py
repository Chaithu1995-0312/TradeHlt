"""external_research_shadow.py — join TradingEngine research to TradeHlt decisions (SHADOW ONLY).

    python -m research.external_research_shadow \\
        --research data/handoff/research_asof.jsonl \\
        --decisions results/<run>/XAUUSD_trades.csv \\
        --server-utc-offset +03:00 --max-age-minutes 480 \\
        --out results/<run>/research_shadow.jsonl

TradingEngine (a separate research repo) writes one ``xauusd_research_asof/v1``
line per bar close: an LLM's bias / risk / confidence over indicator facts,
computed only from bars closed by that line's ``as_of``. This module attaches
to every TradeHlt decision row (a ``*_trades.csv`` row or a
``logs/signal_audit.jsonl`` row) the latest research line with
``as_of <= decision timestamp`` and writes one ``research_shadow/v1`` line per
row, plus a summary of outcomes by agreement.

Authority: NONE. Owner decision 2026-12-20: shadow log only. Nothing in the
runtime / engine / fusion / planner / risk path imports this module (enforced by
tests/test_external_research_shadow.py), so research cannot change a trade. The
summary is exploratory evidence, not an edge claim or a promotion input.

No lookahead:
  * TradeHlt row timestamps are bar timestamps on the MT5 server clock. The
    research line must have ``as_of`` (a bar close) at or before that timestamp.
    Whether the row timestamp is the bar open or its close, research is then
    from bars that had closed before the decision.
  * Server time is converted to UTC with ``--server-utc-offset``, which must be
    the offset TradingEngine used to import the same MT5 export; both sides then
    agree on bar boundaries exactly.
  * Research older than ``--max-age-minutes`` (weekend gaps, a stalled sweep) is
    reported as ``stale`` rather than attached.
"""

from __future__ import annotations

import argparse
import json
import re
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Optional

RESEARCH_SCHEMA = "xauusd_research_asof/v1"
SHADOW_SCHEMA = "research_shadow/v1"

# Row columns carried into the shadow line when present (identity + outcome only).
PASSTHROUGH = ("trade_id", "bar_id", "direction", "decision", "reason", "pnl_rr_net", "exit_reason")
# Candidate timestamp columns, in priority order.
TIME_COLUMNS = ("opened_at", "timestamp")

_LONG = {"long", "buy", "bullish", "1"}
_SHORT = {"short", "sell", "bearish", "-1"}


@dataclass(frozen=True)
class ResearchLine:
    as_of: datetime
    record: dict


def parse_offset(text: str) -> timezone:
    match = re.fullmatch(r"([+-])(\d{2}):?(\d{2})", text.strip())
    if not match:
        raise ValueError(f"server UTC offset must look like +03:00, got {text!r}")
    sign = 1 if match.group(1) == "+" else -1
    return timezone(sign * timedelta(hours=int(match.group(2)), minutes=int(match.group(3))))


def to_utc(value: str, server_tz: timezone) -> datetime:
    """A row timestamp as UTC. Naive values are on the MT5 server clock."""
    stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=server_tz)
    return stamp.astimezone(timezone.utc)


def load_research(path: str | Path, symbol: str = "XAUUSD") -> list[ResearchLine]:
    """Research lines for ``symbol``, sorted by ``as_of``. Fail-fast on a foreign schema
    or two lines for the same ``as_of`` (an ambiguous file must not be silently resolved)."""
    lines: dict[datetime, dict] = {}
    with open(path, encoding="utf-8") as handle:
        for number, raw in enumerate(handle, 1):
            raw = raw.strip()
            if not raw:
                continue
            record = json.loads(raw)
            if record.get("schema") != RESEARCH_SCHEMA:
                raise ValueError(f"{path}:{number}: schema {record.get('schema')!r}, expected {RESEARCH_SCHEMA}")
            if record.get("symbol") != symbol:
                continue
            as_of = datetime.fromisoformat(str(record["as_of"]).replace("Z", "+00:00"))
            if as_of.tzinfo is None:
                raise ValueError(f"{path}:{number}: as_of has no timezone")
            as_of = as_of.astimezone(timezone.utc)
            if as_of in lines:
                raise ValueError(f"{path}:{number}: second research line for as_of {as_of.isoformat()}")
            lines[as_of] = record
    return [ResearchLine(as_of, lines[as_of]) for as_of in sorted(lines)]


def load_decisions(path: str | Path) -> list[dict]:
    """Rows of a ``*_trades.csv`` (CSV) or a per-bar JSONL such as ``signal_audit.jsonl``."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        # The repository's existing trades.csv reader (already classified, not a corpus read).
        from governance.identity_chain import read_trades_csv
        return read_trades_csv(path)
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def side_of(direction: object) -> Optional[str]:
    text = str(direction or "").strip().lower()
    if text in _LONG:
        return "long"
    if text in _SHORT:
        return "short"
    return None


def agreement(direction: object, bias: object) -> Optional[bool]:
    """True/False when both a trade side and a directional bias exist; else None."""
    side = side_of(direction)
    if side is None or bias not in ("bullish", "bearish"):
        return None
    return (side == "long") == (bias == "bullish")


def latest_before(research: list[ResearchLine], when: datetime) -> Optional[ResearchLine]:
    """The latest line with ``as_of <= when`` (never a later one)."""
    index = bisect_right([line.as_of for line in research], when)
    return research[index - 1] if index else None


def shadow_rows(
    research: list[ResearchLine],
    decisions: Iterable[dict],
    server_utc_offset: str,
    max_age_minutes: float,
) -> list[dict]:
    if max_age_minutes <= 0:
        raise ValueError("max_age_minutes must be > 0")
    server_tz = parse_offset(server_utc_offset)
    as_of_index = [line.as_of for line in research]
    out = []
    for row_number, row in enumerate(decisions):
        column = next((c for c in TIME_COLUMNS if row.get(c)), None)
        if column is None:
            raise ValueError(f"decision row {row_number} has none of {TIME_COLUMNS}")
        when = to_utc(str(row[column]), server_tz)
        index = bisect_right(as_of_index, when)
        line = research[index - 1] if index else None
        shadow: dict = {
            "schema": SHADOW_SCHEMA,
            "row": row_number,
            "decision_time_utc": when.isoformat(),
            **{key: row[key] for key in PASSTHROUGH if key in row},
            "research": None,
            "research_age_minutes": None,
            "agrees": None,
        }
        if line is None:
            shadow["research_status"] = "none_before"
        else:
            age = (when - line.as_of).total_seconds() / 60
            shadow["research_age_minutes"] = round(age, 1)
            if age > max_age_minutes:
                shadow["research_status"] = "stale"
            elif not line.record.get("research_accepted"):
                shadow["research_status"] = "not_accepted"
            else:
                shadow["research_status"] = "matched"
                shadow["agrees"] = agreement(row.get("direction"), line.record.get("bias"))
            shadow["research"] = {
                key: line.record.get(key)
                for key in ("as_of", "timeframe", "bias", "risk", "confidence", "research_accepted",
                            "llm_model", "dates_masked", "run_id")
            }
        out.append(shadow)
    return out


def _bucket_stats(rows: list[dict]) -> dict:
    results = []
    for row in rows:
        try:
            results.append(float(row["pnl_rr_net"]))
        except (KeyError, TypeError, ValueError):
            continue
    stats: dict = {"n": len(rows), "with_result": len(results)}
    if results:
        stats["mean_pnl_rr_net"] = round(sum(results) / len(results), 4)
        stats["share_positive"] = round(sum(r > 0 for r in results) / len(results), 4)
    return stats


def summarize(rows: list[dict]) -> dict:
    """Counts by research status and outcome by agreement. Exploratory, no authority."""
    status: dict[str, int] = {}
    for row in rows:
        status[row["research_status"]] = status.get(row["research_status"], 0) + 1
    matched = [row for row in rows if row["research_status"] == "matched"]
    return {
        "schema": SHADOW_SCHEMA + "/summary",
        "authority": "none (shadow observation)",
        "rows": len(rows),
        "research_status": dict(sorted(status.items())),
        "agrees": _bucket_stats([r for r in matched if r["agrees"] is True]),
        "disagrees": _bucket_stats([r for r in matched if r["agrees"] is False]),
        "no_view": _bucket_stats([r for r in matched if r["agrees"] is None]),
        "unmatched": _bucket_stats([r for r in rows if r["research_status"] != "matched"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--research", required=True, help="TradingEngine research_asof.jsonl")
    parser.add_argument("--decisions", required=True, help="*_trades.csv or signal_audit.jsonl")
    parser.add_argument("--server-utc-offset", required=True,
                        help="MT5 server clock offset used by both sides, e.g. +03:00")
    parser.add_argument("--max-age-minutes", required=True, type=float,
                        help="research older than this at decision time is reported as stale")
    parser.add_argument("--out", required=True, help="research_shadow JSONL to write")
    parser.add_argument("--symbol", default="XAUUSD")
    args = parser.parse_args(argv)

    rows = shadow_rows(
        load_research(args.research, args.symbol),
        load_decisions(args.decisions),
        args.server_utc_offset,
        args.max_age_minutes,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    summary = summarize(rows)
    summary_path = out.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"wrote {out} and {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
