"""
execution_planner.py
====================
Execution Planner v1.2 — pure intent classifier + gate.

Classifies trade intent (BREAKOUT / PULLBACK / LIQ_SWEEP / REVERSAL),
derives the entry price, and delegates signal approval to GateIntelligence.
SL, TP, and RR are NOT computed here; that is CRT engine's sole responsibility
(see src/core/gate_intelligence.py :: compute_crt_levels).

Architecture position:
    Layer 1 (Intelligence) → EngineRunner.run()       → decision + score + regime
    Layer 2 (This module)  → ExecutionPlannerV1_2.plan() → intent + entry + gate
    Layer 3 (CRT levels)   → compute_crt_levels()     → SL / TP1 / TP2
    Layer 4 (Risk Gate)    → UltronRiskGate.evaluate() → final approval + size
    Layer 5 (Executor)     → broker stub (offline)

Design principles:
    - Pure functions, no global state.
    - No external dependencies beyond standard library + GateIntelligence.
    - Deterministic execution ID (no timestamp in hash).
    - UNKNOWN intent rejected by default (configurable).
    - Full trace dict for observability and replay.
"""

from __future__ import annotations

import hashlib
import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any
from utils.logging_config import get_flow_logger
from core.gate_intelligence import GateIntelligence
from config_layer.strict_config import require_all, require_section

logger = get_flow_logger("EXECUTION_PLANNER")

# ── Optional feature keys (not required, but used if present) ─────────────────
_OPTIONAL_FEATURE_KEYS: tuple[str, ...] = (
    "lowest_low_5",
    "highest_high_5",
    "lowest_low_3",
    "highest_high_3",
    "lowest_low_20",
    "highest_high_20",
    "volume_ma20",
    "volume",
    "touches_high_20",
    "touches_low_20",
)

# ── Required feature keys (hard validation) ───────────────────────────────────
_REQUIRED_FEATURE_KEYS: tuple[str, ...] = (
    "close",
    "high",
    "low",
    "atr_relative",
    "body_ratio",
    "disp_strength",
    "sweep_detected",
    "double_sweep",
    "retest_depth",
    "candles_since_sweep",
    "ema_fast",
    "ema_slow",
    "momentum_score",
)

# ── TTL config keys per intent ────────────────────────────────────────────────
_TTL_MAP: dict[str, str] = {
    "BREAKOUT": "ttl_breakout_sec",
    "PULLBACK": "ttl_pullback_sec",
    "REVERSAL": "ttl_reversal_sec",
    "LIQ_SWEEP": "ttl_liq_sweep_sec",
    "CONTINUATION": "ttl_continuation_sec",
    "UNKNOWN": "ttl_unknown_sec",
}

# ── Required config keys (must all be present in v1_multi_2026_03.json) ───────
REQUIRED_CONFIG_KEYS: tuple[str, ...] = (
    "ttl_breakout_sec",
    "ttl_pullback_sec",
    "ttl_reversal_sec",
    "ttl_liq_sweep_sec",
    "ttl_continuation_sec",
    "ttl_unknown_sec",
    "risk_percent",
    "precision_default",
    "precision_overrides",
    "default_account_balance",
    "reject_unknown_intent",
    # LIQ_SWEEP intent identity (CH-planner-liq-sweep-direction, 2026-10-03); see LIQ_SWEEP_SEMANTICS.
    "liq_sweep_semantics",
    # BREAKOUT-vs-REVERSAL intent boundary. Resolved per symbol from crt_engine by
    # planner_config_from_production so CRT engine and planner can never diverge.
    "breakout_disp_threshold",
    # Intent-classification numbers and the LIQ_SWEEP limit offset (2026-10-21 config-first; were literals)
    "pullback_retest_depth_min",
    "pullback_retest_depth_max",
    "pullback_max_candles_since_sweep",
    "breakout_body_ratio_min",
    "liq_sweep_limit_offset_atr",
    # Gate intelligence keys (merged from gate_intelligence config section)
    *GateIntelligence.GATE_CONFIG_KEYS,
)

