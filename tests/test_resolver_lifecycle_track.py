"""P1 composed lifecycle track (charts.resolver_overlay.compose_lifecycle_track).

USER rules 2026-10-15/16: resolver owns setup formation, the engine owns approval and the
trade; a setup the engine did not take shows the ENGINE's state, the resolver's RETEST stays
in the side column; every bar names its owner and anything not the independent resolver's
own answer is `assisted`. Synthetic run, no corpus.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta

import pytest

from charts import resolver_overlay as ro

T0 = datetime(2024, 10, 1, 2, 0)
SHA = "f" * 64
RESOLVER = ["RANGE", "SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "RETEST", "RANGE",
            "SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "RANGE", "RANGE", "RANGE"]


def _ts(i: int) -> str:
    return (T0 + timedelta(minutes=15 * i)).isoformat()


def _ev(i, event, **kw):
    return {"event": event, "timestamp": _ts(i), "candle_index": i, **kw}


EVENTS = [
    _ev(0, "RESET", state_from="RANGE", state_to="RANGE", reason="HTF changed"),
    _ev(4, "STATE_TRANSITION", state_from="RANGE", state_to="RETEST", reason="Retest founded by resolver"),
    _ev(5, "FILTER_REJECTED", reason="Not in discount zone"),
    _ev(5, "RESET", state_from="RETEST", state_to="RANGE", reason="Not in discount zone"),
    _ev(10, "STATE_TRANSITION", state_from="RANGE", state_to="RETEST", reason="Retest founded by resolver"),
    _ev(11, "STATE_TRANSITION", state_from="RETEST", state_to="EXECUTION", reason="approved"),
    _ev(11, "TRADE_OPENED", metadata={"id": "CRT-0001"}),
    # TP1: the setup machine resolves and resets on this bar; the runner keeps going.
    _ev(12, "TRADE_TP1", metadata={"pnl": 0.5}),
    _ev(12, "STATE_TRANSITION", state_from="EXECUTION", state_to="RESOLUTION", reason="Trade closed: TP1"),
    _ev(12, "RESET", state_from="RESOLUTION", state_to="RANGE", reason="Post-resolution reset"),
    _ev(13, "TRADE_STOPPED", metadata={"pnl": 0.0}),
    _ev(13, "RESET", state_from="RANGE", state_to="RANGE", reason="Post-resolution reset"),
]


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setattr(ro, "CACHE_ROOT", tmp_path / "cache")
    cdir = ro.cache_dir("XAUUSD", SHA)
    cdir.mkdir(parents=True)
    (cdir / "meta.json").write_text(json.dumps({"corpus_sha256": SHA}), encoding="utf-8")
    with open(cdir / "states.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "state"])
        w.writerows((_ts(i), s) for i, s in enumerate(RESOLVER))
    with open(cdir / ro.SITES_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "resolution_site", "injection_applied"])
        w.writerows((_ts(i), "predicate_match", i == 8) for i in range(len(RESOLVER)))
    rdir = tmp_path / "run"
    rdir.mkdir()
    with open(rdir / "XAUUSD_events.jsonl", "w", encoding="utf-8") as f:
        for e in EVENTS:
            f.write(json.dumps(e) + "\n")
    (rdir / "XAUUSD_summary.json").write_text(json.dumps(
        {"corpus_start": _ts(0).replace("T", " "),
         "corpus_end": _ts(len(RESOLVER) - 1).replace("T", " ")}), encoding="utf-8")
    summary = ro.compose_lifecycle_track("XAUUSD", SHA, rdir)
    with open(summary["path"], newline="", encoding="utf-8") as f:
        return summary, list(csv.DictReader(f))


def test_owners_follow_the_user_rule(run):
    summary, rows = run
    assert summary["bars"] == len(RESOLVER) and summary["sites_recorded"]
    by = {i: r for i, r in enumerate(rows)}
    assert (by[3]["owner"], by[3]["state"]) == ("resolver", "EXPANSION")
    assert (by[4]["owner"], by[4]["state"]) == ("engine", "RETEST")            # engine took it
    # rejected: the ENGINE's state is shown, the resolver's RETEST stays in the side column
    assert (by[5]["owner"], by[5]["state"], by[5]["resolver_state"]) == (
        "engine_rejected", "RANGE", "RETEST")
    assert by[5]["engine_reason"] == "FILTER_REJECTED: Not in discount zone"
    assert (by[11]["owner"], by[11]["state"], by[11]["trade_id"]) == ("engine", "EXECUTION", "CRT-0001")
    # TP1 bar shows RESOLUTION although the engine resets to RANGE on the same bar; the
    # runner stays engine-owned with its trade id until the final close bar.
    assert (by[12]["owner"], by[12]["state"], by[12]["trade_id"]) == ("engine", "RESOLUTION", "CRT-0001")
    assert by[12]["engine_state"] == "RANGE"
    assert (by[13]["owner"], by[13]["state"], by[13]["trade_id"]) == ("engine", "RESOLUTION", "CRT-0001")


def test_every_bar_is_owned_and_assisted_is_honest(run):
    _, rows = run
    for i, r in enumerate(rows):
        assert r["owner"] in ("resolver", "engine", "engine_rejected")
        if r["owner"] != "resolver":
            assert r["assisted"] == "True"                        # engine-shown bar, never unlabelled
        if r["owner"] == "resolver":
            assert r["state"] == r["resolver_state"]
            assert r["resolver_state"] not in ("RETEST", "EXECUTION", "RESOLUTION")
    assert rows[8]["assisted"] == "True"                          # injected resolver bar is labelled
    assert rows[7]["assisted"] == "False"


def test_missing_sites_sidecar_reads_unrecorded(tmp_path, monkeypatch, run):
    summary, _ = run
    (ro.cache_dir("XAUUSD", SHA) / ro.SITES_FILE).unlink()
    out = ro.compose_lifecycle_track("XAUUSD", SHA, tmp_path / "run")
    with open(out["path"], newline="", encoding="utf-8") as f:
        assert {r["resolution_site"] for r in csv.DictReader(f)} == {ro.SITES_UNRECORDED}
    assert out["sites_recorded"] is False


def test_chart_api_serves_the_track_and_fails_closed(tmp_path, run):
    """The chart tab reads the run's own file, aligned by timestamp; no file = UNAVAILABLE."""
    from charts.chart_api import _lifecycle_full

    base = [T0 - timedelta(minutes=15)] + [T0 + timedelta(minutes=15 * i) for i in range(len(RESOLVER))]
    states, owners, source = _lifecycle_full(tmp_path / "run", base)
    assert source.startswith("RESOLVED:lifecycle_track.csv")
    assert (states[0], owners[0]) == ("UNAVAILABLE", "UNAVAILABLE")      # bar not in the file
    assert (states[6], owners[6]) == ("RANGE", "engine_rejected")        # base[6] == bar 5
    states, owners, source = _lifecycle_full(tmp_path / "no_such_run", base)
    assert source.startswith("UNAVAILABLE:") and set(owners) == {"UNAVAILABLE"}


def test_stale_cache_fails_closed(tmp_path, run):
    meta = ro.cache_dir("XAUUSD", SHA) / "meta.json"
    meta.write_text(json.dumps({"corpus_sha256": "0" * 64}), encoding="utf-8")
    with pytest.raises(ValueError, match="stale"):
        ro.compose_lifecycle_track("XAUUSD", SHA, tmp_path / "run")
