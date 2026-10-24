I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file has six reviews. I'll read the functions around the suspicious branches so findings stay tied to the code.## PACKET A-0319

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/strategies/strategy_orchestrator.py:369` | The success log prints `agreement_ratio` (a fraction in `[0, 1]`) with `%.0f%%`. A passing ratio of `0.60` is logged as `1%`. A ratio of `1.0` is also logged as `1%`. The consensus gate itself uses the fraction, and the reject string uses `{:.0%}`. | The logged ratio should be the same percent the gate uses (`0.60` → `60%`). | Two BUY and zero SELL, `min_agreement_ratio=0.60`. The result signal is BUY and `agreement_ratio` is `1.0`, and the log reads `ratio=1%`. | Low | 98 | Format that field with `{:.0%}` or pass `100 * agreement_ratio` to `%.0f%%`. |
| 2 | `src/strategies/strategy_orchestrator.py:186` and `:376` | `OrchestratorResult.ts` is `datetime.now(timezone.utc)` at construction. `compute` receives `candle` and does not pass it into `_aggregate`. `_build_audit_record` writes that wall-clock value as `ts`. | The audit `ts` should be the bar time, so a replay joins to the candle. | `compute(features, {"timestamp": "2024-01-01 12:00:00"})` writes an audit line whose `ts` is the process time (today), not `2024-01-01 12:00:00`. | Med | 80 | Thread the candle timestamp into both `OrchestratorResult` constructors before `_append_audit`. |
| 3 | `src/strategies/strategy_orchestrator.py:342` | After the completeness gate, `agreement_ratio = agree_count / signal_count` with no zero guard. `signal_count < min_signals` is the only guard. `min_signal_strategies=0` makes `0 < 0` false. | A zero actionable count should take the NO_TRADE path. | `min_signal_strategies=0` and every strategy `NO_TRADE`. The next line raises `ZeroDivisionError`. Active config value is `2`, so this branch is idle on that config. | Low | 92 | Treat `signal_count <= 0` as the completeness failure before the division. |

Need to see: none. `FusionEngine.fuse_strategy_results` takes a list of `StrategyResult`, and `to_engine_dict` has no repo caller. `weights` on `v2_htfcrt_2026_08` is `{}`, so every id takes `1/len(agree_results)` and the average stays equal-weighted. Gate-fail `hypotheses` stay `[]`, matching the field comment on `OrchestratorResult`.

No High issues.

## PACKET A-0321

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/strategies/strategy_registry.py:68` | `list_versions` wraps `json.loads` and `StrategyPackage.from_dict` in `except Exception: continue`. A file that is not a package disappears from the version-to-config map. The docstring says the list covers every saved package. | A package that cannot be read should surface as a failed row (or the call should raise) so a missing version is visible. | `configs/strategies/alpha__v1.json` contains `{`. `list_versions()` returns `[]` and the caller treats the registry as empty. | Med | 90 | Catch `json.JSONDecodeError` and `TypeError`/`ValueError` per file, and append a row with the path and the error. Keep a successful package in the list. |
| 2 | `src/strategies/strategy_registry.py:48` | `load(name, version)` returns `StrategyPackage.from_dict` of whatever is in `{name}__{version}.json`. It does not check that `pkg.name` and `pkg.version` equal the arguments. `list_versions` then publishes the inner name and version. | The path key and the package identity should be the same pair `save` wrote. | File `alpha__v1.json` whose body says `name=beta`, `version=v9`. `load("alpha", "v1")` returns the beta package. `list_versions` shows `beta` / `v9`. | Low | 72 | After `from_dict`, raise `StrategyNotFoundError` when `pkg.name != name` or `pkg.version != version`. |

Need to see: none. `content_hash` is `sha256` of `json.dumps(to_dict(), sort_keys=True, default=str)` and sits outside the `try`, so a hash failure aborts the whole list. `save` builds the path from `package.name` and `package.version`, so its own writes stay aligned. `configs/strategies` is absent on disk, so `list_paths()` is `[]` until `save`.

No High issues.