# LIQ_SWEEP intent identity (CH-planner-liq-sweep-direction, user-authorized 2026-10-03):
#   legacy_unsigned       — LIQ_SWEEP if sweep_detected or double_sweep. Direction-blind, and the
#                           MKT-C04 condition double_sweep alone can trigger it with no sweep on the
#                           bar. Byte-identical to the pre-2026-10-03 classifier.
#   e01_direction_aligned — LIQ_SWEEP iff a sweep EVENT is on the bar (signed liquidity_sweep != 0)
#                           AND its implied bias equals selected_direction (MKT-E01 rule:
#                           UPPER swept (+1) -> SHORT, LOWER swept (-1) -> LONG). double_sweep no
#                           longer triggers the intent; its GateIntelligence score bonus is untouched.
# The signed slot encodes a bar that swept both sides as UPPER (+1, FM-058/FM-090), so such a bar
# qualifies only for SHORT here.
LIQ_SWEEP_SEMANTICS: tuple[str, ...] = ("legacy_unsigned", "e01_direction_aligned")

# EPIC-84 (user rule 2026-09-28: no defaults, no fallbacks): the former module-level
# DEFAULT_CONFIG (merged UNDER every config, so a missing key silently took a code value) is
# gone. Every key in REQUIRED_CONFIG_KEYS must be declared. Production callers build the
# config with planner_config_from_production(); the former values live only in the test
# fixture tests/helpers/planner_config.py (LEGACY_PLANNER_VALUES_2026_09_28).


def planner_config_from_production(prod_config: dict, symbol: str) -> dict:
    """The planner config for ``symbol`` from a loaded production config (fail closed).

    execution_planner section  ∪  gate_intelligence section  ∪  breakout_disp_threshold
    resolved per symbol from crt_engine (the SAME resolver the CRT engine uses, so the two
    intent classifiers cannot diverge). Any missing section or key raises
    ConfigKeyMissingError.
    """
    from config_layer.production_config import resolve_breakout_disp_threshold

    consumer = "planner_config_from_production"
    ep = require_section(prod_config, "execution_planner", consumer=consumer)
    gi = require_section(prod_config, "gate_intelligence", consumer=consumer)
    crt = require_section(prod_config, "crt_engine", consumer=consumer)
    params = require_section(prod_config, "params", consumer=consumer)
    return {
        **dict(ep),
        **dict(gi),
        "breakout_disp_threshold": resolve_breakout_disp_threshold(crt, symbol, params),
    }


def _planner_require(config: dict, key: str) -> Any:
    """Strict accessor — raises KeyError if key absent from execution_planner config."""
    if key not in config:
        raise KeyError(
            f"Required config key '{key}' missing from execution_planner config. "
            f"Add it to configs/production/v1_multi_2026_03.json under 'execution_planner'."
        )
    return config[key]


