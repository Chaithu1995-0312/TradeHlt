I'll read the handoff and follow it with file reads and search only — no edits and no commands.The batch has six packets (C-0060 through C-0064 and C-0066). I’ll read the cited source and the BitNet contract so each finding is grounded, and leave anything I can’t check without running marked unverified.Review is file-read only. Nothing was executed, so every example and pytest below is unverified. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`. On that file `use_bitnet` is false and `bitnet_main_threshold` is 0.55. Packet line numbers for `forward_tester.py` are 5 lines below the source. The citations here are the source lines.

## PACKET C-0060

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/encoders.py:120-122` | `_require_finite` runs on the raw feature, then a std that is not exactly `0.0` is used as the divisor. NaN is not equal to `0.0`, so a NaN std produces a NaN output. A negative std flips the sign. The finite check is not repeated on the result. | Mean and std are finite, and std is `> 0`, before any value is appended. A non-finite result raises. | `Canonical38Encoder(["a"], mean=[0.0], std=[float("nan")]).encode({"a": 1.0})` returns `data=[nan]` and does not raise. `std=[-1.0]` returns `[-1.0]` for input `1.0`. Not executed. | Med | 86 | In `__init__`, reject non-finite mean/std and `std <= 0` except an explicit zero-std policy. Run `_require_finite` again on the scaled value. |
| 2 | `src/bitnet/encoders.py:120` | Normalization runs only when both `self._mean` and `self._std` are set. One of them set and the other `None` leaves the raw value in the tensor. `__init__` (`encoders.py:95-100`) accepts that pair. | A half-specified normalizer raises. Both absent stays raw. Both present z-scores. | `Canonical38Encoder(["a"], mean=[0.0], std=None).encode({"a": 5.0})` returns `data=[5.0]`. Not executed. | Med | 78 | If exactly one of mean/std is set, raise in `__init__`. |

Need to see: none. `EncodedTensor` (`runtime_types.py:21-28`) stores `data` and `dim` with no check that they match. `encode` sets `dim=len(data)`. The inferred edge to `encode_vector` is not in the source. `encode` and `encode_vector` use the same scale formula. `std == 0.0` replaced by `1.0` is an explicit guard. A constant training column stays `0` when `v == mean`. `CrtGateAdapter.adapt` (`adapters.py:44-48`) raises on NaN confidence, so this NaN tensor does not become a CRT-gate pass by itself.

No High issues.

## PACKET C-0061

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/forward_tester.py:129-139` | Status falls through to `"passed"` when every comparison is false. `NaN <= 0` is false, `NaN < x` is false, and `inf < inf` is false. `_evaluate_subset` (`zone_cosine_searcher.py:328`) returns `avg_rr` of NaN or Inf when a matched label is non-finite and `trade_count >= 1`. `filter_passed` (`forward_tester.py:187-191`) then keeps that zone. Retention is forced to `0.0` when `train avg_rr > 0` is false, including NaN. | A non-finite train or test `avg_rr` is not `"passed"`. | 80 rows, `X=[[0.0]]*80`, zone `mu={"f":0.0}`, `sigma={"f":1.0}`, `weights={"f":1.0}`, `threshold=0.0`, `y_rr[0]=nan`, the other labels `1.0`, `y_win` all `1`, `train_split=0.70`. Train has 56 matches and test 24, both above `MIN_TEST_TRADES` (20). Train `avg_rr` is NaN. Status is `"passed"`. Not executed. | High | 90 | If `avg_rr` is not finite, set a non-pass status before the retention and the `"passed"` branch. |
| 2 | `src/bitnet/forward_tester.py:132-133` and `:162-165` | `"train_not_profitable"` is stored on the row and is not added to any counter. The printed summary is only passed, degraded, and insufficient. | The printed counts include every status the function returns. | One zone, test `trade_count=30`, train `avg_rr=-1`, test `avg_rr=2`. The row status is `"train_not_profitable"`. The print is `0 passed | 0 degraded | 0 insufficient data`. Not executed. | Low | 93 | Count that status and print it. |
| 3 | `src/bitnet/forward_tester.py:77-81` | The cut uses `len(X)` only. `y_rr` and `y_win` are sliced on their own. `_evaluate_subset` (`zone_cosine_searcher.py:321-322`) then indexes labels with the feature-row index. | `len(X) == len(y_rr) == len(y_win)` is required before the split. | `len(X)=10`, `len(y_rr)=2`, a match at row 2. `y_rr[2]` raises `IndexError` after earlier matches were already appended. The error is not silent. Not executed. | Low | 88 | Raise in `split` when the three lengths differ. |
| 4 | `src/bitnet/forward_tester.py:13` and `:130` | The module text says the flag is `"insufficient_data"`. The status string is `"insufficient_test_data"`. | One token, in the docstring and the return value. | A caller that keeps rows whose status equals the documented token drops every insufficient zone. | Low | 95 | Make the docstring say `"insufficient_test_data"`. |

