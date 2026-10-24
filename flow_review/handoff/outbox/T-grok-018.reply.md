I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet file has six reviews. I'll read the source those packets depend on and a prior reply so the format matches.Review is file-read only. Nothing was executed, so the numeric example and the pytest below are unverified. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`. On that config `bitnet_tooling.holdout_min_n` is 5 and `csv_warmup_margin` is 20. Source lines in `contract_c_trainer.py` sit 5 lines below the packet citations. The citations here are the source lines.

## PACKET C-0053

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/composition.py:290-296` | After the length repair, the encoder block always stores `feature_order_hash: ""`. `load_bitlinear_composition` passes that string through (`composition.py:208-211`). `Canonical38Encoder` then does `feature_order_hash or FEATURE_ORDER_HASH` (`encoders.py:94`), so an empty hash becomes the live schema hash. Default `input_dim` is 38 (`defaults.py:36`). The schema file declares `CANONICAL_FEATURE_DIM = 79` (`feature_schema.py:169`), so the default call replaces the live names with `f0`..`f37` and still inherits the live hash at load. | The stored hash is the hash of the names actually written. A synthetic `f0`..`f37` envelope stays distinct from the live canonical order. | `build_synthetic_bitlinear_envelope()` (no arguments), then `load_bitlinear_composition`. Metadata hash becomes the live `FEATURE_ORDER_HASH` while `feature_names` are `f0`..`f37`. The import that would confirm `len(CANONICAL_FEATURES)==79` was not run. | Med | 84 | Write `model_contract.feature_order_hash(names)` into the envelope (`model_contract.py:75-82`, SHA-256 of the ordered names, first 16 hex chars). |

Need to see: none. The length repair is intentional (`tests/test_bitnet_composition.py:228-230`). `_layer` is the nested helper in `build_default_bitlinear_stages` and is fully visible. `random_linear_head` bias of `0.0` matches `heads.py:145`. Multi-head `expected_rr` stays a raw linear output in `MultiHead.forward` (`heads.py:128-129`).

No High issues.

## PACKET C-0055

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/contract_c_trainer.py:423-425` and `:432-434` | Inside each residual block the f1 weights are updated, then `d_u1` is `W_f1_new.T @ d_z2`. The f0 weights are updated, then `d_from_f0` is `W_f0_new.T @ d_z1`. The latent projection does the multiply before its update (`:403-404`). With `weight_decay=0` the upstream gradient is the post-step matrix. | Backprop through a layer uses the weights that produced the forward pass. Apply `W.T @ d_z` first, then the SGD step. | One residual block, every linear weight `[[0.5]]`, biases `0`, `head_W=[[0.5]]`, `x=[0.5]`, `y=0`, `lr=1`, `weight_decay=0`. The f0 step is the one implied by `W_f1` after the f1 step. A pre-update multiply gives a different f0 step. Not executed. | Med | 93 | Compute `d_u1` and `d_from_f0` from the weights copied before `-=`. |

Need to see: none. Forward structure matches `BitLinearResBackbone.forward` (`backbones.py:148-166`): input hardtanh, two hardtanhs per block, hardtanh of `residual + u`, latent hardtanh. Cache indices line up with `[in] + 2*N + [lat]`. Sigmoid MSE gradient `2*(pred-y)*pred*(1-pred)` matches the loss at `:378-381`. Mann-Whitney AUC with half credit on ties matches a rank AUC for 0/1 labels (`:492-500`).

No High issues.

## PACKET C-0056

no findings

Need to see: none. `expected_calibration_error` (`r25_kill_test.py:95-117`) is equal-width ECE on `[0,1]`: half-open bins, last bin closed, empty bins skipped, weight `count/n`. The harness passes holdout only when `len(y_ho)` is non-zero and otherwise records `nan` (`r25_kill_test.py:218`), so the function is not asked to score an empty holdout on that path.

No High issues.

