"""research.external_research_shadow — TradingEngine research joined to decisions, shadow only."""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from research.external_research_shadow import (
    RESEARCH_SCHEMA,
    agreement,
    latest_before,
    load_research,
    main,
    shadow_rows,
    summarize,
    to_utc,
    parse_offset,
)

UTC = timezone.utc
SRC = Path(__file__).resolve().parents[1] / "src"


def research_line(as_of, bias="bullish", accepted=True, symbol="XAUUSD"):
    return {"schema": RESEARCH_SCHEMA, "symbol": symbol, "timeframe": "H4", "as_of": as_of,
            "bias": bias, "risk": "medium", "confidence": 0.6, "research_accepted": accepted,
            "llm_model": "fake", "dates_masked": True, "run_id": f"r-{as_of}"}


def write_research(path, lines):
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path


@pytest.fixture
def research(tmp_path):
    # H4 closes in UTC on Wed 2026-10-14.
    return load_research(write_research(tmp_path / "r.jsonl", [
        research_line("2026-10-14T08:00:00+00:00", "bearish"),
        research_line("2026-10-14T12:00:00+00:00", "bullish"),
        research_line("2026-10-14T16:00:00+00:00", "neutral"),
        research_line("2026-10-14T20:00:00+00:00", "bullish", accepted=False),
    ]))


def test_server_time_is_converted_with_the_given_offset():
    assert to_utc("2026-10-14 15:00:00", parse_offset("+03:00")) == datetime(2026, 10, 14, 12, tzinfo=UTC)
    assert to_utc("2026-10-14T12:00:00Z", parse_offset("+03:00")) == datetime(2026, 10, 14, 12, tzinfo=UTC)
    with pytest.raises(ValueError, match="offset"):
        parse_offset("3h")


def test_research_is_never_taken_from_after_the_decision(research):
    """Boundary: as_of == decision time is allowed; one second earlier falls back a line."""
    at = datetime(2026, 10, 14, 12, tzinfo=UTC)
    assert latest_before(research, at).record["bias"] == "bullish"
    assert latest_before(research, at - timedelta(seconds=1)).record["bias"] == "bearish"
    assert latest_before(research, datetime(2026, 10, 14, 7, tzinfo=UTC)) is None
    rows = shadow_rows(research, [{"opened_at": "2026-10-14 14:59:59", "direction": "LONG"}], "+03:00", 480)
    assert rows[0]["research"]["as_of"] == "2026-10-14T08:00:00+00:00"
    for row in shadow_rows(research, [{"opened_at": f"2026-10-14 {h:02d}:00:00"} for h in range(11, 24)],
                           "+03:00", 480):
        if row["research"]:
            assert row["research"]["as_of"] <= row["decision_time_utc"]


def test_status_and_agreement(research):
    rows = shadow_rows(research, [
        {"opened_at": "2026-10-14 09:00:00", "direction": "LONG"},   # 06:00 UTC: nothing yet
        {"opened_at": "2026-10-14 15:30:00", "direction": "LONG", "pnl_rr_net": "1.5"},   # bullish
        {"opened_at": "2026-10-14 15:45:00", "direction": "SHORT", "pnl_rr_net": "-1.0"},  # bullish
        {"opened_at": "2026-10-14 19:15:00", "direction": "SHORT", "pnl_rr_net": "0.5"},  # neutral
        {"opened_at": "2026-10-14 23:30:00", "direction": "LONG"},   # not accepted
        {"opened_at": "2026-10-15 23:30:00", "direction": "LONG"},   # 24h+ after last line
    ], "+03:00", max_age_minutes=480)
    assert [r["research_status"] for r in rows] == [
        "none_before", "matched", "matched", "matched", "not_accepted", "stale"]
    assert [r["agrees"] for r in rows] == [None, True, False, None, None, None]
    assert rows[1]["research_age_minutes"] == 30.0 and rows[1]["pnl_rr_net"] == "1.5"
    summary = summarize(rows)
    assert summary["research_status"] == {"matched": 3, "none_before": 1, "not_accepted": 1, "stale": 1}
    assert summary["agrees"] == {"n": 1, "with_result": 1, "mean_pnl_rr_net": 1.5, "share_positive": 1.0}
    assert summary["disagrees"]["mean_pnl_rr_net"] == -1.0
    assert summary["no_view"]["n"] == 1 and summary["unmatched"]["n"] == 3


@pytest.mark.parametrize("direction, bias, expected", [
    ("LONG", "bullish", True), ("buy", "bearish", False), ("SHORT", "bearish", True),
    ("sell", "bullish", False), ("LONG", "neutral", None), ("", "bullish", None), (None, None, None),
])
def test_agreement(direction, bias, expected):
    assert agreement(direction, bias) is expected


def test_signal_audit_rows_use_timestamp(research):
    rows = shadow_rows(research, [{"bar_id": "b1", "timestamp": "2026-10-14 15:15:00", "decision": "REJECT"}],
                       "+03:00", 480)
    assert rows[0]["research_status"] == "matched" and rows[0]["agrees"] is None
    assert rows[0]["bar_id"] == "b1" and rows[0]["decision"] == "REJECT"


def test_research_file_is_checked(tmp_path):
    with pytest.raises(ValueError, match="schema"):
        load_research(write_research(tmp_path / "a.jsonl", [{"schema": "other", "as_of": "x"}]))
    with pytest.raises(ValueError, match="second research line"):
        load_research(write_research(tmp_path / "b.jsonl", [
            research_line("2026-10-14T08:00:00+00:00"), research_line("2026-10-14T08:00:00Z")]))
    with pytest.raises(ValueError, match="timezone"):
        load_research(write_research(tmp_path / "c.jsonl", [research_line("2026-10-14T08:00:00")]))
    other = load_research(write_research(tmp_path / "d.jsonl", [
        research_line("2026-10-14T08:00:00Z", symbol="BTCUSD")]))
    assert other == []


def test_row_without_a_time_fails(research):
    with pytest.raises(ValueError, match="opened_at"):
        shadow_rows(research, [{"direction": "LONG"}], "+03:00", 480)
    with pytest.raises(ValueError, match="max_age"):
        shadow_rows(research, [], "+03:00", 0)


def test_cli_writes_lines_and_summary(tmp_path, research, capsys):
    research_path = write_research(tmp_path / "r.jsonl", [line.record for line in research])
    trades = tmp_path / "XAUUSD_trades.csv"
    trades.write_text("trade_id,opened_at,direction,pnl_rr_net\nt1,2026-10-14 15:30:00,LONG,2.0\n",
                      encoding="utf-8")
    out = tmp_path / "out" / "research_shadow.jsonl"
    assert main(["--research", str(research_path), "--decisions", str(trades), "--server-utc-offset", "+03:00",
                 "--max-age-minutes", "480", "--out", str(out)]) == 0
    line = json.loads(out.read_text().splitlines()[0])
    assert line["trade_id"] == "t1" and line["agrees"] is True
    summary = json.loads(out.with_suffix(".summary.json").read_text())
    assert summary["authority"] == "none (shadow observation)"


def test_no_runtime_module_imports_the_shadow_join():
    """Proof of non-participation: research can't reach a trade decision."""
    pattern = re.compile(r"external_research_shadow")
    importers = [
        str(path.relative_to(SRC)) for path in SRC.rglob("*.py")
        if path.name != "external_research_shadow.py" and pattern.search(path.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert importers == []
