# Threshold knob triage — STORY-85.7 (L-G)

Status: source review and lane checks complete; construction verdict is recorded in the completion manifest. Date: 2026-10-18.
Base: `ad4ee55711e186c6e0e4cf3ae213401266a009c9`, branch `lane/wp85-lg`.
Class: DOCUMENTATION_ONLY (advisory research inventory plus its coverage test).

## Verified input claims

| Claim | Source / check | Verdict |
| --- | --- | --- |
| The catalog emits 769 NEEDS_ID rows in this worktree. | `threshold_catalog.build_catalog(include_reachability=False)["summary"]`: n_rows=794, n_needs_id=769, n_bound=25. | CONFIRMED |
| Engine intent uses 0.3 / 0.7 / 5 / 0.6. | `src/config_layer/crt_engine_v2.py:2613` and `src/config_layer/crt_engine_v2.py:2617`. | CONFIRMED |
| build_trade stamps 0.005 / 0.015. | `src/config_layer/crt_engine_v2.py:2736`, `src/config_layer/crt_engine_v2.py:2740`, `src/config_layer/crt_engine_v2.py:2742`. | CONFIRMED |
| Runner accounting also has a declared fraction on the ledger rail. | `src/runtime/backtest_v2.py:3267` reads `execution_planner.partial_tp_fraction`; the engine close helpers still multiply by 0.5. | CONFIRMED overlap candidate; equivalence UNVERIFIED |

The claims above were checked against local source, not inferred from the lane prompt or a
session summary. The optional reachability join changes config annotations, not NEEDS_ID membership.
The active pointer read for catalog construction was `configs/production/ACTIVE_VERSION`:
`v2_htfcrt_2026_08`. An active source literal is a value at that site, not evidence that its
branch executes for a particular run.

## Review contract

The primary reviewed artifact is [threshold_knob_triage.jsonl](threshold_knob_triage.jsonl).
Every input threshold_id has exactly one record. Each record preserves the catalog fingerprint,
literal value, enclosing function, source file:line, exact stripped source line and the SHA-256
of that source file. This is a frozen human/source review, not an automatically regenerated
classification. Any source-file byte change conservatively requires reviewing freshness again.

- REAL_KNOB: an explicit policy cutoff, weight, floor, cap or scale with an identified effect.
- STRUCTURAL: fixed formula/domain/encoding constants, absence defaults/sentinels, counters,
  indices, units, named statistical definitions, formatting and operational resource guards.
- CONFIG_SHADOW: requires an identified config key and reader plus evidence of the same behavior.
- UNCLEAR: source alone does not settle the intended policy/ownership; the exact missing evidence
  remains in the record.

Zero defaults are classified as absence/initialization behavior, not recommended as search
parameters. A positive numerical floor is not assumed structural merely because it guards a
division. Score-domain bounds [0,1], direction signs, complement-to-unity, the EMA kernel, the
squared Gaussian kernel and the defined symmetric triangular depth kernel remain structural.
A spread guard multiplier or an explicitly selected score scale is a behavioral policy.

Every REAL_KNOB has `existing_id=NEEDS_ID` and `binding_status=UNVERIFIED`. This means this review
does not establish a registered identity binding; it is not an assertion that the entire ontology
lacks any related quantity. Feature ids on inputs are not automatically ids for their thresholds.
No new FM/SP/SEM identities are created. No semantic EQUAL claim is made, so no synthetic/XAUUSD
equivalence run is claimed. Numeric coincidence with a config value is insufficient for a shadow
verdict. In particular, breakout body 0.6 is not silently bound to confirmation_body_min.

The 52 knob_group names are review grouping labels, not ontology ids. Separate roles with equal
values stay separate (body versus ATR weights; risk cap versus score-to-risk gain). Only mirrored
sites/branches implementing the same parameter role share a group. Engine intent and planner intent
stay in different groups: their input names and momentum treatment differ.

## Counts by verdict

