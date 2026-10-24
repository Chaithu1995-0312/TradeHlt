I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is seven semantic reviews. I'll read the functions it omits and the callers it names, and I won't run anything.Reply file not written. This session cannot edit files or run code. Findings are from the packet text and from file reads. Anything that needed a run is marked unverified.

## PACKET A-0140

no findings

Need to see: none. `aggregate_calendar` (`src/features/calendar_periods.py:200-230`) emits the open bucket only when `calendar_key` changes and returns without flushing the tail. `calendar_key` (`:118-124`) is ISO week `(year, week)` or `(year, month)` on the calendar wall time when a calendar is passed. `_emit` (`:178-197`) sets open/high/low/close/volume from the child list in arrival order and stamps `period_start`. `period_start` (`:166-175`) maps a wall Monday 00:00 or month-1st back through `CalendarSpec.to_utc` (`src/features/market_calendar.py:59-61`, `src/data_ingestion/clock_contract.py:170-189`). F-075 is not re-reported. The packet's "called from" list is a call-graph artifact for three names: `period_key` (`calendar_periods.py:144-163`), `ParentCandleBuilder.push` (`src/features/parent_candle.py:84-102`), and `closed_parents` (`src/research/sujan_crt/geometry.py:84-118`) call `period_key` / `period_start`, not `aggregate_calendar`. Real callers found by search are `charts.chart_series.to_timeframe` (`:115-125`) and `research.resample`. `closed_parents` stores the last child's `index`; `aggregate_calendar` stores the emitted position (`:196`). Both match their own text. Not filed. No interpreter and no pytest were run.

## PACKET A-0142

no findings

Need to see: none. The flow root `upper_wick_ratio` (`src/features/candle_patterns.py:100-101`) is the upper share from `wick_ratios`. `hammer` (`:128-135`) and `shooting_star` (`:138-145`) match the registered formulas: price wick `>= probe_wick_body_multiple * body_size`, opposite wick as a share, inclusive extreme of the prior window, and `size_gate`. A non-finite prior extreme returns false (`prior == prior`). `pin_lower` / `pin_upper` (`:116-125`) are share tests plus the same gate. FM-107 / FM-108 in `configs/formulas/market_ontology.yaml` (`hammer` formula, `shooting_star` formula) use this mix of price wick and wick share. Not re-reported: F-118. No interpreter and no pytest were run.

## PACKET A-0143

no findings

Need to see: none. `wick_ratios` (`src/features/candle_patterns.py:90-97`) returns body, upper, and lower shares of `candle_range`, and `(0, 0, 0)` when `high - low <= 0`. `size_gate` (`:108-113`) is false when ATR is NaN or the range is not positive, otherwise `range >= size_gate_atr_k * atr_absolute` in price units. `doji_material` (`:148-151`) requires `body share <= doji_body_max`, wick asymmetry within `doji_wick_asymmetry_max`, and that gate. `compute_candle_patterns` passes `atr_14_raw` (`src/features/feature_pipeline.py:1015-1028`), the price-unit series, not the close-relative `atr`. Not re-reported: F-046, F-118. No interpreter and no pytest were run.

## PACKET A-0144

no findings

Need to see: none. `inside_bar` (`src/features/candle_patterns.py:180-182`) is inclusive containment and false when `contiguous` is false. `compression_ratio` (`:185-190`) is `range / previous range` clipped to `[0, compression_ratio_cap]`, and `1.0` when the bars are not contiguous or the previous range is not positive. That matches FM-115 and GP-11. `rejection_intensity_signed` / `_lower` / `_upper` (`:193-215`) are the clipped share differences and return `0.0` when `size_gate` is false (FM-116, FM-117, FM-119). `morning_star` (`:218-239`) is the three-bar body-ratio shape on both contiguous joins, with no ATR and no trend argument, as its docstring and `tests/test_card_identities.py` state. Not re-reported: F-118. No interpreter and no pytest were run.

## PACKET A-0145

no findings

Need to see: none. `engulfing_bull` (`src/features/candle_patterns.py:166-170`) and `engulfing_bear` (`:173-177`) require a strict opposite color, inclusive body coverage, a strictly larger body, and `contiguous`. A doji previous bar fails the strict color test, so `body_size(prev_open, prev_close) > 0` whenever either pattern is true. `engulfing_strength` (`:242-248`) then divides and caps, and returns `0.0` otherwise (FM-118). Not re-reported: F-118. No interpreter and no pytest were run.

## PACKET A-0146

no findings

Need to see: none. The packet paste of `detect_drift` and `finalize` is older than the files. On disk, `detect_drift` (`src/features/feature_monitor.py:146-180`) uses `_values` (`:91-95`) and returns false when any of `retest_depth`, `body_ratio`, or `disp_strength` is missing. It does not substitute `0.0`. `_compute_stats` (`:119-142`) replaces a zero standard deviation with `1.0`. `finalize` (`src/features/feature_pipeline.py:1478-1524`) reads `drop_budget_rows` and `drop_budget_fraction` from `feature_pipeline` config. The pasted literals `300` and `0.02` are not in this function. `compute_all` (`src/features/candle_patterns.py:295-383`) repeats the scalar OHLC identities in arrays: prior window is `i-k .. i-1` (`_prior_extreme`, `:285-292`), two-bar joins use `contiguous`, and `morning_star` requires both joins. `compute_candle_patterns` feeds `atr_14_raw`. `build_feature_vector` (`feature_pipeline.py:1560-1595`) takes width and order from `CANONICAL_FEATURES` and raises on a missing column or a NaN. Its docstring still says 48 columns under schema v6.0. `run` (`:1600-1608`) and `tests/test_candle_patterns.py:24-27` say schema 9.0 and 79 columns. The array is not hardcoded to 48. Not filed. `FeaturePipeline.run` (`:1647-1650`) calls `detect_drift` only after `finalize`. Not re-reported: F-018, F-029, F-046, F-047, F-051, F-054, F-060, F-061, F-063, F-064, F-065, F-066. Outside this packet, `backtest_v2.py:3968-3972` still writes `0.0` when a drift column index is missing, then calls `detect_drift_severity`. Not filed. No interpreter and no pytest were run.

STATUS: DONE
checked: 2026-10-24
