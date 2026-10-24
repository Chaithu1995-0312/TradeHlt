I'll read the handoff and follow it with file reads and search only — no edits and no commands.The batch has six BitNet packets. I'll read the functions the packets truncate or leave unresolved so the review stays on the code, not the call-graph guess.## PACKET C-0045

Runtime execution is unverified. Findings are from the packet body plus the source it cites.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/composition.py:319` | Any exception from `resolve_composition_model_path()`, including `BitNetRegistryError` for a missing selected artifact, is logged at debug and replaced with `model.json`. `get_default_composition` then caches that load. | Step 3 of the façade docstring is the historical file when the registry is absent or unreadable. A registry that loads and then fail-closes (selected or composition-default artifact missing) must propagate. | Registry with one `active: true` entry whose `model_file` is `missing.bin`, and a `model.json` in the process cwd. `bitnet_score` on a valid 6-key dict returns a confidence from `model.json`. | Med | 78 | Catch only a missing or unreadable registry. Let `BitNetRegistryError` propagate. Do not cache a fallback that skipped a selected artifact. |
| 2 | `src/bitnet/bitnet_registry.py:187` | After `exists()` succeeds on the repo-rooted `artifact_path`, the method returns the raw `model_file` string (`model.json` in `models/bitnet/bitnet_registry.json`). `get_default_composition` passes that string to `load_legacy_composition`, which opens it with `os.path.exists` (cwd). | Open the same path `exists()` already accepted. | Process cwd is not the repo root, and that cwd contains a different `model.json`. The registry check passes and the loader reads the cwd file. | Med | 82 | Return `str(selected.artifact_path)` (and the same for the composition-default branch at line 198). |

Need to see: none. `load_legacy_composition` and `BitNetRegistryEntry.artifact_path` / `exists` were read. Active config `configs/production/ACTIVE_VERSION` is `v2_htfcrt_2026_08`; `crt_engine.use_bitnet` is false there. That does not change the two paths above.

No High issues.

## PACKET C-0046

Runtime execution is unverified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/bitnet_registry.py:107` | `ver = str(val.get("version") or key)` then `entries[ver] = ...`. A repeated version replaces the earlier entry. The "exactly zero or one active" check at line 124 runs on the collapsed dict. | Reject a catalog that declares the same version twice, before the active-count check. | `{"a": {"version": "same", "model_file": "a.json", "active": true}, "b": {"version": "same", "model_file": "b.json", "active": true}}`. `load()` returns. `selected_version()` is `"same"` and the surviving file is whichever object came last. | High | 93 | If `ver` is already in `entries`, raise `BitNetRegistryError`. |
| 2 | `src/bitnet/bitnet_registry.py:112` | `int(feature_schema_dim)` sits outside the JSON `try`. A non-numeric value raises `ValueError`, not `BitNetRegistryError`. | A bad catalog field fails closed as `BitNetRegistryError`. | `{"v": {"version": "v", "model_file": "m.json", "feature_schema_dim": "x"}}`. | Low | 85 | Wrap per-entry parsing and re-raise as `BitNetRegistryError`. |

Need to see: the unresolved name `cls` is `BitNetRegistry.load_default` (`bitnet_registry.py:138`), which only calls `load()`. It does not change the findings. `artifact_path` / `exists` are four-line properties: relative `model_file` is joined to the repo root; `exists` is `is_file()` on that path.

High test (fails on current code):

```python
def test_duplicate_version_does_not_collapse_two_actives(tmp_path):
    from bitnet.bitnet_registry import BitNetRegistry, BitNetRegistryError
    payload = {
        "_governance": {"require_selection_when_enabled": True},
        "a": {"version": "same", "model_file": "a.json", "active": True},
        "b": {"version": "same", "model_file": "b.json", "active": True},
    }
    path = tmp_path / "bitnet_registry.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(BitNetRegistryError):
        BitNetRegistry(path).load()
```

## PACKET C-0047

