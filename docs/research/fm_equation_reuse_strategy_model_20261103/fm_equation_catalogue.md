# Current FM equations and measurement declarations

Refreshed after targeted readiness/fallback fixes, 2026-11-03. All 279 declarations remain distinct from implementation/model certification. Earlier discussion snapshots and prior contracts are preserved separately.

## FM-001 · body_size

Version 1 · consumable · Units: symbol price

```text
abs(close - open)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-002 · candle_range

Version 1 · consumable · Units: symbol price

```text
high - low
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-003 · upper_wick

Version 1 · parity_verified · Units: symbol price

```text
high - max(open, close)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-004 · lower_wick

Version 1 · parity_verified · Units: symbol price

```text
min(open, close) - low
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-005 · total_wick

Version 1 · parity_verified · Units: symbol price

```text
upper_wick + lower_wick
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-010 · body_ratio

Version 2 · consumable · Units: dimensionless under the stated formula and price-unit ATR

```text
body_size / candle_range
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: NaN/unavailable for zero or invalid denominator; ZERO_RANGE or ZERO_WICK validity; no fake composition

## FM-011 · upper_wick_ratio

Version 2 · research · Units: dimensionless under the stated formula and price-unit ATR

```text
upper_wick / candle_range
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: NaN/unavailable for zero or invalid denominator; ZERO_RANGE or ZERO_WICK validity; no fake composition

## FM-012 · lower_wick_ratio

Version 2 · research · Units: dimensionless under the stated formula and price-unit ATR

```text
lower_wick / candle_range
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: NaN/unavailable for zero or invalid denominator; ZERO_RANGE or ZERO_WICK validity; no fake composition

## FM-013 · body_to_total_wick_ratio

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
body_size / total_wick
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: NaN/unavailable for zero or invalid denominator; ZERO_RANGE or ZERO_WICK validity; no fake composition

## FM-020 · disp_strength

Version 1 · parity_verified · Units: dimensionless under the stated formula and price-unit ATR

```text
clip(body_size / (atr * close), <feature_pipeline.disp_strength_clip_low>, <feature_pipeline.disp_strength_clip_high>) if atr>0 and close>0 else nan  # defaults 0.0, 3.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-021 · retest_depth

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
If the admitted legacy retest flag (FM-061) is 0, emit the declared no-retest encoding 0; if flag is 1 and price-unit ATR, close and EMA are finite/admitted, clip(abs(close-ema_fast)/(atr*close), configured bounds); otherwise unavailable, not zero
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-022 · ema_spread

Version 1 · parity_verified · Units: price_scaled (historical only)

```text
(ema_fast - ema_slow) / atr if atr>0 else nan   # emitted only when <feature_pipeline.normalization_basis> == 'atr_relative' (the default); 'atr_absolute' selects FM-030 instead
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-023 · momentum_score

Version 1 · parity_verified · Units: price_scaled (historical only)

```text
close_delta / atr if atr>0 else nan   # close_delta = close.diff(); emitted only when <feature_pipeline.normalization_basis> == 'atr_relative' (the default); 'atr_absolute' selects FM-031 instead
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-024 · volatility_ratio

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
(high-low)/(atr*close) with finite inputs and positive price-unit ATR; otherwise unavailable, never neutral 1.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-025 · liquidity_distance

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
min over levels of abs(close - level) / (atr * close), clipped >= 0; nan if atr*close<=0 or no finite level
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-026 · liquidity_pressure_score

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
clip(exp(<feature_pipeline.liquidity_decay_coeff> * liquidity_distance), 0, 1); missing/nonfinite distance is unavailable; no invented distance sentinel
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-027 · displacement_retrace

Version 4 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
clip(abs(retest_close-disp_open)/abs(disp_close-disp_open),0,1) for finite inputs and nonzero displacement body; zero/invalid body is unavailable and must be skipped
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-028 · displacement_atr_ratio

Version 3 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
candle_range/atr with finite inputs and atr>0; otherwise unavailable, never fabricated zero
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-029 · disp_strength_atr_rescale

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
disp_strength/atr with finite inputs and atr>0; otherwise unavailable, never fabricated zero
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-030 · ema_spread_atr

Version 2 · parity_verified · Units: dimensionless

```text
(ema_fast - ema_slow) / (atr * close) if atr>0 and close>0 else nan   # emitted only when <feature_pipeline.normalization_basis> == 'atr_absolute'; the default 'atr_relative' selects FM-022 instead
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-031 · momentum_score_atr

Version 2 · parity_verified · Units: dimensionless

```text
close_delta / (atr * close) if atr>0 and close>0 else nan   # close_delta = close.diff(); emitted only when <feature_pipeline.normalization_basis> == 'atr_absolute'; the default 'atr_relative' selects FM-023 instead
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-040 · true_range

Version 1 · registered · Units: symbol price

```text
max(high - low, abs(high - prev_close), abs(low - prev_close))
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-041 · atr

Version 1 · registered · Units: dimensionless

```text
SMA(<feature_pipeline.atr_period>) of true_range, close-relative: atr_14_raw / close (atr_14_raw = true_range.rolling(<feature_pipeline.atr_period>).mean())  # default 14
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-042 · rsi_14

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
SMA gains/losses over configured rsi_period: 100-100/(1+gain/loss); full-window gain=loss=0 -> 50, loss=0<gain ->100, gain=0<loss ->0; unavailable before full window
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-043 · ema_fast

Version 1 · registered · Units: symbol price

```text
close.ewm(span=<feature_pipeline.ema_fast_span>, adjust=False).mean()  # default 9
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-044 · ema_slow

Version 1 · registered · Units: symbol price

```text
close.ewm(span=<feature_pipeline.ema_slow_span>, adjust=False).mean()  # default 21
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-045 · swing_high

Version 1 · registered · Units: declared categorical encoding

```text
causal DELAYED publication of a centered rolling-max swing high over width 2k+1 (FC1-A: math at t, published with k-bar delay, available_at = t+k); k = <feature_pipeline.swing_window>  # default 2
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-046 · swing_low

Version 1 · registered · Units: declared categorical encoding

```text
causal DELAYED publication of a centered rolling-min swing low over width 2k+1 (FC1-A); k = <feature_pipeline.swing_window>  # default 2
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-047 · macd_line

Version 1 · registered · Units: symbol price

```text
close.ewm(span=<feature_pipeline.macd_fast>, adjust=False).mean() - close.ewm(span=<feature_pipeline.macd_slow>, adjust=False).mean()  # defaults 12, 26
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-048 · macd_signal

Version 1 · registered · Units: symbol price

```text
macd_line.ewm(span=<feature_pipeline.macd_signal>, adjust=False).mean()  # default 9
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-049 · macd_hist_raw

Version 2 · registered · Units: symbol price

```text
macd_line - macd_signal
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-050 · volatility_regime

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tercile(atr_14.rolling(<feature_pipeline.volatility_percentile_window>, min_periods=1).rank(pct=True)); atr_14 = SMA(14) of true_range (ABSOLUTE); cuts at <feature_pipeline.volatility_tercile_low>/<feature_pipeline.volatility_tercile_high> -> int8 {0,1,2}  # defaults 200, 0.33/0.66
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-051 · hour_of_day

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
timestamp.dt.hour -> int8
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-052 · session

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
window model over <feature_pipeline.session_windows_utc>, half-open [start, end): OVERLAP if in LONDON and NEWYORK; else NEWYORK; else LONDON; else ASIA; else CLOSED -> int8  # defaults ASIA [0,9) LONDON [7,16) NEWYORK [12,21)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-053 · macd_hist_z

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
rolling(<feature_pipeline.zscore_window>) z-score of macd_hist_raw  # default 50
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-054 · trend_bias

