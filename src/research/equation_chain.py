"""Local reference evaluator for the joined equation chain (user design 2026-11-02).

Runs one strategy through every layer of the chain on a date window and reports the funnel:

    candles -> FM features (FeaturePipeline) -> CRT state per bar (CRTStateResolver, the
    market_crt_states.yaml predicates) -> strategy signal -> account admission (active
    account rules) -> TP2-final exit walk -> booked R and money

and joins the CRT state on each bar to the strategy's signals and booked trades, so the
strategy equations can be read against the CRT state equations.

Reuses the research route unchanged (research.strategy_execution.execute_frame /
observe_signals / make_journal). It is the CPU reference any GPU (Kaggle T4) batch must
match. Exploratory only: no holdout, no economic claim.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATION = "EXPLORATORY_NOT_HOLDOUT"


def _corpus_path(instrument: str, timeframe: str) -> str:
    from src.control_plane.research_execution import research_corpora

    rows = [r for r in research_corpora(instrument)["corpora"] if r["timeframe"] == timeframe]
    if not rows:
        raise ValueError(f"no clock-reviewed {instrument} {timeframe} corpus under data/")
    return rows[0]["path"]


def _crt_states(enriched, vectors, instrument: str, *, file_offset: int, raw_rows: int) -> tuple[list[str], dict]:
    """CRT state on every enriched row (sequential: the resolver keeps state memory).

    Supply through features.resolver_supply (the one supported way). HTF window ids are
    counted from the corpus file's first row, so a window that starts mid-file keeps the
    file's HTF grid (``file_offset`` = position of the first raw row in the file).
    """
    from config_layer.production_config import get_prod_section
    from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
    from features.resolver_supply import build_resolver_supply

    resolver = CRTStateResolver(instrument=instrument)
    supply, supply_stats = build_resolver_supply(resolver, enriched, vectors)
    resolver.reset_counts()
    resolver.reset_memory()
    dropped = raw_rows - len(enriched)          # leading warmup rows FeaturePipeline dropped
    timeline = build_htf_id_timeline(file_offset + raw_rows,
                                     candles_per_htf=int(get_prod_section("backtest")["htf_candles_per_range"]),
                                     instrument=instrument)
    htf_ids = timeline[file_offset + dropped:]
    timestamps = enriched["timestamp"].tolist()
    states, errors = [], Counter()
    for i, features in enumerate(supply):
        try:
            states.append(resolver.resolve(features, timestamp=timestamps[i], htf_id=htf_ids[i]))
        except Exception as exc:  # counted and reported, never silently mapped to a state
            states.append("ERROR")
            errors[f"{type(exc).__name__}: {exc}"[:160]] += 1
    return states, {"errors": dict(errors.most_common(5)), "supply": supply_stats}


def evaluate_chain(instrument: str, timeframe: str, start: str, end: str, strategy_id: str,
                   direction: str, *, warmup_bars: int = 5000, corpus_path: str | None = None) -> dict:
    """Evaluate the joined chain for one strategy and direction on [start, end] (UTC dates, inclusive)."""
    import pandas as pd

    from config_layer.production_config import get_active_version
    from data_ingestion.corpus_store import load
    from src.control_plane.research_execution import _config
    from features.feature_pipeline import FeaturePipeline
    from features.strategy_context import context_arrays, row_context_values
    from research.strategy_execution import execute_frame, make_journal, observe_signals
    from strategies.strategy_orchestrator import _STRATEGY_CLASSES

    if direction not in ("LONG", "SHORT"):
        raise ValueError("direction must be LONG or SHORT")
    config, _identity = _config()
    path = corpus_path or _corpus_path(instrument, timeframe)
    corpus = load(ROOT / path, instrument, timeframe, sequence_check=True)
    frame = corpus.frame(parse_dates=["timestamp"])
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_localize(None)
    first, last = pd.Timestamp(start), pd.Timestamp(end) + pd.Timedelta(days=1)
    sample = frame[(frame.timestamp >= first) & (frame.timestamp < last)]
    if sample.empty:
        raise ValueError(f"no {instrument} {timeframe} bars in {start}..{end}")
    window_start = sample.timestamp.iloc[0]
    history = frame[frame.timestamp < window_start].tail(warmup_bars)
    file_offset = int(history.index[0] if len(history) else sample.index[0])
    frame = pd.concat([history, sample]).copy()
    frame["_research_position"] = range(len(frame))
    price_rows = frame.to_dict("records")
    frame.attrs["instrument"] = instrument
    pipeline = FeaturePipeline(frame, timeframe=timeframe)
    enriched, vectors = pipeline.run()
    context = context_arrays(enriched, pipeline._fp_cfg["swing_window"])
    rows = enriched.to_dict("records")

    def contexts(i, row, features):
        return row_context_values(context, i, {"instrument": instrument, "timeframe": timeframe,
                                               "timestamp": row["timestamp"]}, features)

    # layer: CRT state per bar (warmup rows included so the state memory is warm)
    states, state_info = _crt_states(enriched, vectors, instrument, file_offset=file_offset, raw_rows=len(frame))
    state_at = {int(r["_research_position"]): s for r, s in zip(rows, states)}
    in_window = [s for r, s in zip(rows, states) if r["timestamp"] >= window_start]

    # layers: strategy -> account -> exit (the research route, unchanged)
    strategy_cls = _STRATEGY_CLASSES[strategy_id]
    decisions, signal_errors = observe_signals(rows, strategy_cls(instrument, timeframe), direction=direction,
                                               start=window_start, contexts=contexts)
    report = execute_frame(rows, strategy_cls(instrument, timeframe), make_journal(config, instrument),
                           instrument=instrument, direction=direction, timeframe=timeframe,
                           start=window_start, ttl=config["setup"]["trade_ttl_candles"],
                           contexts=contexts, price_rows=price_rows)

    # join: CRT state x strategy signal x booked trade
    by_state: dict[str, dict] = defaultdict(lambda: {"bars": 0, "signals": 0, "trades": 0,
                                                    "net_r": 0.0, "net_inr": 0.0, "wins": 0})
    for s in in_window:
        by_state[s]["bars"] += 1
    for position, decision in decisions.items():
        if decision == "AGREES":
            by_state[state_at.get(position, "UNKNOWN")]["signals"] += 1
    for trade in report["trades"]:
        cell = by_state[state_at.get(int(trade["candle_open"]), "UNKNOWN")]
        cell["trades"] += 1
        cell["net_r"] += float(trade.get("pnl_rr_net") or 0.0)
        cell["net_inr"] += float(trade.get("pnl_inr_net") or 0.0)      # after cost and tax
        cell["wins"] += 1 if float(trade.get("pnl_rr_net") or 0.0) > 0 else 0
    table = []
    for state, cell in sorted(by_state.items(), key=lambda kv: -kv[1]["bars"]):
        n = cell["trades"]
        table.append({"crt_state": state, **{k: round(v, 4) if isinstance(v, float) else v for k, v in cell.items()},
                      "mean_net_r": round(cell["net_r"] / n, 4) if n else None,
                      "win_rate": round(cell["wins"] / n, 4) if n else None})
    counters = report["counters"]
    fx = float(config["capital_management"]["usd_to_inr_rate"])
    booked = report["account"]["booked_capital_inr"] - report["account"]["initial_capital_inr"]
    return {
        "instrument": instrument, "timeframe": timeframe, "strategy": strategy_id, "direction": direction,
        "window": {"start_utc": str(window_start), "end_utc": str(sample.timestamp.iloc[-1]),
                   "bars": len(sample), "warmup_bars": len(frame) - len(sample)},
        "source": {"path": path, "sha256": corpus.sha256, "clock_admission": corpus.admission_decision},
        "config": get_active_version(),
        "account": config["capital_management"]["active_account"],
        "funnel": {
            "bars": len(sample),
            "crt_state_errors": sum(1 for s in in_window if s == "ERROR"),
            "strategy_errors": counters.get("strategy_errors", 0),
            "directional_signals": counters.get("directional_signals", 0),
            "overlap_suppressed": counters.get("overlap_suppressed", 0),
            "invalid_geometry": counters.get("invalid_geometry", 0),
            "no_future_bar": counters.get("no_future_bar", 0),
            "account_rejected": counters.get("account_rejected", 0),
            "booked_trades": len(report["trades"]),
            "net_r": round(sum(float(t.get("pnl_rr_net") or 0.0) for t in report["trades"]), 4),
            "booked_inr": round(booked, 2), "booked_usd": round(booked / fx, 2),
        },
        "rejections": dict(Counter(r.get("reason") for r in report["rejections"])),
        "by_crt_state": table,
        "crt_supply": state_info["supply"],
        "errors": {"crt_state": state_info["errors"], "strategy": signal_errors or report["strategy_errors"]},
        "statistics": report["statistics"],
        "measured_at": datetime.now().isoformat(timespec="seconds"),
        "validation": VALIDATION, "economic_claims_allowed": False,
    }
