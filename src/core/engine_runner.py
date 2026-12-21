"""
EngineRunner — orchestrates the full pipeline.

PIPELINE ORDER (strict):
  1. Adapter gating (TrapValidatorEngine) — MUST pass; score <= 0.0 → hard reject
  2. All four engines run unconditionally (CRT, Gaussian, BitNet, CandleCommitment)
  3. Engine completeness check — if ANY expected engine is absent → hard reject
  4. Fusion — combines all engine outputs into final_score
  5. Decision — threshold applied to final_score
  6. Collector — structured logging of every decision path

ENGINE COMPLETENESS POLICY:
  Fusion silently re-normalizes if engines are missing. To prevent a partial
  engine set from producing an ACCEPT, engine_runner enforces that ALL four
  engines must be present in engine_results before fusion is called.
"""

import logging
import math
import os
import json as _json
from pathlib import Path as _Path
from typing import Optional
from engines.trap_validator_engine import TrapValidatorEngine
from engines.crt_engine import compute as crt_compute
from engines.ema_momentum_kernel import EmaMomentumKernel
from engines.feature_cluster_similarity import _compute_soft_zone_score
from engines.zone_cluster_score import score_zone_cluster
from engines.candle_commitment import CandleCommitment
from features.feature_schema import CANONICAL_FEATURES
from core.fusion_engine import FusionEngine, GaussianAdapter
from core.decision_engine import DecisionEngine
from core.signal_audit import SignalAuditRecorder
from core.acceptance_controller import AcceptanceController
from core.convergence_controller import ConvergenceController
from core.collector import Collector
from engines.live_engine import get_zone_gate
from utils.logging_config import get_flow_logger
from config_layer.strict_config import (
    ConfigKeyMissingError,  # noqa: F401  (re-exported for callers/tests)
    missing_keys,
    missing_reason,
    require,
    require_all,
)
# RegimeGovernor = Step-6 signal-quality filter (canonical name).
# UltronGovernor = backward-compat alias for the same class.
# NOT the capital-protection layer — that is UltronRiskGate (ultron_risk_gate.py).
from core.regime_governor import UltronGovernor, RegimeGovernor  # noqa: F401  both exported for callers

try:
    from config_layer.rr.rr_fusion import RRFusionLayer
    _RR_FUSION_IMPORT_ERROR = None
except Exception as _rr_fusion_import_exc:  # pragma: no cover - defensive import guard
    RRFusionLayer = None
    _RR_FUSION_IMPORT_ERROR = _rr_fusion_import_exc

from config_layer.conventions import neutral_score  # noqa: E402

logger = get_flow_logger("ENGINE_RUNNER")

EXPECTED_ENGINES = {"crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment"}

# M2 — curated enveloped telemetry streams (additive; observation-only; mirrors M1 idiom).
_FEATURE_SNAPSHOT_LOG      = _Path("logs/feature_snapshots.jsonl")
_REGIME_CLASSIFICATION_LOG = _Path("logs/regime_classifications.jsonl")