Version 1 · registered · Units: declared categorical encoding

```text
sign(ema_fast - ema_slow) -> float32 {-1, 0, +1}
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-055 · higher_high

Version 2 · registered · Units: declared categorical encoding

```text
high > prev(last_swing_high_price) -> int8 {0, 1}; NaN reference compares False
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-056 · lower_low

Version 2 · registered · Units: declared categorical encoding

```text
low < prev(last_swing_low_price) -> int8 {0, 1}; NaN reference compares False
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-057 · break_of_structure

Version 2 · registered · Units: declared categorical encoding

```text
+1 if close > prev(last_swing_high_price); -1 if close < prev(last_swing_low_price); else 0 -> int8
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-058 · liquidity_sweep

Version 1 · registered · Units: declared categorical encoding

```text
+1 if high > ref_high and close <= ref_high; -1 if low < ref_low and close >= ref_low; else 0 -> int8   # ref_* = prev(last_swing_*_price)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-059 · sweep_detected

Version 1 · registered · Units: declared categorical encoding

```text
liquidity_sweep != 0 -> int8 {0, 1}
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-060 · double_sweep

Version 1 · registered · Units: declared categorical encoding

```text
any(liquidity_sweep > 0) and any(liquidity_sweep < 0) over rolling(<feature_pipeline.double_sweep_window>, min_periods=1) -> int8 {0, 1}  # default 5
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-061 · retest_flag

Version 1 · registered · Units: declared categorical encoding

```text
rolling_any(liquidity_sweep != 0, <feature_pipeline.retest_lookback>) and abs(close - ema_fast) <= <feature_pipeline.retest_atr_band_mult> * atr * close -> int8 {0, 1}  # defaults 10, 1.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-062 · volume_ratio

Version 3 · registered · Units: dimensionless

```text
volume / SMA(volume, <feature_pipeline.volume_ma_window>) only with a full window and positive finite mean; otherwise unavailable, never a neutral 1.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-063 · volume_spike

Version 3 · registered · Units: declared categorical encoding

```text
volume_ratio > trailing quantile at the configured percentile only when the current ratio and the configured minimum count of valid ratios are available; otherwise unavailable; no fixed threshold or early seed
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-064 · trend_strength_z

Version 3 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
rolling(<feature_pipeline.zscore_window>) z-score of SMA(<feature_pipeline.trend_strength_window>) of diff(SMA(<feature_pipeline.ma_periods[0]>) of close)  # defaults 50, 10, 20
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-065 · candles_since_sweep

Version 3 · registered · Units: completed bars; unavailable before the founding event

```text
Completed bars since the latest legacy signed sweep in admitted history; reset to zero on its event bar; unavailable(NO_FOUNDING_EVENT) before the first event; no pre-event zero sentinel
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-066 · last_swing_high_price

Version 1 · registered · Units: symbol price

```text
forward-fill of high where the centered swing-high pivot fired, then shifted by k = <feature_pipeline.swing_window> (FC1-A causal publication)  # default 2
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-067 · last_swing_low_price

Version 1 · registered · Units: symbol price

```text
forward-fill of low where the centered swing-low pivot fired, then shifted by k = <feature_pipeline.swing_window> (FC1-A causal publication)  # default 2
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-068 · rsi_state

Version 1 · registered · Units: declared categorical encoding

```text
+1 if rsi_14 > <feature_pipeline.rsi_overbought>; -1 if rsi_14 < <feature_pipeline.rsi_oversold>; else 0 -> int8  # defaults 70, 30
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-069 · displacement_flag

Version 2 · registered · Units: declared categorical encoding

```text
body_size > candle_range * <feature_pipeline.displacement_strong_body_mult> and atr > 0 -> int8 {0, 1}  # default 0.6
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-070 · candles_since_retest_state

Version 1 · registered · Units: completed bars; unavailable before the founding event

```text
current_candle_index - retest_candle_index
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-071 · body_commitment

Version 2 · research · Units: declared categorical encoding

```text
bin(body_ratio; band_edges) -> int8 {0,1,2}  # identity transform; edges ontology-owned
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-072 · atr_magnitude

Version 2 · research · Units: declared categorical encoding

```text
bin(midrank(current value in a full trailing window ending at the completed decision bar), band_edges)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-073 · momentum_magnitude

Version 2 · research · Units: declared categorical encoding

```text
bin(midrank(current value in a full trailing window ending at the completed decision bar), band_edges)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-074 · atr_absolute

Version 1 · registered · Units: symbol price

```text
SMA(<feature_pipeline.atr_period>) of true_range, ABSOLUTE price units (no division by close): true_range.rolling(<feature_pipeline.atr_period>).mean()  # default 14
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-075 · order_block_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh(sign * (close - order_block_zone_edge) / atr); 0.0 if no active OB or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-076 · fvg_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh(sign * (close - fvg_zone_edge) / atr); 0.0 if no active FVG or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-077 · breaker_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh(sign * (close - breaker_zone_edge) / atr); 0.0 if no active breaker or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-078 · mitigation_block_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh(sign * (close - mitigation_zone_edge) / atr); 0.0 if no live mitigation block or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-079 · pdh_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh(-(close - prev_day_high) / atr); 0.0 if no closed D1 parent yet or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-080 · pdl_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh((close - prev_day_low) / atr); 0.0 if no closed D1 parent yet or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-081 · eqh_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh(-(close - eqh_level) / atr); 0.0 if no equal-highs cluster found or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-082 · eql_distance

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
tanh((close - eql_level) / atr); 0.0 if no equal-lows cluster found or atr<=0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-083 · change_of_character

Version 2 · registered · Units: declared categorical encoding

```text
break_of_structure if sign(break_of_structure) != sign(trend_bias) and both nonzero, else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-084 · trend_strength_raw

Version 1 · registered · Units: symbol price per bar

```text
SMA(<feature_pipeline.trend_strength_window>) of diff(SMA(<feature_pipeline.ma_periods[0]>) of close)  # defaults 10, 20
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-085 · open

Version 2 · registered · Units: symbol price

```text
identity — raw bar-open price as ingested from the broker/data feed; no transform
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-086 · high

Version 2 · registered · Units: symbol price

```text
identity — raw bar-high price as ingested from the broker/data feed; no transform
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-087 · low

Version 2 · registered · Units: symbol price

```text
identity — raw bar-low price as ingested from the broker/data feed; no transform
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-088 · close

Version 2 · registered · Units: symbol price

```text
identity — raw bar-close price as ingested from the broker/data feed; no transform
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-089 · volume

Version 2 · registered · Units: MT5 recorded bar tick count

```text
identity: MqlRates.tick_volume for the current MT5_BAR_TICK_COUNT profile; no real_volume or last-deal-volume fallback
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-090 · liquidity_sweep_e01

Version 2 · registered · Units: declared categorical encoding

```text
+1 if any ACTIVE UPPER swing_pivot(k) level is swept (high > L and close < L) on the bar; else -1 if any ACTIVE LOWER level is swept (low < L and close > L); else 0 -> int8. A level is ACTIVE from its available_at bar until it is swept (SWEPT) or closed beyond (BROKEN). Emitted only when <feature_pipeline.sweep_semantics> == 'e01_lifecycle'; the default selects FM-058.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-091 · sweep_detected_e01

Version 2 · registered · Units: declared categorical encoding

```text
liquidity_sweep_e01 != 0 -> int8 {0, 1}  (= at least one MKT-E01 event on the bar). Emitted only when <feature_pipeline.sweep_semantics> == 'e01_lifecycle'; the default selects FM-059.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-092 · double_sweep_e01

Version 2 · registered · Units: declared categorical encoding

```text
MKT-C04 v2: at least one UPPER and at least one LOWER MKT-E01 event (FM-090 lifecycle, per side, NOT the signed slot) within rolling(<feature_pipeline.double_sweep_window>) bars, bar i included -> int8 {0, 1}. Emitted only when <feature_pipeline.sweep_semantics> == 'e01_lifecycle'; the default selects FM-060.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-093 · candles_since_sweep_e01

