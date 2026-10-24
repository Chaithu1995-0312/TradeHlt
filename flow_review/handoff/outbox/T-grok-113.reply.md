I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file has six reviews (A-0148 through A-0153). I'll read the cited functions and the callees those reviews depend on.No shell, Python, or pytest was run. Findings are from the packet text and file reads. Anything that needs execution is marked unverified.

## PACKET A-0148

no findings

The scalar rule matches FM-128 in `configs/formulas/market_ontology.yaml`: a setup armed on bar t-1 confirms on contiguous bar t, a gap returns 0, `close == open` confirms neither side, and if both arms are set the side of the close wins. `wait_for_next_series` reads flags at `i - 1` and OHLC at `i`, and bar 0 stays 0. `armed_setups` arms the same long and short names the ontology lists, and it does not arm `doji_material`.

Need to see:
- none

## PACKET A-0149

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/crt_feature_builder.py:171` | `candle.get("macd_hist_z", _require(candle, "macd_hist", "candle"))` always calls `_require` before `get`. A candle that has canonical `macd_hist_z` and no retired v3 `macd_hist` raises `KeyError`. | Use `macd_hist_z` when that key is present. Read `macd_hist` only when `macd_hist_z` is absent (the v3 spelling the comment describes). | `macd_hist_z=0.25`, no `macd_hist` key, every other required candle and state key present. | High | 95 | Bind the fallback only inside an `in` / missing-key branch. |
| 2 | `src/features/crt_feature_builder.py:124-126` | If `atr <= 0` (also if `atr` is NaN, because `nan > 0` is false), `ema_spread` is set to `0.0` and `derived_math.ema_spread` is not called. That function returns `NaN` when ATR is unavailable (`src/features/derived_math.py:76-80`). | One producer. Unavailable ATR stays `NaN`, the same value `derived_math.ema_spread` returns. | `ema_fast=1.0`, `ema_slow=2.0`, `atr=0.0` emits `ema_spread=0.0` (EMAs equal). The producer returns `NaN`. | Med | 90 | Call `derived_math.ema_spread` unconditionally and keep its `NaN`. |
| 3 | `src/features/crt_feature_builder.py:291-296` | After the strict reads, any NaN or Inf value is replaced with `0.0`. `_require` in the same function says a zero-filled feature is a fabricated observation. | Keep non-finite values fail-closed, or leave them non-finite so a downstream drop can see them. A logged warning still stores a measured zero. | `rsi_14=NaN` becomes `0.0` and passes the schema equality check. | Med | 90 | Raise, or preserve NaN and do not count it as a real zero. |

Need to see:
- none for these three lines. Not executed.

High test (fails on current code: `KeyError` for `macd_hist` before the assertion):

```python
def test_builder_accepts_macd_hist_z_without_retired_macd_hist():
    from features.candle_patterns import PATTERN_COLUMNS
    from features.crt_feature_builder import build_bitnet_features

    candle = {
        "open": 1.0, "high": 1.2, "low": 0.8, "close": 1.1, "volume": 10.0,
        "volume_ratio": 1.0, "ema_fast": 1.0, "ema_slow": 1.0, "atr": 0.01,
        "rsi_14": 50.0, "macd_line": 0.1, "macd_signal": 0.1,
        "macd_hist_raw": 0.0, "macd_hist_z": 0.25,
        "session": "london", "hour_of_day": 10.0, "volume_spike": 0.0,
    }
    state_names = [
        "double_sweep", "trend_strength_z", "momentum_score", "volatility_ratio",
        "sweep_detected", "liquidity_sweep", "break_of_structure",
        "swing_high", "swing_low", "higher_high", "lower_low", "volatility_regime",
        "disp_strength", "retest_depth", "candles_since_sweep",
        "liquidity_distance", "liquidity_pressure_score",
        "order_block_distance", "fvg_distance", "breaker_distance",
        "mitigation_block_distance", "pdh_distance", "pdl_distance",
        "eqh_distance", "eql_distance", "change_of_character",
        "order_block_present", "fvg_present", "breaker_present",
        "mitigation_block_present", "eqh_present", "eql_present",
        "morning_star", "higher_low", "lower_high", "sideways",
        "rejection_bull_present", "rejection_bear_present",
        "rejection_bull_distance", "rejection_bear_distance",
    ]
    state = {name: 0.0 for name in list(state_names) + list(PATTERN_COLUMNS)}
    state["trend_bias"] = "neutral"
    out = build_bitnet_features({}, candle, state)
    assert out["macd_hist_z"] == 0.25
