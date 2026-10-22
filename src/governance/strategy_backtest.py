"""
strategy_backtest.py
================================================================================
StrategyBacktester — per-strategy historical performance measurement.

Loads M15 OHLCV CSV data, runs the FeaturePipeline to derive indicators, then
simulates each of the 10 strategies candle-by-candle. Trades are forward-
simulated: for each BUY/SELL signal the next max_forward_candles bars are
scanned to see if price hits TP (win) or SL (loss) first.

Returns per-strategy metrics compatible with MultiStrategyValidator and the
governance ValidationReport format.

Usage
-----
    from governance.strategy_backtest import StrategyBacktester

    bt = StrategyBacktester(pair="EURUSD", timeframe="M15")
    results = bt.run("data/EURUSD_M15.csv")
    # results: {strategy_id: StrategyMetrics}

Config: reads strategy_engine params from production config automatically.
================================================================================
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

import pandas as pd

from features.feature_pipeline import FeaturePipeline          # type: ignore
from features.feature_schema import CANONICAL_FEATURES          # type: ignore
from data_ingestion.ohlcv_schema import validate_ohlcv_frame    # type: ignore
from strategies.strategy_orchestrator import _STRATEGY_CLASSES  # type: ignore
from utils.logging_config import get_flow_logger                # type: ignore
from config_layer.strict_config import tunables as _tunables

# Config-first (2026-10-21): thresholds live in the top-level `governance_params` section.
_GP = _tunables("governance_params", ("score_min_trades", "score_wr_floor", "score_wr_span", "score_pf_span", "score_dd_scale_inr", "score_vol_trades", "score_w_wr", "score_w_pf", "score_w_dd", "score_w_vol", "csv_length_margin", ), consumer="strategy_backtest")


logger = get_flow_logger("COLLECTOR")

_USD_TO_INR = 84.0
_WARMUP     = 60   # candles to skip before counting signals
_MAX_FWD    = 40   # max candles to look ahead for SL/TP hit


@dataclass
class StrategyMetrics:
    """Per-strategy backtest result."""
    strategy_id:    str
    trade_count:    int       = 0
    win_count:      int       = 0
    loss_count:     int       = 0
    timeout_count:  int       = 0
    total_pnl_inr:  float     = 0.0
    gross_profit:   float     = 0.0
    gross_loss:     float     = 0.0
    max_drawdown:   float     = 0.0   # peak-to-trough in INR
    win_rate:       float     = 0.0   # wins / (wins + losses)
    profit_factor:  float     = 0.0   # gross_profit / |gross_loss|
    expectancy_inr: float     = 0.0   # avg P&L per trade
    score:          float     = 0.0   # composite governance score

    def finalise(self) -> None:
        decided = self.win_count + self.loss_count
        if decided > 0:
            self.win_rate = round(self.win_count / decided, 4)
        if self.gross_loss > 0:
            self.profit_factor = round(self.gross_profit / self.gross_loss, 3)
        if self.trade_count > 0:
            self.expectancy_inr = round(self.total_pnl_inr / self.trade_count, 2)
        self.score = self._compute_score()

    def _compute_score(self) -> float:
        """Composite score in [0, 1] used by MultiStrategyValidator."""
        G = _GP
        if self.trade_count < G["score_min_trades"]:
            return 0.0
        wr_score  = min(1.0, max(0.0, (self.win_rate - G["score_wr_floor"]) / G["score_wr_span"]))
        pf_score  = min(1.0, max(0.0, (self.profit_factor - 1.0) / G["score_pf_span"]))
        dd_score  = max(0.0, 1.0 - self.max_drawdown / G["score_dd_scale_inr"])
        vol_score = min(1.0, self.trade_count / G["score_vol_trades"])
        return round(G["score_w_wr"] * wr_score + G["score_w_pf"] * pf_score + G["score_w_dd"] * dd_score + G["score_w_vol"] * vol_score, 4)

    def to_dict(self) -> dict:
        return {
            "strategy_id":    self.strategy_id,
            "trades":         self.trade_count,
            "wins":           self.win_count,
            "losses":         self.loss_count,
            "timeouts":       self.timeout_count,
            "win_rate":       self.win_rate,
            "profit_factor":  self.profit_factor,
            "expectancy_inr": self.expectancy_inr,
            "total_pnl_inr":  round(self.total_pnl_inr, 2),
            "max_drawdown":   round(self.max_drawdown, 2),
            "score":          self.score,
        }


class StrategyBacktester:
    """
    Runs all 10 strategies candle-by-candle against a CSV and returns
    per-strategy StrategyMetrics.

    Feature contract: builds CANONICAL_FEATURES dict first (same format as
    BacktestRunner / live_engine_hook), then merges strategy-specific extras.
    If backtest and live diverge on features, live_engine_hook is updated to
    match — backtest is the reference implementation.

    Forward-sim (governance-specific — not a production path):
      This loop exists ONLY to measure per-strategy win/loss rates for the
      governance gate in MultiStrategyValidator.  It does NOT replace
      BacktestRunner.  For system-level metrics use BacktestRunner directly.

      BUY signal:  scan subsequent candles; win if high >= tp, loss if low <= sl.
      SELL signal: scan subsequent candles; win if low <= tp, loss if high >= sl.
      If neither in max_forward_candles → TIMEOUT (excluded from win/loss ratio).
    """

    def __init__(
        self,
        pair: str = "EURUSD",
        timeframe: str = "M15",
        warmup: int = _WARMUP,
        max_forward_candles: int = _MAX_FWD,
    ) -> None:
        self._pair     = pair
        self._tf       = timeframe
        self._warmup   = warmup
        self._max_fwd  = max_forward_candles

    def run(self, csv_path: str) -> Dict[str, StrategyMetrics]:
        """
        Run all 10 strategies against a CSV file.

        Returns {strategy_id: StrategyMetrics} for every strategy class
        registered in _STRATEGY_CLASSES.
        """
        # CH-corpus-ssot (2026-10-08): candles from the authoritative corpus (corpus_store.load),
        # the same admitted, hashed bytes every other consumer of this corpus sees.
        from data_ingestion.corpus_store import load as corpus_load

        try:
            self.corpus = corpus_load(csv_path, sequence_check=False)
        except (FileNotFoundError, OSError) as exc:
            logger.warning("StrategyBacktester: cannot open %s: %s", csv_path, exc)
            return {}
        df = self.corpus.frame(parse_dates=["timestamp"])
        if len(df) < self._warmup + self._max_fwd + _GP["csv_length_margin"]:
            logger.warning(
                "StrategyBacktester: CSV too short (%d rows) for %s — skipping.",
                len(df), csv_path,
            )
            return {}

        logger.info(
            "StrategyBacktester: loaded %d candles from %s", len(df), csv_path
        )

        # Strict schema gate — fail fast on a malformed source (raises, never
        # swallowed by the FeaturePipeline try-block below).
        validate_ohlcv_frame(df, source=f"Historical dataset {csv_path}")

        pipeline = FeaturePipeline(df)
        try:
            features_df, _ = pipeline.run()
        except Exception as exc:
            logger.warning("StrategyBacktester: FeaturePipeline failed: %s", exc)
            return {}

        # Instantiate all strategy objects
        strategies = {}
        for sid, cls in _STRATEGY_CLASSES.items():
            try:
                strategies[sid] = cls(pair=self._pair, timeframe=self._tf)
            except Exception as exc:
                logger.warning("StrategyBacktester: cannot init %s: %s", sid, exc)

        metrics: Dict[str, StrategyMetrics] = {
            sid: StrategyMetrics(strategy_id=sid) for sid in strategies
        }

        from features.strategy_context import context_arrays, context_for_row
        ctx = context_arrays(features_df, pipeline._fp_cfg["swing_window"])
        highs  = features_df["high"].values
        lows   = features_df["low"].values
        n      = len(features_df)

        for i in range(self._warmup, n - self._max_fwd):
            row = features_df.iloc[i]
            # Build canonical feature dict — identical format to BacktestRunner.
            # This ensures governance validation uses the same feature contract
            # as production.  Strategy-specific extras are merged on top.
            feat = self._row_to_features(row)
            feat.update(context_for_row(ctx, i))
            candle = {
                "open":   float(row["open"]),
                "high":   float(row["high"]),
                "low":    float(row["low"]),
                "close":  float(row["close"]),
                "volume": float(row["volume"]),
                "timestamp": row.get("timestamp"),
            }

            for sid, strategy in strategies.items():
                try:
                    result = strategy.compute(feat, candle)
                except Exception:
                    continue

                if not result.is_actionable():
                    continue
                if result.entry <= 0.0 or result.sl <= 0.0 or result.tp <= 0.0:
                    continue

                # Forward-scan for SL/TP hit
                win, loss = False, False
                for j in range(i + 1, min(i + 1 + self._max_fwd, n)):
                    h, l = highs[j], lows[j]
                    if result.signal == "BUY":
                        if h >= result.tp:
                            win = True; break
                        if l <= result.sl:
                            loss = True; break
                    else:  # SELL
                        if l <= result.tp:
                            win = True; break
                        if h >= result.sl:
                            loss = True; break

                m = metrics[sid]
                m.trade_count += 1
                if win:
                    m.win_count    += 1
                    m.gross_profit += result.tp_inr
                    m.total_pnl_inr += result.tp_inr
                elif loss:
                    m.loss_count   += 1
                    m.gross_loss   += result.sl_inr
                    m.total_pnl_inr -= result.sl_inr
                else:
                    m.timeout_count += 1

                # Running drawdown tracker (simplified: worst contiguous loss run)
                if m.total_pnl_inr < 0 and abs(m.total_pnl_inr) > m.max_drawdown:
                    m.max_drawdown = abs(m.total_pnl_inr)

        for m in metrics.values():
            m.finalise()
            logger.info(
                "StrategyBacktester: %s | trades=%d win_rate=%.1f%% PF=%.2f score=%.3f",
                m.strategy_id, m.trade_count, m.win_rate * 100,
                m.profit_factor, m.score,
            )

        return metrics

    @staticmethod
    def _row_to_features(row: "pd.Series") -> dict:
        """The strategy feature dict for one FeaturePipeline row: the 79 canonical slots with
        their SCHEMA values (numeric trend_bias / break_of_structure / volatility_regime, 0/1
        swing flags) plus the strategy context of ``features.strategy_context`` that a single row
        carries (bands, swing prices, FM-142 zone bounds).

        2026-10-21 (user: one keyword, one meaning): this adapter used to re-map slots to labels
        (trend_bias 'bullish', swing_high = a PRICE, volatility_regime 'RANGING') and to supply
        constant pattern_score / zone_strength 0.5 and spread_pct 0.0001. Those are gone:
        unknown context is MISSING, never a made-up value. FM-140/141 need the whole frame and
        are added by ``run`` through ``features.strategy_context.context_arrays``.
        """
        from features.strategy_context import FRAME_COLUMNS
        out: dict = {}
        for f in CANONICAL_FEATURES:
            if f in row.index and row[f] is not None:
                out[f] = float(row[f])      # an absent slot stays absent (strategies then no-trade)
        for c in FRAME_COLUMNS:
            v = row.get(c)
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
            if c.endswith("_zone_side"):
                out[c] = 0.0 if v != v else v
            elif v == v:
                out[c] = v
        return out
