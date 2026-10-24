I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is six semantic reviews. I'll read the cited functions and the callers those reviews depend on, and I won't run anything.## PACKET A-0154

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/crt_state_resolver.py:381 | A baseline `when` value that is an empty list or tuple is returned as `([], None)`. `_validate_predicates` then has no state name to check, so the clause is stored. The mapping form at 372 rejects an empty `states` list. | Reject an empty baseline list the same way the link-gated form rejects an empty `states` list. An empty allow-list is not a usable predicate. | `when: {liquidity_sweep: []}`. Construction succeeds. Later `_predicates_match` sees `actual not in []` and the state never matches, with no `PredicateValidationError`. | Med | 78 | In the list/tuple branch, raise `PredicateValidationError` when `value` is empty or any entry is not a non-empty `str`. |
| 2 | src/features/crt_state_resolver.py:1510 | A state whose every clause is link-gated is rewritten to `when: {}` when those links are off. | An empty post-filter `when` on a state that is not memory-only should stay unreachable. `_predicates_match` (2194) returns True for an empty `when`. The state loop skips that only when `requires_memory` is set and `when` is empty. | A state `requires_memory: false` with only `change_of_character: {states: [BullishCHoCH], link: LINK-001}`, links off. After the filter the state matches every bar. Current `market_crt_states.yaml` has no such state (UNVERIFIED by execution). | Low | 66 | If `resolved` is empty and the original `when` was non-empty, leave a sentinel the matcher treats as no match, or reject that shape at validation. |

Need to see: `?.spec[3]` is `FeatureStateEncoder.spec` (`src/features/feature_states.py:152`). It returns `self._stateful[name]` or raises `KeyError`. `_validate_predicates` calls it only after `fname in stateful`, so that `KeyError` is not this path. No further issue.

No High issues, so no failing-test sketch.

Run check: UNVERIFIED. No code was executed this turn.

## PACKET A-0155

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/crt_state_resolver.py:1226 | Shadow is created only for `kind=="htf"` and `prev=="DISPLACEMENT"`. It is cleared only for `kind in ("gap", "forced", "setup")`. An HTF reset from SWEEP, RANGE, RETEST, or EXECUTION leaves `pending_displacement_active` and the pending fields unchanged. | Match `StateMachine.reset_to_range` (`src/config_layer/crt_engine_v2.py:2132`): if this reset does not create a shadow and `pending_displacement_ttl > 0`, expire the shadow. | Shadow active, `ttl=5`, `pending_displacement_dir="LONG"`, `current_state="SWEEP"` (or `"RANGE"`). `_force_range_reset("HTF changed: HTF-000001 → HTF-000002", kind="htf")`. Engine clears the shadow. This method leaves it active, so the next same-direction sweep can still enter `SHADOW_PENDING`. | High | 86 | In the non-create branch, expire the pending fields whenever `kind=="htf"` and the previous state is not the create case. |
| 2 | src/features/crt_state_resolver.py:1178 | `timestamp - last` that raises `TypeError` or `AttributeError` returns `(False, "")`. The gap is dropped for the bar. | Same contract as `GapDetector.check` (`src/runtime/crt_bar_driver.py:183`), which does not catch that subtraction. A non-datetime pair should raise, not look like "no gap". | `last_timestamp="2026-01-01T00:00:00"`, `timestamp="2026-01-03T00:00:00"`, `gap_reset_minutes=120`. Strings raise `TypeError`, the resolver returns no reset. A naive/aware datetime mix does the same. | Med | 84 | Drop the `except`. Let a bad timestamp raise `ConfigLoadError` or `TypeError`. |
| 3 | src/features/crt_state_resolver.py:1208 | `htf_candles_per_range <= 0` returns the current id and does not advance the window. `active_htf_id` can stay `""`, and the HTF reset comparison (`cur_htf and rng_htf`) never fires. | A non-positive window is a bad lifecycle value. `_load_lifecycle` already requires the key and says it has no default. `seed_ohlc` separately rewrites `< 1` to `1`, so the two clocks disagree. | `lifecycle.htf_candles_per_range: 0`, `htf_reset_enabled: true`, `htf_id=None` for 100 bars. No `HTF-NNNNNN` id is ever assigned and no HTF reset runs. | Med | 82 | Raise `ConfigLoadError` when the window is `< 1`, in `_load_lifecycle` and here. |
| 4 | src/features/crt_state_resolver.py:1217 | Internal mode writes `HTF-{completed:06d}` with no instrument prefix. | `HTFBuilder.push` (`src/runtime/crt_bar_driver.py:115`) and `build_htf_id_timeline` in this file write `{instrument}-HTF-{idx:06d}`. Equality with an engine id fails even when the window index is the same. Timing of the count clock itself matches (index incremented before `_advance_htf`). | Instrument `XAUUSD`, 16 bars, no external `htf_id`. Engine id on the completing bar is `XAUUSD-HTF-000001`. Resolver id is `HTF-000001`. | Low | 80 | Use the same format as `build_htf_id_timeline`, including the instrument prefix. |

