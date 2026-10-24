I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file continues past the first six reviews. I'll read the rest before judging any of them.The batch is six BitNet packets. I'll read the functions and the contracts they depend on before judging any difference as a defect.Review is file-read only. Nothing was executed, so numeric results below are unverified. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`. On that config `use_bitnet` is false (`configs/production/v2_htfcrt_2026_08.json:771`).

## PACKET C-0039

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/adapters.py:117-118` and `:128-141` | `IdentityAdapter` builds a `CrtGateAdapter` and returns that adapter's `Prediction` with `adapter_id` swapped to `AD_IDENTITY_ID`. `CrtGateAdapter.adapt` (`adapters.py:44-60`) keeps only `heads["confidence"]`, drops `win_probability`, `expected_rr`, `embedding`, and `extras`, and clamps confidence into `[0, 1]`. `+inf` fails `c != c`, passes `c > 1`, and `min(1.0, inf)` stores `1.0`. The frozen spec calls `ad_identity_v1` a harness pass-through (`docs/implementation_plan/bitnet-cpp-specification-v1-2026-07-21.md:594`). The class docstring narrows that to "same as CRT gate for scalar confidence". | `adapt` copies confidence, optional win / RR / embedding / extras, and diagnostics from `HeadOutputs` onto `Prediction`, and stamps `adapter_id`. Finite out-of-range confidence stays visible to the harness. | `HeadOutputs(confidence=0.8, win_probability=0.25, expected_rr=1.5, embedding=[0.5])`. Returned `heads` is `{"confidence": 0.8}` and `embedding` is `None`. `confidence=float("inf")` becomes `1.0`. The inf clamp was not executed. | High | 84 | Map `HeadOutputs` straight into `Prediction`. Leave range checks on `CrtGateAdapter`. |

Need to see: none. Resolved by read: `Prediction` (`runtime_types.py:49-61`) has exactly the fields the rebuild copies. `?.adapt` is `CrtGateAdapter.adapt`. `context` is forwarded and the inner adapter ignores it. F-055 is not in this packet's KNOWN list and is not restated.

```python
def test_identity_adapter_keeps_non_confidence_heads():
    from bitnet.adapters import IdentityAdapter
    from bitnet.runtime_types import HeadOutputs
    ad = IdentityAdapter(schema_version="s", feature_dim=6, feature_order_hash="h")
    pred = ad.adapt(HeadOutputs(
        confidence=0.8, win_probability=0.25, expected_rr=1.5, embedding=[0.5],
    ))
    assert pred.heads["win_probability"] == 0.25
    assert pred.heads["expected_rr"] == 1.5
    assert list(pred.embedding) == [0.5]
```

This fails on current code (`embedding` is `None`, and `win_probability` is absent). Not executed.