## PACKET A-0323

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/strategies/strategy_result.py:119` | BUY geometry runs only when `signal == "BUY" and entry > 0`. SELL geometry runs only when `signal == "SELL" and entry > 0`. `entry <= 0` and `entry` of NaN skip both order checks, and `validate()` returns True. | A BUY or SELL with a non-positive or NaN entry should fail validation, including inverted `sl`/`tp`. | `signal="BUY"`, `entry=0.0`, `sl=10`, `tp=1`, other fields inside their sets and `[0, 1]`. `validate()` returns True. The same holds for `entry=float("nan")`. | Med | 86 | Require `entry > 0` for BUY and SELL, and run the order check whenever the signal is BUY or SELL. |
| 2 | `src/strategies/strategy_result.py:141` | The INR cap is `sl_inr > max_sl_inr`. A NaN `sl_inr` makes that comparison false, so the cap accepts it. A negative `sl_inr` also passes. | `sl_inr` should be a finite value in `[0, max_sl_inr]` for the selected account. | `sl_inr=float("nan")` with a valid BUY geometry (`entry=2650`, `sl=2640`, `tp=2670`). `validate()` returns True. `sl_inr=-1` does the same. | Med | 95 | Reject when `sl_inr` is non-finite or `sl_inr < 0`, then apply the account ceiling. |

Need to see: none. The packet paste compares `sl_inr` to `_MAX_SL_INR`. The disk function resolves `AccountRules.from_capital_management(get_prod_section("capital_management")).max_sl_inr` at lines 131–145. Findings above are on that disk function. `no_trade` uses `signal="NO_TRADE"` and `entry=0`, so it stays outside the geometry checks.

No High issues.

## PACKET A-0053

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/crt_state_resolver.py:2147` | With `expansion_atr_is_relative` true, `_atr_abs` returns `atr * close` only when `close` is not None and `close > 0`. Otherwise it returns `float(atr)`, the close-relative value, as the price-unit ATR. | A relative `atr` with a missing or non-positive `close` should return None so the caller fail-closes. | `raw = {"atr": 0.001, "close": 0.0}` and the threshold true. The method returns `0.001`. A `$5` extension is then compared with an ATR of `0.001`. | Med | 82 | When `relative` is true and `close` is missing or `<= 0`, return None. Return `float(atr)` only when the flag says the vector ATR is already a price distance. |

Need to see: none that are still open. Disk `_check_expired` (line 2423) calls `expansion_ttl_exceeded` with `EXPIRY_GT_ENGINE` (`age > limit`). The packet paste shows an older `age >= max_candles` body, so that off-by-one is not filed against the disk function. `direction == 0` taking the short extension branch is the rule stated in `reset_geometry.py` and locked by `tests/test_reset_geometry.py` (direction `0` included). `_apply_link_filter` rewrites `{states, link}` clauses to plain lists before `_predicates_match`. F-069 is not re-filed. The `continuous_disp_to_expansion` `.get(..., False)` at line 1756 is that flag’s recorded soft read. The loaded YAML value is `true`.

No High issues.

## PACKET A-0137

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/bar_feature_frame.py:42` | The timestamp index is `{t.strftime("%Y-%m-%d %H:%M:%S"): i for i, t in enumerate(ts)}`. A repeated key keeps the last index. `for_timestamp` then returns that later vector for the shared stamp. | Each bar should keep its own row. A duplicate or sub-second collision should raise. | Two enriched rows stamped `2024-01-01 00:00:00` (or `00:00:00.100` and `00:00:00.900`, which format to the same second). The map points at the second row. The first row’s `sweep_detected` / `momentum_score` / `candles_since_sweep` are unreachable. | Med | 88 | Build the map in a loop and raise `ValueError` when the formatted stamp is already present. Assert `len(feature_vectors) == len(ts)` in the same constructor. |

Need to see: none required for the finding. `from_csv(..., sequence_check=False)` matches `BacktestRunner`’s corpus load. `FeaturePipeline.run` builds `vectors` from the same frame `finalize()` returns, so the position join holds when stamps are unique. `AdmittedCorpus.frame()` returns a fresh DataFrame, so the column lowercasing stays on that copy. `Candle.timestamp` is typed `datetime` with no timezone field. Whether a given caller passes an aware datetime was not executed. UNVERIFIED.

No High issues.

## PACKET A-0138

no findings

Need to see: none. The hour-level offset inside a New York transition Sunday was not re-run (no shell this session). UNVERIFIED. The module docstring states that the broker calendar date is the DST proxy and that the transition weekend was checked. F-066 is not re-filed. `clock_detector.py` imports `_ny_is_dst_on_date`. It does not call `mt5_server_to_utc`.

No High issues.

STATUS: DONE
checked: 2026-10-24