```

## PACKET A-0150

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/crt_state_resolver.py:1099-1101` | `life.get("htf_protect_states") or ["EXPANSION", "RETEST"]` treats an explicit empty list as missing, so protection is forced back on. | An empty list means no HTF-protected states. The default applies only when the key is absent. | `lifecycle.htf_protect_states: []` while the state is `EXPANSION` and the HTF id changes. The reset is suppressed. | Med | 90 | Use a missing-key check. Do not use `or` on the list. |
| 2 | `src/features/crt_state_resolver.py:137-141` | `ImportError` while importing provenance returns `None`, the same result as a config that has no version. | A missing module stays an import failure. `None` means the object has no version. | A broken `config_layer.crt_config_provenance` import makes `config_version` `None`. | Low | 80 | Let `ImportError` propagate, or raise a `ConfigLoadError`. |

Need to see:
- The packet's `_load_lifecycle` still shows `.get(key, default)` for `htf_reset_enabled`, `htf_protect_execution`, `gap_reset_enabled`, `gap_reset_minutes`, and `shadow_on_htf_displacement_reset`. The file on disk at the same function now indexes those keys directly. The empty-list `or` above is still on disk. Those two copies were not executed.

## PACKET A-0151

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/crt_state_resolver.py:580-584` | `memory` builds a new `CRTStateMemory` by copying field values. `ohlc_buffer`, `seed_window_buf`, and `last_completed_seed` are the live lists (`crt_state_resolver.py:259-262`). The docstring calls this a read-only snapshot. | A snapshot holds its own lists. Later `seed_ohlc` / `resolve` appends must not change an earlier snapshot. | `snap = resolver.memory` then `resolver.seed_ohlc(...)`. `len(snap.ohlc_buffer)` grows. | Med | 92 | Copy those three lists (`list(buf)`). |
| 2 | `src/features/crt_state_resolver.py:592-600` | The return type is `dict[str, int]`. `last_reset_reason` is a `str` (`CRTStateMemory.last_reset_reason`, default `""`). | Counter values are ints. The reason is a separate field, or the declared type allows `str`. | `sum(resolver.lifecycle_stats().values())` raises `TypeError` on the default `""`. | Low | 95 | Drop the reason from this dict, or widen the value type. |

Need to see:
- none. The `memory` body is the omitted trivial property; it was read from source. Not executed.

## PACKET A-0152

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/crt_state_resolver.py:2472-2516` and `611-650` | `build_htf_id_timeline` emits `{instrument}-HTF-{n:06d}` every `candles_per_htf` bars, starting at `HTF-INIT`. `seed_ohlc` closes a window every `htf_candles_per_range` bars. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`, and that config sets `backtest.htf_clock_basis` to `calendar` with `parent_crt.timeframe` `H4`. `HTFBuilder.push` on that basis writes `{instrument}-HTFCAL-{period}` and closes on the calendar boundary (`src/runtime/crt_bar_driver.py:89-108`). | The phase-lock helper and the seed window follow the same clock the engine is configured to use. | 20 M15 bars from `2024-01-02 10:00`, step 15 minutes, `candles_per_htf=16`, `clock_basis="calendar"`, `calendar_rule="H4"`. The engine id changes at the 12:00 H4 boundary to an `HTFCAL` id. The helper is still `HTF-INIT` until bar 16, then becomes `XAUUSD-HTF-000001`. | High | 88 | Take `clock_basis` and `calendar_rule`, and share `HTFBuilder.push` for both the id series and the seed windows. |
| 2 | `src/features/crt_state_resolver.py:2475` | The default `candles_per_htf=4` is still the value `_load_lifecycle` says was removed because the active window is 16 (`configs/formulas/market_crt_states.yaml:332-335`, active `htf_candles_per_range` 16). | A caller who omits the argument gets the active window, or the call fails closed. There is no silent 4. | `build_htf_id_timeline(16)` flips to `UNKNOWN-HTF-000001` on the last bar. The active 16-bar window is still `HTF-INIT` for a count clock. | Med | 90 | Remove the default and require `candles_per_htf`. |
| 3 | `src/features/crt_state_resolver.py:2334` | A missing or `None` close is stored as `0.0` (`get("close", 0.0) or 0.0`). Open stays `None` when absent. `_setup_reset_hit` (`crt_state_resolver.py:1311-1313`) passes that `0.0` into retrace/extension whenever open is present. The expansion reader at line 2123 treats `0.0` as unknown. | Absent close stays unknown (`None`), and the reset rule skips it. | DISPLACEMENT entry with `open=2650` and no `close` key. Memory close is `0.0` and the retrace rule sees a move from 2650 to 0. | Med | 86 | Store `None` when close is absent, and pass `disp_close` only when it is a real price. |

Need to see:
- `HTFBuilder` calendar ids were read, not run against a corpus. The 12:00 boundary example was not executed.

High test (fails on current code: the two id lists differ):

```python
def test_htf_id_timeline_matches_calendar_clock():
    from datetime import datetime, timedelta
    from config_layer.crt_engine_v2 import Candle
    from features.crt_state_resolver import build_htf_id_timeline
    from runtime.crt_bar_driver import HTFBuilder

    start = datetime(2024, 1, 2, 10, 0, 0)
    bars = [
        Candle(timestamp=start + timedelta(minutes=15 * i), open=1.0, high=1.0, low=1.0, close=1.0)
        for i in range(20)
    ]
    htf = HTFBuilder(16, "XAUUSD", clock_basis="calendar", calendar_rule="H4")
    engine_ids = []
    for bar in bars:
        htf.push(bar)
        engine_ids.append(htf.current_htf_id)
    helper_ids = build_htf_id_timeline(len(bars), candles_per_htf=16, instrument="XAUUSD")
    assert helper_ids == engine_ids
