I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The batch has six packets. I'll read the functions they depend on and a prior reply so the review matches the expected format.Review is file-read only. Nothing was executed, so every example and the pytest below are unverified. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`. On that config `bitnet_tooling` matches the packet literals: `holdout_min_n` 5, `csv_warmup_margin` 20, imbalance bands 0.05/0.95, 0.15/0.85, 0.30/0.70, `low_labeled_n` 100, `timeout_rate_max` 0.5, stability scores 0.5 and 0.4, `r25_n_seeds` 3, `r25_synthetic_n` 400. In `population_label_audit.py`, `r25_kill_test.py`, and `stability_checker.py` the source lines sit 5 below the packet citations because of the `bitnet_tooling` tunables block. Citations here are the source lines. `model_contract.py` matches the packet. The reply file was not written.

## PACKET C-0067

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/model_contract.py:101` and `:105` | The docstring says the default names are the canonical 38-feature ordering. `names = list(feature_names) if feature_names else list(CANONICAL_FEATURES)` uses the live tuple. `CANONICAL_FEATURE_DIM` is 79 (`feature_schema.py:169`). `build_envelope([])` stamps `schema_version="bitnet_v3"` and `feature_dim=79`. | The docstring names the list the default actually writes: the live `CANONICAL_FEATURES` order. | `build_envelope([])`. The envelope's `feature_dim` is 79. `len(CANONICAL_FEATURES)` was not executed; the dim is the asserted constant at `feature_schema.py:169` and `:201-203`. | Low | 90 | Replace "canonical 38-feature ordering" with the live canonical order. |
| 2 | `src/bitnet/model_contract.py:105` | A provided empty `feature_names` is falsy, so the function substitutes `CANONICAL_FEATURES`. | `feature_names is None` is the only default. An explicit empty list stays empty or raises. | `build_envelope([], feature_names=[])`. `feature_dim` becomes 79 and `feature_names` is the live canonical list. | Low | 93 | Branch on `feature_names is None`. |

Need to see: none. `feature_order_hash` (`model_contract.py:75-82`) is the same SHA-256[:16] of `json.dumps(list(names), sort_keys=False)` as `feature_schema._feature_order_hash` (`feature_schema.py:261-264`). Layers stay opaque, which the docstring states. The loader's 38-dim guard (`bitnet_inference.py:122-123`) runs only when `feature_dim == 38`; a 79-dim `bitnet_v3` envelope is the width the hash check at `bitnet_inference.py:127-132` compares.

No High issues.

## PACKET C-0068

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/population_label_audit.py:97-104` and `:251-260` | `_label_one` sets `tp = close + atr * tp_m` and `sl = close - atr * sl_m`, then returns 1.0 when `high >= tp` before it tests the stop. The bearish mirror uses the same `atr` scale (`:252-253`). The `atr` column is `atr_14_raw / close` (`feature_pipeline.py:992-996`). The contract stored on S5 says win when high reaches `close + tp_atr_mult·ATR` before low reaches `close - sl_atr_mult·ATR`, and "loss if SL first" (`label_contracts.py:17-24`, multipliers 2 and 1, `max_fwd` 40). | The barrier distance is price-unit ATR, `atr * close`. A bar that touches both barriers is a loss. | `close=2000`, column `atr=0.001` (price ATR = 2), next bar `high=2001`, `low=1999.5`, `tp_m=2`, `sl_m=1`, `max_fwd=1`. Code sets TP at `2000.002` and returns `1.0`. Price-unit TP is `2004` and SL is `1998`, so this bar is a timeout and is dropped. Not executed. | High | 93 | `atr_px = atr * close`, then `tp = close + atr_px * tp_m` and `sl = close - atr_px * sl_m`. On a bar where both levels are touched, return `0.0`. The trainer copies this expression at `contract_c_trainer.py:230-238`; the module says the stages follow that path, so that site has to move in the same change. |
| 2 | `src/bitnet/population_label_audit.py:154` and `:334-338` | `audit_csv` sorts the CSV by `timestamp` before `FeaturePipeline`. S6's note says the split is the CONTRACT-C trainer's time-ordered prefix. `build_dataset_from_csv` reads the CSV and does not sort (`contract_c_trainer.py:204-220`). Rolling features follow row order (`feature_pipeline.py` uses the frame order; `finalize` resets the index at `:1482`). | The audit and the trainer walk the same row order, and the S6 note describes that order. | A two-row file with timestamps `2026-02-01` then `2026-01-01`. The audit's first feature row is January. The trainer's first feature row is February. Not executed. | Med | 86 | Sort in `build_dataset_from_csv` as well, and keep the S6 note. Until that lands, record `order: timestamp_sorted` on the audit stage. |
| 3 | `src/bitnet/population_label_audit.py:46` and `:322-338` | Default holdout is 0.25 (`DEFAULT_HOLDOUT`, and the CLI default at `scripts/research/bitnet_population_label_audit.py:49`). S6 says "Same split policy as CONTRACT-C trainer". `running_trainer_config().holdout_fraction` is 0.2 (`contract_c_trainer.py:101`). The cut formula matches (`max(1, int(n * fraction))` when `n > holdout_min_n`). | The default fraction used for that sentence is the trainer's 0.2, or the note names the audit fraction and stops claiming the trainer cut. | `n_lab=100`. Audit `n_hold = 25`. Trainer `n_hold = 20`. | Med | 94 | Set the audit default to 0.2, or change the S6 note to the fraction actually used. |
| 4 | `src/bitnet/population_label_audit.py:153-154` and `:407-409` | `pd.read_csv` and `sort_values` sit outside the `try` that records `feature_pipeline_failed`. `audit_many` appends each `audit_csv` result with no handler. A missing `timestamp` column or a parse error raises out of the batch. `file_not_found`, `too_short`, and pipeline failure are returned as per-file `error` records. | A bad CSV becomes an `error` row and the remaining paths are still audited. | `audit_many(["good.csv", "notes.txt"])` when `notes.txt` exists and has no `timestamp` column. The call raises and `good.csv` is absent from the report. Not executed. | Med | 88 | Wrap `read_csv` and the sort in the existing error return. |
| 5 | `src/bitnet/population_label_audit.py:235-236` and `:284-285` | `retest` is appended to `retest_vals` before the `retest <= threshold` reject. S4 then publishes `retest_depth_mean` and `retest_depth_p50` from that list. The stage note says the stage is bars with `retest_depth > threshold`. | Those two stats are the depth distribution of the S4 passers. The pre-filter distribution belongs on S3. | Two atr-positive bars, depths `0.0` and `0.20`, threshold `0.05`. S4 `n` is 1. `retest_depth_mean` is `0.10`. | Low | 90 | Append to `retest_vals` only after the filter accepts the bar. |

