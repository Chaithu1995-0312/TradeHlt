"""run.py — build the three candidate populations on one corpus and walk both exit bases.

Populations
  every_bar   every priceable bar x LONG/SHORT; entry = decision-bar close, stop 1xATR, target
              2xATR with ATR = FM-074 `atr_14_raw` read DIRECTLY from the feature pipeline.
  structural  every CRT transition into SWEEP/DISPLACEMENT/EXPANSION/RETEST/EXECUTION (failed
              stages included), the engine's own entry/stop/target (`event_link`).
  soft_plan   every terminal RETEST decision (`RETEST_REPLAY`), geometry from the RETEST snapshot.
Exit bases
  barrier     fixed initial stop vs 2R target, ties kept ambiguous (`barrier.classify_barrier`).
  crt_policy  the engine's own position service (`event_link.walk_engine`); structural and soft
              plans only — an every-bar reference has no engine stop or displacement origin.

All reads of recorded engine output (events, telemetry, journal) come from the run this module
itself makes, so every candidate carries the run's own identity. Gross R; no cost; no authority.
"""
from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from research.candidate_comparison import barrier as bar_mod
from research.candidate_comparison import context as ctx_mod
from research.candidate_comparison.barrier import (HORIZON, INELIGIBLE, atr_eligibility,
                                                    classify_barrier, r_bounds)

_ROOT = Path(__file__).resolve().parents[3]
ATR_PERIOD = 14
POPULATIONS = ("every_bar", "structural", "soft_plan")
DECISION_THRESHOLD_GRID = (0.55, 0.50, 0.45, 0.40, 0.35)


def _bars(raw: pd.DataFrame) -> list:
    from research.oracle.labeler import Bar

    return [Bar(high=float(h), low=float(lo), close=float(c), open=float(o), index=i)
            for i, (o, h, lo, c) in enumerate(zip(raw["open"], raw["high"], raw["low"], raw["close"]))]


