"""
tradenet_meta_engine.py
=======================
TradeNet meta-cognition layer.

Takes composite engine outputs (Gaussian, RR, Zone, Replay, Regime, Liquidity)
and produces a capital-quality assessment.

The existing 35-dim TradeNet model is loaded and used as the base scorer (p_win).
Its sigmoid output is combined with replay, regime, and liquidity meta-context to
produce the capital_quality_score.

Future version: retrain TradeNet with extended meta-feature inputs.

Fail-safe contract:
  - Any exception returns neutral fallback (allocation_confidence=0.0, QUARTER authority)
  - 100ms timeout enforced on total compute(); returns fallback if exceeded
  - PyTorch unavailable → base p_win = 0.5 (still computes meta-context composite)
  - No active model in registry → base p_win = 0.5

Lookahead: none. All inputs are outputs of prior synchronous engine steps.
"""
from __future__ import annotations

import logging
import math
import time
from typing import Optional

from config_layer.strict_config import tunables
from utils.logging_config import get_flow_logger

logger = get_flow_logger("TRADENET_META")

# Lazy import — do not fail at module load if PyTorch is absent
_TORCH_AVAILABLE = False
try:
    import torch as _torch
    _TORCH_AVAILABLE = True
except ImportError:
    pass

# Config-first (2026-10-21): the blend weights, tier cut-offs, neutral priors and the inference timeout live in
# the top-level `tradenet_meta_blend` production-config section. A missing key raises.
TNM_CONFIG_KEYS = (
    "timeout_ms", "neutral_score", "default_trap_probability", "default_state_persistence",
    "default_liquidity_pressure", "cq_weights", "alloc_weights", "tier_premium", "tier_standard", "tier_marginal",
)