Need to see: none. `?.sha256` is `hashlib.sha256` in `_sha256_file` (`population_label_audit.py:49-54`). `atr` and `retest_depth` are canonical vector keys (`market_ontology.yaml` `vector_key: atr`, `vector_key: retest_depth`), and `finalize` drops NaN canonical columns, so a NaN `atr` or `retest_depth` does not reach the loop on this path. `running_audit_config` matches the packet, including `include_bearish_mirror_diagnostic=True`.

```python
def test_label_one_price_atr_and_sl_first_on_dual_touch():
    import numpy as np
    from bitnet.population_label_audit import _label_one

    highs = np.array([2000.0, 2001.0])
    lows = np.array([1999.0, 1999.5])
    closes = np.array([2000.0, 2000.0])
    # Relative atr 0.001 on close 2000 is price ATR 2. TP 2004 and SL 1998
    # are both beyond the next bar, so the bar is a timeout.
    lab = _label_one(0, highs, lows, closes, 0.001, 2.0, 1.0, 1)
    assert lab is None

    highs2 = np.array([2000.0, 2010.0])
    lows2 = np.array([2000.0, 1990.0])
    closes2 = np.array([2000.0, 2000.0])
    # Price-unit atr 2: both barriers are touched. Contract: loss if SL first.
    lab2 = _label_one(0, highs2, lows2, closes2, 2.0, 2.0, 1.0, 1)
    assert lab2 == 0.0
```

This fails on current code. The first call returns `1.0` because TP is `2000.002`. The second call returns `1.0` because the high is tested before the low. Not executed.

