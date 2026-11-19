"""context.py — what the engine recorded at, and around, each candidate bar.

One place that joins a candidate's timestamp to everything the run itself wrote: the
EngineRunner decision (equation scores, thresholds, regime), the soft-confirmation scores,
the first rejection, the matching journal trade, the founding-ATR provenance, the candidate
lifecycle (failed stages included) and the CRT state path leading to the bar. A field that
the run did not record is reported as `NOT_RECORDED:<why>`, never left blank or invented.
"""
from __future__ import annotations

import contextlib
import json
import math
from typing import Optional

import pandas as pd

NOT_RECORDED = "NOT_RECORDED"


def _n(ts) -> pd.Timestamp:
    t = pd.Timestamp(ts)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def _num(v) -> Optional[float]:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def trades_from_events(events: list) -> pd.DataFrame:
    """The run's trade journal rebuilt from its own event stream (open + the close that follows).

    Gross R = booked pnl / initial risk (|entry - stop|); the event stream carries no cost, so
    net R is not available here (it stays in the run's own trades.csv).
    """
    rows, open_row = [], None
    for e in events:
        md = e.get("metadata") or {}
        if e["event"] == "TRADE_OPENED":
            open_row = {"trade_id": md.get("id"), "direction": e.get("direction"),
                        "opened_at": e["timestamp"], "entry_raw": _num(e.get("price")),
                        "sl": _num(md.get("sl")), "tp2": _num(md.get("tp2")),
                        "exit_reason": None, "pnl_r_gross": None, "pnl_rr_net": None}
            rows.append(open_row)
        elif open_row is not None and e["event"].startswith("TRADE_") and "pnl" in md:
            risk = abs(open_row["entry_raw"] - open_row["sl"]) if open_row["sl"] is not None else 0.0
            open_row["exit_reason"] = e["event"].removeprefix("TRADE_")
            open_row["pnl_r_gross"] = (md["pnl"] / risk) if risk > 0 else None
            open_row = None
    return pd.DataFrame(rows)


def _slim_record(rec: dict) -> dict:
    """The collector record reduced to the equation scores a reader needs (JSON-safe)."""
    fusion = rec.get("fusion") or {}
    audit = fusion.get("weight_audit") or {}
    return {
        "engines": {k: _num((v or {}).get("score")) if isinstance(v, dict) else _num(v)
                    for k, v in (rec.get("engines") or {}).items()},
        "fusion_final_score": _num(fusion.get("final_score")),
        "fusion_threshold": _num(fusion.get("threshold")),
        "fusion_accepted": fusion.get("accepted"),
        "fusion_normalized_score": _num(fusion.get("normalized_score")),
        "regime": audit.get("regime"),
        "regime_vote": rec.get("regime_vote"),
        "effective_weights": audit.get("effective_weights"),
        "contributions": audit.get("contributions"),
        "dual_engines": {k: _num((v or {}).get("score")) if isinstance(v, dict) else _num(v)
                         for k, v in (rec.get("dual_engines") or {}).items()},
        "gate": {k: v for k, v in (rec.get("gate") or {}).items()
                 if isinstance(v, (str, int, float, bool)) or v is None},
    }


@contextlib.contextmanager
def capture_decisions(sink: list):
    """Record every `EngineRunner.run` call: bar timestamp, its decision and collector record.

    Read-only wrapper (same scoping pattern as `event_link.capture_transitions`): the original
    runs unchanged and is restored in `finally`.
    """
    from core import engine_runner as er

    orig = er.EngineRunner.run

    def _run(self, input_data, context, actual_pnl=None):
        rec: dict = {}
        orig_log = self.collector.log

        def _log(record):
            rec.update(record)
            return orig_log(record)

        self.collector.log = _log
        try:
            out = orig(self, input_data, context, actual_pnl)
        finally:
            self.collector.log = orig_log
        sink.append({"timestamp": str(input_data.get("timestamp", "")),
                     "decision": {k: v for k, v in (out or {}).items()
                                  if isinstance(v, (str, int, float, bool)) or v is None},
                     "record": _slim_record(rec)})
        return out

    er.EngineRunner.run = _run
    try:
        yield sink
    finally:
        er.EngineRunner.run = orig