## PACKET C-0040

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/backbones.py:118-132` | `from_envelope` reads `id`, dims, `stages`, `layernorm`, `residual`, `activation`, and `quantization`. It never reads the envelope `bias` flag. `parse_bitlinear_layer` (`layers.py:88-89`) still adds a per-stage `bias` vector. `build_default_backbone_envelope` writes both (`backbones.py:226` and `:195-196`). | A declared `bias: false` agrees with the stages: the loader rejects stage bias vectors, or the forward adds none. | `{"bias": false, "stages": [..., {"W_ternary": [[1.0]], "scale": [1.0], "bias": [10.0]}]}` plus the other required keys. The stage bias of `10` is added. | Low | 66 | If `bias` is false, reject stages that carry a bias vector. |

Need to see: none. Resolved by read: `cls` is `BitLinearResBackbone.__init__`. `?.as_list` and `Latent` are unused on this path. JSON `false` stays false under `bool(...)`. A string `"false"` becomes `True` and `__init__` then raises `layernorm=true`; the builder writes a JSON bool (`backbones.py:224`). Stage-shape enforcement is in `__init__` and is reviewed as C-0041. `LegacyMLPBackbone.id` returns `BB_LEGACY_MLP_ID` (`backbones.py:36-37`).

No High issues.

## PACKET C-0041

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/backbones.py:99-111` | After checking `len(stages) == 1 + 2*N_res + 1`, shape checks cover stage 0 `(H, Din)` and the last stage `(L, H)` only. Residual stages are parsed and ternary-checked, and their `(H, H)` shape is never compared. Spec v1.2.1 says the loader rejects stage shapes that differ from declared `H` / `L` / `N_res` (`bitnet-cpp-specification-v1-2026-07-21.md:968` and `:1046-1047`). | Every residual stage is `(hidden_dim, hidden_dim)`. Any other shape raises `ValueError` in `__init__`. | `N_res=1`, `H=1`, `Din=1`, `L=1`. Stage 0 and the latent stage are `(1, 1)`. Stage 1 is `(2, 1)` (`[[1.0], [1.0]]`). `__init__` returns. | High | 92 | After `parse_bitlinear_layer`, require each residual pair to be `(H, H)`, with every row the same width. |
| 2 | `src/bitnet/backbones.py:101` and `src/bitnet/layers.py:91-98` | Column count is `len(W[0])` and, in `__init__`, `len(W0[0])` / `len(Wl[0])`. Later rows are unchecked. An empty matrix skips the column check because of `W0 and`. `dense_linear` then `zip`s each row (`layers.py:33`). | Every row has the declared width. A ragged or empty matrix raises in `parse_bitlinear_layer`. | `H=2`, `Din=3`, `W_ternary=[[1, 0, 0], [1, 0]]`, `scale=[1, 1]`. The second row is shorter. `__init__` returns. | Med | 90 | Require `all(len(row) == in_dim for row in W)` and reject an empty matrix when the declared dim is non-zero. |
| 3 | `src/bitnet/layers.py:80-83` and `:60-70` | The `weights` path maps `2*v - 1` and then runs `validate_ternary`. A binary `0.5` becomes `0.0`, which is in `{-1, 0, +1}`, so the layer loads. The comment says the source is binary `{0, 1}`. | A `weights` value outside `{0, 1}` raises before the map. | `{"weights": [[0.5, 1]], "scale": [1.0]}`. Stored `W` is `[[0.0, 1.0]]`. | Med | 93 | Reject raw values outside `{0, 1}` (with the same 1e-6 band), then map. |
| 4 | `src/bitnet/layers.py:65-70` | Values within `1e-6` of `-1`, `0`, or `+1` are accepted and left unchanged. `forward` multiplies those raw entries. | Tolerance accepts the load, and the stored entry is the snapped ternary value. | `W_ternary=[[1e-7]]`, `scale=[1.0]`. The weight stays `1e-7`. | Low | 88 | Snap to `-1`, `0`, or `+1` inside the band. |

Need to see: none. `validate_ternary` raises on NaN because every NaN comparison is false and control falls through to `ValueError`. That comparison was not executed. `W_ternary` is returned as the same list object (`layers.py:79`), so a later in-place edit of the envelope edits the loaded weights.

```python
def test_residual_stage_shape_must_match_hidden_dim():
    from bitnet.backbones import BitLinearResBackbone
    def stage(w, s):
        return {"W_ternary": w, "scale": s}
    with __import__("pytest").raises(ValueError):
        BitLinearResBackbone(
            input_dim=1, hidden_dim=1, latent_dim=1, n_residual_blocks=1,
            stages=[
                stage([[1.0]], [1.0]),
                stage([[1.0], [1.0]], [1.0, 1.0]),
                stage([[1.0]], [1.0]),
                stage([[1.0]], [1.0]),
            ],
        )
```

This fails on current code (`__init__` returns). Not executed.