```

## PACKET A-0153

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/crt_state_resolver.py:967-971` | `resolve_batch` indexes `timestamps`, `htf_ids`, and `force_resets` with no length check. A short list raises `IndexError` after earlier bars have already called `resolve` and updated memory. | Reject a length mismatch before the first `resolve`. | Three feature rows and `timestamps` of length 1. Bar 0 is committed. Bar 1 raises. A retry resolves bar 0 again. | Med | 93 | If a side list is not `None` and its length differs, raise `ValueError` before the loop. |
| 2 | `src/features/crt_state_resolver.py:1905-1911` | In `htf_range` mode, a missing `open`, `high`, `low`, or `close` returns without pushing. `resolve` still increments `candle_index` and emits a state. The range buffer is then one bar behind the state clock. | A bar that emits a state is in the OHLC buffer, or the resolve fails closed when OHLC is absent. | `resolve({"close": 1900.0})` with `sweep_geometry="htf_range"`. The state advances and `ohlc_buffer` does not. | Med | 88 | Raise `PredicateValidationError` when any OHLC key is missing in `htf_range` mode. |
| 3 | `src/features/crt_state_resolver.py:1926-1931` | `max(highs)` / `min(lows)` keep a leading NaN, because NaN comparisons are false. `range_ready` then becomes false. A NaN later in the same window does not replace a numeric max. Range readiness depends on where the NaN sits. | A non-finite bar fails closed the same way wherever it sits in the window. | Highs `[nan, 100.0, 101.0]` leave `range_h_ref` NaN and `range_ready` false. Highs `[100.0, 101.0, nan]` leave `range_h_ref` 101 and `range_ready` true. Not executed. | Med | 72 | Reject a window that contains a non-finite high or low before `max` / `min`. |
| 4 | `src/features/crt_state_resolver.py:661-668` | With no completed seed and `htf_candles_per_range <= 0`, `finalize_seed_range` freezes `range_atr_period` bars. That period is the ATR lookback (`apply_crt_config` / `atr_period`), a different length from the HTF window. | `htf_candles_per_range < 1` is a config error. The ATR period is not a substitute window. | `htf_candles_per_range=0`, `range_atr_period=14`, empty `last_completed_seed`. The freeze uses 14 bars. | Med | 86 | Raise if `cph < 1`. Do not call `_rebuild_active_range` with `range_atr_period`. |
| 5 | `src/features/crt_state_resolver.py:692-693` and `1602` | The docstring says a sequence is a canonical 39-dim vector. The guard uses `len(CANONICAL_FEATURES)`. `CANONICAL_FEATURE_DIM` is 79 (`src/features/feature_schema.py:169`). | The docstring names the live schema length. | A caller that passes a 39-float sequence is rejected. The running check is the live length. | Low | 95 | Say the sequence length must equal `len(CANONICAL_FEATURES)`. |

Need to see:
- `?.classify` and `?.classify_value` resolve to `FeatureStateEncoder` in `src/features/feature_states.py`. `classify` already calls `classify_value` for vector-bound names, and the overlay calls it again. Same value, same label. No extra finding.
- The early `pipeline_swing` return in `resolve` (`837-850`) does not itself assign `current_state`. `_apply_lifecycle_resets` calls `_force_range_reset`, which sets `current_state` to `RANGE` before that return (`1222-1267`). That path is consistent.
- NaN `max` / `min` behaviour was not executed.

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Flow review A_batch27 packets A-0148 through A-0153 (read-only)
Decision/Output: Printed the six packet reviews. No repo file was written. A-0148 matches FM-128. High: BitNet builder always requires retired `macd_hist`; HTF id timeline and seed windows stay on the count clock while active `v2_htfcrt_2026_08` uses `htf_clock_basis=calendar`. Not executed.
Belief Update / ROI / Goal: Goal: keep feature and CRT-clock claims tied to source. Belief: the active HTF reset clock is calendar, and the resolver phase-lock helper still builds count ids. Knowledge ROI: high for any later parity run that trusts `build_htf_id_timeline`. Action: do not treat those ids as engine ids until a calendar-aware helper is measured.
Open Questions: Packet `_load_lifecycle` defaults differ from the strict reads now on disk. The empty-list protect default is still present.
Next Step: None in this turn. File edits and pytest were forbidden.
---
STATUS: DONE
checked: 2026-10-24
