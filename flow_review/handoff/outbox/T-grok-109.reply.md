I'll read the handoff and follow it with file reads and search only — no edits and no commands.The batch has six packets. I'll read the omitted functions and the feature names they consume so the review stays on the code, not the banner.The packet paste is older than the files. I'll read the live strategy functions and the feature types they consume.## PACKET A-0304

no findings

Need to see: none. Current `_tp_pips` is `abs(tp - entry) * _pips_per_unit()` (`src/strategies/base_strategy.py:375-376`). `_pips_per_unit` (`:317-323`) returns `100.0` when the pair ends with `JPY`, otherwise `10_000.0`. A repo search finds no call of `_tp_pips`. The packet's caller list (`_calc_sl_inr`, `_calc_tp_inr`, `_get_lot_size`, `_sl_pips`) calls `_pips_per_unit` directly. On a pair with an instrument spec, `_get_lot_size` (`:190-194`) divides that factor back out and passes a price distance into `size_trade_lots` (`src/core/position_sizing.py:101-108`). Active `v2_htfcrt_2026_08` declares `instrument_specs.XAUUSD` (`contract_size` 100, `lot_step` 0.01). The listed FX pairs in `pip_value_per_lot` match the 4-decimal / JPY split. No interpreter and no pytest were run.

## PACKET A-0305

no findings

Need to see: none. Current `build` (`src/strategies/intent_builder.py:66-111`) returns `None` on `NO_TRADE`, returns a pre-set `intent_obj` unchanged, and maps `BUY` to `1` and `SELL` to `-1`. Those are the only non-`NO_TRADE` values in `VALID_SIGNALS` (`src/strategies/strategy_result.py:28`). `StrategyResult.validate` (`:119-129`) requires `sl < entry < tp` on `BUY` and `tp < entry < sl` on `SELL`, so `abs((tp - entry) / (entry - sl + 1e-9))` is the reward:risk of a validated result. `_generic_invalidation` (`:115-136`) uses `atr * entry * strategy_context.invalidation_atr_multiple`. That multiple is `1.0` on the active config. S1, S2, and S3 set `entry` to the bar close, so this is the price ATR from F-115. A missing `atr` raises `MissingStrategyInput`. `_build_evidence` (`:138-181`) hashes `CRTTransitionEvent` fields (`from_state`, `to_state`, `sweep_type`, `disp_strength`) and slices `trigger_reason`, which is a `str` (`src/config_layer/crt_engine_v2.py:4404-4420`). `StrategyOrchestrator._aggregate` calls `build` (`src/strategies/strategy_orchestrator.py:312-315`). The packet's `features.get("atr", 0.001)` default is not in this function. No interpreter and no pytest were run.

## PACKET A-0306

no findings

Need to see: none. Not re-reported: F-052. `__init__` (`src/strategies/s01_crt_wrapper.py:78-95`) strict-reads `strategy_engine.s01_crt` through `require_all` on `_S01CRTWrapper_KEYS`, or loads that section once into the class cache. `_load_score_component_weights` (`:51-60`) reads `crt_engine.score_component_weights` and re-raises after the log. The active value is four floats `(0.35, 0.25, 0.2, 0.2)`. An explicit `config` argument replaces only the S1 section. Weights stay on the production section, which is the HOW source F-052 names. No interpreter and no pytest were run.

## PACKET A-0307

no findings

Need to see: none. Not re-reported: F-052. Current `compute` (`src/strategies/s01_crt_wrapper.py:101-182`) stops with `_atr_price` (`atr * close`, `base_strategy.py:326-335`). Lot size goes through `_get_lot_size`, which floors. `trend_bias` and `break_of_structure` are read with `_trend` / `_bos` as `{-1, 0, +1}` (`FM-054`, `FM-057`). `sweep_detected` is the `0/1` presence flag (`FM-059`); `bool` of that flag matches the producer. `retest_depth` (`FM-021`) is compared with `pullback_retest_depth_min` `0.3`, inside the registered clip `[0, 1]`. `crt_engine.compute` (`src/engines/crt_engine.py:17-58`) turns its own exceptions into `score` `0.0`, and `min_score` `0.65` then returns `NO_TRADE`. The packet paste's string `trend_bias` checks and `bool(break_of_structure)` are not in this function. No interpreter and no pytest were run.

## PACKET A-0308

no findings

Need to see: none. Current `compute` (`src/strategies/s02_mean_reversion.py:95-203`) uses `_atr_price` and the shared lot floor. `rsi_14` is the `0..100` RSI (`feature_pipeline.py:644`) against `rsi_oversold` `30` and `rsi_overbought` `70`. `bb_upper` / `bb_lower` are Bollinger bands of `close` (`feature_pipeline.py:663-668`). Proximity is `abs(close - band) / close` against `bb_proximity_pct` `0.002`, and `close <= 0` already returned `NO_TRADE`. Trend uses `_trend`: buy when the code is not `-1`, sell when it is not `+1`. The inside-bar read is the slot `inside_bar` (`:114`). The rejection bonus is `rejection_support` (`src/features/strategy_context.py:138-144`), which requires the directional wick names. `volume_ratio` is `volume / volume_ma20`, or `1.0` when the average is not positive (`feature_pipeline.py:582-586`). The packet paste's `is_inside_bar` and `bool(rejection_wick)` are not in this function. No interpreter and no pytest were run.

## PACKET A-0309

no findings

Need to see: none. Current `compute` (`src/strategies/s03_breakout.py:97-210`) uses `_atr_price` for the breakout buffer and the stop. The break level is `last_swing_high_price` / `last_swing_low_price` (`FM-066` / `FM-067`, `units: price_absolute`). A missing level returns `NO_TRADE`. `swing_high` / `swing_low` stay the `0/1` pivot flags (`FM-045` / `FM-046`) and are not used as prices. For a buy, `close > swing_high + atr * breakout_atr_mult` (`0.5`) implies `close > swing_high > swing_high - atr * sl_atr_mult`, so the stop stays below entry. The sell mirror stays above entry. `break_of_structure` is the signed slot via `_bos`. `momentum_score > momentum_min` (`0.6`) is one-bar move over price ATR: active `feature_pipeline.normalization_basis` is `atr_absolute` (`v2_htfcrt_2026_08.json`), so the slot emits `FM-031`. `disp_strength` is body over price ATR, clip `[0, 3]` (`FM-020`); `disp_strength_min` `0.7` is inside that clip. `ema_fast` and `ema_slow` are price EMAs. `volume_ratio` uses the same ratio as S2, against `min_volume_ratio` `1.3`. The packet paste's `features.get("swing_high")` price test is not in this function. No interpreter and no pytest were run.

STATUS: DONE
checked: 2026-10-24