Version 3 · registered · Units: completed bars; unavailable before the founding event

```text
Completed bars since the latest admitted MKT-E01 lifecycle sweep in admitted history; reset to zero on its event bar; unavailable(NO_FOUNDING_EVENT) before the first event; no pre-event zero sentinel
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-094 · retest_flag_e01

Version 1 · registered · Units: declared categorical encoding

```text
rolling_any(liquidity_sweep_e01 != 0, <feature_pipeline.retest_lookback>) and abs(close - ema_fast) <= <feature_pipeline.retest_atr_band_mult> * atr * close -> int8 {0, 1}. Emitted only when <feature_pipeline.sweep_semantics> == 'e01_lifecycle'; historical latest-level mode selects FM-061.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-095 · retest_depth_e01

Version 3 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
If the admitted E01-lifecycle retest flag (FM-094) is 0, emit the declared no-retest encoding 0; if flag is 1 and price-unit ATR, close and EMA are finite/admitted, clip(abs(close-ema_fast)/(atr*close), configured bounds); otherwise unavailable, not zero
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-096 · displacement_retrace_signed

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
(disp_close - retest_close) / (disp_close - disp_open); signed, unclipped; zero body or nonfinite input -> unavailable (NaN)
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-097 · order_block_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if an unmitigated order block exists as of the bar (find_active_order_block) else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-098 · fvg_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if an unfilled fair value gap exists as of the bar (find_active_fvg) else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-099 · breaker_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if an un-retested breaker exists as of the bar (find_active_breaker) else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-100 · mitigation_block_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if a live mitigation block exists as of the bar (find_active_mitigation_block) else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-101 · eqh_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if an equal-highs cluster exists as of the bar (levels.find_equal_clusters) else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-102 · eql_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if an equal-lows cluster exists as of the bar (levels.find_equal_clusters) else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-103 · upper_wick_ratio

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
upper_wick / candle_range when candle_range>0; otherwise NaN/unavailable
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: NaN/unavailable for zero or invalid denominator; ZERO_RANGE or ZERO_WICK validity; no fake composition

## FM-104 · lower_wick_ratio

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
lower_wick / candle_range when candle_range>0; otherwise NaN/unavailable
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: NaN/unavailable for zero or invalid denominator; ZERO_RANGE or ZERO_WICK validity; no fake composition

## FM-105 · pin_lower

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if lower_wick_ratio >= <feature_pipeline.candle_patterns.pin_wick_min> and body_ratio <= <feature_pipeline.candle_patterns.pin_body_max> and upper_wick_ratio <= <feature_pipeline.candle_patterns.pin_opposite_wick_max> and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-106 · pin_upper

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if upper_wick_ratio >= <feature_pipeline.candle_patterns.pin_wick_min> and body_ratio <= <feature_pipeline.candle_patterns.pin_body_max> and lower_wick_ratio <= <feature_pipeline.candle_patterns.pin_opposite_wick_max> and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-107 · hammer

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if lower_wick >= <feature_pipeline.candle_patterns.probe_wick_body_multiple> * body_size and upper_wick_ratio <= <feature_pipeline.candle_patterns.probe_opposite_wick_max> and low <= min(low[i-k..i-1]) (k = <feature_pipeline.candle_patterns.swing_lookback>, current bar excluded) and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-108 · shooting_star

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if upper_wick >= <feature_pipeline.candle_patterns.probe_wick_body_multiple> * body_size and lower_wick_ratio <= <feature_pipeline.candle_patterns.probe_opposite_wick_max> and high >= max(high[i-k..i-1]) (k = <feature_pipeline.candle_patterns.swing_lookback>, current bar excluded) and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-109 · doji_material

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if body_ratio <= <feature_pipeline.candle_patterns.doji_body_max> and |upper_wick_ratio - lower_wick_ratio| <= <feature_pipeline.candle_patterns.doji_wick_asymmetry_max> and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-110 · dragonfly_doji

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if body_ratio <= <feature_pipeline.candle_patterns.doji_extreme_body_max> and lower_wick_ratio >= <feature_pipeline.candle_patterns.doji_extreme_wick_min> and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-111 · gravestone_doji

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if body_ratio <= <feature_pipeline.candle_patterns.doji_extreme_body_max> and upper_wick_ratio >= <feature_pipeline.candle_patterns.doji_extreme_wick_min> and range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-112 · engulfing_bull

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if contiguous(i-1,i) and close[i-1] < open[i-1] and close > open and open <= close[i-1] and close >= open[i-1] and body_size > body_size[i-1] else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-113 · engulfing_bear

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if contiguous(i-1,i) and close[i-1] > open[i-1] and close < open and open >= close[i-1] and close <= open[i-1] and body_size > body_size[i-1] else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-114 · inside_bar

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1 if contiguous(i-1,i) and high <= high[i-1] and low >= low[i-1] else 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-115 · compression_ratio

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
candle_range / candle_range[i-1] clipped to [0, <feature_pipeline.candle_patterns.compression_ratio_cap>]; 1.0 when candle_range[i-1] == 0 or not contiguous
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-116 · rejection_intensity_signed

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
clip(lower_wick_ratio - upper_wick_ratio, -1, 1) if range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-117 · rejection_intensity_lower

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
clip(lower_wick_ratio - body_ratio, 0, 1) if range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-118 · engulfing_strength

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
min(body_size / body_size[i-1], <feature_pipeline.candle_patterns.engulfing_strength_cap>) if engulfing_bull or engulfing_bear else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-119 · rejection_intensity_upper

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
clip(upper_wick_ratio - body_ratio, 0, 1) if range >= <feature_pipeline.candle_patterns.size_gate_atr_k> * atr_absolute and range > 0 else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-120 · morning_star

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
close[i-2] < open[i-2] and body_ratio[i-2] >= <feature_pipeline.candle_patterns.morning_star_body_min> and body_ratio[i-1] <= <feature_pipeline.candle_patterns.morning_star_mid_max> and close[i] > open[i] and body_ratio[i] >= <feature_pipeline.candle_patterns.morning_star_body_min>, both joins contiguous; else 0. Middle color is free. No ATR gate. No trend argument. No evening star.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-121 · higher_low

Version 1 · registered · Units: declared categorical encoding

```text
On a causal swing_low confirmation, last_swing_low_price > the same series one bar earlier (strict). 1 persists until the next swing low that is not strictly higher. 0 before the second swing low. Equals are 0.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-122 · lower_high

Version 1 · registered · Units: declared categorical encoding

```text
On a causal swing_high confirmation, last_swing_high_price < the same series one bar earlier (strict). 1 persists until the next swing high that is not strictly lower. 0 before the second swing high. Equals are 0.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-123 · sideways

Version 2 · registered · Units: declared categorical encoding