| Verdict | Count |
| --- | ---: |
| REAL_KNOB | 59 |
| STRUCTURAL | 706 |
| CONFIG_SHADOW | 0 |
| UNCLEAR | 4 |
| TOTAL | 769 |

CONFIG_SHADOW=0 means no equivalence claim passed the evidence requirement in this review.
The three runner-share candidates remain UNCLEAR rather than being bound by their shared value.

## Counts by file

| File | REAL_KNOB | STRUCTURAL | CONFIG_SHADOW | UNCLEAR | TOTAL |
| --- | ---: | ---: | ---: | ---: | ---: |
| src/config_layer/crt_constructor.py | 0 | 23 | 0 | 0 | 23 |
| src/config_layer/crt_engine_v2.py | 30 | 146 | 0 | 4 | 180 |
| src/config_layer/execution_planner.py | 6 | 26 | 0 | 0 | 32 |
| src/core/gate_intelligence.py | 18 | 71 | 0 | 0 | 89 |
| src/core/ultron_risk_gate.py | 1 | 17 | 0 | 0 | 18 |
| src/runtime/backtest_v2.py | 4 | 388 | 0 | 0 | 392 |
| src/runtime/live_engine_hook.py | 0 | 35 | 0 | 0 | 35 |

The inventory contains no NEEDS_ID rows from the other scanned decision-chain modules at this base;
this is not a claim that those modules contain no constants. The catalog decides the input universe.
Nested dict/tuple values and conditional-expression literals that the scanner does not emit are
outside this triage. The test derives its expected ids from the live scanner rather than assuming 769
forever.

## REAL_KNOB groups

- decision: 38 occurrences.
- trade_metadata: 6 occurrences.
- diagnostic: 12 occurrences.
- input_validation: 1 occurrence.
- legacy_helper: 2 occurrences.

Diagnostic knobs change telemetry or warnings; trade_metadata stamps are not automatically the
ledger's position-sizing authority. Legacy helper knobs are scoped to the cited helper. Actual
runtime activation, calibration and profitability remain UNVERIFIED. Every search_range is null,
range_status is UNDECLARED, and no grid or recommended range is supplied.