## PACKET C-0057

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/model_bundle.py:81-90` | `weights.bin` is written and hashed only when `weights_bin` is not `None`. `mkdir(exist_ok=True)` leaves any older file in place. A second write with `weights_bin=None` rewrites the seven JSON files and `sha256.txt` and leaves the old `weights.bin` unlisted. | A bundle directory's bytes match `sha256.txt`. Re-export removes a `weights.bin` that this call did not write. | Write a bundle with `weights_bin=b"abc"`, then write the same directory with `weights_bin=None`. `weights.bin` remains and is absent from `sha256.txt`. | Low | 90 | Unlink `weights.bin` when this call does not write it, before hashing. |

Need to see: none. `?.sha256` is `hashlib.sha256` in `_sha256_file` (`model_bundle.py:30-35`) and the CSV fingerprint in the trainer. `float_to_ternary` (`contract_c_trainer.py:139-153`) is per-output-row: threshold `0.5 * mean(abs)`, signs in `{-1,0,+1}`, scale `mean(W/Wt)` on the kept entries, which is the reconstruction `scale[:, None] * Wt` the docstring states. Stage names `in / res{i}_f0 / res{i}_f1 / lat` match the float trunk. `ACTIVATION_ID`, `RESIDUAL_ID`, and `QUANTIZATION_ID` match the strings `BitLinearResBackbone` accepts.

No High issues.

## PACKET C-0058

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/contract_c_trainer.py:222-235` | The barrier is `close ± atr * multiplier`, and `atr` is the pipeline column. That column is `atr_14_raw / close` (`feature_pipeline.py:992-996`). The label contract adds `tp_atr_mult·ATR` to `close` (`label_contracts.py:17-24`, multipliers 2 and 1). A close-relative fraction is added to price. On a same-bar dual touch the loop keeps the TP check first (`:234-238`). | The distance is price-unit ATR, `atr * close` (the pipeline's own price-unit form). A bar whose high and low both reach the barrier is a loss when SL is touched on that bar, matching the contract line "loss if SL first". | `close=2000`, column `atr=0.001` (price ATR = 2), next bar `high=2001`, `low=1999.5`, `retest_depth=0.2`. Code sets TP at `2000.002` and labels `1`. Price-unit TP is `2004`, so this bar is a timeout and is dropped. Not executed. | High | 93 | `atr_px = atr * close`, then `tp = close + atr_px * tp_m` and `sl = close - atr_px * sl_m`. On a bar where both levels are touched, assign `0.0`. |
| 2 | `src/bitnet/contract_c_trainer.py:463-467` and `:726` | Each sample calls `_backward_net`, which steps the weights immediately. `batch_size` only slices the shuffled index. The manifest records that `batch_size` under `"optimizer": "sgd"`. | One SGD step per minibatch of `cfg.batch_size`, and the manifest names that update. | `batch_size=64`, `n=128`, `lr=1e-3`. The epoch takes 128 parameter updates. A minibatch of 64 would take 2. | Med | 92 | Accumulate gradients over the batch, step once, then zero. |
| 3 | `src/bitnet/contract_c_trainer.py:199-213` and `:743` | A missing path or a `FeaturePipeline` exception is logged and skipped. If any later file yields samples, `evaluation_report["pass"]` is `True`. | A requested CSV that is missing or whose pipeline raises fails the export. | `csv_paths=["missing.csv", "good.csv"]` with `good.csv` producing samples. The bundle is written with `"pass": true` and `missing.csv` absent from `csv_sha256`. | Med | 88 | Raise on a missing path and on pipeline failure. |
| 4 | `src/bitnet/contract_c_trainer.py:624-630` | Any exception from `features.feature_schema` becomes `f0`..`f{input_dim-1}` and an empty hash. When that length equals `cfg.input_dim`, the mismatch raise does not run. `_extract_row_vector` then stores `0.0` for every missing name (`:158-168`). | A failed schema import aborts the export. | An import error while `input_dim` is 38. Training rows are all zeros, labels still come from OHLC, and the bundle is written. | Med | 82 | Drop the bare `except`. Let the import error propagate. |
| 5 | `src/bitnet/contract_c_trainer.py:668-673` and `:722` | The split is a prefix of concatenated file order. `FeaturePipeline.run` (`feature_pipeline.py:1600-1638`) does not sort. The manifest calls the split `time_ordered_prefix_train`. | The prefix is the earlier timestamps. A decreasing timestamp column is refused or sorted before the cut. | A two-row file with timestamps `2026-02-01` then `2026-01-01`, `holdout_fraction=0.5`, `n>5` after padding. The holdout row is the January bar. | Med | 74 | Sort each file by `timestamp` and refuse a non-increasing series. |
| 6 | `src/bitnet/contract_c_trainer.py:670-678` and `:743` | `n_hold = n` when `holdout_fraction >= 1` and `n > holdout_min_n` (5 on the active config). `n_train` is 0. `X_tr.mean(axis=0)` on a length-0 axis is NaN, `NaN < 1e-8` stays false, and the report is still `"pass": true`. | `holdout_fraction` in `(0, 1)` is required before the split. An empty train set raises. | `holdout_fraction=1.0`, `n=10`. The envelope mean and std are NaN and `evaluation_report["pass"]` is `True`. Numpy's empty-mean warning was not executed. | Low | 80 | Reject `holdout_fraction` outside `(0, 1)` and reject `n_train == 0`. |

Need to see: none. Default `running_trainer_config().input_dim` is 38, and a live name list of the declared width 79 raises at `:648-649` before the label loop. The barrier bug is on `build_dataset_from_csv` once `input_dim` matches the name list, which is the path that actually trains. The same `close + atr * tp_m` expression is in `src/bitnet/population_label_audit.py:97`, outside this packet. `finalize` drops rows and resets the index (`feature_pipeline.py:1482`); high, low, and close are then taken from that same frame, so they stay aligned with each other.

```python
def test_relative_atr_column_is_not_a_price_barrier(tmp_path, monkeypatch):
    import pandas as pd
    import features.feature_pipeline as fp
    from bitnet.contract_c_trainer import build_dataset_from_csv

    class _Pipe:
        def __init__(self, df):
            pass
        def run(self):
            n = 40
            high = [2000.0] * n
            low = [1999.0] * n
            close = [2000.0] * n
            high[1] = 2001.0
            low[1] = 1999.5
            close[1] = 2000.5
            retest = [0.0] * n
            retest[0] = 0.2
            frame = pd.DataFrame({
                "high": high, "low": low, "close": close,
                "atr": [0.001] * n, "retest_depth": retest, "f0": [0.0] * n,
            })
            return frame, None

    monkeypatch.setattr(fp, "FeaturePipeline", _Pipe)
    csv = tmp_path / "bars.csv"
    pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=40, freq="15min"),
        "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0,
    }).to_csv(csv, index=False)
    try:
        build_dataset_from_csv(
            [str(csv)],
            feature_names=["f0"],
            label_contract={"tp_atr_mult": 2.0, "sl_atr_mult": 1.0, "max_fwd": 1},
            warmup=0,
            bar_filter_min_retest_depth=0.05,
        )
        raised = False
    except ValueError as exc:
        raised = "Empty dataset" in str(exc)
    assert raised
```

This fails on current code: the row is kept with label `1.0`, so no `ValueError` is raised. A price-unit barrier of `2 * 0.001 * 2000 = 4` leaves the next high at `2001` short of `2004`, the row is dropped, and the dataset is empty. Not executed. Active `csv_warmup_margin` is 20, and 40 rows clear `warmup + max_fwd + margin`.

## PACKET C-0059

no findings

Need to see: none. `Legacy6Encoder.encode` (`encoders.py:52-62`) fail-fasts with `KeyError` on a missing key and rejects NaN and infinities through `_require_finite` (`encoders.py:24-29`). Both branches of the `double_sweep` test call that same helper. `EncodedTensor` is constructed with `dim=len(data)` and `feature_order_hash=""`, which matches `feature_order_hash()` at `encoders.py:49-50`. The packet's call graph lists no repo caller.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
