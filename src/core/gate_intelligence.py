"""
gate_intelligence.py — Pure signal gate for ExecutionPlanner.

Responsibilities:
    1. compute_crt_levels() — module-level pure function that mirrors
       crt_engine_v2.py lines 1162-1201 exactly; CRT is sole SL/TP authority.
    2. GateIntelligence — deterministic multi-factor approval gate.
       Scores intent quality, volatility, liquidity, and structure.
       Returns approve/reject with component breakdown.
       No randomness, no external I/O, no mutable state.
"""

from __future__ import annotations

from typing import Any

from config_layer.strict_config import declared_input, require_all
from utils.logging_config import get_flow_logger

logger = get_flow_logger("GATE_INTELLIGENCE")


# ── CRT-level computation (sole SL/TP authority) ──────────────────────────────

def compute_crt_levels(
    entry: float,
    direction: int,
    low: float,
    high: float,
    atr: float,
    sl_atr_buffer: float = 0.2,
    tp1_mult: float = 1.0,
    tp2_mult: float = 2.0,
    *,
    sl_override: float | None = None,
) -> dict[str, float]:
    """
    Compute SL, TP1, TP2 using the CRT engine formula.

    Mirrors crt_engine_v2.py lines 1162-1201 exactly.
    LONG:  sl = low  - sl_atr_buffer * atr
    SHORT: sl = high + sl_atr_buffer * atr
    tp1   = entry + direction * tp1_mult * risk_dist
    tp2   = entry + direction * tp2_mult * risk_dist

    Parameters
    ----------
    entry         : float — trade entry price
    direction     : int   — 1 for LONG, -1 for SHORT
    low           : float — current candle low
    high          : float — current candle high
    atr           : float — average true range (must be > 0)
    sl_atr_buffer : float — ATR multiplier for SL offset (default 0.2)
    tp1_mult      : float — TP1 R-multiple (default 1.0); use intent-specific values
    tp2_mult      : float — TP2 R-multiple (default 2.0); use intent-specific values
    sl_override   : float | None — a stop placed by another authority (the live hook's
                    `live_sl_anchor=crt_engine_stop`: the shadow CRT engine's
                    `ExecutionEngine.stop_price`). When given, it replaces the low/high anchor
                    and TP1/TP2 are still R-multiples of |entry − sl|. None = legacy.

    Returns
    -------
    dict with keys: sl, tp1, tp2, risk_dist, rr

    Raises
    ------
    ValueError if atr <= 0 or direction not in (1, -1).
    """
    if atr <= 0:
        raise ValueError(f"compute_crt_levels: atr must be > 0, got {atr}")
    if direction not in (1, -1):
        raise ValueError(
            f"compute_crt_levels: direction must be 1 or -1, got {direction}"
        )

    if sl_override is not None:
        sl = float(sl_override)
    elif direction == 1:
        sl = low - sl_atr_buffer * atr
    else:
        sl = high + sl_atr_buffer * atr

    risk_dist = abs(entry - sl)
    tp1 = entry + direction * tp1_mult * risk_dist
    tp2 = entry + direction * tp2_mult * risk_dist

    return {
        "sl":        sl,
        "tp1":       tp1,
        "tp2":       tp2,
        "risk_dist": risk_dist,
        "rr":        tp1_mult,
    }


# ── Gate Intelligence ─────────────────────────────────────────────────────────