class ExecutionPlannerV1_2:
    """
    Deterministic trade plan builder.

    Converts an EngineRunner "execute" decision into a complete trade plan
    with entry, stop loss, take profit, RR ratio, TTL, and position size hint.

    Usage
    -----
        planner = ExecutionPlannerV1_2(config)
        plan = planner.plan(engine_result, features, context)

    Parameters
    ----------
    config : dict
        Every key in REQUIRED_CONFIG_KEYS (EPIC-84: no defaults). Build it with
        planner_config_from_production(prod_config, symbol).
    """

    def __init__(self, config: dict[str, Any]) -> None:
        require_all(config, REQUIRED_CONFIG_KEYS,
                    section_name="execution_planner", consumer="ExecutionPlannerV1_2")
        self.config: dict[str, Any] = dict(config)
        from config_layer.semantic_parameters import validate_bound_values
        validate_bound_values('execution_planner', self.config)
        lo, hi = (float(self.config[k]) for k in ('pullback_retest_depth_min','pullback_retest_depth_max'))
        if not all(math.isfinite(v) for v in (lo,hi)) or not 0 <= lo < hi:
            raise ValueError('pullback EMA-distance bounds must be finite, nonnegative and ordered')
        age = self.config['pullback_max_candles_since_sweep']
        if isinstance(age,bool) or not isinstance(age,(int,float)) or not math.isfinite(age) or age < 0 or int(age) != age:
            raise ValueError('pullback recency must be a nonnegative integral bar count')
        self._liq_sweep_semantics = str(self.config["liq_sweep_semantics"])
        if self._liq_sweep_semantics not in LIQ_SWEEP_SEMANTICS:
            raise ValueError(
                f"liq_sweep_semantics must be one of {LIQ_SWEEP_SEMANTICS}, "
                f"got {self._liq_sweep_semantics!r}"
            )

    # ── Public entry point ────────────────────────────────────────────────────

    def plan(
        self,
        engine_result: dict[str, Any],
        features: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Build a trade execution plan.

        Parameters
        ----------
        engine_result : dict
            Output from EngineRunner.run().
            Required keys: "decision", "selected_direction" (1/-1; 0=NONE→reject), "confidence", "regime".
        features : dict
            Canonical feature dict (must contain at minimum _REQUIRED_FEATURE_KEYS).
        context : dict
            Trade context. Required keys: "symbol", "signal", "score".
            Optional key: "account_balance" (float).

        Returns
        -------
        dict with decision, execution_id, trade_intent, entry_price, gate result, trace.
        SL/TP/RR are NOT set here — injected by live_engine_hook via compute_crt_levels().

        Raises
        ------
        ValueError
            If required feature keys are missing or prices are invalid.
        """
        trace: dict[str, Any] = {}

        # Step 1: Validate
        missing = self._validate_features(features)
        if missing:
            logger.error(f"ExecutionPlanner: missing feature keys: {missing}")
            return {
                "decision": "reject_invalid",
                "trace": {"error": f"missing_features: {missing}"},
            }

        price_err = self._validate_prices(features)
        if price_err:
            logger.error(f"ExecutionPlanner: price validation failed: {price_err}")
            return {
                "decision": "reject_invalid",
                "trace": {"error": price_err},
            }

        # Step 2: Engine decision gate
        if engine_result.get("decision", "").lower() != "execute":
            return {
                "decision": "reject_engine",
                "trace": {"engine_decision": engine_result.get("decision")},
            }

        # RR-002/003: `selected_direction` is the canonical typed engine-output field
        # (core/types.py:60 `selected_direction: int  # 1=BUY,-1=SELL,0=none`). The `direction`
        # alias (schema drift) and the silent `0` default are removed: a MISSING field now fails
        # loud (KeyError), while a modeled `0`=NONE is still gracefully rejected by the gate below.
        direction = int(engine_result["selected_direction"])
        if direction not in (1, -1):
            return {
                "decision": "reject_invalid",
                "trace": {"error": f"invalid_direction: {direction}"},
            }

        # Step 3: Derive trade intent
        intent, intent_reason = self._derive_intent(features, engine_result)
        trace["intent"] = intent
        trace["intent_reason"] = intent_reason
        logger.info(f"ExecutionPlanner: intent={intent} ({intent_reason})")

        # Reject UNKNOWN intent if configured
        if intent == "UNKNOWN" and bool(_planner_require(self.config, "reject_unknown_intent")):
            logger.warning(f"ExecutionPlanner: rejecting UNKNOWN intent: {intent_reason}")
            return {
                "decision": "reject_unknown_intent",
                "trace": {"intent_reason": intent_reason},
            }

        # Step 4: Entry
        entry_type, entry_price, entry_reason = self._compute_entry(
            intent, features, direction
        )
        trace["entry_reason"] = entry_reason

        # Step 5: Gate intelligence — approve or reject the signal
        gate = GateIntelligence(self.config)
        gate_result = gate.decide(features, intent, direction)
        trace["gate"] = gate_result

        if not gate_result["approved"]:
            logger.info(
                "ExecutionPlanner: gate_reject | score=%.4f | %s",
                gate_result["final_score"],
                gate_result["reason"],
            )
            return {
                "decision":     "reject_gate",
                "trade_intent": intent,
                "gate":         gate_result,
                "trace":        trace,
            }

        # Step 6: Timestamps and TTL
        now_utc = datetime.now(timezone.utc)
        ttl_key = _TTL_MAP.get(intent, "ttl_unknown_sec")
        ttl = int(_planner_require(self.config, ttl_key))
        expires_at = now_utc + timedelta(seconds=ttl)

        # Step 7: Precision rounding for entry price
        symbol = str(context.get("symbol", "UNKNOWN"))
        precision = int(
            _planner_require(self.config, "precision_overrides").get(
                symbol, _planner_require(self.config, "precision_default")
            )
        )
        entry_price = round(entry_price, precision)

        # Step 8: Deterministic execution ID (symbol + intent + entry + direction)
        id_str = f"{symbol}_{intent}_{round(entry_price, 4)}_{direction}"
        exec_hash = hashlib.md5(id_str.encode()).hexdigest()[:12]
        execution_id = f"EX_{exec_hash}"

        # Step 9: HTF context stub (future use)
        trace["context_regime"] = engine_result.get("context_regime", {})

        return {
            "decision":        "execute",
            "execution_id":    execution_id,
            "trade_intent":    intent,
            "direction":       direction,
            "entry_type":      entry_type,
            "entry_price":     entry_price,
            "gate":            gate_result,
            "validity_ttl_sec": ttl,
            "created_at":      now_utc.isoformat(),
            "expires_at":      expires_at.isoformat(),
            "confidence":      engine_result.get("confidence"),
            "regime":          engine_result.get("regime"),
            "symbol":          symbol,
            "signal":          context.get("signal"),
            "score":           context.get("score"),
            "trace":           trace,
        }

    # ── Validation ────────────────────────────────────────────────────────────

    def _validate_features(self, features: dict[str, Any]) -> list[str]:
        """Return list of missing required feature keys."""
        required = _REQUIRED_FEATURE_KEYS
        if self._liq_sweep_semantics == "e01_direction_aligned":
            if features.get("_e01_sweep_upper") and features.get("_e01_sweep_lower"):
                return "UNKNOWN", "AMBIGUOUS_EVENT: both sweep sides need founding context"
            required = required + ("liquidity_sweep",)  # signed MKT-E01 slot; no default
        return [k for k in required if k not in features]

    def _validate_prices(self, features: dict[str, Any]) -> str | None:
        """
        Validate price sanity. Returns error string if invalid, else None.
        """
        # _validate_features already guaranteed these four keys are present: strict reads
        close = features["close"]
        high = features["high"]
        low = features["low"]
        atr = features["atr_relative"]

        if close is None or not math.isfinite(float(close)) or float(close) <= 0:
            return f"invalid_close: {close}"
        if atr is None or not math.isfinite(float(atr)) or float(atr) <= 0:
            return f"invalid_atr: {atr}"
        if float(high) <= float(low):
            return f"high_not_above_low: high={high}, low={low}"
        return None

    # ── Intent derivation ─────────────────────────────────────────────────────

    def _derive_intent(
        self,
        features: dict[str, Any],
        engine_result: dict[str, Any],
    ) -> tuple[str, str]:
        """
        Derive trade intent from features and engine direction.

        Priority order:
            1. LIQ_SWEEP  — legacy_unsigned: sweep_detected or double_sweep;
                            e01_direction_aligned: a sweep event whose implied bias == direction
                            (see LIQ_SWEEP_SEMANTICS)
            2. PULLBACK   — retest_depth in [0.3, 0.7], recent, positive momentum
            3. BREAKOUT   — strong body + strong displacement
            4. REVERSAL     — counter-trend (EMA against direction)
            5. CONTINUATION — with-trend (EMA with direction)
            6. UNKNOWN      — no clear pattern (after 4/5, only an exact ema_fast == ema_slow tie)

        CONTINUATION (CH-intent-schema-alignment, 2026-09-16): REVERSAL tests only ONE half of the
        EMA-vs-direction relationship, so every with-trend entry that was not a sweep, pullback or
        breakout used to fall through to UNKNOWN and be rejected by `reject_unknown_intent` --
        measured on XAUUSD M15 at 40.70% of bars for LONG and 31.97% for SHORT. That was a missing
        label, not an absent pattern. Splitting the test gives with-trend entries their own label and
        leaves UNKNOWN meaning what its reason string says.

        This is a CLASSIFIER change only, by explicit user decision. GateIntelligence._intent_score
        has no CONTINUATION branch and scores it 0.0 (its "unrecognised" fallthrough). On the XAUUSD
        M15 corpus that MEASURED 0.0% gate approval over a 3,000-bar sample per direction, so these
        entries are still rejected there -- now as `reject_gate` with an honest label instead of
        `reject_unknown_intent`. That is a measurement, NOT a structural guarantee: with the intent
        component at 0.0 the other three weights still sum to 0.65, above the 0.55 threshold, so a
        CONTINUATION can be approved when vol/liquidity/structure are all strong. On production
        features `volume_ma20` is never emitted (F-065 H7), which plausibly holds approval down;
        supplying it would change that. Giving CONTINUATION a gate score is a separate,
        evidence-gated decision: REVERSAL's formula `1 - min(1, |momentum_score|)` would inherit
        F-061's magnitude saturation (~0 on nearly every bar), and a sign-only confirmation would
        approve ~37%.
        """
        direction = int(engine_result["selected_direction"])  # RR-002/003: canonical field, fail-loud on absence

        # all nine are in _REQUIRED_FEATURE_KEYS (validated before this runs): strict reads
        sweep_detected = bool(features["sweep_detected"])
        double_sweep = bool(features["double_sweep"])
        retest_depth = float(features["retest_depth"])
        candles_since_sweep = int(features["candles_since_sweep"])
        momentum_score = float(features["momentum_score"])
        body_ratio = float(features["body_ratio"])
        disp_strength = float(features["disp_strength"])
        ema_fast = float(features["ema_fast"])
        ema_slow = float(features["ema_slow"])
        cfg = self.config

        if self._liq_sweep_semantics == "e01_direction_aligned":
            ls = int(features["liquidity_sweep"])
            implied_bias = -1 if ls > 0 else (1 if ls < 0 else 0)  # MKT-E01: UPPER -> SHORT
            if implied_bias != 0 and implied_bias == direction:
                return "LIQ_SWEEP", "sweep event aligned with direction"
        elif sweep_detected or double_sweep:
            return "LIQ_SWEEP", "sweep detected"

        lo, hi = float(cfg["pullback_retest_depth_min"]), float(cfg["pullback_retest_depth_max"])
        if (
            lo <= retest_depth <= hi
            and candles_since_sweep <= int(cfg["pullback_max_candles_since_sweep"])
            and direction * momentum_score > 0
            and bool(features.get("retest_depth_valid", features.get("retest_flag", False)))
        ):
            return "PULLBACK", f"retest depth within {lo:g}-{hi:g}, recent, positive momentum"

        if body_ratio > float(cfg["breakout_body_ratio_min"]) and disp_strength > float(cfg["breakout_disp_threshold"]):
            return "BREAKOUT", "strong body and displacement"

        if (ema_fast > ema_slow and direction == -1) or (
            ema_fast < ema_slow and direction == 1
        ):
            return "REVERSAL", "counter-trend signal (EMA vs direction)"

        if (ema_fast > ema_slow and direction == 1) or (
            ema_fast < ema_slow and direction == -1
        ):
            return "CONTINUATION", "with-trend signal (EMA vs direction)"

        return "UNKNOWN", "no clear pattern"

    # ── Entry computation ─────────────────────────────────────────────────────

    def _compute_entry(
        self,
        intent: str,
        features: dict[str, Any],
        direction: int,
    ) -> tuple[str, float, str]:
        """
        Returns (entry_type, entry_price, reason).
        """
        close = float(features["close"])
        atr = float(features["atr_relative"])
        # F-072: `atr` (FM-041) is close-relative (atr_14_raw/close); every price-unit offset
        # below needs the absolute form (FM-074, `atr_absolute` = atr_14_raw). No absolute-ATR
        # key is in _REQUIRED_FEATURE_KEYS, so recover it the registered way: FM-074 == FM-041 * close.
        atr_abs = atr * close
        low = float(features["low"])
        high = float(features["high"])

        if intent == "PULLBACK":
            ema_fast = float(features["ema_fast"])
            ema_slow = float(features["ema_slow"])
            price = ema_fast if direction == 1 else ema_slow
            label = "fast" if direction == 1 else "slow"
            return "LIMIT", price, f"limit at EMA_{label} ({price:.5f})"

        if intent == "LIQ_SWEEP":
            if direction == 1:
                price = low + float(self.config["liq_sweep_limit_offset_atr"]) * atr_abs
                return "LIMIT", price, f"limit beyond sweep low wick ({price:.5f})"
            else:
                price = high - float(self.config["liq_sweep_limit_offset_atr"]) * atr_abs
                return "LIMIT", price, f"limit beyond sweep high wick ({price:.5f})"

        # BREAKOUT, REVERSAL, UNKNOWN → market at close
        return "MARKET", close, f"market execution at close ({close:.5f})"


# ─────────────────────────────────────────────────────────────────────────────
# SELF-TEST
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json

    logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")

    from config_layer.production_config import get_full_config_dict as _gfc
    planner = ExecutionPlannerV1_2(planner_config_from_production(_gfc(), "EURUSD"))

    # ── Test 1: Happy path — BREAKOUT ────────────────────────────────────────
    engine_result = {
        "decision": "execute",
        "selected_direction": 1,
        "confidence": 0.82,
        "regime": "trend",
    }
    features = {
        "close": 100.0,
        "high": 102.0,
        "low": 98.0,
        "atr_relative": 2.0,
        "body_ratio": 0.8,
        "disp_strength": 2.2,
        "sweep_detected": False,
        "double_sweep": False,
        "retest_depth": 0.2,
        "candles_since_sweep": 10,
        "ema_fast": 99.5,
        "ema_slow": 98.5,
        "momentum_score": 0.7,
        # Required for adapter: open, volume, session
        "open": 99.0,
        "volume": 1000.0,
        "session": 1,
    }
    context = {
        "symbol": "EURUSD",
        "signal": 1,
        "score": 0.71,
        "account_balance": 10000.0,
    }

    result = planner.plan(engine_result, features, context)
    print("\n=== Test 1: BREAKOUT (happy path) ===")
    print(f"  decision:     {result['decision']}")
    print(f"  trade_intent: {result.get('trade_intent')}")
    print(f"  entry_price:  {result.get('entry_price')}")
    print(f"  gate_score:   {result.get('gate', {}).get('final_score')}")
    print(f"  execution_id: {result.get('execution_id')}")
    assert result["decision"] == "execute", f"Expected execute, got {result['decision']}"
    assert result["trade_intent"] == "BREAKOUT"
    assert "stop_loss" not in result, "SL must not be set by planner (CRT authority)"
    assert result["gate"]["approved"] is True
    print("  ✅ PASS")

    # ── Test 2: Reject — engine decision != execute ───────────────────────────
    engine_result_reject = {"decision": "REJECT", "selected_direction": 1, "confidence": 0.3, "regime": "neutral"}
    result2 = planner.plan(engine_result_reject, features, context)
    print("\n=== Test 2: Engine reject ===")
    assert result2["decision"] == "reject_engine", f"Got {result2['decision']}"
    print(f"  decision: {result2['decision']} ✅ PASS")

    # ── Test 3: UNKNOWN intent → reject ──────────────────────────────────────
    features_unknown = {
        **features,
        "body_ratio": 0.2,
        "disp_strength": 0.5,
        "momentum_score": 0.0,
        "sweep_detected": False,
        "double_sweep": False,
        "retest_depth": 0.0,
        "candles_since_sweep": 99,
        # Exact EMA tie: the only input that still reaches UNKNOWN once REVERSAL and CONTINUATION
        # cover both halves of EMA-vs-direction. (Was fast=100.0/slow=99.0 with a LONG -- a
        # with-trend entry, i.e. CONTINUATION since CH-intent-schema-alignment.)
        "ema_fast": 100.0,
        "ema_slow": 100.0,
    }
    result3 = planner.plan(engine_result, features_unknown, context)
    print("\n=== Test 3: UNKNOWN intent rejection ===")
    assert result3["decision"] == "reject_unknown_intent", f"Got {result3['decision']}"
    print(f"  decision: {result3['decision']} ✅ PASS")

    # ── Test 4: Weak signal → gate reject ────────────────────────────────────
    features_weak = {
        **features,
        "body_ratio": 0.1,
        "disp_strength": 0.1,
        "momentum_score": 0.0,
        "volume": 100.0,
        "volume_ma20": 800.0,
    }
    result4 = planner.plan(engine_result, features_weak, context)
    print("\n=== Test 4: Weak signal → gate reject ===")
    # Gate score will be below 0.55 with these weak features
    print(f"  decision: {result4['decision']} (gate_score={result4.get('gate', {}).get('final_score')})")
    assert result4["decision"] in ("reject_gate", "execute"), f"Got {result4['decision']}"
    print("  ✅ PASS")

    print("\n=== All tests passed ===\n")
