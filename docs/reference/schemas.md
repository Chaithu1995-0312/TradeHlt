# SCHEMAS.md

## S9 observation and pattern-score evidence correction (2026-10-29)

S9 reuses optional `StrategyResult.score_evidence`; no shared schema or vector
change. `pattern_weights_version`, `configured_pattern_weights` and
`pattern_flags` snapshot the inputs to FM-144. `directional_scores` contains
the two authority scores. `active_patterns` lists positive flags per side;
`winning_patterns` lists active patterns whose weight equals that side's
maximum score, including tied maxima (empty when none are active). These
lists do not add votes or identify a temporal setup.

`selected_direction` is `None` before the score/tie gates pass, then BUY/SELL.
`confidence_increments` is `None` before that stage, then actual applied trend,
momentum and volume increments, including zeros. `confidence_before_clip`
and `confidence` record the bonus-adjusted value before and after upper
clipping; both are `None` when unreached. Diagnostic confidence remains
available after a later rejection while the NO_TRADE result retains its
existing zero score/confidence convention. Result JSON and populated saved
per-strategy audit preserve the evidence; aggregation/admission do not read it.

Supplied candle time normalizes to UTC, naive time means UTC and missing or
invalid time gives `ts=""`; it does not infer bar close or feature availability.
`reason` records `PATTERN_SCORE_BELOW_MINIMUM`, `TIED_PATTERN_SCORES`,
`CONFIDENCE_BELOW_MINIMUM`, `INVALID_PRICE_OR_ATR`, or `SIZING_REJECTED`.
Successful results retain an empty reason. Missing required features still
raise under the existing exception policy. Weights, thresholds, same-bar
selection, confidence arithmetic and geometry are preserved.
See [S9 tests](../../tests/test_s9_observation_evidence.py).

## S8 observation and model-path evidence correction (2026-10-29)

The existing unversioned `StrategyResult` gains optional `score_evidence: dict`,
defaulting independently to `{}`. Old records remain readable. Result JSON
includes it; saved per-strategy audit includes it only when populated. It is
diagnostic metadata and is not read by scoring, aggregation or admission.

S8 fills `feature_score`, `model_status`, `model_attempted`, `model_score`,
`model_error_type`, `fallback_stage`, `configured_weights`, `effective_weights`,
`ensemble_score`, and `votes`. Status is `not_attempted` before price admission,
`import_unavailable` when the facade cannot import, `succeeded` after the call,
decode and blend complete, or `fallback_error` after a caught exception.
`model_attempted` means the facade was called, not that its artifact was loaded
or a numerical forward pass completed. Fallback stages distinguish
`input_projection`, `inference`, `score_decode`, and `blend`; only exception
class is retained. Model scores are the decoded pre-blend values, not newly
calibrated probabilities. Missing/unreached evidence stays `None`; a failed
model path uses effective feature weight 1.0, independently of configured blend
weights. `votes` is absent (`None`) before voting, then records the exact trend,
RSI, MACD-z and momentum contributions. No model parameters are stored here.

S8 retains supplied UTC candle identity; naive time is UTC and missing/invalid
time is `ts=""`. Existing `reason` retains `INVALID_PRICE_OR_ATR`,
`SCORE_BELOW_MINIMUM`, `NO_DIRECTIONAL_VOTE`, `CONFIDENCE_BELOW_MINIMUM`, or
`SIZING_REJECTED`. Successful fallback keeps an empty rejection reason while
its model status explains the degraded path. The broad model fallback and
strict ordinary numeric-input exceptions are preserved. No versioned feature
schema, vector, FM, model artifact/selection, config or trading policy change.
See [S8 tests](../../tests/test_s8_observation_evidence.py).

## S7 observation evidence correction (2026-10-29)

S7 retains the supplied candle key normalized to UTC; naive runtime time is UTC,
missing/invalid time is `ts=""`. This identifies the observed bar and does not
infer close/availability time. Existing optional `StrategyResult.reason` and
saved audit fields retain eleven explicit vetoes: `MISSING_SPREAD`,
`NONFINITE_SPREAD`, `NONFINITE_VOLATILITY_RATIO`,
`VOLATILITY_AT_OR_ABOVE_MAXIMUM`, `SPREAD_ABOVE_MAXIMUM`,
`NO_DIRECTIONAL_TREND`, `ZONE_PROXIMITY_UNAVAILABLE`,
`ZONE_PROXIMITY_BELOW_MINIMUM`, `CONFIDENCE_BELOW_MINIMUM`,
`INVALID_PRICE_OR_ATR`, and `SIZING_REJECTED`. Success has an empty reason.

NaN and infinities in spread/volatility guards now reject explicitly; all finite
guard thresholds and score/BOS/geometry policy remain unchanged. Unavailable
proximity includes missing context or invalid radius/price ATR; it does not
always establish missing zones. Other missing numeric inputs still raise under
the existing strict-input/orchestrator fallback policy. No model-vector,
formula, concept binding, config activation or observation schedule changes.
See [S7 tests](../../tests/test_s7_observation_evidence.py).

## S6 observation evidence correction (2026-10-28)

S6 adopts supplied UTC candle-key output identity; naive runtime time is UTC,
missing/invalid time is `ts=""`, never processing time. Raw candle timestamps
still drive existing buffer contiguity; normalization does not alter state or
infer close/availability time. Existing optional `StrategyResult.reason` retains
`MISSING_SPREAD`, `OUTSIDE_SESSION_HOURS`, `SPREAD_ABOVE_MAXIMUM`,
`VOLATILITY_ABOVE_MAXIMUM`, `NO_MACD_MOMENTUM_SIGNAL`, `INVALID_PRICE_OR_ATR`,
`CONFIDENCE_BELOW_MINIMUM`, or `SIZING_REJECTED`. JSON and saved per-strategy
audits retain timestamp/reason; success has an empty reason.

Histogram observation still precedes quality vetoes; zero remains nonnegative
for the optional cross bonus. A gap removes that bonus, not necessarily entry
eligibility. Missing numeric inputs preserve exception/fallback semantics;
their diagnostic coverage remains open. No model-input, formula, activation or
schedule change. See [S6 tests](../../tests/test_s6_observation_evidence.py).

## S5 observation evidence correction (2026-10-28)

S5 adopts the existing supplied-candle-key contract: normalize `timestamp` to UTC,
treat naive runtime time as UTC, and retain missing/invalid time as `ts=""`.
It never substitutes processing time or infers candle-close availability. Legacy
decisions remain unchanged when time is unavailable, without causal certification.

Existing optional `StrategyResult.reason` now distinguishes S5's explicit vetoes:
`MISSING_SWING_CONTEXT`, `INVALID_PRICE_ATR_OR_RANGE`, `RANGE_BELOW_MINIMUM`,
`GRID_STEP_BELOW_MINIMUM`, `NO_NEARBY_GRID_LEVEL`, `MISSING_ZONE_CONTEXT`,
`VOLATILITY_BLOCKED`, `CONFIDENCE_BELOW_MINIMUM`, and `SIZING_REJECTED`.
JSON and saved per-strategy audits retain both fields; success retains an empty
reason. Numeric/pattern-input exceptions preserve existing propagation/fallback;
their reason coverage remains open. No new model input, FM, config activation
or order/position-management authority. See [S5 tests](../../tests/test_s5_observation_evidence.py).

## S4 canonical spread and observation evidence (2026-10-28)

S4 resolves existing FM-030 from raw EMA prices, relative ATR and close. It does
not infer that identity from the `ema_spread` slot, which other configs can bind
to legacy FM-022. No registered formula, vector or artifact changes.
Its output `ts` now uses the supplied candle key normalized to UTC; naive
runtime time is UTC, unavailable/invalid time is empty. Raw timestamps still
drive the existing exact-bar contiguity checks; metadata normalization does not
change state eligibility or infer candle-close availability.

Existing optional `StrategyResult.reason` retains `INVALID_PRICE_ATR_OR_EMA`,
`PREVIOUS_BAR_UNAVAILABLE`, `NONCONTIGUOUS_BAR`, `SPREAD_BELOW_MINIMUM`,
`NO_ELIGIBLE_CONTRACTION`, `CONFIDENCE_BELOW_MINIMUM`, or `SIZING_REJECTED`.
When the original combined gate rejects on both continuity and magnitude,
the continuity reason takes precedence. JSON and saved per-strategy audits
retain timestamp/reason; success has an empty reason. Exceptions and prior-state
update order remain unchanged. No schedule activation or full reason coverage
for orchestrator exception fallback is claimed. See [S4 tests](../../tests/test_s4_canonical_observation.py).

## S2 observation evidence correction (2026-10-28)

S2 adopts the existing S1/S3 observation contract: supplied candle `timestamp`
normalized to UTC, with naive runtime timestamps treated as UTC; missing or
invalid time is `ts=""`, never processing time. This is the supplied bar key,
not an inferred close/availability time. Legacy decisions remain unchanged
when time is unavailable, without establishing causal observation identity.

Existing optional `StrategyResult.reason` retains S2's five explicit vetoes:
`MISSING_BAND_CONTEXT`, `INVALID_PRICE_OR_ATR`, `NO_ELIGIBLE_REVERSION`,
`CONFIDENCE_BELOW_MINIMUM`, and `SIZING_REJECTED`. Success retains an empty
reason. JSON and saved per-strategy audits retain `ts` and `reason`. Missing
numeric/pattern input exceptions preserve their existing propagation and
orchestrator fallback; their diagnostic coverage is not closed here.
Scoring, canonical measurements, model inputs and activation are unchanged.
See [S2 regression tests](../../tests/test_s2_observation_evidence.py).

## S3 observation evidence correction (2026-10-28)

S3 now adopts S1's observation-time contract: `ts` is the supplied candle key
normalized to UTC (naive runtime time is UTC); missing/invalid time is `""`,
never processing time. This does not infer close/availability time or change a
legacy caller's trading decision when time is unavailable.
Existing optional `StrategyResult.reason` carries S3's explicit vetoes:
`NO_STRUCTURE_BREAK`, `VOLUME_BELOW_MINIMUM`, `MISSING_SWING_CONTEXT`,
`INVALID_PRICE_OR_ATR`, `NO_ELIGIBLE_BREAKOUT`, `CONFIDENCE_BELOW_MINIMUM`,
and `SIZING_REJECTED`. Success retains an empty reason. JSON round-trips and
the existing per-strategy audit retain both fields. Missing numeric-input
exceptions keep existing propagation/orchestrator `fail_open` semantics;
this correction does not certify reason coverage for that fallback.
No schema declaration, model input, FM calculation, scoring policy or production
config changes. See [S3 regression tests](../../tests/test_s3_observation_evidence.py).

## S1 observation evidence correction (2026-10-28)

The unversioned `StrategyResult` has an additive optional `reason: str = ""`.
`to_dict`/`to_json` retain it; `from_dict` accepts older records without it.
It is diagnostic evidence, not another score or execution authority.
S1 now sets `ts` from the supplied candle timestamp, normalized to UTC (naive
runtime timestamps are UTC). Missing or invalid candle time yields `ts=""`,
explicitly unavailable; it never fabricates historical identity from processing time.
Legacy callers retain their trading decision when time is unavailable; those results
do not establish causal observation identity. S3 now adopts the same contract;
uncorrected strategies retain their existing
timestamp defaults. This records the supplied bar key, not a guessed close/availability time.

S1 no-trade reasons distinguish `CRT_SCORER_ERROR: <detail>`, `SCORE_BELOW_MINIMUM`,
`NO_DIRECTIONAL_SETUP`, `INVALID_PRICE_OR_ATR`, and `SIZING_REJECTED`.
Both scorer-returned failures and raised scorer exceptions retain their detail.
Success retains an empty reason. Strategy policy, model inputs and feature schema
are unchanged. See [focused regression tests](../../tests/test_s1_observation_evidence.py).
The saved strategy audit's per-strategy entries also retain `ts` and `reason`.
The audit envelope's existing timestamp remains separate from each observation time.

## S16 exact structural target context (2026-10-28)

The strategy-only context envelope retains `bar: {instrument, timeframe, timestamp}`
and a typed `values` mapping. FM-149..152 publish optional `pdh_level`, `pdl_level`,
`eqh_level`, `eql_level` prices. Every published price has sibling `_id`,
`_formed_at`, `_available_at` fields. IDs bind source kind, instrument, timeframe,
originating timestamp and exact source price; they do not use rolling array offsets.
Timestamps are canonical UTC ISO strings. Availability is the first causal producer
observation of that selected source, never a guessed timestamp from a future bar.

