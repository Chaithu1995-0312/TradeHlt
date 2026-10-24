I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is a semantic review of six flows. I'll read only the code those findings depend on, and I won't run anything.## PACKET C-0186

No findings in the listed body. The listed `_require` applies the spec's hard defaults when a key is absent or null (`val_ratio` 0.30, `min_val_samples` 30, `min_corr` 0.10, `max_cal_error` 0.25, `cv_corr_std_max` 0.05, `cv_n_folds` 3, `require_cv_stable` True). `bool(False)` is false for a JSON boolean. F-060 is not re-reported.

Need to see:
- The running function is not the listing. Read `src/training/phase5_calibration.py:46-79`: `_require(key)` raises `KeyError` when the key is missing or null, and `from_prod_config` passes no defaults. The module docstring at lines 6-8 still says hard defaults (fail-open on a missing section). The comment at line 39 says this has been strict since 2026-10-21. Which contract is authoritative is unresolved. Not executed.
- Active config `configs/production/v2_htfcrt_2026_08.json:857-866` (`ACTIVE_VERSION`) sets `min_corr` -1.0, `min_val_samples` 5, `cv_n_folds` 2, `require_cv_stable` false. A present section is what the loader applies. `_run_gates` is outside this packet.

## PACKET C-0188

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/stage1_dataset_builder.py:482-493` | A non-numeric `duration_candles` is forced to `0` before `duration_bucket`. `0` is bucket FAST `(0, "FAST")`. `replay_ready` stays true when quality, finite RR, and feature width pass. `duration_bucket` itself returns `(-1, "INVALID")` for non-numeric input, and that path is never reached. | A non-numeric duration is rejected or stored as `INVALID`, and `replay_ready` is false. | `duration_candles="n/a"`, finite `rr_achieved=1.0`, full canonical features, quality ≥ 0.70. Result: `duration_candles=0`, label `FAST`, `replay_ready=true`. | Med | 90 | Let the exception return `None, "schema_mismatch"`, or pass the raw value into `duration_bucket` and reject `bid==-1`. |
| 2 | `src/training/stage1_dataset_builder.py:476-480` | `raw.get("rr_achieved", raw.get("pnl_rr_net"))` returns `None` when `rr_achieved` is present and null. `float(None)` raises and the record is `schema_mismatch`. `pnl_rr_net` is ignored. | A null `rr_achieved` falls through to a numeric `pnl_rr_net`. | `{"rr_achieved": null, "pnl_rr_net": 1.5}` → `(None, "schema_mismatch")`. | Med | 86 | Use `rr_achieved` only when it is not null; otherwise use `pnl_rr_net`. |
| 3 | `src/training/stage1_dataset_builder.py:512-514` and `_safe_float` at `415-419` | Missing or non-numeric `entry`, `sl`, `tp`, `mfe`, and `mae` become `0.0`. The record is still returned. `replay_ready` does not look at prices. | A missing price is kept as null or the record is rejected. A zero price is only stored when the source value is numeric zero. | Record with no `entry` and no `sl`, valid RR and features → `entry=0.0`, `sl=0.0`, accepted. | Med | 84 | Have `_safe_float` return `None` for null/non-numeric, and reject the record when entry or sl is null. |
| 4 | `src/training/stage1_dataset_builder.py:339-348` | `regime_for` takes `abs(trend_strength_z)` and compares it with `_TREND_HIGH` 0.7, then `atr` with `_ATR_HIGH` 0.8. Those constants match `regime_classifier.py:23-24`, whose `trend_score` is a 0–1 strength. `trend_strength_z` is the rolling z-score (`feature_schema.py:158`). Priority order matches the classifier (vol, then trend, else ranging). The threshold unit does not. | The trend arm uses a 0–1 strength, or the threshold is scaled for a z-score. | A bar with `atr=0.01` and `trend_strength_z=0.8` (about 0.8 standard deviations) is labeled `TRENDING`. | Med | 72 | Read `trend_score` when present, or map the z-score onto the classifier's 0–1 scale before the 0.7 compare. |

`int(3.9)` truncates toward zero (`482-484`), so a float duration of `3.9` becomes FAST. Same site as row 1. Low, 70%.

`RR_BUCKETS` (`89-95`) send finite values through LOSS / SCRATCH / BASE / STRONG / OUTLIER. NaN and ±inf fall out as `INVALID`. `replay_ready` is false for non-finite RR (`500-505`). That flag path matches the module docstring and is not a separate finding. F-022 is the known label contamination and is not re-reported.

Need to see:
- Nothing further for these functions. `_safe_float`, `RR_BUCKETS`, `DURATION_BUCKETS`, `regime_classifier.py:101-123`, and `feature_schema.py:158` were read. No test was executed.

## PACKET C-0189

No findings. `_atomic_write` hashes the UTF-8 bytes it writes and replaces the temp file before the `finally` unlink, so a successful replace leaves the destination in place (`582-602`). The unresolved `?.sha256[2]` is `hashlib.sha256`. `_build_integrity_report` records the ledger counters it is given. `output_path`'s `auto` → `crypto` branch is not used by the only caller, which passes an already resolved scope (`807`). `n = max(1, s["n"])` in the CSV writer is only reachable with `n>=1` from `build_dataset`.

Need to see:
- Nothing further. Not executed.

## PACKET C-0190

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/stage1_dataset_builder.py:447-451` | A canonical value of `null` becomes `0.0` at every validation level, including `STRICT`. A non-numeric value becomes `0.0` unless level is `STRICT`. The module docstring locked decision 3 (`33-34`) says the builder never zero-fills. One fake zero among otherwise real features stays above the 0.70 quality floor. | A null or non-numeric canonical value is `type_mismatch` at every level. | All canonical keys present, `"atr": null`, other values `0.1`, `rr_achieved=1.0`. `validate_record_shape` returns `(True, "", …)` and `features["atr"]==0.0`. | High | 93 | On `None`, `TypeError`, or `ValueError`, return `False, "type_mismatch", None`. |
| 2 | `src/training/stage1_dataset_builder.py:457-461` | `STRICT` accepts session only in `{-1.0, 0.0, 1.0, 2.0, 3.0}`. `SessionOrdinal.CLOSED` is `4` (`session_classifier.py:63`). `encode_session_ordinal` documents the domain as `{0..4}` (`feature_schema.py:543-544`). Default level `WARN` skips this check. | `4.0` is a legal session ordinal under `STRICT`. | `validation_level="STRICT"`, `features["session"]=4.0`, every other canonical key a finite float → `(False, "type_mismatch", None)`. | Med | 94 | Add `4.0` to the allowed set, sourced from `SessionOrdinal`. |
| 3 | `src/training/stage1_dataset_builder.py:268-276` with `SCOPE_PATTERNS` at `105-108` | Forex globs are `EUR*`, `GBP*`, `USD*`, `AUD*`, `XAU*`. A USDT pair whose name starts with those letters is in the forex scope. Crypto globs also match the same USDT names. | A forex scope keeps FX/metal names. A `*USDT` pair stays in crypto. | `classify_scope("EURUSDT", "forex")` is `True` via `EUR*`. Same for `GBPUSDT`, `AUDUSDT`, `XAUUSDT`. | Med | 76 | Require a separator or a non-USDT suffix on the forex globs, or apply crypto patterns first and exclude those hits. |
| 4 | `src/training/stage1_dataset_builder.py:758-798` | The shard sort key is `(timestamp, run_id, line_no, direction)` with `timestamp` taken from the raw JSON. Mixed str and number timestamps raise `TypeError` and abort the build. | The bad record is rejected and counted, and the rest of the run still finishes. | One record `"timestamp": "2024-01-01T00:00:00Z"`, the next `"timestamp": 1700000000`, same run. `shard_buffer.sort` raises. | Med | 84 | Normalize timestamps to one type before sort, or catch the failure and reject that record. |
| 5 | `src/training/stage1_dataset_builder.py:573-577` | Out-of-scope tally is `max(0, non-empty lines - 1)` on any OSError-free file. `is_run_header` (`409-412`) is a typed header, not "the first line". A file with no header is short by one. | The tally equals the number of non-header records `iter_opportunities` would yield. | Two data lines and no `run_header` → count `1`. | Low | 80 | Subtract one only when the first JSON object is a run header. |