Need to see: none. `evaluate_retrace_extension` was read (`src/config_layer/reset_geometry.py:25`). Direction `0` taking the short-extension arm is the function's stated engine rule. `_setup_reset_hit` passes that through. Not a separate defect. `reset_to_range` was read for the shadow rule above.

```python
def test_htf_reset_from_sweep_expires_shadow():
    # Build a resolver with lifecycle.shadow_on_htf_displacement_reset true.
    # Then set memory only:
    r._memory.current_state = "SWEEP"
    r._memory.pending_displacement_active = True
    r._memory.pending_displacement_ttl = 5
    r._memory.pending_displacement_dir = "LONG"
    r._force_range_reset("HTF changed: HTF-000001 → HTF-000002", kind="htf")
    assert r._memory.pending_displacement_active is False
    assert r._memory.pending_displacement_ttl == 0
```

That assertion fails on the current method: the `kind=="htf"` and `prev!="DISPLACEMENT"` path does not enter either branch, so the pending fields stay set. UNVERIFIED by execution.

Run check: UNVERIFIED. No code was executed this turn.

## PACKET A-0156

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/crt_state_resolver.py:2037 | Gate 0 requires a bullish body for LONG and a bearish body for SHORT. It never reads `sweep_price`. | The shared rule `evaluate_sweep_to_displacement` (`src/config_layer/crt_transition_ops.py:87`) also requires `directional_impulse`: LONG `close > sweep_price`, SHORT `close < sweep_price`. This is the level-clearance half of that rule. The engine copy is not re-stated here; this local gate drops that conjunct. | `current_state="SWEEP"`, `displacement_direction=1`, `sweep_price=100`, `sweep_candle_index` equal to `candle_index` (age 0). Bar `open=99`, `close=99.4`, `body_ratio=0.8`, `candle_range=2`, `atr` small enough that `abs(close-open)` clears `atr_min_displacement * atr_abs`. Body is bullish and the distance gates pass, so this method returns True. `directional_impulse(99, 99.4, 100, is_long=True)` is False because `99.4 > 100` is False. | High | 88 | Call `evaluate_sweep_to_displacement` and pass `mem.sweep_price`. Do not keep a second copy of the gates. |
| 2 | src/features/crt_state_resolver.py:1873 | EXECUTION fails closed only when `score` is `None`. `score < score_thr` is False for NaN, so a NaN score is treated as a pass. | A non-finite score is not a pass. The comment on 1868 says no score means no EXECUTION. NaN is a missing score. | `current_state="RETEST"`, `retest_depth=0.1` at or under `retest_depth_max`, `score=float("nan")`, `score_threshold=0.55`. `_continuous_gates_pass("EXECUTION", raw)` returns True. | High | 93 | Reject when `score` is `None` or not `math.isfinite(float(score))`. |
| 3 | src/features/crt_state_resolver.py:2058 | `body_ratio` and `candle_range` are checked only when the key is present. NaN is present, and `nan < threshold` is False, so the gate passes. A missing key skips the gate. | `evaluate_sweep_to_displacement` always applies both comparisons. The docstring at 2011 says all four gates must pass. Absent or non-finite values should fail closed on this entry, same as a missing close or ATR. | `body_ratio=float("nan")` or the key omitted, with an otherwise legal SWEEP→DISPLACEMENT bar. The method returns True. The shared op returns `body_ratio_below_min` for a real NaN comparison only if the value is passed in; a missing key never reaches that op today. | Med | 84 | Require finite `body_ratio` and `candle_range` and fail closed when either is absent. |
| 4 | src/features/crt_state_resolver.py:1856 | `retest_depth > retest_depth_max` does not fire for NaN, so RETEST/EXECUTION depth is skipped. | A non-finite depth should fail the depth cap, not bypass it. Missing depth is the documented fail-open. NaN is not "missing". | `current_state="EXPANSION"`, `retest_depth=float("nan")`, `retest_depth_max=0.5`. `_continuous_gates_pass("RETEST", raw)` does not return False at the depth check. | Med | 90 | If `depth` is not `None` and not finite, return False. |