class GateIntelligence:
    """
    Deterministic multi-factor signal gate.

    Combines four component scores into a weighted final_score and compares
    against a configurable approval threshold.

    All arithmetic is deterministic: no randomness, no external state,
    no mutable instance variables after __init__.

    Component scores
    ----------------
    intent_score    — price action alignment with declared trade intent
    vol_score       — ATR quality (bar range vs ATR ratio)
    liquidity_score — structural liquidity sweep evidence + volume spike
    structure_score — EMA alignment + displacement strength

    Config keys (ALL required, no defaults in code; 2026-10-21 config-first)
    -------------------------------------------------------------------------
    The ``gate_intelligence`` section of the production config: component weights and approval
    threshold (``GATE_CONFIG_KEYS``), ``gate_vol_atr_basis``, the shape numbers of every component
    score, and ``absent_input_values`` (the value a feature that no producer emits yet takes, F-113 —
    declared in config, never a code literal).
    """

    #: every key the gate reads; a missing one raises ConfigKeyMissingError listing all of them
    GATE_CONFIG_KEYS: tuple[str, ...] = (
        "gate_weight_intent", "gate_weight_vol", "gate_weight_liquidity", "gate_weight_structure",
        "gate_approval_threshold", "gate_vol_atr_basis",
        "intent_breakout_body_weight", "intent_breakout_disp_weight", "intent_breakout_disp_scale",
        "intent_pullback_depth_center", "intent_pullback_depth_slope", "intent_pullback_recency_bars",
        "intent_pullback_depth_weight", "intent_pullback_recency_weight",
        "intent_sweep_weight", "intent_double_sweep_weight",
        "vol_peak_ratio", "vol_decay_span",
        "liquidity_volume_saturation_ratio", "liquidity_sweep_weight", "liquidity_volume_weight",
        "structure_alignment_weight", "structure_disp_weight", "structure_disp_scale",
        "absent_input_values",
    )

    # F-109 (2026-09-25): basis of the ATR that `_vol_score` divides the dollar bar range by.
    #   legacy_relative — canonical FM-041 `atr` as passed (close-relative on the Engine rail ⇒ r≈3,000,
    #                     score 0). Byte-identical to the pre-F-109 behaviour.
    #   absolute        — FM-074 `atr_absolute` = atr * close, the same conversion the planner and
    #                     `live_engine_hook` already apply for `compute_crt_levels` (F-072).
    # The production boundary (`live_engine_hook`) requires the key; this class only validates it.
    VOL_ATR_BASES: tuple[str, ...] = ("legacy_relative", "absolute")

    def __init__(self, config: dict[str, Any]) -> None:
        m = require_all(config, self.GATE_CONFIG_KEYS, section_name="gate_intelligence",
                        consumer="GateIntelligence")
        self._k = m
        self._w_intent    = float(m["gate_weight_intent"])
        self._w_vol       = float(m["gate_weight_vol"])
        self._w_liquidity = float(m["gate_weight_liquidity"])
        self._w_structure = float(m["gate_weight_structure"])
        self._threshold   = float(m["gate_approval_threshold"])
        self._vol_atr_basis = str(m["gate_vol_atr_basis"])
        if self._vol_atr_basis not in self.VOL_ATR_BASES:
            raise ValueError(
                f"gate_vol_atr_basis must be one of {self.VOL_ATR_BASES}, got {self._vol_atr_basis!r}"
            )

    # ── Public entry point ────────────────────────────────────────────────────

    def decide(
        self,
        features: dict[str, Any],
        intent: str,
        direction: int,
    ) -> dict[str, Any]:
        """
        Evaluate the signal and return approve/reject with component breakdown.

        Parameters
        ----------
        features  : canonical feature dict (same dict passed to ExecutionPlannerV1_2)
        intent    : one of BREAKOUT / PULLBACK / LIQ_SWEEP / REVERSAL / UNKNOWN
        direction : 1 (long) or -1 (short)

        Returns
        -------
        {
          "approved":    bool,
          "final_score": float,          # weighted sum in [0.0, 1.0]
          "components": {
              "intent_score":    float,
              "vol_score":       float,
              "liquidity_score": float,
              "structure_score": float,
          },
          "reason": str,
        }
        """
        s_i = self._intent_score(features, intent)
        s_v = self._vol_score(features)
        s_l = self._liquidity_score(features, direction)
        s_s = self._structure_score(features, direction)

        final = min(1.0, max(0.0,
            self._w_intent    * s_i
            + self._w_vol       * s_v
            + self._w_liquidity * s_l
            + self._w_structure * s_s
        ))

        approved = final >= self._threshold

        if approved:
            reason = (
                f"approved: score={final:.4f} >= threshold={self._threshold}"
            )
        else:
            reason = (
                f"rejected: score={final:.4f} < threshold={self._threshold} "
                f"[intent={s_i:.3f} vol={s_v:.3f} "
                f"liq={s_l:.3f} struct={s_s:.3f}]"
            )

        return {
            "approved":    approved,
            "final_score": round(final, 6),
            "components": {
                "intent_score":    round(s_i, 6),
                "vol_score":       round(s_v, 6),
                "liquidity_score": round(s_l, 6),
                "structure_score": round(s_s, 6),
            },
            "reason": reason,
        }

    # ── Component scorers ─────────────────────────────────────────────────────

    def _intent_score(self, features: dict[str, Any], intent: str) -> float:
        """
        How strongly do features confirm the declared intent?

        BREAKOUT  : body_ratio (candle conviction) + disp_strength (momentum)
        PULLBACK  : retest_depth centred on 0.5 (triangular) × recency decay
        LIQ_SWEEP : sweep_detected (0.5) + double_sweep bonus (0.5)
        REVERSAL  : low momentum score (counter-trend, so invert |momentum|)
        UNKNOWN   : always 0.0
        """
        k = self._k
        # Canonical slots: the planner already rejects a feature dict that lacks them
        # (`missing_features`), so these are STRICT reads; a missing slot raises KeyError.
        body   = float(features["body_ratio"])
        disp   = float(features["disp_strength"])
        depth  = float(features["retest_depth"])
        csr    = int(features["candles_since_sweep"])
        mom    = float(features["momentum_score"])
        sweep  = bool(features["sweep_detected"])
        dsweep = bool(features["double_sweep"])

        if intent == "BREAKOUT":
            disp_component = min(1.0, max(0.0, disp / float(k["intent_breakout_disp_scale"])))
            score = (float(k["intent_breakout_body_weight"]) * min(1.0, max(0.0, body))
                     + float(k["intent_breakout_disp_weight"]) * disp_component)
            return min(1.0, max(0.0, score))

        if intent == "PULLBACK":
            # Triangular peak at depth=center, zero at the ends of the slope
            depth_score = min(1.0, max(0.0, 1.0 - abs(depth - float(k["intent_pullback_depth_center"]))
                                       * float(k["intent_pullback_depth_slope"])))
            recency     = min(1.0, max(0.0, 1.0 - csr / float(k["intent_pullback_recency_bars"])))
            return min(1.0, max(0.0, float(k["intent_pullback_depth_weight"]) * depth_score
                                + float(k["intent_pullback_recency_weight"]) * recency))

        if intent == "LIQ_SWEEP":
            return min(1.0, max(0.0, float(k["intent_sweep_weight"]) * float(sweep)
                                + float(k["intent_double_sweep_weight"]) * float(dsweep)))

        if intent == "REVERSAL":
            # Strong reversal = low or opposite momentum
            return min(1.0, max(0.0, 1.0 - min(1.0, abs(mom))))

        return 0.0  # UNKNOWN or unrecognised

    def _vol_score(self, features: dict[str, Any]) -> float:
        """
        Bar range vs ATR quality.

        Tent function peaking at ratio=1.0 (bar range == ATR):
            ratio <= 1.0 : score = ratio          (ramps 0→1)
            ratio >  1.0 : score = 1 - (r-1)/2   (decays 1→0 at ratio=3)
        Zero if atr <= 0 or bar range <= 0.
        """
        atr = float(features["atr"])
        if atr <= 0:
            return 0.0
        atr_denom = atr  # distinct local: `atr` is the registered close-relative FM-041 name
        if self._vol_atr_basis == "absolute":
            close = float(features["close"])
            if close <= 0:
                return 0.0
            atr_denom = atr * close  # FM-074 atr_absolute (F-109)
        bar_range = float(features["high"]) - float(features["low"])
        if bar_range <= 0:
            return 0.0
        r = bar_range / atr_denom
        peak = float(self._k["vol_peak_ratio"])
        score = r / peak if r <= peak else 1.0 - (r - peak) / float(self._k["vol_decay_span"])
        return min(1.0, max(0.0, score))

    def _liquidity_score(self, features: dict[str, Any], direction: int) -> float:
        """
        Structural liquidity sweep evidence + volume spike.

        Sweep extent (50%):
            LONG  : (lowest_low_20 - lowest_low_5) / atr  — positive = sweep below 20-bar low
            SHORT : (highest_high_5 - highest_high_20) / atr — positive = sweep above 20-bar high
        Volume spike (50%):
            vol / vol_ma20 / 2.0 → saturates at 1.0 when volume = 2× average
        """
        k    = self._k
        absent = k["absent_input_values"]
        atr  = float(features["atr"])
        vol  = float(declared_input(features, "volume", absent, section_name="gate_intelligence",
                                    consumer="GateIntelligence"))   # optional input: declared when absent
        # SEM-004 (2026-07-31 semantic layer audit, H7): `volume_ma20` is never emitted by either
        # production feature builder (live_engine_hook.py / backtest_v2.py), so `vm20` is always
        # 0.0 here and `vol_score` below is a structural constant zero -- the "50% volume" half of
        # this method's documented blend never actually contributes. Declaration only; wiring
        # volume_ma20 in would change live decision scores and is a separate, authorized
        # behavior-change program, not a documentation fix. See market_ontology.yaml SEM-004.
        # These five have NO producer yet (F-113): their value when absent is DECLARED in config
        # (gate_intelligence.absent_input_values), not a literal here.
        def _inp(name: str) -> float:
            return float(declared_input(features, name, absent, section_name="gate_intelligence",
                                        consumer="GateIntelligence"))

        vm20 = _inp("volume_ma20")
        ll20 = _inp("lowest_low_20")
        ll5  = _inp("lowest_low_5")
        hh20 = _inp("highest_high_20")
        hh5  = _inp("highest_high_5")

        vol_score = (min(1.0, max(0.0, (vol / vm20) / float(k["liquidity_volume_saturation_ratio"])))
                     if vm20 > 0 else 0.0)

        if atr <= 0:
            return vol_score * float(k["liquidity_volume_weight"])

        extent = ((ll20 - ll5) if direction == 1 else (hh5 - hh20)) / atr
        sweep_score = min(1.0, max(0.0, extent))

        return min(1.0, max(0.0, float(k["liquidity_sweep_weight"]) * sweep_score
                            + float(k["liquidity_volume_weight"]) * vol_score))

    def _structure_score(self, features: dict[str, Any], direction: int) -> float:
        """
        EMA alignment + displacement quality.

        EMA alignment (60%):
            LONG  : ema_fast > ema_slow → 1.0, else 0.0
            SHORT : ema_fast < ema_slow → 1.0, else 0.0
        Displacement quality (40%):
            min(1.0, disp_strength / 3.0)
        """
        k    = self._k
        ef   = float(features["ema_fast"])
        es   = float(features["ema_slow"])
        disp = float(features["disp_strength"])

        aligned = (
            1.0 if (direction == 1 and ef > es) or (direction == -1 and ef < es)
            else 0.0
        )
        disp_quality = min(1.0, max(0.0, disp / float(k["structure_disp_scale"])))

        return min(1.0, max(0.0, float(k["structure_alignment_weight"]) * aligned
                            + float(k["structure_disp_weight"]) * disp_quality))
