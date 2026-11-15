# SBR executable measurement seal

This work completes the experiment-specific measurement checks for the frozen SHORT break/retest hypothesis. It does not supply forward trading outcomes or a profitability verdict. The immutable specification and preregistration remain unchanged.

## What executes

The measurement runner binds every strategy and measurement source file to a committed revision, with explicit normalized source hashes. It re-executes the admitted September28–October12 development grid, nonzero synthetic fills in all18 cells, canonical cashflow re-derivation and both required development repeats. Runtime call tracing records the admission gate, L3 validation, CandleLoader, parent builder, ATR, sizing, exits and the validation gate.

The general repository E-MT-00 report is retained. Its fingerprint-composition and metric-consumption limitations are resolved only by specific executable witnesses: every declared population key is changed in turn and must change the digest; the actual net gate is exercised on positive, negative, insufficient and no-data counterfactual books. Behavioral nonparticipation is proved by call counts rather than import names.

Every frozen E-MT-01 class has a clean execution and an activated seed. Classes concerning fusion, RR-fusion duplication, confidence and session defaults are adapted to reject false participation claims because those components do not drive SBR. This is SBR-specific coverage, not certification of those unused engines. Other defects execute altered indicator, cost, exit or integrity adapters, or substitute the measured/reporting object the detector must reject.

## Frozen statistical gate

Primary evidence remains executed, settled SBR trades in the baseline account, under BASE costs. It is normalized by planned ordinary net stop exposure. Daily books include observed zero-trade broker days; repeated or overlapping execution units are rejected. Trade counts and broker-day cluster counts are separately reported.

Confidence bounds use moving blocks of five consecutive observed trading days,10,000 replicates and seed20261013. Expectancy resamples daily net-R totals and fill counts, then divides totals. Incremental comparison uses the same sampled days for SBR and control. Zero-count expectancy replicates are flagged; fewer than9,990 usable replicates cannot support success.

The gate checks both fixed folds, the prespecified fill/day floors, pooled and per-fold net results, incremental lower bound, higher-spread robustness, zero-swap-credit robustness, unresolved positions and ordinary account/risk integrity. Diagnostic p-values, IC, gross returns and comparison accounts cannot choose the primary or grant production authority.

Nonzero forward-shaped metric books are explicitly synthetic tests. Their test verdicts are never labeled as actual forward outcomes.

## Contract and artifact binding

The separate executable instance is [MC-SBR-XAUUSD-M15-EXEC-V1](../../configs/research/measurement_contracts/instances/MC-SBR-XAUUSD-M15-EXEC-V1.json). Its source revision, immutable prereg hashes, current admitted corpus and clock evidence are recorded in [source binding](evidence/sbr-measurement-2026-10-13/source_binding.json) and the population/metric reports. The population digest includes all declared keys, an empty primary forward population and a separately marked synthetic conformance population; synthetic trades do not satisfy the real sample floor.

The contract's optional code_commit/data_snapshot_ids evidence slots are null/empty because the existing result-log auditor treats nonempty evidence slots as file paths. The exact committed revision and corpus identifiers are still bound inside the hashed source/population reports and config-version declaration. This avoids disguising metadata as files.

The canonical append-only measurement result log binds the contract and all reports by SHA256. Scoped LF attributes preserve new artifact hashes across Windows checkouts. Verification rechecks report hashes, source bytes against the recorded commit, the population digest and all clean-green/mutant-red coverage rows.

## Evidence and remaining boundary

[Clean-path report](evidence/sbr-measurement-2026-10-13/mt00.json), [mutation coverage](evidence/sbr-measurement-2026-10-13/mt01.json), [population](evidence/sbr-measurement-2026-10-13/population_fingerprint.json), [cashflow fixtures](evidence/sbr-measurement-2026-10-13/cashflow_rederive.json), [splits](evidence/sbr-measurement-2026-10-13/split_manifest.json), [metric traces](evidence/sbr-measurement-2026-10-13/metrics.json) and [artifact seal](evidence/sbr-measurement-2026-10-13/seal.json) record the executed status. Required repository checks are recorded in the [completion manifest](../governance/build_manifests/CH-sbr-measurement-seal-2026-10-13.completion.json).

The reserved forward candles were not fetched or inspected. New future files still need unique dataset/hash bindings and human-reviewed DST-aware broker-clock admission before use. The forward strategy verdict remains UNTESTED, and economic_claims_allowed remains false until actual admissible forward evidence can satisfy the frozen gates. This conformance seal is not an activation, live-fill guarantee or economic success.

Verification from this worktree, using the repository interpreter with its src on the Python path:

```text
python -m research.measurement.sbr_seal --verify
```

To reproduce the full sealing run, start from the source revision recorded in source_binding.json (where the new contract is UNRUN) and supply a fresh output directory. Already used seals refuse overwrite. The source commit and final evidence commit are separate so the measured code is identifiable before results are written.

Pre-change scoped checks:129passed,3 existing failures. The failures are the pre-existing MC-VCRT schema inconsistency and two historical result-log artifact-binding audits. No historical contract or result line was rewritten. The first measurement test pass had57 passes and one diagnostic-message assertion; the duplicate was rejected as an overlap. The error classification was clarified, and all29 focused inference/integrity tests then passed. Final executed results follow below.

## Executed result
E-MT-00: PASS (40 clean probes, no failures or inconclusive probes). E-MT-01: COMPLETE (27 classes/seeds; every clean PASS and mutant FAIL). Twelve post-seal artifact/source/result-log tamper checks were rejected. The exact measured source commit is93d52427e3476f6b10e970856ed84ab4e843581b. Canonical audit of the new SBR instance passes. Required completion checks:72passed,4warnings. Post-seal focused checks:10passed. Broader measurement registry checks:57passed,3failed; the exact failure set matches the pre-change baseline and does not implicate this new instance. Whole-registry green is not claimed. Forward result:UNTESTED; primary forward rows:0; no profitability or production authority.