Need to see: none. `_atr_abs` (`2131`) multiplies relative `atr` by `close` when `expansion_atr_is_relative` is true. The displacement formula in this function is in price units once that helper returns. `evaluate_displacement_to_expansion` skips the distance test when `atr_abs <= 0` and returns pass; the module states that as the engine rule, so `atr_abs=self._atr_abs(raw) or 0.0` is that contract. NaN ATR is truthy, fails `atr_abs > 0`, and takes the same skip. That skip lives in the shared function.

`_shadow_dir_matches` returns True for `pending_displacement_dir in ("", "NONE")`. `shadow_direction_matches` (`crt_transition_ops.py:164`) returns False unless the ints are equal. On the htf_range entry path a gate-legal DISPLACEMENT writes direction from a non-doji body before an HTF shadow is created, and the only caller (`1718`) already requires `sweep_sig != 0`. That True branch was not promoted to a finding.

`_detect_htf_range_sweep` preferring a high sweep when both sides trigger matches `RangeDetector.detect_sweep` (`crt_engine_v2.py:1026`).

```python
def test_displacement_requires_close_beyond_sweep_price():
    r._memory.current_state = "SWEEP"
    r._memory.displacement_direction = 1
    r._memory.sweep_price = 100.0
    r._memory.sweep_candle_index = r._memory.candle_index
    raw = {"open": 99.0, "close": 99.4, "high": 100.2, "low": 98.8,
           "body_ratio": 0.8, "candle_range": 2.0, "atr": 0.0001}
    assert r._displacement_entry_allowed(raw) is False

def test_execution_rejects_nan_score():
    r._memory.current_state = "RETEST"
    raw = {"retest_depth": 0.1, "score": float("nan")}
    assert r._continuous_gates_pass("EXECUTION", raw) is False
```

Both assertions fail on the current methods. The first returns True. The second returns True. UNVERIFIED by execution. The test needs a constructed resolver whose thresholds include `atr_min_displacement`, `body_ratio_min`, `atr_multiplier_min`, `expansion_atr_is_relative`, `retest_depth_max`, and `score_threshold`.

Run check: UNVERIFIED. No code was executed this turn.

## PACKET A-0157

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/crt_state_resolver.py:2534 | `yaml.safe_load` of an empty file is `None`. `__init__` then does `FeatureStateEncoder(ontology or load_ontology())` (`435`), so the override path loads the repo ontology. | A caller who passed `ontology_path` asked for that file. An empty or `null` document should raise `ConfigLoadError`, not substitute the default ontology. `{}` is truthy and already fails later in the encoder. | `ontology_path` points at a zero-byte file. `create_resolver` returns a resolver bound to `market_ontology.yaml`. | Med | 90 | If `ontology_path` is set, require `isinstance(ontology, dict)` and a non-empty stateful set before constructing. |
| 2 | src/features/crt_state_resolver.py:466 | A missing `thresholds.sweep_geometry` becomes `"htf_range"` via `.get(..., "htf_range")`. An explicit null becomes the string `"none"` and raises. | This packet's config rule is a missing behavioural key fails fast. The key is not in `_load_config`'s `required_keys` and not copied by `_install_crtconfig_thresholds`. | A states YAML with a `thresholds` mapping and no `sweep_geometry`. The resolver runs HTF-range founding with no `ConfigLoadError`. | Med | 88 | Bare-index `thr0["sweep_geometry"]` and keep the allow-list check. |
| 3 | src/features/feature_states.py:85 | `isinstance(value, int)` is True for `bool`, because `bool` is a subclass of `int`. YAML `true` is stored under key `1`. `false` is stored under `0`. | The error text says enumerated domains are integer-valued. A boolean is not an integer domain member. | Ontology state `{value: true, name: On}`. Construction succeeds. `classify_value(name, 1.0)` returns `"On"`. | Med | 92 | Reject `isinstance(value, bool)` before the int check. |
| 4 | src/features/feature_states.py:73 | The same feature name in a later `_ITERATED_SECTIONS` entry overwrites `stateful[name]`. No error. | One stateful name has one state map. A second declaration is a load error. | Ontology with `primitives.foo` states `[{value: 0, name: A}]` and `derived_metrics.foo` states `[{value: 0, name: B}]`, both with `taxonomy.category` and `id`. The encoder keeps B. Whether `market_ontology.yaml` already contains such a pair was not exhaustively scanned (UNVERIFIED). | Med | 80 | Raise `ValueError` when `name` is already in `stateful`. |