Row 1 is the default path (`WARN` and `STRICT`). F-022 is not re-reported.

Need to see:
- No build was executed. `is_run_header` and `SCOPE_PATTERNS` were read.

```python
def test_null_canonical_feature_is_rejected_not_zero_filled():
    from features.feature_schema import CANONICAL_FEATURES
    from training.stage1_dataset_builder import validate_record_shape

    features = {name: (None if name == "atr" else 0.1) for name in CANONICAL_FEATURES}
    rec = {
        "timestamp": "2024-01-01T00:00:00Z",
        "instrument": "BTCUSDT",
        "rr_achieved": 1.0,
        "features": features,
    }
    ok, reason, normalized = validate_record_shape(rec, "STRICT")
    assert ok is False
    assert reason == "type_mismatch"
    assert normalized is None
```

This test was not executed. On the current function it fails: `ok` is `True` and `normalized["features"]["atr"]` is `0.0`.

## PACKET C-0191

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/stage1_dataset_builder.py:212-224` | Every `*trades*.csv` under `csv_root` is parsed, and `setdefault` keeps the first path in sorted path order. A backup whose name sorts first becomes the manifest path. The builder never reads the CSV into records; the path is manifest-only (`247-257`). | The manifest points at the run's trades file. | `results/XAUUSD/20260101_120000/archive_trades.csv` and `trades.csv` in the same folder. `archive_trades.csv` sorts first and is stored. | Low | 82 | Prefer a file whose name is exactly `trades.csv`, and record extras instead of dropping them. |

`main` returns 0 after a successful `build_dataset`. Dry-run writes the discovery manifest only. Both match the packet spec. The documented CSV layouts (`run_{date}_{time}_{instrument}` and `{instrument}/{date_time}`) produce the same `(instrument, run_id)` key the opportunity walker uses when the run folder is named `{date_time}`.

Need to see:
- No directory listing was run, so which of those two layouts is on disk is unverified. Companion files are presence-only in this module.

## PACKET C-0192

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/training/trade_net_v2.py:216-228` and `243-245` | Only `FeatureSemanticIncompatible` enters missing mode. A semantic contract that is not a mapping hits `declared.get` in `evaluate_artifact_binding` (`semantic_equivalence.py:589`) and raises `AttributeError`. A linear layer without `weight` or `bias` raises `KeyError`. `predict` is then never a `None` missing-mode result. The comment at `209-211` says an incompatible stamp stays in missing mode. | Any envelope that fails the stamp or the weight schema sets `_mode="missing"` and `predict` returns `None`. | `{"schema_version": <v2>, "feature_dim": 79, "semantic_contract": ["x"], "trunk": [], "heads": {…}}` → `AttributeError` from `TradeNetV2`. `{"type": "linear", "bias": [0.0]}` in `trunk` → `KeyError`. | Med | 88 | Catch `Exception` around the stamp check and each `np.asarray`, emit the existing critical event, and `_enter_missing_mode()`. |
| 2 | `src/training/trade_net_v2.py:239-247` and `274` | Non-dict trunk entries and entries whose `type` is not `"linear"` are skipped. An empty trunk still sets `_mode="v2"`. Head and scaler shapes are not checked against `feature_dim`. `_predict_v2` (`377-390`) then multiplies the live vector by those weights. | A trunk with no linear layer, or a weight whose last dimension is not the feature width, is missing mode. | `"trunk": [{"type": "relu"}]` with valid heads and a matching dim/stamp. Load logs success. `predict` raises `ValueError` on `h @ w.T`. | Med | 84 | After the loop, require `len(trunk)>=1` and `w.shape[-1]==feature_dim` for the first linear and for each head input. On failure, `_enter_missing_mode()`. |
| 3 | `src/training/trade_net_v2.py:188-191` and `271-272` | Import failure of `CANONICAL_FEATURE_DIM` substitutes `38`. The live constant is `79` (`feature_schema.py:169`). `std < 1e-8` includes negatives and replaces them with `1.0`. | The expected width is the live constant. A negative scaler std is a bad envelope and stays in missing mode. | Envelope `feature_dim` 38 while `feature_schema` cannot export the constant, and the later semantic import still succeeds: the dim gate treats 38 as expected. Scaler `std=[-2.0, 0.5]` becomes `[1.0, 0.5]`. | Low | 86 | Delete the `38` fallback and fail closed. Treat `std <= 0` as missing mode. |

F-005 and F-029 are not re-reported. Empty `feature_names` and a missing contract are `UNVERIFIED` and already enter missing mode (`semantic_equivalence.py:575-588`).

Need to see:
- `predict` / `_predict_v2` were read to see the empty-trunk matmul. No envelope was loaded. The import-failure path for row 3 was not executed.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
