"""
market_state_cluster_engine.py
==============================
Cluster-native market state classification.

Market regimes EMERGE from the statistical profile of the cluster the current
bar is assigned to, combined with structural indicators (sweep density, BOS
density, displacement, volatility).

NO EMA thresholds. NO hardcoded regime-from-indicator rules.
Regimes are derived from cluster statistics learned from replay history.

Output regimes:
    TREND_EXPANSION        — high RR persistence, BOS dominant, low trap
    RANGE_TRAP             — high trap frequency, sweep dense, mean_rr ≈ 0
    LIQUIDITY_COMPRESSION  — low volatility, low BOS, high liquidity proximity
    BREAKOUT_CONTINUATION  — positive RR, recent BOS, displacement present
    VOLATILE_REVERSAL      — high std_rr, high sweep density, instability
    TRANSITIONAL_CHAOS     — high entropy, low cluster confidence, timeout-heavy

Production safety:
  - Cooldown of 5 bars prevents regime chattering
  - Returns TRANSITIONAL_CHAOS with confidence=0 when no cluster stats available
  - All scoring functions are pure (no state); only cooldown logic is stateful
  - A non-mapping feature payload still returns TRANSITIONAL_CHAOS.
  - A mapping that omits a required feature key raises ConfigKeyMissingError.
"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Optional

from config_layer.strict_config import ConfigKeyMissingError, require_all, tunables

from utils.logging_config import get_flow_logger

_FEATURE_KEYS = (
    "volatility_ratio",
    "sweep_detected",
    "double_sweep",
    "break_of_structure",
    "disp_strength",
    "liquidity_distance",
    "liquidity_proximity_score",
    "volume_spike",
    "atr_relative",
    "candles_since_sweep",
)
_REPLAY_KEYS = ("market_state_entropy", "transition_probability")

logger = get_flow_logger("MARKET_STATE_CLUSTER")

# ── Regime labels ─────────────────────────────────────────────────────────────

TREND_EXPANSION        = "TREND_EXPANSION"
RANGE_TRAP             = "RANGE_TRAP"
LIQUIDITY_COMPRESSION  = "LIQUIDITY_COMPRESSION"
BREAKOUT_CONTINUATION  = "BREAKOUT_CONTINUATION"
VOLATILE_REVERSAL      = "VOLATILE_REVERSAL"
TRANSITIONAL_CHAOS     = "TRANSITIONAL_CHAOS"

_ALL_REGIMES = (
    TREND_EXPANSION,
    RANGE_TRAP,
    LIQUIDITY_COMPRESSION,
    BREAKOUT_CONTINUATION,
    VOLATILE_REVERSAL,
    TRANSITIONAL_CHAOS,
)

# Config-first (2026-10-21): the classification thresholds, scoring weights, neutral priors, cooldown and
# minimum-sample count live in the top-level `market_state_scoring` production-config section.
MSC_CONFIG_KEYS = (
    "min_cluster_samples", "cooldown_bars", "neutral_score", "cluster_conf_saturation_samples", "no_stats",
    "vol_high", "vol_low", "liq_pressure_compressed", "compression_dist_scale", "compression_atr_scale",
    "persistence_saturation_bars", "rr_norm", "disp_norm_trend", "staleness_norm_days", "breakout_recent_bars",
    "trend_expansion", "range_trap", "liquidity_compression", "breakout_continuation", "volatile_reversal",
    "transitional_chaos",
)


def load_msc_params() -> dict:
    return tunables("market_state_scoring", MSC_CONFIG_KEYS, consumer="market_state_cluster_engine")


@dataclass
class MarketStateOutput:
    """Full market state classification result."""
    market_state:       str
    cluster_id:         int
    cluster_confidence: float
    state_persistence:  float
    volatility_profile: str    # "low" | "medium" | "high"
    liquidity_profile:  str    # "compressed" | "normal" | "swept"
    trap_probability:   float
    compression_score:  float


class MarketStateClusterEngine:
    """
    Derives market state from cluster statistics + structural features.

    Parameters
    ----------
    min_cluster_samples : int
        Minimum samples needed for a cluster to contribute a regime vote.
    cooldown_bars : int
        Minimum bars between regime transitions (prevents chattering).
    """

    def __init__(
        self,
        min_cluster_samples: Optional[int] = None,
        cooldown_bars: Optional[int] = None,
        params: Optional[dict] = None,
    ):
        self._p              = dict(params) if params is not None else load_msc_params()
        self._min_samples    = self._p["min_cluster_samples"] if min_cluster_samples is None else min_cluster_samples
        self._cooldown       = self._p["cooldown_bars"] if cooldown_bars is None else cooldown_bars
        self._last_regime    = TRANSITIONAL_CHAOS
        self._bars_since_change = 0
        self._persistence_count = 0

    def classify(
        self,
        features: dict,
        cluster_stats: Optional[object] = None,    # ClusterStats from ReplayMemoryEngine
        replay_features: Optional[dict] = None,    # from ReplayMemoryEngine.get_replay_features()
    ) -> MarketStateOutput:
        """
        Classify market state from canonical features + cluster statistics.

        Parameters
        ----------
        features       : canonical feature dict. Required keys (no fallback):
                         volatility_ratio, sweep_detected, double_sweep,
                         break_of_structure, disp_strength, liquidity_distance,
                         liquidity_proximity_score, volume_spike, atr,
                         candles_since_sweep. A missing key raises
                         ConfigKeyMissingError. retest_depth is not read.
        cluster_stats  : ClusterStats object from ReplayMemoryEngine (optional).
                         When None or under-sampled, the no-stats arm uses the
                         neutral cluster statistics below.
        replay_features: required when cluster_stats is present and n_samples
                         clears the minimum. Keys: market_state_entropy,
                         transition_probability.

        Returns
        -------
        MarketStateOutput. ConfigKeyMissingError is re-raised. Any other
        exception still returns the fail-open transitional output.
        """
        try:
            return self._classify_inner(features, cluster_stats, replay_features)
        except ConfigKeyMissingError:
            raise
        except Exception as exc:
            logger.warning(
                "MarketStateClusterEngine.classify() failed (fail-open): %s", exc
            )
            return MarketStateOutput(
                market_state       = TRANSITIONAL_CHAOS,
                cluster_id         = -1,
                cluster_confidence = 0.0,
                state_persistence  = 0.0,
                volatility_profile = "medium",
                liquidity_profile  = "normal",
                trap_probability   = self._p["neutral_score"],
                compression_score  = 0.0,
            )

    # ── Private ───────────────────────────────────────────────────────────────

    def _classify_inner(
        self,
        features: dict,
        cluster_stats: Optional[object],
        replay_features: Optional[dict],
    ) -> MarketStateOutput:
        P = self._p
        cluster_id = cluster_stats.cluster_id if cluster_stats is not None else -1

        if not isinstance(features, Mapping):
            raise TypeError(
                f"MarketStateClusterEngine features must be a mapping, got {type(features).__name__}"
            )
        feat = require_all(
            features, _FEATURE_KEYS,
            section_name="features", consumer="MarketStateClusterEngine",
        )
        volatility_ratio     = float(feat["volatility_ratio"])
        sweep_detected       = float(feat["sweep_detected"])
        double_sweep         = float(feat["double_sweep"])
        bos                  = float(feat["break_of_structure"])
        disp_strength        = float(feat["disp_strength"])
        liquidity_dist       = float(feat["liquidity_distance"])
        liquidity_pressure   = float(feat["liquidity_proximity_score"])
        vol_spike            = float(feat["volume_spike"])
        atr                  = float(feat["atr_relative"])
        candles_since_sweep = float(feat["candles_since_sweep"])

        # ── Extract cluster/replay statistics ─────────────────────────────────
        cs = cluster_stats
        has_stats = cs is not None and cs.n_samples >= self._min_samples

        if has_stats:
            hist_winrate    = float(cs.win_rate)
            hist_mean_rr    = float(cs.mean_rr)
            hist_std_rr     = float(cs.std_rr)
            trap_freq       = float(cs.trap_frequency)
            staleness       = float(cs.staleness_days)
            cluster_conf    = min(1.0, cs.n_samples / P["cluster_conf_saturation_samples"])
            rf = require_all(
                replay_features if isinstance(replay_features, Mapping) else None,
                _REPLAY_KEYS,
                section_name="replay_features", consumer="MarketStateClusterEngine",
            )
            entropy         = float(rf["market_state_entropy"])
            transition_prob = float(rf["transition_probability"])
        else:
            ns = P["no_stats"]
            hist_winrate, hist_mean_rr, hist_std_rr = ns["hist_winrate"], ns["hist_mean_rr"], ns["hist_std_rr"]
            trap_freq, staleness, entropy, transition_prob = (
                ns["trap_freq"], ns["staleness"], ns["entropy"], ns["transition_prob"])
            cluster_conf = 0.0

        # ── Volatility profile ────────────────────────────────────────────────
        if volatility_ratio > P["vol_high"]:
            vol_profile = "high"
        elif volatility_ratio < P["vol_low"]:
            vol_profile = "low"
        else:
            vol_profile = "medium"

        # ── Liquidity profile ─────────────────────────────────────────────────
        if double_sweep > 0 or sweep_detected > 0:
            liq_profile = "swept"
        elif liquidity_pressure > P["liq_pressure_compressed"]:
            liq_profile = "compressed"
        else:
            liq_profile = "normal"

        # ── Compression score ─────────────────────────────────────────────────
        # High when price is very close to a liquidity level AND ATR is small
        compression_score = max(0.0, 1.0 - liquidity_dist / P["compression_dist_scale"]) * max(0.0, 1.0 - atr * P["compression_atr_scale"])
        compression_score = max(0.0, min(1.0, compression_score))

        # ── Regime scoring (emergent — no if-EMA-then-trend rules) ────────────
        scores = {
            TREND_EXPANSION:       self._score_trend_expansion(
                                       hist_mean_rr, hist_winrate, bos,
                                       disp_strength, trap_freq, hist_std_rr),
            RANGE_TRAP:            self._score_range_trap(
                                       trap_freq, sweep_detected, hist_mean_rr,
                                       hist_std_rr, liq_profile),
            LIQUIDITY_COMPRESSION: self._score_liquidity_compression(
                                       compression_score, vol_profile, bos,
                                       sweep_detected),
            BREAKOUT_CONTINUATION: self._score_breakout_continuation(
                                       hist_winrate, hist_mean_rr, bos,
                                       disp_strength, candles_since_sweep),
            VOLATILE_REVERSAL:     self._score_volatile_reversal(
                                       hist_std_rr, sweep_detected, double_sweep,
                                       vol_spike, vol_profile),
            TRANSITIONAL_CHAOS:    self._score_transitional_chaos(
                                       entropy, transition_prob, cluster_conf,
                                       staleness),
        }

        best_regime = max(scores, key=lambda k: scores[k])

        # ── Cooldown: only switch if cooldown elapsed ─────────────────────────
        if best_regime != self._last_regime:
            if self._bars_since_change < self._cooldown:
                # Suppress transition — stay in current regime
                best_regime = self._last_regime
                self._bars_since_change += 1
                # persistence count keeps incrementing while locked
                self._persistence_count += 1
            else:
                # Transition allowed
                self._last_regime = best_regime
                self._bars_since_change = 0
                self._persistence_count = 0
        else:
            self._bars_since_change += 1
            self._persistence_count += 1

        state_persistence = min(1.0, self._persistence_count / P["persistence_saturation_bars"])

        return MarketStateOutput(
            market_state       = best_regime,
            cluster_id         = cluster_id,
            cluster_confidence = round(cluster_conf, 4),
            state_persistence  = round(state_persistence, 4),
            volatility_profile = vol_profile,
            liquidity_profile  = liq_profile,
            trap_probability   = round(trap_freq, 4),
            compression_score  = round(compression_score, 4),
        )

    # ── Regime scoring functions (pure — no state mutations) ──────────────────

    def _score_trend_expansion(
        self,
        mean_rr: float,
        win_rate: float,
        bos: float,
        disp: float,
        trap_freq: float,
        std_rr: float,
    ) -> float:
        P, w = self._p, self._p["trend_expansion"]
        score  = w["mean_rr"] * max(0.0, mean_rr / P["rr_norm"])          # high mean RR
        score += w["win_rate"] * win_rate                                  # high win rate
        score += w["bos"] * abs(bos)                                       # BOS present
        score += w["disp"] * min(1.0, disp / P["disp_norm_trend"])        # displacement
        score -= w["trap_penalty"] * trap_freq                             # penalty for traps
        return max(0.0, min(1.0, score))

    def _score_range_trap(
        self,
        trap_freq: float,
        sweep: float,
        mean_rr: float,
        std_rr: float,
        liq_profile: str,
    ) -> float:
        w = self._p["range_trap"]
        score  = w["trap_freq"] * trap_freq
        score += w["sweep"] * sweep
        score += w["swept"] * (1.0 if liq_profile == "swept" else 0.0)
        score += w["near_zero_rr"] * (1.0 - min(1.0, abs(mean_rr) / self._p["rr_norm"]))  # near-zero mean rr
        return max(0.0, min(1.0, score))

    def _score_liquidity_compression(
        self,
        compression_score: float,
        vol_profile: str,
        bos: float,
        sweep: float,
    ) -> float:
        w = self._p["liquidity_compression"]
        score  = w["compression"] * compression_score
        score += w["low_vol"] * (1.0 if vol_profile == "low" else 0.0)
        score += w["no_bos"] * (1.0 - abs(bos))     # no BOS = compression
        score += w["no_sweep"] * (1.0 - sweep)       # no sweep
        return max(0.0, min(1.0, score))

    def _score_breakout_continuation(
        self,
        win_rate: float,
        mean_rr: float,
        bos: float,
        disp: float,
        candles_since_sweep: float,
    ) -> float:
        P, w = self._p, self._p["breakout_continuation"]
        score  = w["win_rate"] * win_rate
        score += w["mean_rr"] * max(0.0, mean_rr / P["rr_norm"])
        score += w["bos"] * abs(bos)
        score += w["disp"] * min(1.0, disp)
        # Recency bonus: a fresh retest (<= breakout_recent_bars) boosts breakout continuation
        if 0 < candles_since_sweep <= P["breakout_recent_bars"]:
            score += w["recency_bonus"]
        return max(0.0, min(1.0, score))

    def _score_volatile_reversal(
        self,
        std_rr: float,
        sweep: float,
        double_sweep: float,
        vol_spike: float,
        vol_profile: str,
    ) -> float:
        w = self._p["volatile_reversal"]
        score  = w["std_rr"] * min(1.0, std_rr / self._p["rr_norm"])   # high RR variance
        score += w["sweep"] * sweep
        score += w["double_sweep"] * double_sweep
        score += w["vol_spike"] * vol_spike
        return max(0.0, min(1.0, score))

    def _score_transitional_chaos(
        self,
        entropy: float,
        transition_prob: float,
        cluster_conf: float,
        staleness_days: float,
    ) -> float:
        w = self._p["transitional_chaos"]
        score  = w["entropy"] * entropy
        score += w["transition_prob"] * transition_prob
        score += w["low_conf"] * (1.0 - cluster_conf)                                 # low cluster confidence
        score += w["stale"] * min(1.0, staleness_days / self._p["staleness_norm_days"])  # stale cluster
        return max(0.0, min(1.0, score))