class RunRecord:
    """Indexes over the artifacts one engine run wrote, keyed by naive-UTC bar timestamp."""

    def __init__(self, events: list, telemetry: list, trades: pd.DataFrame, decisions: list,
                 position: dict):
        self.position = position
        self.events: dict = {}
        for e in events:
            self.events.setdefault(_n(e["timestamp"]), []).append(e)
        self.replay = {_n(t["timestamp"]): t for t in telemetry if t.get("kind") == "RETEST_REPLAY"}
        self.distance = {_n(t["bar_ts"]): t for t in telemetry
                         if t.get("kind") == "DECISION_DISTANCE" and t.get("bar_ts")}
        self.distance_by_cand: dict = {}
        for t in telemetry:
            if t.get("kind") == "DECISION_DISTANCE":
                self.distance_by_cand.setdefault(t.get("candidate_id"), []).append(t)
        self.lifecycle = [t for t in telemetry if t.get("kind") == "CANDIDATE_LIFECYCLE"]
        self.trades = ({_n(r["opened_at"]): r for _, r in trades.iterrows()} if len(trades) else {})
        self.decisions = {_n(d["timestamp"]): d for d in decisions if d.get("timestamp")}
        trans = sorted((position[_n(e["timestamp"])], _n(e["timestamp"]), e["state_to"])
                       for e in events if e["event"] == "STATE_TRANSITION" and e.get("state_to")
                       and _n(e["timestamp"]) in position)
        self.transitions = trans
        # candidate -> corpus row span (engine indices are offset; anchor on first_seen_ts)
        self.spans: list = []
        for lc in self.lifecycle:
            p0 = position.get(_n(lc["first_seen_ts"]))
            if p0 is None:
                continue
            self.spans.append((p0, p0 + (lc["last_seen_idx"] - lc["first_seen_idx"]), lc))

    # -- per-timestamp decision context ------------------------------------------------------
    def at(self, ts) -> dict:
        ts = _n(ts)
        out: dict = {}
        evs = self.events.get(ts, [])
        out["events_at_bar"] = json.dumps(sorted({e["event"] for e in evs}))
        rejection = None
        for e in evs:
            md = e.get("metadata") or {}
            if e["event"] == "FILTER_REJECTED":
                rejection = rejection or e.get("reason")
            if e["event"] == "TRADE_ADMISSION_REJECTED":
                rejection = rejection or md.get("admission_reason")
                out["admission_reason"] = md.get("admission_reason")
            if e["event"] == "TRADE_BUILD_REJECTED":
                rejection = rejection or e.get("reason")
            if e["event"] == "BEGIN_SOFT_CONF":
                fa = ((md.get("construction_handover") or {}).get("payload") or {}).get("founding_atr")
                out["engine_atr_provenance"] = json.dumps(fa) if fa else NOT_RECORDED
            if e["event"] == "TRADE_OPENED":
                out["trade_opened_S_score"] = _num(md.get("S_score"))
        rp = self.replay.get(ts)
        if rp:
            rejection = rp.get("reject_reason") or rejection
            out.update(soft_score=rp["score"], soft_accepted=rp["accepted"], intent=rp.get("intent"))
        d = self.distance.get(ts)
        if d:
            out.update(soft_threshold=d["score_threshold"], soft_distance=d["decision_distance"],
                       soft_conf_candle_num=d["soft_conf_candle_num"], candidate_id=d["candidate_id"])
            out["soft_evaluations"] = json.dumps([
                {"bar_ts": x["bar_ts"], "score": x["score_actual"], "accepted": x["accepted"],
                 "reason": x["rejection_reason"]} for x in self.distance_by_cand.get(d["candidate_id"], [])])
        out["first_rejection"] = rejection
        dec = self.decisions.get(ts)
        if dec:
            dr, rec = dec["decision"], dec["record"]
            fs = _num(dr.get("final_score"))
            if fs is None:
                fs = _num(dr.get("score"))   # refusals before the decision stage carry `score`
            out.update(decision_reached_engine_runner=True, decision=dr.get("decision"),
                       decision_reason=dr.get("reason"), decision_threshold=_num(dr.get("threshold_used")),
                       decision_final_score=fs, decision_regime=dr.get("regime"),
                       decision_dual_score=_num(dr.get("dual_score")),
                       decision_gate_reason=dr.get("gate_reason"),
                       equation_scores=json.dumps(rec))
            rv = (rec.get("regime_vote") or {})
            out.update(regime_vote_status=rv.get("status"), regime_vote_reason=rv.get("reason"),
                       regime_vote_engine=rv.get("engine"), regime_vote_direction=rv.get("vote_direction"),
                       approved_by=dr.get("approved_by"))
            if fs is not None:
                out["decision_would_pass_at"] = json.dumps(
                    {str(t): bool(fs >= t) for t in (0.55, 0.50, 0.45, 0.40, 0.35)})
        else:
            out["decision_reached_engine_runner"] = False
            out["decision_final_score"] = f"{NOT_RECORDED}:EngineRunner_not_called_at_this_bar"
        tr = self.trades.get(ts)
        if tr is not None:
            out.update(journal_trade_id=tr["trade_id"], journal_exit_reason=tr["exit_reason"],
                       journal_pnl_r_gross=_num(tr.get("pnl_r_gross")),
                       journal_pnl_rr_net=_num(tr.get("pnl_rr_net")),
                       journal_entry=_num(tr.get("entry_raw")), journal_stop=_num(tr.get("sl")),
                       journal_tp2=_num(tr.get("tp2")), journal_direction=str(tr["direction"]).lower())
        return out

    # -- lifecycle (failed stages included) --------------------------------------------------
    def candidate_at(self, pos: int) -> Optional[dict]:
        for p0, p1, lc in self.spans:
            if p0 <= pos <= p1:
                return {"candidate_id": lc["candidate_id"],
                        "cand_entered_states": json.dumps(lc["entered_states"]),
                        "cand_death_reason": lc["death_reason"], "cand_age_candles": lc["age_candles"],
                        "cand_trade_id": lc["trade_id"], "cand_score_at_approval": lc["score_at_approval"]}
        return None

    # -- M15 state progression ---------------------------------------------------------------
    def state_path(self, pos: int) -> dict:
        """Engine transitions since the setup left RANGE, up to and including this bar."""
        upto = [t for t in self.transitions if t[0] <= pos]
        start = 0
        for i in range(len(upto) - 1, -1, -1):
            if upto[i][2] == "RANGE":
                start = i + 1
                break
        path = upto[start:]
        return {"state_path": json.dumps([[str(t[1]), t[2]] for t in path]),
                "state_path_len": len(path),
                "bars_since_setup_start": (pos - path[0][0]) if path else None}


def fm_snapshot(joined: pd.DataFrame, ts_col: str, ts, canonical: list) -> dict:
    """Canonical FM values at the decision bar, with validity per feature."""
    row = joined.loc[joined[ts_col] == _n(ts)]
    if row.empty:
        return {"context_status": "BAR_NOT_IN_FEATURE_FRAME"}
    r = row.iloc[0]
    vals, invalid, absent = {}, [], []
    for name in canonical:
        if name not in r.index:
            absent.append(name)
            continue
        v = _num(r[name])
        if v is None:
            invalid.append(name)
        else:
            vals[name] = v
    h4 = {}
    for k, v in r.items():
        if str(k).startswith("h4__") and not isinstance(v, (pd.Timestamp,)):
            h4[k] = None if pd.isna(v) else (v if isinstance(v, str) else float(v))
    return {"context_status": "OK", "fm_values": json.dumps(vals),
            "fm_valid_n": len(vals), "fm_invalid": json.dumps(invalid),
            "fm_absent_from_frame": json.dumps(absent), "h4_context": json.dumps(h4, default=str)}