class TradeNetMetaEngine:
    """
    Meta-cognition layer wrapping the existing TradeNet model.

    The TradeNet model (35→32→16→1+Sigmoid binary classifier) is used as a
    base p_win signal. That signal is blended with replay, regime, zone, and
    liquidity meta-context to produce a capital_quality_score.

    Parameters
    ----------
    config : dict
        Engine-runner config (may contain a "tradenet_meta" sub-section).
    preload : bool
        If True, attempt model load at construction. Default False (lazy).
    """

    def __init__(self, config: dict, preload: bool = False):
        self.config = config
        self._p = tunables("tradenet_meta_blend", TNM_CONFIG_KEYS, consumer="tradenet_meta_engine")
        self._model = None
        self._scaler: Optional[dict] = None
        self._n_features: Optional[int] = None
        self._version: Optional[str] = None
        self._load_failed: bool = False

        if preload:
            self._load()

    # ── Public API ────────────────────────────────────────────────────────────

    def compute(
        self,
        features: dict,
        gaussian_result: dict,
        candle_polarity_result: dict,
        zone_result: dict,
        replay_result: Optional[dict] = None,
        market_state_result: Optional[object] = None,  # MarketStateOutput
    ) -> dict:
        """
        Compute capital quality score.

        Parameters
        ----------
        features            : canonical feature dict
        gaussian_result     : output from GaussianEngine.compute()
        candle_polarity_result           : output from CandleCommitment.compute()
        zone_result         : output from ZoneGateEngine.compute()
        replay_result       : output from ReplayMemoryEngine.query() (optional)
        market_state_result : MarketStateOutput dataclass (optional)

        Returns
        -------
        dict with keys:
            capital_quality_score  : float [0, 1]
            expected_trade_quality : "PREMIUM" | "STANDARD" | "MARGINAL" | "POOR"
            allocation_confidence  : float [0, 1]
            risk_authority         : "FULL" | "HALF" | "QUARTER" | "NONE"
            meta                   : dict (breakdown for telemetry)
        """
        t0 = time.monotonic()
        P = self._p
        neutral = P["neutral_score"]
        timeout_ms = P["timeout_ms"]
        _fallback = self._fallback_output()

        try:
            # Lazy model load
            if not self._load_failed and self._model is None:
                self._load()

            # Base score from canonical features via existing TradeNet
            base_p_win = self._inference_base(features)

            # Timeout check after model inference
            elapsed_ms = (time.monotonic() - t0) * 1000.0
            if elapsed_ms > timeout_ms:
                logger.warning(
                    "TradeNetMeta: timeout (%.1fms > %dms) — returning fallback.",
                    elapsed_ms, timeout_ms,
                )
                return _fallback

            # ── Meta-context extraction ───────────────────────────────────────
            # EPIC-84 KEPT (this whole block): this class's own module
            # docstring documents "Fail-safe contract: any exception returns
            # neutral fallback" — a sibling engine's result missing a "score"
            # key degrading to the neutral prior 0.5 (or 0.3/0.0 for the
            # market-state/liquidity fields) is that same documented
            # graceful-degradation contract, not a config-authoring gap.
            g_score    = float(gaussian_result.get("score",  neutral))
            candle_polarity_score   = float(candle_polarity_result.get("score",        neutral))
            zone_score = float(zone_result.get("score",      neutral))

            replay_r    = replay_result or {}
            hist_wr     = float(replay_r.get("historical_winrate",   neutral))
            hist_rr     = float(replay_r.get("historical_rr",        0.0))
            cluster_stb = float(replay_r.get("cluster_stability",    neutral))
            replay_dens = float(replay_r.get("replay_density",       0.0))

            ms = market_state_result
            _trap_d     = P["default_trap_probability"]
            _pers_d     = P["default_state_persistence"]
            trap_prob   = float(getattr(ms, "trap_probability",  _trap_d) if ms else _trap_d)
            state_pers  = float(getattr(ms, "state_persistence", _pers_d) if ms else _pers_d)

            liq_pressure = float(features.get("liquidity_proximity_score", P["default_liquidity_pressure"]))

            # ── Capital Quality composite ─────────────────────────────────────
            # Weights (config: tradenet_meta_blend.cq_weights) sum to ~1.0 net of penalty terms:
            # base TradeNet p_win · Gaussian anchor · RR · Zone · historical win rate ·
            # cluster stability bonus · state persistence bonus · trap penalty ·
            # liq-compression penalty × (1 − stability)
            w = P["cq_weights"]
            cq = (
                w["base_p_win"] * base_p_win
                + w["gaussian"] * g_score
                + w["rr"] * candle_polarity_score
                + w["zone"] * zone_score
                + w["hist_winrate"] * hist_wr
                + w["cluster_stability"] * cluster_stb
                + w["state_persistence"] * state_pers
                - w["trap_penalty"] * trap_prob
                - w["liq_penalty"] * liq_pressure * (1.0 - cluster_stb)
            )
            cq = max(0.0, min(1.0, cq))

            # Allocation confidence: how reliable is this quality score?
            aw = P["alloc_weights"]
            alloc_conf = (
                cluster_stb * aw["cluster_stability"]
                + replay_dens * aw["replay_density"]
                + state_pers  * aw["state_persistence"]
            )
            alloc_conf = max(0.0, min(1.0, alloc_conf))

            # ── Quality tier ──────────────────────────────────────────────────
            if cq >= P["tier_premium"]:
                quality   = "PREMIUM"
                risk_auth = "FULL"
            elif cq >= P["tier_standard"]:
                quality   = "STANDARD"
                risk_auth = "HALF"
            elif cq >= P["tier_marginal"]:
                quality   = "MARGINAL"
                risk_auth = "QUARTER"
            else:
                quality   = "POOR"
                risk_auth = "NONE"

            latency_ms = (time.monotonic() - t0) * 1000.0

            return {
                "capital_quality_score":  round(cq, 4),
                "expected_trade_quality": quality,
                "allocation_confidence":  round(alloc_conf, 4),
                "risk_authority":         risk_auth,
                "meta": {
                    "base_p_win":        round(base_p_win, 4),
                    "g_score":           round(g_score, 4),
                    "rr_score":          round(candle_polarity_score, 4),
                    "zone_score":        round(zone_score, 4),
                    "hist_winrate":      round(hist_wr, 4),
                    "cluster_stability": round(cluster_stb, 4),
                    "trap_probability":  round(trap_prob, 4),
                    "state_persistence": round(state_pers, 4),
                    "latency_ms":        round(latency_ms, 2),
                    "model_version":     self._version,
                },
            }

        except Exception as exc:
            logger.warning(
                "TradeNetMeta.compute() failed (fail-open): %s", exc
            )
            return _fallback

    # ── Private ───────────────────────────────────────────────────────────────

    def _load(self) -> None:
        """
        Lazy-load TradeNet model + scaler from active registry entry.
        Sets _load_failed=True on any exception (fail-open).
        """
        if not _TORCH_AVAILABLE:
            logger.warning(
                "TradeNetMeta: PyTorch unavailable — base p_win will be 0.5."
            )
            self._load_failed = True
            return
        try:
            from core.model_registry import get_active_tradenet          # noqa: PLC0415
            from training.trainer import load_model, load_tradenet_scaler  # noqa: PLC0415

            version = get_active_tradenet()
            if version is None:
                logger.warning("TradeNetMeta: no active TradeNet in registry.")
                self._load_failed = True
                return

            model, n_features = load_model(version)
            scaler_data = load_tradenet_scaler(version)

            self._model     = model
            self._scaler    = scaler_data
            self._n_features = n_features
            self._version   = version
            self._load_failed = False

            logger.info(
                "TradeNetMeta: loaded version=%s n_features=%d",
                version, n_features,
            )

        except Exception as exc:
            logger.warning(
                "TradeNetMeta: load failed (fail-open) — %s. "
                "base p_win will be 0.5.", exc,
            )
            self._model = None
            self._scaler = None
            self._load_failed = True

    def _inference_base(self, features: dict) -> float:
        """
        Run TradeNet forward pass. Returns p_win ∈ [0, 1]. Falls back to the neutral score.

        Schema migration safety: input vector is truncated to model's n_features
        when the pipeline runs schema v3.0 (38-dim) but the model was trained on
        schema v2.0 (35-dim).
        """
        neutral = self._p["neutral_score"]
        if self._model is None or self._scaler is None:
            return neutral
        try:
            from features.dataset_builder import extract_feature_vector  # noqa: PLC0415

            vec = extract_feature_vector(features)

            # Truncate to model's expected dimension (schema migration safety)
            n = self._n_features or len(vec)
            if len(vec) > n:
                vec = vec[:n]
            if len(vec) != n:
                logger.debug(
                    "TradeNetMeta._inference_base: vector length %d != model n_features %d, "
                    "returning neutral.", len(vec), n,
                )
                return neutral

            # Standardise
            # EPIC-84 KEPT: identity-transform defaults (no centering/scaling)
            # for a scaler dict missing mu/sigma — same fail-safe contract as
            # the rest of this class (module docstring), mathematically inert.
            mu    = self._scaler.get("mu",    [0.0] * n)
            sigma = self._scaler.get("sigma", [1.0] * n)
            scaled = [
                (vec[i] - float(mu[i])) / max(float(sigma[i]), 1e-9)
                for i in range(n)
            ]

            import torch  # noqa: PLC0415
            with torch.no_grad():
                x = torch.tensor(scaled, dtype=torch.float32).unsqueeze(0)
                p_win = float(self._model(x).squeeze().item())

            return max(0.0, min(1.0, p_win))

        except Exception as exc:
            logger.debug("TradeNetMeta._inference_base failed: %s", exc)
            return neutral

    def _fallback_output(self) -> dict:
        return {
            "capital_quality_score":  self._p["neutral_score"],
            "expected_trade_quality": "MARGINAL",
            "allocation_confidence":  0.0,
            "risk_authority":         "QUARTER",
            "meta": {"reason": "tradenet_meta_fallback"},
        }