def _emit_enveloped_jsonl(event_type_name: str, instrument: str, payload: dict, path: "_Path") -> None:
    """M2 curated telemetry: append one canonical envelope to `path`. Observation only —
    never gates a decision. Fail-open: any error (incl. absent event fabric) is swallowed
    so the decision path is never disrupted."""
    try:
        from events.event_fabric import make_event_envelope, EventType  # noqa: PLC0415
        env = make_event_envelope(
            event_type = EventType[event_type_name].value,
            instrument = instrument,
            source     = "EngineRunner",
            payload    = payload,
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(_json.dumps(env) + "\n")
    except Exception:  # noqa: BLE001
        pass

# Default dual-engine thresholds (mirrors production config values)
DUAL_ENGINE_DEFAULTS: dict = {
    "trend_strength_threshold": 0.15,
    "momentum_threshold":       0.30,
    "range_volatility_threshold": 0.80,
    "breakout_min_score":       0.30,
    "trap_min_score":           0.32,
    "neutral_min_score":        0.32,
    "fusion_min_score":         0.25,
}

# Default engine runner config (used in tests; mirrors production values)
ENGINE_RUNNER_DEFAULTS: dict = {
    "model_path":               "model_export_format.json",
    "min_atr":                  0.0003,
    "allowed_sessions":         ["london", "new_york", "overlap"],
    "feature_cluster_similarity_cluster_threshold":    0.25,
    "feature_cluster_similarity_registry_path":       "models/zone_registry.json",
    "feature_cluster_similarity_execution_mode": "normal",
    "feature_cluster_similarity_mode":                "hard",
    "feature_cluster_similarity_min_samples":         50,
    "feature_cluster_similarity":                {"top_k": 3, "cluster_min_n": 2, "cluster_spread_max": 0.15},
    "debug_mode":               False,
    "convergence_window":       500,
    "fusion_compare_evaluate":  True,
    "fusion_use_evaluate":      False,
    "dual_engine":              DUAL_ENGINE_DEFAULTS,
    "rr_fusion":                {"enabled": False, "model_path": "", "threshold": 0.5, "full_feature_vector": False},
    # TEST FIXTURE ONLY — not a runtime authority. The runtime reads every fusion weight
    # strictly via _cfg_require from the production config (see __init__, ~:384-387), which
    # fails fast if a key is absent. These values only seed direct-construction tests and may
    # differ from the active config (which is the sole source of truth). Locked by
    # tests/test_fusion_weights_config_only.py.
    "fusion_engine": {
        "weight_crt": 0.4, "weight_ema_momentum_kernel": 0.3,
        "weight_feature_cluster_similarity": 0.2, "weight_candle_commitment": 0.1,
    },
}


#: engine_runner.crt_sweep_evidence values (see EngineRunner.__init__).
CRT_SWEEP_EVIDENCE_EXECUTION_BAR = "execution_bar"
CRT_SWEEP_EVIDENCE_CRT_SETUP = "crt_setup"
CRT_SWEEP_EVIDENCE_MODES = frozenset({CRT_SWEEP_EVIDENCE_EXECUTION_BAR, CRT_SWEEP_EVIDENCE_CRT_SETUP})


def crt_score_features(features: dict, context: Optional[dict], mode: str) -> tuple[dict, str]:
    """Features for the fusion "crt" engine and the sweep source used.

    Under ``crt_setup`` the confirmed CRT sweep in ``context["crt_setup"]`` replaces the execution
    bar's sweep_detected / double_sweep / candles_since_sweep; every other feature is unchanged."""
    if mode != CRT_SWEEP_EVIDENCE_CRT_SETUP:
        return features, CRT_SWEEP_EVIDENCE_EXECUTION_BAR
    setup = (context or {}).get("crt_setup")
    if not isinstance(setup, dict) or not setup.get("sweep_detected"):
        return features, "execution_bar_no_crt_setup"
    out = dict(features)
    out["sweep_detected"] = 1
    out["double_sweep"] = 1 if setup.get("double_sweep") else 0
    out["candles_since_sweep"] = int(setup["candles_since_sweep"])
    return out, CRT_SWEEP_EVIDENCE_CRT_SETUP


#: Every ``engine_runner`` config key EngineRunner itself reads (EPIC-84 STORY-84.2). Checked
#: once, all together, at construction by ``require_all`` — one error lists every absent key.
#: (Engine-owned keys such as min_atr / allowed_sessions are validated by their engines.)
_ENGINE_RUNNER_REQUIRED_KEYS: tuple[str, ...] = (
    "rr_fusion",
    "convergence_window",
    "fusion_engine",
    "dual_engine",
    "fusion_use_evaluate",
    "fusion_compare_evaluate",
    "feature_cluster_similarity_registry_path",
    "feature_cluster_similarity_min_samples",
    "feature_cluster_similarity",
    "feature_cluster_similarity_cluster_threshold",
    "feature_cluster_similarity_execution_mode",
    "feature_cluster_similarity_mode",
    "debug_mode",
    "ultron_gate_enabled",
    "signal_belief",
    "cognitive_layer",
)


def _cfg_require(cfg: dict, key: str, section: str = "") -> object:
    """Strict config accessor — raises KeyError if key is absent.

    All config values must be present in v1_multi_2026_03.json.
    No silent fallbacks are permitted.
    """
    if not isinstance(cfg, dict) or key not in cfg:
        loc = f"section '{section}'" if section else "config"
        raise KeyError(
            f"Required config key '{key}' missing from {loc}. "
            f"Add it to configs/production/v1_multi_2026_03.json."
        )
    return cfg[key]


def _safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _signed_direction(value: float) -> int:
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


_REGIME_TREND_CONFIRMATIONS = ("none", "ma_slope_z")


def _trend_confirmed(features: dict, cfg: dict) -> bool:
    """Optional second trend gate (2026-10-07, Set-2 consumer-scale program, Decision 4).

    `dual_engine.regime_trend_confirmation`:
      none (default; an ABSENT key means "none", the declared legacy arm — same convention as
            `gate_intelligence.gate_vol_atr_basis`) — no extra condition, byte-identical.
      ma_slope_z — also require |FM-064 ma_slope_z| > `regime_trend_strength_z_threshold`
            AND sign(ma_slope_z) == sign(ema_spread). A missing/NaN z fails the gate.
    Tunability only — grants no authority (§6.5); measured as a shadow arm before any arming.
    """
    mode = cfg.get("regime_trend_confirmation", "none")
    if mode not in _REGIME_TREND_CONFIRMATIONS:
        raise ValueError(
            f"dual_engine.regime_trend_confirmation must be one of {_REGIME_TREND_CONFIRMATIONS}, got {mode!r}"
        )
    if mode == "none":
        return True
    thr = _safe_float(_cfg_require(cfg, "regime_trend_strength_z_threshold", "dual_engine"), 0.0)
    z = _safe_float(features.get("ma_slope_z"), 0.0)
    spread = _safe_float(features.get("ema_spread"), 0.0)
    return abs(z) > thr and _signed_direction(z) == _signed_direction(spread)


def detect_regime(features: dict, cfg: dict) -> str:
    # NOTE (2026-07-31): local named `ema_spread_abs`, NOT `ma_slope_z` — this is abs(ema_spread),
    # an unrelated regime-detection quantity distinct from the ontology's registered FM-064
    # `ma_slope_z` (a rolling z-score of the ma_20 slope). The two shared a bare name before
    # FM-064 was registered; renaming this local resolves that collision (zero behavior change —
    # only the local variable's name differs, not its value or the threshold comparison below).
    ema_spread_abs = abs(_safe_float(features.get("ema_spread"), 0.0))
    momentum = abs(_safe_float(features.get("momentum_score"), 0.0))
    volatility = _safe_float(features.get("volatility_ratio"), 1.0)

    if (
        ema_spread_abs >= _safe_float(_cfg_require(cfg, "trend_strength_threshold", "dual_engine"), 0.0)
        and momentum >= _safe_float(_cfg_require(cfg, "momentum_threshold", "dual_engine"), 0.0)
        and _trend_confirmed(features, cfg)
    ):
        return "trend"
    if volatility <= _safe_float(_cfg_require(cfg, "range_volatility_threshold", "dual_engine"), 0.0):
        return "range"
    return "neutral"


def breakout_engine(features: dict, cfg: dict) -> dict:
    trend = _safe_float(features.get("trend_bias"), 0.0)
    momentum = abs(_safe_float(features.get("momentum_score"), 0.0))
    spread = abs(_safe_float(features.get("ema_spread"), 0.0))
    min_score = _safe_float(_cfg_require(cfg, "breakout_min_score", "dual_engine"), 0.0)

    score = min(1.0, max(0.0, (spread + momentum) / 2.0))
    direction = _signed_direction(trend)
    if score < min_score:
        direction = 0

    return {
        "engine": "breakout",
        "score": float(score),
        "direction": int(direction),
        "reason": "trend_follow" if direction != 0 else "weak_breakout",
        "meta": {
            "trend_bias": float(trend),
            "momentum": float(momentum),
            "ema_spread": float(spread),
        },
    }


def trap_engine(features: dict, cfg: dict) -> dict:
    sweep = _safe_float(features.get("sweep_detected"), 0.0)
    disp = max(0.0, _safe_float(features.get("disp_strength"), 0.0))
    trend = _safe_float(features.get("trend_bias"), 0.0)
    min_score = _safe_float(_cfg_require(cfg, "trap_min_score", "dual_engine"), 0.0)

    if sweep <= 0:
        return {
            "engine": "trap",
            "score": 0.0,
            "direction": 0,
            "reason": "no_sweep",
            "meta": {"trend_bias": float(trend)},
        }

    score = min(1.0, disp)
    direction = -_signed_direction(trend)
    if score < min_score:
        direction = 0

    return {
        "engine": "trap",
        "score": float(score),
        "direction": int(direction),
        "reason": "liquidity_trap" if direction != 0 else "weak_trap",
        "meta": {
            "sweep_detected": int(sweep),
            "disp_strength": float(disp),
            "trend_bias": float(trend),
        },
    }


def _regime_governor_legacy(regime: str, dual_results: dict, cfg: dict) -> dict:
    # LEGACY free-function version of RegimeGovernor.
    # Used by EngineRunner when ultron_gate_enabled=false (backtest/training path).
    # No percentile gate, no daily quota. Prefer RegimeGovernor class for live trading.
    breakout = dual_results.get("breakout", {})
    trap = dual_results.get("trap", {})
    neutral_min = _safe_float(_cfg_require(cfg, "neutral_min_score", "dual_engine"), 0.0)

    if regime == "trend":
        selected = breakout
        gate_reason = "regime_trend"
    elif regime == "range":
        selected = trap
        gate_reason = "regime_range"
    else:
        b_score = _safe_float(breakout.get("score"), 0.0)
        t_score = _safe_float(trap.get("score"), 0.0)
        b_dir = int(breakout.get("direction", 0))
        t_dir = int(trap.get("direction", 0))

        if b_score < neutral_min and t_score < neutral_min:
            return {"allow": False, "reason": "neutral_low_confidence", "selected": None}

        # PRIORITY RESOLUTION: Both engines passed - select highest score
        if b_score > t_score:
            selected = {
                "engine": "breakout",
                "score": b_score,
                "direction": b_dir
            }
            resolution_reason = "breakout_higher_score"

        elif t_score > b_score:
            selected = {
                "engine": "trap",
                "score": t_score,
                "direction": t_dir
            }
            resolution_reason = "trap_higher_score"

        else:
            selected = {
                "engine": "trap",
                "score": t_score,
                "direction": t_dir
            }
            resolution_reason = "equal_score_trap_default"

        confidence = max(b_score, t_score)

        logger.info(
            f"ULTRON_RESOLUTION: breakout={b_score:.4f} "
            f"trap={t_score:.4f} selected={selected['engine']} "
            f"reason={resolution_reason} "
            f"direction_conflict={b_dir != t_dir} "
            f"confidence={confidence:.4f}"
        )

        gate_reason = "regime_neutral_resolved"

    direction = int(selected.get("direction", 0))
    if direction == 0:
        return {"allow": False, "reason": f"{gate_reason}_no_direction", "selected": selected}

    return {
        "allow": True,
        "reason": gate_reason,
        "selected": selected,
    }


def _regime_vote_record(gate_result: dict, selected: dict, thesis_direction: int) -> dict:
    """The dual-engine regime vote as INFORMATION next to the thesis trade it no longer vetoes.

    status: AGREES / DISAGREES (a direction was voted) / NO_DIRECTION (engine could not pick a
    side) / REFUSED (the governor blocked for another reason, e.g. neutral low confidence).
    """
    allow = bool(gate_result.get("allow", False))
    reason = str(gate_result.get("reason", ""))
    vote_dir = int(_safe_float(selected.get("direction"), 0.0)) if selected else 0
    if allow and vote_dir == thesis_direction:
        status = "AGREES"
    elif allow:
        status = "DISAGREES"
    elif reason.endswith("_no_direction"):
        status = "NO_DIRECTION"
    else:
        status = "REFUSED"
    return {"status": status, "allow": allow, "reason": reason,
            "regime": gate_result.get("regime"), "engine": selected.get("engine") if selected else None,
            "vote_direction": vote_dir, "thesis_direction": int(thesis_direction),
            "vote_score": _safe_float(selected.get("score"), 0.0) if selected else 0.0}


class EngineRunner:
    # Legacy sweep evidence for instances built without __init__ (test doubles); __init__ sets it
    # from engine_runner.crt_sweep_evidence.
    _crt_sweep_evidence = CRT_SWEEP_EVIDENCE_EXECUTION_BAR

    def __init__(self, config: dict):
        if not isinstance(config, dict):
            raise TypeError("EngineRunner requires a dict config. Got: %s" % type(config))
        # EPIC-84 STORY-84.2: every engine_runner key is required up front — no literal defaults.
        require_all(config, _ENGINE_RUNNER_REQUIRED_KEYS,
                    section_name="engine_runner", consumer="EngineRunner")
        self.config = config
        # Where the fusion "crt" engine takes its sweep evidence from (opt-in, 2026-12-21):
        #   "execution_bar" (legacy): the execution bar's own feature-level sweep columns, so a
        #     setup the CRT state machine already confirmed scores sweep=0 unless the entry bar
        #     itself sweeps a swing level.
        #   "crt_setup": the confirmed CRT sweep the caller passes in context["crt_setup"]
        #     (sweep_detected / double_sweep / candles_since_sweep). Missing context falls back to
        #     the execution bar and is labelled on the result, never silently.
        # Optional key with a Python-level legacy default, the same pattern as the K23
        # backtest.htf_reset_exempt_* keys; configs that omit it keep today's behaviour.
        self._crt_sweep_evidence = str(config.get("crt_sweep_evidence", CRT_SWEEP_EVIDENCE_EXECUTION_BAR))
        if self._crt_sweep_evidence not in CRT_SWEEP_EVIDENCE_MODES:
            raise ValueError(
                f"engine_runner.crt_sweep_evidence={self._crt_sweep_evidence!r} not in "
                f"{sorted(CRT_SWEEP_EVIDENCE_MODES)}"
            )

        self.adapter = TrapValidatorEngine(config)
        # Fusion slot is EmaMomentumKernel. The NB classifier is nb_outcome_classifier,
        # not this slot. gaussian_shadow stays an attribute so callers can read it;
        # the fixed slot never constructs a shadow engine.
        self.gaussian = EmaMomentumKernel(config)
        self.gaussian_shadow = None
        self.candle_commitment = CandleCommitment(config)
        # Contract B (trained rr_fusion): default inert / shadow-only.
        # Only mutates the RR fusion slot when engine_runner.rr_fusion.enabled=true
        # (authority: F-038 disabled on active config; do not re-enable without ΔG001).
        self.rr_fusion = None
        self._rr_fusion_enabled = False

        rr_fusion_cfg = _cfg_require(config, "rr_fusion", "engine_runner")
        # F-038 Fix A (configurable): when true, feed rr_fusion the FULL canonical feature vector
        # (via RRFusionLayer.score) instead of the 3-feature score_dict stub that starves the model
        # (→ confidence≈1e-88 → 100% gaussian bypass). Required key (EPIC-84: no soft default).
        self._rr_fusion_full_vector = bool(require(
            rr_fusion_cfg, "full_feature_vector",
            section_name="engine_runner.rr_fusion", consumer="EngineRunner",
        ))
        self._rr_resolved = None
        if bool(_cfg_require(rr_fusion_cfg, "enabled", "engine_runner.rr_fusion")):
            if RRFusionLayer is None:
                logger.warning("EngineRunner: rr_fusion requested but import failed: %s", _RR_FUSION_IMPORT_ERROR)
            else:
                try:
                    # Phase 0: resolve identity/registry; load still uses HOW model_path
                    # (registry active model_file may differ from rr_model.json alias — no silent swap).
                    _rr_how = str(_cfg_require(rr_fusion_cfg, "model_path", "engine_runner.rr_fusion"))
                    try:
                        from config_layer.model_resolver import resolve_model as _resolve_model
                        self._rr_resolved = _resolve_model(
                            "rr",
                            how_path=_rr_how,
                            require_artifact=False,
                            require_how_match=False,
                            require_identity_parity=True,
                        )
                        if (
                            self._rr_resolved.artifact_path is not None
                            and self._rr_resolved.how_path is not None
                            and self._rr_resolved.artifact_path != self._rr_resolved.how_path
                        ):
                            logger.warning(
                                "EngineRunner: rr_fusion HOW path %s != registry artifact %s "
                                "(loading HOW path; unify under ModelPaths later)",
                                self._rr_resolved.how_path,
                                self._rr_resolved.artifact_path,
                            )
                    except Exception as _res_exc:
                        logger.warning("EngineRunner: rr resolve failed (non-fatal while enabled): %s", _res_exc)
                    self.rr_fusion = RRFusionLayer(
                        model_path=_rr_how,
                        threshold=float(_cfg_require(rr_fusion_cfg, "threshold", "engine_runner.rr_fusion")),
                        enabled=True,
                    )
                    self._rr_fusion_enabled = bool(self.rr_fusion.is_loaded)
                    if self.rr_fusion.is_loaded:
                        logger.info("EngineRunner: rr_fusion enabled")
                    else:
                        logger.warning(
                            "EngineRunner: rr_fusion configured but model not loaded: %s",
                            self.rr_fusion.load_error,
                        )
                except Exception as exc:
                    logger.warning("EngineRunner: rr_fusion initialization failed: %s", exc)
                    self.rr_fusion = None

        # Wrap GaussianEngine in GaussianAdapter so FusionEngine.evaluate()
        # uses a real scorer instead of a neutral 0.5 stub.
        self._gaussian_adapter = GaussianAdapter(self.gaussian)

        # Convergence layer — injected into FusionEngine.compute().
        # Config-first: stability/threshold BEHAVIORAL knobs read fail-fast from the
        # convergence_controller section (window_size stays an engine_runner knob).
        convergence_window = int(_cfg_require(config, "convergence_window", "engine_runner"))
        self._convergence = ConvergenceController.from_prod_config(window_size=convergence_window)

        _fusion_cfg_dict = _cfg_require(config, "fusion_engine", "engine_runner")
        from core.fusion_engine import FusionConfig
        # EPIC-84 STORY-84.2: one strict read of the whole fusion_engine section (all 18 keys,
        # incl. weight_strategy_consensus + regime_fusion_weights, formerly dataclass defaults).
        _fusion_config = FusionConfig.from_section(_fusion_cfg_dict)
        self.fusion = FusionEngine(
            gaussian_adapter=self._gaussian_adapter,
            convergence_controller=self._convergence,
            config=_fusion_config,
        )

        self.decision = DecisionEngine(config)
        self.collector = Collector()

        from config_layer.production_config import PROD_VERSION as _pv
        logger.info("Production config version: %s", _pv)

        dual_cfg = _cfg_require(config, "dual_engine", "engine_runner")
        self.dual_cfg = dual_cfg  # no fallback — all keys must be in JSON

        self._fusion_use_evaluate = bool(_cfg_require(config, "fusion_use_evaluate", "engine_runner"))
        self._fusion_compare_evaluate = bool(_cfg_require(config, "fusion_compare_evaluate", "engine_runner"))

        # BitNet zone gate — path derived via ModelResolver (Phase 0):
        # registry active.model_file + ModelPaths layout + WHO identity parity;
        # HOW feature_cluster_similarity_registry_path must match the resolved artifact (fail-closed).
        # feature_cluster_similarity BEHAVIORAL knobs (top_k / cluster_min_n / cluster_spread_max) are
        # read fail-fast from the nested engine_runner.feature_cluster_similarity section (§6.5 A1 rule).
        feature_cluster_similarity_registry_path = str(_cfg_require(config, "feature_cluster_similarity_registry_path", "engine_runner"))
        from config_layer.model_resolver import resolve_zone_gate_runtime
        self._zone_resolved = resolve_zone_gate_runtime(how_path=feature_cluster_similarity_registry_path)
        feature_cluster_similarity_registry_path = str(self._zone_resolved.require_artifact())
        _feature_cluster_similarity_min_samples  = int(_cfg_require(config, "feature_cluster_similarity_min_samples", "engine_runner"))
        _zone_gate_cfg     = _cfg_require(config, "feature_cluster_similarity", "engine_runner")
        _zone_top_k        = int(_cfg_require(_zone_gate_cfg, "top_k", "engine_runner.feature_cluster_similarity"))
        self._zone_gate = get_zone_gate(
            feature_cluster_similarity_registry_path, min_samples=_feature_cluster_similarity_min_samples, top_n=_zone_top_k,
        )

        # [IC-007 / PLAN-002] engines-path CRT component weights (sweep, breakout, retest, time).
        # HOW-owned via the crt_engine section (unhashed defaults layer); strict read — a missing
        # key is an error (§6.5 no-silent-defaults). DISTINCT identity from CRTConfig.
        # risk_score_weights (RiskScore.final) and conf_weights — never alias.
        from config_layer.production_config import get_prod_section as _get_prod_section
        _crt_sec = _get_prod_section("crt_engine")
        if "score_component_weights" not in _crt_sec:
            raise KeyError(
                "crt_engine.score_component_weights missing from production config "
                "(PLAN-002 strict HOW key — no silent CODE default in production)"
            )
        _scw = _crt_sec["score_component_weights"]
        if not isinstance(_scw, (list, tuple)) or len(_scw) != 4 or any(  # structural: the CRT score has exactly four components (sweep, breakout, retest, time)
            isinstance(c, bool) or not isinstance(c, (int, float))
            or not math.isfinite(float(c)) or float(c) < 0.0
            for c in _scw
        ):
            raise ValueError(
                f"crt_engine.score_component_weights must be 4 finite non-negative reals, got {_scw!r}"
            )
        self._score_component_weights = tuple(float(c) for c in _scw)

        # Observability + adaptive control
        debug_mode = bool(_cfg_require(config, "debug_mode", "engine_runner"))
        # Config-first: the three leak-detection thresholds read fail-fast from the
        # signal_audit section (§6.5 A1); debug_mode stays engine_runner-scoped.
        self._audit      = SignalAuditRecorder.from_prod_config(debug_mode=debug_mode)
        # Config-first: theta bounds / min-history / fusion-percentile read fail-fast from the
        # acceptance_controller section (merged into the base engine config).
        self._acceptance = AcceptanceController.from_prod_config(config)
        # RegimeGovernor = Step-6 signal-quality filter (canonical name; class is UltronGovernor).
        # ultron_gate_enabled controls RegimeGovernor, NOT UltronRiskGate (capital protection layer).
        # Config-first: BEHAVIORAL knobs read fail-fast from the regime_governor section.
        self._regime_governor = RegimeGovernor.from_prod_config()
        self._regime_governor_enabled = bool(_cfg_require(config, "ultron_gate_enabled", "engine_runner"))

        # SignalBeliefTracker gate — accumulates post-fusion conviction over consecutive candles.
        # Registry injected by BacktestRunner/LiveRunner — EngineRunner reads only, never owns.
        _belief_cfg = config["signal_belief"]
        self._belief_enabled = bool(require(
            _belief_cfg, "enabled",
            section_name="engine_runner.signal_belief", consumer="EngineRunner",
        ))

        # ── Cognitive Bus (async, advisory only — steps 8-10) ─────────────────
        # Runs in a background daemon thread. NEVER blocks the execution path.
        # Cognitive output is written to logs/cognitive_telemetry.jsonl only.
        # The "cognitive" key is NOT in the run() return dict.
        self._cognitive_bus: Optional["CognitiveBus"] = None
        # M2 — last emitted regime, for on-change REGIME_CLASSIFICATION telemetry.
        self._last_regime: Optional[str] = None
        _cognitive_cfg = config["cognitive_layer"]
        if bool(require(
            _cognitive_cfg, "enabled",
            section_name="engine_runner.cognitive_layer", consumer="EngineRunner",
        )):
            try:
                from cognitive.cognitive_bus import CognitiveBus as _CognitiveBus  # noqa
                self._cognitive_bus = _CognitiveBus(config)
                self._cognitive_bus.start()
                logger.info("EngineRunner: CognitiveBus started")
            except Exception as _cbus_exc:
                logger.warning(
                    "EngineRunner: CognitiveBus init failed (non-blocking): %s",
                    _cbus_exc,
                )

    def _reject(
        self,
        reason: str,
        input_data: dict = None,
        actual_pnl: float | None = None,
        adapter_result: dict = None,
        engine_results: dict = None,
        fusion_result: dict | None = None,
        dual_results: dict | None = None,
        gate_result: dict | None = None,
    ) -> dict:
        """Build a standardised REJECT record and log it."""
        def _infer_stage(reject_reason: str) -> str:
            r = str(reject_reason or "")
            if r.startswith("adapter_") or r.startswith("data_integrity") or r.startswith("missing_fields") \
               or r.startswith("invalid_session") or r.startswith("low_atr") or r.startswith("non_positive_atr"):
                return "adapter"
            if r.startswith("feature_cluster_similarity"):
                return "feature_cluster_similarity"
            if r.startswith("ultron_gate"):
                return "ultron"
            if r.startswith("incomplete_engine_execution") or r.startswith("fusion_missing_engines") \
               or r.startswith("low_fusion_score"):
                return "fusion"
            if r in {"low_score", "low_probability", "low_rr", "weak_setup"}:
                return "decision"
            return "unknown"

        reject_stage = _infer_stage(reason)
        record = {
            "adapter": adapter_result or {},
            "engines": engine_results or {},
            "fusion": fusion_result or {},
            "dual_engines": dual_results or {},
            "gate": gate_result or {},
            "final_score": _safe_float((fusion_result or {}).get("final_score"), 0.0),
            "decision": "REJECT",
            "reason": reason,
            "reject_stage": reject_stage,
            "features": input_data or {},
            "pnl": actual_pnl,
        }
        self.collector.log(record)
        return {
            "decision": "REJECT",
            "reason": reason,
            "score": _safe_float((fusion_result or {}).get("final_score"), 0.0),
            "regime": (gate_result or {}).get("regime"),
            "selected_engine": ((gate_result or {}).get("selected") or {}).get("engine"),
            "reject_stage": reject_stage,
            # 2026-11-16 (observation only): the two dual-engine votes the regime gate chose
            # between, so a refusal such as regime_range_no_direction carries its own numbers.
            # None when the refusal happened before the dual engines ran.
            "dual_votes": ({name: {"score": vote.get("score"), "direction": vote.get("direction")}
                            for name, vote in dual_results.items() if isinstance(vote, dict)}
                           if dual_results else None),
        }

    # ------------------------------------------------------------------
    # Helper: weighted engine vote (advisory — does not replace fusion)
    # ------------------------------------------------------------------

    def _compute_weighted_vote(self, engine_results: dict) -> float:
        """
        Weighted directional vote: Σ(w_i * direction_i * confidence_i).
        Maps [-1, 1] → [0, 1]. Advisory only — logged but does not override
        fusion result unless config["use_weighted_vote"] is True.
        Weights are read from FusionConfig so they stay in sync with compute().
        """
        cfg = self.fusion.cfg  # FusionConfig — every weight is a required field (EPIC-84)
        weights = {
            "crt": float(cfg.weight_crt),
            "ema_momentum_kernel": float(cfg.weight_ema_momentum_kernel),
            "feature_cluster_similarity": float(cfg.weight_feature_cluster_similarity),
            "candle_commitment": float(cfg.weight_candle_commitment),
        }
        total = 0.0
        for name, w in weights.items():
            neutral = neutral_score()
            s = float((engine_results.get(name) or {}).get("score", neutral))
            direction  = 1 if s >= neutral else -1
            confidence = abs(s - neutral) * 2.0  # structural: scale [0, 0.5] distance to a [0, 1] confidence
            total += w * direction * confidence
        return max(0.0, min(1.0, (total + 1.0) / 2.0))

    def _evaluate_fusion_path(self, input_data: dict, context: dict) -> dict:
        """
        Optional evaluate() path adapter.
        Returns a dict contract so callers can merge it into compute() payloads.
        """
        raw_idx = (context or {}).get("candle_idx", input_data.get("candle_idx", 0))  # structural: a standalone call has no bar index; 0 = the first bar
        try:
            candle_idx = int(raw_idx)
        except (TypeError, ValueError):
            candle_idx = 0

        eval_result = self.fusion.evaluate(
            features=input_data,
            signal=context or {},
            candle_idx=candle_idx,
        )
        eval_dict = eval_result.to_dict()
        eval_dict["missing_engines"] = []
        return eval_dict

    def run(self, input_data: dict, context: dict, actual_pnl: float | None = None) -> dict:
        # ------------------------------------------------------------------ #
        # Step 1: Adapter gating                                              #
        # ------------------------------------------------------------------ #
        merged = {**input_data, **(context or {})}
        adapter_result = self.adapter.compute(merged)

        # Audit: start bar record (no-op when debug_mode=False)
        bar_id    = str(input_data.get("bar_id", id(input_data)))
        timestamp = str(input_data.get("timestamp", ""))
        price     = float(input_data["close"]) if "close" in input_data else None   # audit metadata: None = not supplied
        self._audit.start_bar(bar_id, timestamp, price)

        # Use <= 0.0 to guard against floating-point values like -0.0 or tiny
        # negatives from future adapter extensions, without relying on == 0.0.
        if adapter_result.get("score", 1.0) <= 0.0:  # structural: an adapter that reports no score does not veto (1.0 = pass)
            reason = adapter_result.get("reason", "adapter_rejected")
            self._audit.finalize("REJECT", reason)
            self._audit.flush()
            return self._reject(
                reason,
                input_data=input_data,
                actual_pnl=actual_pnl,
                adapter_result=adapter_result,
            )

        # ------------------------------------------------------------------ #
        # Step 2: Run ALL engines unconditionally                             #
        # ------------------------------------------------------------------ #
        
        zonegate_input = {**input_data, **(context or {})}

        _zone_threshold = float(_cfg_require(self.config, "feature_cluster_similarity_cluster_threshold", "engine_runner"))
        _exec_mode = str(_cfg_require(self.config, "feature_cluster_similarity_execution_mode", "engine_runner"))
        _debug_mode = bool(_cfg_require(self.config, "debug_mode", "engine_runner"))
        # feature_cluster_similarity cluster-aggregation knobs (fail-fast nested read — §6.5 A1 rule)
        _zone_gate_cfg = _cfg_require(self.config, "feature_cluster_similarity", "engine_runner")
        _cluster_min_n = int(_cfg_require(_zone_gate_cfg, "cluster_min_n", "engine_runner.feature_cluster_similarity"))
        _cluster_spread_max = float(_cfg_require(_zone_gate_cfg, "cluster_spread_max", "engine_runner.feature_cluster_similarity"))
        _zone_debug_config = {
            "zones_loaded_count": len(getattr(self._zone_gate, "_zones", []) or []),
            "inside_zone":        False,
            "zone_strength":      zonegate_input.get("zone_strength"),    # debug payload: None = not supplied
            "zone_freshness":     zonegate_input.get("zone_freshness"),
            "distance_to_nearest":zonegate_input.get("zone_distance"),
        } if _debug_mode else None

        # Hard-path cluster score — shared helper (HistoricalZoneMapper parity).
        # Soft mode still applied below as a score-only override.
        _zone_scored = score_zone_cluster(
            zonegate_input,
            self._zone_gate,
            feature_cluster_similarity_cluster_threshold=_zone_threshold,
            cluster_min_n=_cluster_min_n,
            cluster_spread_max=_cluster_spread_max,
            execution_mode=_exec_mode,
            zone_debug_config=_zone_debug_config,
        )
        zone_raw = dict(_zone_scored.get("meta") or {})
        if "score" not in zone_raw:
            zone_raw["score"] = _zone_scored["score"]
            zone_raw["passed"] = _zone_scored["passed"]

        # Soft zone scoring (optional override of score only — pass/fail still from hard gate)
        _zone_mode = str(_cfg_require(self.config, "feature_cluster_similarity_mode", "engine_runner"))
        if _zone_mode == "soft":
            soft_score = _compute_soft_zone_score(zonegate_input)
            zone_raw = {**zone_raw, "score": soft_score}

        # Audit: record zone result
        self._audit.record_zone(zone_raw)

        zone_result = {
            "engine": "feature_cluster_similarity",
            "score": float(zone_raw.get("score", 0.0)),
            "passed": bool(zone_raw["passed"]),
            "direction": 1 if zone_raw.get("passed") else 0,
            "meta": zone_raw,
        }
        # [IC-007 / PLAN-002] inject the HOW-owned engines-path weights (previously context={}
        # meant the CODE default tuple in engines.crt_engine always won — the dual-path gap).
        _crt_features, _crt_sweep_source = crt_score_features(input_data, context, self._crt_sweep_evidence)
        crt_result = crt_compute(
            trade_id="Test:", features=_crt_features,
            context={"score_component_weights": self._score_component_weights},
        )
        crt_result["sweep_source"] = _crt_sweep_source
        # Extract CRT-determined direction so the gaussian engine can apply
        # feature mirroring for short trades (MLGaussianEngine / direction-aware path).
        # input_data["direction"] is an int (1=LONG, -1=SHORT) set by backtest_v2.py
        # lines 1639-1641 before calling engine_runner.run().
        # EPIC-84 STORY-84.2: direction is a per-trade value. It no longer falls back to
        # "long" when absent/unusable — the candle is REJECTED with a named reason and the
        # engine keeps running (``signal_dir`` remains the accepted alias).
        _dir_key = "direction" if "direction" in input_data else "signal_dir"
        if not missing_keys(input_data, (_dir_key,)):
            try:
                _dir_raw = int(input_data[_dir_key])
            except (TypeError, ValueError):
                _dir_raw = 0
        else:
            _dir_raw = None
        if not _dir_raw:
            reason = (
                missing_reason("input_data", ["direction"]) if _dir_raw is None
                else "input_data_invalid_direction"
            )
            self._audit.finalize("REJECT", reason)
            self._audit.flush()
            return self._reject(
                reason,
                input_data=input_data,
                actual_pnl=actual_pnl,
                adapter_result=adapter_result,
            )
        _gauss_dir = "short" if _dir_raw < 0 else "long"
        gaussian_result = self.gaussian.compute(input_data, direction=_gauss_dir)

        # Shadow ML comparison (shadow_ml mode only).
        # Heuristic score already in gaussian_result["score"] → enters fusion unchanged.
        # ML score attached under ["shadow"] → logged to engines_raw, never in fusion.
        if self.gaussian_shadow is not None:
            try:
                _sh = self.gaussian_shadow.compute(input_data, direction=_gauss_dir)
                gaussian_result["shadow"] = {
                    "score":     _sh["score"],
                    "reason":    _sh.get("reason", "shadow_ml"),
                    "meta":      _sh.get("meta", {}),
                    "delta":     round(_sh["score"] - gaussian_result["score"], 4),
                    "agreement": bool((_sh["score"] >= neutral_score()) == (gaussian_result["score"] >= neutral_score())),
                }
            except Exception as _se:
                logger.debug("EngineRunner: shadow gaussian compute failed — %s", _se)

        candle_polarity_result = self.candle_commitment.compute(input_data)
        base_candle_polarity_score = _safe_float(candle_polarity_result.get("score"), 0.0)

        # Optional legacy rr_fusion enhancement layer: after CandleCommitment, before FusionEngine.
        if self.rr_fusion and self.rr_fusion.is_loaded:
            try:
                _rr_thr = float(_cfg_require(
                    _cfg_require(self.config, "rr_fusion", "engine_runner"),
                    "threshold", "engine_runner.rr_fusion"
                ))
                if self._rr_fusion_full_vector:
                    # F-038 Fix A: feed the FULL canonical vector so the model evaluates real inputs
                    # (RRFusionLayer.score → build_feature_vector → predict), instead of the 3-feature
                    # score_dict stub that forces a ~100% low-confidence gaussian bypass.
                    _g = _safe_float(gaussian_result.get("score"), neutral_score())
                    _rr_trade = {k: _safe_float(input_data.get(k), 0.0) for k in CANONICAL_FEATURES}
                    _rr_trade["ema_momentum_kernel_score"] = _g
                    _rr_trade["gaussian_p_win"] = _g
                    rr_fusion_result = self.rr_fusion.score(_rr_trade, threshold=_rr_thr)
                else:
                    rr_fusion_result = self.rr_fusion.score_dict(
                        depth=_safe_float(input_data.get("retest_depth"), 0.0),
                        body=_safe_float(input_data.get("body_ratio"), 0.0),
                        disp=_safe_float(input_data.get("disp_strength"), 0.0),
                        ema_momentum_kernel_score=_safe_float(gaussian_result.get("score"), neutral_score()),
                        gaussian_p_win=_safe_float(gaussian_result.get("score"), neutral_score()),
                        is_asia=_safe_float(input_data.get("is_asia"), 0.0),
                        is_london=_safe_float(input_data.get("is_london"), 0.0),
                        is_newyork=_safe_float(input_data.get("is_newyork"), 0.0),
                        hour=int(_safe_float(input_data.get("hour"), _safe_float((context or {}).get("hour"), 0.0))),
                        threshold=_rr_thr,
                    )
                fused_candle_polarity_score = float(rr_fusion_result.get("final_score", candle_polarity_result.get("score", 0.0)))
                if not math.isfinite(fused_candle_polarity_score):
                    raise ValueError("rr_fusion produced non-finite final_score")
                candle_polarity_result = {
                    **candle_polarity_result,
                    "score": max(0.0, min(1.0, fused_candle_polarity_score)),
                    "rr_fusion": rr_fusion_result,
                }
                logger.debug(
                    "EngineRunner: rr_fusion applied base_polarity=%.4f fused_polarity=%.4f status=%s",
                    base_candle_polarity_score,
                    _safe_float(candle_polarity_result.get("score"), 0.0),
                    str(rr_fusion_result.get("status", "unknown")),
                )
            except Exception as exc:
                logger.warning("EngineRunner: rr_fusion failed, using base CandleCommitment: %s", exc)

        engine_results = {
            "crt": crt_result,
            "ema_momentum_kernel": gaussian_result,
            "feature_cluster_similarity": zone_result,
            "candle_commitment": candle_polarity_result,
        }

        # 5th engine — StrategyOrchestrator consensus (injected via context dict).
        # live_engine_hook calls StrategyOrchestrator BEFORE EngineRunner and injects
        # the consensus score under context["strategy_consensus_score"].
        # FusionEngine resolves explicit/regime/scalar weights; a zero scalar does
        # not disable a nonzero regime override. See fusion['weight_audit'].
        _consensus_score = _safe_float(
            (context or {}).get("strategy_consensus_score"), -1.0
        )
        if _consensus_score >= 0.0:
            engine_results["strategy_consensus"] = {
                "score": max(0.0, min(1.0, _consensus_score)),
                "direction": int((context or {}).get("strategy_consensus_direction", 0)),
            }

        # Audit: record all engine scores
        self._audit.record_engines(engine_results)

        # ------------------------------------------------------------------ #
        # Step 3: Engine completeness check                                   #
        # ------------------------------------------------------------------ #
        missing_engines = EXPECTED_ENGINES - engine_results.keys()
        if missing_engines:
            reason = f"incomplete_engine_execution:{sorted(missing_engines)}"
            logger.error(f"EngineRunner: {reason}")
            return self._reject(
                reason,
                input_data=input_data,
                actual_pnl=actual_pnl,
                adapter_result=adapter_result,
                engine_results=engine_results,
            )

        # ------------------------------------------------------------------ #
        # Step 4: Fusion                                                      #
        # ------------------------------------------------------------------ #
        # Detect regime up-front so fusion weights can adapt to it. Same value
        # is reused at Step 6 by RegimeGovernor — avoids a second computation.
        current_regime = detect_regime(input_data, self.dual_cfg)
        # M2 — emit REGIME_CLASSIFICATION on change only (regime is a deterministic
        # function of features and stable across many bars; per-bar emission would be
        # noise). Observation-only; does not feed fusion.
        if current_regime != self._last_regime:
            _emit_enveloped_jsonl(
                "REGIME_CLASSIFICATION",
                str(input_data.get("instrument", "")),
                {"regime": current_regime, "prev_regime": self._last_regime},
                _REGIME_CLASSIFICATION_LOG,
            )
            self._last_regime = current_regime
        fusion_result = self.fusion.compute(engine_results, regime=current_regime)
        use_evaluate = bool(getattr(self, "_fusion_use_evaluate", False))
        compare_evaluate = bool(getattr(self, "_fusion_compare_evaluate", False))
        if use_evaluate or compare_evaluate:
            try:
                eval_fusion = self._evaluate_fusion_path(input_data, context)
                if compare_evaluate:
                    fusion_result["evaluate_shadow"] = eval_fusion
                if use_evaluate:
                    fusion_result = {
                        **fusion_result,
                        "final_score": _safe_float(eval_fusion.get("final_score"), 0.0),
                        "evaluate_used": True,
                        "final_score_path": "evaluate",
                        "evaluate_action": eval_fusion.get("action"),
                        "evaluate_risk_mult": _safe_float(eval_fusion.get("risk_mult"), 0.0),
                        "evaluate_llm_fired": bool(eval_fusion.get("llm_fired", False)),
                    }
            except Exception as exc:
                logger.warning("EngineRunner: fusion.evaluate path failed, falling back to compute(): %s", exc)

        # Audit: record fusion result
        self._audit.record_fusion(fusion_result)

        # Advisory: weighted engine vote (logged but advisory only)
        _weighted_vote = self._compute_weighted_vote(engine_results)
        if _debug_mode:
            logger.debug("EngineRunner weighted_vote=%.4f", _weighted_vote)

        # Also reject if fusion itself detected missing engines (defensive)
        if fusion_result.get("missing_engines"):
            reason = f"fusion_missing_engines:{fusion_result['missing_engines']}"
            logger.error(f"EngineRunner: {reason}")
            self._audit.finalize("REJECT", reason)
            self._audit.flush()
            return self._reject(
                reason,
                input_data=input_data,
                actual_pnl=actual_pnl,
                adapter_result=adapter_result,
                engine_results=engine_results,
            )

        # ------------------------------------------------------------------ #
        # Step 5: Fusion baseline decision                                    #
        # ------------------------------------------------------------------ #
        final_score = _safe_float(fusion_result.get("final_score"), 0.0)
        fusion_threshold = _safe_float(_cfg_require(self.dual_cfg, "fusion_min_score", "engine_runner.dual_engine"), 0.0)
        fusion_rejected = final_score < fusion_threshold

        logger.info(
            f"FUSION_GATE: score={final_score:.4f} threshold={fusion_threshold:.4f} "
            f"rejected={fusion_rejected} reached_ultron={not fusion_rejected}"
        )

        if fusion_rejected:
            reason = "low_fusion_score"
            return self._reject(
                reason,
                input_data=input_data,
                actual_pnl=actual_pnl,
                adapter_result=adapter_result,
                engine_results=engine_results,
                fusion_result=fusion_result,
            )

        # ------------------------------------------------------------------ #
        # Step 5b: Belief gate — temporal conviction accumulator              #
        # Accumulates post-fusion score over consecutive same-direction        #
        # candles before allowing DecisionEngine to proceed.                  #
        # Gate: abs(belief) >= HIGH_CONVICTION OR confirm_count >= MIN_CONFS  #
        # Registry injected by BacktestRunner/LiveRunner — never owned here.  #
        # ------------------------------------------------------------------ #
        _belief_registry = context.get("belief_registry")
        _fusion_dir = int(context.get("strategy_consensus_direction", 0))
        if _belief_registry is not None and self._belief_enabled:
            _instrument   = str(context.get("instrument", "UNKNOWN"))
            _timeframe    = str(context.get("timeframe", "M15"))
            _tracker      = _belief_registry.get(_instrument, _timeframe)
            _belief_state = _tracker.update(final_score, _fusion_dir)
            logger.debug(
                "BELIEF_GATE: instrument=%s tf=%s belief=%.4f direction=%d "
                "confirm_count=%d approved=%s reason=%s",
                _instrument, _timeframe, _belief_state.belief, _fusion_dir,
                _belief_state.confirm_count, _belief_state.approved, _belief_state.reason,
            )
            if not _belief_state.approved:
                return {
                    "decision":      "HOLD",
                    "stage":         "BELIEF_GATE",
                    "reason":        _belief_state.reason,
                    "belief":        round(_belief_state.belief, 4),
                    "confirm_count": _belief_state.confirm_count,
                }

        # ------------------------------------------------------------------ #
        # Step 6: Dual-engine regime gate (RegimeGovernor)                    #
        # Controlled by engine_runner.ultron_gate_enabled in production JSON. #
        # false → training/backtest path (no quota or percentile filtering).  #
        # true  → live trading path (full RegimeGovernor active).             #
        # ------------------------------------------------------------------ #
        regime = current_regime  # already computed before Step 4 fusion
        dual_results = {
            "breakout": breakout_engine(input_data, self.dual_cfg),
            "trap":     trap_engine(input_data, self.dual_cfg),
        }

        if getattr(self, "_regime_governor_enabled", False):
            # Extract candle date for daily quota boundary
            from datetime import datetime
            try:
                candle_date = datetime.fromisoformat(timestamp).date()
            except ValueError:
                return self._reject(
                    "ultron_gate:invalid_candle_timestamp",
                    input_data=input_data,
                    actual_pnl=actual_pnl,
                    adapter_result=adapter_result,
                    engine_results=engine_results,
                    fusion_result=fusion_result,
                    dual_results=dual_results,
                    gate_result={"regime": regime},
                )
            # Lazy-init guard (supports test runners created via __new__)
            if not hasattr(self, "_regime_governor"):
                self._regime_governor = RegimeGovernor()
            gate_result = self._regime_governor.evaluate(
                regime, dual_results, self.dual_cfg, candle_date
            )
            gate_result["regime"] = regime

            # The regime vote is INFORMATION, not a veto (owner decision 2026-11-18): CRT-thesis
            # trades are approved on the thesis; the vote is recorded on the decision below.
        else:
            # Training / backtest pass-through — no quota cap, no percentile gate.
            # Still respects regime-aware selection and low-confidence neutral rejection
            # via _regime_governor_legacy() so downstream metadata stays consistent with live.
            gate_result = _regime_governor_legacy(regime, dual_results, self.dual_cfg)
            gate_result["regime"] = regime

            # The regime vote is INFORMATION, not a veto (owner decision 2026-11-18): CRT-thesis
            # trades are approved on the thesis; the vote is recorded on the decision below.

        # ------------------------------------------------------------------ #
        # Step 7: DecisionEngine — FINAL authority (Issue 5 fix)             #
        # DecisionEngine.evaluate() is the ONLY place that emits             #
        # "execute" or "reject". EngineRunner NEVER returns "Approved".      #
        # ------------------------------------------------------------------ #
        selected = gate_result.get("selected") or {}   # a refused vote carries no selection
        p_win = _safe_float(
            engine_results.get("ema_momentum_kernel", {}).get("score"), neutral_score()
        )
        zone_gate_ctx = {
            # Legacy DecisionEngine `valid` means zone eligibility, including
            # existing overrides; it does not mean computation succeeded.
            "valid": zone_result["passed"],
            "score": _safe_float(zone_result.get("score"), 0.0),
        }
        # F-048 RESOLVED 2026-07-24 — RR ownership split, DecisionEngine is semantic-only:
        #   A — CandleCommitment polarity score feeds FusionEngine averaging (weight_candle_commitment), upstream of here.
        #   C — DecisionEngine has NO economic RR gate anymore, so it reads no rr/rr_semantic here.
        #   D — True RR is enforced by UltronRiskGate after SL/TP (live_engine_hook).
        #   B — rr_fusion stays off unless explicitly enabled (shadow/inert by default).
        # candle_polarity retained on the ctx for the collector audit record ONLY (non-decision);
        # the former "rr"/"rr_semantic" shim keys are gone — nothing consumes them now.
        _polarity = _safe_float(
            engine_results.get("candle_commitment", {}).get("candle_polarity"),
            _safe_float(engine_results.get("candle_commitment", {}).get("score"), 0.0),
        )
        fusion_ctx = {
            "candle_polarity": _polarity,   # audit only — not read by DecisionEngine
            "weak_component": max(
                0.0,
                1.0 - _safe_float(fusion_result.get("final_score"), 0.0),
            ),
        }

        # Inject adaptive thresholds into config — DecisionEngine reads from config
        adaptive_thresholds = self._acceptance.get_thresholds()
        effective_config = {**self.config, **adaptive_thresholds}

        decision_result = self.decision.evaluate(
            score=final_score,
            p_win=p_win,
            feature_cluster_similarity=zone_gate_ctx,
            fusion=fusion_ctx,
            config=effective_config,
        )
        # Attach routing metadata (read-only — does NOT change the decision)
        decision_result["regime"] = regime
        decision_result["selected_engine"] = selected.get("engine")
        # Direction is the candidate's (CRT thesis) direction; the vote's own is information only.
        decision_result["selected_direction"] = _dir_raw
        decision_result["regime_vote"] = _regime_vote_record(gate_result, selected, _dir_raw)
        decision_result["approved_by"] = "crt_thesis"
        decision_result["dual_score"] = _safe_float(selected.get("score"), 0.0)
        decision_result["gate_reason"] = gate_result.get("reason", "")
        decision_result["final_score"] = final_score
        decision_result["reject_stage"] = (
            "decision" if str(decision_result.get("decision", "")).lower() == "reject" else "none"
        )

        # ------------------------------------------------------------------ #
        # Step 8: Log full record                                             #
        # ------------------------------------------------------------------ #
        self.collector.log({
            "adapter": adapter_result,
            "engines": engine_results,
            "fusion": fusion_result,
            "dual_engines": dual_results,
            "gate": gate_result,
            "final_score": final_score,
            "regime_vote": decision_result["regime_vote"],
            "decision": decision_result.get("decision", "UNKNOWN"),
            "reason": decision_result.get("reason", ""),
            "reject_stage": decision_result.get("reject_stage", "none"),
            "missing_engines": [],
            "features": input_data,
            "pnl": actual_pnl,
        })

        # Update adaptive controllers (per-bar, stateful per session)
        accepted = str(decision_result.get("decision", "")).lower() == "execute"
        self._acceptance.update_metrics(
            engine_scores={
                name: float((result or {}).get("score", 0.0))
                for name, result in engine_results.items()
            },
            fusion_score=final_score,
            accepted=accepted,
        )
        self._acceptance.adjust_thresholds()
        self._convergence.record_outcome(accepted)

        # Finalize audit (no-op when debug_mode=False)
        self._audit.finalize(
            decision=str(decision_result.get("decision", "UNKNOWN")),
            reason=str(decision_result.get("reason", "")),
        )
        self._audit.flush()

        # M2 — FEATURE_SNAPSHOT on decision bars (one per scored decision; same cadence
        # as DECISION_SNAPSHOT below). Curated, not per-bar: this point is reached only
        # after fusion + decision, so the feature vector is complete and was scored.
        # Observation-only; never feeds a decision.
        _emit_enveloped_jsonl(
            "FEATURE_SNAPSHOT",
            str(input_data.get("instrument", "")),
            {
                "decision": str(decision_result.get("decision", "")),
                "regime":   current_regime,
                "features": dict(input_data),
            },
            _FEATURE_SNAPSHOT_LOG,
        )

        # ── Fire-and-forget: emit decision snapshot to async CognitiveBus ─────
        # Executes AFTER all decision logic is complete. Non-blocking.
        # Drops silently on queue full. cognitive key is NOT in return dict.
        if getattr(self, "_cognitive_bus", None) is not None:
            try:
                import uuid as _uuid  # noqa
                import time as _t      # noqa
                from cognitive.cognitive_bus import DecisionSnapshot as _DS  # noqa
                from events.event_fabric import make_event_envelope, EventType  # noqa
                _did = _uuid.uuid4().hex[:8]
                _env = make_event_envelope(
                    event_type = EventType.DECISION_SNAPSHOT,
                    instrument = str(input_data.get("instrument", "")),
                    source     = "EngineRunner",
                    payload    = {
                        "decision_id": _did,
                        "decision":    str(decision_result.get("decision", "")),
                        "score":       round(float(decision_result.get("final_score", 0.0)), 4),
                        "cluster_id":  int(
                            engine_results.get("feature_cluster_similarity", {}).get("cluster_id", -1)
                            if isinstance(engine_results.get("feature_cluster_similarity"), dict) else -1
                        ),
                    },
                )
                _zone_r = engine_results.get("feature_cluster_similarity") or {}
                _gauss_r = engine_results.get("ema_momentum_kernel") or {}
                _polarity_r   = engine_results.get("candle_commitment") or {}
                self._cognitive_bus.emit(_DS(
                    decision_id     = _did,
                    event_id        = _env["event_id"],
                    generation      = _env["generation"],
                    timestamp       = _env["timestamp"],
                    instrument      = str(input_data.get("instrument", "")),
                    schema_hash     = _env["schema_hash"],
                    features        = dict(input_data),
                    zone_result     = dict(_zone_r) if isinstance(_zone_r, dict) else {},
                    gaussian_result = dict(_gauss_r) if isinstance(_gauss_r, dict) else {},
                    candle_polarity_result       = dict(_polarity_r)   if isinstance(_polarity_r, dict) else {},
                    fusion_result   = dict(fusion_result) if isinstance(fusion_result, dict) else {},
                    decision        = str(decision_result.get("decision", "")),
                    cluster_id      = int(
                        _zone_r.get("cluster_id", -1) if isinstance(_zone_r, dict) else -1
                    ),
                ))
            except Exception:
                pass  # cognitive bus emit never blocks or raises

        return decision_result