Runtime execution is unverified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/composition.py:136` | `Legacy6Encoder()` always encodes `LEGACY6_KEYS`, whose 5th name is `candles_since_sweep` (`defaults.py:17-24`). `metadata.feature_names` is `model["feature_order"]` unchanged. `model.json` and the registry entry `legacy_6_root_model_json` list `candles_since_retest` in that slot. | Encode the artifact order after the v6 rename (`SCHEMA_V5_ALIASES` maps `candles_since_retest` to `candles_since_sweep`, `feature_schema.py:157-159`), and store those keys in metadata. | `predict` on a dict whose keys are exactly `model.json`'s `feature_order` (has `candles_since_retest`, no `candles_since_sweep`) raises `KeyError: 'candles_since_sweep'`. | Med | 88 | Build `Legacy6Encoder(keys=aliased_order)` and set `metadata.feature_names` to that order. |
| 2 | `src/bitnet/composition.py:129` | The file check and `open` use the path string as cwd-relative. The registry `exists()` check that selected this string used the repo root. | Open the absolute artifact path. | cwd is not the repo root and `./model.json` is a different file. The composition loads that file. | Med | 82 | Pass `Path` resolved at the repo root into `load_legacy_composition`. |
| 3 | `src/bitnet/backbones.py:29` | Rows are stored with no width check. `dense_linear` (`layers.py:33`) zips `x` with each row, so a short row drops the tail of the vector and still returns a latent. | Reject a layer whose row width does not equal the previous layer's output count, and whose `out_w` input width does not equal `len(layer2_w)`. | `layer1_w` rows of length 5 and a 6-vector. `double_sweep` never enters the dot product. `predict` still returns a confidence in `[0, 1]`. | Low | 80 | Validate shapes in `LegacyMLPBackbone.__init__`. |

Need to see: none for the verdict. `Legacy6Encoder.encode`, `ConfidenceSigmoidHead.from_legacy_out`, and `dense_linear` were read. `from_legacy_out` is `cls(model["out_w"], model["out_b"])` and requires `out_w` shape `(1, L)`.

No High issues.

## PACKET C-0048

No findings.

`assert_serve_allowed` matches its docstring: `use_bitnet` false returns immediately; true requires a selected entry when the governance flag is on, requires that artifact to exist, then requires `resolve_composition_model_path()` to succeed. The live registry sets `require_selection_when_enabled` true (`models/bitnet/bitnet_registry.json`). The packet excerpt defaults that flag with the literal `True`; source line 234 uses `_BT["require_selection_default"]`. In `configs/production/v2_htfcrt_2026_08.json` `bitnet_tooling.require_selection_default` is true, so the two expressions agree. The module helper at line 251 loads before asserting.

Need to see: none. Runtime execution is unverified.

No High issues.

## PACKET C-0049

Runtime execution is unverified. The debug-failure score in the packet is the literal `0.5`. Source line 235 is `_BT["neutral_score"]`, which is `0.5` in the active `bitnet_tooling` section. The findings below follow the source.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/bitnet_runner.py:83` | For `schema_version == "legacy_6input"`, declared `feature_order` names are tested for membership in `CANONICAL_FEATURES`. `model.json` names slot 5 `candles_since_retest`. That name is a read-side alias of `candles_since_sweep` (`feature_schema.py:157-159`) and is not a canonical vector key. Init raises `RuntimeError` and never reaches `predict`. | Apply `SCHEMA_V5_ALIASES` / `SCHEMA_V3_ALIASES` first, then require the canonical names, and pluck those names. | `BitNetRunner("model.json", config=bitnet_section)`. | High | 93 | Rename through the alias maps, then run the subset check. |
| 2 | `src/bitnet/bitnet_runner.py:228` | The module docstring (lines 8-9) says a dimension mismatch emits `BITNET_DIM_MISMATCH` and raises `RuntimeError`. `predict` catches `Exception` and returns `{score: 0.0, decision: "REJECT", error: ...}`, or `ACCEPT` with `neutral_score` when `debug_mode` or `BITNET_DEBUG=true`. `backtest_bitnet.py:343-362` records a non-ACCEPT as `BITNET_REJECT` and does not write `bitnet_error` on that record. | After the critical event, let that `RuntimeError` leave `predict`. | A non-legacy model whose `input_dim` is 35 (the export entry in the BitNet registry) and a feature dict with all 79 `CANONICAL_FEATURES` (`feature_schema.py:169`). `predict` returns a reject dict. The row is stored as a model reject at score 0. | High | 90 | Do not catch the dimension `RuntimeError`. Keep the synthetic decision only for debug, and keep it out of the hard-gate reject ledger. |
| 3 | `src/bitnet/bitnet_runner.py:129` | A missing `bitnet_thresholds_path` returns `{}` with no integrity event. A parse failure emits `BITNET_THRESHOLD_LOAD_FAILED` at WARNING and the payload says "hardcoded 0.5". `_threshold_for` then uses `bitnet.default_threshold` from config. The module docstring (lines 14-15) says both failures log CRITICAL and are never silent. The path in the active `bitnet` section is the relative string `src/bitnet/bitnet_thresholds.json`. | Emit CRITICAL for absence and for a bad file, and name the fallback that `_threshold_for` actually uses. Resolve the path from the repo root. | cwd is not the repo root, so the relative thresholds file is missing. `predict` still returns a decision. No `BITNET_THRESHOLD_LOAD_FAILED` event is written. | Med | 90 | Log CRITICAL before `return {}`. Resolve the path under the repo root. |

