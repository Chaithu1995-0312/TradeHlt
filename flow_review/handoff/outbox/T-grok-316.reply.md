reviewer: codex (read-only fallback while Grok balance was exhausted)

Review completed using file reads and searches only. No files were changed; no tests or scripts were run. Examples below are source-derived; runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET B-0262

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No verified semantic discrepancy found. | — | — | — | — | — |

Need to see: None. Read `engines.crt_engine.compute` and `require_feature_keys` to resolve the supplied stubs.

High-issue pytest tests: None required.

## PACKET B-0263

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/decision.py:140-146` | Reuses a `DecisionEngine` whose `evaluate()` computes and updates a rolling percentile threshold. The adapter therefore remains history-dependent despite the documented “static-threshold decision” and independently reproducible-record claims. | Describe the actual threshold state and reproduction requirements accurately. The declared omission of `AcceptanceController` does not remove `DecisionEngine`’s own adaptation. | Set threshold bounds to 0.45–0.65. With valid zone, sufficient probability and permissive weak-component threshold, score 0.60 passes on a fresh engine’s 0.55 threshold but fails after a preceding 0.90 score raises the threshold to 0.65. | Low | 100 | **DOCUMENTATION GAP:** declare the retained rolling adaptation, its config keys and required history. If stateless decisions are required, obtain an explicit contract decision before changing behavior. |

Evidence: `src/core/decision_engine.py:154-183` computes and updates the threshold; `src/core/dynamic_threshold.py:62-69` selects the midpoint or clamped historical percentile. `src/research/model_runners/contracts.py:430` also describes “Static thresholds only.”

Need to see: None for this discrepancy. Whether history-dependent decisions are the desired product contract remains **UNVERIFIED**.

High-issue pytest tests: None required.

## PACKET B-0264

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/dual_engine.py:47-60` | Validates and records only `DUAL_KEYS`. `RegimeAdapter.DUAL_KEYS` omits the conditional trend-confirmation threshold, so construction succeeds with an incomplete enabled configuration; metadata also omits the confirmation settings. | Fulfil the constructor’s explicit promise to validate every required wrapped-engine key before scoring, including conditionally required keys. | Supply the three ordinary regime thresholds and `regime_trend_confirmation="trend_strength_z"`, but omit `regime_trend_strength_z_threshold`. Construction succeeds; a bar meeting the initial trend conditions reaches the missing-key exception. | Med | 99 | Resolve the confirmation mode at construction; conditionally require its threshold and include both settings in config provenance. Preserve the production-defined absent-mode legacy behavior. |

Evidence: `src/core/engine_runner.py:182-202` defines the confirmation modes and requires the additional threshold for `trend_strength_z`; `detect_regime` invokes that branch after its initial trend checks.

Need to see: None for the missing conditional validation.

High-issue pytest tests: None required.

## PACKET B-0265

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/dual_engine.py:83-85` | Strictly checks only the three fixed regime features, then delegates the full dictionary. When trend confirmation is enabled, a missing `trend_strength_z` reaches the production fallback of 0.0 and silently changes classification. | Enforce the adapter’s declared strict-input contract for every feature required by the selected mode. | Enable `regime_trend_confirmation="trend_strength_z"` with threshold 0.5. Supply `ema_spread=1`, `momentum_score=1`, `volatility_ratio=2`, ordinary thresholds 0.5, 0.5 and 1, and omit `trend_strength_z`. The adapter returns `neutral` instead of raising for missing evidence. | Med | 99 | Conditionally require `trend_strength_z` before delegation and record the conditional feature requirement. |

Evidence: `src/core/engine_runner.py:199-202` reads the missing feature through `_safe_float(..., 0.0)`; `detect_regime` subsequently falls through to range/neutral classification.

Need to see: None. Read `detect_regime`, `trap_engine`, `breakout_engine`, `_require` and `_flatten_meta`; no additional findings.

High-issue pytest tests: None required.

## PACKET B-0266

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No verified semantic discrepancy found beyond the excluded KNOWN item. | — | — | — | — | — |

Need to see: None. Read schema construction and `research.envelope_offline.shadow.predict_heads`; the reviewed path extracts features by name in trained order and returns independent head predictions.

High-issue pytest tests: None required.

## PACKET B-0267

Reviewed the functions actually included in the packet; its `run_model` heading does not expand the review scope.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/model_runners/adapters/crt_state_machine.py:34-46` | Checks the supplied configuration sections, then builds the engine from a separately loaded registry file selected by version. Supplied parameter changes can be ignored while the runner records the supplied config’s path and hash. | Run against the configuration selected by the request, or explicitly reject a mismatch and identify the configuration actually consumed. | Pass a custom config retaining an existing `version` but changing a CRT parameter. The engine receives that version’s registry parameter rather than the supplied change. | Med | 100 | Pass the selected configuration through the canonical production assembler, or enforce registry identity and record the actual consumed file/hash. Avoid a second independent config selection. |
| 2 | `src/research/model_runners/adapters/crt_state_machine.py:49-59,79-92` | Seeds the engine by parsing raw CSV timestamps directly, while subsequent scoring bars come from the substrate’s canonical UTC corpus. Non-UTC source clocks produce inconsistent timestamp bases within one engine history. | Seed and score from the same admitted corpus and clock normalization. | A registered source clock at UTC+02:00 stores a seed timestamp as 10:00. The constructor preserves 10:00, while the substrate represents the same source time as 08:00 UTC. | Med | 99 | Obtain seed candles through the same authoritative corpus-loading path as the substrate, preferably sharing the admitted frame. |

Evidence for finding 1: `src/config_layer/production_config.py:370-374` opens the version-selected registry file; the loader assembles its own sections. `runner.py` records the originally selected configuration.

Evidence for finding 2: `substrate.py:91-95` loads the authoritative corpus frame; `corpus_store.py:616-624` exposes the canonical UTC frame, and `corpus_store.py:819-824` shows source-clock conversion. Downstream decision impact is **UNVERIFIED**.

The packet’s execution-planner risk-percent excerpt differs from current source, which uses `AccountRules`. This is a **STALE / LEGACY ARTIFACT**, not a new finding; the KNOWN F-111 issue was not re-reported.

Need to see: None for the two source-established discrepancies. Artifact loading, end-to-end trajectories and economic impact remain **UNVERIFIED**.

High-issue pytest tests: None required.

Overall disposition: **CONFIRMED DEFECT**.

STATUS: DONE

checked: 2026-10-26