Need to see: none. `PROD_VERSION` is `get_active_version()` at `src/config_layer/production_config.py:83`, read from `configs/production/ACTIVE_VERSION`. `get_prod_config` does not bypass that pointer. It is fixed at import. A missing links file returning `{links: {}, variants: {}}` is the documented contract of `_load_links_registry` (`1441`).

`_load_config` on an empty file raises `TypeError` (`key not in None`) rather than `ConfigLoadError`, because the `except` only wraps `safe_load`. Low, and the call still fails.

No High issues, so no failing-test sketch.

Run check: UNVERIFIED. No code was executed this turn.

## PACKET A-0158

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/dataset_builder.py:178 | Every comparison `rr < 0`, `rr < 1`, `rr < 2` is False for NaN, so execution falls through to `return 3` (big win). | A non-finite `pnl_rr_net` is not class 3. Callers in `src/training/trainer.py`, `src/training/evaluator.py`, and `scripts/training/train_gaussian_xauusd.py` pass this function's return straight into the Gaussian class label. | `rr_to_class(float("nan"))` returns `3`. | High | 96 | Raise `ValueError` when `rr` is not `math.isfinite`. |
| 2 | src/features/dataset_builder.py:26 | A field typed `float` in `FEATURE_SCHEMA` accepts `bool`, because `isinstance(True, (int, float))` is True. | `bool` is its own branch above. A float field should reject it. `int` as a float field can stay. | `validate_features({..., "atr": True, ...})` with every other `FEATURE_SCHEMA` key present and well typed returns True. `float(True)` later becomes `1.0`. | Med | 95 | Use `isinstance(value, bool)` as an immediate `TypeError` inside the float branch. |

Need to see: `extract_feature_vector` (`dataset_builder.py:38`), the callee of `extract_bitnet_features` and `build_dataset_entry`. At line 65, `#validate_features(features)` is commented out. The body then `float()`s `session` and every `CANONICAL_FEATURE_ORDER` name. That is outside the listed function bodies, so it is not a table row. `build_dataset`'s `label` default of `0` has no caller of this function (search of `features.dataset_builder` imports shows `extract_feature_vector` and `rr_to_class` only). Not reported.

```python
def test_rr_to_class_rejects_nan():
    with pytest.raises(ValueError):
        rr_to_class(float("nan"))
```

The current function returns `3` and does not raise, so this test fails. UNVERIFIED by execution.

Run check: UNVERIFIED. No code was executed this turn.

## PACKET A-0159

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/dataset_validator.py:79 | `print` writes `─`, `✅`, `❌`, and `⚠` directly. | On a cp1252 console this method should still emit the report. A `UnicodeEncodeError` aborts `validate_logs` at the `verbose` print after the records are already built. | A `ValidationReport` with `valid_for_training` above `MIN_RECORDS_TO_TRAIN`, printed on a cp1252 stdout. The crash itself was not executed (UNVERIFIED). | Low | 70 | Print through `src/utils/console_safe.py`, or use ASCII markers. |

Need to see: `is_trainable` is the omitted trivial property (`dataset_validator.py:75`): `return self.valid_for_training >= MIN_RECORDS_TO_TRAIN`. It does not read `errors`. `validate_logs` can record `"Log file not found"` and still count pairs from another path. The flag means the count floor, and `print` shows errors on their own lines. Not a finding.

No High issues, so no failing-test sketch.

Run check: UNVERIFIED. No code was executed this turn.

STATUS: DONE
checked: 2026-10-24
