"""
╔═══════════════════════════════════════════════════════════════════════╗
║         CRT ENGINE — BACKTESTING HARNESS v2.0                        ║
║         Candle-by-candle replay | Zero lookahead | Multi-instrument   ║
║                                                                       ║
║  v2 Patches — Jarvis Audit Gaps:                                      ║
║    [G1] Slippage model  — random(0, 0.1×ATR) on entry/exit           ║
║    [G2] Spread in PnL   — spread cost deducted from every trade      ║
║    [G3] Capital curve   — equity curve + compounded drawdown         ║
║    [G4] Session gap reset — time-gap detector force-resets engine    ║
║    [G5] Trade distribution — clustering, regime, streak analysis     ║
╚═══════════════════════════════════════════════════════════════════════╝

Usage:
    python backtest_v2.py --csv data/EURUSD_M15.csv --instrument EURUSD
    python backtest_v2.py --csv data/ --instrument ALL --output results/
    python backtest_v2.py --csv data/EURUSD_M15.csv --capital 100000 --risk-pct 0.01
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import math
import os
import random
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # top-level so tests can monkeypatch backtest_v2.pd
from config_layer.setup import ENTRY_SEMANTICS, CONFIRMED_ENTRY_SEMANTICS, validate_construction_route
from config_layer.crt_transition_timing import CRTTransitionTiming

from core.position_sizing import (
    NetTargetPolicy,
    REASON_NET_TARGET_UNPRICED,
    REASON_SIZE_BELOW_MIN_LOT,
    evaluate_net_target,
    has_instrument_spec,
    instrument_spec,
    legacy_oz_size_units,
    size_trade_lots,
    require_fixed_account_budget,
    require_tp2_final,
    tp1_fraction_from_execution_planner,
    usd_quote_pnl_inr,
)
from features.feature_schema import CANONICAL_FEATURES
from data_ingestion.ohlcv_schema import (
    DatasetIntegrityError,
    FeatureAlignmentError,
    OHLCV_DATE_FORMATS,
    OHLCV_HEADER_ALIASES,
    OHLCV_TIMESTAMP_SINGLE_ALIASES,
    OHLCV_TIMESTAMP_SPLIT_ALIASES,
    parse_ohlcv_timestamp,
    require_ohlcv_columns,
    require_unique_ohlcv_headers,
    resolve_ohlcv_column_indices,
    validate_ohlcv_row,
)
from data_ingestion.dataset_registry import (
    DatasetAdmissionError,
    admit_csv_path,
    load_bound_datasets,
)
from data_ingestion.xauusd_phase1_candidate import Phase1CandidateError
from data_ingestion.corpus_gate import admit_corpus
from data_ingestion.dataset_integrity import (
    DatasetDecision,
    _TF_MINUTES,
    _parse_symbol_tf,
    validate_dataset,
    validate_universe,
)
from utils.console_safe import SafeStreamHandler, safe_print

# Top-level class references so tests can monkeypatch backtest_v2.FeaturePipeline etc.
try:
    from features.feature_pipeline import FeaturePipeline
except Exception:
    FeaturePipeline = None  # type: ignore[assignment,misc]

try:
    from bitnet.bitnet_inference import BitNetModel
except Exception:
    BitNetModel = None  # type: ignore[assignment,misc]

try:
    from core.engine_runner import EngineRunner
except Exception:
    EngineRunner = None  # type: ignore[assignment,misc]


from config_layer.crt_engine_v2 import (
    Candle, CRTConfig, CRTEngine, CRTState, Direction,
    EngineState, Range, Trade, state_risk_score,
)
from config_layer.production_config import PROD_VERSION, get_prod_section, load_prod_config_from_registry
from config_layer.config_builder import ConfigBuilder
from config_layer.strict_config import tunables as _strict_tunables
from runtime.parent_crt_feed import ParentCRTFeed
# The shared CRT bar driver (engine-state path shared with the live rail's shadow engine).
# HTFBuilder / GapDetector live there now and are re-exported from here for existing importers.
from runtime.crt_bar_driver import (  # noqa: F401  (HTFBuilder/GapDetector re-exported)
    CRTBarDriver, GapDetector, HTFBuilder, SessionLabeler,
    INIT as CRT_INIT, WARMUP as CRT_WARMUP,
)

# ─────────────────────────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────────────────────────

for _noisy in [
    "CRT.RangeDetector", "CRT.StateMachine", "CRT.UltronRisk",
    "CRT.Execution", "CRT.Reset", "CRT.EventLog", "CRT.Orchestrator",
]:
    logging.getLogger(_noisy).setLevel(logging.WARNING)

bt_log = logging.getLogger("CRT.Backtest")
bt_log.setLevel(logging.DEBUG)
if not bt_log.handlers:
    _h = SafeStreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s [BT] %(message)s", "%H:%M:%S"))
    bt_log.addHandler(_h)
# ── Persistent file handler so diagnostics survive subprocess stdout swallowing ──
try:
    import pathlib as _pl
    _bt_log_dir = _pl.Path(__file__).resolve().parent.parent.parent / "logs"
    _bt_log_dir.mkdir(parents=True, exist_ok=True)
    _bt_fh = logging.FileHandler(_bt_log_dir / "backtest_debug.log", encoding="utf-8", mode="a")
    _bt_fh.setLevel(logging.DEBUG)
    _bt_fh.setFormatter(logging.Formatter(
        "%(asctime)s [BT] [%(levelname)s] %(message)s", "%Y-%m-%dT%H:%M:%S"
    ))
    bt_log.addHandler(_bt_fh)
except Exception:
    pass  # never block startup


# ─────────────────────────────────────────────────────────────────
# ROI / RETURNS TELEMETRY — additive, measure-only (never gated)
# ─────────────────────────────────────────────────────────────────
_ROI_DEFAULTS = {
    "profit_factor_inf_sentinel": 999.0,   # PF when there are no losing trades
}

# Config-first (2026-10-21): telemetry / logging / probe numbers that were bare literals in this module.
# Top-level `backtest_telemetry` production-config section; a missing key raises.
_BT_TELEMETRY_KEYS = (
    "bar_minutes", "git_probe_timeout_s", "progress_log_every", "engine_reject_log_limit",
    "rolling_win_rate_window", "corr_min_trades", "top_n_win_contribution",
    "gap_reset_modal_min_share", "toy_signal_threshold", "default_pip_size",
)
_BT_TELEMETRY = _strict_tunables("backtest_telemetry", _BT_TELEMETRY_KEYS, consumer="backtest_v2")


# ─────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────

def _require_bt_cfg(cfg: dict, key: str, section: str) -> object:
    """Strict CONFIG accessor — raises if absent (T-22, CLAUDE.md Section 6.5: no silent
    config defaults). Sibling of core.engine_runner._cfg_require and the other per-module
    `_require` helpers; kept local to match the repo's established per-module convention."""
    if not isinstance(cfg, dict) or key not in cfg:
        raise KeyError(
            f"Required config key '{key}' missing from section '{section}'. "
            "Add it to the active production config (no silent config defaults)."
        )
    return cfg[key]


# ─────────────────────────────────────────────────────────────────
# COST-MODEL IDENTITY (CH-cost-model-identity-stamp, TRACE_OBSERVATION_JOIN)
# ─────────────────────────────────────────────────────────────────
# The production backtest charges cost via two G1/G2 knobs (spread via
# simulated_spread_pct, slippage via slippage_atr_fraction) plus the symmetric
# pip grid. These constants stamp every trade record / summary with WHICH cost
# surface and WHICH R-denominator produced pnl_rr_*. Pure additive metadata —
# no PnL math changes.
#
# Decisions (impact manifest CH-cost-model-identity-stamp):
#   * pip_size belongs to risk_denominator_id, NOT the cost hash.
#   * ids are versioned; a denominator formula change emits a NEW id.
#   * backtest_zero_cost is reserve-only and NEVER generated.
#   * derivation is single-valued: with the knobs present, cost_model_id is
#     always BACKTEST_COST_MODEL_ID (a zero-cost config merely yields a distinct
#     params hash, because the knobs are still false/0 inside the hash).
#   * reads are STRICT (cfg[k]) — a missing knob raises KeyError, never a silent
#     .get default. `_cost_params_hash` is a pure function over parsed knobs.
BACKTEST_COST_MODEL_ID = "backtest_g1g2_v2"                  # the G1/G2 surface
BACKTEST_COST_MODEL_ID_ZERO_RESERVED = "backtest_zero_cost"  # reserved, never generated
BACKTEST_RISK_DENOM_ID = "entry_fill_to_sl__v1"              # = |entry_fill - sl|/pip_size

# [CH-measurement-basis-declaration] the two remaining definitional constants of the
# spine's own basis (identity.tokens.WALK_KERNELS / governance.measurement_basis.
# REFERENCE_LEVELS / FILL_MODEL_IDS members — never re-declared here, only referenced
# by their existing string identity). tie_break is NOT a constant — it is resolved per
# run from CRTEngine.intrabar_exits (see TradeJournal.__init__) because the env-var
# override can silently disagree with config.
BACKTEST_WALK_KERNEL = "backtest_ledger"
BACKTEST_REFERENCE_LEVEL = "displacement_extreme"  # anchors to state.displacement_candle
# [K23 F3] reference_level is per-run once sl_anchor is selectable: the legacy value above
# stays the default; "sweep_extreme" anchors to state.sweep_event.candle's wick extreme.
# Literal strings are members of governance.measurement_basis.REFERENCE_LEVELS.
SL_ANCHOR_REFERENCE_LEVEL = {
    "displacement":  BACKTEST_REFERENCE_LEVEL,
    "sweep_extreme": "sweep_extreme",
}
ENGINE_FILL_MODEL_ID = "engine_intrabar"

# ── Cost basis (backtest.cost_basis, 2026-10-29) ─────────────────────────────
# "simulated": the legacy G1/G2 knobs above (percentage spread + random ATR slippage, no
#   commission, no tax) — kept byte-identical for configs without a measured cost block.
# "measured_component": the ledger books fills from the SAME measured cost authority the
#   min-net-target admission uses (instrument_specs.<SYM>.round_trip_cost via
#   execution.primitives.costs.ComponentCostModel), commission included, exit cost by order type, and
#   tax_rate_on_profit deducted from each winning trade's INR result — so a TP2 trade's
#   booked net equals its admission estimate.
COST_BASIS_SIMULATED = "simulated"
COST_BASIS_MEASURED = "measured_component"
COST_BASES = (COST_BASIS_SIMULATED, COST_BASIS_MEASURED)
# Tax basis (capital_management.tax_basis, user 2026-11-02 "Tax net profit"):
# "per_winning_trade" (legacy): tax_rate_on_profit off each winning trade, losses never offset.
# "net_profit_india_fy": tax on the NET profit of each Indian financial year (1 Apr - 31 Mar,
#   IST close date); each trade books the change in that year's tax due, so a loss after a win
#   credits tax back and the year's total equals rate * max(year net, 0). The per-trade
#   min-net-target admission (core.position_sizing) is unchanged by this switch.
TAX_BASIS_PER_WINNING_TRADE = "per_winning_trade"
TAX_BASIS_NET_PROFIT_INDIA_FY = "net_profit_india_fy"
TAX_BASES = (TAX_BASIS_PER_WINNING_TRADE, TAX_BASIS_NET_PROFIT_INDIA_FY)
_IST_OFFSET = timedelta(hours=5, minutes=30)


def ledger_tax_basis(capital_management: dict, *, consumer: str) -> str:
    """Strict read of capital_management.tax_basis (no default; must be one of TAX_BASES)."""
    from config_layer.strict_config import ConfigKeyMissingError
    if "tax_basis" not in capital_management:
        raise ConfigKeyMissingError(["tax_basis"], section="capital_management", consumer=consumer)
    basis = capital_management["tax_basis"]
    if basis not in TAX_BASES:
        raise ValueError(f"{consumer}: capital_management.tax_basis must be one of {TAX_BASES}, got {basis!r}")
    return basis


def india_financial_year(closed_at: datetime) -> int:
    """Start year of the Indian financial year (1 Apr - 31 Mar) holding a UTC close time, dated in IST."""
    if closed_at.tzinfo is not None:
        closed_at = closed_at.astimezone(timezone.utc).replace(tzinfo=None)
    local = closed_at + _IST_OFFSET
    return local.year if local.month >= 4 else local.year - 1
BACKTEST_COST_MODEL_ID_COMPONENT = "backtest_component_v1"
# Booked-vs-admission tolerance: one paisa (float noise only; any real cost difference is larger).
RECONCILIATION_TOLERANCE_INR = 0.01

# Every ledger exit reason -> the order type that closed it (fail closed on an unknown one).
# Targets are limit orders, stop-loss touches stop orders, every close-priced exit a market order.
_EXIT_ORDER_BY_REASON = {
    "TP1": "limit", "TP2": "limit", "TP1_TP2": "limit",
    "STOPPED": "stop", "TP1_BE_STOP": "stop",
    "STOPPED_STRUCTURAL": "market", "TP1_STRUCTURAL_STOP": "market",
    "TIMEOUT": "market", "TP1_TIMEOUT": "market",
    "UNCONFIRMED": "market", "TP1_UNCONFIRMED": "market",
    "RESET_CLOSE": "market", "TP1_BE_RESET": "market",
    "GAP_RESET_CLOSE": "market", "BACKTEST_END": "market",
}


def exit_order_for_reason(exit_reason: str) -> str:
    """Order type (limit / stop / market) that closed a trade with this ledger reason."""
    try:
        return _EXIT_ORDER_BY_REASON[exit_reason]
    except KeyError:
        raise ValueError(
            f"exit reason {exit_reason!r} has no declared order type; add it to "
            "_EXIT_ORDER_BY_REASON rather than pricing it as a free exit"
        ) from None


def _component_cost_params_hash(round_trip_cost: dict, tax_rate: float,
                                tax_basis: str = TAX_BASIS_PER_WINNING_TRADE) -> str:
    """Identity of the measured cost block + tax rate (+ tax basis) a measured_component run booked with.
    The legacy per_winning_trade basis is left out of the payload so its existing hashes stay unchanged."""
    import hashlib
    body = {"round_trip_cost": round_trip_cost, "tax_rate_on_profit": float(tax_rate)}
    if tax_basis != TAX_BASIS_PER_WINNING_TRADE:
        body["tax_basis"] = tax_basis
    payload = json.dumps(body, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _cost_params_hash(slippage_enabled, slippage_atr_fraction,
                      slippage_seed, simulated_spread_pct) -> str:
    """Deterministic identity of the FOUR cost knobs actually in force.

    Deliberately EXCLUDES pip_size (it is the R-denominator grid, owned by
    risk_denominator_id — see the manifest decision). Pure function of the
    parsed knobs; 16-hex sha256. Callers must already have required the keys
    (from_prod_config _requires them), so a missing knob cannot reach here.
    """
    import hashlib
    payload = json.dumps({
        "slippage_enabled":      bool(slippage_enabled),
        "slippage_atr_fraction": float(slippage_atr_fraction),
        "slippage_seed":          int(slippage_seed),
        "simulated_spread_pct":  float(simulated_spread_pct),
    }, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass
class BacktestConfig:
    # ── HTF ──────────────────────────────────────────────────────
    htf_candles_per_range:   int

    # ── [G1] Slippage model ───────────────────────────────────────
    slippage_enabled:        bool
    slippage_atr_fraction:   float   # slip ~ uniform(0, N×ATR)
    slippage_seed:           int     # reproducible (set 0 for random)

    # ── [G2] Spread ───────────────────────────────────────────────
    simulated_spread_pct:    float

    # ── [G3] Capital curve ────────────────────────────────────────
    initial_capital:         float
    risk_pct_per_trade:      float
    use_compounding:         bool

    # ── [G4] Session gap reset ────────────────────────────────────
    gap_reset_enabled:       bool
    gap_reset_minutes:       int

    # ── Event log flush ───────────────────────────────────────────
    event_flush_every:       int

    # ── Warmup ────────────────────────────────────────────────────
    warmup_candles:          int

    # ── Instrument metadata (instance-specific, not from global config) ──────
    instrument:              str
    pip_size:                float

    # ── Engine config override (instance-specific) ────────────────
    crt_config: Optional[CRTConfig]   # None = load from the production registry (declared mode)

    # P2 F-057: allow ROUTER_BASE crt_config on product path (default refuse).
    # Use only for intentional router-profile experiments — not production claims.
    allow_router_crt_config: bool

    # ── Scorer mode ───────────────────────────────────────────────
    scorer_mode: str   # "calibrated" | "static"

    # ── Cost-model identity (CH-cost-model-identity-stamp) ─────────
    # Derived in from_prod_config; defaulted so direct constructions elsewhere stay valid.
    cost_model_id:           str
    cost_model_params_hash:  str
    # backtest.cost_basis (strict, 2026-10-29): COST_BASIS_SIMULATED | COST_BASIS_MEASURED.
    cost_basis:              str

    # ── Strategy Registry pin (instance-specific; §13.5/§8) ────────
    # Names WHICH StrategyPackage this run claims to execute (strategies.
    # strategy_registry). "" = unresolved — TradeProvenanceV1 falls back to
    # a live from_active_config() projection rather than leaving it blank.
    strategy_id: str

    # ── [G2 2026-09-10] HTF reset-clock basis ──────────────────────
    # "count" (default, byte-identical to pre-G2 behaviour) | "calendar" (config-gated,
    # PIT-clean H1/H4/D1 boundaries via features.calendar_periods.period_key — see
    # HTFBuilder). Read with a Python-level default rather than a strict required key: this
    # is a NEW optional instrumentation flag on ~20 production configs (most archived,
    # never to be edited per §6.2 rule 4), matching how this same module already reads the
    # optional `parent_crt` section elsewhere (try/except -> {} / `.get("enabled", False)`)
    # rather than the strict `_require()` treatment given to the pre-existing required keys
    # below. Not a silently-defaulted BEHAVIORAL VALUE in the F-018 sense — "count" is not a
    # guessed number standing in for a missing mandatory section, it is the documented,
    # unchanged legacy behaviour every config already exhibits today.
    htf_clock_basis: str
    # [K23 F4] Optional like htf_clock_basis: False = legacy (an HTF window flip resets SWEEP;
    # EXPANSION/RETEST are always exempt). True = SWEEP is exempt too. The documented,
    # unchanged legacy behaviour is the default, so no existing config changes.
    htf_reset_exempt_sweep: bool
    # CH-displacement-htf-exempt-v1: True = an HTF window flip does not reset DISPLACEMENT;
    # the retrace and extension resets still apply. Strictly required, declared in the config.
    htf_reset_exempt_displacement: bool
    # [K23 F3] Optional: "displacement" = legacy SL anchor; "sweep_extreme" = swept wick extreme
    # -/+ crt sl_atr_buffer*atr. Default legacy, so no existing config changes.
    sl_anchor: str
    # [K23 F2] Optional: "broker_static" = legacy (crt_engine.session_windows compared to the
    # candle's broker-time clock); "exchange_local" = each session defined in its OWN exchange
    # zone and resolved per date (features.broker_clock.exchange_sessions_at), which requires
    # `exchange_session_windows`. MT5-sourced corpora only. Default legacy, so no config changes.
    session_window_basis: str
    exchange_session_windows: Optional[dict]   # None unless session_window_basis=exchange_local
    # [STORY-83.11 §3.2 key 2] Optional, from the NEW `setup` section (not `backtest` — §10 Q1
    # Option A). "fixed_r" = legacy R-multiple TP1/TP2. "structural_tp2" = TP2 is the opposite
    # side of the active range; TP1 unchanged. Default legacy, so no existing config changes.
    target_policy: str
    # [STORY-83.11 §3.2 key 3] Optional, `setup` section. None = no time-stop = today. An int
    # N >= 1 closes a still-open trade no later than bar open_candle_index + N (§6, §10 Q3).
    trade_ttl_candles: Optional[int]   # None = declared "no time-stop"
    # [STORY-83.11 §3.2 key 4] Optional, `setup` section. "engine" (default) = today. "resolver"
    # (mode C, §5) is declared+validated but CRTEngine raises NotImplementedError at
    # construction if it is actually requested -- see crt_engine_v2.py's CRTEngine.__init__.
    decider: str
    construction_route: str
    # Entry-chain keys (2026-10-01), `setup` section. `entry_semantics`: "approval_bar_legacy"
    # (today) | "resting_order" (order fills at the retest close; soft-conf bars are walked).
    # `retest_stop_guard`: when true, an EXPANSION whose close breaches the would-be stop ends.
    entry_semantics: str
    retest_stop_guard: bool
    # execution_planner.partial_tp_breakeven_enabled (user 2026-10-29): False = no TP1 partial,
    # the whole position exits at TP2 or the stop. Fed to the engine's ExecutionEngine.
    tp1_partial: bool
    # EPIC-84 STORY-84.4: declared in backtest.timeframe (was a getattr fallback to "M15").
    timeframe: str
    crt_transition_timing: Optional[CRTTransitionTiming] = None
    entry_origin_margin_min: Optional[float] = None   # S-2; None = off (see ExecutionEngine)
    # Optional backtest.sweep_close_through_reset (2026-12-21): end a SWEEP whose bar closes beyond
    # the swept wick (CR-SWEEP-CLOSE-THROUGH). Absent = False = every existing version unchanged.
    sweep_close_through_reset: bool = False
    # Optional backtest.reset_range_from_closed_parent (2026-12-25): a reset rebuilds the sweep range
    # from the last closed calendar HTF candle, as on the chart. Absent = False = every version unchanged.
    reset_range_from_closed_parent: bool = False

    @classmethod
    def from_prod_config(
        cls,
        instrument: str,
        pip_size: float,
        crt_config: Optional[CRTConfig] = None,
        *,
        scorer_mode: str,
        allow_router_crt_config: bool,
        strategy_id: str,
    ) -> "BacktestConfig":
        """
        Build a BacktestConfig from the production JSON 'backtest' section.

        All numeric / bool fields are loaded from
        configs/production/v1_multi_2026_03.json under 'backtest'.
        Raises RuntimeError if the file or section is missing.
        Raises KeyError if any required key is absent.
        """
        import sys, os
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from config_layer.production_config import get_prod_section

        from config_layer.strict_config import require as _req, require_section as _req_section
        from config_layer.production_config import get_full_config_dict as _gfc

        cfg = get_prod_section("backtest")

        def _bt(key):
            return _req(cfg, key, section_name="backtest", consumer="BacktestConfig")

        if not instrument:
            raise ValueError("BacktestConfig: instrument must be a non-empty symbol (EPIC-84).")

        required_keys = (
            "htf_candles_per_range", "warmup_candles",
            "slippage_enabled", "slippage_atr_fraction", "slippage_seed",
            "simulated_spread_pct",
            "use_compounding",
            "gap_reset_enabled", "gap_reset_minutes",
            "event_flush_every",
        )
        missing = [k for k in required_keys if k not in cfg]
        if missing:
            raise KeyError(
                f"BacktestConfig: missing required keys in 'backtest' section: {missing}. "
                "Add them to configs/production/v1_multi_2026_03.json."
            )

        # [G2] optional, Python-level default — see the field's own docstring above.
        htf_clock_basis = str(_bt("htf_clock_basis"))
        if htf_clock_basis not in ("count", "calendar"):
            raise ValueError(
                f"BacktestConfig: backtest.htf_clock_basis={htf_clock_basis!r} is not "
                "one of ('count', 'calendar')."
            )

        # [K23 F4] optional bool, Python-level default False (legacy) — see the field's docstring.
        htf_reset_exempt_sweep = _bt("htf_reset_exempt_sweep")
        if not isinstance(htf_reset_exempt_sweep, bool):
            raise ValueError(
                f"BacktestConfig: backtest.htf_reset_exempt_sweep={htf_reset_exempt_sweep!r} "
                "must be a JSON boolean."
            )
        htf_reset_exempt_displacement = _bt("htf_reset_exempt_displacement")
        if not isinstance(htf_reset_exempt_displacement, bool):
            raise ValueError(
                f"BacktestConfig: backtest.htf_reset_exempt_displacement={htf_reset_exempt_displacement!r} "
                "must be a JSON boolean."
            )
        # [K23 F3] optional str, Python-level default "displacement" (legacy).
        sl_anchor = _bt("sl_anchor")
        if sl_anchor not in ("displacement", "sweep_extreme"):
            raise ValueError(
                f"BacktestConfig: backtest.sl_anchor={sl_anchor!r} must be "
                "'displacement' or 'sweep_extreme'."
            )
        # [K23 F2] optional str, Python-level default "broker_static" (legacy).
        session_window_basis = _bt("session_window_basis")
        if session_window_basis not in ("broker_static", "exchange_local"):
            raise ValueError(
                f"BacktestConfig: backtest.session_window_basis={session_window_basis!r} must be "
                "'broker_static' or 'exchange_local'."
            )
        exchange_session_windows = None
        if session_window_basis == "exchange_local":
            if "exchange_session_windows" not in cfg:
                raise KeyError(
                    "BacktestConfig: session_window_basis='exchange_local' requires "
                    "backtest.exchange_session_windows (no default hours are guessed)."
                )
            from features.broker_clock import parse_exchange_session_windows
            parse_exchange_session_windows(cfg["exchange_session_windows"])  # fail at LOAD
            exchange_session_windows = dict(cfg["exchange_session_windows"])

        # [STORY-83.11 §3.2 keys 2-3] Optional `setup` section (§10 Q1 Option A — NOT `backtest`).
        # Absent entirely = both new keys at default (config_layer.setup.Setup shares this exact
        # validation, kept independently here so BacktestConfig.from_prod_config needs no
        # cross-module dependency, matching every other read in this function).
        # EPIC-84: the `setup` section and its keys are REQUIRED (no legacy defaults).
        setup_cfg = _req_section(_gfc(), "setup", consumer="BacktestConfig")

        def _setup(key):
            return _req(setup_cfg, key, section_name="setup", consumer="BacktestConfig")
        target_policy = _setup("target_policy")
        if target_policy not in ("fixed_r", "structural_tp2"):
            raise ValueError(
                f"BacktestConfig: setup.target_policy={target_policy!r} must be "
                "'fixed_r' or 'structural_tp2'."
            )
        trade_ttl_candles = _setup("trade_ttl_candles")
        if trade_ttl_candles is not None and (
            not isinstance(trade_ttl_candles, int)
            or isinstance(trade_ttl_candles, bool)
            or trade_ttl_candles < 1
        ):
            raise ValueError(
                "BacktestConfig: setup.trade_ttl_candles must be an int >= 1 or null, got "
                f"{trade_ttl_candles!r}."
            )
        decider = _setup("decider")
        if decider not in ("engine", "resolver"):
            raise ValueError(f"BacktestConfig: setup.decider={decider!r} must be 'engine' or 'resolver'.")
        # Account rules (user 2026-10-21): capital and stop budget come from the selected
        # account (capital_management.active_account), not backtest.initial_capital /
        # backtest.risk_pct_per_trade. SL_max / K = per_trade_investment_pct x max_sl_fraction_of_trade.
        from core.position_sizing import AccountRules as _AccountRules
        _account = _AccountRules.from_capital_management(
            get_prod_section("capital_management"), consumer="BacktestConfig")
        entry_semantics = _setup("entry_semantics")
        if entry_semantics not in ENTRY_SEMANTICS:
            raise ValueError(
                f"BacktestConfig: setup.entry_semantics={entry_semantics!r} must be "
                f"one of {ENTRY_SEMANTICS}."
            )
        construction_route = validate_construction_route(
            _setup("construction_route"), decider, entry_semantics)
        retest_stop_guard = _setup("retest_stop_guard")
        if not isinstance(retest_stop_guard, bool):
            raise ValueError(
                f"BacktestConfig: setup.retest_stop_guard must be a JSON boolean, got {retest_stop_guard!r}."
            )
        tp1_partial = require_tp2_final(get_prod_section("execution_planner"),
                                        consumer="BacktestConfig")
        cost_basis = _bt("cost_basis")
        if cost_basis not in COST_BASES:
            raise ValueError(f"BacktestConfig: backtest.cost_basis must be one of {COST_BASES}, "
                             f"got {cost_basis!r}.")
        if cost_basis == COST_BASIS_MEASURED:
            # The cost block is REQUIRED where the ledger is built (BacktestRunner.run, fails
            # closed there); here an instrument without one only gets an UNDECLARED identity,
            # so config resolution for other instruments still works.
            _spec = (get_prod_section("instrument_specs") or {}).get(instrument)
            _rtc = _spec.get("round_trip_cost") if isinstance(_spec, dict) else None
            _tax = _req(get_prod_section("capital_management"), "tax_rate_on_profit",
                        section_name="capital_management", consumer="BacktestConfig")
            _cost_model_id = BACKTEST_COST_MODEL_ID_COMPONENT
            _cost_hash = (_component_cost_params_hash(
                              dict(_rtc), float(_tax),
                              ledger_tax_basis(get_prod_section("capital_management"),
                                               consumer="BacktestConfig"))
                          if isinstance(_rtc, dict) else "UNDECLARED")
        else:
            _cost_model_id = BACKTEST_COST_MODEL_ID
            _cost_hash = _cost_params_hash(
                bool(cfg["slippage_enabled"]),
                float(cfg["slippage_atr_fraction"]),
                int(cfg["slippage_seed"]),
                float(cfg["simulated_spread_pct"]),
            )

        # S-2 (user-approved flag): optional minimum entry margin to the structural-exit level;
        # absent = None = no refusal, so every existing version is unchanged.
        entry_origin_margin_min = cfg.get("entry_origin_margin_min")
        if entry_origin_margin_min is not None:
            if (isinstance(entry_origin_margin_min, bool)
                    or not isinstance(entry_origin_margin_min, (int, float))
                    or not math.isfinite(entry_origin_margin_min)):
                raise ValueError("backtest.entry_origin_margin_min must be a finite number or absent")
            entry_origin_margin_min = float(entry_origin_margin_min)
        sweep_close_through_reset = cfg.get("sweep_close_through_reset", False)
        if not isinstance(sweep_close_through_reset, bool):
            raise ValueError("backtest.sweep_close_through_reset must be a JSON boolean or absent")
        reset_range_from_closed_parent = cfg.get("reset_range_from_closed_parent", False)
        if not isinstance(reset_range_from_closed_parent, bool):
            raise ValueError("backtest.reset_range_from_closed_parent must be a JSON boolean or absent")

        crt_transition_timing = CRTTransitionTiming.from_config(cfg.get("crt_transition_timing"))
        if crt_transition_timing is not None and (
            construction_route != "shared_native" or entry_semantics != "approval_bar_close"
            or str(_bt("timeframe")) != "M15"
        ):
            raise ValueError("CRT transition timing requires shared_native, approval_bar_close and M15")

        return cls(
            htf_candles_per_range = int(cfg["htf_candles_per_range"]),
            warmup_candles        = int(cfg["warmup_candles"]),
            slippage_enabled      = bool(cfg["slippage_enabled"]),
            slippage_atr_fraction = float(cfg["slippage_atr_fraction"]),
            slippage_seed         = int(cfg["slippage_seed"]),
            simulated_spread_pct  = float(cfg["simulated_spread_pct"]),
            cost_model_id         = _cost_model_id,
            cost_model_params_hash = _cost_hash,
            cost_basis            = cost_basis,
            initial_capital       = _account.capital_inr,
            risk_pct_per_trade    = _account.max_sl_fraction_of_capital,
            # Fixed ₹3,000 (user 2026-10-29): budget and target never follow the balance.
            use_compounding       = require_fixed_account_budget(cfg["use_compounding"],
                                                                 consumer="BacktestConfig"),
            gap_reset_enabled     = bool(cfg["gap_reset_enabled"]),
            gap_reset_minutes     = int(cfg["gap_reset_minutes"]),
            event_flush_every     = int(cfg["event_flush_every"]),
            instrument            = instrument,
            pip_size              = pip_size,
            crt_config            = crt_config,
            htf_clock_basis       = htf_clock_basis,
            htf_reset_exempt_sweep = htf_reset_exempt_sweep,
            htf_reset_exempt_displacement = htf_reset_exempt_displacement,
            sl_anchor = sl_anchor,
            session_window_basis = session_window_basis,
            exchange_session_windows = exchange_session_windows,
            target_policy = target_policy,
            trade_ttl_candles = trade_ttl_candles,
            decider = decider,
            construction_route = construction_route,
            entry_semantics = entry_semantics,
            retest_stop_guard = retest_stop_guard,
            tp1_partial = tp1_partial,
            timeframe = str(_bt("timeframe")),
            crt_transition_timing = crt_transition_timing,
            entry_origin_margin_min = entry_origin_margin_min,
            sweep_close_through_reset = sweep_close_through_reset,
            reset_range_from_closed_parent = reset_range_from_closed_parent,
            scorer_mode = scorer_mode,
            allow_router_crt_config = bool(allow_router_crt_config),
            strategy_id = strategy_id,
        )


# ─────────────────────────────────────────────────────────────────
# DATA STRUCTURES
# ─────────────────────────────────────────────────────────────────

@dataclass
class TradePathStats:
    """[Metrics V2 — Layer A] Raw per-trade PATH observations (within-trade).

    MFE/MAE are entry-relative price excursions tracked over bars strictly AFTER
    entry (including the exit bar), updated from each streaming bar's high/low —
    deliberately identical to `execution.primitives.forward_walk` so that the
    frozen forward_walk is the verifying ORACLE for this hot-loop tracking.

    OBSERVATION-ONLY: nothing here feeds the exit/SL/TP decision. Derived fields
    (capture / giveback / efficiency) are filled once at close from the realized
    RAW move (same entry_raw basis as MFE). Kept on its own dataclass (decision 5)
    so TradeRecord — the hot-loop object — does not become a field dump.
    """
    # ── observed during the trade (raw, entry-relative; price units) ──
    mfe_price:      float = 0.0   # max favorable excursion vs entry_raw (>= 0)
    mae_price:      float = 0.0   # max adverse excursion  vs entry_raw (<= 0)
    bars_to_peak:   int   = 0     # 1-based post-entry bar at which MFE was set
    bars_to_trough: int   = 0     # 1-based post-entry bar at which MAE was set
    bars_observed:  int   = 0     # post-entry bars seen (duration sanity check)
    # ── derived at close (raw basis: same entry_raw the MFE uses) ──
    mfe_rr:             float = 0.0
    mae_rr:             float = 0.0   # <= 0
    capture_ratio:      Optional[float] = None  # realized_raw / mfe  (None if mfe<=0)
    giveback:           Optional[float] = None  # (mfe - realized_raw)/mfe (None if mfe<=0)
    time_efficiency:    Optional[float] = None  # bars_to_peak / duration  (None if dur<=0)
    adverse_efficiency: Optional[float] = None  # |mae_rr| / mfe_rr (None if mfe_rr<=0)

    def to_dict(self) -> dict:
        return {
            "mfe_price":      round(self.mfe_price, 8),
            "mae_price":      round(self.mae_price, 8),
            "bars_to_peak":   self.bars_to_peak,
            "bars_to_trough": self.bars_to_trough,
            "bars_observed":  self.bars_observed,
            "mfe_rr":         round(self.mfe_rr, 6),
            "mae_rr":         round(self.mae_rr, 6),
            "capture_ratio":      None if self.capture_ratio is None else round(self.capture_ratio, 6),
            "giveback":           None if self.giveback is None else round(self.giveback, 6),
            "time_efficiency":    None if self.time_efficiency is None else round(self.time_efficiency, 6),
            "adverse_efficiency": None if self.adverse_efficiency is None else round(self.adverse_efficiency, 6),
        }


@dataclass
class TradeRecord:
    trade_id:          str
    instrument:        str
    direction:         str
    # Raw engine prices (no costs)
    entry_price_raw:   float
    sl_price:          float
    tp1_price:         float
    tp2_price:         float
    # [G1+G2] Realistic fill prices
    entry_price_fill:  float = 0.0   # entry + slippage + spread
    exit_price_fill:   float = 0.0   # exit - spread
    exit_reason:       str   = "OPEN"
    opened_at:         Optional[datetime] = None
    closed_at:         Optional[datetime] = None
    candle_open:       int   = 0
    candle_close:      int   = 0
    # PnL variants
    pnl_pips_raw:      float = 0.0   # without costs (v1 figure)
    pnl_pips_net:      float = 0.0   # after slippage + spread
    pnl_rr_raw:        float = 0.0   # R-multiple on raw prices
    pnl_rr_net:        float = 0.0   # R-multiple on net prices (use this)
    plan_initial_risk: Optional[float] = field(default=None, kw_only=True)
    pnl_r_gross:       Optional[float] = field(default=None, kw_only=True)
    slippage_pips:     float = 0.0   # total slippage cost in pips
    spread_pips:       float = 0.0   # spread cost in pips
    # [G3] Capital curve fields
    capital_before:    float = 0.0
    capital_after:     float = 0.0
    position_size:     float = 0.0   # in base currency units
    # Metadata
    risk_score:        float = 0.0
    risk_pct:          float = 0.0
    state_path:        list  = field(default_factory=list)
    htf_id:            str   = ""
    session:           str   = ""
    # [G5] Distribution fields
    week_of_year:      int   = 0
    day_of_week:       int   = 0     # 0=Mon … 6=Sun
    hour_of_day:       int   = 0
    features: dict = field(default_factory=dict)
    # ── [Live Audit] Universe-B execution metrics from CRTEngine.get_live_metrics() ──
    # These are the exact indicator values present at the moment of entry — not
    # post-hoc batch features.  live_atr cross-checks SL/TP sizing; cached_*
    # fields are the decision inputs that passed UltronRiskEngine.approve().
    live_atr:               float = 0.0   # raw price-unit ATR used for SL/TP
    live_ema_fast:          float = 0.0   # Canonical FM-043 at entry (soft-confirmation momentum)
    live_ema_slow:          float = 0.0   # Canonical FM-044 at entry (soft-confirmation momentum)
    cached_retest_depth:    float = 0.0   # retrace depth at RETEST confirmation
    cached_body_ratio:      float = 0.0   # displacement candle body_ratio
    cached_disp_strength:   float = 0.0   # displacement / ATR ratio
    cached_session:         str   = ""    # session label recorded at RETEST
    cached_double_sweep:    bool  = False # double-sweep confirmed at RETEST
    # ── [BitNet adaptive threshold] score that led to this trade's approval ──
    # Populated from CRTEngine.state.bitnet_main_score at on_trade_opened time.
    # Used by BitNetThresholdAdapter to fit per-instrument per-regime thresholds
    # against (score, exit_reason) outcomes. Defaults preserve old-record loads.
    bitnet_score_at_entry:    float = 0.0
    bitnet_decision_at_entry: str   = ""   # "ACCEPT" | "REJECT" | "" (not evaluated)
    config_version:         str   = field(default_factory=lambda: PROD_VERSION)
    # ── [CH-cost-model-identity-stamp] ───────────────────────────────────
    # Cost/denominator identity on the trade record. Which cost model and which
    # R-denominator produced pnl_rr_net. Pure additive metadata; no PnL change.
    execution: Optional[dict] = None  # SEM-042 only; never fabricated for legacy
    cost_model_id:          str   = ""
    cost_model_params_hash: str   = ""
    risk_denominator_id:    str   = ""
    # ── [CH-measurement-basis-declaration] the remaining 3 axes of the declared
    # 5-axis measurement basis (governance.measurement_basis) — cost_model_id above
    # already covers one axis; these complete the set so a trades.csv row and a
    # labels.csv row can be mechanically compared (or mechanically refused) rather
    # than assumed comparable because both name the same bar. walk_kernel and
    # reference_level are definitional constants of THIS ledger (BACKTEST_WALK_KERNEL /
    # BACKTEST_REFERENCE_LEVEL below); tie_break is resolved PER RUN from the engine's
    # own `intrabar_exits` property (the env-var override can disagree with config, so
    # it must be read from what actually ran, never re-derived from config alone);
    # fill_model_id is likewise a definitional constant (the engine always resolves one
    # scalar trigger price per bar — ENGINE_FILL_MODEL_ID). sl_refloored is a per-row
    # DISCLOSURE, not part of the compare key: whether the [FIX-SL] floor below fired
    # on this specific row (it varies within one run's population).
    walk_kernel:            str   = ""
    reference_level:        str   = ""
    fill_model_id:          str   = ""
    tie_break:              str   = ""
    sl_refloored:           bool  = False
    # ── [Phase 3] Closed identity chain — additive identity joins --------------
    # candidate_id: the engine's CAND-{candle_index} lifecycle id (Option-A mint,
    #   carried on `action["candidate_id"]`), stamped at open → trades.csv.candidate_id.
    # execution_intent_id: the derived journal execution-intent uuid (TradeIdentityV1,
    #   alert_id = engine CRT trade_id, id = uuid4 hex). Never replaces trade_id.
    candidate_id:           str   = ""
    execution_intent_id:    str   = ""
    # ── [Phase D] Strategy memory fields ─────────────────────────────────────
    # Populated at trade close by BacktestRunner._on_trade_close().
    # winning_strategy_id: strategy that produced the top signal (from OrchestratorResult).
    # crt_path: compact CRT transition codes at decision time (["S","D","T","X"]).
    # pattern_hash: 16-char SHA-256 fingerprint for cluster-level expectancy lookup.
    winning_strategy_id: str       = ""
    crt_path:            list      = field(default_factory=list)
    pattern_hash:        str       = ""
    # [Phase 2b] Shadow displacement flag — True if trade entered via SHADOW_PENDING path
    shadow_used:         bool      = False
    # [Metrics V2 — Layer A] within-trade path observations (MFE/MAE/efficiency).
    # Default factory keeps old-record loads valid; populated by TradeJournal.
    path:                TradePathStats = field(default_factory=TradePathStats)
    # ── Cost-to-account reconciliation (2026-10-29) ─────────────────────────
    # cost_basis: backtest.cost_basis that priced the fills. exit_order: limit/stop/market.
    # commission_pips: both legs (measured basis only; 0 on the simulated basis).
    # pnl_inr_*: booked INR result before tax, the tax deducted, and what reached capital.
    # admission_net_inr: the min-net-target estimate at open (None when the rule is off) —
    # equal to the booked pre-tax result taxed at admission_tax_rate for a same-session TP2
    # exit on the measured basis (pnl_inr_net itself when the two tax rates are equal).
    # nights_held / carry_status: rollovers between open and close; NONE | CHARGED | UNMEASURED.
    cost_basis:          str       = COST_BASIS_SIMULATED
    exit_order:          str       = ""
    commission_pips:     float     = 0.0
    pnl_inr_pre_tax:     float     = 0.0
    tax_inr:             float     = 0.0
    pnl_inr_net:         float     = 0.0
    admission_net_inr:   Optional[float] = None
    # The tax rate the admission estimate was priced with (the account's, which can differ from
    # the ledger's capital_management rate; C8a.5). Reconciliation re-applies this rate.
    admission_tax_rate:  Optional[float] = None
    nights_held:         int       = 0
    carry_status:        str       = "NONE"
    # When the TP1 partial filled (None = no partial yet); its leg carries swap only to here.
    tp1_filled_at:       Optional[datetime] = None
    # Basis labels: pnl_rr_net is after costs, BEFORE tax; pnl_rr_after_tax applies the same
    # tax the INR result carries (equal to pnl_rr_net on the simulated basis / for losses).
    pnl_rr_after_tax:    float     = 0.0
    # Automatic booked-vs-admission check. MATCH / MISMATCH when the estimate's assumptions hold
    # (measured basis, exit at TP2, no rollover crossed); NOT_APPLICABLE otherwise.
    reconciliation_status: str     = "NOT_APPLICABLE"
    reconciliation_diff_inr: Optional[float] = None

    @property
    def is_winner(self) -> bool:
        return self.pnl_rr_net > 0

    @property
    def duration_candles(self) -> int:
        return self.candle_close - self.candle_open if self.candle_close > 0 else 0


@dataclass
class RejectionRecord:
    candle_index: int
    timestamp:    datetime
    reason:       str
    state_path:   list
    risk_score:   float = 0.0


# ─────────────────────────────────────────────────────────────────
# [G3] CAPITAL CURVE TRACKER
# ─────────────────────────────────────────────────────────────────

class CapitalCurve:
    """
    Tracks equity curve tick-by-tick.
    Computes: peak equity, drawdown in both R and % terms.

    D11 (2026-09-30): this rail is INDEPENDENT of UltronRiskGate (F-103, confirmed —
    backtest never calls it) so it resolves its own sizing basis at construction via
    the SAME shared bridge (core.position_sizing). An instrument with a declared
    ``instrument_specs`` entry AND a usable ``usd_inr_rate`` books an honest INR money
    curve (``sizing_basis="lots_inr"``); an instrument with neither keeps the PRE-D11
    ounce math byte-identical (``sizing_basis="legacy_oz"``) so existing corpora are
    unaffected until their instrument is explicitly declared.
    """

    def __init__(
        self, initial_capital: float, risk_pct: float, compounding: bool, *,
        instrument: str | None = None,
        instrument_specs: dict | None = None,
        usd_inr_rate: float | None = None,
    ):
        self.initial_capital  = initial_capital
        self.current_capital  = initial_capital
        self.risk_pct         = risk_pct
        self.use_compounding  = compounding
        self.peak_capital     = initial_capital
        self.equity_curve:    list[float] = [initial_capital]
        self.last_pnl_pre_tax = 0.0   # INR (or legacy units) of the last apply_trade, before tax
        self.last_tax         = 0.0
        # net_profit_india_fy accrual: the open financial year, its net INR and tax already booked.
        self._tax_year: int | None = None
        self._tax_year_net    = 0.0
        self._tax_year_booked = 0.0
        self._log = logging.getLogger("CRT.CapitalCurve")

        self.instrument = instrument
        self._usd_inr_rate = usd_inr_rate
        self._spec: dict | None = None
        self.sizing_basis = "legacy_oz"
        if instrument and usd_inr_rate and has_instrument_spec(instrument_specs, instrument):
            self._spec = instrument_spec(instrument_specs, instrument, consumer="CapitalCurve")
            self.sizing_basis = "lots_inr"
        elif instrument:
            self._log.warning(
                "CapitalCurve: no declared instrument_specs entry for %r (or no "
                "usd_inr_rate) -- keeping pre-D11 ounce math (sizing_basis=legacy_oz). "
                "This run's capital curve is NOT the honest INR conversion.", instrument,
            )

    @property
    def capital_base(self) -> float:
        """Capital that sizes the next trade (current with compounding, else initial)."""
        return self.current_capital if self.use_compounding else self.initial_capital

    @property
    def current_risk_amount(self) -> float:
        """Amount at risk per trade in the curve's own currency (respects compounding)."""
        return self.capital_base * self.risk_pct

    def position_size(self, entry: float, sl: float, pip_size: float, *,
                      stop_exit_cost: float = 0.0) -> float:
        """
        Size to risk exactly `current_risk_amount` on this trade.

        With a declared instrument spec: broker LOTS via the shared sizing bridge
        (``size_trade_lots`` — floors to the lot step, rejects below lot_min to 0.0,
        never rounds up). Without one: the pre-D11 raw-unit math, unchanged.
        ``stop_exit_cost``: price units per unit the stop exit itself costs (measured basis);
        added to the distance so a full stop, costs included, stays within the budget.
        """
        risk_distance = abs(entry - sl) + stop_exit_cost
        if risk_distance == 0:
            return 0.0
        if self._spec is not None:
            lots, _reason = size_trade_lots(
                self.current_risk_amount, float(self._usd_inr_rate), risk_distance,
                float(self._spec["contract_size"]), float(self._spec["lot_step"]),
                float(self._spec["lot_min"]), float(self._spec["lot_max"]),
            )
            return lots if lots is not None else 0.0
        return legacy_oz_size_units(self.current_risk_amount, risk_distance)

    def apply_trade(self, pnl_per_unit: float, position_size: float, *,
                    tax_rate: float = 0.0, tax_basis: str | None = None,
                    closed_at: datetime | None = None) -> float:
        """
        Record a closed trade. Returns new capital.
        pnl_per_unit: (exit_fill - entry_fill) × direction_sign, per unit held.
        tax_rate: tax share of profit (measured cost basis). A non-zero rate needs ``tax_basis``
        (TAX_BASES): per_winning_trade taxes each positive result, losses untaxed;
        net_profit_india_fy books the change in the close's financial-year tax due
        (``closed_at`` required), which is negative when a loss reduces that year's net.
        ``last_pnl_pre_tax`` / ``last_tax`` keep the split for the trade record.
        """
        if self._spec is not None:
            dollar_pnl = usd_quote_pnl_inr(
                pnl_per_unit, float(self._spec["contract_size"]), position_size,
                float(self._usd_inr_rate),
            )
        else:
            if tax_rate:
                raise ValueError("CapitalCurve: tax needs the INR basis (sizing_basis=lots_inr)")
            dollar_pnl = pnl_per_unit * position_size
        if tax_rate > 0 and tax_basis == TAX_BASIS_NET_PROFIT_INDIA_FY:
            if closed_at is None:
                raise ValueError("CapitalCurve: net_profit_india_fy tax needs the trade's closed_at")
            year = india_financial_year(closed_at)
            if year != self._tax_year:
                self._tax_year, self._tax_year_net, self._tax_year_booked = year, 0.0, 0.0
            self._tax_year_net += dollar_pnl
            due = max(self._tax_year_net, 0.0) * tax_rate
            tax = due - self._tax_year_booked
            self._tax_year_booked = due
        elif tax_rate > 0 and tax_basis != TAX_BASIS_PER_WINNING_TRADE:
            raise ValueError(f"CapitalCurve: tax_basis must be one of {TAX_BASES}, got {tax_basis!r}")
        else:
            tax = dollar_pnl * tax_rate if dollar_pnl > 0 and tax_rate > 0 else 0.0
        self.last_pnl_pre_tax = dollar_pnl
        self.last_tax = tax
        self.current_capital += dollar_pnl - tax
        self.peak_capital = max(self.peak_capital, self.current_capital)
        self.equity_curve.append(self.current_capital)
        return self.current_capital

    @property
    def drawdown_pct(self) -> float:
        return (self.peak_capital - self.current_capital) / self.peak_capital \
               if self.peak_capital > 0 else 0.0

    @property
    def max_drawdown_pct(self) -> float:
        if not self.equity_curve:
            return 0.0
        peak = self.equity_curve[0]
        max_dd = 0.0
        for eq in self.equity_curve:
            peak = max(peak, eq)
            dd = (peak - eq) / peak if peak > 0 else 0.0
            max_dd = max(max_dd, dd)
        return max_dd

    @property
    def total_return_pct(self) -> float:
        return (self.current_capital - self.initial_capital) / self.initial_capital

    def to_dict(self) -> dict:
        return {
            "initial_capital":    self.initial_capital,
            "final_capital":      round(self.current_capital, 2),
            "total_return_pct":   round(self.total_return_pct, 4),
            "max_drawdown_pct":   round(self.max_drawdown_pct, 4),
            "current_drawdown_pct": round(self.drawdown_pct, 4),
            "peak_capital":       round(self.peak_capital, 2),
            "equity_curve_len":   len(self.equity_curve),
        }


# ─────────────────────────────────────────────────────────────────
# [G1] SLIPPAGE MODEL
# ─────────────────────────────────────────────────────────────────

class SlippageModel:
    """
    Simulates realistic fill price offset.
    slip ~ uniform(0, slippage_atr_fraction × ATR)
    Always adverse: adds to long entry, subtracts from long exit.
    """

    def __init__(self, atr_fraction: float, seed: int = 42):
        self.atr_fraction = atr_fraction
        self._rng = random.Random(seed if seed != 0 else None)

    def entry_slip(self, atr: float, direction: Direction) -> float:
        slip = self._rng.uniform(0, self.atr_fraction * atr)
        return slip if direction == Direction.LONG else -slip

    def exit_slip(self, atr: float, direction: Direction) -> float:
        slip = self._rng.uniform(0, self.atr_fraction * atr)
        # On exit: long fills lower (adverse), short fills higher
        return -slip if direction == Direction.LONG else slip

    def compute_fill_prices(
        self, entry_raw: float, exit_raw: float,
        direction: Direction, atr: float,
        spread_half: float,
    ) -> tuple[float, float, float, float]:
        """
        Returns (entry_fill, exit_fill, total_slippage, spread_cost).
        spread_half = half_spread in price units.
        """
        e_slip = self.entry_slip(atr, direction)
        x_slip = self.exit_slip(atr, direction)
        # [G2] Spread: buyer pays ask (entry), seller receives bid (exit)
        # FR-053: the spread is adverse on both sides for EITHER direction (a short sells at the bid, buys back at the ask)
        _s = 1.0 if direction == Direction.LONG else -1.0
        entry_fill = entry_raw + e_slip + _s * spread_half
        exit_fill  = exit_raw  + x_slip - _s * spread_half
        total_slip = abs(e_slip) + abs(x_slip)
        spread_cost = 2 * spread_half   # round-trip spread cost in price units
        return entry_fill, exit_fill, total_slip, spread_cost


# [G4] GapDetector (session gap) moved to runtime/crt_bar_driver.py; re-exported above.


# ─────────────────────────────────────────────────────────────────
# [G5] TRADE DISTRIBUTION ANALYSER
# ─────────────────────────────────────────────────────────────────

class DistributionAnalyser:
    """
    Computes trade clustering, regime stats, and session/day-of-week breakdown.
    All computation is post-run — never in the hot path.
    """

    DOW = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    def analyse(self, trades: list[TradeRecord]) -> dict:
        if not trades:
            return {}

        # Session breakdown
        session_stats = defaultdict(lambda: {"trades": 0, "wins": 0, "pnl_rr": 0.0})
        for t in trades:
            s = t.session or "UNKNOWN"
            session_stats[s]["trades"] += 1
            session_stats[s]["wins"]   += int(t.is_winner)
            session_stats[s]["pnl_rr"] += t.pnl_rr_net

        # Day-of-week breakdown
        dow_stats = defaultdict(lambda: {"trades": 0, "wins": 0, "pnl_rr": 0.0})
        for t in trades:
            if t.opened_at:
                dow = self.DOW[t.opened_at.weekday()]   # report breakdown is in canonical UTC
                dow_stats[dow]["trades"] += 1
                dow_stats[dow]["wins"]   += int(t.is_winner)
                dow_stats[dow]["pnl_rr"] += t.pnl_rr_net

        # Hour-of-day breakdown
        hour_stats = defaultdict(lambda: {"trades": 0, "pnl_rr": 0.0})
        for t in trades:
            if t.opened_at:
                h = t.opened_at.hour
                hour_stats[h]["trades"] += 1
                hour_stats[h]["pnl_rr"] += t.pnl_rr_net

        # Regime: rolling 10-trade win rate
        regime = self._rolling_win_rate(trades, window=_BT_TELEMETRY["rolling_win_rate_window"])

        # Clustering: check if losses cluster in time
        loss_indices = [i for i, t in enumerate(trades) if not t.is_winner]
        clustering_score = self._clustering_score(loss_indices, len(trades))

        # Score vs outcome correlation
        score_corr = self._score_outcome_correlation(trades)

        # Build session win rates
        session_wr = {}
        for sess, stats in session_stats.items():
            n = stats["trades"]
            session_wr[sess] = {
                "trades":  n,
                "win_rate": round(stats["wins"] / n, 4) if n > 0 else 0.0,
                "pnl_rr":  round(stats["pnl_rr"], 4),
                "avg_rr":  round(stats["pnl_rr"] / n, 4) if n > 0 else 0.0,
            }

        dow_wr = {}
        for dow, stats in dow_stats.items():
            n = stats["trades"]
            dow_wr[dow] = {
                "trades":  n,
                "win_rate": round(stats["wins"] / n, 4) if n > 0 else 0.0,
                "pnl_rr":  round(stats["pnl_rr"], 4),
            }

        best_hour = max(hour_stats, key=lambda h: hour_stats[h]["pnl_rr"]) \
                    if hour_stats else None
        worst_hour = min(hour_stats, key=lambda h: hour_stats[h]["pnl_rr"]) \
                     if hour_stats else None

        # Best and worst trades
        best  = max(trades, key=lambda t: t.pnl_rr_net)
        worst = min(trades, key=lambda t: t.pnl_rr_net)

        return {
            "session_breakdown":     session_wr,
            "day_of_week_breakdown": dow_wr,
            "best_hour_utc":         best_hour,
            "worst_hour_utc":        worst_hour,
            "rolling_win_rate":      regime,
            "loss_clustering_score": round(clustering_score, 4),
            "score_outcome_corr":    round(score_corr, 4),
            "best_trade": {
                "id": best.trade_id, "rr": best.pnl_rr_net,
                "session": best.session, "opened_at": best.opened_at.isoformat() if best.opened_at else "",
            },
            "worst_trade": {
                "id": worst.trade_id, "rr": worst.pnl_rr_net,
                "session": worst.session, "opened_at": worst.opened_at.isoformat() if worst.opened_at else "",
            },
            "cost_analysis": {
                "total_slippage_pips": round(sum(t.slippage_pips for t in trades), 2),
                "total_spread_pips":   round(sum(t.spread_pips   for t in trades), 2),
                "avg_cost_per_trade":  round(
                    (sum(t.slippage_pips + t.spread_pips for t in trades)) / len(trades), 2
                ),
                "raw_vs_net_pnl_rr_delta": round(
                    sum(t.pnl_rr_raw for t in trades) - sum(t.pnl_rr_net for t in trades), 4
                ),
                # Basis labels (2026-10-29): every *_rr_net figure is after trading costs and
                # BEFORE tax; INR/capital figures on the measured basis are AFTER tax.
                "rr_net_basis":          "after_costs_pre_tax",
                "capital_basis":         ("after_costs_after_tax"
                                          if any(t.cost_basis == COST_BASIS_MEASURED for t in trades)
                                          else "after_simulated_costs_no_tax"),
                "total_commission_pips": round(sum(t.commission_pips for t in trades), 2),
                "total_tax_inr":         round(sum(t.tax_inr for t in trades), 2),
                # Booked vs admission estimate (same-session TP2 exits on the measured basis).
                "reconciliation": {
                    s: sum(1 for t in trades if t.reconciliation_status == s)
                    for s in ("MATCH", "MISMATCH", "NOT_APPLICABLE")
                },
                # Trades held across a rollover whose swap is not measured: their INR result
                # and the capital curve EXCLUDE that carry.
                "carry_unpriced_trades": sum(1 for t in trades if t.carry_status == "UNMEASURED"),
            },
        }

    def _rolling_win_rate(self, trades: list[TradeRecord], window: int) -> list[float]:
        if len(trades) < window:
            return []
        rates = []
        for i in range(window, len(trades) + 1):
            window_trades = trades[i - window:i]
            wr = sum(1 for t in window_trades if t.is_winner) / window
            rates.append(round(wr, 3))
        return rates

    def _clustering_score(self, loss_indices: list[int], total: int) -> float:
        """
        0.0 = losses perfectly spread. 1.0 = all losses clustered together.
        Uses average gap between consecutive losses vs expected gap.
        """
        if len(loss_indices) < 2 or total == 0:
            return 0.0
        gaps = [loss_indices[i+1] - loss_indices[i] for i in range(len(loss_indices)-1)]
        expected_gap = total / max(len(loss_indices), 1)
        avg_gap = sum(gaps) / len(gaps)
        # Score 0 when avg_gap == expected_gap, approaches 1 when avg_gap << expected_gap
        score = max(0.0, 1.0 - avg_gap / expected_gap) if expected_gap > 0 else 0.0
        return min(score, 1.0)

    def _score_outcome_correlation(self, trades: list[TradeRecord]) -> float:
        """Pearson correlation between risk_score and pnl_rr_net."""
        if len(trades) < _BT_TELEMETRY["corr_min_trades"]:
            return 0.0
        scores   = [t.risk_score for t in trades]
        outcomes = [t.pnl_rr_net for t in trades]
        n = len(scores)
        mean_s = sum(scores) / n
        mean_o = sum(outcomes) / n
        cov  = sum((s - mean_s) * (o - mean_o) for s, o in zip(scores, outcomes)) / n
        std_s = math.sqrt(sum((s - mean_s)**2 for s in scores) / n)
        std_o = math.sqrt(sum((o - mean_o)**2 for o in outcomes) / n)
        if std_s == 0 or std_o == 0:
            return 0.0
        return cov / (std_s * std_o)


# ─────────────────────────────────────────────────────────────────
# CANDLE LOADER (unchanged from v1, with minor fix)
# ─────────────────────────────────────────────────────────────────

class CandleLoader:
    # Single source of truth lives in ohlcv_schema.OHLCV_DATE_FORMATS; kept as a
    # class attribute for backward compatibility with callers/tests.
    DATE_FORMATS = list(OHLCV_DATE_FORMATS)
    # B1 (2026-07-24): header resolution is delegated to
    # ohlcv_schema.resolve_ohlcv_column_indices (the SSOT). This local table used to be a THIRD,
    # independently-maintained alias map that had already drifted (missing `tick_volume`), gating
    # every load against a table the schema layer didn't know about. It is now DERIVED from the
    # schema tables purely so any external caller/test that still reads `CandleLoader.COLUMN_ALIASES`
    # sees the canonical aliases — it is no longer consulted by `stream()`.
    COLUMN_ALIASES = {
        "timestamp": list(OHLCV_TIMESTAMP_SINGLE_ALIASES),
        "date":      list(OHLCV_TIMESTAMP_SPLIT_ALIASES["date"]),
        "time_col":  list(OHLCV_TIMESTAMP_SPLIT_ALIASES["time"]),
        "open":      list(OHLCV_HEADER_ALIASES["open"]),
        "high":      list(OHLCV_HEADER_ALIASES["high"]),
        "low":       list(OHLCV_HEADER_ALIASES["low"]),
        "close":     list(OHLCV_HEADER_ALIASES["close"]),
        "volume":    list(OHLCV_HEADER_ALIASES["volume"]),
    }

    def __init__(self, filepath: str, instrument: str = "UNKNOWN", *, timeframe: str = "M15"):
        # R3 Dataset Identity admission (CH-dataset-identity-r3-v1).
        # Bound XAUUSD M15: rewrite to Phase-1 candidate + hash/range (not APPROVED).
        # FORENSIC native HTF CSVs: reject. Unbound instruments: path passthrough.
        # CH-corpus-ssot (2026-10-08): admission AND content come from the corpus SSOT
        # (`corpus_store.load`) — the loader parses the SSOT's in-memory bytes, so the
        # dataset_id / sha256 a run reports describe exactly what stream() yields.
        from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
        try:
            admission = _load_corpus(filepath, instrument, timeframe=timeframe, sequence_check=False)
        except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
            raise DatasetIntegrityError(
                f"corpus admission failed (R3 fail-closed): {exc}"
            ) from exc
        self.corpus     = admission
        guarded = admission.path
        self.filepath   = guarded
        self.instrument = instrument
        self.log        = logging.getLogger("CRT.CandleLoader")
        # ── Phase 3: clock provenance ───────────────────────────────────────────
        # CH-corpus-clock-contract-v1: the SSOT load above already required a configured,
        # declared clock for this corpus and normalized its timestamps to canonical UTC (once).
        # Gated at construction (the SSOT load raises ClockProvenanceError), so an undeclared
        # corpus fails here rather than lazily on first iteration.
        if admission.rewritten or guarded != str(filepath):
            self.log.info(
                "R3 admitted %s -> %s (dataset_id=%s; NOT AUTHORITATIVE / NOT APPROVED)",
                filepath, guarded, admission.dataset_id,
            )

    @classmethod
    def from_admitted_corpus(cls, corpus):
        """Parse this already-admitted in-memory object; never re-read another file."""
        from runtime.crt_replay_source import require_utc_corpus
        require_utc_corpus(corpus)
        loader = cls.__new__(cls)
        loader.corpus, loader.filepath, loader.instrument = corpus, corpus.path, corpus.instrument
        loader.log = logging.getLogger("CRT.CandleLoader")
        return loader

    def _detect_column(self, headers: list[str], field: str) -> Optional[int]:
        for alias in self.COLUMN_ALIASES.get(field, [field]):
            for i, h in enumerate(headers):
                if h.strip().lower() == alias.lower():
                    return i
        return None

    def _parse_timestamp(self, raw: str) -> datetime:
        # Delegate to the shared parser (single source of truth).
        return parse_ohlcv_timestamp(raw)

    def stream(self) -> Iterator[Candle]:
        with io.StringIO(self.corpus.text, newline="") as f:
            reader = csv.reader(f)
            headers = [h.strip() for h in next(reader)]
            # B1 (2026-07-24): delegate ALL header resolution to the schema SSOT. This one call
            # replaces the former local `_detect_column` ×8 + `use_split` logic AND folds in the
            # L1 uniqueness + mandatory-presence checks. It raises on a duplicate header or a
            # missing mandatory column, so nothing here becomes a silent skip.
            cols = resolve_ohlcv_column_indices(
                headers, source=f"Historical dataset {self.filepath}"
            )
            use_split = "date" in cols and "time" in cols
            date_col = cols.get("date")
            time_col = cols.get("time")
            ts_col   = cols.get("timestamp")
            o_col, h_col = cols["open"], cols["high"]
            l_col, c_col = cols["low"], cols["close"]
            v_col = cols["volume"]

            prev_ts: Optional[datetime] = None
            # B2 (2026-07-24): stamp a 0-based global candle position. The loader is now the
            # single INGESTION-stamp authority — `initialise_range` no longer re-stamps seed
            # candles off a `== 0` sentinel (which depended on this field being left at 0).
            # The CRT engine remains the SPINE authority: `process_candle` overwrites this with
            # its own `state.current_candle_index` on every bar, so spine reads are unchanged.
            # This stamp is what OFF-spine consumers (research scripts, telemetry on raw candles)
            # and the one-time seed window see. Counts YIELDED candles, not CSV lines, so a
            # skipped blank row does not create an index gap.
            _candle_pos = 0
            # B5 (2026-07-24): a trailing blank line at EOF is benign, but a blank line BETWEEN
            # data rows is corruption and must not be silently swallowed (the loader otherwise
            # never silent-skips). A streaming loop can't look ahead, so detect it RETROACTIVELY:
            # remember a skipped blank; if a real data row appears after it, that blank was
            # mid-file → raise.
            _pending_blank_line: Optional[int] = None
            for line_num, row in enumerate(reader, start=2):
                if not row or all(not cell.strip() for cell in row):
                    _pending_blank_line = line_num   # tolerate iff nothing follows (trailing)
                    continue
                if _pending_blank_line is not None:
                    raise DatasetIntegrityError(
                        f"Blank line {_pending_blank_line} inside data (a data row follows at "
                        f"line {line_num}) in {self.filepath} — a mid-file blank is corruption, "
                        "not a tolerable trailing newline."
                    )
                # B4 (2026-07-24): coerce OHLCV with source/line context. `float()` used to run
                # bare below, so a non-numeric cell (or a short row) raised a contextless
                # ValueError/IndexError; validate_ohlcv_row's informative message never fired
                # because coercion failed first. Coerce here, attributing the failure.
                try:
                    if use_split:
                        raw_ts = row[date_col].strip() + " " + row[time_col].strip()
                    else:
                        raw_ts = row[ts_col].strip()
                    o   = float(row[o_col]); h = float(row[h_col])
                    l   = float(row[l_col]); c = float(row[c_col])
                    vol = float(row[v_col])
                except (ValueError, IndexError) as exc:
                    raise ValueError(
                        f"Historical dataset {self.filepath} (line {line_num}): "
                        f"non-numeric or missing OHLCV cell: {exc}"
                    ) from exc
                ts  = self._parse_timestamp(raw_ts)
                # L2 inline backstop — sequence integrity. The full pre-flight
                # gate (dataset_integrity.validate_dataset) does the complete
                # analysis; this always-on guard catches duplicate/out-of-order
                # timestamps even if a caller streams a file without pre-flight.
                if prev_ts is not None:
                    if ts == prev_ts:
                        raise DatasetIntegrityError(
                            f"Duplicate timestamp {ts.isoformat()} (line {line_num}) "
                            f"in {self.filepath}"
                        )
                    if ts < prev_ts:
                        raise ValueError(
                            f"Out-of-order timestamp {ts.isoformat()} < "
                            f"{prev_ts.isoformat()} (line {line_num}) in {self.filepath}"
                        )
                prev_ts = ts
                # o/h/l/c/vol already coerced above (B4) with source/line context.
                # Phase 2 — value integrity: non-negative volume, candle
                # consistency. Malformed rows now RAISE (no silent skip) so a
                # corrupt dataset fails fast instead of yielding a truncated
                # candle stream.
                validate_ohlcv_row(
                    o, h, l, c, vol,
                    source=f"Historical dataset {self.filepath}",
                    line=line_num,
                )
                yield Candle(timestamp=ts, open=o, high=h, low=l, close=c,
                             volume=vol, index=_candle_pos)
                _candle_pos += 1

    def count(self) -> int:
        # FR-058: use the same CSV records and blank-cell rule as stream(). A quoted
        # blank cell may span physical lines, which are not separate candles.
        with io.StringIO(self.corpus.text, newline="") as f:
            reader = csv.reader(f)
            next(reader, None)  # header
            return sum(1 for row in reader if row and any(cell.strip() for cell in row))


# HTFBuilder (count/calendar HTF reset clock) moved to runtime/crt_bar_driver.py; re-exported above.
# The M15 CRT sweep envelope is config_layer.m15_structural_range.M15StructuralLiquidityRange;
# calendar-true parent candles are features.parent_candle.ParentCandleBuilder. Do not conflate.


# ─────────────────────────────────────────────────────────────────
# TRADE JOURNAL v2 — with cost tracking
# ─────────────────────────────────────────────────────────────────

class TradeJournal:
    def __init__(
        self, instrument: str, pip_size: float,
        slippage: SlippageModel, capital_curve: CapitalCurve,
        sl_atr_buffer: float,
        cost_model_id: str = "",
        cost_model_params_hash: str = "",
        risk_denominator_id: str = "",
        intrabar_exits: bool = True,
        sl_anchor: str = "displacement",
        calendar=None,
        net_target_policy: "NetTargetPolicy | None" = None,
        instrument_specs: Optional[dict] = None,
        usd_inr_rate: Optional[float] = None,
        tp1_fraction: Optional[float] = None,
        cost_model=None,
        tax_rate: Optional[float] = None,
        tax_basis: Optional[str] = None,
        firm_limits: Optional[dict] = None,
    ):
        # Firm rules of the active account (core.firm_rules.account_limits_usd), None when the
        # account declares none. When present, on_trade_opened applies the firm's day gate
        # (target_state_equation.md C8d.1), the same equation the research route applies.
        self.firm_limits = firm_limits
        # Measured cost basis (backtest.cost_basis = measured_component): fills are priced by
        # this execution.primitives.costs.ComponentCostModel (no RNG draw, spread_half ignored) and
        # tax_rate is booked under tax_basis (TAX_BASES). None = the legacy simulated basis.
        if cost_model is not None and (tax_rate is None or capital_curve.sizing_basis != "lots_inr"
                                       or tax_basis not in TAX_BASES):
            raise ValueError(
                "TradeJournal: the measured cost basis needs tax_rate, tax_basis in "
                f"{TAX_BASES} and an INR capital curve (tax_rate={tax_rate!r}, "
                f"tax_basis={tax_basis!r}, sizing_basis={capital_curve.sizing_basis!r})"
            )
        self.cost_model    = cost_model
        self._tax_rate     = float(tax_rate) if cost_model is not None else 0.0
        self._tax_basis    = tax_basis if cost_model is not None else None
        self.instrument    = instrument
        self.pip_size      = pip_size
        # User account rule 2026-10-17 (capital_management): a trade whose completed profit
        # (TP1 partial + runner at TP2, 2026-10-29) after round-trip cost and tax is below the min net target is rejected at open. None = the
        # config declares the rule off. Resolved by BacktestRunner.run from the strict config.
        self.net_target_policy = net_target_policy
        # Share of the lots closed at TP1 (execution_planner); the min net target judges the
        # completed trade. None while the policy is on -> every trade rejected as unpriced.
        self._tp1_fraction     = tp1_fraction
        self._instrument_specs = instrument_specs
        self._usd_inr_rate     = usd_inr_rate
        # CH-corpus-clock-contract-v1: trade stamps are canonical UTC; week/day-of-week of the
        # TradeRecord follow the market calendar (None = UTC grid, constructed data).
        if calendar is None:
            from features.market_calendar import UTC_CALENDAR
            calendar = UTC_CALENDAR
        self.calendar      = calendar
        self.slip          = slippage
        self.cap           = capital_curve
        # REQUIRED (no default): the SL-distance floor used by the [FIX-SL] guard in
        # on_trade_opened. Previously a hardcoded `0.2 * atr` whose comment claimed to
        # match crt_engine.sl_atr_buffer but did not READ it — editing the config key
        # silently desynchronized the two. Now threaded from the resolved CRTConfig.
        self.sl_atr_buffer = float(sl_atr_buffer)
        # ── [CH-cost-model-identity-stamp] ─────────────────────────────
        self.cost_model_id           = str(cost_model_id)
        self.cost_model_params_hash  = str(cost_model_params_hash)
        self.risk_denominator_id     = str(risk_denominator_id)
        # ── [CH-measurement-basis-declaration] ──────────────────────────
        # tie_break is resolved from the ENGINE's own `intrabar_exits` (read once at
        # construction, matching CRTEngine's own once-per-run resolution) — never
        # re-derived from config alone, because the env-var override can disagree.
        from governance.measurement_basis import TIE_BREAK_CLOSE_ONLY, TIE_BREAK_PRODUCTION
        self.tie_break = TIE_BREAK_PRODUCTION if intrabar_exits else TIE_BREAK_CLOSE_ONLY
        # [K23 F3] the stamped reference_level must follow the engine's actual SL anchor;
        # a hardcoded "displacement_extreme" would mislabel every sweep_extreme trade.
        self.reference_level = SL_ANCHOR_REFERENCE_LEVEL[sl_anchor]
        self.open_trade:   Optional[TradeRecord] = None
        self.closed:       list[TradeRecord] = []
        self.rejections:   list[RejectionRecord] = []
        self.log = logging.getLogger("CRT.Journal")

    def observe_open_bar(self, candle: "Candle") -> None:
        """[Metrics V2 — Layer A] Update the open trade's path stats from ONE bar.

        OBSERVATION-ONLY — must never read or alter exit/SL/TP state (the engine
        owns the governing intrabar_fixed exit). No-lookahead: uses only this bar's
        high/low. The caller invokes it once per candle for bars strictly after
        entry (the entry bar opens later in its own iteration) and including the
        exit bar (which closes later in its iteration) — so MFE/MAE span the exact
        same bar range as execution.primitives.forward_walk (the oracle).
        """
        rec = self.open_trade
        if rec is None:
            return
        p = rec.path
        p.bars_observed += 1
        entry = rec.entry_price_raw
        if rec.direction == "LONG":
            fav = candle.high - entry
            adv = candle.low - entry
        else:
            fav = entry - candle.low
            adv = entry - candle.high
        if fav > p.mfe_price:               # floored at 0 (mfe_price starts 0.0)
            p.mfe_price = fav
            p.bars_to_peak = p.bars_observed
        if adv < p.mae_price:               # capped at 0 (mae_price starts 0.0)
            p.mae_price = adv
            p.bars_to_trough = p.bars_observed

    def on_trade_opened(
        self, trade: Trade, candle: Candle, candle_index: int,
        risk_score: float, state_path: list, htf_id: str,
        session: str, atr: float, spread_half: float, feature_vector,
        live_metrics: dict = None,   # Universe-B live state from CRTEngine.get_live_metrics()
        bitnet_score: float = 0.0,
        bitnet_decision: str = "",
        shadow_used: bool = False,   # [Phase 2b] True if trade came via SHADOW_PENDING path
    ) -> None:
        # [G1+G2] Realistic entry fill from a single slippage draw.
        # NOTE (trust-layer F3, 2026-06-10): the prior code called
        # compute_fill_prices() here and discarded all four results, then re-drew
        # entry_slip — burning an extra entry+exit draw per trade-open and leaving
        # the used entry/exit slips unpaired. Exit slippage is drawn independently
        # at close time in on_trade_closed(), so entry-open consumes exactly one
        # entry_slip draw. Deterministic given slippage_seed; this changes the RNG
        # draw sequence (and thus the ledger) — see backtest-trust-audit-2026-06-10.
        if len(feature_vector) != len(CANONICAL_FEATURES):
            raise ValueError("feature join has wrong schema width; no zero-filled substitute")
        feature_map = {name: feature_vector[i] for i, name in enumerate(CANONICAL_FEATURES)}
        if not all(math.isfinite(float(v)) for v in feature_map.values()):
            raise ValueError("feature join contains invalid measurements")
        if self._tp1_fraction is not None:
            trade.partial_fraction = float(self._tp1_fraction)
        _sgn = 1.0 if trade.direction == Direction.LONG else -1.0
        _reviewed_trade = trade.execution is not None
        if _reviewed_trade:
            e_slip = trade.execution["entry_slippage"]
            entry_fill = trade.entry_price
        elif self.cost_model is not None:
            # Measured basis: half spread + commission + entry slippage, the admission's entry leg.
            entry_fill = trade.entry_price + _sgn * self.cost_model.entry_leg_price()
        else:
            e_slip = self.slip.entry_slip(atr, trade.direction)
            # FR-053: spread is adverse for either direction (short pays the bid on entry)
            entry_fill = trade.entry_price + e_slip + _sgn * spread_half

        # [FIX-SL] Dynamic SL: if slippage eats into the SL distance so that
        # abs(entry_fill - sl_price) < sl_atr_buffer * ATR, extend the SL outward from
        # entry_fill to restore the minimum distance.  Prevents near-zero SL → runaway
        # position size.  The buffer now READS crt_engine.sl_atr_buffer (threaded via
        # the resolved CRTConfig) instead of duplicating it as a 0.2 literal.
        _min_sl_dist = self.sl_atr_buffer * atr
        _raw_sl_dist = abs(entry_fill - trade.sl_price)
        if not _reviewed_trade and atr > 0 and _raw_sl_dist < _min_sl_dist:
            effective_sl = (
                entry_fill - _min_sl_dist
                if trade.direction == Direction.LONG
                else entry_fill + _min_sl_dist
            )
            self.log.warning(
                "SL adjusted %.6f→%.6f (fill=%.6f, sl_dist=%.8f < min=%.8f)",
                trade.sl_price, effective_sl, entry_fill, _raw_sl_dist, _min_sl_dist,
            )
            # [CH-measurement-basis-declaration] the row-level disclosure this branch
            # was previously only a log line for: a log is not an artifact.
            _sl_was_refloored = True
        else:
            effective_sl = trade.sl_price
            _sl_was_refloored = False

        # [G3] Position size from capital curve using effective (fill-adjusted) SL
        # Measured basis: the entry fill already carries the entry leg; the stop exit's own
        # cost (half spread + commission + stop slippage) is added so a full stop never loses
        # more than the fixed stop budget (user 2026-10-29).
        size = trade.execution["lots"] if _reviewed_trade else self.cap.position_size(
            entry_fill, effective_sl, self.pip_size,
            stop_exit_cost=(self.cost_model.exit_leg_price("stop")
                            if self.cost_model is not None else 0.0),
        )

        # Min net target (user account rules 2026-10-17; 2026-10-29: the COMPLETED trade --
        # tp1_fraction of the lots at TP1 plus the runner at TP2 -- after the measured
        # round-trip cost and tax, must reach the declared share of the trade's investment.
        # Judged on the planned entry (the cost model already charges spread + entry
        # slippage) and the lots actually sized. A trade that cannot be priced in INR
        # (legacy ounce basis, undeclared cost) is rejected, never passed unchecked.
        _nt_detail: dict = {}
        if self.net_target_policy is not None and not _reviewed_trade:
            if self._tp1_fraction is None:
                _nt_ok, _nt_reason = False, f"{REASON_NET_TARGET_UNPRICED}:tp1_fraction_missing"
            elif self.cap.sizing_basis != "lots_inr" or not self._usd_inr_rate:
                _nt_ok, _nt_reason = False, f"{REASON_NET_TARGET_UNPRICED}:sizing_basis={self.cap.sizing_basis}"
            elif size <= 0:
                # The risk budget could not buy the broker's minimum lot: no position, so no
                # target to judge. Named for what happened, not as a target shortfall.
                _nt_ok, _nt_reason = False, REASON_SIZE_BELOW_MIN_LOT
            else:
                _nt_ok, _nt_reason, _nt_detail = evaluate_net_target(
                    self.net_target_policy,
                    instrument_specs=self._instrument_specs,
                    instrument=self.instrument,
                    entry=trade.entry_price,
                    tp1=trade.tp1_price,
                    tp2=trade.tp2_price,
                    tp1_fraction=self._tp1_fraction,
                    lots=size,
                    capital_inr=self.cap.capital_base,
                    usd_inr_rate=float(self._usd_inr_rate),
                    consumer="TradeJournal.on_trade_opened",
                )
            if not _nt_ok:
                self.log.info(
                    "NET_TARGET REJECT %s | %s | lots=%.2f net=%.2f min=%.2f INR",
                    trade.id, _nt_reason, size,
                    _nt_detail.get("net_inr", float("nan")),
                    _nt_detail.get("min_net_target_inr", float("nan")),
                )
                self.on_rejected(_nt_reason, candle_index, candle.timestamp, state_path, risk_score)
                return
        if size <= 0:
            # FR-054: no position could be bought (below the broker's minimum lot, or zero
            # stop distance), so there is no trade to book -- with or without the net-target
            # policy. Counting it would book R and wins on a position that never existed.
            self.log.info("SIZE REJECT %s | %s", trade.id, REASON_SIZE_BELOW_MIN_LOT)
            self.on_rejected(REASON_SIZE_BELOW_MIN_LOT, candle_index, candle.timestamp, state_path, risk_score)
            return

        # Firm day gate (target_state_equation.md C8d.1, 2026-11-14 on this rail): refuse when the
        # firm day's net closed result minus one full stop would pass the account's own daily cap.
        # One trade at a time on this rail, so nothing is floating at admission. The overall limit,
        # the pass and the period belong to one trial and are applied by the trial replay.
        if self.firm_limits is not None:
            from core.firm_rules import daily_gate
            _fl = self.firm_limits
            _fr_reason, _fr_measured = daily_gate(
                _fl["firm"], now=candle.timestamp,
                trades=[(r.opened_at, r.closed_at, float(r.pnl_inr_pre_tax) / _fl["usd_inr_rate"])
                        for r in self.closed],
                floating_usd=0.0, stop_budget_usd=_fl["stop_budget_usd"],
                own_daily_cap_usd=_fl["own_daily_cap_usd"])
            if _fr_reason is not None:
                self.log.info("FIRM DAY GATE REJECT %s | %s | day %s net %.2f USD", trade.id, _fr_reason,
                              _fr_measured["firm_day"], _fr_measured["closed_today_usd"])
                self.on_rejected(_fr_reason, candle_index, candle.timestamp, state_path, risk_score)
                return

        lm = live_metrics or {}
        self.open_trade = TradeRecord(
            trade_id              = trade.id,
            instrument            = self.instrument,
            direction             = trade.direction.value,
            entry_price_raw       = trade.execution["bid"] if _reviewed_trade else trade.entry_price,
            plan_initial_risk     = trade.original_risk_distance,
            sl_price              = effective_sl,  # fill-adjusted; used for RR calc
            tp1_price             = trade.tp1_price,
            tp2_price             = trade.tp2_price,
            entry_price_fill      = entry_fill,
            opened_at             = candle.timestamp,
            candle_open           = candle_index,
            risk_score            = risk_score,
            risk_pct              = trade.risk_pct,
            state_path            = state_path[:],
            htf_id                = htf_id,
            session               = session,
            capital_before        = self.cap.current_capital,
            position_size         = size,
            week_of_year          = self.calendar.wall(candle.timestamp).isocalendar()[1],
            day_of_week           = self.calendar.wall(candle.timestamp).weekday(),
            hour_of_day           = candle.timestamp.hour,   # canonical UTC hour
            features              = feature_map,
            # ── Universe-B live audit fields ─────────────────────────────────
            live_atr              = float(lm.get("live_atr",             0.0)),
            live_ema_fast         = float(lm.get("live_ema_fast",        0.0)),
            live_ema_slow         = float(lm.get("live_ema_slow",        0.0)),
            cached_retest_depth   = float(lm.get("cached_retest_depth",  0.0)),
            cached_body_ratio     = float(lm.get("cached_body_ratio",    0.0)),
            cached_disp_strength  = float(lm.get("cached_disp_strength", 0.0)),
            cached_session        = str(lm.get("cached_session",         "")),
            cached_double_sweep   = bool(lm.get("cached_double_sweep",   False)),
            bitnet_score_at_entry    = float(bitnet_score),
            bitnet_decision_at_entry = str(bitnet_decision),
            shadow_used              = shadow_used,
        )
        # ── [CH-cost-model-identity-stamp] ─────────────────────────────
        self.open_trade.cost_model_id           = self.cost_model_id
        self.open_trade.cost_model_params_hash  = self.cost_model_params_hash
        self.open_trade.risk_denominator_id     = self.risk_denominator_id
        # ── [CH-measurement-basis-declaration] ──────────────────────────
        self.open_trade.walk_kernel      = BACKTEST_WALK_KERNEL
        self.open_trade.reference_level  = self.reference_level
        self.open_trade.fill_model_id    = ENGINE_FILL_MODEL_ID
        self.open_trade.tie_break        = self.tie_break
        self.open_trade.sl_refloored     = _sl_was_refloored
        self.open_trade.cost_basis = (COST_BASIS_MEASURED if self.cost_model is not None
                                      else COST_BASIS_SIMULATED)
        self.open_trade.admission_net_inr = _nt_detail.get("net_inr")
        self.open_trade.admission_tax_rate = _nt_detail.get("tax_rate")
        if _reviewed_trade:
            from config_layer.reviewed_lifecycle import WALK_ID, FILL_ID
            self.open_trade.execution = trade.execution
            self.open_trade.walk_kernel = WALK_ID
            self.open_trade.fill_model_id = FILL_ID
            self.open_trade.risk_denominator_id = "net_ordinary_loss_price"
            self.open_trade.tie_break = "production"
            self.open_trade.reference_level = "sweep_extreme"
            assert self.open_trade.sl_price == trade.sl_price

    def on_tp1_filled(self, filled_at: datetime) -> None:
        """Record when the TP1 partial filled; the runner stays open."""
        if self.open_trade is not None and self.open_trade.tp1_filled_at is None:
            self.open_trade.tp1_filled_at = filled_at

    def on_trade_closed(
        self, trade: Trade, exit_price_raw: float,
        exit_reason: str, candle: Candle, candle_index: int,
        atr: float, spread_half: float,
        *, partial_fraction: Optional[float] = None, raw_is_runner: bool = False,
    ) -> Optional[TradeRecord]:
        """``partial_fraction`` = share already closed at TP1 when ``exit_price_raw`` is the
        TP1/runner blend. On the measured basis each leg is then priced by its own order:
        TP1 a limit fill, the runner by ``exit_reason``'s order type (RR-02).
        Forced closes pass ``raw_is_runner=True``: their raw price belongs only
        to the remaining quantity, so this authority retains the banked TP1 leg.
        """
        if self.open_trade is None:
            return None
        rec = self.open_trade
        if raw_is_runner:
            if partial_fraction is not None:
                raise ValueError("runner price and a pre-blended partial_fraction cannot both be supplied")
            partial_fraction = (trade.partial_fraction
                                if rec.tp1_filled_at is not None or trade.status == "TP1" else 0.0)
        if partial_fraction is not None and not (
                math.isfinite(partial_fraction) and 0.0 <= partial_fraction <= 1.0):
            raise ValueError(f"partial_fraction must be in [0,1], got {partial_fraction!r}")

        if raw_is_runner:
            exit_price_raw = (partial_fraction * rec.tp1_price
                              + (1.0 - partial_fraction) * exit_price_raw)
        direction = Direction.LONG if rec.direction == "LONG" else Direction.SHORT

        _s = 1.0 if direction == Direction.LONG else -1.0   # FR-053: spread adverse for either direction
        _policy = getattr(self, "reviewed_execution", None)
        _reviewed_trade = trade.execution is not None
        _fees_carry = 0.0
        rec.exit_order = exit_order_for_reason(exit_reason)
        rec.nights_held = (self._rollovers_crossed(rec.opened_at, candle.timestamp)
                           if rec.opened_at is not None else 0)
        _f = partial_fraction or 0.0
        _carry = 0.0
        if _reviewed_trade:
            if _policy is None:
                raise RuntimeError("reviewed trade without its execution cost policy")
            _exit = trade.execution.get("exit")
            if _exit is None:
                # Market close: end-of-data/gap/administrative exits pay market slippage.
                exit_fill, _reference, x_slip = _policy.exit_fill(trade, exit_price_raw, "MARKET_CLOSE")
                _exit = dict(kind="MARKET_CLOSE", reference=_reference, fill=exit_fill, slippage=x_slip)
                trade.execution["exit"] = _exit
            else:
                exit_fill, x_slip = _exit["fill"], _exit["slippage"]
                exit_price_raw = _exit["reference"] - (
                    2 * _policy.cost.half_spread if direction == Direction.SHORT else 0)
            _nights, _swap = _policy.carry(rec.opened_at, candle.timestamp, direction)
            _fees_carry = 2 * abs(_policy.cost.commission) - _swap
            trade.execution.update(swap_weighted_nights=_nights, swap_signed_price=_swap,
                                   swap_basis="CURRENT_RATE_BROKER_MIDNIGHT_PROXY",
                                   actual_swap_charged=None,
                                   commission_price=2 * abs(_policy.cost.commission))
            rec.execution = trade.execution
            if trade.status in ("OPEN", "TP1"):
                trade.status = "STOPPED" if "GAP" in exit_reason else "TIMEOUT"
                trade.closed_at = candle.timestamp
        elif self.cost_model is not None:
            # Measured basis: exit cost by the order type that closed each leg (limit target:
            # no slippage; stop: stop slippage; close-priced exit: market slippage).
            _exit_leg_cost = ((1.0 - _f) * self.cost_model.exit_leg_price(rec.exit_order)
                              + _f * self.cost_model.exit_leg_price("limit"))
            exit_fill = exit_price_raw - _s * _exit_leg_cost
            # The TP1 leg carries swap only until it filled; the runner until the close. Nights are WEIGHTED by
            # the broker's triple-swap rule (cost_model.swap_night_weight); rec.nights_held stays the honest count.
            _swap_nights = (self._swap_nights(rec.opened_at, candle.timestamp)
                            if rec.opened_at is not None else 0.0)
            _tp1_nights = _swap_nights
            if _f > 0.0 and rec.opened_at is not None:
                _tp1_nights = self._swap_nights(rec.opened_at, rec.tp1_filled_at or candle.timestamp)
            _leg_nights = (1.0 - _f) * _swap_nights + _f * _tp1_nights
            if rec.nights_held > 0:
                _swap = (self.cost_model.swap_long_per_night if direction == Direction.LONG
                         else self.cost_model.swap_short_per_night)
                if _swap is None:
                    rec.carry_status = "UNMEASURED"    # held overnight, swap not measured: flagged, not invented
                else:
                    rec.carry_status = "CHARGED"
                    _carry = abs(_swap) * _leg_nights if _swap < 0 else 0.0
                    exit_fill -= _s * _carry
        else:
            # [G1+G2] Realistic exit fill (legacy simulated basis)
            x_slip = (1.0 - _f) * self.slip.exit_slip(atr, direction)
            exit_fill = exit_price_raw + x_slip - _s * spread_half
            if rec.nights_held > 0:
                rec.carry_status = "UNMEASURED"

        rec.exit_price_fill = exit_fill
        rec.exit_reason     = exit_reason
        rec.closed_at       = candle.timestamp
        rec.candle_close    = candle_index

        # Pip calculations
        price_move_raw = (exit_price_raw - rec.entry_price_raw) if direction == Direction.LONG \
                         else (rec.entry_price_raw - exit_price_raw)
        price_move_net = (exit_fill - rec.entry_price_fill) if direction == Direction.LONG \
                         else (rec.entry_price_fill - exit_fill)

        if _reviewed_trade:
            price_move_net -= _fees_carry
            trade.execution["net_move_price"] = price_move_net
            trade.execution["gross_move_price"] = price_move_raw
            trade.execution["realized_net_r"] = price_move_net / trade.execution["ordinary_loss"]
        rec.pnl_pips_raw  = price_move_raw / self.pip_size
        rec.pnl_pips_net  = price_move_net / self.pip_size

        risk_pips = (trade.execution["ordinary_loss"] if _reviewed_trade else abs(rec.entry_price_fill - rec.sl_price)) / self.pip_size
        rec.pnl_rr_raw = (price_move_raw / self.pip_size) / risk_pips if risk_pips > 0 else 0.0
        rec.pnl_rr_net = (price_move_net / self.pip_size) / risk_pips if risk_pips > 0 else 0.0

        plan_risk = rec.plan_initial_risk
        if plan_risk is not None and math.isfinite(plan_risk) and plan_risk > 0:
            rec.pnl_r_gross = price_move_raw / plan_risk

        # Cost breakdown
        if _reviewed_trade:
            rec.slippage_pips = (trade.execution["entry_slippage"] + x_slip) / self.pip_size
            rec.spread_pips = 2 * _policy.cost.half_spread / self.pip_size
        elif self.cost_model is not None:
            _cm = self.cost_model
            _x_slip = _exit_leg_cost - _cm.half_spread - _cm.commission
            rec.slippage_pips   = (_cm.entry_slippage + _x_slip) / self.pip_size
            rec.spread_pips     = (_cm.half_spread * 2) / self.pip_size
            rec.commission_pips = (_cm.commission * 2) / self.pip_size
        else:
            rec.slippage_pips = abs(rec.entry_price_fill - rec.entry_price_raw - _s * spread_half) / self.pip_size \
                                + abs(x_slip) / self.pip_size
            rec.spread_pips   = (spread_half * 2) / self.pip_size

        # [Metrics V2 — Layer A→close] derive path efficiency from observed MFE/MAE.
        # Everything stays on the RAW (entry_price_raw) basis the MFE was tracked on,
        # so capture/giveback are consistent with the observed excursion and the
        # forward_walk oracle. realized_raw = price_move_raw (entry_raw-relative).
        p = rec.path
        risk_price_raw = abs(rec.entry_price_raw - rec.sl_price)
        if risk_price_raw > 0:
            p.mfe_rr = p.mfe_price / risk_price_raw
            p.mae_rr = p.mae_price / risk_price_raw
        if p.mfe_price > 0:
            p.capture_ratio = price_move_raw / p.mfe_price
            p.giveback      = (p.mfe_price - price_move_raw) / p.mfe_price
        _dur = rec.duration_candles
        if _dur > 0:
            p.time_efficiency = p.bars_to_peak / _dur
        if p.mfe_rr > 0:
            p.adverse_efficiency = abs(p.mae_rr) / p.mfe_rr

        # [G3] Apply to capital curve
        pnl_per_unit = (exit_fill - rec.entry_price_fill) if direction == Direction.LONG \
                       else (rec.entry_price_fill - exit_fill)
        self.cap.apply_trade(price_move_net if _reviewed_trade else pnl_per_unit, rec.position_size, tax_rate=self._tax_rate,
                             tax_basis=self._tax_basis, closed_at=rec.closed_at)
        rec.capital_after = self.cap.current_capital
        rec.pnl_inr_pre_tax = self.cap.last_pnl_pre_tax
        rec.tax_inr         = self.cap.last_tax
        rec.pnl_inr_net     = rec.pnl_inr_pre_tax - rec.tax_inr
        if self._tax_basis == TAX_BASIS_NET_PROFIT_INDIA_FY:
            # The trade's share of its year's tax (negative = credit), scaled into R.
            rec.pnl_rr_after_tax = (rec.pnl_rr_net * rec.pnl_inr_net / rec.pnl_inr_pre_tax
                                    if rec.pnl_inr_pre_tax else rec.pnl_rr_net)
        else:
            rec.pnl_rr_after_tax = (rec.pnl_rr_net * (1.0 - self._tax_rate)
                                    if rec.pnl_inr_pre_tax > 0 else rec.pnl_rr_net)
        # Automatic reconciliation: only where the admission estimate's own assumptions hold.
        # It checks COSTS, so the booked side is put in the admission's own per-trade tax form,
        # at the rate the admission priced with (the account rate; C8a.5 can set it apart from
        # the ledger rate). With equal rates this is pnl_inr_net under per_winning_trade.
        if (self.cost_model is not None and rec.admission_net_inr is not None
                and rec.admission_tax_rate is not None
                and rec.exit_reason == "TP2" and rec.nights_held == 0):
            booked_admission_form = (rec.pnl_inr_pre_tax * (1.0 - rec.admission_tax_rate)
                                     if rec.pnl_inr_pre_tax > 0 else rec.pnl_inr_pre_tax)
            rec.reconciliation_diff_inr = booked_admission_form - rec.admission_net_inr
            rec.reconciliation_status = (
                "MATCH" if abs(rec.reconciliation_diff_inr) <= RECONCILIATION_TOLERANCE_INR
                else "MISMATCH")
            if rec.reconciliation_status == "MISMATCH":
                self.log.warning(
                    "RECONCILIATION MISMATCH %s | booked=%.2f admission=%.2f diff=%.2f INR",
                    rec.trade_id, rec.pnl_inr_net, rec.admission_net_inr,
                    rec.reconciliation_diff_inr,
                )

        self.closed.append(rec)
        self.open_trade = None

        self.log.debug(
            f"CLOSE | {rec.trade_id} | {exit_reason} | "
            f"raw={rec.pnl_rr_raw:.2f}R net={rec.pnl_rr_net:.2f}R | "
            f"slip={rec.slippage_pips:.1f}p spread={rec.spread_pips:.1f}p | "
            f"capital={rec.capital_after:,.0f}"
        )
        return rec

    def _rollovers_crossed(self, opened_at: datetime, closed_at: datetime) -> int:
        """Market-day rollovers crossed while the position was open.

        A rollover is the close of a TRADING day (fx_metals: 17:00 New York, the usual broker
        rollover = the start of the next wall day). The start of wall day d is a rollover only
        when day d-1 was open, so the closed wall Sat/Sun add none: a Friday-to-Monday hold
        counts ONE (Friday's close). This is the honest COUNT of rollovers; the broker's triple-swap
        day is applied to the CHARGE by `_swap_nights`, not to this count.
        """
        return len(self._rollover_weekdays(opened_at, closed_at))

    def _rollover_weekdays(self, opened_at: datetime, closed_at: datetime) -> list:
        """Weekday (0 = Monday) of the wall day that each crossed rollover closes
        (``features.market_calendar.rollover_weekdays``, shared with research walks)."""
        from features.market_calendar import rollover_weekdays
        return rollover_weekdays(self.calendar, opened_at, closed_at)

    def _swap_nights(self, opened_at: datetime, closed_at: datetime) -> float:
        """Nights of swap charged: each rollover is one night, except the broker's triple-swap day.

        FundedNext (MT5): XAUUSD is charged 3x on the rollover that closes Wednesday (it carries the weekend),
        declared in the cost block as swap_triple_weekday / swap_triple_multiplier. Without a declared rule every
        rollover is one night (the old behaviour).
        """
        weight = getattr(self.cost_model, "swap_night_weight", None)
        days = self._rollover_weekdays(opened_at, closed_at)
        return float(sum(weight(day) for day in days)) if weight is not None else float(len(days))

    def on_rejected(self, reason: str, candle_index: int, ts: datetime,
                    state_path: list, risk_score: float = 0.0) -> None:
        self.rejections.append(RejectionRecord(
            candle_index=candle_index, timestamp=ts,
            reason=reason, state_path=state_path[:], risk_score=risk_score,
        ))

    def to_csv_rows(self) -> list[dict]:
        rows = []
        for r in self.closed:
            row = {
                "trade_id":          r.trade_id,
                "instrument":        r.instrument,
                "direction":         r.direction,
                "entry_raw":         r.entry_price_raw,
                "entry_fill":        r.entry_price_fill,
                "sl":                r.sl_price,
                "tp1":               r.tp1_price,
                "tp2":               r.tp2_price,
                "exit_fill":         r.exit_price_fill,
                "exit_reason":       r.exit_reason,
                "opened_at":         r.opened_at.isoformat() if r.opened_at else "",
                "closed_at":         r.closed_at.isoformat() if r.closed_at else "",
                "duration_candles":  r.duration_candles,
                "pnl_pips_raw":      round(r.pnl_pips_raw, 1),
                "pnl_pips_net":      round(r.pnl_pips_net, 1),
                "pnl_rr_raw":        round(r.pnl_rr_raw, 4),
                "pnl_rr_net":        round(r.pnl_rr_net, 4),
                "plan_initial_risk": r.plan_initial_risk,
                "pnl_r_gross":       None if r.pnl_r_gross is None else round(r.pnl_r_gross, 4),
                "slippage_pips":     round(r.slippage_pips, 2),
                "spread_pips":       round(r.spread_pips, 2),
                "cost_basis":        r.cost_basis,
                "exit_order":        r.exit_order,
                "commission_pips":   round(r.commission_pips, 2),
                "pnl_inr_pre_tax":   round(r.pnl_inr_pre_tax, 2),
                "tax_inr":           round(r.tax_inr, 2),
                "pnl_inr_net":       round(r.pnl_inr_net, 2),
                "admission_net_inr": ("" if r.admission_net_inr is None
                                      else round(r.admission_net_inr, 2)),
                "nights_held":       r.nights_held,
                "carry_status":      r.carry_status,
                "pnl_rr_after_tax":  round(r.pnl_rr_after_tax, 4),
                "reconciliation_status": r.reconciliation_status,
                "reconciliation_diff_inr": ("" if r.reconciliation_diff_inr is None
                                            else round(r.reconciliation_diff_inr, 4)),
                "capital_before":    round(r.capital_before, 2),
                "capital_after":     round(r.capital_after, 2),
                "position_size":     round(r.position_size, 2),
                "risk_score":        round(r.risk_score, 4),
                "session":           r.session,
                "day_of_week":       r.day_of_week,
                "hour_of_day":       r.hour_of_day,
                "htf_id":            r.htf_id,
                "candle_idx":        r.candle_open,
            }
            # ── Universe-A canonical features (35-dim, timestamp-keyed batch) ──
            row.update(r.features)

            # ── [Zero-Feature WARNING] ────────────────────────────────────────
            # If the timestamp-keyed batch lookup missed (wrong ts format or
            # CSV column mismatch), every canonical feature will be 0.0.
            # Detecting this here surfaces the problem in the log rather than
            # silently writing a useless all-zero row.
            _zero_count = sum(1 for v in r.features.values() if v == 0.0)
            _invalid_join = (set(r.features) != set(CANONICAL_FEATURES)
                             or any(not math.isfinite(float(v)) for v in r.features.values()))
            if _invalid_join:
                self.log.warning(
                    "ZERO FEATURES | trade=%s candle_open=%d "
                    "zero_count=%d/%d — batch timestamp lookup likely missed. "
                    "live_atr=%.6g (should be non-zero if engine is healthy).",
                    r.trade_id, r.candle_open,
                    _zero_count, len(r.features),
                    r.live_atr,
                )

            # ── Universe-B live audit columns (always from engine state) ─────
            # These are guaranteed non-zero whenever a trade fires because they
            # come directly from CRTEngine.get_live_metrics(), not a batch array.
            # live_atr lets you cross-check: sl_distance ≈ sl_atr_buffer × live_atr.
            row["live_atr"]             = round(r.live_atr,             8)
            row["live_ema_fast"]        = round(r.live_ema_fast,        8)
            row["live_ema_slow"]        = round(r.live_ema_slow,        8)
            row["cached_retest_depth"]  = round(r.cached_retest_depth,  6)
            row["cached_body_ratio"]    = round(r.cached_body_ratio,    6)
            row["cached_disp_strength"] = round(r.cached_disp_strength, 6)
            row["cached_session"]       = r.cached_session
            row["cached_double_sweep"]  = int(r.cached_double_sweep)
            # ── BitNet adaptive-threshold audit ──────────────────────────────
            row["bitnet_score_at_entry"]    = round(r.bitnet_score_at_entry, 6)
            row["bitnet_decision_at_entry"] = r.bitnet_decision_at_entry
            row["config_version"]       = r.config_version
            row["shadow_used"]          = int(r.shadow_used)
            row["cost_model_id"]        = r.cost_model_id
            row["cost_model_params_hash"] = r.cost_model_params_hash
            row["risk_denominator_id"]  = r.risk_denominator_id
            # ── [CH-measurement-basis-declaration] ───────────────────────────
            row["walk_kernel"]          = r.walk_kernel
            row["reference_level"]      = r.reference_level
            row["fill_model_id"]        = r.fill_model_id
            row["tie_break"]            = r.tie_break
            row["sl_refloored"]         = int(r.sl_refloored)
            # ── [Phase 3] Closed identity chain — trailing additive columns ─────
            # Appended AFTER every pre-existing column (incl. the feature block), so a
            # positional reader sees zero shifts; by-header readers pick them up by name.
            row["candidate_id"]        = r.candidate_id
            row["execution_intent_id"] = r.execution_intent_id
            if r.execution is not None:
                row["execution_trace"] = json.dumps(r.execution, sort_keys=True)
            rows.append(row)
        return rows


# ─────────────────────────────────────────────────────────────────
# METRICS ENGINE v2
# ─────────────────────────────────────────────────────────────────

@dataclass
class BacktestMetrics:
    instrument:            str   = "UNKNOWN"
    total_candles:         int   = 0
    gap_resets:            int   = 0    # [G4]
    total_setups:          int   = 0
    approved_trades:       int   = 0
    rejected_trades:       int   = 0
    wins:                  int   = 0
    losses:                int   = 0
    tp1_hits:              int   = 0
    tp2_hits:              int   = 0
    total_pnl_rr_raw:      float = 0.0
    total_pnl_rr_net:      float = 0.0   # [G1+G2] after costs
    max_drawdown_rr:       float = 0.0
    max_drawdown_pct:      float = 0.0   # [G3]
    max_win_streak:        int   = 0
    max_loss_streak:       int   = 0
    avg_trade_duration:    float = 0.0
    rejection_reasons:     dict  = field(default_factory=lambda: defaultdict(int))
    state_distribution:    dict  = field(default_factory=lambda: defaultdict(int))
    monthly_pnl:           dict  = field(default_factory=lambda: defaultdict(float))
    capital_curve:         dict  = field(default_factory=dict)   # [G3]
    distribution:          dict  = field(default_factory=dict)   # [G5]
    hard_drift_pauses:     int   = 0

    # ── ROI / returns telemetry (additive, measure-only) ──────────────────────
    gross_win_rr:          float = 0.0
    gross_loss_rr:         float = 0.0   # negative (sum of losing pnl_rr_net)
    profit_factor:         float = 0.0
    total_return_pct:      float = 0.0
    annualized_return_pct: float = 0.0
    return_to_max_dd:      float = 0.0
    trades_per_month:      float = 0.0   # span-derived frequency (Goal Layer)
    funnel_counts:         dict  = field(default_factory=dict)   # CRT-state funnel

    # ── [G3 2026-09-10] resolved HTF-clock provenance ──────────────────────────
    # The RUN's own resolved config values — not the module-level PROD_VERSION/
    # ACTIVE_VERSION, which can differ from what a specific archived run actually used
    # (see G4: the chart tab was stamping the CURRENT active config's version+hash on
    # states produced by a run recorded under a different config).
    htf_candles_per_range: int   = 0
    htf_clock_basis:       str   = "count"
    htf_reset_exempt_sweep: bool = False   # [K23 F4] stamped so a run is self-describing
    htf_reset_exempt_displacement: bool = False   # stamped so a run is self-describing
    sl_anchor:              str  = "displacement"   # [K23 F3] stamped so a run is self-describing
    session_window_basis:   str  = "broker_static"  # [K23 F2] stamped so a run is self-describing
    target_policy:          str  = "fixed_r"        # [STORY-83.11] stamped so a run is self-describing
    trade_ttl_candles:      Optional[int] = None    # [STORY-83.11] stamped so a run is self-describing
    construction_route: Optional[str] = None  # stamped by the actual runner, never inferred
    entry_semantics:        str  = "approval_bar_legacy"  # [entry-chain 2026-10-01] stamped
    retest_stop_guard:      bool = False                  # [entry-chain 2026-10-01] stamped

    # ── [CH-run-identity-range-folder-manifest] corpus time range consumed ──────
    # First/last walked candle timestamps (as streamed, warmup included), so the
    # run's summary carries exactly the corpus it RAN on. "" when nothing walked.
    corpus_start:         str   = ""
    corpus_end:           str   = ""

    @property
    def win_rate(self) -> float:
        t = self.wins + self.losses
        return self.wins / t if t > 0 else 0.0

    @property
    def avg_rr_net(self) -> float:
        t = self.wins + self.losses
        return self.total_pnl_rr_net / t if t > 0 else 0.0

    @property
    def approval_rate(self) -> float:
        t = self.approved_trades + self.rejected_trades
        return self.approved_trades / t if t > 0 else 0.0

    def to_dict(self) -> dict:
        return {
            "instrument":          self.instrument,
            "total_candles":       self.total_candles,
            "gap_resets":          self.gap_resets,
            "total_setups":        self.total_setups,
            "approved_trades":     self.approved_trades,
            "rejected_trades":     self.rejected_trades,
            "approval_rate":       round(self.approval_rate, 4),
            "win_rate":            round(self.win_rate, 4),
            "avg_rr_net":          round(self.avg_rr_net, 4),
            "total_pnl_rr_raw":    round(self.total_pnl_rr_raw, 4),
            "total_pnl_rr_net":    round(self.total_pnl_rr_net, 4),
            "max_drawdown_rr":     round(self.max_drawdown_rr, 4),
            "max_drawdown_pct":    round(self.max_drawdown_pct, 4),
            "max_win_streak":      self.max_win_streak,
            "max_loss_streak":     self.max_loss_streak,
            "tp1_hits":            self.tp1_hits,
            "tp2_hits":            self.tp2_hits,
            "avg_trade_duration":  round(self.avg_trade_duration, 1),
            "rejection_reasons":   dict(self.rejection_reasons),
            "state_distribution":  dict(self.state_distribution),
            "monthly_pnl":         {k: round(v, 4) for k, v in self.monthly_pnl.items()},
            "capital_curve":       self.capital_curve,
            "distribution":        self.distribution,
            # ── ROI / returns telemetry (additive, measure-only) ──────────────
            "total_return_pct":      round(self.total_return_pct, 6),
            "annualized_return_pct": round(self.annualized_return_pct, 6),
            "profit_factor":         round(self.profit_factor, 4),
            "return_to_max_dd":      round(self.return_to_max_dd, 4),
            "trades_per_month":      round(self.trades_per_month, 4),
            "gross_win_rr":          round(self.gross_win_rr, 4),
            "gross_loss_rr":         round(self.gross_loss_rr, 4),
            "funnel_counts":         dict(self.funnel_counts),
            "config_version":      PROD_VERSION,
            "htf_candles_per_range": self.htf_candles_per_range,   # [G3]
            "htf_clock_basis":       self.htf_clock_basis,         # [G3]
            "htf_reset_exempt_sweep": self.htf_reset_exempt_sweep, # [K23 F4]
            "htf_reset_exempt_displacement": self.htf_reset_exempt_displacement,
            "sl_anchor":             self.sl_anchor,               # [K23 F3]
            "session_window_basis":  self.session_window_basis,    # [K23 F2]
            "target_policy":         self.target_policy,           # [STORY-83.11]
            "trade_ttl_candles":     self.trade_ttl_candles,       # [STORY-83.11]
            "entry_semantics":       self.entry_semantics,         # [entry-chain 2026-10-01]
            "construction_route": self.construction_route,
            "retest_stop_guard":     self.retest_stop_guard,       # [entry-chain 2026-10-01]
            "corpus_start":          self.corpus_start,            # [CH-run-identity-range-folder-manifest]
            "corpus_end":            self.corpus_end,
        }


# ── [Metrics V2 — Layer B] pure aggregation helpers (mirrored by metrics_oracle) ──
# These define the EXACT math the independent oracle must reproduce for parity, so
# keep them simple and dependency-free. _v2_percentile uses numpy-style linear
# interpolation on the sorted sample (rank = p/100*(n-1)).
def _v2_mean(xs: list[float]) -> Optional[float]:
    return sum(xs) / len(xs) if xs else None


def _v2_percentile(xs: list[float], p: float) -> Optional[float]:
    if not xs:
        return None
    s = sorted(xs)
    if len(s) == 1:
        return float(s[0])
    rank = (p / 100.0) * (len(s) - 1)
    lo = int(rank)
    hi = min(lo + 1, len(s) - 1)
    frac = rank - lo
    return float(s[lo] + (s[hi] - s[lo]) * frac)


def _resolve_exit(
    action: str, t, trade_status: str, candle: "Candle",
    partial_tp_enabled: bool, partial_tp_fraction: float,
    *, tp1_filled_this_bar: bool = False,
) -> tuple[float, str]:
    """Resolve (exit_raw, reason) for a closing TRADE_* action from CRTEngine.process_candle.

    Exact-matched on `action == "TRADE_STOPPED_STRUCTURAL"` first — NOT folded into the
    substring-matched "STOPPED" branch below — because a structural kill
    (ExecutionEngine.close_structural(), crt_engine_v2.py:2523-2547, the SEM-021
    displacement-origin-invalidation exit) is a materially different event from an ordinary
    stop-loss touch (ExecutionEngine.update_trade()). close_structural's own docstring is
    explicit that it "Books at exit_price (the bar CLOSE), never at the displacement origin —
    booking at the origin would assume a fill at a level the bar may never have offered"; the SL
    price is exactly that kind of assumed level for this exit type, so booking a structural kill
    at t.sl_price under the reason "STOPPED" would both misprice it and erase the distinction
    from the ledger. Extracted to a pure function so this dispatch logic is unit-testable
    without a full BacktestRunner loop — see tests/test_displacement_origin_kill.py.
    """
    if action == "TRADE_STOPPED_STRUCTURAL":
        # F-123: preserve either an earlier partial or the engine-reported fill this bar.
        if (trade_status == "TP1" or tp1_filled_this_bar) and partial_tp_enabled:
            # Mirrors close_structural's own TP1-status accounting (crt_engine_v2.py:2537-2539):
            # the partial fill is kept, only the runner is closed — at the bar's close.
            exit_raw = (
                partial_tp_fraction * t.tp1_price
                + (1.0 - partial_tp_fraction) * candle.close
            )
            return exit_raw, "TP1_STRUCTURAL_STOP"
        return candle.close, "STOPPED_STRUCTURAL"
    if action == "TRADE_TIMEOUT":
        # [STORY-83.11 §6, §10 Q3c] TIMEOUT_MARK_TO_CLOSE: books at the bar's own close, exactly
        # like STOPPED_STRUCTURAL — a deadline is not a level the market ever quoted, so there
        # is no "exit price" to blend toward other than the close itself. Same TP1-partial
        # accounting as STOPPED_STRUCTURAL: the partial stays booked, only the runner leg blends.
        if trade_status == "TP1" and partial_tp_enabled:
            exit_raw = (
                partial_tp_fraction * t.tp1_price
                + (1.0 - partial_tp_fraction) * candle.close
            )
            return exit_raw, "TP1_TIMEOUT"
        return candle.close, "TIMEOUT"
    if action == "TRADE_UNCONFIRMED":
        # [entry-chain 2026-10-01, entry_semantics="resting_order"] A resting order whose setup was
        # not confirmed is flattened at the bar's own CLOSE (ExecutionEngine.close_unconfirmed) --
        # like a timeout, no level the market quoted, so the close is the only price to book. Same
        # TP1-partial accounting as TIMEOUT: a banked partial stays, only the runner leg blends.
        if trade_status == "TP1" and partial_tp_enabled:
            exit_raw = (
                partial_tp_fraction * t.tp1_price
                + (1.0 - partial_tp_fraction) * candle.close
            )
            return exit_raw, "TP1_UNCONFIRMED"
        return candle.close, "UNCONFIRMED"
    if "STOPPED" in action:
        if trade_status == "TP1" and partial_tp_enabled:
            # Runner stopped at breakeven; blend exit = f@TP1 + (1-f)@entry.
            # f is execution_planner.partial_tp_fraction (was a hardcoded 0.5
            # while the config key was strict-read at :1854 and then discarded —
            # a config illusion: editing the key had zero effect on output).
            exit_raw = (
                partial_tp_fraction * t.tp1_price
                + (1.0 - partial_tp_fraction) * t.sl_price
            )
            return exit_raw, "TP1_BE_STOP"
        # A resting stop cannot fill better than the market: when the bar OPENS beyond the stop (an
        # opening gap), the stop fills at that open (audit 2026-11-25 m2).
        _long = getattr(t.direction, "value", t.direction) == "LONG"
        if (_long and candle.open < t.sl_price) or ((not _long) and candle.open > t.sl_price):
            return candle.open, "STOPPED"
        return t.sl_price, "STOPPED"
    if "TP2" in action:
        if trade_status == "TP1" and partial_tp_enabled:
            # Runner reached TP2; blend exit = f@TP1 + (1-f)@TP2 (same key as above)
            exit_raw = (
                partial_tp_fraction * t.tp1_price
                + (1.0 - partial_tp_fraction) * t.tp2_price
            )
            return exit_raw, "TP1_TP2"
        return t.tp2_price, "TP2"
    return t.tp1_price, "TP1"


def _planned_rr(t) -> Optional[float]:
    """Planned reward:risk from the entry/SL/TP1 geometry (direction-agnostic via
    abs). None when the risk leg is degenerate."""
    risk = abs(t.entry_price_raw - t.sl_price)
    if risk <= 0:
        return None
    return abs(t.tp1_price - t.entry_price_raw) / risk


def _planned_rr_tp2(trade: TradeRecord) -> Optional[float]:
    """Planned final-target reward:risk, measured against the original plan stop."""
    risk = getattr(trade, "plan_initial_risk", None)
    if risk is None or not math.isfinite(risk) or risk <= 0:
        return None
    return abs(trade.tp2_price - trade.entry_price_raw) / risk


def _top_n_contribution_pct(rrs: list[float], n: int = 5) -> Optional[float]:
    """Share of GROSS winning R contributed by the top-n winners (concentration)."""
    wins = sorted((r for r in rrs if r > 0), reverse=True)
    gross = sum(wins)
    if gross <= 0:
        return None
    return sum(wins[:n]) / gross


class MetricsEngine:
    def __init__(self, instrument: str, *, bar_minutes: Optional[int] = None):
        self.instrument = instrument
        self.dist = DistributionAnalyser()
        # FR-055: the run's bar length drives years/weeks. None keeps the declared
        # backtest_telemetry.bar_minutes (M15) for callers that do not know their timeframe.
        self.bar_minutes = bar_minutes if bar_minutes is not None else _BT_TELEMETRY["bar_minutes"]

    def compute(
        self, journal: TradeJournal, capital: CapitalCurve,
        total_candles: int, state_counts: dict, gap_resets: int,
        htf_candles_per_range: int = 0, htf_clock_basis: str = "count",
        htf_reset_exempt_sweep: bool = False,
        htf_reset_exempt_displacement: bool = False,
        sl_anchor: str = "displacement",
        session_window_basis: str = "broker_static",
        target_policy: str = "fixed_r",
        trade_ttl_candles: Optional[int] = None,
        entry_semantics: str = "approval_bar_legacy",
        retest_stop_guard: bool = False,
        span_minutes: Optional[float] = None,
    ) -> BacktestMetrics:
        trades = journal.closed
        m = BacktestMetrics(instrument=self.instrument)
        m.total_candles    = total_candles
        m.gap_resets       = gap_resets
        m.htf_candles_per_range = htf_candles_per_range   # [G3]
        m.htf_clock_basis       = htf_clock_basis         # [G3]
        m.htf_reset_exempt_sweep = htf_reset_exempt_sweep  # [K23 F4]
        m.htf_reset_exempt_displacement = htf_reset_exempt_displacement
        m.sl_anchor              = sl_anchor               # [K23 F3]
        m.session_window_basis   = session_window_basis    # [K23 F2]
        m.target_policy          = target_policy           # [STORY-83.11]
        m.trade_ttl_candles      = trade_ttl_candles       # [STORY-83.11]
        m.entry_semantics        = entry_semantics         # [entry-chain 2026-10-01]
        m.retest_stop_guard      = retest_stop_guard       # [entry-chain 2026-10-01]
        m.approved_trades  = len(trades)
        m.rejected_trades  = len(journal.rejections)
        m.total_setups     = m.approved_trades + m.rejected_trades
        m.state_distribution = dict(state_counts)
        for r in journal.rejections:
            m.rejection_reasons[r.reason] += 1
        m.capital_curve = capital.to_dict()
        m.funnel_counts = dict(state_counts)   # CRT-state funnel for sweep attribution

        if not trades:
            self._roi_block(m, trades, capital, total_candles, span_minutes)   # ROI on zero-trade run
            return m

        m.wins           = sum(1 for t in trades if t.pnl_rr_net > 0)
        m.losses         = sum(1 for t in trades if t.pnl_rr_net <= 0)
        # A partial-TP close is reported as "TP1_<final>" (TP1_TP2, TP1_BE_STOP, ...) once the TP1
        # partial is actually booked, so TP1 was reached for every TP1_* reason.
        m.tp1_hits       = sum(1 for t in trades
                               if t.exit_reason in ("TP1", "TP2") or t.exit_reason.startswith("TP1_"))
        m.tp2_hits       = sum(1 for t in trades if t.exit_reason in ("TP2", "TP1_TP2"))
        m.total_pnl_rr_raw = sum(t.pnl_rr_raw for t in trades)
        m.total_pnl_rr_net = sum(t.pnl_rr_net for t in trades)
        m.avg_trade_duration = sum(t.duration_candles for t in trades) / len(trades)
        m.max_drawdown_rr = self._max_dd_rr([t.pnl_rr_net for t in trades])
        m.max_drawdown_pct = capital.max_drawdown_pct
        m.max_win_streak, m.max_loss_streak = self._streaks([t.pnl_rr_net > 0 for t in trades])

        for t in trades:
            if t.opened_at:
                m.monthly_pnl[t.opened_at.strftime("%Y-%m")] += t.pnl_rr_net

        m.distribution = self.dist.analyse(trades)  # [G5]
        self._roi_block(m, trades, capital, total_candles, span_minutes)   # ROI / returns telemetry
        self._metrics_v2_block(m, trades)                    # [Metrics V2 — Layer B]
        return m

    def _roi_block(self, m: BacktestMetrics, trades: list,
                   cap: "CapitalCurve", total_candles: int,
                   span_minutes: Optional[float] = None) -> None:
        """Post-hoc ROI / returns telemetry. Additive, measure-only — never gated.

        Reads only t.pnl_rr_net per trade. PF uses gross win / |gross loss| in R;
        when there are no losses the inf-sentinel is stored and
        ``distribution["profit_factor_defined"]`` is False (the report prints "undefined").
        Rates (annualized return, trades per month / week) use ``span_minutes``, the
        CALENDAR time the run walked (first bar open to last bar close, weekends included),
        when the run passes it (audit 2026-11-25 M3: counting trading bars x bar minutes
        put a 92.8-day window at 61.6 days and inflated per-month rates ~1.5x). A caller
        without timestamps (unit tests) gets the bar-count span.
        """
        m.gross_win_rr  = sum(t.pnl_rr_net for t in trades if t.pnl_rr_net > 0)
        m.gross_loss_rr = sum(t.pnl_rr_net for t in trades if t.pnl_rr_net <= 0)  # ≤0
        if m.gross_loss_rr < 0:
            m.profit_factor = round(m.gross_win_rr / abs(m.gross_loss_rr), 4)
        else:
            m.profit_factor = _ROI_DEFAULTS["profit_factor_inf_sentinel"]
        if m.distribution is None:
            m.distribution = {}
        m.distribution["profit_factor_defined"] = bool(m.gross_loss_rr < 0)

        m.total_return_pct = cap.total_return_pct
        max_dd = cap.max_drawdown_pct
        m.return_to_max_dd = round(m.total_return_pct / max_dd, 6) if max_dd > 0 else 0.0

        # span-aware CAGR: years = walked calendar minutes / minutes-in-a-year
        span = (float(span_minutes) if span_minutes is not None and span_minutes > 0
                else float(total_candles * self.bar_minutes) if total_candles > 0 else 0.0)
        m.distribution["rate_span_basis"] = "calendar" if span_minutes is not None and span_minutes > 0 else "bar_count"
        years = span / (365 * 24 * 60)  # structural: 365 d × 24 h × 60 min calendar identity
        if years > 0 and (1.0 + m.total_return_pct) > 0:
            m.annualized_return_pct = (1.0 + m.total_return_pct) ** (1.0 / years) - 1.0
        else:
            m.annualized_return_pct = 0.0

        # span-derived trade frequency (Goal Layer): trades / calendar-month & week
        months = years * 12.0  # structural: months per year
        weeks  = span / (7 * 24 * 60)  # structural: 7 d × 24 h × 60 min calendar identity
        m.trades_per_month = round(m.approved_trades / months, 6) if months > 0 else 0.0
        m.trades_per_week  = round(m.approved_trades / weeks, 6) if weeks > 0 else 0.0

        # ── Goal Layer telemetry (additive, measure-only — never gates here) ──────
        planned_tp2 = [ratio for trade in trades if (ratio := _planned_rr_tp2(trade)) is not None]
        m.distribution["avg_planned_tp2_r"] = _v2_mean(planned_tp2)
        self._attach_goal_report(m)

    def _metrics_v2_block(self, m: BacktestMetrics, trades: list) -> None:
        """[Metrics V2 — Layer B] Aggregate RR / concentration / distribution /
        survival / efficiency telemetry from the closed-trade ledger. Additive,
        measure-only (mirrors _roi_block). Stored at m.distribution['metrics_v2']
        so the hot-loop dataclass stays lean (decision 5). Reproduced independently
        by metrics_oracle.metrics_v2_block for the parity gate."""
        if not trades:
            return
        rrs       = [t.pnl_rr_net for t in trades]
        planned   = [v for v in (_planned_rr(t) for t in trades) if v is not None]
        durations = [t.duration_candles for t in trades]
        # per-session counts (group by the trade's recorded session label)
        sessions: dict = defaultdict(int)
        for t in trades:
            sessions[t.session or "UNKNOWN"] += 1
        # survival / efficiency from the Layer-A path stats
        captures  = [t.path.capture_ratio for t in trades if t.path.capture_ratio is not None]
        givebacks = [t.path.giveback for t in trades if t.path.giveback is not None]
        time_eff  = [t.path.time_efficiency for t in trades if t.path.time_efficiency is not None]
        adv_eff   = [t.path.adverse_efficiency for t in trades if t.path.adverse_efficiency is not None]
        btp       = [t.path.bars_to_peak for t in trades]
        mfe_rrs   = [t.path.mfe_rr for t in trades]
        mae_rrs   = [t.path.mae_rr for t in trades]

        def _r(x):
            return None if x is None else round(x, 6)

        m.distribution["metrics_v2"] = {
            "rr": {
                "avg_realized_rr": _r(_v2_mean(rrs)),
                "avg_planned_rr":  _r(_v2_mean(planned)),
                "median_rr":       _r(_v2_percentile(rrs, 50)),  # structural: percentile level is encoded in the output key name
                "rr_p10":          _r(_v2_percentile(rrs, 10)),  # structural: percentile level is encoded in the output key name
                "rr_p50":          _r(_v2_percentile(rrs, 50)),  # structural: percentile level is encoded in the output key name
                "rr_p90":          _r(_v2_percentile(rrs, 90)),  # structural: percentile level is encoded in the output key name
            },
            "concentration": {
                "largest_winner_rr": _r(max((r for r in rrs if r > 0), default=0.0)),
                "largest_loser_rr":  _r(min((r for r in rrs if r <= 0), default=0.0)),
                "top5_win_contribution_pct": _r(_top_n_contribution_pct(rrs, _BT_TELEMETRY["top_n_win_contribution"])),  # structural: percentile level is encoded in the output key name
            },
            "distribution": {
                "trades_per_week":    m.trades_per_week,
                "trades_per_month":   m.trades_per_month,
                "trades_per_session": dict(sessions),
                "median_duration":    _r(_v2_percentile(durations, 50)),  # structural: percentile level is encoded in the output key name
            },
            "survival": {
                "median_capture_ratio": _r(_v2_percentile(captures, 50)),  # structural: percentile level is encoded in the output key name
                "median_giveback":      _r(_v2_percentile(givebacks, 50)),  # structural: percentile level is encoded in the output key name
                "median_bars_to_peak":  _r(_v2_percentile(btp, 50)),  # structural: percentile level is encoded in the output key name
                "mfe_rr_p50": _r(_v2_percentile(mfe_rrs, 50)),  # structural: percentile level is encoded in the output key name
                "mfe_rr_p90": _r(_v2_percentile(mfe_rrs, 90)),  # structural: percentile level is encoded in the output key name
                "mae_rr_p50": _r(_v2_percentile(mae_rrs, 50)),  # structural: percentile level is encoded in the output key name
                "mae_rr_p90": _r(_v2_percentile(mae_rrs, 90)),  # structural: percentile level is encoded in the output key name
            },
            "efficiency": {
                "median_time_efficiency":    _r(_v2_percentile(time_eff, 50)),  # structural: percentile level is encoded in the output key name
                "time_efficiency_p90":       _r(_v2_percentile(time_eff, 90)),  # structural: percentile level is encoded in the output key name
                "median_adverse_efficiency": _r(_v2_percentile(adv_eff, 50)),  # structural: percentile level is encoded in the output key name
            },
        }

    def _attach_goal_report(self, m: BacktestMetrics) -> None:
        """Compare measured metrics against the active GoalSpec and attach the
        report to `m.distribution["goal_report"]`. Measure-only: enforcement (if
        ever) lives in the promotion authority, never in this hot path. Failure to
        load/evaluate is non-blocking — telemetry must never break a backtest."""
        try:
            from config_layer.goal_validator import GoalValidator
            report = GoalValidator.evaluate({
                "trades_per_month": m.trades_per_month,
                "win_rate":         m.win_rate,
                "max_drawdown_pct": m.max_drawdown_pct,
                "expectancy_r":     m.avg_rr_net,   # realized E[R] in R units
                "avg_rr": (
                    round(planned_tp2_r, 9)
                    if (planned_tp2_r := m.distribution.get("avg_planned_tp2_r")) is not None
                    else None
                ),
            })
            m.distribution["goal_report"] = report.to_dict()
        except Exception as exc:   # pragma: no cover - telemetry must never block
            bt_log.warning("Goal report attach failed (non-blocking): %s", exc)

    def _max_dd_rr(self, pnl: list[float]) -> float:
        eq = peak = dd = 0.0
        for p in pnl:
            eq += p
            peak = max(peak, eq)
            dd = max(dd, peak - eq)
        return dd

    def _streaks(self, wins: list[bool]) -> tuple[int, int]:
        mw = ml = cw = cl = 0
        for w in wins:
            if w: cw += 1; cl = 0
            else: cl += 1; cw = 0
            mw = max(mw, cw); ml = max(ml, cl)
        return mw, ml


def _corpus_range_from_csv(filepath: Optional[str]) -> Optional[tuple[str, str]]:
    """[CH-run-identity-range-folder-manifest] First/last `timestamp` cell of the corpus CSV.

    Cheap two-row read (header + first data row; last row found by scanning backwards from
    EOF), so the run folder can carry the corpus range BEFORE the candle walk starts. The
    summary-level `corpus_start/end` come from the ACTUAL walked candles; this is the
    pre-walk estimate for folder naming. Returns None on any problem (no path, unreadable,
    no timestamp header) — callers fall back to the old unsuffixed folder name.
    """
    if not filepath:
        return None
    try:
        # CH-corpus-ssot (2026-10-08): the range is a property of the authoritative corpus.
        from data_ingestion.corpus_store import load as _load_corpus

        c = _load_corpus(filepath, sequence_check=False)
        return (c.start, c.end) if c.start and c.end else None
    except Exception:  # noqa: BLE001 — fail-open: old unsuffixed folder on any problem
        return None


# ─────────────────────────────────────────────────────────────────
# REPORT WRITER v2
# ─────────────────────────────────────────────────────────────────

class ReportWriter:
    def __init__(self, output_dir: str, instrument: str, run_id: str = None,
                 walked_range: tuple[str, str] | tuple[datetime, datetime] | None = None,
                 config_descriptor: str = "", lazy_folder: bool = False):
        """[CH-run-identity-range-folder-manifest]

        `run_id` stays optional for pre-existing callers (falls back to the old local
        naive-time mint, exactly as before).

        `walked_range` (formerly `corpus_range`) names the folder from the **walked first/last
        candle** (datetime or `"YYYY-MM-DD HH:MM:SS"` string; None-safe → no range suffix, the
        legacy base shape). It is an *input* from the caller post-walk; the writer never computes
        it here. Renamed from `corpus_range` so callers do not mistake the CSV pre-read for the
        walked truth.

        `config_descriptor` adds a `_<version>_<hash8>` suffix to the crafted folder name, so
        "same time range, different configs" runs land in DISTINCT, at-a-glance separable
        directories. Omitted when empty (backward compatible).

        `lazy_folder` skips the eager `mkdir(parents=True, exist_ok=True)` at construction. Call
        `finalize_folder(start, end)` after the walk to materialise the real folder under the
        walked-suffixed name. Default `False` keeps every existing non-`run()` caller byte-identical;
        the one `run()` caller uses `True`."""

        self.instrument = instrument
        if run_id is None:
            from datetime import datetime
            run_id = datetime.now().strftime("run_%Y%m%d_%H%M%S")
        self.run_id = run_id
        self._lazy_folder = bool(lazy_folder)
        self._cfg_descriptor = config_descriptor

        self.output_dir = Path(output_dir) / self._folder_stem(
            run_id, instrument, walked_range, config_descriptor)
        if not self._lazy_folder:
            self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _folder_stem(run_id: str, instrument: str,
                     walked_range: tuple[str, str] | tuple[datetime, datetime] | None = None,
                     config_descriptor: str = "") -> str:
        """One deterministic folder-name recipe: `run_<UTC>_<INSTR>` + optional
        `__<start8>..<end8>` + optional `_<config_descriptor>`.

        `walked_range` is the post-walk first/last candle (datetime or "YYYY-MM-DD HH:MM:SS",
        date8-normalized by slicing [:10] then stripping "-"). None or falsy → no range suffix
        (legacy base shape, e.g. run_20260916_172925_XAUUSD_<cfg_descriptor>). This is what
        `finalize_folder()` feeds; it is NOT a pre-walk CSV estimate — that lives in the manifest
        as `corpus_file_bounds` only.

        e.g. run_20260916_172925_XAUUSD__20240522..20260521_v2_htfcrt_2026_08_3ca7549e
        """
        stem = f"{run_id}_{instrument}"
        if walked_range and all(walked_range):
            _s = str(walked_range[0])[:10].replace("-", "")
            _e = str(walked_range[1])[:10].replace("-", "")
            if _s and _e:
                stem += f"__{_s}..{_e}"
        if config_descriptor:
            stem += f"_{config_descriptor}"
        return stem

    def _write_run_manifest(self, manifest: dict) -> str:
        """[CH-run-identity-range-folder-manifest] pure sink: write the per-run
        `run_manifest.json` pointer verbatim (never recompute a signed field here)."""
        p = self.output_dir / "run_manifest.json"
        target = p.with_name("run_manifest.pending.json") if "crt_artifact_binding" in manifest else p
        with open(target, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, default=str)
        if target != p:
            target.replace(p)
        return str(p)

    def write_all(self, metrics: BacktestMetrics, journal: TradeJournal,
                  events: list[dict], run_id: Optional[str] = None,
                  cost_model_id: str = "", cost_model_params_hash: str = "",
                  risk_denominator_id: str = "", run_identity: Optional[dict] = None
                  ) -> dict[str, str]:
        """`run_id` (2026-09-16, user-authorized): the canonical output-content id — see the
        call site's own comment in `BacktestRunner.run()` (F-101 context). Optional so any other
        existing caller of `write_all` is unaffected (stamps nothing when omitted).

        `cost_model_id` / `cost_model_params_hash` / `risk_denominator_id`
        (CH-cost-model-identity-stamp): stamped onto summary.json and report.txt.
        Optional/empty defaults keep any other caller unaffected.

        `run_identity` (EFAP, 2026-09-19): an already-minted identity record
        (6-field dict from `governance.run_identity.build_identity`). The writer is a pure
        SINK — it stamps the record verbatim, never recomputes status. When present it is
        written as `run_identity.json`, carried on summary.json + the report.txt header, and
        its `identity_status` is repeated on every trades.csv/events row so derived layers
        inherit the status of their source run."""
        paths = {}
        if run_identity:
            paths["identity"] = self._write_run_identity_manifest(run_identity)
        paths["summary"]    = self._write_summary(metrics, run_id, cost_model_id,
                                                  cost_model_params_hash, risk_denominator_id,
                                                  run_identity)
        paths["trades_csv"] = self._write_trades(journal, run_id, run_identity)
        paths["events"]     = self._write_events(events, run_id, run_identity)
        paths["report"]     = self._write_report(metrics, cost_model_id, run_identity)
        return paths

    def _write_run_identity_manifest(self, run_identity: dict) -> str:
        p = self.output_dir / "run_identity.json"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(run_identity, f, indent=2)
        return str(p)


    def finalize_folder(self, start: Any = None, end: Any = None) -> Path:
        """[CH-run-identity-range-folder-manifest] materialise the run dir (lazy mode).

        Recomputes the stem from the **walked first/last candle** (`start`/`end`: datetime or
        "YYYY-MM-DD HH:MM:SS" string; None or falsy → no range suffix, legacy base shape) and
        `mkdir`s the (now final) `self.output_dir`. Idempotent (None-safe, `exist_ok=True`).

        Called once, after the walk, BEFORE any artifact write — so every write lands inside the
        walked-suffixed folder. Replaces whatever stem was guessed at construction (in `run()`,
        construction was `lazy_folder=True`, so nothing was guessed — the dir did not exist).
        """
        self.output_dir = Path(self.output_dir.parent) / self._folder_stem(
            self.run_id, self.instrument, (start, end), self._cfg_descriptor or "")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        return self.output_dir

    def write_abort_marker(self, exc: BaseException) -> Path:
        """[CH-run-identity-range-folder-manifest] best-effort evidence of a run that did NOT
        reach the post-loop finish line (Python exceptions incl. KeyboardInterrupt / SystemExit).

        Writes `run_aborted.json` inside `self.output_dir`. Never masks the original exception —
        always returns the marker path only; the caller still re-raises `exc`.

        Marker contents include partial walked bounds (`walked_candles`, `walked_start_ts`,
        `walked_end_ts`) so triaging an aborted run does not require reading the log. A run that
        never reached a single candle has `walked_candles=0` and empty bounds (still an honest
        marker; the folder is a legacy-base shape, not a lied-about range).

        HARDCODED LIMIT: this covers Python exceptions only. An OOM / SIGKILL mid-walk runs no
        `except`/`finally`, so neither `finalize_folder` nor this marker fires — no folder, no
        trace on disk. The operator's `backtest_debug.log` / process logs are the only evidence for
        those kills. This is an accepted tradeoff of the lazy-folder design (see
        docs/architecture/run-identity-governance.md)."""
        try:
            import json as _json
            from datetime import datetime, timezone
            _d = {
                "run_id": self.run_id,
                "instrument": self.instrument,
                "aborted_at_utc": datetime.now(timezone.utc).isoformat(),
                "walked_candles": int(self._walked_candles or 0),
                "walked_start_ts": str(self._walked_first_ts) if self._walked_first_ts else "",
                "walked_end_ts": str(self._walked_last_ts) if self._walked_last_ts else "",
                "config_descriptor": getattr(self, '_cfg_descriptor', '') or "",
                "exception_type": (type(exc).__module__ + "." + type(exc).__qualname__) if type(exc).__module__ != "builtins" else type(exc).__name__,
                "exception_message": str(exc),
                "note": ("Python exception (incl. KeyboardInterrupt / SystemExit) — abort marker "
                         "written; hard kills (OOM/SIGKILL) leave no folder (lazy-folder tradeoff)."),
            }
            p = self.output_dir / "run_aborted.json"
            with open(p, "w", encoding="utf-8") as _f:
                _json.dump(_d, _f, indent=2, default=str)
            return p
        except Exception:  # noqa: BLE001 — marker is best-effort; never fail the re-raise path
            return Path(self.output_dir) / "run_aborted.json"
    def _write_summary(self, m: BacktestMetrics, run_id: Optional[str] = None,
                       cost_model_id: str = "", cost_model_params_hash: str = "",
                       risk_denominator_id: str = "", run_identity: Optional[dict] = None
                       ) -> str:
        p = self.output_dir / f"{self.instrument}_summary.json"
        d = m.to_dict()
        if run_id is not None:
            d["run_id"] = run_id
        # ── [CH-cost-model-identity-stamp] run-level cost/denominator identity ──
        if cost_model_id:
            d["cost_model_id"]           = cost_model_id
            d["cost_model_params_hash"]  = cost_model_params_hash
            d["risk_denominator_id"]     = risk_denominator_id
        if m.entry_semantics == "reviewed_next_quote":
            d.update(walk_kernel="reviewed_fixed_structural", fill_model_id="next_open_bidask_proxy",
                     quote_basis="OHLC_BID_PROXY", net_basis="DECLARED_COMPONENT_PROXY",
                     actual_broker_costs="UNKNOWN", exit_schedule="FULL_STRUCTURAL_TARGET_FIXED_STOP")
        # ── [EFAP run-identity] full identity record on the summary carrier ──
        if run_identity:
            for _k in ("run_id", "config_version", "config_hash", "dataset_hash",
                       "artifact_timestamp", "identity_status", "crt_run_binding"):
                if _k in run_identity:
                    d[_k] = run_identity[_k]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
        return str(p)

    def _write_trades(self, journal: TradeJournal, run_id: Optional[str] = None,
                      run_identity: Optional[dict] = None) -> str:
        rows = journal.to_csv_rows()
        if not rows:
            return ""
        if run_id is not None:
            # Appended as the LAST key on each row dict — DictWriter derives its header
            # from rows[0].keys(), so this becomes the last CSV column, never shifting
            # any existing column's position for a by-header (or even positional) reader.
            rows = [dict(r, run_id=run_id) for r in rows]
        if run_identity and run_id is not None:
            # [EFAP] row-level identity_status carrier so derived reports inherit the
            # source run's status; appended after run_id (still trailing columns).
            rows = [dict(r, identity_status=run_identity.get("identity_status", "UNVERIFIED"))
                    for r in rows]
        if run_identity and run_identity.get("crt_run_binding"):
            rows = [dict(r, crt_package_sha256=run_identity["crt_run_binding"]["package_sha256"]) for r in rows]
        p = self.output_dir / f"{self.instrument}_trades.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader(); w.writerows(rows)
        return str(p)

    def _write_events(self, events: list[dict], run_id: Optional[str] = None,
                      run_identity: Optional[dict] = None) -> str:
        if not events:
            return ""
        p = self.output_dir / f"{self.instrument}_events.jsonl"
        with open(p, "w", encoding="utf-8") as f:
            for ev in events:
                if run_id is not None:
                    _rec = dict(ev, run_id=run_id)
                    if run_identity:  # [EFAP] status carrier on every event line
                        _rec["identity_status"] = run_identity.get("identity_status", "UNVERIFIED")
                        if run_identity.get("crt_run_binding"):
                            _rec["crt_package_sha256"] = run_identity["crt_run_binding"]["package_sha256"]
                else:
                    _rec = ev
                f.write(json.dumps(_rec) + "\n")
        return str(p)

    def _write_report(self, m: BacktestMetrics, cost_model_id: str = "",
                      run_identity: Optional[dict] = None) -> str:
        d = m.distribution
        cost = d.get("cost_analysis", {})
        cap  = m.capital_curve

        lines = [
            "═" * 65,  # structural: console report width (presentation)
            f"  CRT ENGINE BACKTEST v2 — {m.instrument}",
            "═" * 65,  # structural: console report width (presentation)
            "",
            "── COVERAGE ──────────────────────────────────────────────────",
            f"  Total candles:               {m.total_candles:>10,}",
            f"  Session gap resets:          {m.gap_resets:>10,}",
            f"  Total setups:                {m.total_setups:>10,}",
            f"  Approved / Rejected:         {m.approved_trades:>5,} / {m.rejected_trades:<5,}",
            f"  Approval rate:               {m.approval_rate:>10.1%}",
            "",
            "── PERFORMANCE (NET of costs) ────────────────────────────────",
            f"  Win rate:                    {m.win_rate:>10.1%}",
            f"  Avg RR (net):                {m.avg_rr_net:>10.2f}R",
            f"  Total PnL raw/net:           {m.total_pnl_rr_raw:>+6.2f}R / {m.total_pnl_rr_net:>+6.2f}R",
            f"  Cost drag:                   {m.total_pnl_rr_raw - m.total_pnl_rr_net:>+10.2f}R",
            f"  TP1 / TP2 hit rate:          {m.tp1_hits/max(m.approved_trades,1):.1%} / {m.tp2_hits/max(m.approved_trades,1):.1%}",
            # m1 (audit 2026-11-25): with no trades or no losing trade the stored value is the sentinel;
            # it is printed as undefined, never as a profit factor.
            f"  Profit factor (net R):       "
            + (f"{m.profit_factor:>10.2f}" if m.gross_loss_rr < 0 else "  undefined (no losing trade)"),
            "",
            "── RISK ──────────────────────────────────────────────────────",
            f"  Max drawdown (R):            {m.max_drawdown_rr:>10.2f}R",
            f"  Max drawdown (% equity):     {m.max_drawdown_pct:>10.1%}",
            f"  Max win / loss streak:       {m.max_win_streak:>4} / {m.max_loss_streak:<4}",
            f"  Avg trade duration:          {m.avg_trade_duration:>10.1f} candles",
            "",
            "── CAPITAL CURVE ─────────────────────────────────────────────",
            f"  Starting capital:            {cap.get('initial_capital', 0):>10,.0f}",
            f"  Final capital:               {cap.get('final_capital', 0):>10,.0f}",
            f"  Total return:                {cap.get('total_return_pct', 0):>10.1%}",
            "",
            "── TRADE COSTS ───────────────────────────────────────────────",
            f"  Total slippage:              {cost.get('total_slippage_pips', 0):>10.1f} pips",
            f"  Total spread:                {cost.get('total_spread_pips', 0):>10.1f} pips",
            f"  Avg cost per trade:          {cost.get('avg_cost_per_trade', 0):>10.1f} pips",
            f"  Raw vs Net PnL delta:        {cost.get('raw_vs_net_pnl_rr_delta', 0):>+10.2f}R",
            f"  Cost model applied:          {cost_model_id or '(unset)'}",
            "",
            "── SESSION BREAKDOWN ─────────────────────────────────────────",
        ]
        if run_identity:
            # ── [EFAP run-identity] header block (stamped verbatim; never recomputed) ──
            _idh = [
                "",
                "── RUN IDENTITY (EFAP) ────────────────────────────────────────",
                f"  run_id:               {run_identity.get('run_id', '')}",
                f"  config_version:       {run_identity.get('config_version', '')}",
                f"  config_hash:          {run_identity.get('config_hash', '')}",
                f"  dataset_hash:         {run_identity.get('dataset_hash', '')}",
                f"  artifact_timestamp:   {run_identity.get('artifact_timestamp', '')}",
                f"  identity_status:      {run_identity.get('identity_status', 'UNVERIFIED')}",
            ]
            lines[3:3] = _idh
        for sess, stats in sorted(d.get("session_breakdown", {}).items()):
            lines.append(
                f"  {sess:<12} {stats['trades']:>4} trades  "
                f"WR={stats['win_rate']:.0%}  PnL={stats['pnl_rr']:>+6.2f}R"
            )

        lines += ["", "── DAY OF WEEK ───────────────────────────────────────────────"]
        for day, stats in d.get("day_of_week_breakdown", {}).items():
            lines.append(
                f"  {day:<12} {stats['trades']:>4} trades  "
                f"WR={stats['win_rate']:.0%}  PnL={stats['pnl_rr']:>+6.2f}R"
            )

        corr = d.get("score_outcome_corr", 0)
        cluster = d.get("loss_clustering_score", 0)
        lines += [
            "",
            "── SIGNAL QUALITY ────────────────────────────────────────────",
            f"  Score→outcome correlation:   {corr:>10.3f}  (>0.2 = score predictive)",
            f"  Loss clustering score:       {cluster:>10.3f}  (<0.3 = well dispersed)",
        ]

        lines += ["", "── REJECTION BREAKDOWN ───────────────────────────────────────"]
        for reason, count in sorted(m.rejection_reasons.items(), key=lambda x: -x[1]):
            pct = count / m.rejected_trades if m.rejected_trades > 0 else 0
            lines.append(f"  {reason:<38} {count:>5} ({pct:.1%})")

        lines += ["", "── MONTHLY PnL ───────────────────────────────────────────────"]
        for month in sorted(m.monthly_pnl.keys()):
            pnl = m.monthly_pnl[month]
            bar = "█" * max(0, int(abs(pnl)))
            lines.append(f"  {month}  {'+'if pnl>=0 else '-'}{abs(pnl):.2f}R  {bar}")

        # Firm goal row (target_state_equation.md C10.5) and tolerated-failure counts: printed
        # from the summary's own values, never recomputed here.
        _fg = (m.distribution or {}).get("firm_goal")
        if _fg:
            lines += ["", "── FIRM GOAL (measure-only) ──────────────────────────────────"]
            if _fg.get("status") == "FAILED":
                lines.append(f"  not computed: {_fg.get('reason')}")
            else:
                _rp = _fg.get("replay") or {}
                _show = lambda v, fmt: "n/a" if v is None else format(v, fmt)
                lines += [
                    f"  {_fg['firm']} {_fg['program']}: target ${_fg['target_usd']:.0f}, "
                    f"{_fg['min_trading_days']} trading days, {_fg['period_calendar_days']} days",
                    f"  Closed trades          : {_fg['trades_closed']} over {_show(_fg['span_days'], '.1f')} days "
                    f"= {_show(_fg['trades_per_period'], '.2f')} per {_fg['period_calendar_days']} days",
                    f"  Win rate / break-even  : {_show(_fg['win_rate'], '.1%')} / {_show(_fg['breakeven_win_rate'], '.1%')}",
                    f"  Avg win / avg loss USD : {_show(_fg['avg_win_usd'], '.2f')} / {_show(_fg['avg_loss_usd'], '.2f')}",
                    f"  Trial replay           : {_rp.get('full_period_starts', 0)} full windows, "
                    f"{(_rp.get('full_period') or {}).get('PASS', 0)} pass, "
                    f"{(_rp.get('full_period') or {}).get('DAILY_BREACH', 0) + (_rp.get('full_period') or {}).get('OVERALL_BREACH', 0)} breach, "
                    f"{(_rp.get('full_period') or {}).get('TIMEOUT', 0)} time out",
                ]
                _sd = _fg.get("static_drawdown_usd") or {}
                if _sd:
                    lines.append(
                        f"  Loss from start USD    : closed {_show(_sd.get('closed'), '.2f')}, with open loss "
                        f"{_show(_sd.get('with_open_loss'), '.2f')} (firm max loss {_sd.get('max_loss_usd')})")
                lines.append("  Ledger above is NOT stopped at the max-loss floor; pass / breach = trial replay")
        _sw = (m.distribution or {}).get("swallowed_errors")
        if _sw:
            lines += ["", "── TOLERATED FAILURES (counted) ──────────────────────────────"]
            lines += [f"  {site:<38} {count:>5}" for site, count in _sw.items()]

        lines += ["", "═" * 65]  # structural: console report width (presentation)

        text = "\n".join(lines)
        p = self.output_dir / f"{self.instrument}_report.txt"
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return str(p)


# ─────────────────────────────────────────────────────────────────
# PHASE-5 SCORER STUB — injection anchor for phase5_calibration.py
# ─────────────────────────────────────────────────────────────────


# -----------------------------------------------------------------
# # [Phase-5] CALIBRATED GAUSSIAN SCORER — DYNAMIC LOADER
# Model params now live in models/gaussian_{version}.json and are loaded
# at runtime via core.model_registry.load_active_gaussian_scorer().
# The _P5_PARAMS literal and the injected scorer body are deprecated;
# phase5_calibration.py no longer writes to this file.
# -----------------------------------------------------------------

# DEPRECATED — kept empty for backwards compat with any external imports.
# Models load dynamically; see core.model_registry.GaussianScorer.
_P5_PARAMS: dict = {}


class CRTCalibratedScorer:
    """Backwards-compat shim. Delegates to core.model_registry's dynamic loader.

    Returns the active gaussian model (or NoOpScorer fallback) at construction
    time. .compute() is forwarded to the underlying scorer so callers that
    instantiate CRTCalibratedScorer() directly keep working.
    """

    def __init__(self):
        from core.model_registry import load_active_gaussian_scorer
        self._delegate = load_active_gaussian_scorer()
        self.version = getattr(self._delegate, "version", None)

    def compute(self, features, candle_idx, direction: str = "long"):
        return self._delegate.compute(features, candle_idx, direction=direction)


class CRTGaussianScorer:
    """Default no-op scorer. Replaced by CRTCalibratedScorer after phase5 --integrate.

    Signature matches CRTCalibratedScorer / EmaMomentumKernel duck-type:
    ``compute(features, candle_idx, direction=...)`` so the Phase-5 call site
    (``direction=_p5_dir``) never TypeErrors. direction is intentionally ignored —
    this scorer always returns None (no gate).
    """
    def compute(self, features: dict, candle_idx: int, direction: str = "long"):
        return None


# ─────────────────────────────────────────────────────────────────
# LEDGER PROVENANCE (§13 item8 / §9 — closes TradeProvenanceV1's zero-consumer gap)
# ─────────────────────────────────────────────────────────────────

def _model_version_string(pkg) -> str:
    """Compact single-string join of a StrategyPackage's model pins — fits
    TradeProvenanceV1.model_version (Optional[str]) without widening its schema."""
    if pkg is None:
        return ""
    parts = [f"{k}={v}" for k, v in pkg.model.items() if v is not None]
    return ";".join(parts)


def _build_provenance_base(instrument: str, strategy_id: str) -> dict:
    """Resolve the run-level provenance fields once (config version/hash, model
    pins, strategy id). Best-effort — never raises; a resolution failure just
    means those fields stay None on every trade this run opens."""
    from config_layer.production_config import get_prod_metadata

    base = {
        "config_version":    PROD_VERSION,
        "config_hash":       None,
        "promotion_version": PROD_VERSION,
        "model_version":     None,
        "strategy_id":       strategy_id or None,
    }
    try:
        meta = get_prod_metadata()
        base["config_hash"] = meta.get("config_hash")
    except Exception as _meta_exc:  # noqa: BLE001
        bt_log.debug("Provenance: get_prod_metadata failed: %s", _meta_exc)

    try:
        from strategies.strategy_registry import StrategyRegistry
        pkg = StrategyRegistry().resolve_for_instrument(instrument, name=(strategy_id or None))
        base["model_version"] = _model_version_string(pkg)
        if not strategy_id:
            base["strategy_id"] = pkg.name
    except Exception as _pkg_exc:  # noqa: BLE001
        bt_log.debug("Provenance: StrategyPackage resolution failed: %s", _pkg_exc)

    return base


# ─────────────────────────────────────────────────────────────────
# BACKTEST RUNNER v2
# ─────────────────────────────────────────────────────────────────

# ── CH-v3-unified-market-structure-v1 ──────────────────────────────────────────────────
# Canonical vector positions for the two CHoCH inputs, resolved from FEATURE_INDEX_MAP at
# import rather than written as literals, so a schema reorder moves them automatically instead
# of silently reading the wrong column (the failure class behind F-062/F-063).
from features.feature_schema import FEATURE_INDEX_MAP as _FEATURE_INDEX_MAP

_BOS_IDX = _FEATURE_INDEX_MAP["break_of_structure"]
_TREND_BIAS_IDX = _FEATURE_INDEX_MAP["trend_bias"]


def _crt_direction_to_int(direction: Direction) -> Optional[int]:
    """Map CRTEngine's string-valued Direction enum to EngineRunner's signed-int
    convention (1=LONG, -1=SHORT, None=no direction). `int(direction.value)` is a
    latent bug — Direction.value is "LONG"/"SHORT"/"NONE", not a number — see
    task_d0134aa6 / assistant_project.md 2026-09-30."""
    if direction == Direction.LONG:
        return 1
    if direction == Direction.SHORT:
        return -1
    return None


DEFAULT_SCORER_MODE = "calibrated"  # shared CLI/live invocation default


class BacktestRunner:
    def __init__(self, bt_config: BacktestConfig, csv_path: str = None,
                 skip_features: bool = False, overrides: dict | None = None,
                 prebuilt_features: tuple | None = None,
                 warmup_through_first_sweep: bool = False):
        """
        warmup_through_first_sweep — passed to FeaturePipeline unchanged (2026-11-21): the D1/W1 frames of
        the five-timeframe study stack start at their first sweep row (F-131 keeps the pre-sweep value of
        candles_since_sweep undefined). False (default) is the existing behaviour for every other caller.

        skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
        bar features (sweep_detected / candles_since_sweep / momentum_score) at every RETEST,
        so a run without the feature frame would silently reject every retest. Tuner workers
        pass `prebuilt_features` instead (build once per CSV with `export_features()`).

        prebuilt_features — the tuple returned by another runner's `export_features()` for the
        SAME csv_path: (feature_vectors, feature_ts_to_idx, resolver_extra_arrays). The
        FeaturePipeline is param-invariant for a CSV, so tuners compute it once and reuse it.

        overrides — dict of CLI flags that were explicitly set (e.g. {"--threshold": "0.75"}).
                    Recorded in the per-run config dump for full auditability.
        """
        self.cfg      = bt_config
        self.log      = bt_log
        self._recorded_founding_source = None
        self._typed_founding_provenance = None
        validate_construction_route(bt_config.construction_route, bt_config.decider, bt_config.entry_semantics)
        self._shared_construction_selected = bt_config.construction_route == "shared_native"
        # F-057 fix (2026-07-29, target-strategy-architecture.md sec13 item1): a caller
        # that constructs BacktestConfig without an explicit crt_config used to fall back
        # to the bare router profile (ConfigBuilder.build — 5 hardcoded keys, no params/
        # crt_engine merge), silently diverging from the CLI path's governed
        # load_prod_config_from_registry(). That fallback is now the SAME governed loader,
        # so every programmatic caller (tuner workers, diagnostics, portfolio_validation,
        # research adapters) gets the identical CRTConfig the CLI would build for the same
        # instrument. instrument is required — no silent "EURUSD" default (F-057 sec14.A).
        if bt_config.crt_config is not None:
            self.crt_cfg = bt_config.crt_config
        else:
            if not bt_config.instrument or bt_config.instrument == "UNKNOWN":
                raise ValueError(
                    "BacktestRunner: bt_config.crt_config is None and bt_config.instrument "
                    f"is unset ({bt_config.instrument!r}) — cannot resolve a governed CRTConfig. "
                    "Pass an explicit instrument or crt_config (F-057: no silent EURUSD default)."
                )
            self.crt_cfg = load_prod_config_from_registry(PROD_VERSION, bt_config.instrument)

        # P2 F-057: product path refuses ROUTER_BASE / SCHEMA / UNKNOWN unless escape hatch.
        from config_layer.crt_config_provenance import assert_product_crt_config

        assert_product_crt_config(
            self.crt_cfg,
            context="BacktestRunner",
            allow_router_base=bool(
                bt_config.allow_router_crt_config
            ),
        )

        # ── Ledger provenance base (§13 item8 / §9 — TradeProvenanceV1) ────────
        # Resolved once per run (strategy/model pins don't change mid-backtest).
        # Best-effort: a resolution failure degrades to None fields rather than
        # aborting the run — provenance is captured best-effort, never blocking
        # (see journal.trade_provenance_v1_0 module docstring).
        self._provenance_base = _build_provenance_base(bt_config.instrument, bt_config.strategy_id)

        # R3 Dataset Identity admission (fail-closed rewrite + hash/range for bound M15).
        if csv_path:
            try:
                # CH-corpus-ssot (2026-10-08): the run's ONE corpus. Features, the candle
                # stream, row counts, ranges and every sidecar hash derive from this object.
                from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
                self.corpus = _load_corpus(csv_path, bt_config.instrument, timeframe=bt_config.timeframe, sequence_check=False)
                csv_path = self.corpus.path
            except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
                raise DatasetIntegrityError(
                    f"corpus admission failed (R3 fail-closed): {exc}"
                ) from exc
        else:
            self.corpus = None
        # CH-corpus-clock-contract-v1: candles/feature frames are canonical UTC; the MARKET
        # calendar (where the trading day starts) comes from the instrument, never the broker.
        if self.corpus is not None:
            self.calendar = self.corpus.calendar
        else:
            from features.market_calendar import UTC_CALENDAR
            self.calendar = UTC_CALENDAR     # programmatic no-CSV path: constructed UTC candles
        self.csv_path = csv_path
        self._overrides: dict = overrides or {}

        # Coin-level log init — creates logs/run_{RUN_ID}/{instrument}/ and
        # attaches FileHandlers to all flow loggers and engine loggers.
        # MUST run before FeaturePipeline so the very first log messages land
        # in the coin-scoped directory rather than being lost to console-only.
        from utils.logging_config import init_coin_logging, RUN_ID as _RUN_ID
        init_coin_logging(bt_config.instrument)
        from utils.sweep_trace_logger import SweepTraceLogger
        self._sweep_tracer = SweepTraceLogger(run_id=_RUN_ID, instrument=bt_config.instrument)

        self.feature_vectors = None
        self.feature_ts_to_idx: dict = {}  # timestamp → row-index in feature_vectors
        # T-16: recorded so the replay loop can tell "no features by construction" from
        # "features expected but absent" — only the latter is a contract failure.
        # TWO legitimate no-feature modes, both of which must keep zero-filling:
        #   * skip_features=True      — tuner workers that never read feature columns
        #   * no csv_path at all      — the programmatic BacktestRunner(cfg) path used by the
        #                               tuner / embedders / tests (F-057), which streams candles
        #                               from a caller-supplied iterator and never builds a frame
        # The __init__ warmup assert below is likewise scoped to the expected case, so the
        # replay-loop predicate must match it exactly or the two disagree.
        if skip_features:
            raise ValueError(
                "BacktestRunner(skip_features=True) is refused (EPIC-84 A3b): the CRT engine needs "
                "each bar's canonical features at RETEST. Build the frame once with "
                "BacktestRunner(cfg, csv_path=...).export_features() and pass it as "
                "prebuilt_features= to every trial."
            )
        self._features_expected = bool(self.csv_path)
        if prebuilt_features is not None:
            if not self.csv_path:
                raise ValueError("prebuilt_features requires the csv_path it was built from")
            (self.feature_vectors, self.feature_ts_to_idx,
             self._resolver_extra_arrays) = prebuilt_features
        elif self.csv_path:
            try:
                from features.feature_pipeline import FeaturePipeline
                raw_df = self.corpus.frame()   # CH-corpus-ssot: same bytes as the candle stream
                # Normalise headers so FeaturePipeline always sees lowercase names
                raw_df.columns = [c.strip().lower() for c in raw_df.columns]
                # Merge split date+time columns into a single "timestamp" column
                if "timestamp" not in raw_df.columns:
                    if "date" in raw_df.columns and "time" in raw_df.columns:
                        raw_df["timestamp"] = (
                            raw_df["date"].astype(str) + " " + raw_df["time"].astype(str)
                        )
                    elif "date" in raw_df.columns:
                        raw_df["timestamp"] = raw_df["date"]
                # Fail fast on a malformed source before any feature work.
                # (FeaturePipeline re-runs full value validation internally.)
                require_ohlcv_columns(raw_df.columns, source=f"Historical dataset {self.csv_path}")
                _validate_gap_reset_vs_bar_size(self.cfg, raw_df["timestamp"])   # CH-timeframe-ssot-v1 G2
                pipeline = FeaturePipeline(raw_df, calendar=self.calendar, timeframe=self.cfg.timeframe,
                                           warmup_through_first_sweep=bool(warmup_through_first_sweep))   # G3 inside
                enriched_df, self.feature_vectors = pipeline.run()
                # CH-v4-dual-construction-crt-trace-2026-08-30: `CRTStateResolver.resolve()`
                # requires 3 non-canonical, non-vector columns FeaturePipeline already computes
                # and `enriched_df` already carries, but which `CANONICAL_FEATURES`/
                # `self.feature_vectors` never included (they are not part of the 48-dim
                # vector). Retained ADDITIVELY here — this does not touch `feature_vectors` or
                # `feature_ts_to_idx`, the objects every parity-sensitive lookup (trade-open,
                # `_bar_structure_choch_inputs`) already depends on. Absent gracefully: a
                # missing column here degrades `_construction_trace_feature_dict` to None
                # (recorded as NO_FEATURES) rather than fabricating a 0.0 the resolver's own
                # supply-contract check exists specifically to forbid.
                self._resolver_extra_arrays = {
                    c: (enriched_df[c].to_numpy() if c in enriched_df.columns else None)
                    for c in ("displacement_flag", "retest_flag", "rsi_state")
                }
                # Strategy-only swing PRICES (FM-066/067, D-1). Kept OUT of _resolver_extra_arrays on
                # purpose: that dict is hashed into the run binding and is the resolver supply set.
                # Strategy context (features.strategy_context, the ONE producer): swing prices,
                # Bollinger bands, FM-142 zone bounds, FM-140/141 untaken levels. Strategy-only,
                # kept out of _resolver_extra_arrays (that dict is hashed into the run binding).
                from features.strategy_context import context_arrays as _ctx_arrays
                self._strategy_swing_arrays = _ctx_arrays(enriched_df, pipeline._fp_cfg["swing_window"])
                # Build O(1) timestamp → row-index lookup.
                # This replaces the broken candle_idx integer lookup which suffered from:
                #   (a) 1-based vs 0-based offset, and
                #   (b) NaN-warmup rows dropped by finalize() shifting every index by ~50.
                _ts_series = pd.to_datetime(enriched_df["timestamp"])
                self.feature_ts_to_idx = {
                    ts.strftime("%Y-%m-%d %H:%M:%S"): i
                    for i, ts in enumerate(_ts_series)
                }
                _sample_keys = list(self.feature_ts_to_idx.keys())[:3]
                bt_log.info(
                    "FeaturePipeline built: %d rows | first 3 ts keys: %s",
                    len(self.feature_ts_to_idx), _sample_keys,
                )
                # ── T-16: warmup coupling (closes the two-declarations split-brain) ──
                # finalize() dropped `required_warmup_rows()` leading rows; any candle the
                # replay loop processes before that index has NO feature row behind it. The
                # loop's own skip is `cfg.warmup_candles`, which was an unrelated literal.
                # Resolve the true value and refuse to start if the configured skip is shorter,
                # rather than discovering it as a lookup miss 30 bars later.
                from features.feature_pipeline import required_warmup_rows
                _pipeline_warmup = required_warmup_rows()
                if int(self.cfg.warmup_candles) < _pipeline_warmup:
                    raise FeatureAlignmentError(
                        f"backtest.warmup_candles={self.cfg.warmup_candles} is shorter than the "
                        f"feature pipeline's canonical warmup ({_pipeline_warmup} rows dropped by "
                        f"FeaturePipeline.finalize()). Candles "
                        f"{self.cfg.warmup_candles}..{_pipeline_warmup - 1} would run through the "
                        f"CRT state machine with no feature row behind them. The pipeline warmup is "
                        f"derived from feature_pipeline.ma_periods[0] + "
                        f"(trend_strength_window - 1) + (zscore_window - 1). Raise "
                        f"backtest.warmup_candles to >= {_pipeline_warmup}, or shorten those windows."
                    )
            except FeatureAlignmentError:
                raise   # a governed contract failure — never repackaged as a generic RuntimeError
            except TimeframeGuardError:
                raise   # CH-timeframe-ssot-v1: a governed timeframe contract failure, same rule
            except Exception as _fp_err:
                raise RuntimeError(
                    f"FeaturePipeline init FAILED for {self.csv_path} — "
                    f"cannot run backtest with broken feature pipeline. "
                    f"Use skip_features=True only for tuner workers that do not need feature columns. "
                    f"Root cause: {_fp_err}"
                ) from _fp_err

        # Phase 2: FeatureMonitor for drift detection in replay loop
        try:
            from features.feature_monitor import FeatureMonitor
            from config_layer.production_config import get_prod_section
            try:
                _fm_cfg = get_prod_section("feature_monitor")
            except Exception:
                _fm_cfg = {}
            # Governed drift thresholds (config: feature_monitor.soft_drift_z /
            # hard_drift_z); defaults equal the historical hardcoded literals.
            self._monitor = FeatureMonitor(
                window_size=int(_require_bt_cfg(_fm_cfg, "window_size", "feature_monitor")),
                soft_threshold=float(_require_bt_cfg(_fm_cfg, "soft_drift_z", "feature_monitor")),
                hard_threshold=float(_require_bt_cfg(_fm_cfg, "hard_drift_z", "feature_monitor")),
            )
            self._monitor_available = True
        except Exception as _fm_err:
            bt_log.error(
                "FeatureMonitor init FAILED — drift detection is DISABLED for this run. "
                "Root cause: %s", _fm_err
            )
            self._monitor = None
            self._monitor_available = False

        # Phase-5 scorer gate — choose based on scorer_mode
        if bt_config.scorer_mode == "static":
            self._scorer = CRTGaussianScorer()
        else:
            self._scorer = CRTCalibratedScorer()

        # Fusion JSONL — one file per run, scoped under the coin log dir
        # _RUN_ID imported above alongside init_coin_logging
        from utils.trade_logger import TradeLogger as _TradeLogger
        _run_log_dir = Path("logs") / f"run_{_RUN_ID}" / bt_config.instrument
        _run_log_dir.mkdir(parents=True, exist_ok=True)
        self._trade_logger = _TradeLogger(_run_log_dir / f"{bt_config.instrument}_fusion.jsonl")

        # M1 Part 2 — per-episode LLM log (deterministic, read-only projection)
        from utils.episode_summarizer import EpisodeSummarizer as _EpisodeSummarizer
        self._episode_summarizer = _EpisodeSummarizer(
            instrument=bt_config.instrument, run_id=_RUN_ID
        )

        # Phase C — SignalBeliefTracker lifecycle container.
        # RuntimeContext owns the BeliefRegistry; EngineRunner only reads it.
        # Isolated per BacktestRunner instance — no module-global state.
        try:
            from core.signal_belief_tracker import RuntimeContext as _RuntimeContext, BeliefRegistry as _BeliefRegistry
            from config_layer.production_config import get_prod_section as _gps
            _belief_cfg = (_gps("engine_runner") or {}).get("signal_belief", {})
            self._runtime_ctx = _RuntimeContext(
                belief_registry=_BeliefRegistry(_belief_cfg)
            )
        except Exception as _bel_err:
            bt_log.warning(
                "BeliefRegistry init FAILED — belief gate DISABLED for this run. "
                "Root cause: %s", _bel_err
            )
            self._runtime_ctx = None

        # ── StrategyOrchestrator (parallel entry families: S1-S10) ─────────────
        # Runs all 10 strategies per candle and produces consensus signal.
        # Consensus score is injected into EngineRunner context as
        # strategy_consensus_score, consumed by FusionEngine when
        # the resolved explicit/regime/scalar consensus weight is nonzero.
        try:
            from strategies.strategy_orchestrator import StrategyOrchestrator
            self._orch = StrategyOrchestrator(
                pair=bt_config.instrument,
                timeframe=self.cfg.timeframe,
            )
            self._orch_available = True
            bt_log.info("StrategyOrchestrator initialised for %s", bt_config.instrument)
        except Exception as _orch_err:
            bt_log.warning(
                "StrategyOrchestrator init FAILED — strategy consensus DISABLED "
                "for this run. Root cause: %s", _orch_err
            )
            self._orch = None
            self._orch_available = False
    # ── CH-v3-unified-market-structure-v1 ────────────────────────────────────────────
    # Two OBSERVATION-ONLY helpers for the BarStructureSnapshot sidecar (SEM-035). Neither is
    # reachable from any decision path: the first is called once at run setup, the second is a
    # pure read of already-computed canonical feature columns. Both fail SOFT — a broken
    # observation surface must never be able to take a backtest down with it, which is exactly
    # the opposite of the fail-fast discipline that governs decision-bearing config (CLAUDE.md
    # 6.5). Observation is not decision, so the correct failure mode is different.

    def _build_bar_structure_emitter(self, run_id: str, total_candles: Optional[int] = None):
        """Construct the per-bar snapshot emitter, or None when it is not enabled.

        Returns None on ANY problem (section absent, disabled, or construction error) after
        logging. v2_htfcrt_2026_08 has no `bar_structure_snapshot` section at all, so None is
        the normal path for every config that predates v3.
        """
        try:
            from runtime.bar_structure_snapshot import (
                BarStructureEmitter,
                SnapshotConfig,
                corpus_sha256,
            )

            cfg = SnapshotConfig.from_prod_config()
            if cfg is None:
                return None

            from config_layer.production_config import get_prod_section
            from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, SCHEMA_VERSION

            # Live Run Trace: the manifest carries the resolved config + corpus row count so the
            # UI has schema and config before the first bar. Only built when per_run_dir is on.
            _manifest_extra = None
            if cfg.per_run_dir:
                try:
                    from config_layer.production_config import get_full_config_dict
                    _resolved = get_full_config_dict()
                except Exception:  # noqa: BLE001
                    _resolved = None
                _manifest_extra = {
                    "config": _resolved,
                    # every bar the loop will walk (warmup included) -- the progress denominator
                    "corpus_rows": (int(total_candles) if total_candles else None),
                    "feature_rows": (len(self.feature_ts_to_idx) if self.feature_ts_to_idx else None),
                }

            fp = get_prod_section("feature_pipeline")
            try:
                parent = get_prod_section("parent_crt")
            except (RuntimeError, KeyError):
                parent = {}
            obj_gate = parent.get("objective_gate", {}) or {}

            emitter = BarStructureEmitter(
                cfg,
                run_id=run_id,
                instrument=self.cfg.instrument,
                timeframe=self.cfg.timeframe,
                corpus_path=str(self.csv_path or ""),
                # A missing corpus (the programmatic no-CSV path) is recorded as the literal
                # sentinel rather than an empty string, so a record can never LOOK identified
                # while carrying no corpus binding.
                corpus_hash=(corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"),
                config_version=PROD_VERSION,
                config_hash=self._bar_structure_config_hash(),
                swing_window=int(fp["swing_window"]),
                smc_max_window=int(fp["smc_max_window"]),
                timestamp_basis="canonical_utc",
                objective_gate_enabled=bool(obj_gate.get("enabled", False)),
                objective_gate_mode=str(obj_gate.get("mode", "")),
                parent_timeframe=parent.get("timeframe"),
                htf_thresholds=parent.get("htf_state"),
                feature_schema_version=SCHEMA_VERSION,
                feature_schema_hash=SCHEMA_HASH,
                feature_names=(tuple(CANONICAL_FEATURES) if cfg.include_features else None),
                manifest_extra=_manifest_extra,
            )
            self.log.info(
                "BarStructureSnapshot ENABLED (observation only) | schema=%s | -> %s",
                cfg.schema_version, emitter.path,
            )
            return emitter
        except Exception as exc:  # noqa: BLE001
            self.log.warning(
                "BarStructureSnapshot disabled (construction failed, backtest unaffected): %s",
                exc,
            )
            return None

    def _bar_structure_config_hash(self) -> str:
        from config_layer.production_config import get_full_config_dict

        try:
            return str(get_full_config_dict().get("config_hash", ""))
        except Exception:  # noqa: BLE001
            return ""

    def _build_layer_trace_emitter(self, report_writer_run_id: str,
                                   canonical_run_id: str = ""):
        """Construct the cross-layer LayerProof emitter, or None when not enabled.

        Mirrors `_build_bar_structure_emitter`'s discipline exactly: returns None on ANY
        problem (section absent, disabled, construction error) after logging, and never lets
        an observation sidecar take the backtest down with it. Absent `layer_trace` section is
        the normal path for every config as of this module's introduction.

        `canonical_run_id` (CH-run-identity-range-folder-manifest): the output-content
        canonical id is RECORDED in `preexisting_run_ids` so the layer trace can self-link
        back to the summary/trades/events id family — F-101 records, never clock-joins.
        """
        try:
            from datetime import datetime, timezone
            from runtime.layer_trace import LayerTraceConfig, LayerTraceEmitter, mint_run_id
            from runtime.bar_structure_snapshot import corpus_sha256
            from utils.logging_config import RUN_ID as _preexisting_logging_run_id

            cfg = LayerTraceConfig.from_prod_config()
            if cfg is None:
                return None

            from features.feature_schema import SCHEMA_HASH

            run_id = mint_run_id(self.cfg.instrument, datetime.now(timezone.utc))
            emitter = LayerTraceEmitter(
                cfg,
                run_id=run_id,
                instrument=self.cfg.instrument,
                timeframe=self.cfg.timeframe,
                active_version=PROD_VERSION,
                config_hash=self._bar_structure_config_hash(),
                schema_hash=SCHEMA_HASH,
                dataset_id=getattr(self, "dataset_id", "") or "",
                corpus_path=str(self.csv_path or ""),
                # `self.total_candles` never existed on BacktestRunner (it lives on the
                # metrics object, set after the walk) — every run recorded 0. Count the
                # corpus file's data rows instead; -1 = unreadable, never a fake 0.
                corpus_rows=self._layer_trace_corpus_rows(),
                corpus_sha256=(corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"),
                code_sha=self._layer_trace_code_sha(),
                tree_dirty=self._layer_trace_tree_dirty(),
                rail="backtest",
                preexisting_run_ids={
                    "utils.logging_config.RUN_ID": _preexisting_logging_run_id,
                    "runtime.ReportWriter.run_id": report_writer_run_id,
                    "runtime.BacktestRunner.canonical_run_id": canonical_run_id,
                },
            )
            self.log.info(
                "LayerTrace ENABLED (observation only) | run_id=%s | -> %s",
                run_id, emitter.path,
            )
            return emitter
        except Exception as exc:  # noqa: BLE001
            # WARNING, not DEBUG: layer_trace is default-ON, so a construction failure means a
            # run silently has no trace — indistinguishable from "trace not configured" (F-105).
            self.log.warning(
                "LayerTrace disabled (construction failed, backtest unaffected): %s", exc,
            )
            return None

    def _run_provenance(self) -> dict:
        """The manifest's `provenance` block.

        code.git_head / code.tree_dirty: the same probes the layer trace header uses ("UNKNOWN" /
        True when git cannot answer, so a failed probe never reads as clean).
        cli_overrides: the options passed on the command line (empty for programmatic runs).
        window: for a corpus cut by `data_ingestion.corpus_window` (its `.parent.json` sidecar
        sits next to the file), the parent corpus identity and the selection rule; `sidecar_matches`
        says whether the sidecar is bound to the bytes this run read. None when the run read a
        whole corpus.
        """
        window = None
        if self.csv_path:
            sidecar = Path(self.csv_path).with_suffix(".parent.json")
            if sidecar.exists():
                try:
                    meta = json.loads(sidecar.read_text(encoding="utf-8"))
                    parent = meta.get("derived_from") or {}
                    window = {
                        "sidecar": str(sidecar),
                        "sidecar_matches": (getattr(self, "corpus", None) is not None
                                            and meta.get("derived_corpus_sha256") == self.corpus.sha256),
                        "parent_corpus_identity": parent.get("corpus_identity"),
                        "parent_dataset_id": meta.get("parent_dataset_id"),
                        "parent_corpus_sha256": parent.get("corpus_sha256"),
                        "parent_corpus_path": parent.get("corpus_path"),
                        "window_start_utc": meta.get("window_start_utc"),
                        "window_end_utc": meta.get("window_end_utc"),
                        "selection_rule": meta.get("selection_rule"),
                    }
                except (OSError, ValueError) as exc:
                    window = {"sidecar": str(sidecar), "error": f"unreadable sidecar: {exc}"}
        return {
            "code": {"git_head": self._layer_trace_code_sha(), "tree_dirty": self._layer_trace_tree_dirty()},
            "cli_overrides": dict(self._overrides),
            "window": window,
        }

    def _layer_trace_corpus_rows(self) -> int:
        """Data rows in the corpus file (lines minus the header). -1 when there is no file or
        it cannot be read — a sentinel, so an unknown count never reads as an empty corpus."""
        if not self.csv_path or getattr(self, "corpus", None) is None:
            return -1
        return self.corpus.n_rows   # CH-corpus-ssot

    @staticmethod
    def _layer_trace_code_sha() -> str:
        """Best-effort `git rev-parse HEAD` — H1 evidence, never fatal. `"UNKNOWN"` on any
        failure (git absent, not a repo, subprocess error)."""
        try:
            import subprocess

            out = subprocess.run(
                ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=_BT_TELEMETRY["git_probe_timeout_s"],
            )
            return out.stdout.strip() if out.returncode == 0 else "UNKNOWN"
        except Exception:  # noqa: BLE001
            return "UNKNOWN"

    @staticmethod
    def _layer_trace_tree_dirty() -> bool:
        """Best-effort `git status --porcelain` non-emptiness — H1/preflight evidence, never
        fatal. `True` (conservative) on any failure so a check-failure never silently reads as
        clean."""
        try:
            import subprocess

            out = subprocess.run(
                ["git", "status", "--porcelain"], capture_output=True, text=True, timeout=_BT_TELEMETRY["git_probe_timeout_s"],
            )
            return bool(out.stdout.strip()) if out.returncode == 0 else True
        except Exception:  # noqa: BLE001
            return True

    def _bar_structure_choch_inputs(self, candle):
        """`(break_of_structure, trend_bias)` for this bar, JOINED from the canonical 48-dim
        vector — never re-derived.

        Both are canonical features (`FEATURE_INDEX_MAP`: break_of_structure=22, trend_bias=10),
        so reading them out of `self.feature_vectors` is a join against the same values the rest
        of the system uses. `(None, None)` when no vector exists for this timestamp, which the
        emitter records as `choch_basis="UNAVAILABLE_NO_PIPELINE_COLUMNS"` rather than silently
        substituting a locally-computed BOS.
        """
        if self.feature_vectors is None or not self.feature_ts_to_idx:
            return None, None
        try:
            idx = self.feature_ts_to_idx.get(
                candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"), -1
            )
            if idx < 0:
                return None, None
            row = self.feature_vectors[idx]
            return float(row[_BOS_IDX]), float(row[_TREND_BIAS_IDX])
        except Exception:  # noqa: BLE001
            return None, None

    # ── CH-v4-dual-construction-crt-trace-2026-08-30 ──────────────────────────────
    def _build_construction_trace_emitter(self, run_id: str):
        """Construct the engine-vs-ontology dual-construction trace emitter, or None.

        Mirrors `_build_bar_structure_emitter`'s discipline exactly: returns None on ANY
        problem (section absent, disabled, construction error) after logging, and never lets
        an observation sidecar take the backtest down with it.
        """
        try:
            from runtime.crt_construction_trace import ConstructionTraceConfig, ConstructionTraceEmitter
            from runtime.bar_structure_snapshot import corpus_sha256

            cfg = ConstructionTraceConfig.from_prod_config()
            if cfg is None:
                return None

            import yaml as _yaml
            _ontology_version = None
            if cfg.comparison_mode == "independent":
                with open(cfg.ontology_source, encoding="utf-8") as _fh:
                    _ontology_version = _yaml.safe_load(_fh).get("version")

            emitter = ConstructionTraceEmitter(
                cfg,
                run_id=run_id,
                instrument=self.cfg.instrument,
                timeframe=self.cfg.timeframe,
                corpus_path=str(self.csv_path or ""),
                corpus_hash=(corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"),
                config_version=PROD_VERSION,
                config_hash=self._bar_structure_config_hash(),
                ontology_version=_ontology_version,
            )
            self.log.info(
                "CRTConstructionTrace ENABLED (observation only) | schema=%s | -> %s",
                cfg.schema_version, emitter.path,
            )
            return emitter
        except Exception as exc:  # noqa: BLE001
            self.log.warning(
                "CRTConstructionTrace disabled (construction failed, backtest unaffected): %s",
                exc,
            )
            return None

    # ── CH-identity-chain-closure-v1: bar-clock bridge ────────────────────
    def _build_bar_clock_bridge(self, run_id: str):
        """Construct the per-run bar-clock bridge emitter (`bar_identity.jsonl`), or None.

        Same discipline as `_build_bar_structure_emitter`/`_build_construction_trace_emitter`:
        None on ANY problem (section absent, disabled, construction error), observation-only,
        never lets the sidecar take the backtest down. Enabled ONLY by an explicit
        `bar_clock_bridge` production-config section with `enabled: true` — every pre-existing
        config predates the section and therefore gets None (the normal path).
        """
        try:
            from runtime.bar_clock_bridge import (
                BarClockBridgeEmitter,
                BarClockConfig,
            )
            from runtime.bar_structure_snapshot import corpus_sha256 as _bc_corpus_sha256

            cfg = BarClockConfig.from_prod_config()
            if cfg is None:
                return None

            emitter = BarClockBridgeEmitter(
                cfg,
                run_id=run_id,
                instrument=self.cfg.instrument,
                timeframe=self.cfg.timeframe,
                # Same NO_CORPUS_FILE sentinel discipline as the snapshot emitter — a bridge
                # record can never LOOK corpus-bound while carrying no corpus binding.
                corpus_hash=(
                    _bc_corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"
                ),
            )
            self.log.info(
                "BarClockBridge ENABLED (observation only) | schema=%s | -> %s",
                cfg.schema_version, emitter.path,
            )
            return emitter
        except Exception as exc:  # noqa: BLE001
            self.log.warning(
                "BarClockBridge disabled (construction failed, backtest unaffected): %s",
                exc,
            )
            return None

    def _construction_trace_feature_dict(self, candle) -> Optional[dict]:
        """Canonical name->value feature dict for THIS bar, or None on a lookup miss.

        Deliberately non-raising (unlike the T-16 fail-closed lookup at trade-open): this is an
        observation sidecar, and a missing feature row is itself information the emitter
        records (`divergence_pair` carries `NO_FEATURES`), not a reason to abort the backtest.
        """
        if self.feature_vectors is None or not self.feature_ts_to_idx:
            return None
        try:
            idx = self.feature_ts_to_idx.get(
                candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"), -1
            )
            if idx < 0:
                return None
            row = self.feature_vectors[idx]
            feat = {name: float(row[i]) for i, name in enumerate(CANONICAL_FEATURES)}
            extra = getattr(self, "_resolver_extra_arrays", None)
            if extra is None:
                # Attribute never populated (e.g. a construction path that bypassed the
                # FeaturePipeline branch in __init__) -- cannot supply the resolver's
                # required non-vector features. Graceful skip, not a partial dict that
                # would raise PredicateValidationError downstream.
                return None
            for col, arr in extra.items():
                if arr is None:
                    # Required-but-absent (RISK: see __init__ comment) -- graceful skip,
                    # never a fabricated 0.0.
                    return None
                feat[col] = float(arr[idx])
            return feat
        except Exception:  # noqa: BLE001
            return None

    def export_features(self) -> tuple:
        """The built feature frame, for reuse by other runners on the SAME csv_path
        (`prebuilt_features=`). Raises when this runner has none."""
        if self.feature_vectors is None:
            raise RuntimeError("export_features(): this runner has no feature frame (no csv_path)")
        return (self.feature_vectors, self.feature_ts_to_idx,
                getattr(self, "_resolver_extra_arrays", None))

    def _bar_features_for(self, candle: Candle) -> Optional[dict]:
        """[EPIC-84 A3b] The CRT engine's per-bar canonical intent and EMA features.

        A run with no feature frame at all is refused (never a silent zero-trade run). A bar
        with no row returns None: the engine then rejects a RETEST on that bar (user rule D7).
        """
        if self.feature_vectors is None:
            raise RuntimeError(
                "EPIC-84 A3b: the CRT engine needs each bar's canonical features, but this run "
                "has no feature frame (no csv_path). Construct BacktestRunner with the csv_path "
                "or prebuilt_features."
            )
        if getattr(self, "_bar_feature_frame", None) is None:
            from features.bar_feature_frame import BarFeatureFrame
            self._bar_feature_frame = BarFeatureFrame(self.feature_vectors, self.feature_ts_to_idx)
        return self._bar_feature_frame.for_candle(candle)

    def use_shared_construction(self):
        """Explicit research selection of the registered strict shared-native route."""
        from runtime.crt_replay_source import require_route_corpus
        if (self.cfg.decider != "engine"
                or self.cfg.entry_semantics not in CONFIRMED_ENTRY_SEMANTICS):
            raise ValueError("shared construction requires engine mode and a confirmation-time entry")
        require_route_corpus(self.corpus, instrument=self.cfg.instrument, timeframe=self.cfg.timeframe)
        if self._recorded_founding_source is not None:
            raise ValueError("CRT route already selected")
        if self._shared_construction_selected:
            return self
        from dataclasses import replace
        self.cfg = replace(self.cfg, construction_route="shared_native")
        self._shared_construction_selected = True
        return self

    def use_recorded_foundings(self, *, run_dir, run_id: str, source_policy_id: str):
        """Explicit programmatic mode-C input selection; production/CLI defaults stay legacy."""
        from runtime.crt_replay_source import RecordedFoundingSource, require_route_corpus
        if self.cfg.decider != "resolver":
            raise ValueError("recorded typed foundings require resolver mode")
        require_route_corpus(self.corpus, instrument=self.cfg.instrument, timeframe=self.cfg.timeframe)
        if self._recorded_founding_source is not None or self._shared_construction_selected:
            raise ValueError("recorded founding source already selected")
        self._recorded_founding_source = RecordedFoundingSource(Path(run_dir).resolve(), run_id, source_policy_id)
        return self

    def _configure_founding_source(self, engine):
        """One source choice before walking; typed source errors never fall back to CSV."""
        source = getattr(self, "_recorded_founding_source", None)
        if source is not None:
            from runtime.crt_replay_source import bind_recorded_source
            self._typed_founding_provenance = bind_recorded_source(
                engine, source, corpus=self.corpus, instrument=self.cfg.instrument, timeframe=self.cfg.timeframe)
        elif self.cfg.decider == "resolver":
            if not self.csv_path:
                raise ValueError("setup.decider='resolver' requires a corpus csv_path (founding sidecar is keyed by its sha256)")
            from charts.resolver_overlay import load_founding_map, _sha256_file
            engine.set_founding_map(load_founding_map(self.cfg.instrument, _sha256_file(self.csv_path)))

    def run(self, candle_source: Iterator[Candle], total_candles: int,
            output_dir: str = "results") -> BacktestMetrics:
        """Drain the same resumable strategy walk used by the closed-bar live adapter."""
        steps = self.iter_steps(candle_source, total_candles, output_dir, publish_steps=False)
        while True:
            try:
                next(steps)
            except StopIteration as done:
                return done.value

    def iter_steps(self, candle_source: Iterator[Candle], total_candles: int,
                   output_dir: str = "results", *, open_stream: bool = False,
                   feature_provider=None, publish_steps: bool = True):
        """One suspension per closed candle, AFTER all strategy/account decisions.

        Offline walks retain corpus binding and finalization. An open stream has no
        declared future corpus/end: it cannot publish a sealed replay or synthesize
        BACKTEST_END. The live boundary supplies causally available pipeline frames.
        """
        if open_stream and (feature_provider is None or self._recorded_founding_source is not None):
            raise ValueError("open strategy stream requires features and forbids recorded replay")
        validate_construction_route(self.cfg.construction_route, self.cfg.decider, self.cfg.entry_semantics)
        if self.cfg.construction_route == "shared_native" and (
                not self._shared_construction_selected or self._recorded_founding_source is not None):
            raise ValueError("required shared_native route selection is missing or conflicting")
        if self._shared_construction_selected and not open_stream:
            from runtime.crt_replay_source import require_route_corpus
            require_route_corpus(self.corpus, instrument=self.cfg.instrument, timeframe=self.cfg.timeframe)
        self.log.info("Required construction route: %s", self.cfg.construction_route)
        self.log.info("Production config version: %s", PROD_VERSION)

        from config_layer.reviewed_lifecycle import ReviewedExecution, MODE as _REVIEWED_MODE
        _reviewed = None   # the engine's own instance is bound after the driver builds it
        if self.cfg.entry_semantics == _REVIEWED_MODE:
            from config_layer.production_config import get_prod_section as _reviewed_section
            _reviewed_decl = ReviewedExecution(_reviewed_section("setup")["reviewed_execution"])
            _reviewed = _reviewed_decl   # identity ids only; replaced by the engine's instance below
            self.cfg.cost_model_id = "reviewed_component_proxy_v1"
            self.cfg.cost_model_params_hash = _reviewed_decl.params_hash


        # [CH-run-identity-range-folder-manifest] recorded (not collapsed) ids from the
        # config-dump mint below — surfaced on run_manifest.json so the F-101 family is
        # traceable instead of re-derived by clock arithmetic.
        _config_dump_run_id: str = ""
        _config_dump_path:   str = ""

        # ── Per-run config dump ───────────────────────────────────────────────
        try:
            import dataclasses as _dc
            from utils.config_dumper import dump_config as _dump_config, _asdict_serializable
            from config_layer.production_config import get_full_config_dict, PRODUCTION_REGISTRY_DIR
            _run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")
            _source_path = (
                f"{PRODUCTION_REGISTRY_DIR}/{PROD_VERSION}.json"
            )
            _bt_params = {
                k: v for k, v in _dc.asdict(self.cfg).items()
                if k != "crt_config"  # serialised separately below
            }
            _crt_dict = _asdict_serializable(self.crt_cfg)
            _full_reg = get_full_config_dict()
            _dump_payload = {
                "mode":               "backtest",
                "config_version":     PROD_VERSION,
                "source_config_path": _source_path,
                "overrides":          self._overrides,
                "backtest_params":    _bt_params,
                "crt_engine":         _crt_dict,
                "engine_runner":      _full_reg["engine_runner"],
                "fusion_engine":      _full_reg["fusion_engine"],
                "execution_planner":  _full_reg["execution_planner"],
                "decision_engine":    _full_reg["decision_engine"],
            }
            _dump_path = _dump_config(
                _dump_payload,
                instrument=self.cfg.instrument,
                run_id=_run_id,
            )
            _config_dump_run_id = _run_id
            _config_dump_path   = str(_dump_path)
            self.log.info("Full config dumped to: %s", _dump_path)
        except Exception as _dump_err:
            self.log.warning("Config dump skipped: %s", _dump_err)

        # Engine, HTF reset clock, ParentCRT feed and gap detector: built and driven by the
        # shared CRTBarDriver (runtime/crt_bar_driver.py), the same object the live rail's
        # shadow engine uses, so both rails advance engine state through one authority.
        # F-075 caller: calendar-true parent CRT. None when parent_crt.enabled is false
        # (v2_multi_2026_04 stays parent_state=None). Pushed on every child bar including
        # warmup so C1/C2/C3 exist before the first process_candle. [G2] "calendar" clock
        # basis reuses `parent_feed.rule` as HTFBuilder's calendar_rule.
        driver = CRTBarDriver.build(self.cfg, self.crt_cfg, self.calendar,
                                    sweep_tracer=self._sweep_tracer, log=self.log)
        engine, htf, parent_feed = driver.engine, driver.htf, driver.parent_feed
        _reviewed = engine.reviewed_execution   # SEM-042: one instance, owned by the engine
        self._configure_founding_source(engine)
        if self._shared_construction_selected:
            engine.configure_construction_route("shared_native")
        if parent_feed is not None:
            self.log.info(
                "ParentCRT feed wired | timeframe=%s | gate=reject_on_mismatch",
                parent_feed.rule,
            )
        slip    = SlippageModel(
            self.cfg.slippage_atr_fraction if self.cfg.slippage_enabled else 0.0,
            self.cfg.slippage_seed,
        )
        # D11 (2026-09-30): sizing-bridge context for this instrument, resolved once
        # here (not inside CapitalCurve, which stays a plain arithmetic tracker with
        # no config-loading of its own). Absence is an explicit, logged fallback to
        # the pre-D11 ounce math (see CapitalCurve's own docstring) -- NOT a silent
        # default: only instruments with a declared instrument_specs entry AND a
        # usable usd_inr_rate switch to the honest INR conversion.
        from config_layer.production_config import get_prod_section as _gps_sizing
        try:
            _instrument_specs_cfg = _gps_sizing("instrument_specs")
        except RuntimeError:
            _instrument_specs_cfg = None
        try:
            _usd_inr_rate_cfg = float(_gps_sizing("capital_management")["usd_to_inr_rate"])
        except (RuntimeError, KeyError, TypeError):
            _usd_inr_rate_cfg = None
        cap     = CapitalCurve(
            self.cfg.initial_capital,
            self.cfg.risk_pct_per_trade,
            self.cfg.use_compounding,
            instrument=self.cfg.instrument,
            instrument_specs=_instrument_specs_cfg,
            usd_inr_rate=_usd_inr_rate_cfg,
        )
        # Min-net-target rule (user account rules 2026-10-17). STRICT inside the section: a
        # config that declares capital_management must declare every NET_TARGET_KEYS key. A
        # config with no capital_management section at all has no account to judge against.
        try:
            _cm_cfg = _gps_sizing("capital_management")
        except RuntimeError:
            _cm_cfg = None
        if _cm_cfg is None:
            _net_target_policy = None
            self.log.warning(
                "No capital_management section: the min-net-target rule is not evaluated "
                "for this run (no account declared)."
            )
        else:
            _net_target_policy = NetTargetPolicy.from_capital_management(
                _cm_cfg, consumer="BacktestRunner.run",
            )
        # The partial switch is self.cfg.tp1_partial (the engine's and the ledger's authority).
        _nt_tp1_fraction = (None if _net_target_policy is None else
                            tp1_fraction_from_execution_planner(
                                {**_gps_sizing("execution_planner"),
                                 "partial_tp_breakeven_enabled": self.cfg.tp1_partial},
                                consumer="BacktestRunner.run"))
        self.log.info(
            "Min net target: %s",
            "OFF (declared false or no account)" if _net_target_policy is None else (
                f"ON — completed trade ({_nt_tp1_fraction:.0%} at TP1, rest at TP2) net of cost and {_net_target_policy.tax_rate_on_profit:.1%} tax "
                f">= {_net_target_policy.min_net_target_fraction_of_trade:.0%} of a "
                f"{_net_target_policy.per_trade_investment_fraction:.0%}-of-capital trade"),
        )
        # backtest.cost_basis: measured_component books fills from the same measured cost block
        # the admission uses, plus tax on each winning trade (strict; fails closed).
        _ledger_cost_model, _ledger_tax_rate = None, None
        if self.cfg.cost_basis == COST_BASIS_MEASURED:
            from config_layer.strict_config import ConfigKeyMissingError
            from execution.primitives.costs import ComponentCostModel
            _spec_cfg =(_instrument_specs_cfg or {}).get(self.cfg.instrument)
            if not isinstance(_spec_cfg, dict) or "round_trip_cost" not in _spec_cfg:
                raise ConfigKeyMissingError(
                    [f"{self.cfg.instrument}.round_trip_cost"], section="instrument_specs",
                    consumer="BacktestRunner.run (backtest.cost_basis=measured_component)",
                )
            _ledger_cost_model = ComponentCostModel.from_spec_block(
                dict(_spec_cfg["round_trip_cost"]), instrument=self.cfg.instrument,
            )
            _ledger_tax_rate = float(_cm_cfg["tax_rate_on_profit"])
            _ledger_tax_basis = ledger_tax_basis(_cm_cfg, consumer="BacktestRunner.run")
        else:
            _ledger_tax_basis = None
        self.log.info(
            "Cost basis: %s%s", self.cfg.cost_basis,
            "" if _ledger_cost_model is None else
            f" (entry leg {_ledger_cost_model.entry_leg_price():.3f}, target exit "
            f"{_ledger_cost_model.exit_leg_price('limit'):.3f} per unit; tax {_ledger_tax_rate:.1%}, "
            f"basis {_ledger_tax_basis})",
        )
        # Firm rules of the active account, with its own limits in the firm's currency (None when
        # the account declares none). Strict: an account that breaks its firm's rules stops the run.
        _firm_limits = None
        if _cm_cfg is not None:
            from core.firm_rules import account_limits_usd as _account_limits_usd
            _firm_limits = _account_limits_usd(_cm_cfg, _gps_sizing("ultron_risk_gate"),
                                               consumer="BacktestRunner.run")
        self.log.info(
            "Firm rules: %s", "none declared on the active account" if _firm_limits is None else (
                f"{_firm_limits['firm'].firm} {_firm_limits['firm'].program} on account "
                f"{_firm_limits['account_id']} — day gate at ${_firm_limits['own_daily_cap_usd']:.2f}, "
                f"stop budget ${_firm_limits['stop_budget_usd']:.2f}"))
        journal = TradeJournal(
            self.cfg.instrument, self.cfg.pip_size, slip, cap,
            cost_model=_ledger_cost_model,
            tax_rate=_ledger_tax_rate,
            tax_basis=_ledger_tax_basis,
            sl_atr_buffer=self.crt_cfg.sl_atr_buffer,
            cost_model_id=self.cfg.cost_model_id,
            cost_model_params_hash=self.cfg.cost_model_params_hash,
            risk_denominator_id=("net_ordinary_loss_price" if _reviewed is not None else BACKTEST_RISK_DENOM_ID),
            intrabar_exits=engine.intrabar_exits,
            sl_anchor=engine.executor.sl_anchor,                      # [K23 F3]
            calendar=self.calendar,
            net_target_policy=_net_target_policy,
            instrument_specs=_instrument_specs_cfg,
            usd_inr_rate=_usd_inr_rate_cfg,
            tp1_fraction=_nt_tp1_fraction,
            firm_limits=_firm_limits,
        )
        _run_bar_minutes = _TF_MINUTES.get(str(self.cfg.timeframe).upper())
        if _run_bar_minutes is None:   # FR-055: never annualize an unknown bar length as M15
            raise ValueError(f"MetricsEngine: no bar length for timeframe {self.cfg.timeframe!r}")
        met_eng = MetricsEngine(self.cfg.instrument, bar_minutes=_run_bar_minutes)

        # ── Canonical output-content run_id (2026-09-16, user-authorized) ──────
        # Minted ONCE, UTC, BEFORE the ReportWriter exists — so the writer's folder name
        # derives from the SAME id that gets stamped into the always-on core output CONTENT
        # (summary.json / trades.csv / events.jsonl / crt_telemetry.jsonl). Previously the
        # writer minted its own naive-local id and the canonical came later, which produced
        # two different ids for one run (folder vs content); unified here under
        # CH-run-identity-range-folder-manifest. Pure identity metadata, never a decision
        # input; the F-101 family (logging RUN_ID, config-dump id, layer-trace id) is still
        # separately minted everywhere else and RECORDED (not collapsed) on run_manifest.json.
        _canonical_run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")

        # [CH-run-identity-range-folder-manifest] folder suffix = walked first/last candle
        # (read post-walk), not a pre-walk CSV estimate. The CSV file's own bounds are recorded
        # as `corpus_file_bounds` on the manifest (evidence, not a naming input), so a run that
        # walked 3000 of a 2-year file names the folder only from the 3000 it actually walked.
        _cfg_descriptor = PROD_VERSION
        try:
            from config_layer.production_config import get_prod_metadata as _gpm
            _h8 = str((_gpm().get("config_hash") or ""))[:8]
            if _h8:
                _cfg_descriptor = f"{PROD_VERSION}_{_h8}"
        except Exception:  # noqa: BLE001 — fail-open, version alone still disambiguates
            pass

        writer = ReportWriter(
            output_dir, self.cfg.instrument,
            run_id=_canonical_run_id,
            walked_range=None,
            config_descriptor=_cfg_descriptor,
            lazy_folder=True,
        )

        # [CH-run-identity-range-folder-manifest] CSV file bounds as manifest EVIDENCE ONLY —
        # never a folder-naming input (that comes from walked bounds post-loop). Kept BEFORE the
        # walk so the manifest can record the full file range alongside what was actually walked.
        _csv_range: Optional[tuple[str, str]] = None
        if self.csv_path:
            try:
                _csv_range = _corpus_range_from_csv(self.csv_path)
            except Exception:  # noqa: BLE001
                pass

        # ── CH-v3-unified-market-structure-v1: BarStructureSnapshot ─────────
        # OBSERVATION ONLY. `_bar_structure` is None unless the ACTIVE config carries
        # `bar_structure_snapshot.enabled: true` (absent on v2 and earlier, false by
        # default on v3), so on every existing config this is a `None` check per bar and
        # nothing else. Construction failure NEVER breaks a backtest: this surface is an
        # observation sidecar and must not be able to take the spine down with it.
        _bar_structure = None if open_stream else self._build_bar_structure_emitter(writer.run_id, total_candles=total_candles)

        # ── CH-v4-dual-construction-crt-trace-2026-08-30: CRTConstructionTrace ──
        # OBSERVATION ONLY, same discipline as `_bar_structure` immediately above. `None`
        # unless `crt_construction_trace.enabled: true` (absent from every config that
        # predates v4, false by default on v4 itself). `_gate_hooks` is attached to
        # `engine.baseline_trace` ONCE below (not per bar) — the engine's own
        # `process_candle` calls `reset_bar()` on it internally every bar when enabled
        # (crt_engine_v2.py:2856), so the object is reusable across the whole run.
        _construction_trace = None if open_stream else self._build_construction_trace_emitter(writer.run_id)
        _gate_hooks = _construction_trace.new_gate_hooks() if _construction_trace is not None else None
        # `engine` already exists (constructed above) — attach ONCE, not per bar. Inherits the
        # pre-existing CRTBaselineTraceHooks contract (crt_baseline_trace.py docstring: "Does
        # NOT recompute features, re-evaluate guards, or mutate CRT control flow") —
        # `engine.baseline_trace` defaults None regardless, so a None `_gate_hooks` here is a
        # complete no-op identical to every config that predates this feature. The engine's own
        # `process_candle` calls `reset_bar()` on it internally every bar when enabled
        # (crt_engine_v2.py:2856), so the object is reusable across the whole run.
        if _gate_hooks is not None:
            engine.baseline_trace = _gate_hooks

        # ── CH-identity-chain-closure-v1: bar-clock bridge (bar_identity.jsonl) ──
        # OBSERVATION ONLY, same discipline as `_bar_structure`/`_construction_trace` above.
        # `None` unless an explicit `bar_clock_bridge.enabled: true` section exists. This is
        # the canonical index->bar_open_ts bridge the Phase-3 chain checkers join through.
        _bar_clock = None if open_stream else self._build_bar_clock_bridge(writer.run_id)

        # ── layer_trace: cross-layer LayerProof identity spine ──────────────
        # OBSERVATION ONLY, same discipline as `_bar_structure`/`_construction_trace` above.
        # `None` only when `layer_trace.enabled: false` (absent section defaults ON as of
        # module's introduction). Construction failure NEVER breaks a backtest.
        _layer_trace = (None if open_stream else self._build_layer_trace_emitter(
            writer.run_id, canonical_run_id=_canonical_run_id))
        # also reflect on self (the pre-existing last-ran + manifest readers look it up here)
        self._layer_trace = _layer_trace
        if _layer_trace is not None:
            # L0/L1 are run-scoped facts already established in __init__ (corpus admission via
            # `validate_dataset`/`CandleLoader`, batch `FeaturePipeline` build) — recorded once
            # here rather than re-asserted every bar.
            _lt_run_scoped_id = f"{_layer_trace.run_id}:RUN_SCOPED"
            _layer_trace.emit(
                trace_id=_lt_run_scoped_id, bar_idx=-1, bar_ts=None,
                layer="L0", module="data_ingestion.ohlcv_schema+dataset_integrity+corpus_gate",
                status="PASS",
                artifact_path=str(self.csv_path or ""),
                note=f"corpus admitted for this run: {self.cfg.instrument} rows={self._layer_trace_corpus_rows()}",
            )
            _layer_trace.emit(
                trace_id=_lt_run_scoped_id, bar_idx=-1, bar_ts=None,
                layer="L1", module="features.feature_pipeline",
                status=("PASS" if self.feature_vectors is not None else "NOT_REACHED"),
                note=(
                    "FeaturePipeline built (batch, whole corpus, in __init__)"
                    if self.feature_vectors is not None else
                    "skip_features=True or no csv_path — FeaturePipeline never built for this run"
                ),
            )
            _layer_trace.emit_not_reached_once(
                layer="L7", module="config_layer.execution_planner+core.ultron_risk_gate",
                note=(
                    "backtest_v2 does not import ExecutionPlannerV1_2 or UltronRiskGate — "
                    "only runtime.live_engine_hook / runtime.live_rail_orchestrator do. "
                    "Execution plane is unreachable on this rail (plan Layer 7)."
                ),
            )

        state_counts:   dict[str, int] = defaultdict(int)
        candle_idx      = 0   # mirrors driver.candle_idx (assigned each bar below)
        gap_resets      = 0
        flushed_events: list[dict] = []
        state_path:     list[str] = []
        last_risk_score  = 0.0
        last_session     = ""
        _is_shadow_trade = False   # [Phase 2b] reset each trade open

        # ── Phase 3 / Phase 4 config (loaded once per run) ────────────────────
        from config_layer.production_config import get_prod_section as _gps_bt
        _ep_cfg_bt = _gps_bt("execution_planner")
        _fm_cfg_bt = _gps_bt("feature_monitor")
        # T-16 (2026-07-23): the two ENABLE flags were still soft (`.get(..., False)`) while the
        # magnitudes beside them were made strict by the F-056 remediation — the fractions were
        # fixed and the flags in the same block were missed. Both are declared `true` in config
        # while the code default was `False`, so an absent key silently FLIPPED the feature off
        # while the config claimed it was on: the F-056 "config illusion" class exactly. Strict
        # now; parity-safe because the declared values are what the runtime was already using.
        # One authority with the engine's ExecutionEngine.tp1_partial: BacktestConfig strict-reads
        # execution_planner.partial_tp_breakeven_enabled once (2026-10-29); the ledger uses it.
        _partial_tp_enabled  = bool(self.cfg.tp1_partial)
        _partial_tp_fraction = float(_require_bt_cfg(_ep_cfg_bt, "partial_tp_fraction", "execution_planner"))
        _drift_pause_enabled = bool(_require_bt_cfg(_fm_cfg_bt, "drift_regime_pause_enabled", "feature_monitor"))
        _drift_cooldown      = int(_require_bt_cfg(_fm_cfg_bt, "drift_cooldown_candles", "feature_monitor"))
        # Phase-5 calibrated-scorer veto floor. Was a bare `0.35` literal at the compare
        # site, declared in NO config section despite phase5_calibration existing — and it
        # gates every trade under the default scorer_mode="calibrated".
        _p5_cfg_bt   = _gps_bt("phase5_calibration")
        _p5_min_pwin = float(_require_bt_cfg(_p5_cfg_bt, "min_p_win", "phase5_calibration"))

        _transition_path_n = _require_bt_cfg(
            _gps_bt("backtest"), "transition_path_window", "backtest")
        if (isinstance(_transition_path_n, bool)
                or not isinstance(_transition_path_n, int)
                or _transition_path_n < 1):
            raise ValueError("backtest.transition_path_window must be a positive integer")

        # SB-03: WHEN strategy observation/state advances. `candidate` = only on CRT trade-candidate
        # bars (the historical behaviour); `every_bar` = once per closed candle that has a feature
        # row, after the engine step and independent of candidate approval. Strict, no code default.
        _obs_schedule = _require_bt_cfg(
            _gps_bt("backtest"), "strategy_observation_schedule", "backtest")
        if _obs_schedule not in ("candidate", "every_bar"):
            raise ValueError(
                "backtest.strategy_observation_schedule must be 'candidate' or 'every_bar', "
                f"got {_obs_schedule!r}")
        _observer = None
        if self._orch_available:
            from strategies.bar_observer import StrategyBarObserver
            _observer = StrategyBarObserver(
                self._orch, instrument=self.cfg.instrument, timeframe=self.cfg.timeframe)
        _strat_obs_failures = 0
        # Trace (2026-11-14): failures this loop tolerates are counted by site and the first one
        # of each site is logged, so a swallowed error cannot hide that a path never ran (the
        # F-126 class). The counts are written to the run summary (`swallowed_errors`).
        _swallowed: dict = {}

        def _note_swallowed(site: str, exc: BaseException) -> None:
            _swallowed[site] = _swallowed.get(site, 0) + 1
            if _swallowed[site] == 1:
                self.log.warning("Tolerated failure at %s (counted; first one shown): %s: %s",
                                 site, type(exc).__name__, exc)

        _drift_pause_remaining = 0
        _hard_drift_pauses     = 0

        # ── Phase D — strategy memory tracking ───────────────────────────────
        # Helper defined in run() scope to capture engine/state via closure.
        # Called after every journal.on_trade_closed() that returns a record.
        # _last_strategy_id: strategy that produced the top signal for the
        #   open trade (blank in standard backtest; set by EngineRunner when
        #   strategy_id is surfaced in the result dict).
        # _last_sweep_type:  sweep_type from CRT sweep event at entry time.
        #   Used by compute_pattern_hash to avoid state-name collisions.
        _last_strategy_id: str = ""
        _last_sweep_type:  str = ""
        try:
            from utils.pattern_hasher import encode_crt_path as _enc_path, compute_pattern_hash as _comp_hash
            from config_layer.crt_engine_v2 import recent_transition_path as _recent_path
            _phase_d_available = True
        except Exception as _pd_err:
            bt_log.warning("Phase D pattern_hasher unavailable — strategy memory disabled. %s", _pd_err)
            _phase_d_available = False

        def _strategy_inputs(candle, fv_idx, feature_vector):
            """(features, candle) handed to StrategyOrchestrator.compute for one closed bar."""
            _feat_dict = {
                name: feature_vector[i]
                for i, name in enumerate(CANONICAL_FEATURES)
                if i < len(feature_vector)
            }
            _feat_dict["close"] = candle.close
            # One keyword, one meaning (user 2026-10-21, D-1): `atr` stays the
            # schema's close-relative FM-041 value already in the vector (the live
            # hook passes the same). It used to be overwritten with the engine's
            # PRICE-unit atr_abs, which BaseStrategy._atr_price then multiplied by
            # close again. A price ATR is only ever keyed `atr_abs` (FM-074).
            # Swing PRICES (FM-066/067) get their own keys; `swing_high` /
            # `swing_low` stay the 0/1 pivot flags.
            from features.strategy_context import row_context_values as _ctx_values
            # SB-02: the same typed envelope + validator the live hook uses, so a
            # context key can never shadow a canonical feature in either path.
            _feat_dict.update(_ctx_values(
                getattr(self, "_strategy_swing_arrays", None), fv_idx,
                {"instrument": self.cfg.instrument, "timeframe": self.cfg.timeframe,
                 "timestamp": candle.timestamp},
                _feat_dict))
            # FR-006b: S6 requires spread_pct; the caller supplies the configured fraction.
            _feat_dict["spread_pct"] = self.cfg.simulated_spread_pct
            # Phase A/B: inject CRT transition path so StrategyIntentBuilder
            # can use CRT-enriched evidence for S01/S10 (capabilities={"transition_path"}).
            # Guarded by _phase_d_available — same import block as _recent_path (line ~1473).
            if _phase_d_available:
                _feat_dict["_transition_path"] = _recent_path(engine.state, n=_transition_path_n)
            _candle_dict = {"close": candle.close, "high": candle.high, "low": candle.low, "open": candle.open, "volume": candle.volume, "timestamp": candle.timestamp}
            return _feat_dict, _candle_dict

        # ── EngineRunner gate (live-mode pipeline wired into backtest) ────────
        # Runs adapter → fusion → dual-engine → decision_engine on each candidate trade.
        #
        # F-058 resolution (T-16, 2026-07-23): CONFIG is the authority. This was read only as
        # os.getenv("BACKTEST_ENGINE_GATE", "1"), declared in no config, so the documented
        # behavior depended on an untracked `.env` — F-037 and active_models.yaml say OFF, the
        # code default is ON, and CI/scrubbed environments silently produced a different ledger.
        # The env var is now an EXPLICIT override that logs at WARNING when it disagrees with
        # config, so the divergence can never again be silent.
        _bt_gate_cfg = _require_bt_cfg(
            _gps_bt("backtest"), "engine_gate_enabled", "backtest"
        )
        _gate_enabled = bool(_bt_gate_cfg)
        _gate_env = os.getenv("BACKTEST_ENGINE_GATE")
        if _gate_env is not None:
            _env_enabled = _gate_env == "1"
            if _env_enabled != _gate_enabled:
                self.log.warning(
                    "BACKTEST_ENGINE_GATE=%r OVERRIDES backtest.engine_gate_enabled=%s — "
                    "this run's ledger is NOT the config-declared epoch (F-058).",
                    _gate_env, _gate_enabled,
                )
            _gate_enabled = _env_enabled

        # F-058-class fix (2026-07-29, target-strategy-architecture.md sec13 item2): the
        # feature_cluster_similarity_invalid backtest-mode bypass was read only as
        # os.getenv("BACKTEST_BYPASS_ZONE_INVALID", "1"), declared in no config — the same
        # undeclared-env-truth class as engine_gate_enabled above. CONFIG is now the
        # authority; the env var stays an explicit override that logs at WARNING on
        # disagreement, mirroring the engine_gate_enabled pattern exactly.
        _bypass_zone_cfg = bool(_require_bt_cfg(
            _gps_bt("backtest"), "bypass_zone_invalid", "backtest"
        ))
        _bypass_zone_enabled = _bypass_zone_cfg
        _bypass_zone_env = os.getenv("BACKTEST_BYPASS_ZONE_INVALID")
        if _bypass_zone_env is not None:
            _bypass_zone_env_enabled = _bypass_zone_env == "1"
            if _bypass_zone_env_enabled != _bypass_zone_cfg:
                self.log.warning(
                    "BACKTEST_BYPASS_ZONE_INVALID=%r OVERRIDES backtest.bypass_zone_invalid=%s "
                    "— this run's ledger is NOT the config-declared epoch (F-058-class).",
                    _bypass_zone_env, _bypass_zone_cfg,
                )
            _bypass_zone_enabled = _bypass_zone_env_enabled

        _engine_runner = None
        _engine_rejected_count = 0
        if _gate_enabled:
            from config_layer.production_config import get_prod_section as _gps_er
            from core.engine_runner import EngineRunner as _ER
            _er_cfg = dict(_gps_er("engine_runner"))
            _er_cfg.setdefault("fusion_engine", dict(_gps_er("fusion_engine")))
            for _k, _v in dict(_gps_er("decision_engine")).items():
                _er_cfg.setdefault(_k, _v)
            _er_cfg["instrument"] = self.cfg.instrument  # instrument-aware Gaussian lookup
            _engine_runner = _ER(_er_cfg)
            self.log.info("EngineRunner gate wired into backtest path (BACKTEST_ENGINE_GATE=1)")

        self.log.info(
            f"Backtest v2 | {self.cfg.instrument} | {total_candles:,} candles | "
            f"capital={self.cfg.initial_capital:,.0f} | "
            f"slip={'ON' if self.cfg.slippage_enabled else 'OFF'} | "
            f"gap_reset={'ON' if self.cfg.gap_reset_enabled else 'OFF'}"
        )

        # [CH-run-identity-range-folder-manifest] walked corpus range (actual timestamps
        # streamed, warmup included) — lands on summary.json + run_manifest.json.
        _walk_first_ts: Optional[str] = None
        _walk_last_ts:   str = ""

        journal.reviewed_execution = _reviewed
        prev_candle: Optional[Candle] = None
        # [Phase 0b] HTF window position (driver.htf_pos / driver.htf_remaining) and the
        # declared bar size (CH-timeframe-ssot-v1) are tracked by the CRTBarDriver.
        # [Phase 1] Shadow displacement counters for counterfactual comparison
        _shadow_sweep_count:     int = 0   # SHADOW_PENDING entries (resume attempts)
        _shadow_expansion_count: int = 0   # successful SHADOW_EXPANSION_CONFIRMED
        _shadow_leak_count:      int = 0   # SHADOW_LEAK integrity events

        _crt_binding = None
        if not open_stream and (self._recorded_founding_source is not None or self._shared_construction_selected):
            from runtime.crt_run_binding import CRTRunBinding
            _crt_binding = CRTRunBinding(self, driver, _canonical_run_id, total_candles, {
                "engine_gate_enabled": _gate_enabled, "bypass_zone_invalid": _bypass_zone_enabled,
                "partial_tp_enabled": _partial_tp_enabled, "partial_tp_fraction": _partial_tp_fraction,
                "drift_pause_enabled": _drift_pause_enabled, "drift_cooldown": _drift_cooldown,
                "min_p_win": _p5_min_pwin,
            })

        self._strategy_engine, self._strategy_journal = engine, journal
        for candle in candle_source:
            _closed_before, _rejected_before = len(journal.closed), len(journal.rejections)
            if feature_provider is not None:
                feature_provider(self, candle)
            if _crt_binding is not None:
                _crt_binding.admit(candle)  # reject foreign/reordered data before any engine mutation
            if _crt_binding is not None:
                from runtime.crt_replay_source import canonical_replay_candle
                candle = canonical_replay_candle(candle, self.corpus)
            # HTF clock, ParentCRT push, HTF-position state fields, warmup and the first-HTF-close
            # initialisation: all engine-state writes, owned by the shared driver.
            _quote_ctx = (None, None)
            if _reviewed is not None and _reviewed.pending is not None:
                # The parent clock must see this child only once; take the quote-time parent
                # context from a copy BEFORE the driver advances the canonical feed.
                _quote_ctx = _reviewed.context_at_quote(parent_feed, candle)
            _bar_phase = driver.advance(candle)
            candle_idx = driver.candle_idx

            # [CH-run-identity-range-folder-manifest] capture the walked range in-loop
            if candle_idx == 1:
                _walk_first_ts = candle.timestamp
            _walk_last_ts = candle.timestamp

            if candle_idx % _BT_TELEMETRY["progress_log_every"] == 0:
                pct = candle_idx / total_candles * 100 if total_candles > 0 else 0  # structural: fraction → percent
                self.log.info(
                    f"  {candle_idx:,}/{total_candles:,} ({pct:.0f}%) | "
                    f"trades={len(journal.closed)} cap={cap.current_capital:,.0f} "
                    f"dd={cap.drawdown_pct:.1%}"
                )

            if parent_feed is not None:
                # Observation only: the return value was previously discarded. The
                # snapshot needs it to distinguish "the parent state changed on this bar"
                # from "unchanged and carried forward". Nothing reads it back.
                if _bar_structure is not None:
                    _bar_structure.note_parent_closed(driver.parent_closed)

            # ── Warmup ─────────────────────────────────────────────
            if _bar_phase == CRT_WARMUP:
                # Observation only, emitted BEFORE the `continue` so `bar_index` is a
                # gapless 0..N-1 occupancy series. That gaplessness is what lets the
                # stream carry CC-CTX-RUN-SCOPED-OBSERVATION rather than the
                # unidentified class `logs/crt_transitions.jsonl` sits in.
                if _bar_structure is not None:
                    _bar_structure.emit_warmup(candle, candle_idx - 1)
                if _construction_trace is not None:
                    _construction_trace.emit_warmup(candle_idx - 1, candle.timestamp)
                prev_candle = candle
                yield self._order_step(candle, journal, engine, _closed_before, _rejected_before, publish_steps)
                continue

            # ── Initialise ─────────────────────────────────────────
            # (driver.advance ran initialise_range on the first HTF close, with the
            # CRT-engine session LABEL, not the canonical feature `session` FM-052.)
            if _bar_phase == CRT_INIT:
                # Observation only. This branch `continue`s BEFORE process_candle, so without
                # an emit here the initialisation bar would be the single hole in an otherwise
                # gapless bar_index -- and a stream with a coverage hole cannot support "the
                # state at bar i", which is the whole basis for CC-CTX-RUN-SCOPED-OBSERVATION.
                # Emitted in the WARMUP shape because the engine has no state for this bar yet.
                if _bar_structure is not None:
                    _bar_structure.emit_warmup(candle, candle_idx - 1)
                if _construction_trace is not None:
                    _construction_trace.emit_warmup(candle_idx - 1, candle.timestamp)
                prev_candle = candle
                yield self._order_step(candle, journal, engine, _closed_before, _rejected_before, publish_steps)
                continue

            # ── [Metrics V2 — Layer A] within-trade path observation ──
            # Observation-only: update MFE/MAE/bars-to-peak for the open trade from
            # THIS streaming bar. Placed at the top of the iteration so it runs for
            # bars strictly after entry (the entry bar opens later, below) and
            # includes the exit bar (which closes later this iteration) — matching
            # forward_walk's bar range. Never touches exit/SL/TP.
            if journal.open_trade is not None:
                journal.observe_open_bar(candle)

            # CH-resolver-engine-envelope: mark the transition log HERE, before the G4 gap
            # reset below, not after it. `reset_to_range` appends to `transition_log`, so a
            # mark taken after the gap block silently drops every gap-driven SWEEP->RANGE from
            # `engine.transitions` -- caught by an occupancy-vs-transition invariant (162
            # occupancy changes vs 161 recorded transitions on the XAUUSD window). Same reason
            # `_trace_state_before` is captured here rather than reusing `prev_state`, which is
            # read AFTER the reset and therefore already shows the post-reset state.
            # Observation only; `prev_state` and everything downstream are untouched.
            _tlog_mark = (
                len(engine.state.transition_log)
                if _construction_trace is not None else 0
            )
            _trace_state_before = engine.state.current_state.name

            # ── [G4] Gap detection ─────────────────────────────────
            # The driver detects the gap and resets the engine; this callback closes the
            # journal's trade first, while the engine still holds it.
            def _close_book_on_gap(_gap_reason: str) -> None:
                if journal.open_trade and engine.state.active_trade:
                    spread_half = candle.close * self.cfg.simulated_spread_pct / 2
                    _gap_closed = journal.on_trade_closed(
                        engine.state.active_trade, candle.open,
                        "GAP_RESET_CLOSE", candle, candle_idx,
                        engine.state.atr_abs, spread_half,
                        raw_is_runner=True,
                    )
                    # Phase D: attach strategy memory fields. Best-effort — the trade is
                    # already closed above; a failure here must never undo or block that
                    # close, only leave these optional research fields at their defaults.
                    if _gap_closed is not None and _phase_d_available:
                        try:
                            _gap_closed.winning_strategy_id = _last_strategy_id
                            _gap_closed.crt_path            = _enc_path(_recent_path(engine.state, n=_transition_path_n))
                            _gap_closed.pattern_hash        = _comp_hash(
                                _gap_closed.features, sweep_type=_last_sweep_type or None,
                            )
                        except Exception as _sw_exc:
                            _note_swallowed("trade_annotation.gap_close", _sw_exc)
            # _gap_fired is observation only: the L3 note names the state the gap reset ended
            # (_trace_state_before), since prev_state below already shows the post-reset state.
            _gap_fired = driver.gap_reset(candle, before_reset=_close_book_on_gap)
            if _gap_fired:
                gap_resets += 1
                state_path = []

            if _reviewed is not None and _reviewed.pending is not None:
                _quote_parent, _quote_objective = _quote_ctx
                _filled, _cancel_reason = _reviewed.fill(
                    engine, candle, _quote_parent, _quote_objective, cap)
                if _filled is not None:
                    _filled_trade, _fill_kwargs = _filled
                    _reviewed_strategy = _fill_kwargs.pop("_strategy_id", "")
                    journal.on_trade_opened(_filled_trade, candle, candle_idx, **_fill_kwargs)
                    _filled_trade.execution["fill_session"] = engine._session_name_at(candle)
                    journal.open_trade.candidate_id = _filled_trade.execution["candidate_id"]
                    _last_sweep_type = str(getattr(engine.state.sweep_event, "sweep_type", "") or "")
                    _last_strategy_id = _reviewed_strategy
                    self._trade_logger.log_entry(
                        trade_id=_filled_trade.id, instrument=self.cfg.instrument,
                        direction=_filled_trade.direction.value, session=journal.open_trade.session,
                        regime="", features=journal.open_trade.features, fusion_result={},
                        risk_pct=_filled_trade.risk_pct, entry_price=_filled_trade.entry_price,
                        sl_price=_filled_trade.sl_price, tp1_price=_filled_trade.tp1_price,
                        tp2_price=_filled_trade.tp2_price, opened_at=candle.timestamp,
                        provenance={"execution_policy": _reviewed.declaration,
                                    "cost_params_hash": _reviewed.params_hash})
                    from journal.trade_identity_v1_0 import TradeIdentityV1
                    journal.open_trade.execution_intent_id = TradeIdentityV1.new(
                        alert_id=_filled_trade.id).trade_id
                    self._episode_summarizer.on_trade_opened(
                        trade_id=_filled_trade.id, entry_price=_filled_trade.entry_price,
                        sl_price=_filled_trade.sl_price, tp2_price=_filled_trade.tp2_price,
                        direction=_filled_trade.direction.value, candle_ts=candle.timestamp,
                        features=journal.open_trade.features)
                    if _layer_trace is not None:
                        _layer_trace.emit(
                            trace_id=str(_filled_trade.execution["decision_trace_id"]),
                            bar_idx=candle_idx-1, bar_ts=candle.timestamp,
                            layer="L8", module="config_layer.reviewed_lifecycle",
                            status="PASS", trade_id=_filled_trade.id, output_hash=_filled_trade.id,
                            note="next_quote_fill; previous_closed_decision")
                    state_path = []
                else:
                    journal.on_rejected(_cancel_reason, candle_idx, candle.timestamp, state_path)
                    state_path = []

            # ── Spread ─────────────────────────────────────────────
            driver.apply_spread(candle)
            spread_half = candle.close * self.cfg.simulated_spread_pct / 2

            # ── Process candle ─────────────────────────────────────
            prev_state = engine.state.current_state.name
            # Read-only copies for the observation emitters below; driver.process reads the same.
            parent_state = parent_feed.bias if parent_feed is not None else None
            parent_objective = (
                parent_feed.objective.status if parent_feed is not None else None
            )
            # [net-R trace 2026-10-01] The trade's status BEFORE this bar. process_candle ->
            # update_trade overwrites it (TP1 -> TP2 / STOPPED) on the very bar that closes the
            # runner, so reading it afterwards made _resolve_exit's TP1-partial blend branches
            # unreachable: a TP1-then-TP2 trade was booked entirely at TP2 (CRT-0003, +0.16R).
            _pre_trade_status = (
                engine.state.active_trade.status if engine.state.active_trade else None
            )
            result     = driver.process(candle, self._bar_features_for(candle))   # [EPIC-84 A3b]
            curr_state = engine.state.current_state.name
            state_counts[prev_state] += 1
            if prev_state != curr_state:
                state_path.append(f"{prev_state}→{curr_state}")
                # M1 — episode summarizer: notify on every state change
                self._episode_summarizer.on_state_transition(
                    prev_state, curr_state, candle.timestamp, candle_idx
                )

            # ── CH-v3: BarStructureSnapshot ────────────────────────
            # Placed AFTER `process_candle` has returned and after `curr_state` is read,
            # so the decision for this bar is already final and unobservable from here.
            # `emit` returns None and nothing below consumes it — the byte-identical
            # ledger comparison (scripts/analysis/v3_config_parity.py arm B) is the proof.
            if _bar_structure is not None:
                _bos, _tb = self._bar_structure_choch_inputs(candle)
                # Live Run Trace: read-only lookup of this bar's precomputed canonical vector, the
                # same timestamp->row map the trade-open path uses. None when absent (never 0-filled).
                _bs_features = None
                if _bar_structure.cfg.include_features and self.feature_vectors is not None:
                    _bs_idx = self.feature_ts_to_idx.get(candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"))
                    if _bs_idx is not None:
                        _bs_features = self.feature_vectors[_bs_idx]
                _bar_structure.emit(
                    candle=candle,
                    bar_index=candle_idx - 1,
                    engine_state=engine.state,
                    result=result,
                    prev_state=prev_state,
                    curr_state=curr_state,
                    htf_candle_id=htf.current_htf_id,
                    parent_feed=parent_feed,
                    break_of_structure=_bos,
                    trend_bias=_tb,
                    features=_bs_features,
                )

            # ── CH-identity-chain-closure-v1: bar-clock bridge ────────────────
            # Same placement discipline as `_bar_structure`/`_construction_trace`: AFTER
            # `process_candle` has returned, decision already final. Emits the canonical
            # index->bar_open_ts pair for this bar; `result.get("candle_index")` is the
            # engine-owned counter read verbatim (no recomputation).
            if _bar_clock is not None:
                _bar_clock.emit(
                    candle=candle,
                    bar_index=candle_idx - 1,
                    engine_candle_index=result.get("candle_index"),
                )

            # ── CH-v4-dual-construction-crt-trace-2026-08-30: CRTConstructionTrace ──
            # Same placement discipline as `_bar_structure` immediately above: AFTER
            # `process_candle` has returned, decision already final. `_gate_hooks.guards`
            # was populated (if enabled) by the engine's OWN `reset_bar()`/`record_guard()`
            # calls made during THIS `process_candle`; read it here, before the next bar's
            # `process_candle` calls `reset_bar()` again and clears it.
            if _construction_trace is not None:
                # v2.0.0 envelope. Both reads are decision-neutral: `transition_log` is a
                # legacy audit list nothing branches on, and `get_live_metrics()` is the
                # engine's documented read-only execution-audit API.
                _transitions = [
                    dict(t) for t in engine.state.transition_log[_tlog_mark:]
                ]
                _engine_live = None
                if _construction_trace.cfg.record_resolver_engine:
                    _engine_live = engine.get_live_metrics()
                    _engine_live["risk_score_final"] = state_risk_score(engine.state)
                _construction_trace.emit(
                    bar_index=candle_idx - 1,
                    timestamp=candle.timestamp,
                    htf_id=htf.current_htf_id,
                    engine_state_before=_trace_state_before,
                    engine_state_after=curr_state,
                    engine_action=result.get("action", "NONE"),
                    engine_reason=result.get("reason"),
                    feature_dict=self._construction_trace_feature_dict(candle),
                    gate_hooks=_gate_hooks,
                    engine_live=_engine_live,
                    transitions=_transitions,
                    engine=engine,  # schema-3 shared result read; never advances construction
                )

            # ── layer_trace: L3 (CRT) + L4 (HTF/parent) proof rows ──────────────────
            # Same placement discipline as `_bar_structure`/`_construction_trace` immediately
            # above: AFTER `process_candle` has returned, decision already final. Reads only
            # values already computed for this bar (`result`, `parent_state`, `parent_objective`,
            # `parent_feed`) — no new computation.
            _lt_trace_id = None
            if _layer_trace is not None:
                from runtime.layer_trace import make_trace_id as _lt_make_trace_id

                _lt_trace_id = _lt_make_trace_id(
                    _layer_trace.run_id, self.cfg.instrument, candle.timestamp
                )
                _lt_action = result.get("action", "NONE")
                _lt_rejected = (
                    ("REJECTED" in _lt_action)
                    or ("UNCONFIRMED" in _lt_action)   # [entry-chain] resting order flattened
                    or (_lt_action == "NONE" and bool(result.get("reason")))
                )
                _lt_status = "REJECT" if _lt_rejected else "PASS"
                _attempt = getattr(getattr(engine, "executor", None), "last_build_attempt", None)
                if _attempt is None:
                    _build_note = (
                        " build_result=None build_reason=None"
                        " build_entry=None build_direction=None build_sl=None"
                    )
                else:
                    _build_note = (
                        f" build_result={_attempt.result}"
                        f" build_reason={_attempt.reason}"
                        f" build_entry={_attempt.entry}"
                        f" build_direction={_attempt.direction}"
                        f" build_sl={_attempt.computed_sl}"
                    )
                _layer_trace.emit(
                    trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                    layer="L3", module="config_layer.crt_engine_v2", status=_lt_status,
                    output_hash=curr_state,
                    note=(
                        f"action={_lt_action} reason={result.get('reason')} "
                        f"transition={prev_state}->{curr_state}{_build_note}"
                        + (f" gap_reset_from={_trace_state_before}" if _gap_fired else "")
                    ),
                )
                _layer_trace.emit(
                    trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                    layer="L4", module="runtime.parent_crt_feed+config_layer.htf_state",
                    status=("PASS" if parent_feed is not None else "NOT_REACHED"),
                    output_hash=(getattr(parent_state, "name", None) if parent_state is not None else None),
                    note=(
                        f"htf_state={getattr(parent_feed.htf_state, 'name', None)} "
                        f"objective={getattr(parent_objective, 'name', None)}"
                        if parent_feed is not None else
                        "parent_crt.enabled=false for this config — HTF context absent, not rejected"
                    ),
                )

            action = result.get("action", "NONE")
            # [Phase 0b] Stamp HTF position on displacement events
            if action == "DISPLACEMENT_CONFIRMED":
                engine.telemetry.on_displacement_htf_position(driver.htf_pos, driver.htf_remaining)
            # [Phase 1] Shadow displacement counters
            if action == "SHADOW_SWEEP_DETECTED":
                _shadow_sweep_count += 1
            elif action == "SHADOW_EXPANSION_CONFIRMED":
                _shadow_expansion_count += 1
            elif action == "SHADOW_LEAK":
                _shadow_leak_count += 1

            # ── SB-03: one strategy observation per closed bar (every_bar schedule) ──
            # After the engine step, independent of whether this bar became a trade candidate.
            # Only where the orchestrator has a consumer (the EngineRunner gate) and a feature row
            # exists; a bar without one (pre-feature warmup) is skipped and surfaces to the strategies
            # as a non-contiguous timestamp. A failure is counted and logged, never silent.
            if (_obs_schedule == "every_bar" and _observer is not None
                    and _engine_runner is not None
                    and self.feature_vectors is not None and self.feature_ts_to_idx):
                _obs_idx = self.feature_ts_to_idx.get(
                    candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"), -1)
                if _obs_idx >= 0:
                    try:
                        _observer.observe(
                            candle.timestamp,
                            lambda: _strategy_inputs(
                                candle, _obs_idx, self.feature_vectors[_obs_idx].tolist()))
                    except Exception as _obs_exc:
                        _strat_obs_failures += 1
                        if _strat_obs_failures <= 3:
                            self.log.warning(
                                "strategy observation failed at %s (%d so far): %s",
                                candle.timestamp, _strat_obs_failures, _obs_exc)

            if ("TRADE_OPENED" in action and engine.state.active_trade) or action == "ORDER_READY":
                _fusion_rejections_before = len(journal.rejections)
                # ── layer_trace: capture the CRT-committed trade for L8 ──
                # Captured HERE (as CRTEngine.process_candle built it, before any bookkeeping),
                # but the L8 row itself is emitted only AFTER the post-commit gates below
                # (drift / Phase-5 / EngineRunner) — L8 means "entered the ledger". Emitting it
                # here, pre-veto, gave a vetoed trade an L8 row with no trades.csv row
                # (k23 run lt_20260924_194133: 28 L8 vs 27 trades, CRT-0024 vetoed by
                # EngineRunner invalid_session:4.0), breaking identity-chain I5/I6.
                _lt_at = (_reviewed.pending["trade"] if action == "ORDER_READY" else engine.state.active_trade)
                _lt_trade_id = getattr(_lt_at, "id", None)
                last_risk_score = engine.state.risk_score.final \
                                  if engine.state.risk_score else 0.0
                last_session = self._session(candle.timestamp)
                # [Phase 2b] Capture shadow flag here; passed to journal.on_trade_opened below.
                _is_shadow_trade = engine.state._came_from_shadow
                # Timestamp-keyed lookup: immune to off-by-one and warmup-offset bugs.
                # Old code used candle_idx (1-based, counts all raw rows) to index
                # feature_vectors (0-based, NaN warmup rows already dropped+reset),
                # so the two indices were misaligned by ~50 bars AND ran OOB near EOF.
                if self.feature_vectors is not None and self.feature_ts_to_idx:
                    _ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                    _fv_idx = self.feature_ts_to_idx.get(_ts_key, -1)
                    # ── ONE-TIME state dump (first trade only) ─────────────────
                    if not hasattr(self, "_fv_diag_done"):
                        self._fv_diag_done = True
                        _sample_dict_keys = list(self.feature_ts_to_idx.keys())[:3]
                        _fv_shape = getattr(self.feature_vectors, "shape", len(self.feature_vectors))
                        self.log.warning(
                            "FEATURE DIAG | dict_size=%d dict_sample=%s "
                            "candle_ts_key=%r fv_idx=%d fv_shape=%s",
                            len(self.feature_ts_to_idx), _sample_dict_keys,
                            _ts_key, _fv_idx, _fv_shape,
                        )
                    # ── T-16: FAIL CLOSED on a lookup miss ─────────────────────
                    # This used to substitute [0.0] * len(CANONICAL_FEATURES) and warn at most
                    # three times, so a mid-file NaN drop (finalize() tolerates up to
                    # max(300, 2%)) or a timestamp-format break produced a confidently-scored
                    # ZERO vector that flowed on into fusion, BitNet, the orchestrator and the
                    # trade ledger. The leading-warmup cause is now structurally impossible
                    # (the __init__ assert), so a miss here is real corruption.
                    if _fv_idx < 0:
                        _sample = list(self.feature_ts_to_idx.keys())[:1]
                        raise FeatureAlignmentError(
                            f"Feature-vector lookup MISS at candle_idx={candle_idx}: "
                            f"candle timestamp {_ts_key!r} is absent from the feature frame "
                            f"({len(self.feature_ts_to_idx)} rows, sample key "
                            f"{(_sample[0] if _sample else 'empty')!r}). Refusing to substitute a "
                            "zero vector: a zero-filled feature row is not a neutral input, it is "
                            "a fabricated observation that scores through fusion as if measured. "
                            "Causes: a CSV timestamp format the pipeline and loader parse "
                            "differently, or a row dropped mid-file by FeaturePipeline.finalize() "
                            "(NaN in a canonical column)."
                        )
                    feature_vector = self.feature_vectors[_fv_idx].tolist()
                elif not self._features_expected:
                    # No features BY CONSTRUCTION (skip_features=True, or no csv_path — the
                    # programmatic tuner/embedder/test path). Zero vector is the documented
                    # contract for those modes, unchanged by T-16.
                    if not hasattr(self, "_fv_none_logged"):
                        self._fv_none_logged = True
                        self.log.info(
                            "FEATURE DIAG | no feature frame by construction "
                            "(skip_features or no csv_path): batch feature columns are "
                            "zero-filled by contract for this run."
                        )
                    feature_vector = [0.0] * len(CANONICAL_FEATURES)
                else:
                    # Features WERE expected (csv_path set, skip_features=False) but the frame is
                    # absent. __init__ raises before reaching here, so this is a defensive floor
                    # against a future construction path that bypasses it — never a silent zero-fill.
                    raise FeatureAlignmentError(
                        f"Feature vectors are absent although a feature frame was expected "
                        f"(csv_path={self.csv_path!r}, "
                        f"feature_vectors={self.feature_vectors is not None}, "
                        f"ts_to_idx_len={len(self.feature_ts_to_idx)}). The pipeline must have "
                        "been built in __init__; refusing to score trades on zero-filled features."
                    )

                # ── Phase-5 scorer gate ────────────────────────────────────
                # Rejects trades whose predicted win-probability is below 0.35.
                # No-op while self._scorer is CRTGaussianScorer (returns None).
                # Active once swapped to CRTCalibratedScorer after --integrate.
                _p5_rejected = False
                _p5 = None
                _lt_drift_cooldown_veto = False   # layer_trace only: cooldown reuses _p5_rejected
                # ── Drift cooldown gate: veto trades during post-HARD-drift pause ──
                if _drift_pause_remaining > 0:
                    _drift_pause_remaining -= 1
                    _lt_drift_cooldown_veto = True
                    journal.on_rejected(
                        "drift_cooldown", candle_idx, candle.timestamp, state_path, 0.0
                    )
                    self._episode_summarizer.on_rejected("drift_cooldown", candle.timestamp)
                    state_path = []
                    _p5_rejected = True
                if not _p5_rejected and self._scorer is not None:
                    _feat_map_p5 = {
                        name: feature_vector[i]
                        for i, name in enumerate(CANONICAL_FEATURES)
                    }
                    _p5_dir = getattr(engine.state.direction, "value", "LONG").lower()
                    _p5 = self._scorer.compute(_feat_map_p5, candle_idx, direction=_p5_dir)
                    if _p5 is not None and _p5["p_win"] < _p5_min_pwin:
                        journal.on_rejected(
                            f"P5_SCORE_LOW:{_p5['p_win']:.3f}",
                            candle_idx, candle.timestamp,
                            state_path, _p5["score"],
                        )
                        self._episode_summarizer.on_rejected(
                            f"P5_SCORE_LOW:{_p5['p_win']:.3f}", candle.timestamp
                        )
                        state_path = []
                        _p5_rejected = True

                # ── FeatureMonitor drift update ─────────────────────────────────
                _drift_vetoed = False
                if not _p5_rejected:
                    if self._monitor_available and self._monitor is not None:
                        try:
                            _feat_names = CANONICAL_FEATURES
                            _fv = feature_vector
                            _drift_dict = {}
                            for _fn in ("retest_depth", "body_ratio", "disp_strength"):
                                _idx = _feat_names.index(_fn) if _fn in _feat_names else -1
                                _drift_dict[_fn] = float(_fv[_idx]) if 0 <= _idx < len(_fv) else 0.0
                            self._monitor.update(_drift_dict)
                            _sev = self._monitor.detect_drift_severity(_drift_dict)
                            if _sev == "hard":
                                self.log.warning(
                                    "FeatureMonitor: HARD drift at candle %d (%s) — "
                                    "features strongly OOD (Z>3.0). Pausing %d candles.",
                                    candle_idx, self.cfg.instrument, _drift_cooldown,
                                )
                                if _drift_pause_enabled:
                                    _drift_pause_remaining = _drift_cooldown
                                    _hard_drift_pauses += 1
                                    _drift_vetoed = True
                                    journal.on_rejected(
                                        "hard_drift_veto",
                                        candle_idx, candle.timestamp, state_path, 0.0,
                                    )
                                    self._episode_summarizer.on_rejected(
                                        "hard_drift_veto", candle.timestamp
                                    )
                                    self._episode_summarizer.on_drift(
                                        "hard_drift", candle.timestamp
                                    )
                                    state_path = []
                            elif _sev == "soft":
                                self.log.debug(
                                    "FeatureMonitor: soft drift at candle %d (%s).",
                                    candle_idx, self.cfg.instrument,
                                )
                        except Exception as _fm_drift_exc:
                            # FR-012 (user-approved): fail CLOSED. A monitor that raised cannot attest
                            # the features are in-distribution, so the bar is vetoed and the failure
                            # is visible (was DEBUG-only and fail-open; F-105 silent-except class).
                            self.log.warning(
                                "FeatureMonitor drift update failed at candle %d — vetoing bar: %s",
                                candle_idx, _fm_drift_exc,
                            )
                            _drift_vetoed = True
                            journal.on_rejected(
                                "feature_monitor_error",
                                candle_idx, candle.timestamp, state_path, 0.0,
                            )
                            self._episode_summarizer.on_rejected(
                                "feature_monitor_error", candle.timestamp
                            )
                            state_path = []

                # ── EngineRunner gate (adapter / fusion / dual / decision) ──
                _engine_vetoed = False
                _er_result = None   # default; set inside gate when BACKTEST_ENGINE_GATE=1
                _timing = self.cfg.crt_transition_timing
                if _timing is not None and not _p5_rejected and not _drift_vetoed:
                    state = engine.state
                    sweep_candle = state.sweep_event.candle if state.sweep_event is not None else None
                    _timing_reason = _timing.rejection_reason(
                        getattr(sweep_candle, "timestamp", None),
                        getattr(state.displacement_candle, "timestamp", None),
                        state._expansion_entry_ts,
                        getattr(state.retest_candle, "timestamp", None),
                    )
                    if _timing_reason is not None:
                        journal.on_rejected(_timing_reason, candle_idx, candle.timestamp,
                                            state_path, last_risk_score)
                        self._episode_summarizer.on_rejected(_timing_reason, candle.timestamp)
                        state_path = []
                        _engine_vetoed = True
                        if _layer_trace is not None and _lt_trace_id is not None:
                            _layer_trace.emit(
                                trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                                layer="L5", module="config_layer.crt_transition_timing.CRTTransitionTiming",
                                status="REJECT", trade_id=_lt_trade_id, note=_timing_reason,
                            )

                if not _p5_rejected and not _drift_vetoed and not _engine_vetoed and _engine_runner is not None:
                    try:
                        _feat_map_er = {
                            name: feature_vector[i]
                            for i, name in enumerate(CANONICAL_FEATURES)
                        }
                        _feat_map_er.setdefault("close",     candle.close)
                        _feat_map_er.setdefault("high",      candle.high)
                        _feat_map_er.setdefault("low",       candle.low)
                        _feat_map_er.setdefault("open",      candle.open)
                        _feat_map_er.setdefault("volume",    candle.volume)
                        _feat_map_er.setdefault("atr",       engine.state.atr_abs)
                        _feat_map_er.setdefault("timestamp", str(candle.timestamp))
                        # Map feature_vector's numeric session (0/1/2) → adapter's expected
                        # string ("asia"/"london"/"new_york"). FeaturePipeline encodes it
                        # int8; adapter session_map handles ints natively, so leave it.
                        # No override — the int will be correctly resolved by adapter_engine.
                        # Adapter requires this sentinel; FeatureStore adds it in live path.
                        if self.feature_vectors is not None and _fv_idx >= 0:
                            _feat_map_er["_data_integrity"] = "real"
                        # Carry the CRT setup direction in the candidate payload. The
                        # breakout and trap engines compute their own directions.
                        _dir_int = _crt_direction_to_int(engine.state.direction)
                        if _dir_int is not None:
                            _feat_map_er["direction"]       = _dir_int
                            _feat_map_er["signal_dir"]      = _dir_int
                            _feat_map_er["trade_direction"] = _dir_int
                        # ── StrategyOrchestrator consensus (runs once per candle) ──
                        _strat_consensus_context = {}
                        if self._orch_available and self.feature_vectors is not None:
                            try:
                                # First request for this bar computes (candidate schedule); under
                                # every_bar the bar was already observed after the engine step and
                                # this is a cache hit — never a second advance of strategy state.
                                _orch_result = _observer.observe(
                                    candle.timestamp,
                                    lambda: _strategy_inputs(candle, _fv_idx, feature_vector))
                                _strat_consensus_context = _orch_result.to_fusion_context()
                            except Exception as _sw_exc:
                                # fail-open (the gate then scores without a consensus), but counted
                                _note_swallowed("strategy_consensus", _sw_exc)

                        _er_context = {
                            "instrument":                    self.cfg.instrument,
                            "timeframe":                     self.cfg.timeframe,
                        }
                        _er_context.update(_strat_consensus_context)
                        # The CRT setup's own sweep, for engine_runner.crt_sweep_evidence="crt_setup"
                        # (read only in that mode; legacy configs ignore it).
                        _setup_sweep = engine.state.sweep_event
                        if _setup_sweep is not None and getattr(_setup_sweep, "candle", None) is not None:
                            _er_context["crt_setup"] = {
                                "sweep_detected": True,
                                "double_sweep": bool(_setup_sweep.double_confirmed),
                                "candles_since_sweep": max(0, int(candle.index) - int(_setup_sweep.candle.index)),
                            }
                        if self._runtime_ctx is not None:
                            _er_context["belief_registry"] = self._runtime_ctx.belief_registry
                        _er_result = _engine_runner.run(
                            _feat_map_er,
                            context=_er_context,
                        )
                        _decision = (_er_result or {}).get("decision") or (_er_result or {}).get("status", "")
                        _reason = (_er_result or {}).get("reason", "engine_runner_reject")
                        _stage  = (_er_result or {}).get("reject_stage", "?")
                        # Backtest-mode bypass: feature_cluster_similarity_invalid is a production-only
                        # rule that requires a populated zone_registry.json. With ≤5
                        # zones loaded (treated as "no zones") we can't fairly enforce
                        # it in backtest. Live behavior unchanged. Config-declared —
                        # see _bypass_zone_enabled above (F-058-class fix).
                        _bypass_zone = (
                            _bypass_zone_enabled
                            and "feature_cluster_similarity_invalid" in str(_reason)
                        )
                        if str(_decision).upper() in ("REJECT", "REJECTED", "HOLD") and not _bypass_zone:
                            _engine_vetoed = True
                            _engine_rejected_count += 1
                            if _engine_rejected_count <= _BT_TELEMETRY["engine_reject_log_limit"]:
                                self.log.info(
                                    f"EngineRunner REJECT #{_engine_rejected_count} "
                                    f"stage={_stage} reason={_reason}"
                                )
                            journal.on_rejected(
                                f"engine_runner:{_stage}:{_reason}",
                                candle_idx, candle.timestamp, state_path, last_risk_score,
                            )
                            self._episode_summarizer.on_rejected(
                                f"engine_runner:{_stage}:{_reason}", candle.timestamp
                            )
                            state_path = []
                        # ── layer_trace: L5/L6 (EngineRunner evidence + fusion/decision) ──
                        if _layer_trace is not None and _lt_trace_id is not None:
                            _layer_trace.emit(
                                trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                                layer="L5", module="core.engine_runner.EngineRunner",
                                status=("REJECT" if _engine_vetoed else "PASS"),
                                output_hash=str(_decision) or None,
                                trade_id=_lt_trade_id,
                                note=f"stage={_stage} reason={_reason} bypass_zone={_bypass_zone}",
                            )
                            _layer_trace.emit(
                                trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                                layer="L6", module="core.fusion_engine+core.decision_engine",
                                status=("REJECT" if _engine_vetoed else "PASS"),
                                output_hash=None,
                                trade_id=_lt_trade_id,
                                note=f"veto_mode=cancel_unbooked engine_gate_enabled=true decision={_decision}",
                            )
                    except Exception as _er_exc:
                        # FR-008 / F-102 (user-approved 2026-10-23): fail CLOSED. A gate that raised
                        # cannot attest the trade, so it is vetoed and the failure is visible
                        # (was DEBUG-only and fail-open).
                        self.log.warning(
                            f"EngineRunner gate exception at candle {candle_idx} — vetoing trade: {_er_exc}"
                        )
                        if not _engine_vetoed:
                            _engine_vetoed = True
                            _engine_rejected_count += 1
                            journal.on_rejected(
                                f"engine_runner:exception:{type(_er_exc).__name__}",
                                candle_idx, candle.timestamp, state_path, last_risk_score,
                            )
                            self._episode_summarizer.on_rejected(
                                f"engine_runner:exception:{type(_er_exc).__name__}", candle.timestamp
                            )
                            state_path = []
                        # ── layer_trace H2: EngineRunner errored, trade vetoed ──
                        # The EXCEPTION row distinguishes "engine rejected" from "engine never ran".
                        if _layer_trace is not None and _lt_trace_id is not None:
                            _layer_trace.emit(
                                trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                                layer="L5", module="core.engine_runner.EngineRunner",
                                status="EXCEPTION",
                                trade_id=_lt_trade_id,
                                note=f"fail-soft: {type(_er_exc).__name__}: {_er_exc} — trade vetoed (fail-closed)",
                            )

                if action == "ORDER_READY":
                    if not _p5_rejected and not _drift_vetoed and not _engine_vetoed:
                        _reviewed.pending["journal_kwargs"] = dict(
                            risk_score=last_risk_score, state_path=state_path[:],
                            htf_id=htf.current_htf_id, session=last_session,
                            atr=engine.state.atr_abs, spread_half=0.0,
                            feature_vector=feature_vector, live_metrics=result.get("live_metrics", {}),
                            shadow_used=_is_shadow_trade,
                            _strategy_id=str((_er_result or {}).get("top_strategy_id", "")))
                        _reviewed.pending["trace_id"] = _lt_trace_id
                        _reviewed.record(engine, candle, "ADMITTED", "downstream_gates_passed")
                    else:
                        _reviewed.cancel(engine, candle, "downstream_gate_rejected", "REJECTED")
                    prev_candle = candle
                    continue

                # ── layer_trace: post-commit outcome (L5 veto row for drift/P5, then L8) ──
                # Drift and Phase-5 vetoes previously left NO trace row at all. They veto before
                # EngineRunner runs, so their L5 row cannot collide with EngineRunner's.
                if _layer_trace is not None and _lt_trace_id is not None:
                    if _drift_vetoed or _lt_drift_cooldown_veto:
                        _layer_trace.emit(
                            trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                            layer="L5", module="features.feature_monitor.drift",
                            status="REJECT", trade_id=_lt_trade_id,
                            note=("reason=hard_drift_veto" if _drift_vetoed else "reason=drift_cooldown"),
                        )
                    elif _p5_rejected:
                        _layer_trace.emit(
                            trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                            layer="L5", module="runtime.backtest_v2.phase5_scorer",
                            status="REJECT", trade_id=_lt_trade_id,
                            note=f"reason=P5_SCORE_LOW p_win={(_p5 or {}).get('p_win')}",
                        )

                # User decision 2026-10-31 (EQV-01): a fusion-vetoed intent is
                # not a virtual position. Cancel it through the engine authority.
                if _engine_vetoed:
                    if journal.open_trade is not None:
                        raise RuntimeError("Fusion veto cannot discard an admitted position")
                    if len(journal.rejections) <= _fusion_rejections_before:
                        raise RuntimeError("Fusion veto has no fresh journal refusal")
                    # 2026-11-16 (observation only): what the gate itself reported for this
                    # refusal — its scalar outputs (score, threshold, regime, ...) and the two
                    # dual-engine votes. None when the gate raised instead of answering.
                    _gate_values = None
                    if isinstance(_er_result, dict):
                        _gate_values = {k: v for k, v in _er_result.items()
                                        if v is None or isinstance(v, (bool, int, float, str))}
                        if isinstance(_er_result.get("dual_votes"), dict):
                            _gate_values["dual_votes"] = _er_result["dual_votes"]
                    engine.reject_unbooked_trade(
                        result["trade_id"], candle, reason=journal.rejections[-1].reason,
                        gate_values=_gate_values,
                    )

                if not _p5_rejected and not _drift_vetoed and not _engine_vetoed:
                    # BitNet score recorded at approval time. crt_engine_v2 sets
                    # state.bitnet_main_score during compute_score()/approve() when
                    # use_bitnet is on and required features present; absent attr
                    # → BitNet was not evaluated → "" decision (adapter ignores).
                    _bn_score = getattr(engine.state, "bitnet_main_score", None)
                    if _bn_score is None:
                        _bn_score_val = 0.0
                        _bn_decision  = ""
                    else:
                        _bn_score_val = float(_bn_score)
                        # Trade reached this point ⇒ score cleared the engine's
                        # internal BitNet gate ⇒ implicit ACCEPT.
                        _bn_decision  = "ACCEPT"
                    _admission_rejections_before = len(journal.rejections)
                    journal.on_trade_opened(
                        trade          = engine.state.active_trade,
                        candle         = candle,
                        candle_index   = candle_idx,
                        risk_score     = last_risk_score,
                        state_path     = state_path,
                        htf_id         = htf.current_htf_id,
                        session        = last_session,
                        atr            = engine.state.atr_abs,
                        spread_half    = spread_half,
                        feature_vector = feature_vector,
                        # Universe-B live metrics injected from the result dict —
                        # CRTEngine.get_live_metrics() was called immediately after
                        # TRADE_OPENED so these reflect the entry-candle state exactly.
                        # NOTE: must read from `result` (the full dict), not `action`
                        # (which is just the string value of result["action"]).
                        live_metrics    = result.get("live_metrics", {}),
                        bitnet_score    = _bn_score_val,
                        bitnet_decision = _bn_decision,
                        shadow_used     = _is_shadow_trade,
                    )
                    # ── [Phase 3] Closed identity chain: row identity joins ─────
                    # candidate_id rides on `result` from the engine's ACCEPTED telemetry
                    # closure (action["candidate_id"]); execution_intent_id is the derived
                    # journal uuid (TradeIdentityV1.new, alert_id = engine CRT trade_id) —
                    # Option-A: trade_id stays the engine CRT id, the uuid never replaces it.
                    _row_rec = journal.open_trade
                    if _row_rec is None:
                        if len(journal.rejections) <= _admission_rejections_before:
                            raise RuntimeError("Journal omitted both admission and a refusal record")
                        _admission_reason = journal.rejections[-1].reason
                        engine.reject_unbooked_trade(
                            result["trade_id"], candle, reason=_admission_reason,
                        )
                        self._episode_summarizer.on_rejected(_admission_reason, candle.timestamp)
                    if _row_rec is not None:
                        # L8 proves entry into this journal, not merely engine approval.
                        # The journal may reject size or minimum net target after the gates.
                        if (_layer_trace is not None and _lt_trace_id is not None
                                and _row_rec.trade_id == _lt_trade_id):
                            _layer_trace.emit(
                                trace_id=_lt_trace_id, bar_idx=candle_idx - 1, bar_ts=candle.timestamp,
                                layer="L8", module="config_layer.crt_engine_v2.Trade", status="PASS",
                                output_hash=_lt_trade_id,
                                # Named trade_id column (L8 <-> trades.csv closure, invariants I5/I6).
                                trade_id=_lt_trade_id,
                                note=(
                                    f"birth_site=crt_engine_v2.TRADE_OPENED direction={getattr(getattr(_lt_at, 'direction', None), 'name', None)} "
                                    f"entry={getattr(_lt_at, 'entry_price', None)} sl={getattr(_lt_at, 'sl_price', None)} "
                                    f"tp1={getattr(_lt_at, 'tp1_price', None)} tp2={getattr(_lt_at, 'tp2_price', None)}"
                                ),
                            )
                        _row_rec.candidate_id = str(result.get("candidate_id") or "")
                        try:
                            from journal.trade_identity_v1_0 import TradeIdentityV1 as _TIV1
                            _row_rec.execution_intent_id = _TIV1.new(alert_id=_row_rec.trade_id).trade_id
                        except Exception as _intent_exc:  # noqa: BLE001 — provenance, never decision
                            self.log.debug(
                                "execution_intent_id stamp skipped for %s: %s",
                                _row_rec.trade_id, _intent_exc,
                            )
                            _row_rec.execution_intent_id = ""
                    # Phase D: capture per-trade context for strategy memory
                    _sw_ev = getattr(engine.state, "sweep_event", None)
                    _last_sweep_type = str(getattr(_sw_ev, "sweep_type", "") or "")
                    # strategy_id surfaces via EngineRunner result (BACKTEST_ENGINE_GATE=1 only)
                    _last_strategy_id = str((_er_result or {}).get("top_strategy_id", ""))
                    # Log ENTRY to fusion JSONL for downstream Gaussian/TradeNet training
                    # Guard: skip when feature lookup missed (all-zero vector corrupts training data)
                    _orec = journal.open_trade
                    _fv_valid = any(v != 0.0 for v in feature_vector)
                    if _orec is not None and not _fv_valid:
                        self.log.warning(
                            "Skipping ENTRY log for %s — feature timestamp lookup missed "
                            "(candle_ts=%s not in feature index). Trade not written to fusion log.",
                            _orec.trade_id,
                            candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        )
                    if _orec is not None and _fv_valid:
                        # §13 item8 / §9 — ledger completeness. TradeProvenanceV1 had zero
                        # consumers before this; stamped here so every ENTRY line carries the
                        # config version+hash, model pins, and strategy id it was opened under,
                        # plus a feature-vector fingerprint and the CRTConfig threshold snapshot
                        # ("gates_fired") that let this trade through. Best-effort — a failure
                        # here must never block trade logging.
                        _provenance_dict = {}
                        _fv_sha = ""
                        _gates_fired = {}
                        try:
                            import hashlib as _hashlib
                            import json as _json_prov
                            import dataclasses as _dc_prov
                            from journal.trade_provenance_v1_0 import TradeProvenanceV1
                            _provenance_dict = TradeProvenanceV1(
                                trade_id=_orec.trade_id, **self._provenance_base,
                            ).to_dict()
                            _fv_sha = _hashlib.sha256(
                                repr([round(float(v), 8) for v in feature_vector]).encode("utf-8")
                            ).hexdigest()
                            # CRTConfig carries datetime.time (session_windows) — not natively
                            # JSON-serializable. Round-trip through json.dumps(default=str) so
                            # this is a JSON-safe snapshot, not a live CRTConfig object.
                            _gates_fired = _json_prov.loads(
                                _json_prov.dumps(_dc_prov.asdict(self.crt_cfg), default=str)
                            )
                        except Exception as _prov_exc:  # noqa: BLE001
                            self.log.debug("Provenance stamping failed for %s: %s", _orec.trade_id, _prov_exc)
                        self._trade_logger.log_entry(
                            trade_id      = _orec.trade_id,
                            instrument    = _orec.instrument,
                            direction     = _orec.direction,
                            session       = _orec.session,
                            regime        = "",
                            features      = _orec.features,
                            fusion_result = _p5 or {},
                            risk_pct      = _orec.risk_pct,
                            entry_price   = _orec.entry_price_raw,
                            sl_price      = _orec.sl_price,
                            tp1_price     = _orec.tp1_price,
                            tp2_price     = _orec.tp2_price,
                            opened_at     = _orec.opened_at,
                            provenance         = _provenance_dict,
                            feature_vector_sha = _fv_sha,
                            gates_fired        = _gates_fired,
                        )
                        # M1 — episode summarizer: trade opened
                        self._episode_summarizer.on_trade_opened(
                            trade_id    = _orec.trade_id,
                            entry_price = _orec.entry_price_raw,
                            sl_price    = _orec.sl_price,
                            tp2_price   = _orec.tp2_price,
                            direction   = str(getattr(_orec.direction, "value", _orec.direction)),
                            candle_ts   = candle.timestamp,
                            features    = _orec.features or {},
                        )
                    state_path = []

            elif (
                "TRADE_STOPPED" in action or "TRADE_TP2" in action or "TRADE_TP1" in action
                or "TRADE_TIMEOUT" in action  # [STORY-83.11 §6]
                or "TRADE_UNCONFIRMED" in action  # [entry-chain 2026-10-01]
            ):
                if journal.open_trade and engine.state.active_trade:
                    t = engine.state.active_trade
                    _closed = None
                    # Status the trade ENTERED this bar with (TP1 = partial already banked), not
                    # the terminal status process_candle just wrote.
                    _trade_status = (
                        _pre_trade_status if _pre_trade_status is not None
                        else getattr(t, "status", "OPEN")
                    )
                    if "TP1" in action and "TP2" not in action and _partial_tp_enabled:
                        # Phase 3: partial TP — engine already moved SL→entry and set
                        # status="TP1". Don't close yet; runner continues to TP2 or BE.
                        self.log.info(
                            "TP1_PARTIAL: runner live for %s | partial_pnl=%.5f SL→%.5f",
                            t.id, t.partial_pnl, t.sl_price,
                        )
                        journal.on_tp1_filled(candle.timestamp)
                    else:
                        exit_raw, reason = _resolve_exit(
                            action, t, _trade_status, candle,
                            _partial_tp_enabled, _partial_tp_fraction,
                            tp1_filled_this_bar=result.get("tp1_filled_this_bar", False),
                        )
                        _closed = journal.on_trade_closed(
                            t, exit_raw, reason,
                            candle, candle_idx, engine.state.atr_abs, spread_half,
                            partial_fraction=(_partial_tp_fraction
                                              if reason.startswith("TP1_") else None),
                        )
                    if _closed is not None:
                        # Phase D: attach strategy memory fields before any downstream read.
                        # Best-effort — the trade is already closed above; a failure here must
                        # never undo or block that close, only leave these optional research
                        # fields at their defaults.
                        if _phase_d_available:
                            try:
                                _closed.winning_strategy_id = _last_strategy_id
                                _closed.crt_path            = _enc_path(_recent_path(engine.state, n=_transition_path_n))
                                _closed.pattern_hash        = _comp_hash(
                                    _closed.features, sweep_type=_last_sweep_type or None,
                                )
                            except Exception as _sw_exc:
                                _note_swallowed("trade_annotation.close", _sw_exc)
                        self._trade_logger.log_exit(
                            trade_id         = _closed.trade_id,
                            pnl_rr_net       = _closed.pnl_rr_net,
                            exit_reason      = _closed.exit_reason,
                            duration_candles = _closed.candle_close - _closed.candle_open,
                            closed_at        = _closed.closed_at,
                        )
                        # M1 — episode summarizer: trade closed
                        self._episode_summarizer.on_trade_closed(
                            trade_id    = _closed.trade_id,
                            pnl_rr_net  = _closed.pnl_rr_net,
                            exit_reason = _closed.exit_reason,
                            candle_ts   = candle.timestamp,
                        )

            elif action.startswith("RISK_REJECTED"):
                reason = action.split(":", 1)[1] if ":" in action else "unknown"
                score  = engine.state.risk_score.final if engine.state.risk_score else 0.0
                journal.on_rejected(reason, candle_idx, candle.timestamp, state_path, score)
                self._episode_summarizer.on_rejected(reason, candle.timestamp)
                state_path = []

            elif action == "TRADE_BUILD_REJECTED":
                # [entry-chain 2026-10-01] build_trade refused an approved setup (e.g. inverted
                # SL). It used to leave the engine in EXECUTION with no trade and no record, so the
                # run summary reported 0 rejected; it is now counted like any other rejection.
                reason = str(result.get("reason") or "trade_build_rejected:unknown")
                score  = engine.state.risk_score.final if engine.state.risk_score else 0.0
                journal.on_rejected(reason, candle_idx, candle.timestamp, state_path, score)
                self._episode_summarizer.on_rejected(reason, candle.timestamp)
                state_path = []

            elif action == "RESET" and journal.open_trade and engine.state.active_trade:
                t = engine.state.active_trade
                _t_status = getattr(t, "status", "OPEN")
                if _t_status == "TP1" and _partial_tp_enabled:
                    # Runner alive at RESET: blend exit = f@TP1 + (1-f)@SL (already at
                    # trail/BE). Same execution_planner.partial_tp_fraction as the two
                    # blend sites in on_candle — this THIRD site was missed in the first
                    # pass and only surfaced because the floor test greps the source.
                    _exit_raw = (
                        _partial_tp_fraction * t.tp1_price
                        + (1.0 - _partial_tp_fraction) * t.sl_price
                    )
                    _reset_reason = "TP1_BE_RESET"
                else:
                    _exit_raw = candle.close
                    _reset_reason = "RESET_CLOSE"
                _closed = journal.on_trade_closed(
                    t, _exit_raw, _reset_reason, candle, candle_idx,
                    engine.state.atr_abs, spread_half,
                    partial_fraction=(_partial_tp_fraction
                                      if _reset_reason == "TP1_BE_RESET" else None),
                )
                if _closed is not None:
                    # Phase D: attach strategy memory fields. Best-effort — the trade is
                    # already closed above; a failure here must never undo or block that
                    # close, only leave these optional research fields at their defaults.
                    if _phase_d_available:
                        try:
                            _closed.winning_strategy_id = _last_strategy_id
                            _closed.crt_path            = _enc_path(_recent_path(engine.state, n=_transition_path_n))
                            _closed.pattern_hash        = _comp_hash(
                                _closed.features, sweep_type=_last_sweep_type or None,
                            )
                        except Exception as _sw_exc:
                            _note_swallowed("trade_annotation.reset_close", _sw_exc)
                    self._trade_logger.log_exit(
                        trade_id         = _closed.trade_id,
                        pnl_rr_net       = _closed.pnl_rr_net,
                        exit_reason      = _closed.exit_reason,
                        duration_candles = _closed.candle_close - _closed.candle_open,
                        closed_at        = _closed.closed_at,
                    )
                    # M1 — episode summarizer: trade closed (RESET path)
                    self._episode_summarizer.on_trade_closed(
                        trade_id    = _closed.trade_id,
                        pnl_rr_net  = _closed.pnl_rr_net,
                        exit_reason = _closed.exit_reason,
                        candle_ts   = candle.timestamp,
                    )

            # ── Event flush ────────────────────────────────────────
            if len(engine.state.event_log) >= self.cfg.event_flush_every:
                flushed_events.extend(engine.dump_event_log())
                engine.state.event_log.clear()

            prev_candle = candle
            yield self._order_step(candle, journal, engine, _closed_before, _rejected_before, publish_steps)

        if open_stream:
            return None  # no synthetic liquidation or sealed historical-run publication

        if _bar_structure is not None:
            _bs_manifest = _bar_structure.close()
            self.log.info(
                "BarStructureSnapshot | rows=%d | %s",
                _bs_manifest["rows"], _bs_manifest["path"],
            )
            self._bar_structure_manifest = _bs_manifest

        if _construction_trace is not None:
            _ct_manifest = _construction_trace.close()
            self.log.info(
                "CRTConstructionTrace | rows=%d | agreement=%s | %s",
                _ct_manifest["rows"], _ct_manifest["agreement_rate"], _ct_manifest["path"],
            )
            self._construction_trace_manifest = _ct_manifest

        if _layer_trace is not None:
            _lt_manifest = _layer_trace.close()
            self.log.info(
                "LayerTrace | rows=%d | run_id=%s | %s",
                _lt_manifest["rows"], _layer_trace.run_id, _lt_manifest["path"],
            )
            self._layer_trace_manifest = _lt_manifest
        # Detach so a later run in the SAME process (e.g. MultiInstrumentRunner) never
        # inherits a stale hooks object across a different engine instance.
        if _gate_hooks is not None:
            engine.baseline_trace = None

        if _reviewed is not None and _reviewed.pending is not None and prev_candle is not None:
            _reviewed.cancel(engine, prev_candle, "end_of_data_unfilled", "UNFILLED")
        elif (_reviewed is not None and _reviewed.setup is not None
              and prev_candle is not None
              and not (engine.state.active_trade and engine.state.active_trade.status in ("OPEN", "TP1"))):
            _reviewed.record(engine, prev_candle, "UNRESOLVED", "end_of_data_active_setup")
        flushed_events.extend(engine.dump_event_log())

        # Force-close at end
        if journal.open_trade and engine.state.active_trade and engine.candle_buffer:
            last = engine.candle_buffer[-1]
            spread_half = last.close * self.cfg.simulated_spread_pct / 2
            _closed = journal.on_trade_closed(
                engine.state.active_trade, last.close,
                "BACKTEST_END", last, candle_idx,
                engine.state.atr_abs, spread_half,
                raw_is_runner=True,
            )
            if _closed is not None:
                self._trade_logger.log_exit(
                    trade_id         = _closed.trade_id,
                    pnl_rr_net       = _closed.pnl_rr_net,
                    exit_reason      = _closed.exit_reason,
                    duration_candles = _closed.candle_close - _closed.candle_open,
                    closed_at        = _closed.closed_at,
                )
                # M1 — episode summarizer: trade closed (BACKTEST_END)
                self._episode_summarizer.on_trade_closed(
                    trade_id    = _closed.trade_id,
                    pnl_rr_net  = _closed.pnl_rr_net,
                    exit_reason = _closed.exit_reason,
                    candle_ts   = last.timestamp,
                )

        # M1 — episode summarizer: flush any open episode at run end
        self._episode_summarizer.flush()

        # [CH-identity-chain-closure-v1] Close the bar-clock bridge (bar_identity.jsonl).
        # Observation-only; failure here must never take the run down.
        if _bar_clock is not None:
            try:
                _bar_clock.close()
            except Exception as _bc_exc:  # noqa: BLE001
                self.log.warning("BarClockBridge close failed (non-fatal): %s", _bc_exc)

        if _observer is not None:
            self.log.info(
                "StrategyBarObserver schedule=%s advances=%d duplicates=%d failures=%d",
                _obs_schedule, _observer.advances, _observer.duplicates, _strat_obs_failures)

        if _reviewed is not None:
            self._reviewed_audit = _reviewed.audit
        m = met_eng.compute(
            journal, cap, candle_idx, state_counts, gap_resets,
            htf_candles_per_range=self.cfg.htf_candles_per_range,   # [G3]
            htf_clock_basis=self.cfg.htf_clock_basis,               # [G3]
            htf_reset_exempt_sweep=self.cfg.htf_reset_exempt_sweep, # [K23 F4]
            htf_reset_exempt_displacement=self.cfg.htf_reset_exempt_displacement,
            sl_anchor=self.cfg.sl_anchor,                           # [K23 F3]
            session_window_basis=self.cfg.session_window_basis,     # [K23 F2]
            target_policy=self.cfg.target_policy,                   # [STORY-83.11]
            trade_ttl_candles=self.cfg.trade_ttl_candles,           # [STORY-83.11]
            entry_semantics=self.cfg.entry_semantics,               # [entry-chain 2026-10-01]
            retest_stop_guard=self.cfg.retest_stop_guard,           # [entry-chain 2026-10-01]
            # M3: calendar span walked = first bar open -> last bar close.
            span_minutes=((_walk_last_ts - _walk_first_ts).total_seconds() / 60.0 + met_eng.bar_minutes
                          if _walk_first_ts is not None and _walk_last_ts else None),
        )

        m.construction_route = self.cfg.construction_route

        # Phase 2: attach drift monitor stats to distribution summary. Best-effort —
        # metrics `m` are already fully computed above; a failure here must never lose
        # the run's metrics, only leave `feature_drift` absent from the summary.
        if self._monitor_available and self._monitor is not None:
            try:
                drift_stats = self._monitor.stats()
                if m.distribution:
                    m.distribution["feature_drift"] = drift_stats
                else:
                    m.distribution = {"feature_drift": drift_stats}
            except Exception:
                pass

        # Phase 4: attach hard drift pause count
        m.hard_drift_pauses = _hard_drift_pauses

        # [CH-run-identity-range-folder-manifest] attach the walked corpus range (actual
        # streamed timestamps; CSV pre-read is the folder fallback when nothing walked).
        m.corpus_start = str(_walk_first_ts or (_corpus_range[0] if _corpus_range else ""))
        m.corpus_end   = str(_walk_last_ts  or (_corpus_range[1] if _corpus_range else ""))

        # Trace + goal (2026-11-14), both measure-only. `swallowed_errors` = how often each
        # tolerated failure site fired. `firm_goal` = target_state_equation.md C10.5: what this
        # run's ledger says about the firm's goal (trade count per period, win rate, sizes, and
        # the trial replay). A failure here is recorded in the row itself, never dropped.
        if m.distribution is None:
            m.distribution = {}
        m.distribution["swallowed_errors"] = dict(sorted(_swallowed.items()))
        if _firm_limits is not None:
            try:
                from core.firm_rules import goal_row as _firm_goal_row
                _spec = getattr(journal.cap, "_spec", None)
                _rate = _firm_limits["usd_inr_rate"]

                def _worst_open_usd(r):
                    # Open loss at the trade's adverse extreme (C0.2 / C0.3 count floating loss): price
                    # excursion vs the raw entry x contract size x lots, in the firm's USD. Costs are
                    # counted at the close only. No instrument spec (legacy ounce basis): not known.
                    if _spec is None:
                        return None
                    return float(r.path.mae_price) * float(_spec["contract_size"]) * float(r.position_size)

                m.distribution["firm_goal"] = _firm_goal_row(
                    _firm_limits["firm"],
                    [(r.opened_at, r.closed_at, float(r.pnl_inr_pre_tax) / _rate, _worst_open_usd(r))
                     for r in journal.closed],
                    own_daily_cap_usd=_firm_limits["own_daily_cap_usd"],
                    stop_budget_usd=_firm_limits["stop_budget_usd"],
                    span_start=_walk_first_ts or None, span_end=_walk_last_ts or None)
            except Exception as _fg_exc:
                self.log.warning("Firm goal row failed (run metrics unaffected): %s", _fg_exc)
                m.distribution["firm_goal"] = {
                    "schema": "firm_goal_row.v1", "status": "FAILED",
                    "reason": f"{type(_fg_exc).__name__}: {_fg_exc}"}

        # Selected CRT runs cannot degrade a missing or changed package into a successful run.
        _crt_package = _crt_binding.finish() if _crt_binding is not None else None

        # ── [EFAP run-identity] mint the single run-identity record (canonical authority).
        # Best-effort: a resolution failure degrades to UNVERIFIED (never fabricates), and the
        # writer still stamps run_id as before.
        _identity: Optional[dict] = None
        try:
            from governance.run_identity import build_identity as _build_run_identity
            from governance.run_identity import dataset_hash as _file_digest
            from config_layer.production_config import get_prod_metadata as _gpm
            _cfg_hash = str((_gpm().get("config_hash") or ""))
            # CH-corpus-ssot: the identity of the bytes this run consumed (not a re-read).
            _ds_hash = (self.corpus.sha256 if getattr(self, "corpus", None) is not None
                        else (_file_digest(self.csv_path) if self.csv_path else ""))
            _identity = _build_run_identity(
                _canonical_run_id, PROD_VERSION, _cfg_hash, _ds_hash
            ).to_dict()
        except Exception as _id_exc:  # noqa: BLE001
            self.log.warning("Run-identity mint failed (stamp degraded to UNVERIFIED): %s", _id_exc)

        if _crt_package is not None:
            from governance.run_identity import RunIdentity, bind_crt_identity
            if _identity is None:
                raise ValueError("selected CRT run could not mint its canonical identity")
            _identity = bind_crt_identity(RunIdentity.from_dict(_identity), _crt_package).to_dict()

        # [CH-run-identity-range-folder-manifest] materialise the lazy output folder now that
        # the walked range is known — `ReportWriter(lazy_folder=True)` deliberately skips mkdir
        # at construction; this is the one required call site (see `finalize_folder`'s own
        # docstring), and it must run before any artifact write below.
        writer.finalize_folder(_walk_first_ts, _walk_last_ts)

        if _reviewed is not None:
            # Explicit basis/cost assumptions accompany both zero-fill and filled runs.
            (writer.output_dir / "reviewed_lifecycle_audit.json").write_text(
                json.dumps({"policy": _reviewed.declaration, "params_hash": _reviewed.params_hash,
                            "audit": _reviewed.audit}, indent=2, default=str), encoding="utf-8")
        paths = writer.write_all(
            m, journal, flushed_events, run_id=_canonical_run_id,
            cost_model_id=self.cfg.cost_model_id,
            cost_model_params_hash=self.cfg.cost_model_params_hash,
            risk_denominator_id=("net_ordinary_loss_price" if _reviewed is not None else BACKTEST_RISK_DENOM_ID),
            run_identity=_identity,
        )
        try:
            from utils.run_id_last_ran import record_run_last_ran
            record_run_last_ran(
                _canonical_run_id,
                source="backtest_v2",
                instrument=self.cfg.instrument,
                artifact_path=str(paths.get("summary") or paths.get("trades") or ""),
            )
            _lt = getattr(self, "_layer_trace", None)
            if _lt is not None and getattr(_lt, "run_id", None):
                record_run_last_ran(
                    _lt.run_id,
                    source="layer_trace",
                    instrument=self.cfg.instrument,
                    artifact_path=str(getattr(_lt, "path", "") or ""),
                )
        except Exception:
            pass

        # [TELEMETRY] Write Phase-0 CRT funnel telemetry sidecar
        try:
            _tel_records = engine.dump_telemetry()
            if _tel_records:
                _tel_path = writer.output_dir / f"{self.cfg.instrument}_crt_telemetry.jsonl"
                # [CH-identity-chain-closure-v1] Uniform identity envelope on EVERY record:
                # run_id + the frozen-PK components (instrument/timeframe/corpus_sha256).
                # Non-fatal if the corpus hash read fails — the envelope carries init(FIELD)
                # sentinel rather than lying about a hash.
                _tel_corpus_hash = "NO_CORPUS_FILE"
                if self.csv_path:
                    try:
                        from runtime.bar_structure_snapshot import corpus_sha256 as _cs256
                        _tel_corpus_hash = _cs256(self.csv_path)
                    except Exception:  # noqa: BLE001
                        pass
                with open(_tel_path, "w", encoding="utf-8") as _tf:
                    from governance.identity_spine import stamp_telemetry_envelope as _stamp_tel
                    _stamped = _stamp_tel(
                        _tel_records,
                        run_id=_canonical_run_id,
                        instrument=str(self.cfg.instrument),
                        timeframe=self.cfg.timeframe,
                        corpus_sha256=_tel_corpus_hash,
                    )
                    for _rec in _stamped:
                        _tf.write(json.dumps(_rec, default=str) + "\n")
                self.log.info("Telemetry: %s (%d records)", _tel_path, len(_tel_records))
        except Exception as _tel_exc:
            self.log.warning("Telemetry write failed (non-fatal): %s", _tel_exc)

        # ── [CH-run-identity-range-folder-manifest] per-run manifest ────────────
        # Consolidates every recorded id (F-101 records, never clock-joins), the config /
        # dataset fingerprint, the walked corpus range, and the written artifact paths into
        # ONE traceable pointer file inside the run dir. Best-effort: a failure here must
        # never take the run down — the summary/report already carry the identity block.
        try:
            from utils.logging_config import RUN_ID as _logging_run_id
            _lt = getattr(self, "_layer_trace", None)
            _lt_run_id = str(getattr(_lt, "run_id", "") or "")
            _manifest = {
                "schema":          "run_manifest_v2",
                "run_id":          _canonical_run_id,
                "instrument":      str(self.cfg.instrument),
                "timeframe":       self.cfg.timeframe,
                "layer_trace_id":  _lt_run_id,
                # [CH-identity-chain-closure-v1] bar-clock bridge path (empty when the section
                # is absent — every pre-existing config) + the canonical bridge bindings.
                "bar_clock_bridge": str(getattr(_bar_clock, "path", "") or ""),
                "run_ids": {
                    "utils.logging_config.RUN_ID":       str(_logging_run_id),
                    "runtime.ReportWriter.run_id":       str(writer.run_id),
                    "config_dump_run_id":                _config_dump_run_id,
                    "runtime.BacktestRunner.canonical_run_id": _canonical_run_id,
                    "layer_trace":                       _lt_run_id,
                },
                "fingerprint": {
                    "config_version": PROD_VERSION,
                    "config_hash":   str(locals().get("_cfg_hash") or ""),
                    "dataset_hash":  str(locals().get("_ds_hash") or ""),
                },
                "corpus": {
                    "start": m.corpus_start,
                    "end":   m.corpus_end,
                    "rows":  int(total_candles),
                    # CH-corpus-ssot: the authoritative corpus this run consumed.
                    "ssot": (self.corpus.provenance()
                             if getattr(self, "corpus", None) is not None else None),
                },
                "identity": _identity,
                "artifacts": dict(paths),
                # 2026-11-16: what produced this run, in one place — the code it ran on, the
                # command-line options, and (for a dated window) the full corpus it was cut from.
                "provenance": self._run_provenance(),
            }
            _tel_candidate = writer.output_dir / f"{self.cfg.instrument}_crt_telemetry.jsonl"
            if _tel_candidate.exists():
                _manifest["artifacts"]["telemetry"] = str(_tel_candidate)
            # B5c: explicit observation pointer; no discovery by filename/config today.
            # Only the shared-capable format is a source for this chart track.
            if (_construction_trace is not None
                    and _construction_trace.cfg.schema_version == "3.0.0"):
                _manifest["artifacts"]["construction_trace"] = str(_construction_trace.path.resolve())
            if _config_dump_path:
                _manifest["artifacts"]["config_dump"] = _config_dump_path
            if self._typed_founding_provenance is not None:
                from runtime.crt_replay_source import stamp_source_provenance
                stamp_source_provenance(_manifest, self._typed_founding_provenance)
            if _crt_package is not None:
                from governance.run_identity import seal_crt_artifacts
                _manifest["crt_artifact_binding"] = seal_crt_artifacts(
                    _manifest, root=Path(__file__).resolve().parents[2])
            paths["manifest"] = writer._write_run_manifest(_manifest)
        except Exception as _man_exc:  # noqa: BLE001
            if _crt_package is not None:
                raise ValueError("selected CRT manifest publication failed") from _man_exc
            self.log.warning("run_manifest write skipped (non-fatal): %s", _man_exc)

        self._print_summary(
            m,
            shadow_sweep_count=_shadow_sweep_count,
            shadow_expansion_count=_shadow_expansion_count,
            shadow_leak_count=_shadow_leak_count,
        )
        self.log.info("Output:")
        for k, p in paths.items():
            if p:
                self.log.info(f"  {k:<15} → {p}")

        # Post-run training-trigger check: if cooldown/samples/drift gates open,
        # emit TRAINING_RECOMMENDED so the operator sees it in the audit log.
        # Backtest path → log only (no Telegram spam per batch). Wrapped so a
        # missing prod-config section or any disk error can never fail the run.
        try:
            from training.training_trigger import TrainingTrigger
            from utils.integrity_events import emit_integrity_event
            _trig = TrainingTrigger.from_prod_config()
            if _trig.should_trigger():
                _instr = self.cfg.instrument
                emit_integrity_event(
                    "TRAINING_RECOMMENDED", "INFO", "backtest_runner",
                    {"instrument":     _instr,
                     "results_dir":    str(output_dir),
                     "trigger_source": "backtest_completion"},
                )
                self.log.info(
                    "TrainingTrigger fired post-backtest for %s. "
                    "Run: python scripts/auto_train_from_opportunities.py "
                    "--instruments %s --refresh-zones --promote-if-approved",
                    _instr, _instr,
                )
                _trig.mark_fired()
        except Exception as _exc:
            self.log.debug("TrainingTrigger check failed (non-fatal): %s", _exc)

        # Release coin-scoped file handlers so multi-coin sequential runs don't
        # accumulate open handles or double-write to a previous coin's log dir.
        from utils.logging_config import close_coin_logging
        close_coin_logging(self.cfg.instrument)

        self._sweep_tracer.close()

        return m

    def _order_step(self, candle, journal, engine, closed_before, rejected_before, publish):
        if not publish:
            return None
        from runtime.strategy_order_boundary import StrategyOrderStep
        return StrategyOrderStep.capture(candle, journal, engine, closed_before, rejected_before)

    def _session(self, ts: datetime) -> str:
        # The CRT-engine session LABEL; one authority (runtime.crt_bar_driver.SessionLabeler).
        if getattr(self, "_session_labeler", None) is None:
            self._session_labeler = SessionLabeler(
                self.cfg.session_window_basis, self.cfg.exchange_session_windows,
                self.crt_cfg.session_windows)
        return self._session_labeler(ts)

    def _print_summary(
        self,
        m: BacktestMetrics,
        shadow_sweep_count: int = 0,
        shadow_expansion_count: int = 0,
        shadow_leak_count: int = 0,
    ) -> None:
        self.log.info("─" * 55)
        self.log.info(f"  {m.instrument} | {m.approved_trades} trades | "
                      f"WR={m.win_rate:.1%} | AvgRR={m.avg_rr_net:.2f}R | "
                      f"PnL(net of costs, pre-tax)={m.total_pnl_rr_net:+.2f}R | "
                      f"MaxDD={m.max_drawdown_pct:.1%}")
        if shadow_sweep_count > 0 or shadow_expansion_count > 0 or shadow_leak_count > 0:
            _leak_tag = "OK" if shadow_leak_count == 0 else f"FAIL ({shadow_leak_count})"
            self.log.info("─" * 55)
            self.log.info("  COUNTERFACTUAL COMPARISON (shadow displacement path)")
            self.log.info(f"    Shadow resume attempts : {shadow_sweep_count}")
            self.log.info(f"    Shadow expansions      : {shadow_expansion_count}")
            self.log.info(f"    SHADOW_LEAK            : {shadow_leak_count} [{_leak_tag}]")
            if shadow_leak_count > 0:
                self.log.warning(
                    "  SHADOW_LEAK > 0 — replay is invalid; investigate before promotion."
                )
        self.log.info("─" * 55)


# ─────────────────────────────────────────────────────────────────
# DATASET INTEGRITY PRE-FLIGHT (L2 gate)
# ─────────────────────────────────────────────────────────────────

def _preflight_dataset(csv_path: str, instrument: str, log: logging.Logger) -> bool:
    """L2 pre-flight gate. Runs the whole-sequence integrity validator before a
    file is streamed. Returns True if the file may proceed (APPROVE/WARN),
    False if it must be skipped (REJECT). Never aborts a batch — a rejected
    instrument is logged and skipped. A WARN runs but is logged with its report.

    Delegates to `corpus_gate.admit_corpus` so the admission+integrity
    composition has ONE implementation rather than a backtest copy and a
    research copy that can drift apart (the F-052 discipline).

    `enforce=False` preserves this function's skip-not-abort batch semantics, and
    `check_plausibility=False` keeps the delegation BEHAVIOUR-IDENTICAL: the
    gate's D-1..D-4 checks are a research-path capability, and arming a new HARD
    check (D-1 lattice) across every backtest instrument is a separate authorized
    decision, not a side effect of removing a duplicate."""
    try:
        # CH-corpus-ssot (2026-10-08): validate the corpus the SSOT resolves for this request.
        # A different, undeclared existing file is its OWN corpus (unregistered identity), so
        # it is validated itself — never via admit_corpus's legacy rewrite to another file.
        from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus

        _c = _load_corpus(csv_path, instrument, sequence_check=False)
        if _c.dataset_id is None and Path(_c.path).resolve() == Path(csv_path).resolve():
            rep = validate_dataset(_c.path, instrument=instrument or None,
                                   raise_on_fail=False, write_report=False)
            decision = rep.get("decision", DatasetDecision.APPROVE.value)
            csv_path = _c.path
        else:
            adm = admit_corpus(
                csv_path,
                instrument,
                enforce=False,
                check_plausibility=False,
                log=log,
            )
            csv_path = adm.filepath
            rep = adm.report
            decision = adm.decision
    except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
        log.error(
            "[dataset_integrity] R3 admission REJECT %s (%s): %s — skipping.",
            csv_path, instrument, exc,
        )
        return False
    if decision == DatasetDecision.REJECT.value:
        log.error(
            "[dataset_integrity] REJECT %s (%s): %s — skipping instrument.",
            csv_path, instrument, "; ".join(rep.get("hard_failures", [])),
        )
        return False
    if decision == DatasetDecision.WARN.value:
        log.warning(
            "[dataset_integrity] WARN %s (%s): %s",
            csv_path, instrument, "; ".join(rep.get("warnings", [])),
        )
    return True


class TimeframeGuardError(ValueError):
    """A declared timeframe / bar-size mismatch that would silently change what a run measures."""


def _validate_gap_reset_vs_bar_size(cfg: "BacktestConfig", timestamps) -> None:
    """CH-timeframe-ssot-v1 (G2): the session-gap reset fires when the gap between consecutive bars exceeds
    `gap_reset_minutes`. If ONE bar is longer than that limit (e.g. 240-minute H4 bars against the 120-minute
    default), the detector fires on every bar and the engine resets continuously. Fail closed, naming the
    fix, instead of running a backtest whose state machine never survives a bar."""
    from features.calendar_periods import modal_bar_minutes
    from features.calendar_periods import BAR_MINUTES

    stamps = pd.DatetimeIndex(timestamps)
    if stamps.hasnans or not stamps.is_monotonic_increasing or not stamps.is_unique:
        raise TimeframeGuardError('bar timestamps must be finite, ordered and unique')
    declared = BAR_MINUTES.get(cfg.timeframe)
    if cfg.gap_reset_enabled and declared is not None and declared > cfg.gap_reset_minutes:
        raise TimeframeGuardError('declared timeframe is longer than the configured gap-reset interval')

    bar = modal_bar_minutes(timestamps, min_share=_BT_TELEMETRY["gap_reset_modal_min_share"])
    # RR-10: a gap guard, not corpus admission -- with gap reset on, "no dominant interval" is
    # insufficient evidence, never a silent pass.
    if cfg.gap_reset_enabled and bar is None:
        raise TimeframeGuardError('insufficient_bar_interval_evidence: no dominant positive interval')
    if cfg.gap_reset_enabled and bar is not None and bar > cfg.gap_reset_minutes:
        raise TimeframeGuardError(
            f"G2 gap-reset mismatch: backtest.gap_reset_minutes={cfg.gap_reset_minutes} is shorter than one "
            f"{bar}-minute bar, so the gap detector would fire on every bar. Set gap_reset_minutes above the bar "
            f"size (a weekend/holiday gap is hours, so a few bars' worth is safe) or disable gap_reset_enabled."
        )


def _validate_htf_clock(cfg: "BacktestConfig", csv_path: str, log: logging.Logger) -> None:
    """G1 (2026-09-10) — fail loud when `backtest.htf_candles_per_range` does not match
    the declared `parent_crt.timeframe` at this corpus's ACTUAL (measured) bar size.

    Closes a silent-gap class: legacy `v2_multi_2026_04.json` held
    `htf_candles_per_range=4` (a 1H-equivalent count on M15 bars) under a
    `parent_crt.timeframe="H4"` declaration for four months (2026-04-30 -> 2026-09-09,
    fixed in commit 63562ab) with nothing catching the mismatch — `HTFBuilder`'s reset
    clock never tracked the declared HTF at all, four times too fast. `HTFBuilder` is a
    pure bar counter (`current_htf_id` flips every Nth pushed candle); it has no notion
    of what timeframe that count is supposed to represent, so nothing upstream of this
    check could have caught it.

    Skipped (not failed) when `parent_crt` is absent/disabled — no declared HTF intent
    to validate against — or when `timeframe` is a calendar-only rule (D1/W1/MN1 are
    not a fixed 'N candles per window' count in the same sense H1/H4 are).

    `csv_path` must be the POST-ADMISSION path (`CandleLoader.filepath`), not the raw
    `--csv` argument — R3 dataset admission (`admit_csv_path`) can silently substitute a
    different physical file for an XAUUSD-M15-shaped request, and validating the wrong
    file's bar size would be worse than not validating at all.
    """
    from config_layer.production_config import get_prod_section
    from features.calendar_periods import HOUR_GRID_HOURS

    from config_layer.strict_config import require as _req
    # EPIC-84: `parent_crt` and `parent_crt.enabled` are required (no silent "not declared" path).
    parent_cfg = get_prod_section("parent_crt")
    if not bool(_req(parent_cfg, "enabled", section_name="parent_crt", consumer="htf_clock_G1")):
        log.info("[htf_clock] G1 skipped: parent_crt.enabled=false (no declared HTF intent).")
        return

    timeframe = parent_cfg.get("timeframe")
    if timeframe not in HOUR_GRID_HOURS:
        return  # D1/W1/MN1 (or unset) aren't a fixed 'N candles per window' rule

    try:
        adm = admit_corpus(
            csv_path, cfg.instrument, enforce=False, check_plausibility=False, log=log,
        )
    except (DatasetAdmissionError, Phase1CandidateError):
        return  # admission already succeeded once to reach this point; treat as advisory
    bar_minutes = adm.report.get("modal_delta_minutes")
    if not bar_minutes:
        log.warning(
            "[htf_clock] G1 skipped: could not measure a modal bar interval for %s.", csv_path,
        )
        return

    expected = HOUR_GRID_HOURS[timeframe] * 60 // bar_minutes
    if cfg.htf_candles_per_range != expected:
        raise ValueError(
            f"G1 HTF-clock mismatch: backtest.htf_candles_per_range="
            f"{cfg.htf_candles_per_range} does not match parent_crt.timeframe="
            f"{timeframe!r} at this corpus's measured {bar_minutes}-minute bars "
            f"(expected {expected}). HTFBuilder's reset clock would not track the "
            f"declared HTF at all -- fix configs/production/*.json before running."
        )
    log.info(
        "[htf_clock] G1 OK: htf_candles_per_range=%d matches parent_crt.timeframe=%s "
        "at %d-minute bars.", cfg.htf_candles_per_range, timeframe, bar_minutes,
    )


# ─────────────────────────────────────────────────────────────────
# MULTI-INSTRUMENT RUNNER
# ─────────────────────────────────────────────────────────────────

class MultiInstrumentRunner:
    INSTRUMENT_PIP = {
        "EURUSD": 0.0001, "GBPUSD": 0.0001, "USDJPY": 0.01,
        "AUDUSD": 0.0001, "NZDUSD": 0.0001, "USDCHF": 0.0001,
        "BTCUSDT": 1.0,   "ETHUSDT": 0.01,  "XAUUSD": 0.01,
        "US30": 1.0,      "NAS100": 0.25,   "SP500": 0.25,
    }

    def __init__(self, data_dir: str, output_dir: str,
                 bt_config: Optional[BacktestConfig] = None):
        self.data_dir   = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.bt_config  = bt_config

    def run_all(self) -> list[BacktestMetrics]:
        csv_files = sorted(self.data_dir.glob("*.csv"))
        if not csv_files:
            bt_log.warning(f"No CSVs in {self.data_dir}")
            return []

        # L2+L3 pre-flight over the whole universe (single pass): per-file integrity
        # plus cross-file checks (exact-duplicate REJECT, overlap WARN). The returned
        # decision map is the per-file gate — REJECT files are skipped, never aborting
        # the batch.
        decisions = validate_universe(str(self.data_dir))["decisions"]

        results = []
        for csv_path in csv_files:
            instrument = self._infer(csv_path.stem)
            cfg = (
            BacktestConfig(**vars(self.bt_config))
            if self.bt_config is not None
            else BacktestConfig.from_prod_config(
                instrument=instrument,
                pip_size=self.INSTRUMENT_PIP.get(instrument, _BT_TELEMETRY["default_pip_size"]),
                scorer_mode="calibrated",
                allow_router_crt_config=False,
                strategy_id="",
            )
        )
            cfg.instrument = instrument
            cfg.pip_size   = self.INSTRUMENT_PIP.get(instrument, _BT_TELEMETRY["default_pip_size"])

            decision = decisions.get(str(csv_path), DatasetDecision.APPROVE.value)
            if decision == DatasetDecision.REJECT.value:
                bt_log.error("[dataset_integrity] REJECT %s (%s) — skipping instrument.",
                             csv_path, instrument)
                continue
            if decision == DatasetDecision.WARN.value:
                bt_log.warning("[dataset_integrity] WARN %s (%s) — running with report.",
                               csv_path, instrument)

            try:
                loader = CandleLoader(str(csv_path), instrument)
                runner = BacktestRunner(cfg, csv_path=str(csv_path))
                m = runner.run(
                    loader.stream(), loader.count(),
                    str(self.output_dir / instrument),
                )
                results.append(m)
            except Exception as e:
                bt_log.error(f"{instrument} failed: {e}")
                import traceback; traceback.print_exc()

        self._write_aggregate(results)
        return results

    def _infer(self, stem: str) -> str:
        u = stem.upper()
        for k in self.INSTRUMENT_PIP:
            if k in u:
                return k
        import re
        m = re.search(r"([A-Z]{6})", u)
        return m.group(1) if m else u.split("_")[0]

    def _write_aggregate(self, results: list[BacktestMetrics]) -> None:
        p = self.output_dir / "aggregate_summary.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        # [Metrics V2 — Phase 3] per-symbol attribution. Each result is ONE symbol,
        # so attribution is a direct projection. Surfaces hidden concentration —
        # "30 trades" can be 29 on one symbol and 0 on the rest. trades_per_symbol
        # makes that visible; symbols are the proto-interpreters judged on this.
        total_trades = sum(r.approved_trades for r in results)
        symbol_attribution = {
            r.instrument: {
                "trades":           r.approved_trades,
                "trades_pct":       round(r.approved_trades / total_trades, 4) if total_trades else 0.0,
                "expectancy_rr":    round(r.avg_rr_net, 6),     # realized E[R]
                "avg_rr":           round(r.avg_rr_net, 6),  # legacy aggregate field
                "avg_realized_net_r": round(r.avg_rr_net, 6),
                "avg_planned_tp2_r": r.distribution.get("avg_planned_tp2_r"),
                "profit_factor":    round(r.profit_factor, 4),
                "win_rate":         round(r.win_rate, 4),
                "max_drawdown_pct": round(r.max_drawdown_pct, 4),
                "total_pnl_rr_net": round(r.total_pnl_rr_net, 4),
            }
            for r in results
        }
        agg = {
            "instruments":   len(results),
            "total_trades":  total_trades,
            "total_pnl_net": round(sum(r.total_pnl_rr_net for r in results), 4),
            "avg_win_rate":  round(sum(r.win_rate for r in results) / max(len(results), 1), 4),
            "trades_per_symbol":   {r.instrument: r.approved_trades for r in results},
            "symbol_attribution":  symbol_attribution,
            "per_instrument": [r.to_dict() for r in results],
        }
        with open(p, "w") as f:
            json.dump(agg, f, indent=2)
        bt_log.info(f"Aggregate → {p}")


# ─────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────

def _resolve_single_instrument(csv_path: Path, requested: str) -> tuple[str, float]:
    """Resolve one exact symbol before config loading; never guess or substitute."""
    symbol_map = get_prod_section("market_router", version=PROD_VERSION)["symbol_map"]
    filename_symbol, filename_timeframe = _parse_symbol_tf(csv_path)
    filename_symbol = filename_symbol.strip().upper() if filename_symbol else ""
    requested = requested.strip().upper()
    if requested == "AUTO":
        if not filename_symbol or ("_" in csv_path.stem and not filename_timeframe):
            raise ValueError("Cannot resolve instrument from filename; supply --instrument SYMBOL.")
        symbol = filename_symbol
    else:
        symbol = requested

    if not symbol or symbol not in symbol_map:
        raise ValueError(
            f"Instrument {symbol!r} is not an exact declared market_router symbol; "
            "supply --instrument SYMBOL."
        )
    if filename_symbol in symbol_map and filename_symbol != symbol:
        raise ValueError(
            f"Instrument identity conflict: --instrument {symbol!r} "
            f"disagrees with filename symbol {filename_symbol!r}."
        )

    # Read the existing verified dataset authority; do not reproduce its admission
    # heuristics, rewrite paths, infer timeframes or substitute a different corpus.
    root = Path(__file__).resolve().parents[2]
    requested_path = csv_path.resolve()
    matched = []
    for record in load_bound_datasets().values():
        declared_paths = [record["canonical_artifact"]["path"], *record.get("forensic_paths", [])]
        if any((root / declared).resolve() == requested_path for declared in declared_paths):
            matched.append(record)
    if len(matched) > 1:
        raise ValueError(f"Ambiguous registered dataset identity for {csv_path}.")
    if matched and matched[0]["symbol"] != symbol:
        raise ValueError(
            f"Instrument identity conflict: {symbol!r} disagrees with registered "
            f"dataset symbol {matched[0]['symbol']!r} for {csv_path}."
        )

    if symbol not in MultiInstrumentRunner.INSTRUMENT_PIP:
        raise ValueError(f"No declared pip size for instrument {symbol!r}.")
    pip_size = float(MultiInstrumentRunner.INSTRUMENT_PIP[symbol])
    if not math.isfinite(pip_size) or pip_size <= 0:
        raise ValueError(f"Invalid declared pip size for instrument {symbol!r}: {pip_size!r}.")
    instrument_spec(
        get_prod_section("instrument_specs", version=PROD_VERSION),
        symbol,
        consumer="backtest_v2 single-file CLI",
    )
    return symbol, pip_size


def main():
    ap = argparse.ArgumentParser(description="CRT Backtest Harness v2")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--instrument", default="AUTO")
    ap.add_argument("--output", default="results")
    # 2026-11-16: run a dated window of --csv (YYYY-MM-DD, canonical-UTC days, both inclusive).
    # The window is cut by data_ingestion.corpus_window (the same rule as the dashboard's
    # Backtest Lab): warmup bars before --start, aligned to the HTF grid, written to data/slices/
    # with a parent sidecar. Both or neither.
    ap.add_argument("--start", default=None, help="first day of the window (YYYY-MM-DD)")
    ap.add_argument("--end", default=None, help="last day of the window (YYYY-MM-DD)")
    # CLI args below OVERRIDE the JSON production config; pass None to use JSON value
    ap.add_argument("--htf",          type=int,   default=None)
    ap.add_argument("--warmup",       type=int,   default=None)
    ap.add_argument("--capital",      type=float, default=None)
    ap.add_argument("--risk-pct",     type=float, default=None)
    ap.add_argument("--spread",       type=float, default=None)
    ap.add_argument("--no-slip",      action="store_true", default=False)
    ap.add_argument("--no-gap-reset", action="store_true", default=False)
    ap.add_argument("--sweep-age",    type=int,   default=None)
    ap.add_argument("--decay",        type=float, default=None)
    ap.add_argument("--threshold",    type=float, default=None)
    ap.add_argument("--config", help="JSON config file (not used by CRT backtest)")
    ap.add_argument("--scorer", choices=["static", "calibrated"], default=DEFAULT_SCORER_MODE,
                    help="static = no-op scorer (CRT-only); calibrated = phase-5 GaussianNB gate")
    args = ap.parse_args()

    # Collect which CLI flags were explicitly set (for config dump audit trail).
    _cli_overrides: dict = {}

    csv_path = Path(args.csv)
    _batch_mode = csv_path.is_dir() or args.instrument.upper() == "ALL"
    if _batch_mode:
        # Existing batch routing/inference is outside FR-085.
        _instr_hint = (
            args.instrument if args.instrument not in ("AUTO", "ALL")
            else csv_path.stem.upper() if not csv_path.is_dir()
            else "EURUSD"
        )
        _pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(
            _instr_hint, _BT_TELEMETRY["default_pip_size"])
    else:
        try:
            _instr_hint, _pip_size = _resolve_single_instrument(csv_path, args.instrument)
        except (ValueError, KeyError, DatasetAdmissionError) as exc:
            ap.error(str(exc))

    # Load ALL CRTConfig fields from the production JSON (params + crt_engine merged).
    crt_cfg = load_prod_config_from_registry(PROD_VERSION, _instr_hint)

    # Apply explicit CLI overrides only for flags that were actually passed.
    _crt_cli: dict = {}
    if args.sweep_age is not None:
        _crt_cli["max_sweep_age_candles"] = args.sweep_age
        _cli_overrides["--sweep-age"] = str(args.sweep_age)
    if args.decay is not None:
        _crt_cli["score_decay_lambda"] = args.decay
        _cli_overrides["--decay"] = str(args.decay)
    if args.threshold is not None:
        _crt_cli["score_threshold"] = args.threshold
        _cli_overrides["--threshold"] = str(args.threshold)

    if _crt_cli:
        crt_cfg = ConfigBuilder.from_existing(_instr_hint, crt_cfg, extra_overrides=_crt_cli)

    _cli_overrides["--scorer"] = args.scorer

    # Load base config from JSON; CLI args override only when explicitly passed
    cfg = BacktestConfig.from_prod_config(
        instrument=_instr_hint,
        pip_size=_pip_size,
        crt_config=crt_cfg,
        scorer_mode=args.scorer,
        allow_router_crt_config=False,
        strategy_id="",
    )
    if args.htf         is not None:
        cfg.htf_candles_per_range = args.htf
        _cli_overrides["--htf"] = str(args.htf)
    if args.warmup      is not None:
        cfg.warmup_candles = args.warmup
        _cli_overrides["--warmup"] = str(args.warmup)
    if args.capital     is not None:
        cfg.initial_capital = args.capital
        _cli_overrides["--capital"] = str(args.capital)
    if args.risk_pct    is not None:
        cfg.risk_pct_per_trade = args.risk_pct
        _cli_overrides["--risk-pct"] = str(args.risk_pct)
    if args.spread      is not None:
        cfg.simulated_spread_pct = args.spread
        _cli_overrides["--spread"] = str(args.spread)
    if args.no_slip:
        cfg.slippage_enabled = False
        _cli_overrides["--no-slip"] = "true"
    if args.no_gap_reset:
        cfg.gap_reset_enabled = False
        _cli_overrides["--no-gap-reset"] = "true"
    cfg.scorer_mode = args.scorer

    # Optional: additional JSON override file (informational only)
    if args.config:
        bt_log.warning(
            "Using overridden config: %s (production version %s ignored)",
            args.config, PROD_VERSION,
        )
        _cli_overrides["--config"] = args.config
        import config_layer.production_config as _pc
        _pc.PROD_VERSION = f"CUSTOM:{Path(args.config).name}"

    if (args.start is None) != (args.end is None):
        ap.error("--start and --end go together")
    if args.start is not None:
        if _batch_mode:
            ap.error("--start/--end need one corpus file, not a directory or --instrument ALL")
        from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
        from data_ingestion.corpus_window import WindowError, derive_window
        try:
            _d0 = datetime.strptime(args.start, "%Y-%m-%d")
            _d1 = datetime.strptime(args.end, "%Y-%m-%d")
        except ValueError:
            ap.error("--start/--end must be YYYY-MM-DD")
        try:
            _parent = _load_corpus(str(csv_path), _instr_hint, sequence_check=False)
            _cut = derive_window(
                _parent, _instr_hint, _d0, _d1,
                warmup_bars=int(cfg.warmup_candles), htf_bars=int(cfg.htf_candles_per_range),
                htf_clock_basis=str(cfg.htf_clock_basis),
                out_dir=Path(__file__).resolve().parents[2] / "data" / "slices",
                selection_rule=(f"backtest_v2 --start {args.start} --end {args.end}; start pulled back "
                                f"{cfg.warmup_candles} warmup bars"
                                + (f" and aligned down to the {cfg.htf_candles_per_range}-bar HTF grid"
                                   if str(cfg.htf_clock_basis) == "count"
                                   else f" (htf_clock_basis={cfg.htf_clock_basis}: no grid alignment)")),
            )
        except (WindowError, DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
            ap.error(str(exc))
        bt_log.info("window %s..%s of %s -> %s (%d rows, %d warmup, first %s, last %s)",
                    args.start, args.end, csv_path, _cut["path"], _cut["rows"], _cut["warmup_bars"],
                    _cut["first_utc"], _cut["last_utc"])
        print(f"[window] {args.start}..{args.end}: {_cut['rows']} rows ({_cut['warmup_bars']} warmup) "
              f"{_cut['first_utc']} .. {_cut['last_utc']} -> {_cut['path']}")
        _cli_overrides["--start"], _cli_overrides["--end"] = args.start, args.end
        _cli_overrides["window_parent"] = str(csv_path)
        csv_path = Path(_cut["path"])

    if _batch_mode:
        # Multi-instrument mode
        MultiInstrumentRunner(str(csv_path), args.output, cfg).run_all()
    else:
        # The single-file symbol and pip size were resolved before config construction.
        # L2 pre-flight gate — refuse to backtest a structurally corrupt dataset.
        if not _preflight_dataset(str(csv_path), cfg.instrument, bt_log):
            bt_log.error("Aborting single-instrument backtest: dataset rejected.")
            sys.exit(1)
        loader = CandleLoader(str(csv_path), cfg.instrument)
        # G1 (2026-09-10): fail loud on a mismatched HTF reset clock. Checked against
        # loader.filepath (post-admission) — not the raw --csv arg — since R3 admission
        # may have substituted a different physical file.
        try:
            _validate_htf_clock(cfg, loader.filepath, bt_log)
        except ValueError as exc:
            bt_log.error("Aborting: %s", exc)
            sys.exit(1)
        runner = BacktestRunner(cfg, csv_path=str(csv_path), overrides=_cli_overrides)
        runner.run(loader.stream(), loader.count(), args.output)
        
# ─────────────────────────────────────────────────────────────────────────────
# Simplified backtest entry-point for signal-routing tests.
#
# Payload separation contract (tested by test_backtest_payload_integrity.py):
#   input_data → canonical features only  (no runtime metadata)
#   context    → runtime info (symbol, signal, confidence, score, volume)
# ─────────────────────────────────────────────────────────────────────────────

def run_backtest(config: dict, csv_path: str) -> list:
    """
    Run one-pass backtest using FeaturePipeline → BitNetModel → EngineRunner.

    Parameters
    ----------
    config : dict
        Must contain ``"model_path"`` key pointing to the BitNet model JSON.
    csv_path : str
        Path to the OHLCV CSV file.  Symbol is derived from the filename
        (``AUDUSD_M15.csv`` → ``"AUDUSD"``).

    Returns
    -------
    list[dict]
        One decision dict per row returned by ``EngineRunner.run()``.
    """
    # R3 Dataset Identity admission (fail-closed for bound corpora).
    symbol_hint = os.path.basename(csv_path).split("_")[0]
    from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
    try:
        _corpus = _load_corpus(csv_path, symbol_hint, sequence_check=False)   # CH-corpus-ssot
        csv_path = _corpus.path
    except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
        raise DatasetIntegrityError(
            f"corpus admission failed (R3 fail-closed): {exc}"
        ) from exc
    raw_df  = _corpus.frame()
    pipeline = FeaturePipeline(raw_df)
    enriched_df, vectors = pipeline.run()

    model  = BitNetModel(config["model_path"])
    # Instrument-aware Gaussian lookup (mirrors the main _gate_enabled path's
    # `_er_cfg["instrument"] = self.cfg.instrument`, ~:3352) — symbol_hint is already
    # derived above from the CSV filename.
    config = dict(config)
    config["instrument"] = symbol_hint
    runner = EngineRunner(config)

    # Symbol from filename: "data/AUDUSD_M15.csv" → "AUDUSD"
    symbol = os.path.basename(csv_path).split("_")[0]

    results = []
    for i, (_, row) in enumerate(enriched_df.iterrows()):
        # Canonical features only — no runtime metadata in input_data
        input_data = {feat: float(row[feat]) for feat in CANONICAL_FEATURES}
        if not all(math.isfinite(v) for v in input_data.values()):
            raise ValueError('legacy_signal_features_unavailable: canonical row must be finite')

        # Score via BitNet model
        vector     = vectors[i]
        score      = float(model.predict(vector))
        if not math.isfinite(score):
            raise ValueError('legacy_signal_score_unavailable: model returned a nonfinite score')
        from config_layer.semantic_parameters import policy
        long_cutoff = policy('legacy_backtest.signal.long_cutoff')
        short_cutoff = policy('legacy_backtest.signal.short_cutoff')
        if short_cutoff >= long_cutoff:
            raise ValueError('legacy signal short cutoff must be below long cutoff')
        signal = 1 if score > long_cutoff else (-1 if score < short_cutoff else 0)
        confidence = abs(score)

        # Runtime context (NOT canonical — goes to EngineRunner context arg)
        context = {
            "symbol":     symbol,
            "signal":     signal,
            "confidence": confidence,
            "score":      score,
            "volume":     float(row["volume"]),  # guaranteed by FeaturePipeline schema gate
        }

        result = runner.run(input_data, context)
        results.append(result)

    return results


if __name__ == "__main__":
    main()
