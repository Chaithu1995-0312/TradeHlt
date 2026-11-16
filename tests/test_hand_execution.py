"""research.hand_execution: the hand-execution sheet read from one finished engine-path run.

Run folders are written by hand into tmp_path (three events at most) so each rule is checked
against a known answer. Sizing and the firm gates are the shared authorities; the tests pin the
active account's numbers through `config_layer.production_config.get_full_config_dict`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from research import hand_execution as he

NOW = datetime(2026, 11, 6, 22, 0, tzinfo=timezone.utc)   # the 21:45 bar has just closed


def _opened(ts="2026-11-06T21:45:00+00:00", tid="CRT-0001", entry=4000.0, sl=3990.0, tp2=4020.0):
    return {"event": "TRADE_OPENED", "timestamp": ts, "candle_index": 10, "direction": "LONG", "price": entry,
            "metadata": {"id": tid, "sl": sl, "tp1": entry + 10, "tp2": tp2, "session_name": "NEWYORK",
                         "entry_semantics": "approval_bar_close"}}


def _run(tmp_path, events, end="2026-11-06 21:45:00+00:00"):
    d = tmp_path / "run_x"
    d.mkdir()
    (d / "run_manifest.json").write_text(json.dumps({
        "run_id": "run_x", "instrument": "XAUUSD", "timeframe": "M15",
        "fingerprint": {"config_version": "test"}, "corpus": {"end": end}, "provenance": None}), encoding="utf-8")
    (d / "XAUUSD_events.jsonl").write_text("\n".join(json.dumps(e) for e in events), encoding="utf-8")
    return d


@pytest.fixture(scope="module")
def cfg():
    from config_layer.production_config import get_full_config_dict
    return get_full_config_dict()


def test_open_trade_on_the_last_bar_is_an_order(tmp_path, cfg):
    s = he.build_sheet(_run(tmp_path, [_opened()]), cfg, now=NOW, equity_usd=6000.0, closed_today_usd=0.0)
    assert s["action"] == "PLACE_BY_HAND"
    ins = s["instruction"]
    assert (ins["direction"], ins["entry_reference"], ins["stop"], ins["target_tp2"]) == ("LONG", 4000.0, 3990.0, 4020.0)
    assert ins["reward_to_risk"] == pytest.approx(2.0)
    # the stop, costs included, never loses more than the account's stop budget
    assert 0 < ins["loss_at_stop_usd"] <= ins["stop_budget_usd"] + 1e-9
    assert s["firm"]["allowed"] is True


def test_refused_and_closed_trades_are_not_orders(tmp_path, cfg):
    # Catches: reading the engine's TRADE_OPENED as a trade when the journal refused it.
    refused = [_opened(), {"event": "TRADE_ADMISSION_REJECTED", "timestamp": "2026-11-06T21:45:00+00:00",
                           "metadata": {"id": "CRT-0001", "admission_reason": "REASON_X"}}]
    s = he.build_sheet(_run(tmp_path, refused), cfg, now=NOW, equity_usd=6000.0, closed_today_usd=0.0)
    assert s["action"] == "NO_TRADE" and s["instruction"] is None and s["trades_in_run"]["REFUSED"] == 1
    closed = [_opened(ts="2026-11-06T21:30:00+00:00"),
              {"event": "TRADE_TP2", "timestamp": "2026-11-06T21:45:00+00:00", "reason": "Trade CRT-0001 closed: TP2",
               "metadata": {"pnl": 1.0}}]
    (tmp_path / "b").mkdir()
    s = he.build_sheet(_run(tmp_path / "b", closed), cfg, now=NOW, equity_usd=6000.0, closed_today_usd=0.0)
    assert s["action"] == "NO_TRADE" and s["trades_in_run"]["CLOSED"] == 1


def test_a_trade_already_running_is_not_an_order(tmp_path, cfg):
    s = he.build_sheet(_run(tmp_path, [_opened(ts="2026-11-06T21:15:00+00:00")]), cfg, now=NOW,
                       equity_usd=6000.0, closed_today_usd=0.0)
    assert s["action"] == "NO_TRADE" and s["instruction"]["bars_running"] == 2 and "no longer on offer" in s["why"]


def test_stale_data_is_not_an_order(tmp_path, cfg):
    later = datetime(2026, 11, 6, 23, 0, tzinfo=timezone.utc)
    s = he.build_sheet(_run(tmp_path, [_opened()]), cfg, now=later, equity_usd=6000.0, closed_today_usd=0.0)
    assert s["action"] == "NO_TRADE" and s["data"]["bars_behind_now"] == 4


def test_firm_gates_refuse_at_the_daily_cap_and_at_the_floor(tmp_path, cfg):
    run = _run(tmp_path, [_opened()])
    # two full stops already today (-$180): one more would reach -$270, the cap itself -> allowed;
    # at -$181 one more stop passes the cap -> refused.
    assert he.build_sheet(run, cfg, now=NOW, equity_usd=5820.0, closed_today_usd=-180.0)["action"] == "PLACE_BY_HAND"
    s = he.build_sheet(run, cfg, now=NOW, equity_usd=5819.0, closed_today_usd=-181.0)
    assert s["action"] == "NO_TRADE" and "firm gate refused" in s["why"]
    # overall floor: $5,400 + the $90 buffer; one more stop from $5,570 would land under it.
    s = he.build_sheet(run, cfg, now=NOW, equity_usd=5570.0, closed_today_usd=0.0)
    assert s["action"] == "NO_TRADE" and s["firm"]["measured"]["max_loss_floor_usd"] == pytest.approx(5490.0)


def test_gates_not_given_are_reported_not_passed(tmp_path, cfg):
    s = he.build_sheet(_run(tmp_path, [_opened()]), cfg, now=NOW)
    assert s["action"] == "PLACE_IF_GATES_PASS" and s["firm"]["checked"] is False
    assert "NOT CHECKED" in he.render_markdown(s)


def test_missing_manifest_is_refused(tmp_path, cfg):
    with pytest.raises(he.SheetError):
        he.build_sheet(tmp_path, cfg, now=NOW)
