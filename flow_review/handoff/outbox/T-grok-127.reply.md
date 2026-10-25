reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files changed; no tests or scripts run. Findings below are supported by source inspection. Runtime reproduction, production impact, and test outcomes are **UNVERIFIED**.

## PACKET A-0048

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/model_resolver.py:202–210, 214–222 | When an explicitly requested instrument is absent, returns another instrument’s selected version. `resolve_version` can consequently report false identity parity. | Report no matching identity selection for an explicitly supplied, missing instrument. | Identity selects `v1` only for ETHUSDT; request `resolve_version(..., "v1", instrument="BTCUSDT")`. Parity becomes true despite no BTCUSDT selection. | Med | 99 | Return `None` when a supplied instrument is absent; reserve deterministic first-entry selection for calls without an instrument. |
| 2 | src/config_layer/model_resolver.py:110, 559–569 | Optional identity loading catches only `ModelResolveError`. Malformed YAML raises a parsing exception; a truthy non-dict `identity` reaches `.get()` and raises `AttributeError`. Both abort explicit registry resolution. | Honor the explicit resolver’s documented observational, nonfatal identity contract while surfacing unavailable or invalid identity. | Valid requested registry entry alongside malformed YAML, or `identity: invalid`. | Med | 98 | Normalize identity read/parse errors and validate its shape. Handle unavailable identity at the explicit resolver boundary without weakening strict runtime resolution. |

**Need to see:** None for these findings. Occurrence in deployed artifacts is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

## PACKET A-0049

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The reviewed accessors return their stored values. `bias` returns the sweep direction only in `DISTRIBUTION_C3` with a sweep present, matching its documented contract.

**Need to see:** None within the reviewed scope. Transition correctness outside these accessors is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

## PACKET A-0050

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/production_bundle.py:118 | Returns true for an uncontested `selected_and_enabled` member even when `artifact_exists` is false. The loader derives status from selection and enablement independently of artifact existence, so this combination is constructible through the normal loading path. | Withhold a positive checkpoint-execution claim when the selected artifact is missing. | Registry selects a nonexistent model file, enablement is true, and declared identity status agrees with `selected_and_enabled`. | Med | 98 | Require artifact availability in `executes_checkpoint` and surface its absence as a divergence. |

**Need to see:** None for the missing-artifact counterexample. Whether an existing artifact loads and contributes learned parameters remains **UNVERIFIED**; existence alone cannot prove execution.

**Pytest per High issue:** None; no High issues reported.

## PACKET A-0052

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/production_config.py:215–225 | Returns a matching symbol override before requiring any global displacement threshold. This bypasses the function’s documented mandatory-global requirement. The planner calls this helper without the CRT completeness check. | Validate that the required global threshold is declared before returning an override, preserving the documented `params` precedence. | `crt_engine={"breakout_disp_threshold_overrides":{"XAUUSD":1.5}}`, `instrument="XAUUSD"`, `params={}` returns `1.5` despite no global declaration. | Med | 98 | Resolve and validate the global declaration first, then apply the symbol override. |

**Need to see:** None for this helper-level defect. Production occurrence is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

## PACKET A-0055

The packet’s `_commit_retest` citations have shifted: the current definition starts at line 1925. Its reviewed input checks and conversions remain present.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/retest_geometry.py:72–86 | A NaN close produces NaN depth. Both depth comparisons are false, allowing `failure_reason=None` when the displacement check passes. `RetestGeometry.passed` therefore reports true for undefined geometry. | Reject nonfinite required geometry inputs before evaluating acceptance. | `close=float("nan")`, `is_long=True`, `h_ref=110`, `l_ref=100`, `atr=2`, displacement range/ATR `2/2`, depth limits `0.5`, `0.5`, `0.1`, maximum strength `3`. | Med | 99 | Validate required inputs with finite-value checks and return an explicit invalid-input failure or raise. |
| 2 | src/config_layer/crt_engine_v2.py:1990–2013; packet:1951–1974 | Mutates the retest candle and index before converting bar-feature values. Presence-only checks allow invalid values through; conversion can then raise and leave partially committed state. NaN momentum also converts successfully and enters the cache. | Validate and convert required bar features before mutating retest state; reject invalid values consistently. | All required keys exist, but `candles_since_sweep=None`: `int(None)` raises after the retest candle/index were assigned. | Med | 99 | Build a validated candidate cache locally, including finite-value checks, then commit state after validation succeeds. |

**Need to see:** Whether every production caller guarantees finite geometry and valid bar-feature values before entry. Universal caller guarantees and production occurrence are **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

## PACKET A-0056

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/rr/rr_dataset_builder.py:253–258 | Checks only that win labels have at least two distinct values, although the error contract requires both binary classes `0` and `1`. | Require valid binary labels containing both classes. | Two valid-width rows, `y_rr=[-1.0,1.0]`, `y_win=[2,3]` pass the integrity check. | Med | 99 | Validate every label’s binary domain and require the resulting class set to equal `{0,1}`. |
| 2 | src/config_layer/rr/rr_dataset_builder.py:377–394 | Missing arrays become empty lists, so `{}` loads successfully as an empty dataset. Loading also omits the existing nondegeneracy check, accepting all-zero RR or single-class labels when lengths and widths match. | Apply dataset-integrity validation when loading training data and distinguish missing required arrays from valid data. | `{}` returns three empty lists; correctly sized rows with `y_rr=[0,0]` and `y_win=[0,0]` also pass. | Med | 99 | Require the arrays explicitly and invoke the integrity validator after structural checks. |
| 3 | src/config_layer/rr/rr_dataset_builder.py:368–391 | For supported legacy files without a schema hash, ignores stored `feature_names`; only vector width is checked. A declared different feature order can therefore load under the current canonical ordering. | Verify available legacy feature names and ordering before accepting positional vectors. | A hashless payload with valid lengths and width but `feature_names=list(reversed(FEATURE_NAMES))`. | Med | 97 | Compare supplied legacy feature names with canonical names in order; reject mismatches or use an explicit migration. |

**Need to see:** Downstream training validation to determine how far malformed loaded datasets propagate. That downstream impact, legacy artifact occurrence, and runtime reproduction are **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

STATUS: DONE
checked: 2026-10-26