| knob_group | Current source value | Unit | Effect scope | What it gates/scales | Reviewed occurrences |
| --- | --- | --- | --- | --- | --- |
| `engine.approval.double_sweep_bonus` | 0.1 | score | decision | Bonus added to approval score for a double-confirmed sweep. | `TH-c81e0297ec` (`src/config_layer/crt_engine_v2.py:2447`) |
| `engine.approval.off_session_penalty` | 0.1 | score | decision | Penalty subtracted from approval score when the reference candle has zero time score. | `TH-aa780a91fc` (`src/config_layer/crt_engine_v2.py:2442`) |
| `engine.breakout.atr_saturation` | 3 | ATR multiples | decision | Wick-size/ATR level at which the breakout ATR component saturates. | `TH-a5a22e5db3` (`src/config_layer/crt_engine_v2.py:2155`) |
| `engine.breakout.atr_weight` | 0.5 | weight | decision | Weight of the ATR component in the breakout score. | `TH-ac6ce522d0` (`src/config_layer/crt_engine_v2.py:2156`) |
| `engine.breakout.body_weight` | 0.5 | weight | decision | Weight of the body-ratio component in the breakout score. | `TH-841abd4135` (`src/config_layer/crt_engine_v2.py:2156`) |
| `engine.confirmation.displacement_scale` | 1.5 | ATR multiples | decision | Displacement size at which the soft-confirmation displacement component saturates. | `TH-28267e3622` (`src/config_layer/crt_engine_v2.py:2278`) |
| `engine.intent.breakout.body_min` | 0.6 | body/range fraction | decision | Minimum body ratio for breakout intent. | `TH-74c0f915df` (`src/config_layer/crt_engine_v2.py:2617`) |
| `engine.intent.pullback.lower` | 0.3 | fraction | decision | Lower inclusive bound on cached displacement_retrace for pullback intent. | `TH-819c902f26` (`src/config_layer/crt_engine_v2.py:2613`) |
| `engine.intent.pullback.recency` | 5 | bars | decision | Maximum candles_since_sweep permitted for pullback intent. | `TH-1c5c4fa65c` (`src/config_layer/crt_engine_v2.py:2613`) |
| `engine.intent.pullback.upper` | 0.7 | fraction | decision | Upper inclusive bound on cached displacement_retrace for pullback intent. | `TH-0c7c06ec75` (`src/config_layer/crt_engine_v2.py:2613`) |
| `engine.sweep.base_score` | 0.6 | score | decision | Base sweep score before double-sweep bonus and proximity penalty. | `TH-37315083d6` (`src/config_layer/crt_engine_v2.py:2145`) |
| `engine.sweep.proximity_penalty_cap` | 0.2 | score | decision | Maximum overshoot/range penalty applied to the sweep score. | `TH-e9102b0bde` (`src/config_layer/crt_engine_v2.py:2149`) |
| `engine.time_score.overlap_count` | 2 | sessions | decision | Session match count required for the maximum time score. | `TH-d4eb34086e` (`src/config_layer/crt_engine_v2.py:2182`) |
| `engine.trade.default_risk` | 0.01 | capital fraction | trade_metadata | Default risk_pct for a Trade instance whose caller omits the field. | `TH-502b940bae` (`src/config_layer/crt_engine_v2.py:238`) |
| `engine.trade.risk_cap` | 0.015 | capital fraction | trade_metadata | Upper bound on the fallback risk_pct stamp. | `TH-d083c5c79c` (`src/config_layer/crt_engine_v2.py:2740`) |
| `engine.trade.risk_floor` | 0.005 | capital fraction | trade_metadata | Minimum risk_pct stamped onto the constructed trade, including no-band and no-score branches. | `TH-d0b3fb527a` (`src/config_layer/crt_engine_v2.py:2736`); `TH-136cf1db91` (`src/config_layer/crt_engine_v2.py:2742`); `TH-3c15bd16e1` (`src/config_layer/crt_engine_v2.py:2740`) |
| `engine.trade.risk_gain` | 0.015 | capital fraction per score | trade_metadata | Scale converting the risk score to the fallback risk_pct stamp. | `TH-e4e6693138` (`src/config_layer/crt_engine_v2.py:2740`) |
| `gate.intent.breakout.body_weight` | 0.5 | weight | decision | Weight of body ratio in the component score. | `TH-d5e37f7799` (`src/core/gate_intelligence.py:244`) |
| `gate.intent.breakout.displacement_scale` | 3 | displacement/ATR ratio | decision | Displacement strength at which the BREAKOUT component saturates. | `TH-0d746a7ce1` (`src/core/gate_intelligence.py:243`) |
| `gate.intent.breakout.displacement_weight` | 0.5 | weight | decision | Weight of displacement quality in the component score. | `TH-7f31d0063a` (`src/core/gate_intelligence.py:244`) |
| `gate.intent.pullback.depth_weight` | 0.6 | weight | decision | Weight of triangular depth quality in the PULLBACK score. | `TH-a28ce5600e` (`src/core/gate_intelligence.py:251`) |
| `gate.intent.pullback.recency_scale` | 10 | bars | decision | Candles-since-sweep scale over which pullback recency decays to zero. | `TH-d2471a1df9` (`src/core/gate_intelligence.py:250`) |
| `gate.intent.pullback.recency_weight` | 0.4 | weight | decision | Weight of recency in the PULLBACK score. | `TH-8e9b0c0f00` (`src/core/gate_intelligence.py:251`) |
| `gate.intent.sweep.double_weight` | 0.5 | weight | decision | Weight of double-sweep flag in the component score. | `TH-6faccefb51` (`src/core/gate_intelligence.py:254`) |
| `gate.intent.sweep.single_weight` | 0.5 | weight | decision | Weight of sweep flag in the component score. | `TH-3e88258d68` (`src/core/gate_intelligence.py:254`) |
| `gate.liquidity.sweep_weight` | 0.5 | weight | decision | Weight of sweep extent in the component score. | `TH-2471631734` (`src/core/gate_intelligence.py:319`) |
| `gate.liquidity.volume_saturation` | 2 | volume/mean-volume ratio | decision | Relative-volume scale at which the volume component saturates. | `TH-72d826ea0e` (`src/core/gate_intelligence.py:311`) |
| `gate.liquidity.volume_weight` | 0.5 | weight | decision | Weight of volume quality in the component score. | `TH-32f34e8e88` (`src/core/gate_intelligence.py:319`); `TH-3f941a2d1f` (`src/core/gate_intelligence.py:314`) |
| `gate.structure.alignment_weight` | 0.6 | weight | decision | Weight of EMA alignment in structure quality. | `TH-16718d3087` (`src/core/gate_intelligence.py:341`) |
| `gate.structure.displacement_scale` | 3 | displacement/ATR ratio | decision | Displacement strength at which structure quality saturates. | `TH-9fe93de747` (`src/core/gate_intelligence.py:339`) |
| `gate.structure.displacement_weight` | 0.4 | weight | decision | Weight of displacement quality in structure quality. | `TH-0bb5254a6a` (`src/core/gate_intelligence.py:341`) |
| `gate.volatility.decay_width` | 2 | bar-range/ATR ratio | decision | Width of the descending volatility-quality limb. | `TH-c811ee6e53` (`src/core/gate_intelligence.py:284`) |
| `gate.volatility.peak` | 1 | bar-range/ATR ratio | decision | Bar-range/ATR breakpoint and origin of the descending volatility-quality limb. | `TH-b8275c5a39` (`src/core/gate_intelligence.py:284`); `TH-dbf6e799b2` (`src/core/gate_intelligence.py:284`) |
| `legacy_backtest.signal.long_cutoff` | 0.5 | model score | legacy_helper | Minimum score for a long signal in the legacy run_backtest helper. | `TH-6cdc4e6a95` (`src/runtime/backtest_v2.py:4980`) |
| `legacy_backtest.signal.short_cutoff` | -0.5 | model score | legacy_helper | Maximum score for a short signal in the legacy run_backtest helper. | `TH-c562b017a8` (`src/runtime/backtest_v2.py:4980`) |
| `planner.entry.sweep_offset` | 0.1 | ATR multiples | decision | Offset from the swept low/high used for a liquidity-sweep limit entry. | `TH-9b98750104` (`src/config_layer/execution_planner.py:473`); `TH-0e4ada1639` (`src/config_layer/execution_planner.py:476`) |
| `planner.intent.breakout.body_min` | 0.6 | body/range fraction | decision | Minimum body ratio for breakout intent. | `TH-9dd1bf8264` (`src/config_layer/execution_planner.py:429`) |
| `planner.intent.pullback.lower` | 0.3 | fraction | decision | Lower inclusive bound on planner retest_depth for PULLBACK intent. | `TH-459e7eb225` (`src/config_layer/execution_planner.py:423`) |
| `planner.intent.pullback.recency` | 5 | bars | decision | Maximum candles_since_sweep permitted for pullback intent. | `TH-b30ad1755e` (`src/config_layer/execution_planner.py:424`) |
| `planner.intent.pullback.upper` | 0.7 | fraction | decision | Upper inclusive bound on planner retest_depth for PULLBACK intent. | `TH-ce9ab4c8e1` (`src/config_layer/execution_planner.py:423`) |
| `telemetry.age_drift.notice` | 0.1 | relative age difference | diagnostic | Relative age drift above which an integrity event is emitted. | `TH-8f38c00f21` (`src/config_layer/crt_engine_v2.py:546`) |
| `telemetry.age_drift.warning` | 0.25 | relative age difference | diagnostic | Relative age drift above which the integrity event becomes WARNING. | `TH-67536d8a95` (`src/config_layer/crt_engine_v2.py:547`) |
| `telemetry.dwell.minimum_sample` | 10 | episodes | diagnostic | Minimum dwell sample count for percentile reporting and unbounded-state detection. | `TH-d007c00864` (`src/config_layer/crt_engine_v2.py:869`); `TH-e54b7033b3` (`src/config_layer/crt_engine_v2.py:870`); `TH-2e4301252a` (`src/config_layer/crt_engine_v2.py:884`) |
| `telemetry.feature_zero.warning_divisor` | 2 | divisor | diagnostic | Divisor of feature count that sets the all-zero-feature warning threshold. | `TH-e3419d46b0` (`src/runtime/backtest_v2.py:1436`) |
| `telemetry.unbounded.median_multiplier` | 25 | multiplier | diagnostic | Multiplier of median dwell used for unbounded-state alerts. | `TH-0dabd03508` (`src/config_layer/crt_engine_v2.py:887`) |
| `telemetry.unbounded.p95_multiplier` | 3 | multiplier | diagnostic | Multiplier of the 95th-percentile dwell used for unbounded-state alerts. | `TH-05ab1d1eb7` (`src/config_layer/crt_engine_v2.py:887`) |
| `telemetry.would_expand.age_scale` | 3 | bars | diagnostic | Displacement-age scale in the counterfactual expansion score. | `TH-182cdd2f81` (`src/config_layer/crt_engine_v2.py:621`) |
| `telemetry.would_expand.age_weight` | 0.3 | weight | diagnostic | Weight of normalized displacement age in the counterfactual expansion score. | `TH-a611b0692e` (`src/config_layer/crt_engine_v2.py:621`) |
| `telemetry.would_expand.cutoff` | 0.55 | score | diagnostic | Score cutoff labeling a reset episode as would_expand. | `TH-4d2b94953f` (`src/config_layer/crt_engine_v2.py:643`) |
| `telemetry.would_expand.remaining_weight` | 0.15 | weight | diagnostic | Weight of remaining HTF-window share in the counterfactual expansion score. | `TH-feb4d5d7aa` (`src/config_layer/crt_engine_v2.py:624`) |
| `ultron.stop.spread_multiplier` | 2 | spread multiples | decision | Spread multiplier used to impose the effective minimum stop distance. | `TH-336ba6bef9` (`src/core/ultron_risk_gate.py:389`) |
| `validation.bar_interval.minimum_share` | 0.5 | interval fraction | input_validation | Minimum share of repeated timestamp intervals admitted by the modal bar-size check. | `TH-cb974500e3` (`src/runtime/backtest_v2.py:4610`) |