## PACKET C-0069

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/population_label_audit.py:502-504` | A successful S5 row is rendered as `Path(row["path"]).name`. An error row keeps the full path (`:498`). | Every row shows the path `audit_many` stored, so two files with the same basename stay distinct. | Summary rows `data/a/bars.csv` and `data/b/bars.csv`, both without `error`. The markdown table shows `bars.csv` twice. | Low | 92 | Write `row["path"]` in the success row. |
| 2 | `src/bitnet/population_label_audit.py:69-71` and `:480` | When `n_neg == 0` and `n_pos > 0`, `_balance_block` sets `imbalance_ratio_pos_neg` to `float("inf")`. That value sits on S5 inside `files`, and `write_audit_report` passes the whole report to `json.dumps` with default `allow_nan`. | A zero negative count is a JSON null or an omitted ratio, and the file is standard JSON. | One successful file with `n_pos=10`, `n_neg=0`. The writer emits an `Infinity` token. Encoder behaviour was not executed. | Low | 84 | Serialize `inf` as `null` before `json.dumps`, or set `allow_nan=False` and substitute. |

Need to see: none. `get_label_contract` returns a dict of strings, floats, and ints (`label_contracts.py:13-31`), so the nested `label_contract` on S5 is JSON-typed aside from the infinity ratio. `pooled_S5 is None` is rendered through `or {}`.

No High issues.

## PACKET C-0070

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `scripts/research/bitnet_r25_kill_test.py:76-86` | The named caller builds `TrainerConfig` with `epochs`, `lr`, `hidden_dim`, `latent_dim`, `n_residual_blocks`, `seed`, `max_samples`, `holdout_fraction`, and `batch_size` only. `TrainerConfig` is a dataclass whose fields have no defaults (`contract_c_trainer.py:69-86`). `label_contract_id`, `input_dim`, `defaults_profile`, `warmup`, `bar_filter_min_retest_depth`, `bar_filter_id`, and `weight_decay` are required. `load_dataset` reads `cfg.trainer.input_dim` and, on the CSV branch, `label_contract_id`, `warmup`, and `bar_filter_min_retest_depth` (`r25_kill_test.py:170`, `:194-200`). | The CLI starts from `running_trainer_config()` and overrides the knobs it exposes. | `TrainerConfig(epochs=25, lr=1e-2, hidden_dim=16, latent_dim=8, n_residual_blocks=1, seed=42, max_samples=None, holdout_fraction=0.25, batch_size=32)`. Construction raises `TypeError` before `run_r25_kill_test`. Not executed. | High | 95 | Build the CLI config from `running_trainer_config()` and replace only the fields the arguments set. |
| 2 | `src/bitnet/r25_kill_test.py:163-171` and `:191-202` | After a successful import, `CANONICAL_FEATURES` has length 79 and `DEFAULT_INPUT_DIM` is 38 (`defaults.py:36`). The lengths differ, so `feature_names` becomes `f0`..`f37`. On `synthetic=False`, `build_dataset_from_csv` reads those names and stores `0.0` for each missing column (`contract_c_trainer.py:158-168`). | A dimension mismatch raises. The CSV matrix is the canonical columns the net was built to consume. | `synthetic=False`, `input_dim=38`, one CSV that `build_dataset_from_csv` accepts. Every training column is 0. The report's `feature_dim` is 38. Not executed. | Med | 90 | Raise when `len(CANONICAL_FEATURES) != cfg.trainer.input_dim` on the CSV branch. Keep an explicit synthetic name list only for `cfg.synthetic`. |
| 3 | `src/bitnet/r25_kill_test.py:163-168` | Any exception from `features.feature_schema` becomes `f0`..`f{input_dim-1}`. The length check then sees equal lengths and keeps those names. | A failed schema import aborts the kill test. | An import error while `input_dim` is 38 and `synthetic=False`. The CSV path trains on zeros and still writes a report if samples exist. | Med | 84 | Delete the bare `except`. Let the import error propagate. |
| 4 | `src/bitnet/r25_kill_test.py:186-190` | Any `synthetic_signal` other than `"strong"` or `"none"` takes the weak builder and sets `meta["synthetic_signal"] = "weak"`. The field comment lists only those three values (`r25_kill_test.py:75`). | An unknown signal raises. The recorded signal is the signal that was requested. | `R25Config(..., synthetic_signal="STRONG")`. The run uses `build_synthetic_dataset` and the report says `"weak"`. The CLI `choices` tuple does not include this string; a direct `R25Config` does. | Low | 88 | Raise `ValueError` in the `else` branch. |
| 5 | `src/bitnet/r25_kill_test.py:146` | `_build_strong_synthetic` indexes `X[:, 0]`, `X[:, 1]`, and `X[:, 2]` for every width. | `len(feature_names) < 3` raises before the index. | `feature_names=["f0", "f1"]`, `n=20`. `X[:, 2]` raises `IndexError`. Default `input_dim` 38 does not hit this. | Low | 95 | Require `d >= 3` and raise `ValueError` with the width. |

Need to see: none. `running_r25_config` is synthetic, signal `"strong"`, `n_seeds` 3, `synthetic_n` 400, matching the packet via the active tunables. Strong-signal labels sit on dims 0..2, and the ablation zeros the first half of a 38-wide matrix (`:329-330`), which includes those dims. `train_float_net` does not normalize again (`contract_c_trainer.py:450-472`). `_metrics` always returns `accuracy_0.5` and `auc_rank` (`:506-513`). Predictions are sigmoid (`:362`). Kill-test NaN AUC is the branch the comment at `:361-362` marks as "no ranking signal".

```python
def test_r25_cli_trainer_config_has_every_required_field():
    from bitnet.contract_c_trainer import TrainerConfig

    cfg = TrainerConfig(
        epochs=25,
        lr=1e-2,
        hidden_dim=16,
        latent_dim=8,
        n_residual_blocks=1,
        seed=42,
        max_samples=None,
        holdout_fraction=0.25,
        batch_size=32,
    )
    assert cfg.input_dim == 38
    assert cfg.label_contract_id == "BITNET_LABEL_ATR_RACE_BULL_V1"
