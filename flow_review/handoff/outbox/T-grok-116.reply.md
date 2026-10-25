reviewer: codex (read-only fallback while Grok balance was exhausted)

Static review only. No files were created, edited, or deleted; no tests or scripts were run. Findings below distinguish the supplied snapshot from current source. Runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET A-0166

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/feature_monitor.py:105-110` (packet); current `:112-115`, `:136-141` | Accepts non-finite feature values into the rolling buffer. A NaN contaminates that feature’s mean; subsequent Z-score comparisons cannot flag drift on it until the sample leaves the window. Current `_values()` rejects missing/None values but still accepts NaN/inf. | Keep invalid observations out of the distribution, with an explicit diagnostic. | Thirty observations with ordinary values except one `retest_depth=float("nan")`; subsequently check a large, finite retest-depth outlier while the other features remain ordinary. | Med | 99 | Validate all monitored values with `math.isfinite()` before appending; skip or reject invalid observations explicitly. |
| 2 | `src/features/feature_monitor.py:136`, `:263` (packet); current `:141`, `:264` | Replaces zero standard deviation with `1.0`, then exposes that replacement as the distribution’s reported standard deviation. | Report the actual distribution standard deviation; keep division safeguards separate. | Thirty identical observations produce reported standard deviations of `1.0` instead of `0.0`. | Low | 100 | Return actual standard deviations from the statistics calculation and apply denominator protection only during drift scoring. |

**Need to see:**

- None for these static findings. Operational occurrence and runtime reproduction are **UNVERIFIED**.
- Snapshot discrepancy: current `update()` skips missing/None observations, whereas the packet inserts zero defaults. The missing-value behavior in the snapshot is therefore not reported as an outstanding current defect.

**Pytest per High issue:** None; no High issues identified.

## PACKET A-0167

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:**

- None for the shown dispatch. The resolver was read: `SWING_WINDOW` delegates to configuration resolution, and other names raise `AttributeError`.
- Import-cycle behavior under execution is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

## PACKET A-0169

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/feature_pipeline.py:1177-1182` (packet); current `:1209-1214` | Casts the unbounded bars-since-sweep count to signed `int16`. Counts beyond 32,767 cannot be represented and wrap into negative values. | Preserve the nonnegative elapsed-bar count declared for FM-065. The ontology specifies a count, with no wrapping or saturation. | A sweep on row 0 followed by 32,768 bars without another sweep: the final count should be 32,768 but the cast yields −32,768. | Med | 100 | Retain the integer count in a wider type, such as `int64`, until vector construction. |

**Need to see:**

- None for the narrowing defect. Whether an actual reviewed corpus contains such a sweep-free interval is **UNVERIFIED**.
- The unresolved `push` call was resolved by reading `ParentCandleBuilder.push`: parent history exposes completed periods. No additional finding is asserted from that edge.

**Pytest per High issue:** None; no High issues identified.

## PACKET A-0170

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/feature_pipeline.py:757-761` (packet); current `:781-785` | Transports an instance’s session configuration through shared module state. Another pipeline can overwrite or clear that state before classification reads it. `session_classifier.py:210`, `:227-232` confirms the shared holder. | Classify each frame using its own resolved session windows independently of other pipeline instances. | Interleaving: A installs config A; B installs config B; A classifies and reads B. Alternatively, B clears the holder before A reads it, causing A to use defaults. | Med | 99 | Pass configuration directly to the series classifier; remove the shared configuration holder. |
| 2 | `src/features/feature_pipeline.py:1609`, `:1615` (packet); current `:1650` and following warning | Calls `detect_drift(feat)` without a threshold, so detection uses its default `2.5` even when the injected monitor has a different `soft_threshold`. The warning also prints literal `2.5`. | Apply the monitor’s selected soft threshold consistently to batch detection and reporting. | An injected monitor has `soft_threshold=10.0`; a feature with Z-score between 2.5 and 10 is counted as batch drift despite being below that selected threshold. | Med | 97 | Pass `threshold=self.monitor.soft_threshold` and log the same value. |

**Need to see:**

- Evidence that differently configured pipelines execute concurrently in the deployed process; actual race occurrence is **UNVERIFIED**. The shared-state interference is identifiable by reading.
- Runtime reproduction of the injected-threshold example is **UNVERIFIED**.
- The unresolved rank/select operations correspond to pandas/NumPy calls; `summary()` was resolved by reading the monitor. No separate finding is asserted for those edges.

**Pytest per High issue:** None; no High issues identified.

## PACKET A-0171

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/feature_schema.py:119-131` | Rejects duplicate indices but accepts duplicate feature names at different indices, contrary to the adjacent declared import-time uniqueness guarantee. Later set-based identity coverage also loses duplicate multiplicity. | Reject two ontology entries claiming the same canonical `vector_key`. | Two distinct entries declare `vector_key="close"` at indices 0 and 1. The generator returns `("close", "close")`. In a full-sized schema, a repeated name can preserve the dimension while duplicating a vector column. | Med | 100 | Track claimed vector keys and raise on a duplicate, independently of index validation. |
| 2 | `src/features/feature_schema.py:288-303` | Retains the caller’s mutable feature list and computes its checksum once. Later list mutation changes both attribute and dictionary feature access while leaving `checksum` and `n_features` unchanged. | Keep the descriptor’s feature list, dimension, and checksum consistent. | Construct with `names=["open", "close"]`, then call `names.reverse()`: the descriptor now exposes reversed ordering with its original checksum. | Med | 100 | Store an immutable defensive copy; derive or validate dimension and checksum from that immutable sequence. |

**Need to see:**

- No additional code is needed to establish these local behaviors. Actual malformed ontology input or mutation by a production caller is **UNVERIFIED**.
- `tests/test_feature_spec_schema.py:187` contains a separate duplicate-key check. Its execution and result are **UNVERIFIED**; it does not add a guard to this generator.
- `_feature_order_hash()` was read and uses `hashlib.sha256`; no unresolved hash implementation remains for this review.

**Pytest per High issue:** None; no High issues identified.

## PACKET A-0172

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:**

- None for the shown functions.
- A hash mismatch returns `False`; this function does not itself truncate or approve inference. Unsafe downstream handling cannot be inferred from its warning text.
- Runtime compatibility enforcement and test outcomes are **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

STATUS: DONE
checked: 2026-10-26