## PACKET C-0042

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/backbones.py:142-147` and `:161`; `src/bitnet/layers.py:33` | `forward` raises when `encoded.dim != input_dim`, then dots `encoded.as_list()`. `EncodedTensor` (`runtime_types.py:21-28`) does not tie `dim` to `len(data)`. `dense_linear` and the residual add both `zip`, so the shorter side wins and a `Latent` is returned. `latent.dim` is `len(z)`, which still matches the last stage's row count. | A buffer whose length differs from `encoded.dim`, or a stage whose width differs from the vector just produced, raises `ValueError` before a latent is returned. | `input_dim=4` and `EncodedTensor(data=[0.0, 0.0], dim=4)` into a backbone built by `build_default_backbone_envelope(..., input_dim=4, n_residual_blocks=0)`. `forward` returns a `Latent`. In-repo encoders set `dim=len(data)` (`encoders.py:62` and `:126`), so this input is a direct constructor call. | High | 90 | Reject `len(encoded.as_list()) != encoded.dim` and `len(row) != len(x)` before the dot. Reject the residual add when the two vectors differ in length. |

The legal residual matches the spec one-pager: `F = bitlinear → clip → bitlinear → clip`, then `clip(h + F)` (`backbones.py:159-161`). `clip_m1_p1` is `max(-1, min(1, v))` (`layers.py:12-13`). `bitlinear` applies scale and then bias (`layers.py:50-55`), matching its docstring. No separate formula miss on a rectangular, length-matched input.

Need to see: none. `?.as_list` is `EncodedTensor.as_list`. `Latent` is `runtime_types.Latent`.

```python
def test_forward_rejects_buffer_shorter_than_declared_dim():
    from bitnet.backbones import BitLinearResBackbone, build_default_backbone_envelope
    from bitnet.runtime_types import EncodedTensor
    env = build_default_backbone_envelope(
        input_dim=4, hidden_dim=4, latent_dim=2, n_residual_blocks=0, seed=0,
    )
    bb = BitLinearResBackbone.from_envelope(env)
    with __import__("pytest").raises(ValueError):
        bb.forward(EncodedTensor(data=[0.0, 0.0], dim=4))
```

This fails on current code (`forward` returns). Not executed.

## PACKET C-0043

F-055 is already recorded and is not restated.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/bitnet_inference.py:230-234` and `:302-307` | Export models return `tanh` in `(-1, 1)` (`:280-281`). Legacy models (`_export_schema` false) return `_sigmoid`, which lies in `(0, 1)`. `predict`'s docstring (`:194-197`) states one range, `(-1, 1)`, with bearish below `-0.5`. `backtest_v2.py:5239-5242` uses that signed cut (`toy_signal_threshold` `0.5` at `v2_htfcrt_2026_08.json:47`) and sets confidence to `abs(score)`. | Both branches return a signed score in `(-1, 1)`, so `score < -0.5` is reachable on the legacy file. | Legacy net with `out_b=[-50]` and zero weights. `predict` on six zeros returns `sigmoid(-50)`, about `0`. The signed rule treats that as neutral. The sigmoid value was not executed. | High | 88 | Map the legacy logit with `tanh`, or document and branch the caller on schema. The else-comment preserves the old API; the docstring and `backtest_v2` still require a signed score. |
| 2 | `src/bitnet/bitnet_inference.py:224-228` | The guard is `np.isnan(x).any()`. `+inf` passes. Export `tanh(+inf)` and the legacy clip both saturate high. The signed caller reads that as signal `+1` and confidence about `1`. | Non-finite input raises `ValueError`, same as NaN. | Export model, `x = np.full(input_dim, np.inf)`. `predict` returns a value near `+1`. `np.tanh(+inf)` was not executed. | High | 86 | Raise when `not np.isfinite(x).all()`. |
| 3 | `src/bitnet/bitnet_inference.py:276-281` | The last layer keeps `z[0]` and applies `tanh`. Further outputs are dropped with no error. The docstring calls that output a scalar. | The last layer has one output, or a wider output raises. | Last layer `weights` shape `(2, H)` and `scale` length 2. The score is `tanh` of unit 0. | Med | 84 | Require `z.shape == (1,)` before `z[0]`. |
| 4 | `src/bitnet/bitnet_inference.py:292-294` | `_linear` dots with `zip` and pairs rows to bias with `zip`. A short row drops inputs. A short bias drops neurons. `forward` is the legacy body of `predict`. | Unequal `x`, row, and bias lengths raise before the dot. | `layer1_w` rows of length 2 and a 6-vector that passed `input_dim == 6`. The last four inputs are omitted. | Med | 87 | Require equal lengths in `_linear`. |
| 5 | `src/bitnet/bitnet_inference.py:299-300` | `_sigmoid` is `1 / (1 + math.exp(-x))`. A large negative logit raises `OverflowError`. `layers.sigmoid` (`layers.py:16-22`) branches on the sign. | A finite logit returns a value in `(0, 1)`. | Legacy `out_b=[-1000]` and zero weights. `math.exp(1000)` raises. Not executed. | Low | 80 | Call the stable sigmoid. |
| 6 | `src/bitnet/bitnet_inference.py:184-188` and `:207` | The docstring and the packet spec say a `(24,)` vector. The check is `x.shape == (self.input_dim,)`. `model.json` is `legacy_6input`. `model_export_format.json` declares `input_dim` 35. | The docstring names `self.input_dim`. | A 24-vector into `model_export_format.json` raises `ValueError` for shape `(35,)`. The file's first-row width was not fully counted. | Low | 85 | Replace `(24,)` with the model dimension. |

