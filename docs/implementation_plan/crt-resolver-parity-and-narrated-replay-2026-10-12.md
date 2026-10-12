# CRT engine-to-resolver migration and narrated replay
Created: 2026-10-12
Status: design recorded; historical capture completed; runtime migration and prospective narration pending.

## Outcome and scope

Move the existing engine decisions into the resolver while preserving observable behavior as far as possible. Parity is an acceptance gate for that migration. Separately, establish whether the state interpretation follows the agreed CRT rules using LLM narrated market-state review with candle evidence. A matching ledger establishes compatibility; it does not establish semantic correctness.

Complete the design and align market inputs before changing runtime decisions. This commit changes documentation and captured evidence only. The user requested visible labels: keep any existing AMD/state/trade overlays available during narration. There is no mandatory blinded arm in this review.

## Source-grounded starting point

| Claim | Authority inspected | Consequence |
| --- | --- | --- |
| The engine has a resolver comparison entry path and its own RETEST decision path. | `src/config_layer/crt_engine_v2.py`, `_found_retest_from_resolver`, `process_candle` | Do not equate the existing comparison arm with a complete migration. |
| The engine retains order, risk and execution responsibilities. | `src/config_layer/crt_engine_v2.py`, constructor and process flow | Preserve their values and ordering when migrating state decisions. |
| The resolver is a state classifier with configured predicates and lifecycle memory. | `src/features/crt_state_resolver.py`; `configs/formulas/market_crt_states.yaml` | Inventory every predicate, reset, dwell and transition before replacing engine authority. |
| Parent CRT and M15 lifecycle are separate inputs/tracks. | `src/config_layer/crt_engine_v2.py`, `process_candle`; `src/config_layer/state_identity.py` | Compare parent state, M15 state and AMD terminology as separate fields. |
| TradingView capture already supports historical, readable month windows and measured broker-clock alignment. | `tools/tv_forensic/capture_tv.py`; `engine_data.py`; `shot_plan.json` | Reuse this workflow; do not create a second capture or geometry implementation. |
| Semantic correctness cannot be established by parity alone. | `docs/governance/SEMANTIC_OS_V2_MEANING_PLANE.md`, O-1 | Keep migration parity and semantic adjudication as separate gates. |

These are source observations, not proof of migration completion. The measurement index pins the capture files and corpus hashes. The original checkout contains concurrent source/config changes; do not describe its runtime behavior as a clean HEAD baseline.

## Gate 1: candles and clocks match first

Start with one historical month, advance by day and use readable candle windows. The available `month-legible` preset covers July 7–August 6, 2026, using 2,116 saved XAUUSD M15 bars. Record the exact range rather than calling it the latest month.

For every input pack preserve symbol/feed, timeframe, UTC and broker timestamps, measured offset, OHLC, screenshot bounds, pixel spacing, source hashes and discrepancies. Use the existing `engine_data` clock resolver and difference statuses. Its existing tolerance is a data-alignment diagnostic, not a CRT correctness rule and not permission to ignore boundary-sensitive price differences.

The first capture is available in [the evidence record](../analysis/evidence/tradingview-2026-10-12/README.md). Timestamp coverage passes on the engine-corpus denominator. Feed identity does not pass: 18 bars exceed the existing tolerance. All 18 are at 01:00 broker time; session/feed-boundary causation remains a hypothesis. Preserve these bars and review their surrounding context. Do not delete, adjust or interpolate them to manufacture agreement.

For exact semantic comparisons use one canonical OHLC stream for both rendering and runtime. TradingView provides a useful external reference, but discrepant feed candles cannot adjudicate an exact engine threshold without resolving the input difference. Check additional TV-only session bars explicitly: the current M15 comparison skips slots absent from the engine corpus, so zero missing rows does not establish identical trading sessions.

Parent timeframe context must come from the canonical parent aggregation already used by the runtime; retain its boundary convention and warmup. Do not recreate H4 arithmetic in the screenshot tool. The month starts at the first saved engine bar and does not prove sufficient pre-month warmup. Fetch or designate earlier context before evaluating stateful transitions at the left edge.