## UNCLEAR entries

| threshold_id | Source | Value | Reason | Missing evidence |
| --- | --- | --- | --- | --- |
| `TH-4d1583e45a` | `src/config_layer/crt_engine_v2.py:2848` | 0.5 | The source fixes the remaining runner to one half; the ledger independently reads execution_planner.partial_tp_fraction. Candidate: `execution_planner.partial_tp_fraction` (declared 0.5 at `configs/production/v2_htfcrt_2026_08.json:77`), reader `src/runtime/backtest_v2.py:3267`. The remaining share would be the complement, not automatically the config value. | Need a declared owner and the required behavior-field plus numerical equivalence proofs before calling this CONFIG_SHADOW or an independent tunable share. |
| `TH-c8f62017ca` | `src/config_layer/crt_engine_v2.py:2874` | 0.5 | The source fixes the remaining runner to one half; the ledger independently reads execution_planner.partial_tp_fraction. Candidate: `execution_planner.partial_tp_fraction` (declared 0.5 at `configs/production/v2_htfcrt_2026_08.json:77`), reader `src/runtime/backtest_v2.py:3267`. The remaining share would be the complement, not automatically the config value. | Need a declared owner and the required behavior-field plus numerical equivalence proofs before calling this CONFIG_SHADOW or an independent tunable share. |
| `TH-7ab5c8f94b` | `src/config_layer/crt_engine_v2.py:2899` | 0.5 | The source fixes the remaining runner to one half; the ledger independently reads execution_planner.partial_tp_fraction. Candidate: `execution_planner.partial_tp_fraction` (declared 0.5 at `configs/production/v2_htfcrt_2026_08.json:77`), reader `src/runtime/backtest_v2.py:3267`. The remaining share would be the complement, not automatically the config value. | Need a declared owner and the required behavior-field plus numerical equivalence proofs before calling this CONFIG_SHADOW or an independent tunable share. |
| `TH-c3e8fef038` | `src/config_layer/crt_engine_v2.py:999` | 0.001 | Positive denominator floor is used for diagnostic sweep fractions; source does not establish whether this is numerical protection or a calibrated minimum range. | Need the intended numerical-stability/tuning contract and instrument-scale justification for the 0.001 price floor. |