Need to see: none. Resolved by read: export weights in `scripts/export/export_bitnet_model.py:20` are `{0, 1}`, and `2*W-1` matches that file's contract. `emit_integrity_event` is specified to swallow write failures (`integrity_events.py:15` and `:88-96`); the following `raise` in `predict` still runs. NaN raises and does not emit an integrity event (`:224-228`). F-004's `0.55` gate calls `bitnet_score` (`crt_engine_v2.py:2395-2397`), which returns composition confidence in `[0, 1]` (`bitnet_inference.py:325-339`), a different function from `predict`.

```python
def test_legacy_predict_can_be_bearish(tmp_path):
    import json
    from bitnet.bitnet_inference import BitNetModel
    model = {
        "schema": "legacy_6input",
        "layer1_w": [[0.0] * 6, [0.0] * 6], "layer1_b": [0.0, 0.0],
        "layer2_w": [[0.0, 0.0]], "layer2_b": [0.0],
        "out_w": [[0.0]], "out_b": [-50.0],
    }
    path = tmp_path / "m.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    score = BitNetModel(str(path)).predict([0.0] * 6)
    assert score < -0.5
```

This fails on current code: the return is `sigmoid(-50)`, which is above `-0.5`. Not executed.

## PACKET C-0044

F-055 is already recorded and is not restated. `_get_bitnet` (`bitnet_inference.py:318-322`) only constructs `BitNetModel()` and has no other caller in the repo.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/model_contract.py:209-217` | A legacy file with `input_dim` uses that integer. Otherwise, presence of `layer1_w` sets `feature_dim` to `6` and does not read the row width. The contract says a declared dim that disagrees with an inferable shape raises `RuntimeError` (`model_contract.py:12-13`). For `legacy_6input`, `BitNetModel.__init__` skips the export layer check (`bitnet_inference.py:155`, `_export_schema` is false). `predict` then accepts a 6-vector and `_linear` zips it. | `len(layer1_w[0]) == feature_dim`, and every row shares that width, or load raises `RuntimeError`. | `{"schema": "legacy_6input", "layer1_w": [[0.0, 0.0]], "layer1_b": [0.0], ...}`. `feature_dim` is `6`. `model.json`'s first `layer1_w` row is width 6 (`model.json:15-21`); this example is a different file. | High | 90 | Set `dim` from the row width and raise when it disagrees with a declared `input_dim` or with `6`. |
| 2 | `src/bitnet/bitnet_inference.py:127-132` | The hash check runs only when `feature_dim == CANONICAL_FEATURE_DIM`, `_CANONICAL_FOH` is truthy, and `feature_order_hash` is non-empty. An empty hash skips it. `CANONICAL_FEATURE_DIM` is the literal `79` (`feature_schema.py:169`). The import-time length assert was not run. | A `bitnet_v3` model at the live dim with a missing hash fails at load. | `{"schema_version": "bitnet_v3", "feature_dim": 79, "feature_order_hash": "", "layers": [{"weights": [[0]*79], "scale": [1.0]}]}`. `__init__` returns. | Med | 80 | Raise when `is_canonical_v3` and the live dim is set and the hash is empty. The docstring mentions mismatches; an empty hash is a separate hole. |
| 3 | `src/bitnet/bitnet_inference.py:130` and `:64-67` | `_CANONICAL_FOH` is `""` when importing `FEATURE_ORDER_HASH` raises any `Exception`. The hash comparison is then skipped for every model. | A failed runtime-hash import fails the load of a canonical v3 model. | Break the `features.feature_schema` import. A v3 file whose hash differs from the runtime order still constructs. | Med | 78 | On import failure set a sentinel that `__init__` treats as fail-closed for `bitnet_v3`. |
| 4 | `src/bitnet/bitnet_inference.py:157-161` | If `in` is present, that integer is the layer width. If weights are missing or the first row is empty, `layer_in` is set to `self.feature_dim`, and the mismatch check passes. `predict` later indexes `layer["weights"]`. | Load raises when the first layer has no rectangular weight matrix, and a present `in` that disagrees with `len(weights[0])` raises. | `bitnet_v3`, `feature_dim` 79, `feature_order_hash` `""`, `layers: [{"name": "fc1"}]`. `__init__` returns. `predict` then raises `KeyError`. | Med | 86 | Require a rectangular `weights` matrix and compare it to `feature_dim`. |
| 5 | `src/bitnet/model_contract.py:137-141` | Any exception importing `emit_integrity_event` replaces it with a no-op. A legacy load still returns. The contract says that load emits `BITNET_LEGACY_LOAD` (`model_contract.py:9`). | An import failure of the telemetry module is `ImportError` only, and a legacy load still records the event when the module imports. | A bug inside `src/utils/integrity_events.py` that raises at import. `normalize_loaded` on `model.json` returns with no event. | Low | 82 | Catch `ImportError` only. |

`feature_order_hash` (`model_contract.py:81-82`) and `_feature_order_hash` (`feature_schema.py:261-264`) use the same `json.dumps(..., sort_keys=False)` SHA-256 prefix. `assert_canonical_dim` runs only when a v3 model's `feature_dim` equals `BITNET_V3_FEATURE_DIM` (`38`, `model_contract.py:40` and `bitnet_inference.py:122-123`). Because the live literal is `79`, that call raises for a 38-dim v3 file. A v3 file at dim 79 is the path the hash check governs. `schema_version: "v5"` plus `schema: "bitnet_export_v1"` (`model_export_format.json:2-3`) stays on the legacy bridge (`model_contract.py:146-149`). `?.sha256` is `hashlib.sha256`.

```python
def test_legacy_layer_width_must_match_feature_dim(tmp_path):
    import json
    from bitnet.bitnet_inference import BitNetModel
    model = {
        "schema": "legacy_6input",
        "feature_order": [
            "body_ratio", "retest_depth", "disp_strength",
            "atr", "candles_since_retest", "double_sweep",
        ],
        "layer1_w": [[0.0, 0.0]], "layer1_b": [0.0],
        "layer2_w": [[0.0]], "layer2_b": [0.0],
        "out_w": [[0.0]], "out_b": [0.0],
    }
    path = tmp_path / "m.json"
    path.write_text(json.dumps(model), encoding="utf-8")
    with __import__("pytest").raises(RuntimeError):
        BitNetModel(str(path))
```

This fails on current code (`BitNetModel` returns with `feature_dim == 6`). Not executed.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