## Gate 2: narrated market-state conformance

Use historical frames for input verification. For prospective state narration, enforce an as-of candle cutoff: advance one completed candle at a time, with future candles and future-derived overlay values unavailable. Historical navigation alone is not TradingView Bar Replay; the captured month tiles show later candles within each tile. They are preparation inputs, not completed prospective observations.

The linked Claude artifact can also be a review surface. Pin its embedded dataset/version and map its timeframe names explicitly; do not assume a public artifact refreshes continuously. Match its dataset to the selected corpus before comparing states. The current TradingView pack is M15 only and does not contain the artifact's AMD/oracle overlays.

At each cutoff record:
- instrument/feed, timeframe, broker time, UTC, as-of timestamp, screenshot identifier and available context;
- visible labels and their as-of availability;
- narrated state with its exact governed concept identity, direction and confidence;
- reference/sweep/displacement/retest/invalidation candle timestamps and prices;
- the governing rule/contract and why the available candles satisfy or fail it;
- parent state, M15 lifecycle state and AMD phase in distinct fields;
- insufficient context or unresolved input discrepancies rather than an invented state.

Persist the narration before advancing the candle. Keep visible overlays, as requested, while requiring the stated rule and candle evidence for each adjudication. Existing labels are observations to assess, not automatic ground truth. Do not introduce a blinding requirement or claim that this visible-label review completes the separate frozen experiment in `docs/research/preregistration-visual-crt-state-fidelity.md`.

Join narration to engine and resolver observations by instrument, timeframe and exact candle timestamp. Classify disagreements as input/clock/context, concept mapping, predicate, lifecycle/memory, parent alignment, or downstream execution. A semantic pass requires an adjudicated rule-and-evidence explanation for material disagreements; an agreement percentage alone is insufficient. Do not invent a numerical acceptance threshold after seeing the outcomes.

## Gate 3: behavior-preserving migration

Before editing runtime, pin a clean baseline commit, active config/hash, instrument specs, input corpus/hash and warmed state. Capture per-candle engine/resolver states, references, direction, reset/invalidation reasons, order proposals and resulting ledger. Trace availability must not change decisions.

Inventory each engine-owned state decision and its consumers: founding references, sweep/displacement/expansion/retest eligibility, transition priority, timestamps, sticky/dwell memory, gap and parent-boundary resets, risk eligibility, resting orders, entry/SL/TP, cancellation, fill timing and position management. Map each to its existing governed authority and resolver input. Unknown ownership or incompatible timing is a blocker for implementation.

Implement a distinct compatibility profile that transfers those existing engine decisions into the resolver. Preserve the existing comparison arm's interpretation for deliberate experiments; do not silently redefine it. Keep order, risk and execution ownership stable until an explicitly scoped later change.

Move decisions in coherent dependency groups with a parity checkpoint after each group. Acceptance requires no unexplained per-candle decision differences and the same orders, cancellations, fills and trade ledger on identical inputs/configuration. Validate at least two configured instruments with sufficient warmup and targeted boundary scenarios: parent rollover, session gap, invalidation, repeated/competing transitions, resting-order cancellation, and same-candle ordering. Numerical fields retain baseline precision/tolerance; do not relax tolerances to conceal a changed decision.

Any intentional semantic correction is a separately declared behavior change with rule evidence, an explicit expected difference and a governed finding/contract update. It cannot be bundled into a parity-preserving migration.

## Implementation sequence and release boundary

1. Complete the capture and candle comparison record; resolve material feed/context differences for the chosen review cases.
2. Prepare canonical-data rendering or a replay surface with a strict as-of cutoff and necessary parent/warmup context.
3. Run day-wise narrated review and align engine/resolver traces on the same data.
4. Approve rule adjudications and inventory all engine decisions/consumers; create a runtime change impact manifest.
5. Implement the compatibility profile in small groups and run parity checkpoints.
6. Retain the original route for rollback until required parity and semantic evidence pass. Production promotion remains a separate authorized action.

Do not use screenshot agreement to establish fills, broker execution or profitability. Do not call this implementation complete while narration, canonical-input alignment and runtime parity remain pending.