def _candles(raw: pd.DataFrame, aware: bool = False) -> list:
    from config_layer.crt_engine_v2 import Candle

    def _aware(ts):
        t = pd.Timestamp(ts)
        return (t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")).to_pydatetime()

    return [Candle(timestamp=_aware(ts) if aware else ts, open=float(o), high=float(h), low=float(lo), close=float(c),
                   volume=float(v), index=i)
            for i, (ts, o, h, lo, c, v) in enumerate(zip(raw["timestamp"], raw["open"], raw["high"],
                                                          raw["low"], raw["close"], raw["volume"]))]


def pipeline_features(raw: pd.DataFrame, calendar, timeframe: str) -> pd.DataFrame:
    """The FeaturePipeline output frame (warmup rows dropped by the pipeline itself)."""
    from features.feature_pipeline import FeaturePipeline

    enriched, _ = FeaturePipeline(raw[["timestamp", "open", "high", "low", "close", "volume"]].copy(),
                                  calendar=calendar, timeframe=timeframe).run()
    return enriched.reset_index(drop=True)


def _jsonl(path: Path) -> list:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _find_one(root: Path, pattern: str) -> Path:
    hits = sorted(root.rglob(pattern))
    if len(hits) != 1:
        raise RuntimeError(f"candidate_comparison: expected exactly one {pattern} under {root}, got {hits}")
    return hits[0]


def _n(ts) -> pd.Timestamp:
    """tz-naive UTC timestamp (the corpus frame is naive UTC; engine events are tz-aware UTC)."""
    t = pd.Timestamp(ts)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def _num(v) -> Optional[float]:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def every_bar_rows(raw: pd.DataFrame, bars: list, atr_by_ts: pd.Series, start_pos: int) -> list:
    rows = []
    for i in range(start_pos, len(bars)):
        ts = raw["timestamp"].iloc[i]
        atr = atr_by_ts.get(_n(ts))
        why = atr_eligibility(atr)
        for side in ("long", "short"):
            base = {"population": "every_bar", "timestamp": str(ts), "bar_pos": i, "direction": side,
                    "entry": bars[i].close, "atr": atr, "atr_source": "pipeline_atr_14_raw"}
            if why:
                rows.append({**base, "barrier_outcome": INELIGIBLE, "ineligible_reason": why})
                continue
            s = 1.0 if side == "long" else -1.0
            risk = bar_mod.STOP_ATR * float(atr)
            sl = bars[i].close - s * risk
            res = classify_barrier(side, bars[i].close, risk, bars[i + 1:i + 1 + HORIZON],
                                   entry_index=i)
            rows.append({**base, "stop": sl, "target": bars[i].close + s * bar_mod.TARGET_R * risk,
                         "risk": risk, "target_r": bar_mod.TARGET_R,
                         **{f"barrier_{k}": v for k, v in res.items()}})
    return rows


def structural_rows(events: list, raw: pd.DataFrame, bars: list, candles: list, engine,
                    start_pos: int, population: str = "structural") -> list:
    from research.state_entry.event_link import STOP_OK, walk_engine

    position = {_n(t): i for i, t in enumerate(raw["timestamp"])}
    rows = []
    for ev in events:
        # engine candle.index is NOT the corpus row (the engine stream is offset), so the
        # position is resolved by timestamp and a missing bar is an error, never a guess.
        pos = position.get(_n(ev.timestamp))
        if pos is None:
            raise RuntimeError(f"candidate_comparison: engine event {ev.timestamp} not in corpus")
        if pos < start_pos or pos >= len(bars):
            continue
        base = {"population": population, "timestamp": ev.timestamp, "bar_pos": pos,
                "direction": ev.direction, "state": ev.state, "end_state": ev.end_state,
                "entry": ev.close, "stop": ev.stop, "engine_atr": ev.atr_abs,
                "atr_source": "engine_atr_abs", "tp2_multiple": ev.tp2_multiple,
                "tp2": ev.tp2, "stop_status": ev.stop_status}
        if ev.stop_status != STOP_OK or ev.stop is None:
            rows.append({**base, "barrier_outcome": INELIGIBLE, "ineligible_reason": ev.stop_status})
            continue
        side = ev.direction
        s = 1.0 if side == "long" else -1.0
        risk = abs(ev.close - ev.stop)
        if not (math.isfinite(risk) and risk > 0) or (ev.stop - ev.close) * s >= 0:
            rows.append({**base, "barrier_outcome": INELIGIBLE, "ineligible_reason": "INVALID_GEOMETRY"})
            continue
        tp2 = ev.tp2 if ev.tp2 is not None else ev.close + s * ev.tp2_multiple * risk
        target_r = (tp2 - ev.close) * s / risk
        res = classify_barrier(side, ev.close, risk, bars[pos + 1:pos + 1 + HORIZON], entry_index=pos,
                               target_r=target_r)
        row = {**base, "risk": risk, "target": tp2, "target_r": target_r,
               **{f"barrier_{k}": v for k, v in res.items()}}
        eng = walk_engine(ev.close, side, ev.stop, ev.tp2_multiple, engine, candles, pos,
                          entry_atr=ev.atr_abs, displacement_origin=ev.displacement_origin,
                          max_forward=HORIZON)
        row.update({f"crt_{k}": v for k, v in eng.items()})
        rows.append(row)
    return rows


def summarise(frame: pd.DataFrame) -> dict:
    out: dict = {}
    for (pop, side), g in frame.groupby(["population", "direction"], dropna=False):
        targets = pd.to_numeric(g.get("target_r", pd.Series(index=g.index, dtype=float)), errors="coerce")
        need_target = g["barrier_outcome"].isin([bar_mod.WIN, bar_mod.AMBIGUOUS])
        if targets[need_target].isna().any():
            raise ValueError("barrier summary requires target_r for every win or ambiguous row")
        counts = g["barrier_outcome"].value_counts().to_dict()
        entry = {"n": int(len(g)), "barrier_counts": {k: int(v) for k, v in counts.items()},
                 "barrier": r_bounds(counts,
                     wins_r=float(targets[g["barrier_outcome"] == bar_mod.WIN].sum()),
                     ambiguous_r=float(targets[g["barrier_outcome"] == bar_mod.AMBIGUOUS].sum()))}
        if "crt_eng_status" in g:
            walked = g[g["crt_eng_status"].notna()]
            entry["crt_policy_status"] = {k: int(v) for k, v in walked["crt_eng_status"].value_counts().items()}
            if "crt_eng_rr" in g:
                rr = pd.to_numeric(walked["crt_eng_rr"], errors="coerce").dropna()
                if len(rr):
                    entry["crt_policy_gross_r"] = {"n": int(len(rr)), "mean": float(rr.mean()),
                                                   "wins_ge_2r": int((rr >= 1.999).sum())}
        if "dec_barrier_outcome" in g:
            dc = g["dec_barrier_outcome"].dropna().value_counts().to_dict()
            entry["decision_close_barrier_counts"] = {k: int(v) for k, v in dc.items()}
            dec_targets = pd.to_numeric(g.get("dec_target_r", pd.Series(index=g.index, dtype=float)), errors="coerce")
            need_dec = g["dec_barrier_outcome"].isin([bar_mod.WIN, bar_mod.AMBIGUOUS])
            if dec_targets[need_dec].isna().any():
                raise ValueError("decision barrier summary requires dec_target_r")
            entry["decision_close_barrier"] = r_bounds(dc,
                wins_r=float(dec_targets[g["dec_barrier_outcome"] == bar_mod.WIN].sum()),
                ambiguous_r=float(dec_targets[g["dec_barrier_outcome"] == bar_mod.AMBIGUOUS].sum()))
        out[f"{pop}|{side}"] = entry
    return out


def run(csv_path: Path, *, instrument: str, timeframe: str = "M15", registry: Optional[str] = None,
        out_root: Optional[Path] = None) -> tuple:
    from data_ingestion.corpus_store import load as corpus_load
    from research.bar_pipeline.config_scope import registry_version
    from research.bar_pipeline.engine_trace import run_engine_trace
    from research.bar_pipeline.htf import build_htf_layer, join_htf_to_base
    from research.state_entry.event_link import capture_transitions

    t0 = time.time()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = (out_root or _ROOT / "results" / "candidate_comparison") / f"{instrument}_{timeframe}_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=True)

    with registry_version(registry) as resolved:
        corpus = corpus_load(csv_path, instrument, timeframe, plausibility=True)
        raw = corpus.frame(parse_dates=["timestamp"]).reset_index(drop=True)
        print(f"[candidate_comparison] corpus {corpus.path} rows={corpus.n_rows} "
              f"sha256={corpus.sha256} registry={resolved}")
        bars, candles = _bars(raw), _candles(raw)
        aware_candles = _candles(raw, aware=True)   # the engine exit walk requires tz-aware bars

        # direct ATR (pipeline) + independent parity check
        feats = pipeline_features(raw, corpus.calendar, timeframe)
        atr_by_ts = pd.Series(feats["atr_14_raw"].to_numpy(dtype="float64"),
                              index=pd.DatetimeIndex(feats["timestamp"].map(_n)))
        # parity: `atr_14_raw` is the 14-bar SMA of the pipeline's own `true_range` column. No
        # true-range geometry is re-derived here (feature math has one owner, §3.3b).
        tr_sma = feats["true_range"].rolling(ATR_PERIOD).mean()
        both = pd.DataFrame({"p": feats["atr_14_raw"].to_numpy(dtype="float64"),
                             "d": tr_sma.to_numpy(dtype="float64")}).dropna()
        atr_parity = float((both["p"] - both["d"]).abs().max()) if len(both) else float("nan")

        sink: list = []
        engines: list = []
        decisions: list = []
        with capture_transitions(sink, engines), ctx_mod.capture_decisions(decisions):
            trace = run_engine_trace(Path(corpus.path), instrument=instrument, version=resolved,
                                     out_dir=run_dir / "engine_backtest")
        if not engines:
            raise RuntimeError("candidate_comparison: no CRTEngine observed during the run")
        engine = engines[0]

        htf_frames, htf_stats = build_htf_layer(candles, corpus.calendar, rules=("H4",))
        joined = join_htf_to_base(feats, htf_frames["H4"], "H4")

    ts_col = "timestamp"
    joined[ts_col] = pd.to_datetime(joined[ts_col]).map(_n)
    first_matrix_ts = _n(joined[ts_col].iloc[0])
    first_atr_ts = atr_by_ts.dropna().index[0]
    start_ts = max(first_matrix_ts, _n(first_atr_ts))
    start_pos = int(raw.index[pd.DatetimeIndex(raw["timestamp"].map(_n)) >= start_ts][0])

    out = run_dir / "engine_backtest"
    telemetry = _jsonl(_find_one(out, "*_crt_telemetry.jsonl"))
    events_log = _jsonl(_find_one(out, "*_events.jsonl"))
    trades = ctx_mod.trades_from_events(events_log)

    from features.feature_schema import CANONICAL_FEATURES

    position = {_n(t): i for i, t in enumerate(raw["timestamp"])}
    rec = ctx_mod.RunRecord(events_log, telemetry, trades, decisions, position)

    rows = every_bar_rows(raw, bars, atr_by_ts, start_pos)
    struct = structural_rows(sink, raw, bars, aware_candles, engine, start_pos)

    # failed stages: every candidate the engine tracked appears, even with no transition snapshot
    seen = {(rec.candidate_at(r["bar_pos"]) or {}).get("candidate_id") for r in struct}
    for p0, p1, lc in rec.spans:
        if lc["candidate_id"] not in seen and p0 >= start_pos:
            struct.append({"population": "structural", "timestamp": str(raw["timestamp"].iloc[p0]),
                           "bar_pos": p0, "direction": None, "state": "CANDIDATE_ONLY",
                           "barrier_outcome": INELIGIBLE,
                           "ineligible_reason": "NO_TRANSITION_SNAPSHOT"})
    rows += struct

    # soft-confirmation plans: RETEST snapshot geometry (as recorded) AND the decision-bar close
    retests = [e for e in sink if e.state == "RETEST"]
    soft_rows = []
    for ts_dec, rp in sorted(rec.replay.items()):
        dec_pos = position.get(ts_dec)
        side = "long" if rp["direction"] == 1 else "short"
        cands = [e for e in retests if _n(e.timestamp) <= ts_dec and e.direction == side]
        base = {"population": "soft_plan", "decision_ts": str(ts_dec), "decision_bar_pos": dec_pos}
        if not cands or dec_pos is None:
            soft_rows.append({**base, "timestamp": str(ts_dec), "bar_pos": dec_pos, "direction": side,
                              "barrier_outcome": INELIGIBLE, "ineligible_reason": "NO_RETEST_SNAPSHOT"})
            continue
        snap = cands[-1]
        pr = structural_rows([snap], raw, bars, aware_candles, engine, start_pos, population="soft_plan")
        if not pr:
            soft_rows.append({**base, "timestamp": snap.timestamp, "direction": side,
                              "barrier_outcome": INELIGIBLE, "ineligible_reason": "BEFORE_COMMON_START"})
            continue
        row = {**pr[0], **base, "pricing_basis": "retest_close_as_recorded"}
        row["retest_bar_pos"] = position.get(_n(snap.timestamp))
        # pricing at the DECISION bar close: same stop, same target multiple, entry = that close
        entry = bars[dec_pos].close
        sgn = 1.0 if side == "long" else -1.0
        risk = abs(entry - snap.stop) if snap.stop is not None else float("nan")
        if snap.stop is None or not (math.isfinite(risk) and risk > 0) or (snap.stop - entry) * sgn >= 0:
            row["dec_barrier_outcome"] = INELIGIBLE
            row["dec_ineligible_reason"] = "INVALID_GEOMETRY_AT_DECISION_CLOSE"
        else:
            from research.state_entry.event_link import walk_engine

            tgt = entry + sgn * snap.tp2_multiple * risk
            res = classify_barrier(side, entry, risk, bars[dec_pos + 1:dec_pos + 1 + HORIZON],
                                   entry_index=dec_pos, target_r=snap.tp2_multiple)
            row.update({"dec_entry": entry, "dec_stop": snap.stop, "dec_target": tgt, "dec_risk": risk,
                        "dec_target_r": snap.tp2_multiple,
                        **{f"dec_barrier_{k}": v for k, v in res.items()}})
            eng = walk_engine(entry, side, snap.stop, snap.tp2_multiple, engine, aware_candles, dec_pos,
                              entry_atr=snap.atr_abs, displacement_origin=snap.displacement_origin,
                              max_forward=HORIZON)
            row.update({f"dec_crt_{k}": v for k, v in eng.items()})
        # journal-geometry walk for plans that became trades
        j = rec.trades.get(ts_dec)
        if j is not None:
            jside = str(j["direction"]).lower()
            jr = abs(float(j["entry_raw"]) - float(j["sl"]))
            if jr > 0:
                js = 1.0 if jside == "long" else -1.0
                jres = classify_barrier(jside, float(j["entry_raw"]), jr,
                                        bars[dec_pos + 1:dec_pos + 1 + HORIZON], entry_index=dec_pos,
                                        target_r=(float(j["tp2"]) - float(j["entry_raw"])) * js / jr)
                row.update({f"journal_geom_{k}": v for k, v in jres.items()})
        soft_rows.append(row)
    rows += soft_rows

    frame = pd.DataFrame(rows)
    canon = list(CANONICAL_FEATURES)
    ctx_rows = []
    for _, r in frame.iterrows():
        if r["population"] == "every_bar":
            ctx_rows.append({})
            continue
        # a plan's recorded decision happens at its decision bar; a structural row's at its own bar
        ts = r["decision_ts"] if r["population"] == "soft_plan" and isinstance(r.get("decision_ts"), str)             else r["timestamp"]
        c = {**rec.at(ts), **ctx_mod.fm_snapshot(joined, ts_col, ts, canon),
             **rec.state_path(int(r["bar_pos"]))}
        c.update(rec.candidate_at(int(r["bar_pos"])) or {})
        # the founding-ATR handover is written at the RETEST bar, one bar before a plan's decision
        if r["population"] == "soft_plan" and r.get("timestamp") is not None:
            prov = rec.at(r["timestamp"]).get("engine_atr_provenance")
            if prov:
                c["engine_atr_provenance"] = prov
        # a RETEST row's terminal decision is recorded on the next bar: carry it as plan_*
        if r["population"] == "structural" and r.get("state") == "RETEST" and int(r["bar_pos"]) + 1 < len(raw):
            nxt = rec.at(raw["timestamp"].iloc[int(r["bar_pos"]) + 1])
            c.update({f"plan_{k}": v for k, v in nxt.items()
                      if k in ("first_rejection", "soft_score", "soft_threshold", "soft_distance",
                               "decision_final_score", "decision_threshold", "decision_reason",
                               "equation_scores", "journal_trade_id", "journal_pnl_r_gross")})
        if r["population"] == "structural" and "engine_atr_provenance" not in c:
            c["engine_atr_provenance"] = "engine_state.atr_abs (no founding-ATR record before RETEST)"
        ctx_rows.append(c)
    frame = pd.concat([frame.reset_index(drop=True), pd.DataFrame(ctx_rows)], axis=1)
    frame.to_csv(run_dir / "candidates.csv", index=False)

    summary = summarise(frame)
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir).replace("\\", "/"),
        "instrument": instrument, "timeframe": timeframe, "registry_version": resolved,
        "corpus": corpus.provenance(),
        "spec": {"stop_atr": bar_mod.STOP_ATR, "target_r": bar_mod.TARGET_R, "horizon": HORIZON,
                 "atr": "FM-074 atr_14_raw (SMA14 of true range incl. decision bar), direct",
                 "same_bar": "AMBIGUOUS, excluded from definite winners",
                 "unresolved": "CENSORED"},
        "common_start": {"timestamp": str(start_ts), "bar_pos": start_pos},
        "atr_parity_max_abs_diff_vs_true_range_sma": atr_parity,
        "rows": {p: int((frame["population"] == p).sum()) for p in POPULATIONS},
        "structural_snapshots_captured": len(sink),
        "recorded_run": {"events": len(events_log), "telemetry": len(telemetry),
                         "trades": int(len(trades)), "lt_id": trace["lt_id"]},
        "lifecycle_candidates": len(rec.lifecycle),
        "lifecycle_candidates_in_rows": int(frame.get("candidate_id", pd.Series(dtype=object)).nunique()),
        "engine_runner_decisions_captured": len(decisions),
        "h4_layer": htf_stats,
        "h4_atr_null_share": float(frame["h4_context"].dropna().map(lambda x: json.loads(x).get("h4__atr_14_raw") is None).mean()) if "h4_context" in frame else None,
        "context_source": "FeaturePipeline output (SEM-018 bar matrix not used: build_bar_matrix reads the pre-13.0 `atr` column)",
        "authority": "research_diagnostic_only", "cost_basis": "GROSS_ONLY",
        "seconds": round(time.time() - t0, 1),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return run_dir, manifest, summary