```

This fails on current code: `TrainerConfig(...)` raises `TypeError` for the missing required fields. Not executed. The CLI builds this same call at `bitnet_r25_kill_test.py:76-86`.

## PACKET C-0071

no findings

Need to see: none. `write_r25_report` (`r25_kill_test.py:450-471`) writes the JSON report, then a stub whose `tests` and status fields are taken from that report. `run_r25_kill_test` does not put the net into the report. Metrics are Python `float`s (`contract_c_trainer.py:487-513`). A NaN AUC is the sentinel the kill-test row stores on purpose. Two calls in the same UTC second with `run_name=None` share a filename; that collision was not treated as a logic defect.

No High issues.

## PACKET C-0073

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/stability_checker.py:133-136` | On the "too few positive splits" reject, `stability_score = n_positive / cls.N_SPLITS` (`N_SPLITS` is 5). Splits with `trade_count < MIN_TRADES_PER_SPLIT` (10) are already removed from `rr_values` (`:110-114`). The pass path uses `n_positive / len(rr_values)` (`:141`). The module text says a split counts toward stability only after 10 trades (`stability_checker.py:24-25`). `stability_score_only` returns this score and drops the bool (`:156-157`). | The reject score uses the same denominator as the pass score: the count of splits that qualified. | Five splits, trade counts `[10, 10, 0, 0, 0]`, `avg_rr` of the two qualified splits `[1.0, 1.0]`. `len(rr_values)` is 2, so the `< 2` return does not run. `n_positive` is 2, which is below `MIN_POSITIVE_SPLITS` 3. The returned score is `2/5 = 0.4`. The qualified splits are both positive (`2/2`). | Med | 88 | `stability_score = n_positive / len(rr_values)` on that reject path. |
| 2 | `src/bitnet/stability_checker.py:90-92` and `:149-157` | When `len(X) < n_splits * MIN_TRADES_PER_SPLIT`, `check` returns `stable=True` and `_BT["stability_small_pass_score"]` (0.5 on the active config), including `X=[]`. The branch comment states that pass. `stability_score_only` returns 0.5 as the consistency score. A zone that passes the std and positive checks can score `consistency * variance_score` below 0.5 (`:141-144`). | The convenience score is a measured consistency, and the small-sample sentinel cannot rank above a measured pass. | `StabilityChecker.stability_score_only([], [], [], candidate)` returns `0.5`. A measured pass with `variance_score` 0.25 and all qualified splits positive returns `0.25`. | Low | 74 | Return the sentinel on a separate channel, or keep `stability_score_only` from treating 0.5 as a higher consistency than a measured pass. |

Need to see: none. `_evaluate_subset` (`zone_cosine_searcher.py:294-329`) indexes `y_rr[i]` and `y_win[i]` in lockstep with `X` and always returns `avg_rr` and `trade_count`. A shorter label list raises `IndexError`. The last chunk keeps the remainder (`stability_checker.py:98-99`). `n_splits=0` is falsy and becomes `cls.N_SPLITS` (`:87`). The only live caller of `check` is `src/bitnet/_smoke_test.py:86`. `stability_score_only` has no repo caller.

No High issues.

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Semantic review of flow packets C-0067, C-0068, C-0069, C-0070, C-0071, C-0073 (read-only).
Decision/Output: High: population-label ATR barrier is close-relative and TP-first; R2.5 CLI builds an incomplete TrainerConfig. Reply printed, not written to disk. No commands run.
Belief Update / ROI / Goal: Goal: keep BitNet research evidence honest before any R3 or label decision. Belief: the audit's S5 balance copies the trainer's close-relative ATR race, so its pos_rate is the implementation's balance. Knowledge ROI: high. Action: do not treat that pos_rate as the written ATR-race contract until the distance is price-unit ATR.
Open Questions: none inside the six packets. Encoder output for Infinity was not executed.
Next Step: none in this turn (no edits).

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