## Validation record

Baseline required documentation checks: 17 passed, 1 pre-existing stale-findings warning.
The read-only sandbox initially prevented pytest temporary-file creation; the same checks then ran
successfully with temporary-directory access. The impact validator returned `IMPACT: APPROVED`.

Post-build lane + required documentation checks: 36 passed, 1 pre-existing stale-findings warning
(19 new triage checks and 17 documentation checks). Command:
`D:\Tradelatest\venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_threshold_knob_triage.py tests/test_current_findings.py tests/test_doc_citations.py tests/test_topic_docs.py`.
Construction completion validation is recorded in the sibling governance completion manifest.
No engine/backtest run is required by this lane. Parity verdict:
NOT RUN — inventory/tests only; verify the final diff contains no src/config/catalog edits.
BTCUSD: DEFERRED by the lane contract; no corpus was loaded.

Coverage tests reject missing, duplicate and extra ids, invalid verdicts, stale evidence/values,
missing knob fields, invented bindings, declared ranges, unproved shadows, and UNCLEAR records
without missing-information details. An injected additional catalog occurrence must fail coverage.
Report totals and all listed REAL_KNOB/UNCLEAR occurrences are checked against the JSONL.

## Declarations and follow-on

- L-A owns registration. The REAL_KNOB groups above are the NEEDS_ID handoff; they are not registered
  definitions or executable thresholds.