Need to see: whether `from src.utils.integrity_events import emit_integrity_event` (`bitnet_runner.py:35`) succeeds in this process. On `ImportError` the module installs a no-op. That import was not executed. `results/model_export_format.json` (active `engine_runner.model_path`) is not on disk; a runner pointed at it fails in `BitNetModel.__init__` with `FileNotFoundError`, which is outside the `predict` handler.

High tests (each fails on current code):

```python
def test_runner_loads_legacy_model_json_via_v5_alias():
    from bitnet.bitnet_runner import BitNetRunner
    cfg = {
        "bitnet_thresholds_path": "src/bitnet/bitnet_thresholds.json",
        "debug_mode": False,
        "default_threshold": 0.5,
    }
    BitNetRunner("model.json", config=cfg)  # raises RuntimeError today

def test_dim_mismatch_is_not_a_reject_score():
    from bitnet.bitnet_runner import BitNetRunner
    from features.feature_schema import CANONICAL_FEATURES
    runner = make_runner(schema="bitnet_export_v1", input_dim=35)  # helper builds a tiny export file
    feats = {name: 0.0 for name in CANONICAL_FEATURES}
    with pytest.raises(RuntimeError, match="dimension mismatch"):
        runner.predict(feats)
```

## PACKET C-0052

Runtime execution is unverified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/bitnet/encoders.py:167` | If `candles_since_sweep` is absent, the alias copies `candles_since_retest_state` into it. That source is FM-070, bars since the retest candle (`derived_math.py:244-256`). It does not copy `candles_since_retest`, which is the v6 rename of the sweep-count slot and the name in `model.json`'s `feature_order`. The docstring at lines 151-156 describes FM-070 as the bars-since-sweep quantity. | When `candles_since_sweep` is absent, fill it from `candles_since_retest` (same value, `SCHEMA_V5_ALIASES`). Leave FM-070 off that slot. | Dict with `candles_since_retest=4`, `candles_since_retest_state=12`, and no `candles_since_sweep`, plus the other four legacy keys. `encode` receives 12 in the sweep slot. The same dict with only `candles_since_retest` raises `KeyError: 'candles_since_sweep'`. | Med | 86 | Add the v5 rename. Do not use FM-070 as `candles_since_sweep`. |

On the CRT cache this branch does not run: `crt_engine_v2.py:2012` already stores pipeline `candles_since_sweep` before `bitnet_score`. `CrtGateAdapter.adapt` ignores `context` and clamps a finite confidence into `[0, 1]`. The other three aliases match the function's own rename contract.

Need to see: none. `Legacy6Encoder.encode` and `CrtGateAdapter.adapt` were read.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