Need to see: none. `__init__` (`forward_tester.py:57-60`) rejects `train_split` outside `bitnet_tooling.train_split_min/max` (`0.5` and `0.9` on `v2_multi_2026_04.json:311-312`, same keys on the active file's `bitnet_tooling` block were not re-read). `filter_passed` is a `@staticmethod` (`forward_tester.py:170`). The packet snippet starts at the `def`. `DEGRADATION_THRESHOLD` is `0.60` and the `<` test matches the class docstring's `>=` pass rule (`forward_tester.py:50-54`). `?.validate[7]` is call-graph residue. This module is not the `use_bitnet` score gate.

```python
def test_non_finite_avg_rr_is_not_passed():
    from bitnet.forward_tester import ForwardTester
    from bitnet.zone_cosine_searcher import ZoneCandidate, ZoneResult

    n = 80
    X = [[0.0] for _ in range(n)]
    y_rr = [1.0] * n
    y_rr[0] = float("nan")
    y_win = [1] * n
    zone = ZoneResult(
        ZoneCandidate({"f": 0.0}, {"f": 1.0}, {"f": 1.0}, threshold=0.0),
        {},
    )
    rows = ForwardTester(train_split=0.70).validate([zone], X, y_rr, y_win)
    assert rows[0]["status"] != "passed"
```

## PACKET C-0062

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/heads.py:89-97` | The confidence head is checked against `latent_dim` (`heads.py:40-43`) and against out-dim 1 (`heads.py:26-27`). `win_probability`, `expected_rr`, and `embedding` are stored with no width check. | Each optional head has `len(weight[0]) == latent_dim`. Scalar heads have `len(weight) == 1` and `len(bias) == 1`. | `latent_dim=4`, `win_probability.weight=[[1.0, 2.0]]`, `bias=[0.0]`. `from_envelope` returns. `MultiHead.forward` then scores that head. The partial dot is in packet C-0064. Not executed. | Med | 88 | Apply the confidence width check to every head before `cls(...)`. |
| 2 | `src/bitnet/heads.py:97` | Embedding bias uses `.get("bias")`, so a missing bias is `None`. Win and expected-RR use `["bias"]` and raise `KeyError` when the key is absent. | A missing bias is either required for every head or optional for every head. | `{"embedding": {"weight": [[1.0, 0.0]]}}` with `latent_dim=2` loads. The same shape under `win_probability` raises `KeyError`. Not executed. | Low | 90 | Require `bias` for embedding, or document `None` as the no-bias embedding. |

Need to see: none. `dense_linear` (`layers.py:25-37`) accepts `bias is None` and adds `bias[i]` otherwise. `ConfidenceSigmoidHead.__init__` stores the weight by reference and does not check bias length. An empty bias raises later inside `dense_linear`, not here. `if weight else 0` is unreachable after `len(weight) == 1`.

No High issues.

## PACKET C-0063

no findings

Need to see: none. `sigmoid` (`layers.py:16-22`) is the stable scalar form: `x >= 0` uses `exp(-x)`, `x < 0` uses `exp(x)`. `Latent.as_list` returns `list(self.data)` (`runtime_types.py:36-37`). Both backbone constructors set `dim=len(data)` (`backbones.py:46` and `:166`). This head checks `latent.dim == self._in`, and `self._in` is `len(weight[0])`, so the confidence dot is the full row on that path. `HeadOutputs` leaves win, expected RR, and embedding as `None` (`runtime_types.py:41-46`). A NaN logit stays NaN through `sigmoid`. `CrtGateAdapter` raises on that confidence (`adapters.py:47-48`). `ResearchAdapter` (`adapters.py:93-99`) does not. That publish path is outside this function.

No High issues.

## PACKET C-0064

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/heads.py:126-131` | Optional heads call `dense_linear` with no check that each weight row has length `len(x)`. `dense_linear` (`layers.py:33`) sums `zip(x, row)`, which stops at the shorter side. Win and expected RR then keep `[0]` only, so extra output rows are dropped. The confidence head has already checked its own width. | A row whose length is not the latent length raises. A scalar head whose out-dim is not 1 raises. | Latent `data=[1,0,0,0]`, `dim=4`. Win weight `[[1.0, 0.0]]`, bias `[0.0]`. The dot is `1*1 + 0*0` and the last two latent units are ignored. `sigmoid` of that value is returned as `win_probability`. Not executed. | Med | 90 | Before each call, require `len(row) == len(x)` for every row and `len(weight) == 1` for win and expected RR. |

Need to see: none. Expected RR stays a raw linear output (`heads.py:128-129`). That matches a reward multiple, which is not a probability. Confidence is taken from `ConfidenceSigmoidHead.forward`. Embedding keeps the full `dense_linear` vector. `bias is None` is a defined no-bias path inside `dense_linear`. The packet's "called from none" does not match `BitNetComposition.predict` (`composition.py:109`), which calls `heads.forward`.

No High issues.

## PACKET C-0066

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/composition.py:185-187` | `envelope.get("heads") or {random confidence}` treats `{}` and `None` as missing and installs `random_linear_head(latent_dim, seed=0)`. `validate_model_bundle` only checks `"heads" in envelope` (`model_bundle.py:110-111`), so a present empty or null heads value passes CONTRACT-C and then becomes untrained weights. The confidence-only branch then wraps that head in `CrtGateAdapter`. | A bundle with no usable confidence head raises. `random_linear_head` stays a test helper. | Envelope from `build_synthetic_bitlinear_envelope()` with `heads` set to `{}`. `load_bitlinear_composition` returns a composition. Not executed. | High | 93 | If `heads` is missing, empty, or has no `confidence` weight, raise. Do not substitute a random head. |
| 2 | `src/bitnet/model_bundle.py:128-146` | Hash checks run only for lines that split into at least two tokens. An empty `sha256.txt`, or one that lists `metadata.json` and not `envelope.json`, leaves `expected` without the files that are then parsed. Those files are only required to exist (`model_bundle.py:123-125`). The function returns the envelope. | Every required file except `sha256.txt` is in the manifest and matches its digest. A line that does not parse raises. | Directory with all `REQUIRED_FILES` (`model_bundle.py:13-22`), valid CONTRACT-C JSON, and `sha256.txt` equal to `"\n"`. `validate_model_bundle` returns the envelope. Not executed. | High | 95 | After the parse, require `set(REQUIRED_FILES) - {"sha256.txt"} <= set(expected)`. Reject short lines. |
| 3 | `src/bitnet/model_bundle.py:142-146` and `src/bitnet/composition.py:240-245` | The label file's `label_contract_id` and `economic_authority` are required (`model_bundle.py:99-102`), then discarded because validate returns only the envelope. The composition reads `envelope.metadata`, and a missing metadata value becomes `""`. `feature_schema.json`'s `train_feature_identities` is required non-empty and is not compared to `encoder.feature_names`. | The loaded `label_contract_id`, `economic_authority`, and feature identities are the values just validated. | `label_contract.json` has `economic_authority="DIAGNOSTIC_ONLY"`. `envelope.metadata.economic_authority` is `"PRODUCTION"`. Validate succeeds. `ModelMetadata.economic_authority` is `"PRODUCTION"`. Not executed. | Med | 90 | Pass the validated label and schema into the loader and reject a mismatch. |
| 4 | `src/bitnet/composition.py:203-211` and `src/bitnet/encoders.py:90-94` | `feature_names` is optional. `None` selects `CANONICAL_FEATURES`. An empty `feature_order_hash` becomes `FEATURE_ORDER_HASH` even when the names are not that order. The dim check (`composition.py:213-216`) only compares lengths. `schema_version` missing becomes `"bitnet_cpp_v1"` (`composition.py:218`). | Omitted names or an empty hash raise when they are not the live canonical pair. Missing `schema_version` raises. | `feature_names=["z","a"]`, `feature_order_hash=""`, backbone `input_dim=2`. The tensor hash is the live canonical hash and the data order is `z`, `a`. Not executed. `CANONICAL_FEATURE_DIM` is declared `79` (`feature_schema.py:169`). `len(CANONICAL_FEATURES)` was not executed. | Med | 84 | Require `feature_names`. If the hash is empty, set it from those names. Require `schema_version`. |
| 5 | `src/bitnet/encoders.py:69-71` | The class text says the live schema is 48-dim/v6.0. `SCHEMA_VERSION` is `"9.0"` and `CANONICAL_FEATURE_DIM` is `79` (`feature_schema.py:335` and `:169`). `__init__` binds the live list when names are omitted. | The docstring names the declared live width, or it stops naming a width. | A reader treats the default encoder as 38 or 48 features. The default list is the live canonical list. | Low | 88 | Replace the "currently 48-dim/v6.0" clause with the live schema constant. |

Need to see: none. `BitLinearResBackbone.from_envelope` rejects any id other than `BB_BITLINEAR_RES_ID` (`backbones.py:115-117`), and `backbone.id()` returns that constant, so the hardcoded metadata id matches the object. The same is true for `ENC_CANONICAL38_ID` and the heads id chosen in the if/else. `apply_crt_aliases=False` matches the composition docstring (`composition.py:6`). `weights.bin` is not read on this path. `require` (`strict_config.py:92-108`) raises when the key is absent and still returns an empty string when the key is present, which is what triggers the hash fallback.

```python
def test_empty_heads_do_not_become_a_random_confidence_head():
    import pytest
    from bitnet.composition import (
        build_synthetic_bitlinear_envelope,
        load_bitlinear_composition,
    )

    env = build_synthetic_bitlinear_envelope(input_dim=4, hidden_dim=4, latent_dim=2, n_residual_blocks=0)
    env["heads"] = {}
    with pytest.raises(ValueError):
        load_bitlinear_composition(env)


def test_validate_rejects_a_bundle_whose_sha256_omits_envelope(tmp_path):
    import json
    from bitnet.model_bundle import validate_model_bundle

    envelope = {
        "backbone": {
            "id": "bb", "input_dim": 1, "hidden_dim": 1, "latent_dim": 1,
            "n_residual_blocks": 0, "stages": [],
        },
        "heads": {"confidence": {"weight": [[0.0]], "bias": [0.0]}},
    }
    files = {
        "envelope.json": envelope,
        "metadata.json": {},
        "feature_schema.json": {"train_feature_identities": [{"name": "a"}]},
        "label_contract.json": {
            "label_contract_id": "L",
            "economic_authority": "DIAGNOSTIC_ONLY",
        },
        "metrics.json": {},
        "training_manifest.json": {},
        "evaluation_report.json": {},
    }
    for name, obj in files.items():
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    (tmp_path / "sha256.txt").write_text("\n", encoding="utf-8")
    try:
        validate_model_bundle(tmp_path)
    except ValueError:
        return
    raise AssertionError("validate_model_bundle accepted an empty sha256.txt")
```

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
