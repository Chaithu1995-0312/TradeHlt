reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings below are established by source inspection; runtime reproduction and numerical impact are **UNVERIFIED**.

## PACKET B-0249

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/rc003_distinct_object/driver.py:324–332` | Searches at most 500 bars ahead, returning `None` even when the next structural event exists later. The caller at lines 393–394 drops these observations. | Preserve the preregistered time-to-next-event measurement. Preregistration §5 specifies elapsed bars to the next event without this cutoff. | Signal at position 0; no structural event through position 500; first sweep at position 501. The function returns `None` instead of 501. | Med | 99 | Search the remaining series, or explicitly govern a censoring horizon and retain censored observations in the duration analysis. Do not silently amend the frozen experiment. |

**Need to see:**

- Any authorized preregistration amendment introducing the 500-bar horizon and its censoring treatment. The reviewed preregistration does not specify one.
- Whether recorded populations encounter this cutoff: **UNVERIFIED**.

**High-issue pytest tests:** None; no High findings.

## PACKET B-0254

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/measurement/mt00.py:141–214` | Checks selected constants and required-key presence, but does not validate the contract against the frozen schema. Invalid field values can leave every E0 probe green. | Enforce E0.1 of `MEASUREMENT_CONTRACT.md`: the instance must validate against schema v1.0.0. | Start with an otherwise acceptable instance and set `authority.requires_mt00_pass=false`, `population.n_declared_min=-1`, or `population.unit_of_analysis="banana"`. These violate explicit schema constraints but are not checked here. | Med | 100 | Add a schema-validation probe covering nested constraints, types, enums, constants, and additional properties. Report validation errors as failures. |
| 2 | `src/research/measurement/mt00.py:479–510` | Determines imports using two raw substring patterns. It misses valid import forms and treats matching comments or string literals as imports. | Distinguish actual imports from textual mentions; return INCONCLUSIVE where runtime reachability cannot be established. | With `src/research/measurement/mt00.py` declared out of path, `from research.measurement import mt00` is missed. Conversely, `# import research.measurement.mt00` produces a leak despite executing nothing. | Med | 100 | Inspect Python import nodes, resolve parent-module and relative imports, and keep uncertain reachability explicit. |
| 3 | `src/research/measurement/mt00.py:395–420` | Accepts any 64-character string as a SHA-256 digest when the recorded key list matches. | Reject values that cannot represent a SHA-256 digest, independently of the already-declared limitation on verifying digest composition. | Fingerprint contains `"sha256": "z" * 64` and the correct `population_hash_inputs`. E1-03 returns PASS. | Low | 100 | Validate hexadecimal digest syntax before comparing the key lists. |

**Need to see:**

- Actual experiment execution or trace evidence for transitive and conditional module reachability: **UNVERIFIED**. The substring scan cannot establish it.
- Re-derivation proving that fingerprints hash every declared input: **UNVERIFIED**, consistent with the existing E1-05 limitation.

**High-issue pytest tests:** None; no High findings.

## PACKET B-0255

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/measurement/mt00.py:360–363` | Removes every colon-terminated condition beginning with `if TYPE_CHECKING`, including conditions whose bodies execute at runtime. This can hide a prohibited import from E2-02. | Remove only guards established to be false at runtime. Preserve executable conditional branches. | `if TYPE_CHECKING or True:` followed by an indented prohibited import. The body executes at runtime, but this helper removes it. `if TYPE_CHECKING_ENABLED:` is also incorrectly matched. | Med | 100 | Parse the guard expression and recognize only supported, exact type-checking guards. Preserve or mark other expressions inconclusive. |

**Need to see:**

- Whether any currently declared experiment module contains an affected compound guard or similarly prefixed variable: **UNVERIFIED**.
- The unresolved `search` and `as_dict` references were resolved by reading the `re` import and `Mt00Report.as_dict`; neither establishes an additional finding.

**High-issue pytest tests:** None; no High findings.

## PACKET B-0259

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/gaussian.py:25–29` | Requires the production `engine_runner` section, then discards its settings and constructs `EmaMomentumKernel` with only the instrument. | Preserve applicable production engine configuration when presenting the adapter as the live kernel. `EngineRunner` passes its config to the kernel (`src/core/engine_runner.py:369`), and the kernel consumes explicit Gaussian overrides (`src/engines/ema_momentum_kernel.py:250–254`). | Supply `engine_runner.gaussian_mu=2.0` and `gaussian_sigma=0.25`. The live construction receives these overrides; the adapter creates a kernel without them. | Med | 99 | Pass the applicable engine-runner settings with the explicit instrument, and record the consumed configuration keys. |
| 2 | `src/research/model_runners/adapters/crt_structure_rule_score.py:32–37` | Rejects NaN and negative weights but accepts positive infinity, despite explicitly requiring finite weights. Infinite weights then reach the weighted scoring calculation. | Reject every non-finite weight before constructing the scorer. | `score_component_weights=[float("inf"), 0.25, 0.20, 0.20]`. Initialization succeeds; multiplying the first weight by a positive sweep score yields infinity, and by zero yields NaN. | Med | 100 | Use a finite-number check together with the non-negative check. |

**Need to see:**

- Runtime score differences under Gaussian overrides: **UNVERIFIED**.
- Execution against malformed infinite-weight input: **UNVERIFIED**; acceptance and propagation follow directly from the inspected expressions.
- `FusionConfig` was inspected and its required constructor fields are supplied; no missing-argument finding.

**High-issue pytest tests:** None; no High findings.

## PACKET B-0260

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:**

- Numerical parity against an executed production BitNet call and the loaded model artifact: **UNVERIFIED**.
- Source inspection resolved `bitnet_score`, its composition delegation, and alias precedence. With the required legacy keys present, the additional alias fields do not override them.

**High-issue pytest tests:** None; no High findings.

## PACKET B-0261

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/crt_state_machine.py:121–141` | Rejects decreasing timestamps but accepts a repeated timestamp and processes the same candle again. `process_candle` increments its index and appends the candle on each call (`src/config_layer/crt_engine_v2.py:3903–3915`). | Reject duplicate candle timestamps before mutating the state machine, or explicitly implement idempotent replay. | Call `score_bar` twice with the same bar and timestamp. Both pass the guard, so one market candle advances the engine twice. | Med | 99 | Require strictly increasing normalized timestamps and reject equality before calling the engine. |

**Need to see:**

- Whether a reviewed corpus actually contains duplicate timestamps: **UNVERIFIED**. The substrate explicitly requests `sequence_check=False` (`src/research/model_runners/substrate.py:86`), so that load does not establish uniqueness.
- Runtime FSM divergence from a duplicate candle: **UNVERIFIED**.

**High-issue pytest tests:** None; no High findings.

STATUS: DONE

checked: 2026-10-26