Rejection target prices remain FM-142 `rejection_bear_zone_low` (BUY) and
`rejection_bull_zone_high` (SELL), with `rejection_{bear,bull}_zone_id`,
`_formed_at`, `_available_at` metadata. Presence and side still come from their
existing registered producers. Missing prices/metadata are omitted by the context
reader. Nonfinite prices, malformed timestamps and future-available candidates do
not qualify for S16; another valid candidate may still qualify.

These columns are outside `CANONICAL_FEATURES` and every trained vector. S16 takes
the nearest eligible price ahead of entry and retains FM-129 for its reward/risk
predicate. It never falls back to inverse-tanh targets. Raw `StrategyResult` shape,
configuration thresholds, execution sizing and risk/planner authorities are unchanged.
See [the source/context/strategy integration tests](../../tests/test_s16_exact_target_context.py)
and [scoped correction record](../analysis/strategy-fm-policy-boundary-review-2026-10-27.md#11-s16-exact-price-integration).

## Consensus handoff and fusion weight audit (2026-10-27)

`OrchestratorResult.to_fusion_context()` returns an empty mapping for non-actionable
results; otherwise `strategy_consensus_score: float` is the aggregate **score** and
`strategy_consensus_direction: int` is BUY=1 or SELL=-1. Both live and replay callers
use this adapter; confidence remains separate.

On weighted aggregation, `FusionEngine.compute()` returns `final_score_path: "compute"`
and `weight_audit: {source, regime, resolved_weights, effective_weights, contributions,
consensus_present, consensus_score, weighted_score, scope}`. Source is `explicit`,
`regime` or `scalar`; regime is the normalized lookup key or null when no lookup ran.
Weight/contribution maps use the four canonical engine keys plus `strategy_consensus`.
Values retain full precision; scope is `compute_pre_convergence`. Contributions explain
the weighted score before convergence and final rounding. Dead-zone exclusion changes
effective weights; absent consensus is separately flagged and retains the existing
zero-score denominator behavior. Early rejection has no aggregation audit.

EngineRunner retains this mapping in `fusion` and its audit. If the optional evaluate
path replaces the score, `final_score_path: "evaluate"`; the retained compute audit is
shadow evidence and cannot explain that final score. See the
[design](../implementation_plan/strategy-feature-model-design-2026-10-27.md) for planned
research envelopes, distinct from this implemented return shape.

> Canonical data shapes of the Tradelatest codebase.
> This is **not** an ORM schema — there is no database. Shapes live in Python
> dataclasses, enums, JSON configs, and JSONL audit lines.

---

## 1. "Model" Inventory (no DB — all in-memory + JSON)

The codebase has **no SQL models and no ORM**. Persisted state falls into three categories:

| Storage                                                             | Shape                                 | Persistence              |
| ------------------------------------------------------------------- | ------------------------------------- | ------------------------ |
| `configs/production/*.json`                                         | Versioned config (section-per-key)    | Immutable once promoted  |
| `configs/promotion_log.jsonl`, `logs/*.jsonl`                       | Append-only event lines               | Immutable, ordered       |
| `results/tuner/*.json`, `results/validation/{approved,rejected}/*.json` | Artifacts keyed by SHA-256 or label | Regenerable              |
| In-memory: `core/feature_store.py`, `FeatureMonitor` window=500     | Rolling buffers                       | Process-lifetime only    |
| `models/zone_registry.json`, `models/rr_model.json`                 | Model-metadata JSON                   | Atomic-replace (GOV-3)   |

---

## 2. Core Dataclasses

### 2.1 Market primitives — `src/config_layer/crt_engine_v2.py`

```python
@dataclass
class Candle:
    timestamp: datetime
    open:      float
    high:      float
    low:       float
    close:     float
    volume:    float = 0.0
    index:     int   = 0   # candle position in the source series; [PATCH 4] time-based rules

@dataclass
class Range:
    low:         float
    high:        float
    expansion:   float     # expansion multiplier vs. ATR
    age_candles: int

@dataclass
class Trade:
    entry:     float
    exit:      float
    sl:        float
    tp:        float
    direction: "Direction"
    rr_ratio:  float
```

### 2.2 Backtest configuration — `src/runtime/backtest_v2.py`

```python
@dataclass
class BacktestConfig:
    retest_depth_max:             float
    retest_atr_depth_fraction:    float
    body_ratio_min:               float
    atr_multiplier_min:           float
    expansion_atr_min_distance:   float
    # ... additional config-driven fields consumed by BacktestRunner

    @classmethod
    def from_prod_config(cls, prod_cfg: dict) -> "BacktestConfig":
        """Factory — every field reads from configs/production/*.json."""
```

**`TradePathStats`** (Metrics Layer V2 — Layer A; on `TradeRecord.path`). Raw within-trade path
observations tracked once per bar (strictly after entry, incl. the exit bar) by
`TradeJournal.observe_open_bar`, deliberately identical to `execution.primitives.forward_walk`
(the verifying oracle). Observation-only — never feeds the exit decision.

```python
@dataclass
class TradePathStats:
    mfe_price: float; mae_price: float           # entry_raw-relative excursion (>=0 / <=0)
    bars_to_peak: int; bars_to_trough: int; bars_observed: int
    mfe_rr: float; mae_rr: float                 # derived at close (raw risk basis)
    capture_ratio: float|None                    # realized_raw / mfe   (None if mfe<=0)
    giveback: float|None                         # (mfe-realized_raw)/mfe
    time_efficiency: float|None                  # bars_to_peak / duration
    adverse_efficiency: float|None               # |mae_rr| / mfe_rr
```

**`BacktestMetrics.distribution["metrics_v2"]`** (Layer B aggregate; additive telemetry, mirrors
the ROI block). Independently recomputed by `analytics/metrics_oracle.py` for parity:

```python
{
  "rr":            {avg_realized_rr, avg_planned_rr, median_rr, rr_p10, rr_p50, rr_p90},
  "concentration": {largest_winner_rr, largest_loser_rr, top5_win_contribution_pct},
  "distribution":  {trades_per_week, trades_per_month, trades_per_session: {sess: n}, median_duration},
  "survival":      {median_capture_ratio, median_giveback, median_bars_to_peak,
                    mfe_rr_p50, mfe_rr_p90, mae_rr_p50, mae_rr_p90},
  "efficiency":    {median_time_efficiency, time_efficiency_p90, median_adverse_efficiency},
}
```

Multi-instrument `aggregate_summary.json` additionally carries `trades_per_symbol` and
`symbol_attribution` (per-symbol expectancy / PF / avg_rr / drawdown / trades_pct). Independently
recomputed by `analytics/metrics_oracle.py` (Oracle V2 + V3: efficiency / symbol-attribution /
concentration) for the parity gate.

### 2.2c Cost-model identity stamping — `src/runtime/backtest_v2.py` (CH-cost-model-identity-stamp)

Every `XAUUSD_trades.csv` row and `XAUUSD_summary.json` now carries an auditable
cost/denominator identity alongside `config_version`/`run_id`, so `pnl_rr_net` is
readable without the sidecar config dump. Pure additive metadata — no PnL math changes.

| Field | Meaning | Derivation |
|---|---|---|
| `cost_model_id` | Which cost surface produced `pnl_rr_*` | `backtest_g1g2_v2` (the production G1/G2 spread+slippage surface). `flat_12bps` / `metals_mt5_v1` / `backtest_zero_cost` are reserved ids, not reachable on the production path. |
| `cost_model_params_hash` | Deterministic identity of the 4 cost knobs (`slippage_enabled`, `slippage_atr_fraction`, `slippage_seed`, `simulated_spread_pct`) | `sha256(canonical_json(knobs))[:16]` — excludes `pip_size` (owned by the R-denominator). |
| `risk_denominator_id` | Which R-unit `pnl_rr_*` was divided by | `entry_fill_to_sl__v1` = `|entry_fill - sl| / pip_size`. Versioned: a formula change emits a NEW id. |

- On `trades.csv`: three new columns (constant across rows), added after `config_version`.
- On `summary.json`: three new keys.
- On `report.txt`: one new line in the `TRADE COSTS` block — `Cost model applied: <id>`.
- Strict reads: a missing cost knob raises `KeyError` at `BacktestConfig.from_prod_config`
  (never a silent default or an empty hash).


An **Interpreter** is an event/feature producer (Level 4), distinct from a research `Hypothesis`
(trade emitter). Measured by bridging to a `Hypothesis` via `adapter.InterpreterHypothesis` →
`forward_walk` + `QualificationGate` (reused oracle; no new oracle). Pure / deterministic /
no-lookahead / identity-blind; `meta` opaque (forbidden for decisions); `explain()` telemetry-only.

```python
class EventKind(Enum):  # drift guard; extended per real interpreter (+a test)
    BREAKOUT; REVERSAL; SPRING; CATAPULT; OBSERVATION
    DOUBLE_TOP_BREAKOUT; DOUBLE_BOTTOM_BREAKDOWN   # Plan 5 — P&F (PNF-v1)

@dataclass(frozen=True)
class InterpreterEvent:
    kind: EventKind; confidence: float; strength: float   # confidence=how sure, strength=how powerful
    direction: Optional[Direction] = None                 # reuse frozen Direction; None = non-directional
    entry/sl_atr_mult/tp_atr_mult/atr: Optional[float]    # geometry → adapter Signal (directional only)
    meta: Mapping[str, Any]                               # OPAQUE telemetry; never a decision input

@dataclass(frozen=True)
class InterpreterReading:
    events: list[InterpreterEvent]; confidence: float
    trace_id: str                       # {NAME}-v{version}-{YYYYMMDD-HHMMSS} (deterministic)
    observation_time: datetime          # window's last bar ts (never wall-clock)
    schema_version: str = "1.0"; unknowns: list[str] = []; failure_conditions: dict = {}

@runtime_checkable class Interpreter(Protocol):  # name/family/economic_rationale + observe()+explain()
class BaseInterpreter:  # subclass _observe()->(events,confidence); base validates + stamps provenance
```

`InterpreterHypothesis(interp)` (adapter) implements `Hypothesis.detect()` — directional events →
`Signal`s (provenance in `Signal.meta`). Identity-blind: detect() reads only events.

### 2.3 Control plane — `src/control_plane/types.py`

```python
@dataclass
class CommandSpec:
    name:        str
    description: str
    category:    str             # e.g. "training" | "backtest" | "promotion"
    argv:        list[str]       # command template with {placeholder} tokens
    params:      list[dict]      # [{name, type, default, required}]

@dataclass
class RunRecord:
    run_id:       str
    command_name: str
    status:       str            # "pending" | "running" | "succeeded" | "failed"
    started_at:   datetime
    finished_at:  datetime | None
    argv:         list[str]
    exit_code:    int | None
    log_path:     str
    artifacts:    list[str]
```

### 2.4 Agent — `src/agent/state.py`, `src/agent/plan_compiler.py`

```python
@dataclass
class ToolStep:
    tool_name: str
    args:      dict              # may contain {placeholder} tokens resolved by ArgFiller
    required:  bool = True

@dataclass
class Plan:
    intent_key: str
    steps:      list[ToolStep]

@dataclass
class AgentState:
    session_id:      str
    messages:        list[dict]      # [{role, content}]
    last_intent:     str | None
    last_outcome:    dict | None     # {success: bool, metrics: dict, error: str | None}
```

---

## 3. Enums

### 3.1 CRT state machine — `src/config_layer/crt_engine_v2.py`

```python
class CRTState(Enum):
    RANGE         = "RANGE"
    SWEEP         = "SWEEP"
    DISPLACEMENT  = "DISPLACEMENT"
    EXPANSION     = "EXPANSION"
    RETEST        = "RETEST"
    EXECUTION     = "EXECUTION"
    RESOLUTION    = "RESOLUTION"

class Direction(Enum):
    LONG  = "LONG"
    SHORT = "SHORT"
    NONE  = "NONE"

class RejectReason(Enum):
    LOW_SCORE        = "LOW_SCORE"
    OUTSIDE_SESSION  = "OUTSIDE_SESSION"
    NO_DOUBLE_SWEEP  = "NO_DOUBLE_SWEEP"
    NEWS_FILTER      = "NEWS_FILTER"
    HIGH_SPREAD      = "HIGH_SPREAD"
    INVALID_STATE    = "INVALID_STATE"
```

### 3.2 Intent (agent + execution planner)

```python
# Defined contextually per config; canonical set used by ExecutionPlannerV1_2:
INTENT = Literal["BREAKOUT", "PULLBACK", "REVERSAL", "LIQ_SWEEP"]
```

### 3.3 Engine completeness — `src/core/engine_runner.py`

```python
EXPECTED_ENGINES: set[str] = {"crt", "gaussian", "zone_gate", "rr"}
```

---

## 4. Feature Schema

### 4.1 Canonical 79-dim vector — `src/features/feature_schema.py`

> **Schema v9.0 = 79 features** (2026-10-08, CH-card-identity-census-v9: 8 card identities
> appended at 71-78 — `morning_star`, `higher_low`, `lower_high`, `sideways`, and the four
> rejection-block present/distance slots. `wait_for_next_candle` (FM-128) and
> `reward_risk_bracket` (FM-129) are identities with an empty vector. Slots 0-70 unchanged
> by position). Before that:
> **Schema v8.0 = 71 features** (2026-10-08, F-118 / CH-candle-pattern-observations-v8: 17
> candle-pattern observations appended at 54-70 from `features/candle_patterns.py`; slots 0-53
> unchanged by position). Before that:
> **Schema v7.0 = 54 features** (2026-10-08, F-117 / CH-feature-semantic-fixes-v7: six SMC
> presence flags appended at 48-53; slots 0-47 unchanged by position). Before that:
> **Schema v6.0 = 48 features** (`SCHEMA_VERSION`, `CANONICAL_FEATURE_DIM`, source-verified
> 2026-09-23). Corrected from a stale 39-name/v4.0 table below — this doc had drifted twice:
> once to 38-dim/v3.0 (corrected 2026-08-07), then again past the v5.0 SMC addition (F-076,
> 39→48) and the v6.0 name-only rename (F-107, `trend_strength`→`trend_strength_z`,
> `candles_since_retest`→`candles_since_sweep`) without this table following either. Both
> corrections are DOC_DRIFT (§6.2 rule 2) — code and the F-076/F-107 finding rows were already
> right; only this table was stale. `feature_schema.py` is authoritative; quote
> `CANONICAL_FEATURE_DIM`/`SCHEMA_VERSION` from the module, not a number from this doc.
> `SCHEMA_V2_FEATURE_DIM = 35` and `SCHEMA_V3_FEATURE_DIM = 38` remain as backward-compat
> sentinels for models storing an earlier layout.

```python
CANONICAL_FEATURE_DIM = 79   # == len(CANONICAL_FEATURES); hard-asserted at import
SCHEMA_VERSION = "9.0"       # v2.0=35; v3.0=38; v4.0=39 (MACD split + candle_range rename +
                              # FM-052 domain); v5.0=48 (+9 SMC primitives, F-076); v6.0=48
                              # (NAMES ONLY — F-107, see indices 11 and 35 below); v7.0=54
                              # (+6 SMC presence flags, F-117, indices 48-53); v8.0=71
                              # (+17 candle-pattern observations, F-118, indices 54-70);
                              # v9.0=79 (+8 card identities, indices 71-78)

CANONICAL_FEATURES: tuple[str, ...] = (
    "open", "high", "low", "close", "volume",             # 0-4
    "volume_ratio",                                        # 5
    "double_sweep",                                         # 6
    "ema_fast", "ema_slow", "ema_spread",                  # 7-9
    "trend_bias", "trend_strength_z",                      # 10-11 (v6.0: renamed from "trend_strength" — the slot always carried the rolling z-score; the raw chain is the non-canonical "trend_strength_raw")
    "momentum_score",                                       # 12
    "atr", "volatility_ratio",                             # 13-14
    "rsi_14",                                               # 15
    "macd_line", "macd_signal",                            # 16-17
    "macd_hist_raw", "macd_hist_z",                        # 18-19 (v4.0: split from v3.0 "macd_hist")
    "sweep_detected", "liquidity_sweep", "break_of_structure",  # 20-22
    "swing_high", "swing_low", "higher_high", "lower_low", # 23-26
    "body_size", "candle_range", "body_ratio",             # 27-29 (v4.0: "candle_range" renamed from v3.0 "wick_size")
    "volatility_regime",                                    # 30
    "session", "hour_of_day",                              # 31-32
    "disp_strength", "retest_depth", "candles_since_sweep",  # 33-35 (v6.0: renamed from "candles_since_retest" — always counted bars since the last liquidity sweep)
    "liquidity_distance", "liquidity_pressure_score", "volume_spike",  # 36-38
    "order_block_distance", "fvg_distance", "breaker_distance",       # 39-41 (v5.0: SMC primitives, F-076)
    "mitigation_block_distance", "pdh_distance", "pdl_distance",      # 42-44 (v5.0: SMC primitives, F-076)
    "eqh_distance", "eql_distance", "change_of_character",            # 45-47 (v5.0: SMC primitives, F-076)
    "order_block_present", "fvg_present", "breaker_present",          # 48-50 (v7.0: presence flags, F-117 — 1 = a zone exists;
    "mitigation_block_present", "eqh_present", "eql_present",         # 51-53  the *_distance 0.0 is otherwise ambiguous)
    "upper_wick_ratio", "lower_wick_ratio",                           # 54-55 (v8.0: candle-pattern observations, F-118 — wick shares of range)
    "pin_lower", "pin_upper", "hammer", "shooting_star",              # 56-59 (flags; size gate = range >= k * ATR_abs, FM-074)
    "doji_material", "dragonfly_doji", "gravestone_doji",             # 60-62 (flags)
    "engulfing_bull", "engulfing_bear", "inside_bar",                 # 63-65 (two-bar flags; never across a session/weekend gap)
    "compression_ratio", "rejection_intensity_signed",                # 66-67 (range/prev range clipped [0,10]; lower-minus-upper wick share)
    "rejection_intensity_lower", "engulfing_strength",                # 68-69
    "rejection_intensity_upper",                                       # 70
    "morning_star",                                                    # 71 (v9.0: three-bar shape, FM-120)
    "higher_low", "lower_high", "sideways",                           # 72-74 (v9.0: swing-sequence states, FM-121..123)
    "rejection_bull_present", "rejection_bear_present",               # 75-76 (v9.0: live rejection block, FM-124..125)
    "rejection_bull_distance", "rejection_bear_distance",             # 77-78 (v9.0: 0 when no block, FM-126..127)
)

FEATURE_SCHEMA: dict[str, type]   # name → type (float | int | str | bool | dict)

# Read-side only — decodes historical v3.0 records; never emitted by new code:
SCHEMA_V3_ALIASES: dict[str, str] = {
    "wick_size": "candle_range",
    "macd_hist": "macd_hist_z",   # v3.0's single field was the z-scored value, not the raw diff
}

# Read-side only — decodes <=v5.0 records; never emitted by new code (v6.0, F-107):
SCHEMA_V5_ALIASES: dict[str, str] = {
    "trend_strength": "trend_strength_z",
    "candles_since_retest": "candles_since_sweep",
}
```

Changes to `CANONICAL_FEATURES` or `FEATURE_SCHEMA` **break backward compatibility** — baseline must be re-captured.

### 4.1a Formulas stated by `canonical_feature_atlas.html` (2026-10-12)

`canonical_feature_atlas.html` inventories the live schema 9.0 vector: 79 names in `CANONICAL_FEATURES` order, with `SCHEMA_HASH` `3883362033ca8cfcc5a263306dd6b5fe` and `FEATURE_ORDER_HASH` `79e6c8f97c5d956e` (checked against an import on 2026-10-12). `formulaDefined` stays false. The page states a mathematical formula for one slot. Each of the 79 names shows the FM id whose ontology `vector_key` is that name and which is listed in `fm_id_values.html`. A column titled `gemini feature names` shows the pasted Gemini label for that FM id. A column titled `chatgpt feature names` shows the pasted ChatGPT label for that FM id. A column titled `grok review` names the quantity computed by the `fm_id_values.html` formula for that FM id. A column titled `deepseek feature names` shows the pasted DeepSeek label for that FM id. The Feature name column remains the live `CANONICAL_FEATURES` name. Ontology formula strings are unchanged.

| Slot | Formula the atlas states | Schema identity |
|---|---|---|
| `body_ratio` (snapshot index 29) | Pipeline/backtest candidate: `abs(close - open) / (high - low)`. Historical implementation: `abs(close - open) / total_wick`. The live-hook formula is left for source inspection. | Already registered. FM-001 formula is `abs(close - open)`. FM-002 formula is `high - low`. FM-010 numerator is `body_size`, denominator is `candle_range`. `candle_math.body_ratio` returns 0 when range is not positive; the atlas leaves that edge policy unresolved. FM-013 numerator is `body_size`, denominator is `total_wick`, and that identity is not this slot. |

`session` and `double_sweep` have audit text in the same file. The session mapping table is stated as absent. Double-sweep formula ownership is stated as unresolved. No formula was copied onto those slots from this file. The other 45 rows supply a name and a dtype. Their formulas stay the ontology formulas already registered for those names.

### 4.2 SchemaObject wrapper

```python
SchemaObject(name: str, n_features: int, version: str, features: list)
# Read-only metadata: name, n_features, version, checksum
# List-shaped copies: features, feature_names, schema["features"], schema.get("features")
# Mapping reads: __getitem__, get, __contains__, keys, values, items
```

The descriptor stores an immutable snapshot of the ordered model-input names. Construction
rejects a dimension that differs from the supplied name count. Public list and mapping reads
return detached feature lists; caller mutation cannot change the descriptor or invalidate its
checksum. Metadata cannot be reassigned. Valid descriptors retain the existing checksum format.

Model descriptors bind their own declared names, order and dimension; they do not require every
model to use the full canonical vector. Named rule inputs retain their separate explicit field
contracts. FR-243 (2026-10-27) also makes canonical generation reject duplicate `vector_key`
names at distinct indices. Canonical names, order, dimension, schema version and hashes are unchanged.

---

## 5. ValidationReport (primary decision DTO)

Produced by `ConfigValidator.validate()` — this is the only object that unlocks promotion.

```python
ValidationReport = {
    # ── Top-level outcome ─────────────────────────────────────────
    "decision":           Literal["APPROVE", "REJECT"],
    "config_id":          str,
    "validated_at":       str,                  # ISO-8601 UTC
    "params":             dict,                 # input params echoed

    # ── Aggregate metrics ─────────────────────────────────────────
    "metrics": {
        "final_score":          float,
        "mean_score":           float,
        "consistency_penalty":  float,          # penalty for cross-instrument variance
        "total_trades":         int,
        "max_drawdown":         float,          # percent, e.g. 22.5
    },

    # ── Per-instrument breakdown ──────────────────────────────────
    "per_instrument": {
        "EURUSD": {
            "score":          float,
            "trades":         int,
            "win_rate":       float,            # 0.0 – 1.0
            "expectancy_rr":  float,            # R-multiples per trade
            "max_drawdown":   float,
            "total_pnl_rr":   float,
            "error":          str | None,
        },
        # ... one entry per CSV passed in
    },

    "instruments_tested": list[str],

    # ── Gates ─────────────────────────────────────────────────────
    "hard_failures": list[str],                 # e.g. "min_trades", "max_drawdown", "min_fitness"
    "warnings":      list[str],                 # soft-gate messages
}
```

### 5.1 Hard + Soft gate thresholds (read from config)

```python
# From configs/production/v1_multi_2026_03.json → "config_validator":
{
    "min_trades_per_instrument": 10,            # HARD
    "max_drawdown_pct":          35.0,          # HARD
    "score_threshold":           0.15,          # HARD (min fitness)
    "min_win_rate":              0.35,          # SOFT
    "min_expectancy":           -0.5,           # SOFT (R multiples)
    "max_score_std_dev":         0.2,           # SOFT (cross-instrument consistency)
    "trade_count_target":        100,
    "fitness_weights": {
        "expectancy_rr":   0.5,
        "win_rate":        0.2,
        "trade_count_norm": 0.2,
        "drawdown":        0.1
    }
}
```

### 5.2 GoalSpec / GoalReport — Goal Layer (economic objective)

`GoalSpec` (`src/config_layer/goal_schema.py`) is the frozen, machine-readable economic
objective loaded from the `goal` config section (id **G001**). `GoalReport`
(`src/config_layer/goal_validator.py`) is the comparison of measured metrics against it,
emitted as additive telemetry at `BacktestMetrics.distribution["goal_report"]`.

```python
GoalSpec = {                                    # frozen dataclass; all targets Optional
    "enabled":  bool,                           # False ⇒ advisory no-op (no/absent section)
    "goal_id":  str,                            # "G001"
    "enforce":  bool,                           # DORMANT (default False)
    "trades_per_month_min/target/max": float | None,
    "avg_rr_min": float | None, "win_rate_min": float | None,
    "max_drawdown_pct_max": float | None, "expectancy_r_min": float | None,
    # + risk_per_trade_target, timeframe_*, instruments, reaction_only/human_execution/no_prediction
}

GoalReport = {                                  # → distribution["goal_report"]
    "enabled":  bool,
    "enforced": bool,                           # mirrors GoalSpec.enforce
    "goal_id":  str,
    "decision": "PASS" | "FAIL",                # disabled or all-SKIP ⇒ PASS
    "criteria": [                               # one row per declared bound
        {"name": str, "comparator": ">=" | "<=", "target": float,
         "actual": float | None, "gap": float | None,   # gap>0 ⇒ satisfied w/ margin
         "status": "PASS" | "FAIL" | "SKIP"},   # SKIP ⇒ metric not supplied (never fails)
    ],
}
```

Authority: advisory-only in the backtest hot path (measure-only). Promotion HARD-blocks on a
FAIL **only when** `goal.enforce=True` — `config_validator._run_quality_gates` folds the failed
criteria into `ValidationReport.hard_failures`.

---

## 6. GateResult — `UltronRiskGate.evaluate()` return shape

```python
GateResult = {
    "approved":             bool,
    "final_position_size":  float,              # lots / units
    "rejection_reason":     str | None,         # one of the rejection categories below
    "checks": {
        "ttl_expired":          bool,
        "rr_floor":             bool,
        "daily_trade_limit":    bool,
        "kill_switch":          bool,           # daily-loss breach
        "portfolio_exposure":   bool,
        "sl_distance":          bool,
    },
    "evaluated_at":         str,                # ISO-8601
}
```

---

## 7. ExecutionPlan — `ExecutionPlannerV1_2.plan()` return shape

```python
ExecutionPlan = {
    "execution_id":        str,                 # deterministic per (signal_id, candle_ts)
    "entry":               float,
    "sl":                  float,
    "tp":                  float,
    "rr_ratio":            float,
    "position_size_hint":  float,               # pre-risk-gate sizing hint
    "ttl_seconds":         int,                 # intent-specific
    "intent":              Literal["BREAKOUT","PULLBACK","REVERSAL","LIQ_SWEEP"],
}
```

Per-intent multipliers are read from `configs/production/*.json → execution_planner`:

```python
{
    "BREAKOUT":   {"tp_atr_mult": 2.5, "ttl_seconds": 1800, "default_sl_atr_mult": 1.0},
    "PULLBACK":   {"tp_atr_mult": 2.0, "ttl_seconds": 3600, "default_sl_atr_mult": 1.2},
    "REVERSAL":   {"tp_atr_mult": 3.0, "ttl_seconds": 2400, "default_sl_atr_mult": 1.5},
    "LIQ_SWEEP":  {"tp_atr_mult": 2.0, "ttl_seconds": 900,  "default_sl_atr_mult": 0.8},
}
```
(Exact values live in the active production config — do not hard-code.)

---

## 8. Production Config JSON (top-level shape)

```python
ProductionConfig = {
    "version":            str,                  # e.g. "v1_multi_2026_03"
    "created_at":         str,                  # ISO-8601
    "config_hash":        str,                  # SHA-256 of canonicalised JSON (minus this field)

    "params":             dict,                 # CRT tunable parameters → CRTConfig
    "engine_runner":      dict,                 # model_path, sessions, thresholds, flags
    "execution_planner":  dict,                 # per-intent multipliers + defaults
    "ultron_risk_gate":   dict,                 # sizing, daily limits, kill-switch thresholds
    "fusion_engine":      dict,                 # weight_crt/gaussian/zone_gate/rr, normalizer
    "decision_engine":    dict,                 # fusion_min_score, per-regime thresholds
    "crt_engine":         dict,                 # CRT state-machine parameters
    "governance":         dict,                 # shadow_promotion config
    "llama_gate":         dict,                 # server_url, timeouts, fail_count_disable
    "config_validator":   dict,                 # hard + soft gate thresholds, fitness weights
    "goal":               dict,                 # G001 economic-objective targets (Goal Layer)
    "agent":              dict,                 # BitNet 3B, REPL, copilot_auto_narrate
    "validation_summary": dict,                 # metrics from the approving ValidationReport
}
```

---

## 9. JSONL Audit Line Schemas

Every JSONL line is self-contained. The `timestamp` + `kind` rule applies to **audit/event
streams** (§9.1–9.4); **registry-class** JSONL (§9.5–9.8 and `data/framework_registry.jsonl`,
see `framework_registry_schema.md`) carries `created` / `last_validated` (or a static meta
line) instead — registries are id-keyed truth projections, not time-ordered event logs.

### 9.1 `configs/promotion_log.jsonl`

```python
PromotionLogLine = {
    "timestamp":        str,                    # ISO-8601 UTC
    "kind":             Literal["PROMOTE", "REJECT", "ROLLBACK"],
    "new_version":      str,
    "previous_version": str,
    "config_hash":      str,                    # SHA-256
    "report_id":        str,                    # ValidationReport id
    "score_std_dev":    float,
    "approver":         str,                    # user or "auto"
    "notes":            str | None,
}
```

### 9.2 `logs/agent_audit.jsonl`

```python
AgentAuditLine = {
    "timestamp":    str,
    "session_id":   str,
    "turn_id":      int,
    "intent":       str,
    "plan":         list[str],                  # resolved tool names
    "tool_call":    {"name": str, "args": dict},
    "outcome":      {"success": bool, "metrics": dict, "error": str | None},
}
```

### 9.3 `logs/expansion_trace.jsonl` / `expansion_rejected.jsonl`

```python
ExpansionLogLine = {
    "timestamp":      str,
    "kind":           Literal["STEP", "ACCEPT", "REJECT"],
    "base_version":   str,
    "param":          str,
    "from_value":     float,
    "to_value":       float,
    "score_before":   float,
    "score_after":    float,
    "reason":         str,                      # bounds | regression | hard_gate | accepted
}
```

### 9.4 Event-fabric streams (uniform envelope)

Cross-component telemetry uses one canonical envelope (`make_event_envelope`,
`src/events/event_fabric.py:119`); `payload` is event-specific:

```python
EventEnvelope = {
    "event_id":        str,     # 8-char hex UUID fragment — correlation
    "generation":      int,     # monotonic per-process counter — ordering within session
    "event_type":      str,     # EventType member (src/events/event_fabric.py:56)
    "instrument":      str,     # "" for system-level events
    "source":          str,     # originating component ("CRTEngine", "CognitiveBus", …)
    "timestamp":       str,     # ISO-8601 UTC
    "schema_hash":     str,     # FEATURE_ORDER_HASH at emission — passive drift detector
    "parent_event_id": str,     # causal chain ("" = root)
    "payload":         dict,
}
```

Stream directory (`EventType` → file → emitter; the per-model consumers are indexed in
`active_models.yaml` `reachability.telemetry`):

| EventType | Stream | Emitter |
|---|---|---|
| `ENGINE_TELEMETRY` | `logs/engine_telemetry.jsonl` | `src/utils/engine_telemetry.py` |
| `DECISION_LINEAGE` | `logs/decision_lineage.jsonl` | `src/utils/engine_telemetry.py` |
| `DRIFT_AUDIT` | `logs/drift_audit.jsonl` | `src/replay/replay_drift_governor.py` |
| `TRADE_LIFECYCLE` | `logs/trade_lifecycle.jsonl` | `src/utils/trade_logger.py` |
| `STATE_TRANSITION` | `logs/crt_transitions.jsonl` | `src/config_layer/crt_engine_v2.py` |
| `LLM_TURN` | `multi_llm/turn_ledger.jsonl` | `src/multi_llm/turn_ledger.py` |

### 9.5 `data/findings.jsonl` (GENERATED — never hand-edit)

Machine-readable derived view of `docs/current-findings.md` (the authoritative store, §6.2).
Regenerate: `python scripts/governance/export_findings.py`. Generator:
`src/governance/findings_export.py`; guard: `tests/test_findings_export.py` (determinism +
hand-edit detection). Line 0 is a static meta record (`kind: "meta"`, `schema:
"findings_export/1"`, `source`, `generated_by` — no timestamp, so reruns are byte-identical);
then one line per finding in doc order:

```python
FindingLine = {
    "kind":           "finding",
    "id":             str,          # F-NNN
    "title":          str,          # header text after "F-NNN · "
    "type":           str,          # ARCHITECTURE | ECONOMIC | GOVERNANCE | OPERATIONAL | RISK
    "status":         str,          # VALIDATED | OPEN | DURABLE | SUPERSEDED | RETIRED
    "confidence":     str,          # Certain | Likely | Possible
    "validated":      str,          # YYYY-MM-DD
    "revalidate_by":  str | None,
    "evidence":       str | None,   # verbatim from the doc
    "evidence_paths": list[str],    # committed docs/src/tests/scripts paths cited in the block
    "supersedes":     str | None,
    "superseded_by":  str | None,
    "reversal":       str | None,
    "owner":          str | None,
    "note":           str | None,
    "terminal":       bool,         # SUPERSEDED/RETIRED status or ## Terminal section
}
```

### 9.6 `data/hypothesis_registry.jsonl` (seeded — edit the seed, not the file)

Research-hypothesis registry (H-ids ↔ findings ↔ models). Committed truth =
`scripts/governance/seed_hypothesis_registry.py` (the framework-registry precedent); the JSONL
is its deterministic projection. Module: `src/governance/hypothesis_registry.py`; guard:
`tests/test_hypothesis_registry.py`; query/CI gate:
`python scripts/governance/query_hypotheses.py --validate`.

```python
HypothesisLine = {
    "id":              str,          # H-NNN
    "statement":       str,          # one falsifiable sentence
    "family":          str | None,   # aligns with research Hypothesis.family where a code twin exists
    "status":          str,          # open | validated | falsified | frozen | superseded
    "authority":       "research",   # PINNED — the registry can never grant more (§6.5)
    "findings":        list[str],    # F-ids; must resolve in docs/current-findings.md
    "models":          list[str],    # top-level active_models.yaml keys (minus meta/philosophy)
    "code_hypotheses": list[str],    # names registered in research HYPOTHESIS_REGISTRY (may be [])
    "programs":        list[str],    # pre-registration doc paths
    "evidence":        list[dict],   # {path, line, symbol, type} — framework-registry evidence shape
    "created":         str,          # pinned ISO-8601 (byte-stable reruns)
    "last_validated":  str,
    "notes":           str,
}
```

**Authority note (§6.5).** `status: validated` is a *research* verdict only. The registry
defines **no** promotion thresholds; the only promotion path remains the M4
`QualificationGate` (`src/research/qualification.py`) → `ConfigValidator` →
`PromotionManager`. Enforced by a negative-guard test (no `promotion_requirements` /
`min_delta*` / threshold keys can enter the schema).

### 9.7 `configs/stack_epoch_log.jsonl` (Research Provenance Spine, Phase 0)

Append-only, same discipline as `configs/promotion_log.jsonl` (§9.1) — never rewrite a line.
Module: `src/config_layer/stack_version.py` (`compute_stack_version()` / `resolve_epoch()` /
`append_epoch_record()`). Read-only; `authority: "NONE"` on every line — a `stack_epoch`
changing is a fact about what ran, not permission to run it (§6.5).

Names one composite identity over the four authorities (WHAT `market_ontology.yaml` / HOW
`configs/production/*.json` / WHO `active_models.yaml` / EXECUTION `candle_math.py` +
`derived_math.py` + `feature_schema.py`), so a result can cite *which stack produced it*.
Two hashes, not one — `behavior_hash` covers only inputs that can move a trade ledger
(active formulas via the ontology's `frozen_runtime_keys`, the whole production config file,
schema/execution identity, and only *executing* model checkpoints per
`production_bundle.load_production_bundle().executing_families()`); `provenance_hash` adds
everything else worth auditing (all families regardless of execution status, full-file
ontology/WHO hashes, `ProductionBundle.divergences`). Editing a `notes:`/`taxonomy:` block or
swapping a disabled model's artifact moves `provenance_hash` only — `behavior_hash` stays
byte-identical, which is what makes it safe to cite from a finding.

```python
StackEpochLine = {
    "timestamp":            str,        # ISO-8601 UTC
    "kind":                 str,        # "STACK_EPOCH" | "STACK_PROVENANCE"
    "stack_epoch":          int,        # monotonic; increments ONLY on unseen behavior_hash
    "behavior_hash":        str,        # sha256 hex
    "provenance_hash":      str,        # sha256 hex
    "active_version":       str,        # configs/production/ACTIVE_VERSION at capture time
    "executing_families":   list[str],  # families with executes_checkpoint==True
    "divergences":          list[str],  # ProductionBundle.divergences, reported not resolved
    "authority":            "NONE",     # PINNED
}
```

A `STACK_EPOCH` line mints a new `stack_epoch` (previously-unseen `behavior_hash`); a
`STACK_PROVENANCE` line references the current epoch when only `provenance_hash` moved.
`src/runtime/baseline_capture.py` embeds the same two hashes in its `stack_version` manifest
block, and now resolves all 6 model families' artifact hashes through
`load_production_bundle()` rather than 3 hardcoded registry paths — this fixed a real bug
where it pinned `models/zone_registry.json` (the v3 rollback artifact) instead of the
config-declared `zone_registry_path` (`models/zone_registry_v4_2026_07.json`), and a second
where its `ROOT_DIR` (needed as `src/` for imports) was reused as the repo-root for file
paths, silently nulling `config_sha256` and the registry counts. Guard: `tests/config_layer/test_stack_version.py`.

### 9.8 `data/script_registry.jsonl` (SITS — seeded; edit stubs/overlays, not the file)

Script & Implementation Traceability System inventory. **PRIMARY** truth is hybrid:

1. `docs/governance/script_registry_stubs.jsonl` — machine-owned bulk rows
   (`python scripts/analysis/script_census.py --write-stubs …`; path-stable SCR ids).
2. `scripts/governance/seed_script_registry.py` — curated **overlays** only (purpose /
   category / status refinements).

Generated projection: `data/script_registry.jsonl` (gitignored). Module:
`src/governance/script_registry.py`; guard: `tests/test_script_registry.py`; query:
`python scripts/governance/query_scripts.py --validate`. Design:
`docs/implementation_plan/script-implementation-traceability-sits-design.md`.

**Authority pinned:** `"authority": "inventory"` on every line — no promote / economic power
(§6.5). **Lifecycle** is the sole terminal axis (`SUPERSEDED` / `DEAD` / `ARCHIVED`);
`category` is role-only (no DEAD/SUPERSEDED categories).

```python
ScriptRecord = {
    "id":                     str,   # SCR-NNN (zero-padded; never reuse)
    "path":                   str,   # POSIX repo-relative
    "category":               str,   # PROBE|DIAGNOSTIC|RESEARCH_RUNNER|CANONICAL_CLI|
                                     # TRAINING|GOVERNANCE|DATA|MAINTENANCE|ORPHAN
    "lifecycle":              str,   # ACTIVE|EPHEMERAL|SUPERSEDED|DEAD|ARCHIVED
    "implementation_status":  str,   # LOGIC_IN_SCRIPT|EXTRACTED_TO_SRC|WIRED|REGISTERED|
                                     # TESTED|CLOSED_EPHEMERAL|N_A|ACCEPTED_COLOCATED
    "owner_kind":             str,   # HUMAN|AGENT|MIXED|UNKNOWN
    "owner_ref":              str,
    "purpose":                str,
    "task_refs":              list[str],
    "dest_modules":           list[str],
    "tests":                  list[str],
    "config_keys":            list[str],
    "control_plane_id":       str | None,
    "agent_tool_id":          None,  # reserved v1.1; non-null rejected in v1
    "has_main":               bool,
    "superseded_by":          str | None,  # required when lifecycle=SUPERSEDED
    "created":                str,   # ISO-8601 UTC
    "last_validated":         str,
    "ttl_days":               int | None,  # null until Phase-4 debt curation
    "logic_in_script":        bool,
    "notes":                  str,   # DEAD requires non-empty; valid plan: dest_modules or
                                     # wontfix:reason=…
    "authority":              "inventory",  # PINNED
}
```

PR-2 (Phase 1): full-universe stubs + grandfather pin + `script-matrix.md` + **path-coverage
assert on GREEN_FLOOR** (`tests/test_script_registry.py`, `tests/test_script_matrix_sync.py`).
PR-3 (Phase 2): **grandfather ratchet** — paths outside the pin need overlay classification
(`purpose ≠ GRANDFATHER_UNCLASSIFIED`); change class `SCRIPT_LIFECYCLE_CHANGE`; construction
completion fails if declared scripts omit the SITS floor.
PR-4 (Phase 3): **CANONICAL_CLI ↔ CommandSpec** — seed reverse-maps curated control-plane
scripts; parity floor + `script_canonical_allowlist.json` exceptions; no mass CommandSpec dump.
PR-5 (Phase 4): **TTL debt gate** — calendar age vs `ttl_days`; only curated TTLs bind CI;
`--missing-impl --jsonl` queue-shaped export; debt markdown via `--export-debt-report`.
PR-6 (optional extract): SITS cores under `src/governance/script_{registry,census,seed}.py`;
CLI wrappers thin; `implementation_status` TESTED/WIRED; spine non-import floor.
Empty registry is only valid for offline unit fixtures — production inventory is the committed
stubs set.

### 9.9 `data/module_attribution.jsonl` (seeded; edit stubs/overlays, not the file)

Governance-surface ownership for every `src/**/*.py`. Sibling of §9.8 — same enumerate →
per-item status → ratchet shape, different denominator. Supports exactly one claim:

> **100% ATTRIBUTED** = every `src/` module is claimed by exactly one surface.

That is **not** "every surface is CLOSED". Statuses stay honestly mixed and advance only in
`docs/governance/closure_authority_index.json`, never in this ledger.

1. `docs/governance/module_attribution_stubs.jsonl` — machine-owned bulk rows
   (`python scripts/analysis/module_census.py --write-stubs …`; path-stable MOD ids).
2. Curated **overlays** supply `owner_surface` and any grade advance.

Modules: `src/governance/module_attribution.py` (registry) + `src/governance/module_census.py`
(discovery/merge); guard: `tests/test_module_attribution.py`.

**Authority pinned:** `"authority": "inventory"` on every line (§6.5). `owner_surface` must
resolve to a `surface_id` in the Closure & Authority Index, or be the `UNATTRIBUTED` sentinel.
`participates_in` is **informational only** and never confers ownership — `CLOSURE IS
BOUNDARY-SCOPED AND NON-TRANSITIVE`.

```python
ModuleAttributionRecord = {
    "id":                     str,   # MOD-NNNN (zero-padded; never reuse)
    "module_path":            str,   # POSIX repo-relative; unique across the ledger
    "owner_surface":          str,   # surface_id | "UNATTRIBUTED"  (exactly one)
    "participates_in":        list[str],  # surface_ids; informational, never ownership
    "regime":                 str,   # DECISION|RESEARCH|PLATFORM|SUBSTRATE|
                                     # MODEL_LINEAGE|TERMINAL|UNKNOWN
    "grade":                  str,   # G0_ATTRIBUTED|G1_DECLARED|G2_AUDITED|G3_CLOSED
    "reachability":           str,   # LIVE_DECISION|BACKTEST_ONLY|TOOLING|
                                     # RESEARCH_ONLY|ORPHANED|UNKNOWN
    "economically_validated": bool,  # per-module; requires grade G2/G3 to be true
    "evidence":               list[dict],  # {path, symbol, type}
    "created":                str,   # ISO-8601 UTC
    "last_validated":         str,
    "notes":                  str,
    "authority":              "inventory",  # PINNED
}
```

Two enforcement axes, deliberately separated. **Enumeration** (every module present exactly
once) is HARD from Phase 1 — a drifting denominator makes any percentage meaningless.
**Attribution** is a monotonic ratchet (`_ATTRIBUTED_FLOOR` in the guard test) so progress
cannot regress; Phase 4 raises the floor to the full module count and the 100% claim becomes
permanent. Only the `DECISION` regime is expected to pursue G2/G3 — a floor asserts that set
stays a small minority of `src/`.

### 9.10 `data/semantic_os/file_identities.jsonl` (Semantic File Identity Layer)

Rename-stable identity for one Python module: `semantic_id (this line's "id") -> semantic_name ->
physical_path`, plus a `filename_semantic_status` classification of whether the physical filename
still matches what the module does. Sixth first-class Semantic OS record kind (`kind:
"file_identity"`) — see `docs/governance/SEMANTIC_OS_V1_DESIGN.md` §3.1 and
`docs/governance/SEMANTIC_FILE_IDENTITY_REPORT.md`.

Tier 1/2 (`provenance: "CURATED"`) are hand-authored in `docs/governance/semantic_os/
file_identities.yaml`; Tier 3 (`provenance: "DERIVED"`) is generated at seed time by
`governance.semantic_identity.derive_tier3_identities` for every remaining code-universe path and
is **never** written to the YAML. Both land in this one GENERATED projection, produced by
`scripts/governance/seed_semantic_os.py`; validator: `src/governance/semantic_os.py
::_validate_file_identity`; guard: `tests/test_semantic_identity.py`.

**Authority pinned:** `"authority": "advisory"` on every line (§6.5) — grants no rename or
production authority. `physical_path` is never renamed by this layer.

```python
FileIdentityRecord = {
    "id":                        str,   # dotted lowercase slug, e.g. "engines.candle_polarity_scorer"
    "kind":                      "file_identity",  # PINNED
    "semantic_name":             str,   # human display name, e.g. "Candle Polarity Scorer"
    "physical_path":             str,   # POSIX repo-relative .py path; not under tests/
    "status":                    str,   # ACTIVE|PROPOSED|SUPERSEDED|RETIRED
    "authority":                 "advisory",  # PINNED
    "tier":                      int,   # 1=hand-verified HIGH | 2=boundary-backed MEDIUM | 3=derived LOW
    "confidence":                str,   # HIGH|MEDIUM|LOW (moves with tier)
    "provenance":                str,   # CURATED|DERIVED (moves with tier)
    "derivation":                str | None,  # null if CURATED; "path_slug/v1[#dedupN]" if DERIVED
    "canonical":                 bool,  # exactly one true per physical_path
    "role":                      str,   # CANONICAL|ADAPTER|SHIM|SPLIT_PART|DEAD|UNKNOWN
    "semantic_layer":            str,   # MARKET_STRUCTURE|FEATURE_SURFACE|SCORING|DECISION|RISK|
                                        # EXECUTION|RUNTIME|DATA|CONFIG|GOVERNANCE|RESEARCH|AGENT|
                                        # INTEGRATION|UTILITY|UNCLASSIFIED
    "filename_semantic_status":  str,   # ALIGNED|HISTORICAL|MISLEADING|COMPATIBILITY|SPLIT|UNKNOWN
    "filename_status_reason":    str,   # non-empty for CURATED rows
    "aliases":                   list[str],  # empty for Tier 3 (no reviewed alias claim)
    "concept_ids":               list[str],  # CN-NNN FK, optional
    "miar_entry":                str | None,  # the only hand-authored cross-link
    "summary_50":                str,   # <= SUMMARY_50_MAX chars; empty allowed only if DERIVED
    "why_this_identity":         str,   # empty REQUIRED if DERIVED (unreviewed)
    "evidence":                  list[dict],  # {path, symbol, line, type}; ±30-line drift checked
    "supersedes":                str | None,
    "superseded_by":             str | None,
    "created":                   str,   # ISO-8601 UTC, pinned at seed time
    "last_validated":            str,
    "schema_version":            "semantic_os/1.1",
}
```

Deliberately **excluded** (DERIVED exact-path joins computed in `src/governance/
semantic_objects.py`, never hand-authored on this kind): `owner_boundary`, `encyclopedia_id`,
`script_registry_id`, `imports`, `imported_by`, `tests_importing`. The same five joins are
attached to `OBJ:<path>` records as `semantic_id` / `semantic_name` /
`filename_semantic_status` / `identity_tier` / `identity_provenance` (evidence class `HEURISTIC`
for the first three, `PROVEN` for the last two — see `FIELD_EVIDENCE_CLASS` in
`semantic_objects.py`).

---

## 10. Relationships

No foreign keys (no DB) — relationships are **directional references by ID / path**:

```
ValidationReport ─(report_id)─▶ PromotionLogLine
                                      │
                                      ▼
                          configs/production/{version}.json
                                      │
                                      ▼
               loaded by every consumer via get_prod_section(name)
                                      │
            ┌─────────────┬───────────┼───────────────┬──────────────┐
            ▼             ▼           ▼               ▼              ▼
      EngineRunner  FusionEngine  ExecPlanner   UltronRiskGate  llm_inference_client

checkpoint_multi.json ──(params)──▶ ConfigValidator.validate()
                                        │
                                        ▼
                                ValidationReport

AgentState ─(session_id)─▶ agent_audit.jsonl, intent_log.jsonl

CRTState transitions  RANGE → SWEEP → DISPLACEMENT → EXPANSION → RETEST → EXECUTION → RESOLUTION
(enforced in crt_engine_v2.py; no other state transitions are legal)

EngineRunner produces engine_results {crt, gaussian, zone_gate, rr}
  └─▶ FusionEngine.evaluate(engine_scores) → final_score ∈ [0, 1]
        └─▶ DecisionEngine → ACCEPT / REJECT
              └─▶ (on ACCEPT) ExecutionPlannerV1_2.plan() → ExecutionPlan
                    └─▶ UltronRiskGate.evaluate() → GateResult
```

---

## 11. Validation Rules

No Pydantic, no Zod, no class-validator. Validation is enforced by:

| Rule                                                           | Enforced at                                            | Mechanism                            |
| -------------------------------------------------------------- | ------------------------------------------------------ | ------------------------------------ |
| Required config keys present                                   | Module import                                          | `_require_key(cfg, name)` → `KeyError` |
| Config hash integrity                                          | Config load                                            | SHA-256 compare against `config_hash` field |
| Dataset min samples / entropy / class balance                  | `src/features/dataset_validator.py`                    | Hard thresholds with raised `ValueError` |
| Expansion parameter bounds                                     | `src/expansion/policy_schema.py` → `PARAM_BOUNDS`      | Reject mutation if out of bounds     |
| Engine completeness                                            | `core/engine_runner.py`                                | `EXPECTED_ENGINES` set equality      |
| Feature schema consistency                                     | `src/features/schema_validator.py`                     | Hash check against baseline          |
| Promotion preconditions                                        | `governance/promotion_manager.py`                      | `report["decision"] == "APPROVE"` + hash verify |
| Backtest warmup / data sufficiency                             | `runtime/backtest_v2.py`                               | `warmup_candles` parameter, raises if insufficient |
| TTL / RR / kill-switch thresholds                              | `core/ultron_risk_gate.py`                             | Hard checks in `evaluate()`          |

## 9.17 `CRTConstructionTrace` JSONL — observation sidecar (Parquet note)

The existing timeframe field follows BacktestConfig.timeframe, including explicitly selected
H4 research runs (2026-10-19); it is no longer stamped M15 regardless of input.
The run manifest and admitted corpus view must agree. H4 shared-track reads pass
timeframe="H4" explicitly; unsupported or mismatched typed source timeframes are refused.
No observation fields or packet schemas were added by this extension.


Current construction trace format: `3.0.0` (B5b, 2026-10-17). Schema `2.0.0` remains
emittable with its original fields and independent comparison; schema `1.0.0` is
preserved in archive history, not accepted as an output format by this writer.
Existing production sections stay at schema 2 and are not rewritten or activated.

Schema 3 requires an explicit `comparison_mode` in a loaded config section:
`independent` keeps the historical resolver/metadata comparison with injection
hard-pinned to `none`; `shared_only` never instantiates or advances that resolver.
In shared-only rows `ontology_state` and `agree` remain null, and the comparison
count stays zero. `agree_scope` is `comparison_disabled_shared_observation`,
identifying that no independent comparison was performed.

Both warmup and live schema-3 rows add these columns:

| Column | Meaning |
|---|---|
| `comparison_mode` | Explicit independent comparison or shared-only observation |
| `construction.source` | `shared_constructor`, the requested producer |
| `construction.status` | `WARMUP`, `NO_ENGINE`, `NOT_SELECTED`, `CURRENT_STEP`, `NO_CURRENT_STEP`, `BAR_MISMATCH` or `READ_ERROR` |
| `construction.engine_bar_index` | Engine index, distinct from the row's corpus `bar_index` |
| `construction.step` | Detached actual `ConstructionStep` for this engine bar and timestamp, otherwise null; includes every intermediate transition |
| `construction.handover_id` | Existing strict handover ID when present, including service bars without a new structural step |

Schema-3 `producer_id` is `shared_construction_trace_v3`. The observer reads the
selected shared adapter after processing; it never selects an adapter, evaluates
rules or calls `resolve` again. Missing/stale/error reads are explicit, not carried
forward as current steps. A shared-only row does not close standalone resolver
capability gaps or certify full run identity. No automatic constructor selection
or production activation is introduced. Caller wiring: `BacktestRunner` passes
its actual engine into the existing post-decision trace call.

B5c chart consumer: schema-3 runs add `construction_trace` to the existing
`run_manifest_v2.artifacts` path mapping. `charts.shared_construction_overlay`
reads that explicit pointer, verifies every row's run/instrument/M15/full corpus
hash, consistent config and construction policy, and ordered unique bars.
Missing or invalid evidence produces an `UNAVAILABLE:` source. No cache search
or construction computation occurs in the request. The additive chart payload
`crt_state.shared_construction` contains aligned `states`, `statuses`,
`handover_ids` and `source`; higher timeframes use the same last-child projection
as existing tracks. Only `CURRENT_STEP` supplies a state; service bars do not
carry the previous structural step forward. This field is separate from the
historical resolver and composed lifecycle, and has no frontend ribbon yet.
It does not supply founding geometry or replace the mode-C founding cache.
The JSONL shape/version is unchanged by this consumer.

B5d recorded founding evidence reuses `CRT_SETUP_HANDOVER` packet `1.0` and the
run's existing events artifact. `SetupHandover.from_dict` checks the envelope,
snapshot shape and canonical identity; it does not admit a packet for execution.
`charts.recorded_foundings.load_recorded_foundings` binds the explicit events
pointer to the requested run/instrument/M15 and full corpus SSOT hash. A
`BEGIN_SOFT_CONF` event must match the packet's retest timestamp/index and precede
any repeated packet on `TRADE_OPENED`/`TRADE_CONFIRMED`. Duplicate founding edges,
mixed source identities/policies/configurations and changed packet copies are
rejected. Legacy founding events without packets are counted explicitly; no
timestamp-based geometry is invented. Packet 1.0 has no instrument field; the
source manifest supplies that binding, not an assertion of packet authenticity.

The shared chart payload adds `founding_handover_ids` (one list per displayed
bar) and `founding_source`. Higher-timeframe buckets retain all contained
founding IDs, whereas structural states keep their last-child projection. This
distinguishes an actual founding event from a handover held through service bars.
`RECORDED_PARTIAL` reports legacy events without packets; `NO_TYPED_FOUNDINGS`
reports a readable source without typed edges; `UNAVAILABLE` reports missing or
invalid evidence. The historical CSV cache and mode-C execution are unchanged.
Typed mode-C replay still needs explicit source-policy and live setup/config/input
admission; reading an engine-bound packet does not grant resolver execution authority.
No packet/event/trace schema version or on-disk format changes in B5d.

B5e adds `CRTEngine.inspect_recorded_founding(packet, candle, source_policy_id=...)`
as a read-only admission check for an idle mode-C recipient with engine-compatible
construction and approval-bar entry semantics. The source retains the declared
strict engine policy ID; it is not relabelled as resolver construction. Admission
checks packet integrity, execution config/selectors, the exact founding bar/index,
stored candles against the receiving feed, and canonical setup/live ATR inputs.
At this same founding bar, historical ATR evidence must match the receiving
producer; it is never installed as the current indicator. No index rebasing occurs.
`ReplayAdmission` is immutable diagnostic evidence of this inspection, not a
commit token. No state/event/reset/constructor/risk/trade service is invoked or
setup installed. Future replay installation must repeat admission against the
current host and supply its own explicit lifecycle commit. Historical mode-C
CSV dispatch and production selection remain unchanged; no schema bump occurs.

B5f adds explicit `CRTEngine.commit_recorded_founding` at the already assigned
feed bar. It repeats admission rather than trusting `ReplayAdmission`, stages the
existing `StateMachine._commit_retest` with current canonical features and checks
the resulting locked cache against the packet before live mutation. Stage
events, telemetry and guard hooks do not enter the live recipient. Commit keeps
the same live `SetupContext` object, reuses admitted feed candle objects, follows
the declared RANGE-to-RETEST edge and enters `_begin_confirmation`. A non-RANGE
recipient first uses the existing reset service. No approval or trade opens on
this founding call; following bars use the existing approval/trade services.

`EngineState.replay_source_policy_id` binds pending replay to its strict engine
source, independently of the recipient's engine-compatible constructor profile.
Pending-bar preflight and lock validation reject binding/policy/config/cache drift;
reset clears the binding and packet together. CSV founding lookup is bypassed
only while this typed binding is present, and a nonempty competing legacy map
prevents commit. Successful founding bars are consumed once per engine even if
the setup is reset on the same bar. Runtime state/context, recipient event lists
and telemetry roll back on commit-service failure; external logging/observers
are not transactional. This synchronous API provides no cross-thread guarantee.
Without a selected typed schedule, reset restores the historical missing-map
contract. B5g adds runner selection/scheduling as described below. No packet/event
schema or production config changes.

B5g supplies explicit runner selection through
`runner.use_recorded_foundings(run_dir=..., run_id=..., source_policy_id=...)`.
It binds the source manifest/events to the requested instrument/M15/full admitted
corpus hash, rejects empty or legacy-partial evidence and checks source file
hashes before/after loading. The engine receives a detached immutable schedule;
packet execution config/selectors must match before walking. Typed and legacy
map selection are mutually exclusive. Without this method, runner behavior and
legacy CSV selection remain unchanged; no production config or CLI is activated.

Typed runner candles gain explicit UTC representation only from admitted corpus
UTC provenance, before driver warmup/range seeding. Prices, volume, chronology and
indices are not rebased. Due packets commit inside `process_candle` after feed,
reset and trade handling. Busy candidates are recorded before trade-management
early returns; invalid due candidates reject without construction/CSV fallback.
An explicitly selected schedule survives setup reset and can supply later
episodes. This supersedes B5f's runner-selection limitation above.

Existing run-manifest metadata maps gain the upstream manifest artifact pointer,
source run ID, policy ID and source manifest/events SHA-256 fingerprints. The
canonical EFAP identity/status record is unchanged; these input bindings do not
certify complete composed run identity or source authenticity. Chart joins and
window comparisons use the existing UTC calendar authority to align explicit UTC
artifacts with naive-UTC corpus bars, retaining original output timestamp strings.
No packet/trace schema version, feature/FM ID or corpus-admission authority changes.

Full row schema for the observation-only `CRTConstructionTrace` stream is maintained with
change class `TRACE_OBSERVATION_JOIN` (emitter: `src/runtime/crt_construction_trace.py`;
default `enabled: false`). This section records the **Parquet projection** contract for
that family so research readers can find it without waiting on an `enabled:true` production run.

**Parquet projection (regenerable sidecar).** Family suffix `_crt_construction.jsonl` →
partition key `engine_state_after` (same CRT-state stratum pattern as `_bar_structure.jsonl`).
Build with `scripts/maintenance/jsonl_to_parquet.py`; query with
`scripts/analysis/query_trace.py` (`--family crt_construction`) via
`src/utils/duckdb_query.open_views`. JSONL remains system of record; measured columns TBD —
no production `enabled:true` run yet.

## 9.18 `results/bar_clock/{instrument}_bar_identity.jsonl` — bar-clock bridge (`CH-identity-chain-closure-v1`)

BAR_CLOCK_BRIDGE schema: 1.0.0. `BRIDGE_SCHEMA_VERSION` owns the token;
`BarClockConfig.from_prod_config` rejects mismatched configured versions and emission
carries that validated configuration value. Existing bridge payloads are unchanged.

Observation-only sidecar, change class `TRACE_OBSERVATION_JOIN`. Emitter:
`src/runtime/bar_clock_bridge.py` (`BarClockBridgeEmitter`), wired post-run from
`backtest_v2`. One row per bar in the run, resolving every alias in
`src/governance/identity_spine.py`'s `INDEX_ALIASES` / `BAR_TS_ALIASES` to a single
canonical clock. This is the ONLY stream whose rows may be joined position-to-position
against another stream by `bar_index` — every other cross-stream join goes through
`bar_open_ts` (see `identity_spine.JOIN_TABLE`; `docs/memory/identity-chain-memory.md`).

```python
BarIdentityLine = {
    "bar_index":            int,        # canonical position in this run's stream
    "engine_candle_index":  int,        # the CRT engine's own index for the same bar (alias)
    "bar_ts":                str,        # legacy alias, equals bar_open_ts
    "bar_open_ts":           str,        # canonical clock: "%Y-%m-%d %H:%M:%S" UTC
    "run_id":                str,        # frozen-PK companion, not part of the PK itself
    "instrument":            str,        # frozen PK field
    "timeframe":             str,        # frozen PK field
    "corpus_sha256":         str,        # frozen PK field
}
```

Frozen PK (join/identity key across the whole chain, not just this sidecar):
`(instrument, timeframe, bar_open_ts, corpus_sha256)` — a tuple of strings, no arithmetic.

**Additive columns on existing streams (same change, no column shifts existing position):**

| Stream | New column(s) | Meaning |
|---|---|---|
| `crt_telemetry.jsonl` `CANDIDATE_LIFECYCLE` rows, `death_reason=="ACCEPTED"` | `trade_id`, `bar_ts` | named trade identity + canonical clock at acceptance |
| `{instrument}_layer_trace.jsonl`, `layer=="L8"` rows | `trade_id` | the same engine trade_id, joinable to the ACCEPTED lifecycle row on `bar_ts` |
| `{instrument}_trades.csv` (`TradeRecord`) | `candidate_id`, `execution_intent_id` | `candidate_id` back-joins to the lifecycle row (§9.4 event fabric); `execution_intent_id` is the journal's derived uuid (Option A — see below), never the row `trade_id` |
| Oracle labeler `labels.csv` (`src/research/oracle/labeler.py`) | `dataset_hash`, `label_run_id` (renamed from `run_id`, §9.19), `label_generated_utc` | provenance lineage, checked by invariant I7 |

**Trade-ID identity (Option A, user-decided):** the engine's `CRT-{seq:04d}` stays the
row `trade_id` everywhere (telemetry, L8, `trades.csv`). The journal's uuid is a
*derived*, 1:1 `execution_intent_id = TradeIdentityV1.new(alert_id=trade_id).trade_id` —
a second name for the same trade, never a second identity, never re-minted.

**Verification:** `scripts/governance/identity_chain_check.py` (7 invariants, §see
`docs/memory/identity-chain-memory.md`). Report-only — grants nothing, changes nothing.

## 9.19 Oracle join spine — `bar_matrix.csv` / `labels.csv` identity columns (`CH-oracle-join-spine`)

Observation-only, change class `TRACE_OBSERVATION_JOIN` + `RUN_IDENTITY_CHANGE`. Makes
every labelled unit carry the identity of the bar it was derived from, closing the
precondition for any spine↔labeler comparison (parity itself — cost model / tie-break /
stop geometry — remains separate, unstarted work). Verified invariant: **I8**
`label_trace_resolution` (`src/governance/identity_chain.py`).

**`results/research/bar_matrix/{instrument}_{timeframe}/bar_matrix.csv`** — 8 new columns,
inherited from the layer-trace L3 rows of ONE `lt_id` (`scripts/research/build_bar_matrix.py`,
`--lt-id`, MANDATORY unless `--no-trace-join`):

```python
JoinSpineColumns = {
    "lt_id":                str,   # the requested layer-trace run_id, inherited verbatim
    "trace_id":              str,   # L3's own trace_id ("{lt_id}:{instrument}:{bar_ts.isoformat()}")
    "bar_open_ts":           str,   # canonical clock ("%Y-%m-%d %H:%M:%S"), via identity_spine.resolve_bar
    "engine_state_after":    str,   # CRT engine's curr_state, read from L3 output_hash
                                    # ("CRTState.<NAME>" stripped to "<NAME>") -- NOT ontology_state
    "trace_join_status":     str,   # "JOINED" | "NO_L3_ROW" | "DECLINED" -- never blank
    "instrument":            str,   # frozen PK field, stamped per row
    "timeframe":             str,   # frozen PK field, stamped per row
    "corpus_sha256":         str,   # frozen PK field, stamped per row
}
```

**Renamed (not duplicated):** `crt_state_resolved` → **`ontology_state`** (values
byte-identical by position — F-107 pattern). `ontology_state` (the `CRTStateResolver`'s
declarative label) and `engine_state_after` (the engine's own state machine) are DIFFERENT
quantities (F-069: divergent construction, not a lag) — both names are reused verbatim from
`src/runtime/crt_construction_trace.py`, which already emits exactly these two
producer-qualified fields for these two producers. Never read as one field; the forbidden
join is catalogued as `CC-L3-FORBIDDEN-JOIN` (`docs/governance/jsonl_claim_catalog.yaml`).
`bar_idx` is deliberately **not** written (would invite `identity_spine.DENY_RAW_INDEX`).

Every miss case is a declared status or a refusal, never a silent skip (F-056/F-079/F-083/
F-085 class): an absent `--lt-id` refuses and lists the ids present in the shared trace; a
matrix bar with no L3 row refuses unless `--allow-unjoined-bars` (writes `NO_L3_ROW`,
`"NOT_JOINED"` — never blank); an L3 bar with no matrix row refuses unless
`--allow-trace-only-bars`; a duplicate `bar_open_ts` under one `lt_id` always raises
(`mint_run_id` has 1-second resolution, so same-second same-instrument runs can collide in
the shared append-only file).

**`results/research/oracle_labels/{instrument}_{timeframe}/labels.csv`** — 3 new columns,
**inherited from the matrix by row index — never re-derived, never minted**:

| Column | Meaning |
|---|---|
| `lt_id` | copied from the matrix's `lt_id` — all 8 units of a bar share the same value |
| `trace_id` | copied from the matrix's `trace_id` |
| `bar_open_ts` | copied from the matrix's `bar_open_ts` |

**Renamed:** the labeler's own `run_id` column → **`label_run_id`** — it scopes the
*labeling invocation* (`LABEL_{tag}_{UTC}`), a different-scoped id than `lt_id` (the *spine
walk*); keeping both under one generic name would recreate the two-quantities-one-name
problem this same change fixes for `ontology_state`/`engine_state_after`, one artifact
over. `identity_chain.py`'s I7 (`label_provenance`) checks `label_run_id` by name.

**A bar matrix built before this change is STALE, not smaller.** The labeler's matrix read
fails closed on the 3 identity columns' absence (never `if col in df.columns`) and prints
the exact regenerate command; there is no migration or back-fill of pre-existing
`labels.csv`/`bar_matrix.csv` artifacts (`results/` is gitignored — nothing tracked cites
those bytes).

**Fail-closed reader fix (same commit, not optional):** `src/research/oracle/scan.py`
`state_columns()`, `scripts/research/oracle_pattern_scan.py`, and
`scripts/research/validate_oracle_harness.py` all read `crt_state_resolved` with a tolerant
`if extra in df.columns` — under the rename that would *silently drop the resolver stratum*
from every downstream scan, reproducing the F-056/F-079/F-083/F-085 class inside the change
meant to close it. All three now require `ontology_state` (raise on absence) and raise by
name if the retired column is ever seen again.

**Verification:** `src/governance/identity_chain.py` invariant I8; new
`tests/research/test_bar_matrix_trace_stamp.py`; extended
`tests/research/test_oracle_labeler.py` (incl. a byte-identity proof that the identity
columns do not perturb a single label value). See
[`docs/memory/identity-chain-memory.md`](../memory/identity-chain-memory.md).

## 9.20 Measurement basis declaration — `labels.csv` / `trades.csv` (`CH-measurement-basis-declaration`)

Declaration-only, change classes `TRACE_OBSERVATION_JOIN` + `SEMANTIC_REGISTRY_CHANGE`. The
join spine (§9.19) made a labelled unit and a spine bar JOINABLE (same `lt_id`/`trace_id`/
`bar_open_ts`); joinable is not comparable — two rows can name the same bar and still be two
different measurements, produced under a different cost model, tie-break, or stop-reference
level. This section declares the ruler; it does **not** unify it (see the follow-up backlog).
Verified invariant: **I9** `basis_declaration` (`src/governance/identity_chain.py`).

**The vocabulary** — `src/governance/measurement_basis.py`. Five axes, three re-exported
verbatim from the pre-existing `identity.tokens.L5_BASIS` (never re-declared — a second copy
would recreate the two-quantities-one-name failure §9.19 already closed once):

```python
BASIS_AXES = ("walk_kernel", "reference_level", "fill_model_id", "cost_model_id", "tie_break")

# re-exported, not re-declared:
walk_kernel    in identity.tokens.WALK_KERNELS      # {"forward_walk_intrabar_fixed", "multi_tp_walk", "backtest_ledger", "detection_stream"}
cost_model_id  in identity.tokens.COST_MODEL_IDS    # {"flat_12bps", "sem015_component_xauusd", "none_gross", "backtest_g1g2_v2", "backtest_zero_cost"}
fill_model_id  in identity.tokens.FILL_MODEL_IDS    # {"touch_exact", "sem016_adverse", "engine_intrabar"}

# new this change:
tie_break        in {"production", "optimistic", "close_only_no_tiebreak"}
reference_level  in {"displacement_extreme", "signal_bar_extreme", "entry_close_atr"}
```

`UNSTAMPED` is a first-class sentinel (never a blank, never inferred) — a value that is
blank, absent, or an unrecognised spelling canonicalises to `UNSTAMPED`, which is always a
comparator DENY. `canonicalise(axis, value)` never guesses: alias tables
(`COST_MODEL_ALIASES`, `TIE_BREAK_ALIASES`) reconcile every known spelling of the SAME model
onto ONE canonical member — 5 unreconciled spellings of the component cost model were found
at source (`sem015_component_xauusd` / `CM-XAUUSD-COMPONENT-MEASURED-V1` /
`component_measured.v1` / `CM-XAUUSD-COMPONENT-MEASURED` / `component_measured`).

**`can_compare(a, b) -> (verdict, rationale)`** is STRICTER than raw `L5_BASIS` equality —
it also refuses on `tie_break`/`reference_level` mismatch, which the pre-existing 3-axis
tuple could not see even though both measurably move the outcome number (SEM-017: +0.0866R
on 6.81% of units from tie_break; `reference_level` moves `risk_distance`, hence every R).
Checked in a fixed priority order — `walk_kernel` first, because a different trade OBJECT
(single-target vs. dual-target-plus-trail) makes every finer-grained axis moot:

```python
ALLOW_SAME_BASIS                  # all five axes canonicalise equal
DENY_UNSTAMPED_OPERAND             # any axis UNSTAMPED on either operand -- checked FIRST
DENY_WALK_KERNEL_MISMATCH          # F-088: different trade objects
DENY_REFERENCE_LEVEL_MISMATCH      # SEM-017: moves risk_distance
DENY_FILL_MODEL_MISMATCH           # SEM-016
DENY_COST_MODEL_MISMATCH           # SEM-015: ~11x measured gap on XAUUSD
DENY_TIE_BREAK_MISMATCH            # SEM-017: +0.0866R / 6.81% of units
```

`can_compare` never raises (a read-side analytic reading many rows must not abort on one bad
operand); `require_comparable(a, b)` is the gated counterpart that raises.

**`results/research/oracle_labels/{instrument}_{timeframe}/labels.csv`** — 4 new columns
(it already carries `sl_geom`/`tie_break`, §9.18 predates this section):

| Column | Meaning |
|---|---|
| `cost_model_id` | canonicalised from `ComponentCostModel.provenance()['cost_model_id']` — never the raw provenance spelling |
| `walk_kernel` | `"multi_tp_walk"` — a definitional constant of this file |
| `fill_model_id` | `"sem016_adverse"`, or `"touch_exact"` under `--no-adverse-fill` |
| `reference_level` | derived from `sl_geom`: `disp_bar` → `signal_bar_extreme`, `fixed_atr` → `entry_close_atr` |

**`disp_bar`'s name is misleading — declared, not fixed.** It anchors to the CURRENT bar's
own low/high (`labeler.py:185-186`), not the engine's `displacement_candle`, so it
canonicalises to `signal_bar_extreme`, **not** `displacement_extreme`. The oracle has never
measured the engine's actual displacement-anchored stop geometry despite the name implying
it (follow-up backlog item 3).

**`results/{run}/{instrument}_trades.csv`** — 4 new columns plus a disclosure flag (it
already carries `cost_model_id`/`cost_model_params_hash`/`risk_denominator_id` from
`CH-cost-model-identity-stamp`):

| Column | Meaning |
|---|---|
| `walk_kernel` | `"backtest_ledger"` — a definitional constant |
| `reference_level` | `"displacement_extreme"` — a definitional constant |
| `fill_model_id` | `"engine_intrabar"` — a definitional constant |
| `tie_break` | resolved from `CRTEngine.intrabar_exits` (new public property) — `production` when intrabar, `close_only_no_tiebreak` otherwise; NEVER re-derived from config alone, because the `TRUST_INTRABAR_TOUCH` env override can disagree |
| `sl_refloored` | bool DISCLOSURE, not part of the compare key — whether `backtest_v2.py`'s `[FIX-SL]` floor fired on this row (a log line before this change, not an artifact) |

**`src/research/provenance.py`'s `truth_standard_block`/`provenance_block`** gain a REQUIRED
`tie_break` parameter (previously hardcoded `"SL_before_TP"` with no parameter — a
structurally unguarded declaration that could not track the `optimistic` arm). ~21 call
sites across `src/research/` and `scripts/research/` updated in the same commit to pass
`TIE_BREAK_PRODUCTION` — verified correct for every current caller, since all measure via
`forward_walk`, which hardcodes the SL-first convention in both exit models.

**Additive-only.** No label value, PnL, cost arithmetic, `risk_distance`,
`CANONICAL_FEATURES`/`SCHEMA_HASH`, config key, or `ACTIVE_VERSION` changes — proved by
byte-identity tests on both ledgers (`test_oracle_labeler.py`, `test_cost_model_stamped.py`).

**Verification:** `src/governance/identity_chain.py` invariant I9; new
`tests/test_measurement_basis.py` (42 tests); extended `tests/research/test_oracle_labeler.py`,
`tests/test_cost_model_stamped.py`, `tests/test_exit_model.py`,
`tests/research/test_exit_model_reconcile.py`, `tests/research/test_provenance_helpers.py`.
See [`docs/memory/identity-chain-memory.md`](../memory/identity-chain-memory.md).

## 9.21 FM review-name ledger — `configs/formulas/fm_review_ledger.yaml`

Model-review names for every FM identity, collected in `HtmlArtifacts/canonical_feature_atlas.html`
(rounds 1–4), with their adjudication. Generated once from the atlas; validated by
`features.registry.validate_review_ledger`; floor `tests/governance/test_fm_review_ledger.py`.

Top level: `rounds[]` (date, status, attribution, source, and a reviewer roster whose
`collection` is `SUBMITTED` / `PARTIAL_SUMMARY` / `REVIEWER_NOT_SUBMITTED`), `known_name_overlaps[]`
(pre-existing name shared by two identities, e.g. `upper_wick_ratio` FM-011 / FM-103),
`records[]`, `unkeyed[]`.

One `records[]` row per (round, reviewer that submitted the round, FM id):

| Field | Meaning |
|---|---|
| `id` | `R<round>-<GEM\|GPT\|GRK\|DSK>-<FM id>` |
| `collection` | `SUBMITTED` or `ENTRY_NOT_SUPPLIED` (kept apart from acceptance) |
| `exact_name` | verbatim wording (spaces, case, punctuation kept); `null` when not supplied |
| `normalized` | lowercase alphanumeric runs joined by `_` — the alias form |
| `submitted_formula` | verbatim formula text; `NOT_RECORDED` (round 1); `null` when none was given |
| `semantic` | `CANONICAL_NAME` · `ALIAS_OF_EXISTING` · `DISTINCT_IDENTITY` · `CONTEXT_BOUND` · `UNRESOLVED` · `NOT_APPLICABLE` |
| `bound_id` | the identity the name was accepted for (an FM, or an UNK concept node); `null` when UNRESOLVED |
| `rationale` / `blocker` | why a name means another identity / the exact missing information |
| `alias_withheld` | CONTEXT_BOUND only: the reviewer's own formula settles which identity the row names, but the wording is unsafe as a global alias (wrong basis word, a name owned by another pattern, ...) |
| `related_ids` | non-binding pointers for UNRESOLVED rows |

`ALIAS_OF_EXISTING` and `DISTINCT_IDENTITY` names are written to the bound identity's ontology
`aliases:` (read-side only). `unkeyed[]` holds round-4 material without an FM id (grouped ranges,
"Other names", the unattached CSV): always UNRESOLVED and unbound. The atlas embeds a compact view
(`<script id="fm-review-adjudication">`) that the floor checks against this file.


## 9.22 CRT composed constructor declaration (B6a)

`configs/formulas/crt_state_identity.yaml` retains root schema `crt_state_identity/v1`;
its current declaration revision is `identity.version: 2`. Revision 2 requires
`identity.constructors.composed`. Legacy revision-1 engine/resolver documents remain
readable. `IDENTITY_DECLARATION_VERSION` and `IDENTITY_DECLARATION_HISTORY` are
tracked by `CRT_IDENTITY_DECLARATION` in the schema-evolution registry; unsupported
revisions fail closed. Constructor names are closed to `engine`, `resolver`, and `composed`;
unrecognized entries cannot bypass validation. Tier-1 states/topology are unchanged.

The composed entry has `capability_scope: engine_composition`. Its complete state
bindings delegate structural states to the shared construction policy and other states
to existing engine bindings. A closed service graph names canonical input admission,
setup memory, native construction, recorded founding, confirmation, risk, geometry,
position lifecycle and reset. References must resolve within the registered graph,
required dependencies cannot be removed, and cycles are rejected. These are available
service dependencies, not an instruction to execute both founding routes on one bar.

The `shared_native` route names the engine decider, `strict_founding_v1` and shared
adapter; `recorded_replay` names the resolver decider, engine-compatible recipient and
strict source profile. Both declaration routes are scoped to `approval_bar_legacy`.
This registration neither changes actual adapter defaults nor adds production selection.

`derive_composed_constructor_id` reuses the existing canonical constructor hash over
construction pointers, invocation routes, state bindings, dependency edges, scope and
positive capability claims. Mapping order and dependency-edge authoring order do not
change the ID. Eligibility and gap evidence are governance status, excluded from this
construction ID. The existing engine/resolver IDs are unchanged. This declaration ID
is not a strict handover policy ID, packet ID, or complete runtime/feed/config identity;
no persisted handover, trace, run-identity format or FM ID changes.

The composition remains `runtime_eligible: false` with four machine-required gaps:
complete run/feed identity, confirmed-position input validation, runtime
selection/consumer migration, and governance closure (their current evidence is in the
YAML ledger). B6d closes GAP-COMPOSED-003 through conditional DEX-05 mappings of
EXECUTION and RESOLUTION. Labels alone do not establish a filled position or CLOSED;
RESOLUTION can follow TP1 while a runner remains live. Both representation queries
now ground to DEX-05; the meaning-plane spec section 20 records boundaries and divergences.
Older revision-2 declarations retaining the historical gap stay readable. No new
concept or FM ID is defined, and market/position topology separation remains deferred.
Positive capability flags describe the composition's delegation to engine services,
never standalone feature-resolver or adapter trade/execution capability.


### CRT selected artifact envelope (B6h)

CRT_ARTIFACT_BINDING_VERSION: 1.0. Additive run_manifest_v2.crt_artifact_binding:
schema_version, run_id, package_sha256, identity_sha256, artifacts and envelope_sha256.
Artifacts has exactly events/trades_csv/construction_trace roles; each is null for
an explicitly absent output or an absolute path plus sha256 for finalized bytes.
Manifest/identity/envelope are excluded from artifact digest inputs. Canonical
validator and hashing authority: governance.run_identity. Identity sidecar matches
the manifest exactly. No existing run-package, trace or legacy identity schema bump.
Shared-chart identity_evidence is LEGACY_UNBOUND, INVALID_BOUND, BOUND_UNVERIFIED,
BOUND_VERIFIED or UNAVAILABLE. Only verified bound identities pass the canonical
join gate; historical evidence remains explicitly unbound. Content provenance
is not authenticity, position closure or production approval.

## FM structural alignment — 2026-11-02

Current feature schema: 13.0, 79 vector slots (13.0 on 2026-11-17 renamed `atr` to `atr_relative`, F-135; 12.0 on 2026-11-17 renamed two slots and re-ruled sideways, F-134; 10.0 -> 11.0 on 2026-11-17 changed the rule of seven slots to the common meaning of their names, F-133; names and order unchanged). Meaning/definition hashes are required in addition to width/name order. MT5_BAR_TICK_COUNT is FM-089 v2; Last-deal volume, real bar volume, point spread and price spread remain distinct. Historical models are not automatically compatible.
### CRT setup handover extension

Current feature schema is `13.0` with 79 slots. Same width does not preserve old
measurement meaning or model compatibility. Current CRT setup handover schema is
`1.1`: its sweep record includes the frozen founding reference and range size;
old packets without those measurements require explicit historical handling.

## 9.23 External research shadow join — `research_shadow/v1` (`CH-external-research-shadow-20261220`)

Producer: `src/research/external_research_shadow.py` (`python -m research.external_research_shadow`).
Authority: **none** — shadow observation only (owner decision 2026-12-20). No runtime, engine,
fusion, planner or risk module imports it (`tests/test_external_research_shadow.py`).

Input `xauusd_research_asof/v1` (written by the separate TradingEngine repo, `xauusd-pipeline sweep`):
one line per bar close — `schema`, `symbol`, `timeframe`, `as_of` (bar close, UTC, tz-aware),
`last_bar_open`, `mode`, `research_accepted`, `bias` (bullish/bearish/neutral), `risk`,
`confidence` (0–1), `llm_provider`, `llm_model`, `llm_error_kind`, `dates_masked`, `run_id`,
`generated_at`. Duplicate `as_of` or a foreign schema fails the load.

Output, one line per decision row (`*_trades.csv` row or `signal_audit.jsonl` row):

| Field | Meaning |
|---|---|
| `schema` | `research_shadow/v1` |
| `row` | 0-based index in the decisions file |
| `decision_time_utc` | row `opened_at` (else `timestamp`), server clock converted with `--server-utc-offset` |
| `trade_id` / `bar_id` / `direction` / `decision` / `reason` / `pnl_rr_net` / `exit_reason` | copied when present |
| `research_status` | `matched` · `none_before` · `stale` (older than `--max-age-minutes`) · `not_accepted` |
| `research` | the attached line's `as_of`, `timeframe`, `bias`, `risk`, `confidence`, `research_accepted`, `llm_model`, `dates_masked`, `run_id`; `null` when none |
| `research_age_minutes` | decision time minus `as_of` |
| `agrees` | `true`/`false` when matched with a trade side and a bullish/bearish bias, else `null` |

No-lookahead rule: the attached line is the latest with `as_of <= decision_time_utc`. Sidecar
`<out>.summary.json` (`research_shadow/v1/summary`) counts statuses and gives `n`,
`mean_pnl_rr_net`, `share_positive` per agreement bucket — exploratory, never a promotion input.