- Resolve the four UNCLEAR records against owner/meaning contracts before assigning identities.
- 85.6 owns range declaration. The present review grants no tuning, production or promotion authority.
- The existing threshold catalog/pin and every src/config file remain read-only for this task.
- Governance manifests were explicitly authorized by the user in this chat. The lane's narrower
  owned-path restriction takes precedence over the general root-session-log write mandate; the
  session record is retained here in the owned report.

## Session record

📝 SESSION LOG ENTRY
Date: 2026-10-18 (Asia/Calcutta)
Topic: STORY-85.7 source-grounded threshold knob triage
Decision/Output: Reviewed all 769 NEEDS_ID occurrences: 59 REAL_KNOB (52 groups), 706 STRUCTURAL,
0 CONFIG_SHADOW, 4 UNCLEAR. Added the reviewed JSONL, report, coverage tests and authorized manifests.
Belief Update / ROI / Goal: Goal: identify real search parameters without inventing identities or ranges.
Belief: a numeric literal is insufficient evidence of tunability or config equivalence.
Knowledge ROI: isolate 52 policy groups and retain four explicit evidence gaps.
Action: validate coverage and hand declarations to L-A.
Open Questions: Four UNCLEAR records; identity bindings and ranges remain unverified/undeclared.
Next Step: L-A reviews the NEEDS_ID groups and resolves the four UNCLEAR records; ranges stay with 85.6.