```text
1 when both swing pairs are known and the pair is not (higher high and higher low) and not (lower high and lower low). 0 until two swing highs and two swing lows exist. Expanding range and equal swings are sideways.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-124 · rejection_bull_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if a live bullish rejection block (lower wick of a confirmed causal swing low) exists else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-125 · rejection_bear_present

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
1.0 if a live bearish rejection block (upper wick of a confirmed causal swing high) exists else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-126 · rejection_bull_distance

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
signed_atr_distance(close, bullish_rejection_body_bottom, atr, favorable_sign=1); 0.0 when no block
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-127 · rejection_bear_distance

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
signed_atr_distance(close, bearish_rejection_body_top, atr, favorable_sign=-1); 0.0 when no block
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-128 · wait_for_next_candle

Version 1 · registered · Units: declared categorical encoding

```text
A setup armed on bar t-1 confirms on contiguous bar t: +1 if close > open and the long arm fired, -1 if close < open and the short arm fired, else 0. A gap expires the setup. close == open confirms neither. If both arms fired, the close side wins.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-129 · reward_risk_bracket

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
Validate finite LONG stop<entry<target or SHORT target<entry<stop; then abs(target-entry)/abs(entry-stop) >= required positive multiple; invalid/zero risk -> false
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-130 · order_block_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(order_block_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when order_block_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-131 · fvg_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(fvg_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when fvg_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-132 · breaker_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(breaker_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when breaker_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-133 · mitigation_block_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(mitigation_block_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when mitigation_block_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-134 · pdh_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(pdh_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when pdh_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-135 · pdl_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(pdl_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when pdl_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-136 · eqh_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(eqh_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when eqh_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-137 · eql_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(eql_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when eql_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-138 · rejection_bull_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(rejection_bull_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when rejection_bull_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-139 · rejection_bear_distance_raw_atr

Version 2 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
atanh(clip(rejection_bear_distance, -(1 - 2**-24), 1 - 2**-24)); 0.0 when rejection_bear_distance is 0.0 (no zone, or on the edge). |value| capped at ~8.66.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-140 · nearest_active_swing_high_level

Version 1 · research · Units: symbol price

```text
Lowest price among the UPPER swing_pivot(k) levels still ACTIVE after bar i is stepped (MKT-L01: a level is ACTIVE from its available_at bar until it is SWEPT (GP-04 pierce-and-reject) or BROKEN (close strictly beyond)); NaN when none. Levels as FM-090: pivot at i-k published at i (FC1-A). k = <feature_pipeline.swing_window>
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-141 · nearest_active_swing_low_level

Version 1 · research · Units: symbol price

```text
Highest price among the LOWER swing_pivot(k) levels still ACTIVE after bar i is stepped (MKT-L01: a level is ACTIVE from its available_at bar until it is SWEPT (GP-04 pierce-and-reject) or BROKEN (close strictly beyond)); NaN when none. Levels as FM-090: pivot at i-k published at i (FC1-A). k = <feature_pipeline.swing_window>
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-142 · active_zone_bounds

Version 1 · registered · Units: price

```text
For kind in {order_block, fvg, breaker, mitigation_block, rejection_bull, rejection_bear}: {kind}_zone_side = +1 for a bullish (support) zone, -1 for a bearish (resistance) zone, 0 for none; {kind}_zone_high / {kind}_zone_low = the zone's edges in price (NaN when none). The zones are exactly the ones the SMC finders report for the *_distance / *_present slots on the same bar (same window of <feature_pipeline.smc_max_window> bars, same break events).
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-143 · rejection_support

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
BUY: pin_lower or hammer; SELL: pin_upper or shooting_star -> bool. Undirected wick flags never count for the other side.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-144 · pattern_evidence_score

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
max over the patterns pointing in direction d (LONG_ARM / SHORT_ARM of features.confirmation_state) of w_p * flag_p; weights w_p versioned in the strategy_context config section (pattern_weights_version), each in [0, 1]; 0 when no pattern points in d.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-145 · zone_proximity

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
max over the active zones whose side supports direction d of clip(1 - dist(reference, [low, high]) / (radius_atr * atr_absolute), 0, 1) with radius_atr = strategy_context.zone_proximity_radius_atr; dist = 0 inside the zone; 0 when no eligible zone; MISSING (None) when the zone context is not supplied.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-146 · quote_spread_fraction

Version 1 · registered · Units: dimensionless under the stated formula and price-unit ATR

```text
(ask - bid) / ((ask + bid) / 2), a FRACTION (0.0005 = 0.05 %); MISSING (None) without a valid synchronized quote (bid > 0, ask >= bid).
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-147 · bb_upper

Version 1 · registered · Units: symbol price

```text
SMA(close, feature_pipeline.bb_period) + feature_pipeline.bb_std * STD(close, feature_pipeline.bb_period, ddof=1); full-window warmup is NaN.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-148 · bb_lower

Version 1 · registered · Units: symbol price

```text
SMA(close, feature_pipeline.bb_period) - feature_pipeline.bb_std * STD(close, feature_pipeline.bb_period, ddof=1); full-window warmup is NaN.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-149 · pdh_level

Version 1 · registered · Units: symbol price

```text
Absolute high of the last candle in the caller's CLOSED D1 parent history; None when that history is empty.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-150 · pdl_level

Version 1 · registered · Units: symbol price

```text
Absolute low of the last candle in the caller's CLOSED D1 parent history; None when that history is empty.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-151 · eqh_level

Version 1 · registered · Units: symbol price

```text
Price of the EQH SwingPoint returned by find_equal_clusters(window, k, atr, tolerance_atr, max_swings); None when absent. Use that finder unchanged, including its most-recent-member selection and causal pivot confirmation.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-152 · eql_level

Version 1 · registered · Units: symbol price

```text
Price of the EQL SwingPoint returned by find_equal_clusters(window, k, atr, tolerance_atr, max_swings); None when absent. Use that finder unchanged, including its most-recent-member selection and causal pivot confirmation.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-153 · passive_account_reference

Version 1 · research · Units: account_inr_and_percent

```text
Account-budgeted LONG passive position; canonical INR PnL, component costs and positive-profit tax; percentage returns on initial account capital.
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-154 · journal_net_r

Version 2 · registered · Units: dimensionless R

```text
signed(quantity-weighted exit fills - entry_fill) / abs(entry_fill-initial_effective_sl); existing zero-risk numeric sentinel is not certified as an observed measurement
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-155 · confirmation_body_component

Version 1 · registered · Units: dimensionless score

```text
min(1, body_ratio / confirmation_body_min)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-156 · confirmation_displacement_component

Version 1 · registered · Units: dimensionless score

```text
min(1, abs(displacement.close-displacement.open) / (displacement_scale*atr_abs)) if atr_abs>0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-157 · confirmation_momentum_component

Version 1 · registered · Units: dimensionless score

```text
clip((ema_fast_val-ema_slow_val)*direction_sign / atr_abs, 0, 1) if atr_abs>0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-158 · confirmation_distance_component

Version 1 · registered · Units: dimensionless score

```text
exp(-square(abs(close-directional_range_edge)/max(static_ceiling, atr_ceiling))) if adaptive_ceiling>0 else 0
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-159 · volume_range_proxy_ratio

Version 1 · registered · Units: dimensionless

```text
(high-low) / rolling_mean(high-low, 20) when proxy mean>0, otherwise 1
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-160 · price_position

Version 1 · registered · Units: dimensionless

```text
(close-low)/candle_range when candle_range>0 else 0.5
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-161 · fraction_above_close

Version 1 · registered · Units: dimensionless

```text
(high-close)/(high-low)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-162 · fraction_below_close

Version 1 · registered · Units: dimensionless

```text
(close-low)/(high-low)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-163 · candle_polarity_score

Version 1 · registered · Units: dimensionless score

```text
round(max(fraction_above_close, fraction_below_close), 4), with source error/tiny-range returns
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-164 · engine_trade_risk_stamp

Version 2 · registered · Units: capital fraction

```text
risk-engine band when a score and engine exist (nonfinite or <= 0 -> build rejected); otherwise clamp(score*0.015, 0.005, 0.015); no score -> 0.005 construction hint
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-165 · trade_default_risk_stamp

Version 1 · registered · Units: capital fraction

```text
Default construction risk_pct = default_risk when caller omits risk_pct
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-166 · live_current_candle_levels

Version 1 · registered · Units: price levels and dimensionless reward/risk

```text
SL uses explicit override or current-bar low/high plus ATR buffer; targets use direction and risk multiples of abs(entry-SL)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-167 · legacy_engine_approval

Version 2 · registered · Units: boolean and reject reason

```text
Hard news/spread gates; when BitNet is enabled require its selected artifact semantic binding and a fresh finite current-input score; bounded structural score with declared session/sweep adjustments and approval threshold
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-168 · breakout_quality_score

Version 1 · registered · Units: dimensionless score

```text
w_body*clip(body_ratio,0,1) + w_atr*clip((candle_range/atr_absolute)/atr_saturation,0,1); weights nonnegative sum one
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-169 · sweep_quality_score

Version 1 · registered · Units: dimensionless score

```text
clip(base + double_bonus*double_event - min(abs(event_extreme-event_reference)/frozen_range_size, penalty_cap),0,1); requires valid selected event and positive range
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-170 · session_time_score

Version 1 · registered · Units: dimensionless score

```text
Calendar/session resolver with half-open intervals: zero/single/overlap match counts select the declared bounded time-score values; missing calendar unavailable
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-171 · gate_intent_quality

Version 1 · registered · Units: dimensionless score

```text
Versioned intent-specific bounded body/displacement, valid EMA-proximity/recency, aligned sweep, or low normalized-momentum evidence; CONTINUATION/UNKNOWN explicitly unsupported; never a probability
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-172 · gate_liquidity_quality

Version 1 · registered · Units: dimensionless score

```text
w_sweep*clip(max accepted direction-aligned active-level overshoot / atr_absolute,0,1) + w_volume*clip(valid volume_ratio / volume_saturation,0,1); missing required activity unavailable
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-173 · gate_structure_quality

Version 1 · registered · Units: dimensionless score

```text
w_alignment*1[direction*(ema_fast-ema_slow)>0] + w_disp*clip(body_atr_multiple/displacement_scale,0,1)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-174 · gate_volatility_quality

Version 1 · registered · Units: dimensionless score

```text
r=candle_range/atr_absolute; r<=peak ->clip(r/peak,0,1); else clip(1-(r-peak)/decay_width,0,1)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-175 · legacy_backtest_signal_classifier

Version 1 · registered · Units: trade-action records

```text
Finite named-model score > upper cutoff -> LONG; < lower cutoff -> SHORT; otherwise neutral. Signal rows are not trades or realized outcomes.
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-176 · planner_entry_price

Version 1 · registered · Units: price

```text
Declared intent-specific EMA or sweep-wick-offset order proposal, or next eligible executable quote for market order; side/grid/expiry/freshness validated separately; bar close is a signal reference not a guaranteed fill
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-177 · planner_intent_classifier

Version 1 · registered · Units: categorical intent and reason

```text
Priority: aligned unambiguous active sweep; active EMA-proximity pullback with known recent event and direction*normalized_momentum>0; body/displacement breakout; against-EMA reversal context; with-EMA continuation context; otherwise UNKNOWN
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-178 · diagnostic_age_drift

Version 1 · registered · Units: diagnostic flags and counts

```text
Preserve actual timestamp duration and bar_count*timeframe estimate separately; relative drift=abs(actual-estimate)/estimate when estimate>0; otherwise unavailable
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-179 · diagnostic_dwell_summary

Version 1 · registered · Units: diagnostic counts and ratios

```text
Dwell count and declared percentile statistics including zero observations; below minimum sample -> insufficient sample; right censoring tagged explicitly, not proof of unbounded dwell
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-180 · journal_feature_zero_warning

Version 1 · registered · Units: diagnostic flags

```text
Feature-join/schema/finite-value integrity warning; valid categorical zeros do not prove join failure
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-181 · diagnostic_counterfactual_expansion

Version 1 · registered · Units: dimensionless diagnostic score and classification

```text
Versioned weighted reset counterfactual policy score using declared age, alignment, direction and exact remaining HTF-window share; not realized expansion or probability; missing window unavailable
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-182 · economic_position_admission

Version 2 · registered · Units: admission verdict and sizing

```text
Finite nonnegative portfolio measurements and integral nonnegative counts; correctly sided finite entry/SL/TP bracket; conservative supplied RR capped by final-target geometry after costs; declared account loss/exposure/net-target limits and legal lot sizing
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-183 · bar_interval_admission

Version 1 · registered · Units: validation verdict

```text
Declared timeframe, ordered unique timestamps and admitted calendar/clock; modal interval share is diagnostic only; gap-reset strictness must not reset on every ordinary bar
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-184 · threshold__engine__approval__double_sweep_bonus

Version 1 · registered · Units: score

```text
parameter(engine.approval.double_sweep_bonus)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-185 · threshold__engine__approval__off_session_penalty

Version 1 · registered · Units: score

```text
parameter(engine.approval.off_session_penalty)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-186 · threshold__engine__breakout__atr_saturation

Version 1 · registered · Units: ATR multiples

```text
parameter(engine.breakout.atr_saturation)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-187 · threshold__engine__breakout__atr_weight

Version 1 · registered · Units: weight

```text
parameter(engine.breakout.atr_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-188 · threshold__engine__breakout__body_weight

Version 1 · registered · Units: weight

```text
parameter(engine.breakout.body_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-189 · threshold__engine__confirmation__displacement_scale

Version 1 · registered · Units: ATR multiples

```text
parameter(engine.confirmation.displacement_scale)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-190 · threshold__engine__intent__breakout__body_min

Version 1 · registered · Units: body/range fraction

```text
parameter(engine.intent.breakout.body_min)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-191 · threshold__engine__intent__pullback__lower

Version 1 · registered · Units: fraction

```text
parameter(engine.intent.pullback.lower)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-192 · threshold__engine__intent__pullback__recency

Version 1 · registered · Units: bars

```text
parameter(engine.intent.pullback.recency)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-193 · threshold__engine__intent__pullback__upper

Version 1 · registered · Units: fraction

```text
parameter(engine.intent.pullback.upper)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-194 · threshold__engine__sweep__base_score

Version 1 · registered · Units: score

```text
parameter(engine.sweep.base_score)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-195 · threshold__engine__sweep__proximity_penalty_cap

Version 1 · registered · Units: score

```text
parameter(engine.sweep.proximity_penalty_cap)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-196 · threshold__engine__time_score__overlap_count

Version 1 · registered · Units: sessions

```text
parameter(engine.time_score.overlap_count)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-197 · threshold__engine__trade__default_risk

Version 1 · registered · Units: capital fraction

```text
parameter(engine.trade.default_risk)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-198 · threshold__engine__trade__risk_cap

Version 1 · registered · Units: capital fraction

```text
parameter(engine.trade.risk_cap)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-199 · threshold__engine__trade__risk_floor

Version 1 · registered · Units: capital fraction

```text
parameter(engine.trade.risk_floor)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-200 · threshold__engine__trade__risk_gain

Version 1 · registered · Units: capital fraction per score

```text
parameter(engine.trade.risk_gain)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-201 · threshold__gate__intent__breakout__body_weight

Version 1 · registered · Units: weight

```text
parameter(gate.intent.breakout.body_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-202 · threshold__gate__intent__breakout__displacement_scale

Version 1 · registered · Units: displacement/ATR ratio

```text
parameter(gate.intent.breakout.displacement_scale)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-203 · threshold__gate__intent__breakout__displacement_weight

Version 1 · registered · Units: weight

```text
parameter(gate.intent.breakout.displacement_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-204 · threshold__gate__intent__pullback__depth_weight

Version 1 · registered · Units: weight

```text
parameter(gate.intent.pullback.depth_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-205 · threshold__gate__intent__pullback__recency_scale

Version 1 · registered · Units: bars

```text
parameter(gate.intent.pullback.recency_scale)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-206 · threshold__gate__intent__pullback__recency_weight

Version 1 · registered · Units: weight

```text
parameter(gate.intent.pullback.recency_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-207 · threshold__gate__intent__sweep__double_weight

Version 1 · registered · Units: weight

```text
parameter(gate.intent.sweep.double_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-208 · threshold__gate__intent__sweep__single_weight

Version 1 · registered · Units: weight

```text
parameter(gate.intent.sweep.single_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-209 · threshold__gate__liquidity__sweep_weight

Version 1 · registered · Units: weight

```text
parameter(gate.liquidity.sweep_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-210 · threshold__gate__liquidity__volume_saturation

Version 1 · registered · Units: volume/mean-volume ratio

```text
parameter(gate.liquidity.volume_saturation)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-211 · threshold__gate__liquidity__volume_weight

Version 1 · registered · Units: weight

```text
parameter(gate.liquidity.volume_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-212 · threshold__gate__structure__alignment_weight

Version 1 · registered · Units: weight

```text
parameter(gate.structure.alignment_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-213 · threshold__gate__structure__displacement_scale

Version 1 · registered · Units: displacement/ATR ratio

```text
parameter(gate.structure.displacement_scale)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-214 · threshold__gate__structure__displacement_weight

Version 1 · registered · Units: weight

```text
parameter(gate.structure.displacement_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-215 · threshold__gate__volatility__decay_width

Version 1 · registered · Units: bar-range/ATR ratio

```text
parameter(gate.volatility.decay_width)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-216 · threshold__gate__volatility__peak

Version 1 · registered · Units: bar-range/ATR ratio

```text
parameter(gate.volatility.peak)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-217 · threshold__legacy_backtest__signal__long_cutoff

Version 1 · registered · Units: model score

```text
parameter(legacy_backtest.signal.long_cutoff)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-218 · threshold__legacy_backtest__signal__short_cutoff

Version 1 · registered · Units: model score

```text
parameter(legacy_backtest.signal.short_cutoff)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-219 · threshold__planner__entry__sweep_offset

Version 1 · registered · Units: ATR multiples

```text
parameter(planner.entry.sweep_offset)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-220 · threshold__planner__intent__breakout__body_min

Version 1 · registered · Units: body/range fraction

```text
parameter(planner.intent.breakout.body_min)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-221 · threshold__planner__intent__pullback__lower

Version 1 · registered · Units: absolute ATR multiples of EMA distance

```text
parameter(planner.intent.pullback.lower)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-222 · threshold__planner__intent__pullback__recency

Version 1 · registered · Units: bars

```text
parameter(planner.intent.pullback.recency)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-223 · threshold__planner__intent__pullback__upper

Version 1 · registered · Units: absolute ATR multiples of EMA distance

```text
parameter(planner.intent.pullback.upper)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-224 · threshold__telemetry__age_drift__notice

Version 1 · registered · Units: relative age difference

```text
parameter(telemetry.age_drift.notice)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-225 · threshold__telemetry__age_drift__warning

Version 1 · registered · Units: relative age difference

```text
parameter(telemetry.age_drift.warning)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-226 · threshold__telemetry__dwell__minimum_sample

Version 1 · registered · Units: episodes

```text
parameter(telemetry.dwell.minimum_sample)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-227 · threshold__telemetry__feature_zero__warning_divisor

Version 1 · retired · Units: divisor

```text
parameter(telemetry.feature_zero.warning_divisor)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-228 · threshold__telemetry__unbounded__median_multiplier

Version 1 · registered · Units: multiplier

```text
parameter(telemetry.unbounded.median_multiplier)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-229 · threshold__telemetry__unbounded__p95_multiplier

Version 1 · registered · Units: multiplier

```text
parameter(telemetry.unbounded.p95_multiplier)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-230 · threshold__telemetry__would_expand__age_scale

Version 1 · registered · Units: bars

```text
parameter(telemetry.would_expand.age_scale)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-231 · threshold__telemetry__would_expand__age_weight

Version 1 · registered · Units: weight

```text
parameter(telemetry.would_expand.age_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-232 · threshold__telemetry__would_expand__cutoff

Version 1 · registered · Units: score

```text
parameter(telemetry.would_expand.cutoff)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-233 · threshold__telemetry__would_expand__remaining_weight

Version 1 · registered · Units: weight

```text
parameter(telemetry.would_expand.remaining_weight)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-234 · threshold__ultron__stop__spread_multiplier

Version 1 · registered · Units: spread multiples

```text
parameter(ultron.stop.spread_multiplier)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-235 · threshold__validation__bar_interval__minimum_share

Version 1 · registered · Units: interval fraction

```text
parameter(validation.bar_interval.minimum_share)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-236 · base_risk_score

Version 1 · registered · Units: dimensionless score

```text
score_override when not None; otherwise (w_sweep*sweep_score + w_breakout*breakout_score + w_retest*retest_score + w_time*time_score)*decay_factor
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-237 · risk_score_components

Version 1 · registered · Units: component score record

```text
Populate sweep, breakout, retest and time scores when their state inputs exist; attach the retest-clock decay factor and configured risk_score_weights
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-238 · retest_clock_score_decay

Version 2 · registered · Units: dimensionless factor

```text
1 when current_candle_index-retest_candle_index == 0; exp(-score_decay_lambda*age) for age > 0; raises for age < 0 or a nonfinite/negative lambda
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-239 · retest_quality_score

Version 1 · registered · Units: dimensionless score

```text
After structural validity: clip(1-max(0,signed_depth)/max(depth_fraction*range_size,atr_depth_fraction*atr_absolute),0,1); positive ceiling required; raw depth preserved separately
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-240 · expansion_distance

Version 1 · registered · Units: price

```text
abs(close - disp_close), emitted only when ATR is positive after the preceding direction checks
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-241 · reset_extension_level

Version 1 · registered · Units: price

```text
size = abs(disp_close - sweep_price) * extension_reset_fib; level = sweep_price + size if direction > 0 else sweep_price - size
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-242 · soft_confirmation

Version 1 · registered · Units: dimensionless score

```text
max(conf_floor, (1-weak_link_weight)*(w_body*f_body + w_mom*f_mom + w_dist*f_dist + w_disp*f_disp) + weak_link_weight*min(f_body,f_mom))
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-243 · confirmation_approval

Version 2 · registered · Units: boolean, reason, dimensionless score

```text
Hard filters; required semantically compatible BitNet validation when enabled; G**conf_alpha * C**conf_beta from complete valid components, then configured approval tiers
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-244 · engine_stop

Version 1 · registered · Units: price or absence

```text
LONG: selected_anchor.low - sl_atr_buffer*atr_abs; SHORT: selected_anchor.high + sl_atr_buffer*atr_abs
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-245 · engine_targets

Version 1 · registered · Units: price pair

```text
TP1 = entry + direction*intent_risk_multiplier*abs(entry-stop); TP2 = entry + direction*tp2_risk_multiplier*abs(entry-stop), or the guarded opposite frozen-range edge
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-246 · engine_trail

Version 1 · registered · Units: price

```text
After first TP1: entry + trail_fraction*(tp1-entry)
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-247 · engine_price_pnl

Version 1 · registered · Units: price per unit

```text
Sum actual exit quantity fractions * direction*(exit_fill-entry_fill); include stopped runner and preserve configured TP2-only/partial schedule; price-per-initial-unit view distinct from net cash PnL
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-248 · economic_reward_risk

Version 2 · registered · Units: dimensionless reward/risk

```text
abs(tp1-entry) / abs(entry-initial_sl); NaN when the initial risk distance is zero
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-249 · broker_lot_size

Version 1 · registered · Units: broker lots or absence

```text
min(floor_to_lot_step((risk_capital_inr/usd_inr_rate)/price_risk_distance/contract_size, lot_step), lot_max), reject below lot_min
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-250 · usd_quote_cash_pnl

Version 1 · registered · Units: INR

```text
price_move_usd_per_unit * contract_size * lots * usd_inr_rate
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-251 · capital_update

Version 1 · registered · Units: curve currency capital

```text
current_capital += converted price_move*position_size, using usd_quote_pnl_inr when an instrument spec is present; update peak and equity curve
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-252 · order_block_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected order_block edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-253 · fvg_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected fvg edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-254 · breaker_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected breaker edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-255 · mitigation_block_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected mitigation_block edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-256 · pdh_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected pdh edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-257 · pdl_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected pdl edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-258 · eqh_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected eqh edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-259 · eql_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected eql edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-260 · rejection_bull_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected rejection_bull edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-261 · rejection_bear_distance_direct_atr

Version 1 · registered · Units: dimensionless absolute-ATR multiples

```text
signed (close - selected rejection_bear edge/level) / absolute price ATR; no tanh or reconstruction
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-262 · bid

Version 1 · registered · Units: symbol price

```text
tick.bid / SYMBOL_BID
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-263 · ask

Version 1 · registered · Units: symbol price

```text
tick.ask / SYMBOL_ASK
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-264 · last

Version 1 · registered · Units: symbol price

```text
tick.last / SYMBOL_LAST
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-265 · day_bid_high

Version 1 · registered · Units: symbol price

```text
symbol_info.bidhigh / SYMBOL_BIDHIGH
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-266 · day_bid_low

Version 1 · registered · Units: symbol price

```text
symbol_info.bidlow / SYMBOL_BIDLOW
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-267 · day_ask_high

Version 1 · registered · Units: symbol price

```text
symbol_info.askhigh / SYMBOL_ASKHIGH
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-268 · day_ask_low

Version 1 · registered · Units: symbol price

```text
symbol_info.asklow / SYMBOL_ASKLOW
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-269 · day_last_high

Version 1 · registered · Units: symbol price

```text
symbol_info.lasthigh / SYMBOL_LASTHIGH
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-270 · day_last_low

Version 1 · registered · Units: symbol price

```text
symbol_info.lastlow / SYMBOL_LASTLOW
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-271 · bar_trade_volume

Version 1 · registered · Units: broker-declared trade quantity

```text
rates.real_volume / MqlRates.real_volume
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-272 · last_deal_volume_integer

Version 1 · registered · Units: broker-declared deal quantity, integer

```text
tick.volume / SYMBOL_VOLUME
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-273 · last_deal_volume_precise

Version 1 · registered · Units: broker-declared deal quantity, fractional precision

```text
tick.volume_real / SYMBOL_VOLUME_REAL
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-274 · day_volumehigh

Version 1 · registered · Units: broker-declared volume statistic

```text
SYMBOL_VOLUMEHIGH / symbol_info.volumehigh
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-275 · day_volumelow

Version 1 · registered · Units: broker-declared volume statistic

```text
SYMBOL_VOLUMELOW / symbol_info.volumelow
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-276 · day_volumehigh_real

Version 1 · registered · Units: broker-declared volume statistic

```text
SYMBOL_VOLUMEHIGH_REAL / symbol_info.volumehigh_real
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-277 · day_volumelow_real

Version 1 · registered · Units: broker-declared volume statistic

```text
SYMBOL_VOLUMELOW_REAL / symbol_info.volumelow_real
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-278 · session_deal_count

Version 1 · registered · Units: deal count

```text
SYMBOL_SESSION_DEALS / symbol_info.session_deals
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-279 · session_trade_volume

Version 1 · registered · Units: broker-declared trade quantity

```text
SYMBOL_SESSION_VOLUME / symbol_info.session_volume
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-280 · tick_time_s

Version 1 · registered · Units: seconds, raw integer

```text
tick.time
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-281 · tick_time_ms

Version 1 · registered · Units: milliseconds, raw integer

```text
tick.time_msc
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-282 · tick_changed_mask

Version 1 · registered · Units: bit mask

```text
tick.flags
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-283 · bar_open_time

Version 1 · registered · Units: seconds, raw integer

```text
rates.time
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-284 · terminal_chart_mode

Version 1 · registered · Units: enum BID or LAST

```text
SYMBOL_CHART_MODE / symbol_info.chart_mode
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-285 · spread_price

Version 1 · registered · Units: symbol price

```text
tick.ask - tick.bid
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-286 · spread_points_reported

Version 1 · registered · Units: integer points

```text
SYMBOL_SPREAD / symbol_info.spread
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-287 · spread_points_derived

Version 1 · registered · Units: points

```text
(tick.ask-tick.bid) / symbol_info.point
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-288 · bar_spread_points

Version 1 · registered · Units: terminal spread points

```text
rates.spread
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-289 · price_point

Version 1 · registered · Units: price per point

```text
SYMBOL_POINT / symbol_info.point
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-290 · trade_tick_size

Version 1 · registered · Units: price per minimum trade increment

```text
SYMBOL_TRADE_TICK_SIZE / symbol_info.trade_tick_size
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-291 · contract_size

Version 1 · registered · Units: contract units per lot under calc mode

```text
SYMBOL_TRADE_CONTRACT_SIZE / symbol_info.trade_contract_size
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-292 · order_lot_min

Version 1 · registered · Units: order lots

```text
SYMBOL_VOLUME_MIN / symbol_info.volume_min
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-293 · order_lot_max

Version 1 · registered · Units: order lots

```text
SYMBOL_VOLUME_MAX / symbol_info.volume_max
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-294 · order_lot_step

Version 1 · registered · Units: order lots

```text
SYMBOL_VOLUME_STEP / symbol_info.volume_step
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-295 · source_origin

Version 1 · registered · Units: provenance tuple

```text
terminal build + account.server/company + exact symbol name
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: retain raw value and explicit validity/reason; reject freshness conflicts; no volume substitution

## FM-296 · sweep_upper_overshoot

Version 1 · registered · Units: symbol price

```text
Maximum strict pierce/reject overshoot in price units among UPPER ACTIVE levels consumed on the current completed bar; zero when no event
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-297 · sweep_lower_overshoot

Version 1 · registered · Units: symbol price

```text
Maximum strict pierce/reject overshoot in price units among LOWER ACTIVE levels consumed on the current completed bar; zero when no event
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-298 · body_bias

Version 1 · registered · Units: categorical enum

```text
"long" if close > open; "short" if close < open; "none" if close == open
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-299 · sweep_detected_sp001

Version 1 · registered · Units: boolean flag

```text
1.0 if a prior closed parent high (direction=short) or low (direction=long) is purged by the current bar (SP-001 swept_high/swept_low), else 0.0; deepest pierce wins among candidate levels
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-300 · displacement_detected

Version 1 · registered · Units: boolean flag

```text
1.0 if the first later bar within max_sweep_age_bars after a sweep satisfies SP-002 directional_impulse away from the swept side, else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

**Disambiguation:** FM-069 `displacement_flag` (`body_size > range × 0.6`) is a legacy body-ratio flag and is **not** the SP-002 impulse predicate used here. Distinct slots, different semantics.

## FM-301 · return_detected

Version 1 · registered · Units: boolean flag

```text
1.0 if the first later bar within max_return_age_bars after displacement has a range overlapping the displacement bar; entry = that bar's close; same-bar return is illegal (0.0), else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-302 · structural_stop

Version 1 · registered · Units: symbol price

```text
Long: min(sweep_price, displacement.low); Short: max(sweep_price, displacement.high); unavailable (NaN) if stop distance is 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-303 · rr_ratio

Version 1 · registered · Units: dimensionless reward-to-risk multiple

```text
|target − entry| / |entry − stop|; long target = last closed D1 high, short target = last closed D1 low; fail closed (NaN) if risk = |entry − stop| ≤ 0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-304 · location_admitted

Version 1 · registered · Units: boolean flag

```text
1.0 if entry (return close) is within location_tolerance_atr × atr[i] of a last-closed MN1/W1/D1/H4 high, low, or midpoint formed before the entry bar, else 0.0
```

Semantic equality: UNVERIFIED. Producer conformance: NOT_YET_VERIFIED.

Absence: unavailable with reason for missing/nonfinite dependency, warmup or absent reference; valid categorical zero remains distinct; legacy numeric sentinels require accompanying validity

## FM-305 · htf_state

Version 1 · registered · Units: categorical enum

```text
For parent timeframe TF in {MN1, W1, D1, H4}, take the closed TF parents whose last child bar
is before the entry bar; prev = second-to-last, curr = last.

  ratio          = (curr.high − curr.low) / (prev.high − prev.low)   if prev range > 0, else 1.0
  broke_high     = curr.close > prev.high
  broke_low      = curr.close < prev.low
  inside         = not broke_high and not broke_low
  prev_bull      = prev.close > prev.open            # a doji prev counts as not bull

Checked in this order, first match wins:
  REVERSAL      if (prev_bull and broke_low) or (not prev_bull and broke_high)
  EXPANSION     if broke_high or broke_low           # any same-side close break, any ratio
  DISTRIBUTION  if inside and ratio >= <sujan.distribution_min_range_ratio>   # default 1.0
  ACCUMULATION  otherwise                            # every other inside bar

States: {REVERSAL, EXPANSION, DISTRIBUTION, ACCUMULATION}. There is no NEUTRAL state.
Only FM-309 changes the output: the code's EXPANSION branch with ratio >= FM-307 returns the same
state as the break branch after it, and its ACCUMULATION branch with ratio <= FM-308 returns the
same state as the fallback. FM-308 still has to be <= FM-309 or the thresholds are refused.

Producer: classify_htf_state in src/config_layer/htf_state.py (called from
src/research/sujan_crt/vetoes.py::_state). Geometry is frozen (§9 caveat 4).
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: unavailable (the candidate records `UNKNOWN`) when fewer than two closed TF parents precede the entry bar. A zero prior range is not unavailable: the ratio is taken as 1.0.

## FM-306 · bias_agreement_mn_w_d

Version 1 · registered · Units: two boolean flags (daily_ok, mn_ok)

```text
d   = sweep direction from FM-299 ("long" after a swept low, "short" after a swept high)
bmn = body_bias (FM-298) of the last closed MN1 before the entry bar
bw  = body_bias (FM-298) of the last closed W1 before the entry bar
bd  = body_bias (FM-298) of the last closed D1 before the entry bar

daily_ok = (bd == d)                      # SEM-031 #2, needed from R2
mn_ok    = (bmn == d) and (bw == d)       # SEM-031 #1, needed from R3

Both are tested against the trade direction, not against each other: MN1 and W1 agreeing long
does not pass a short setup. daily_ok does not depend on mn_ok. A "none" (doji) bias never
equals d, so it fails the check.

Producer: src/research/sujan_crt/vetoes.py (daily_ok, mn_ok in detect_funnel_entries).
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: if no closed MN1 or no closed W1 precedes the entry bar, mn_ok is false. If no closed D1 precedes it, no candidate is produced at all (see FM-314).

## FM-307 · threshold__sujan__expansion_min_range_ratio

Version 1 · registered · Units: range ratio (dimensionless)

```text
parameter(sujan.expansion_min_range_ratio)   # MC-SUJAN value 1.2
# Read by classify_htf_state but does not change its output (see FM-305).
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-308 · threshold__sujan__accumulation_max_range_ratio

Version 1 · registered · Units: range ratio (dimensionless)

```text
parameter(sujan.accumulation_max_range_ratio)   # MC-SUJAN value 0.7
# Does not change classify_htf_state's output (see FM-305); only checked to be <= FM-309.
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-309 · threshold__sujan__distribution_min_range_ratio

Version 1 · registered · Units: range ratio (dimensionless)

```text
parameter(sujan.distribution_min_range_ratio)   # MC-SUJAN value 1.0
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-310 · threshold__sujan__location_tolerance_atr

Version 1 · registered · Units: ATR multiples (price-unit ATR, FM-074)

```text
parameter(sujan.location_tolerance_atr)   # MC-SUJAN value 2.0
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-311 · threshold__sujan__rr_floor

Version 1 · registered · Units: dimensionless reward/risk multiple

```text
parameter(sujan.rr_floor)   # MC-SUJAN value 5.0
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-312 · threshold__sujan__max_sweep_age_bars

Version 1 · registered · Units: bars

```text
parameter(sujan.max_sweep_age_bars)   # MC-SUJAN value 20
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.


## FM-313 · threshold__sujan__max_return_age_bars

Version 1 · registered · Units: bars

```text
parameter(sujan.max_return_age_bars)   # MC-SUJAN value 20
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: Reject a missing, nonfinite, mistyped, out-of-domain or inconsistently ordered parameter; do not convert units or infer a value.

## FM-314 · veto_chain_admitted

Version 1 · registered · Units: rung label (R0–R4) + boolean admission

```text
A candidate exists only when ALL of these hold; otherwise nothing is recorded:
  sweep (FM-299), then displacement (FM-300), then return (FM-301) were found;
  the return bar is not already the entry of an earlier candidate;
  at least one closed D1 precedes the return bar;
  rr (FM-303) is computable (risk > 0);
  atr at the return bar > 0.

For each candidate, with loc_ok = FM-304, daily_ok and mn_ok = FM-306,
not_chase = FM-315, rr_ok = (FM-303 >= FM-311):
  R0  always
  R1  if loc_ok
  R2  if loc_ok and daily_ok and not_chase
  R3  if R2 and mn_ok
  R4  if R3 and rr_ok
  max_rung = highest rung reached; admitted ⇔ max_rung == R4

Derived label (not stored by the code): reject_reason = first false gate in the order
loc_ok, daily_ok, not_chase, mn_ok, rr_ok → {LOCATION, DAILY, CHASE, MN, RR}; NONE when admitted.
max_rung alone cannot tell DAILY from CHASE; the stored weekly_state / daily_state and
direction can.

Producer: src/research/sujan_crt/vetoes.py::detect_funnel_entries (all rungs) and
detect_veto_chain_entries (R4 only).
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: no candidate, and so no reject record, when an existence condition above fails. Setups that never complete and missing prerequisites are not counted anywhere; there is no NO_SETUP or UNAVAILABLE record.

## FM-315 · not_chase

Version 1 · registered · Units: boolean flag

```text
sw = htf_state (FM-305) for W1 at the entry bar
sd = htf_state (FM-305) for D1 at the entry bar

not_chase = not (sw == EXPANSION and sd == EXPANSION)     # SEM-031 #3

Reject only when BOTH W1 and D1 are EXPANSION. One side expanding passes. REVERSAL,
DISTRIBUTION and ACCUMULATION all count as not expanding.

Producer: src/research/sujan_crt/vetoes.py (not_chase in detect_funnel_entries).
```

Semantic equality: UNVERIFIED. Producer conformance: PENDING_CURRENT_PRODUCER_REVIEW.

Absence: an unavailable FM-305 state (fewer than two closed parents) is not EXPANSION, so not_chase is true; missing data PASSES this check in the frozen code.