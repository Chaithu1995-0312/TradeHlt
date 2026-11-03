# First state transition — fresh XAUUSD replay

Run: `run_20261103_181712`; control-plane job `2bc42e8340e64b53add545b9ac4e842c`. Existing source-labelled window 2026-07-06 through 2026-08-07, 2,300 M15 bars. Canonical UTC bounds are separately recorded in the corpus manifest. Current production configuration was read; no thresholds, risk/account settings or model artifacts were changed.

**RANGE → SWEEP, SHORT bias**, bar label **2026-07-06 22:30 UTC** (source label 2026-07-07 01:30). Raw row 94 / CSV line 96; engine index 32. Bar label and nominal M15 close 22:45 are not measured decision, receipt or fill times.

Observed OHLC: **4166.07 / 4168.49 / 4166.06 / 4167.34**. SP-001 upper pierce: 4168.49 > 4167.70; strict reclaim: 4167.34 < 4167.70. Both true. Overshoot 0.79 and close-back-inside 0.36 price units. Lower sweep is false. This independently specified decimal case agrees with the declared predicate and the event/snapshot/layer proof.

The reference is the M15 structural liquidity range [4155.48, 4167.70], reconstructed from the reset caller's 14 child bars, 17:45–22:00 UTC labels. Both bounds equal the emitted values. H4 is its reset-clock tag, not the reference candle. The independent calendar-parent range is [4131.55, 4159.58], with LONG bias and an ACHIEVED objective. No trade was opened.

| Layer | Status | Evidence |
|---|---|---|
| L0 | PASS (RUN) | corpus admitted for this run: XAUUSD rows=2300 |
| L1 | PASS (RUN) | FeaturePipeline built (batch, whole corpus, in __init__) |
| L2 | NOT_EMITTED (FIRST_TRANSITION_BAR) | No emitted proof for this layer at the first sweep; absence is not PASS. |
| L3 | PASS (FIRST_TRANSITION_BAR) | action=SWEEP_DETECTED reason=None transition=RANGE->SWEEP build_result=None build_reason=None build_entry=None build_direction=None build_sl=None |
| L4 | PASS (FIRST_TRANSITION_BAR) | htf_state=EXPANSION objective=ACHIEVED |
| L5 | NOT_REACHED_AT_THIS_BAR (FIRST_TRANSITION_BAR) | No emitted proof for this layer at the first sweep; absence is not PASS. |
| L6 | NOT_REACHED_AT_THIS_BAR (FIRST_TRANSITION_BAR) | No emitted proof for this layer at the first sweep; absence is not PASS. |
| L7 | NOT_REACHED (RUN) | backtest_v2 does not import ExecutionPlannerV1_2 or UltronRiskGate — only runtime.live_engine_hook / runtime.live_rail_orchestrator do. Execution plane is unreachable on this rail (plan Layer 7). |
| L8 | NOT_REACHED_AT_THIS_BAR (FIRST_TRANSITION_BAR) | No emitted proof for this layer at the first sweep; absence is not PASS. |
| L9 | NOT_REACHED_AT_THIS_BAR (FIRST_TRANSITION_BAR) | No emitted proof for this layer at the first sweep; absence is not PASS. |

The model design remains the pinned v3 EMA recovery equation: `[FM-030, FM-031, FM-010, FM-062, FM-041]`, with the prior-wick filter and a not-yet-fitted logistic selector. It was not executed by this CRT rail. Computed features do not establish a decision dependency. Pipeline swing sweeps FM-090/091/092 are not this engine-range sweep.

Full replay: 0 trades. Transition counts: `{"SWEEP": 92, "DISPLACEMENT": 21, "EXPANSION": 10}`. No trade means win rate and mean R are unavailable, not observed zero-quality outcomes.

## Evidence and limits

Targeted repository checks: **110 passed, 1 failed**. `tests/test_runtime_boundary.py::test_kernel_does_not_import_research` reports 19 runtime-to-research import violations in unchanged source. Publication of this observation does not grant repository approval.

- L2 has no emitted proof on this rail.
- Run-scoped L1 PASS means vector construction, not that vector slots caused this sweep.
- Parent context is recorded separately; it is not the M15 range reference.
- Source clock is normalized by the registered corpus contract; this replay does not independently certify native broker clock mapping.
- No trade means no measured win rate, expected R or executable quote/fill validation.
- LayerProof.dataset_id is empty although the bound corpus has an ID; joins use the explicit manifest/run ID and matching corpus SHA, not an invented trace ID.
- Reference child count is reconstructed from the reset caller and verified against recorded bounds; it is not emitted as a snapshot field.
- The reset caller couples range child-window length to atr_period (14 here); this is characterized behavior, not a frozen design choice.

[Joined dossier](../../../results/first_transition_review/xau_first_transition_20261103_181439/first_transition.json), [snapshot](../../../results/first_transition_review/xau_first_transition_20261103_181439/first_transition_snapshot.json), [reference children](../../../results/first_transition_review/xau_first_transition_20261103_181439/reference_child_rows.json), [run layer rows](../../../results/first_transition_review/xau_first_transition_20261103_181439/layer_trace.jsonl), [source binding](../../../results/first_transition_review/xau_first_transition_20261103_181439/source_binding.json), [pinned design](../../../results/first_transition_review/xau_first_transition_20261103_181439/design_equation_v3.md). The source corpus was unchanged. Source/configuration hashes were stable before/after this replay and at review; this grants no global source-history, strategy or economic certificate.

Additional script-registry/session checks: **52 passed, 2 failed** for four pre-existing unregistered scripts. Required completion checks: **88 passed, 1 runtime-boundary failure**. [Completion details](../../../results/first_transition_review/xau_first_transition_20261103_181439/completion_validation.json). Repository approval remains blocked.
