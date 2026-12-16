# Lifecycle profile gaps: implementation closure

Scope: the three gaps reviewed against published decisions version 3. The owner's
clarification is **research context/Map B only; preserve and record frozen engine inputs**.
No engine feature vector, model, active parameter, published snapshot or market result is changed.

## SE-1: earlier-stage structural barrier

`research.study.lifecycle_profiles.freeze_se1_contract` declares a distinct SE-1 profile.
`walk_se1` accepts SWEEP, DISPLACEMENT, EXPANSION and RETEST entry units and delegates to
`research.state_entry.walk.walk_all`. It routes every stage through that module's existing
structural sweep-anchor branch; the original entry-stage identity is restored in the result.
No second stop/target formula or forward-bar loop is introduced.

Rules: transition-close entry; founding sweep extreme plus/minus 0.2 decision-bar price ATR;
TP2=2R, no partial; stop-first; gap fills, component cost and swap remain canonical. ATR uses
the existing causal `atr_at`, a 14-TR simple mean, with complete history required; unrelated
event/founding ATR values are not silently substituted. Stops on the wrong side are refused
by the canonical geometry guard. Entry-bar wicks cannot exit a trade.

The stage-0 report explicitly defines the one-day horizon as **96 observed M15 bars**. It is
not 24 elapsed hours across closures. Incomplete future data is censored rather than converted
to a shorter fake trade. Occupancy uses the existing `evaluate.overlap_count`: the exit bar
remains occupied. Each entry stage is a separate hypothesis; long and short occupancy is
separate within each stage. `count_se1` exposes counts and drops only, not returns or payout.

## B-1: accepted benchmark, not identical execution

`freeze_b1_contract` binds a positive finite **initial risk/ATR multiplier** from the reference
trade to its exact target contract fingerprint. `walk_b1` selects every ATR-ready bar in the
declared UTC window and direction and uses canonical fixed-ATR geometry at that multiplier,
the declared horizon, TP2=2R and the same measured cost/calendar authorities. Reference paths
overlap intentionally; this is the accepted all-bar benchmark, not a bookable portfolio.

`require_b1_benchmark` checks cohort, costs, configuration, source and policy identity. It returns
`execution_equivalent=false`, retaining the stated engine-invalidation/timeout limitation.
`require_comparable` is unchanged: engine/SE-1 and B-1 cannot masquerade as the same execution
basis. B-1 exposes the canonical mean and count, not IID significance claims for overlapping
reference paths. The horizon must be declared before outcomes; never use realized duration.
Engine open-at-limit behavior remains its canonical censoring policy.

## Quarantine scope and frozen engine boundary

`configs/research/lifecycle_calibration_round1.json` records the accepted base version/file hash,
three-parameter grid, SE-1 horizon, stage-2 counts-only rule, stage-3 approval gate, and the
owner-confirmed scope. The nine direct exclusions are FM-025/077/099/254/079/080/256/257/325.

`input_selection` now has an explicit `lifecycle_round1` input profile; ordinary FM-study admission
remains separate. The profile excludes all nine on every study timeframe. Dependency descendants
are excluded too: FM-026 cannot reintroduce FM-025 through its proximity transform. Known FM IDs,
names, vector transports and aliases are covered. `round1_feature_frame` returns only timestamp
and admitted FM transports, not the raw full engine frame. Exclusion reasons and profile identity
are recorded in metadata and window reports.

`round1_context` returns a new research mapping and never edits the original input mapping.
`round1_policy_packet` records the engine's trained feature order and the zone-registry file hash,
including the context-quarantined names that the unchanged engine retains. The active gate's
FM-025 dependency is therefore explicit, not falsely classified as an absent consumer.
`freeze_round1_engine_contract` binds that policy to the full-engine measurement. SE-1 and B-1
also carry it. Source fingerprints include the core/engine consumer code as well as the
feature, configuration and execution packages.

## Validation, readiness and commit boundary

Synthetic regression cases cover both directions at all four earlier stages, distinct sweep and
displacement anchors, causal ATR, entry-bar exclusion, stop-first spanning bars, occupancy,
censoring, B-1 risk matching and scope refusal, changed costs/cohorts, every direct exclusion on
every timeframe, dependency propagation, Map-B projection and unchanged engine inputs.
Final counts and required-check results are recorded in the completion manifest and task artifact.

These three implementation gaps are closed when those checks pass. This does **not** run stage 1,
the 27-point frequency grid, profit scoring or GPU work. The accepted S0-C commit prerequisite
is still separate: a mixed working tree and uncommitted ruler/repairs must not be represented as
a clean committed stage-1 baseline. No unrelated edits are staged or committed by this closure.
Whole-tree construction completion may remain BLOCKED even with scoped checks green.

The published v3 HTML remains byte-identical (SHA-256
`9724f5b92f0e1bc2e4c3a6dd1b3787f4cd310443306266a004b9d185393f8a2b`).
Only the source decision page receives the new clarification and current implementation status;
it has not been republished. Earlier accepted answers remain in the response log.
