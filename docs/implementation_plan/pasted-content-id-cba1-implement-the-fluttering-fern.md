# Combined CRT engine/resolver construction: implementation plan

## Context

The CRT engine (`src/config_layer/crt_engine_v2.py`, `process_candle` ~3629–4407) and the CRTStateResolver (`src/features/crt_state_resolver.py`, `_resolve_from_features` ~1641–1831) each build the same CRT setup with their own memory, ordering and inputs. The design record (`userinvestigation/crt_combined_design_20261016.jsonl`) and your instruction ask for one combined constructor:

- the resolver's declarative schema
- shared transition operations
- one setup-memory owner
- the engine's existing confirmation, trade and position services

Active production stays on `decider="engine"`. `ACTIVE_VERSION` is not touched.

Today's starting state (other sessions' uncommitted work, which I will reuse and not overwrite):

- `config_layer/expansion_geometry.py` and `reset_geometry.py` are already extracted. The engine and resolver both call them.
- `market_crt_states.yaml` has `continuous_disp_to_expansion: true` as of today. Its consumers are the resolver (`:1756`), `tests/test_crt_state_resolver_b1h_polish.py`, and research scripts that assume `false` (`crt_parity_report.py`, `crt_parity_sweep.py`, `retest_divergence_probe.py`, `phase1_*`).
- `_found_retest_from_resolver` has two fixes in progress: trade liveness and keeping the original HTF clock.
- The resolver has a retrace/extension reset, `pending_sweep_*` memory and shadow-resume index restoration.

Known conflicts this plan must settle:

- **SP-003** (`market_ontology.yaml:7053`): the text says `|close-reference|` and `min(...)` ceiling. The code (`retest_geometry.py`) uses signed depth from the frozen boundary and a `max(...)` ceiling. OQ7 is recorded as deferred.
- **Expansion expiry**: the engine expires at age `>` the limit (`crt_engine_v2.py:4046`). The resolver expires at `>=` (`_check_expired`, `:2423`).
- **Founding-sidecar cache key**: `charts/resolver_overlay.cache_dir` is keyed only on instrument, corpus sha and variant. It ignores the construction and config identity.
- **EXECUTION on the resolver**: it is a score lookup on keys that are not in `CANONICAL_FEATURES` (GAP-RESOLVER-001). RESOLUTION is a RANGE-predicate heuristic (`_check_resolution`).

**Your decisions:**

- Commit only my own hunks per batch with `git add -p`. Stop and ask if my edits share a hunk with another session's.
- **Pause after batch 3** for review.
- Validation runs only on **BTCUSD H4, about 2 months**: `data/research/btc_mt5_pool_20261014/BTCUSD_H4.csv` (360 bars, 2026-08-15 → 2026-10-13, clock `mt5_icmarkets_xau`), using the shadow registry `v2_htfcrt_btcusd_shadow_2026_10`. Gross only (BTCUSD costs are not measured), no full-corpus runs.

## Target architecture

```
candles + resolver_supply (features) + parent context
        ↓  ConstructionInput  (explicit units, availability timestamps, ATR producer id)
CRTConstructor(profile, rules)          ← market_crt_states.yaml `construction_policy` (validated)
  ├─ crt_transition_ops (closed op registry: expansion/reset/retest geometry + newly extracted ops)
  └─ SetupContext (ONE owner: range, sweep, displacement, expansion, retest, shadow, indices, ts, reset bookkeeping)
        ↓  ConstructionStep {intermediate transitions[], display_state, rejections[], SetupHandover?}
engine services (unchanged): _commit_retest → soft-confirmation (UltronRiskEngine) → ExecutionEngine.build_trade / update_trade / exits
        ↓  EXECUTION / RESOLUTION = actual TRADE_OPENED / position-close events
```

### New modules (all under `src/config_layer/`, next to the existing geometry helpers)

- **`crt_transition_ops.py`: closed operation registry.** Ids map to pure functions with no state and no I/O. It reuses `evaluate_displacement_to_expansion`, `evaluate_retrace_extension` and `evaluate_retest_geometry`, and adds the remaining extracted checks:
  - sweep founding decision
  - sweep → displacement checks (out of `try_sweep_to_displacement` `:1201–1528`, keeping every guard id and failure reason)
  - shadow direction match and shadow TTL tick
  - HTF-clock / gap reset decision (out of `ResetLogic.should_reset`, including SWEEP/EXPANSION/RETEST protection)
  - sweep age
  - expansion TTL, with `boundary ∈ {gt_engine, ge_legacy_research}`

  Each op returns a reason and evidence. Callers own tracing.
- **`crt_setup_context.py`: `SetupContext` dataclass.** It holds the setup memory now spread over `EngineState`. `EngineState` keeps its attribute names as properties that delegate to the context, so the ~4,500-line engine does not churn and there is still exactly one owner.
- **`crt_constructor.py`: `CRTConstructor`.**
  - `step(inp) -> ConstructionStep` runs the RANGE→RETEST structural dispatch in the declared priority.
  - It records every intermediate hop (for example SHADOW_PENDING→SWEEP→EXPANSION) separately from the final displayed state. A collapsed display is never turned into an identity edge.
  - Profiles: `engine_compatible`, the extraction baseline, and `combined`, which adds the stricter input obligations at the adapter boundary.
- **`crt_construction_schema.py`: closed validator** for the rule schema. It checks:
  - rule kind ∈ {founding, dwell, termination, observation, confirmation_event, position_event}
  - `priority`, `op` ∈ registry, `required_inputs`, `supported_modes`
  - `on_missing` ∈ {reject, legacy_skip}. `legacy_skip` is allowed only on a profile that declares a versioned compatibility mode.

  It does not use eval, Python in YAML, or formulas in YAML.

### Configuration and identity

- `market_crt_states.yaml` gets a new `construction_policy:` block with its own `schema_version`, registered in `docs/governance/schema_version_registry.json` per `SCHEMA_EVOLUTION_CONTRACT.md`. The standalone `states:` block is unchanged.
- `crt_state_identity.yaml` gets a new `constructors.combined` entry:
  - Tier 2: bindings, policy pointer, op refs.
  - Tier 3: capabilities, with dependencies on engine services declared as borrowed. `constructors.resolver` capabilities and gaps stay as they are.
  - Recompute the resolver `constructor_id` with `scripts/maintenance/gen_crt_state_identity.py`, because the `continuous_disp_to_expansion` flip changed its construction. Add a note that occupancy and parity claims from before 2026-10-16 do not carry over.
- `setup.decider` gains `"combined"` in `config_layer/setup.py` `DECIDERS` and in `runtime/backtest_v2.py:432`. The active config stays on `engine`.
- `combined` + `resting_order` raises a `ValueError` at setup validation: unsupported.
- **ATR producer contract** `engine_sma_true_range_v1`: the engine's `state.atr_abs`, with period `atr_period`, SMA of true range, a warmup of `period` bars, aligned at bar close and available at the decision bar.
  - The combined path uses this producer, so no equivalence claim is needed.
  - The resolver's FM-074 (`atr × close`) stays a separate, declared producer. Matching units does not make them equivalent.

## Batches

### B0: Preflight, manifest, authority conflicts, baseline
1. Run `git status`, `git stash list` and the interpreter check. Record the SHA-256 of every uncommitted file I build on.
2. Write `docs/governance/build_manifests/CH-crt-combined-constructor.impact.json` with these classes:
   - RUNTIME_DECISION_PATH_CHANGE
   - SEMANTIC_REGISTRY_CHANGE
   - RUN_IDENTITY_CHANGE (cache identities)
   - TRACE_OBSERVATION_JOIN
   - DEAD_CODE_REMOVAL (B7)
   - DOCUMENTATION_ONLY

   Run `construction_protocol.py validate-impact`. Any blocking UNKNOWN means STOP.
3. Resolve the blocking authority conflicts:
   - **SP-003 / OQ7.** Rewrite `mathematical_definition` and `formula` as signed directional depth from the frozen boundary (LONG `close−l_ref`, SHORT `h_ref−close`), ceiling `max(retest_depth_max·range, retest_atr_depth_fraction·atr_abs)`, floor `retest_min_depth_atr_fraction·atr_abs`, plus the FM-028 strength check. Mark OQ7 resolved (signed) in `concept_contracts.yaml`, with the CORRECTED history kept. Keep `definition_deferred` for SP-003 with its reason narrowed to the v1 operator set only. Visual-pool retest stays its own founding (SPP note), unchanged.
   - **Expiry boundary.** Declare `gt_engine` for engine-compatible and combined, and `ge_legacy_research` for the standalone resolver variant.
   - **Switch versioning.** Record the standalone resolver's `continuous_disp_to_expansion: true` in its parameterization and recompute its constructor_id.
4. Record a **baseline** on the current tree with BTCUSD H4 and `decider=engine`, through `research/bar_pipeline/engine_trace.run_engine_trace`/`BacktestRunner`. Store it under `results/combined_crt/baseline_<utc>/` (gitignored, D: drive):
   - `events.jsonl`, i.e. the transitions, rejection reasons and resets
   - the trade ledger and summary
   - a manifest with the corpus sha, row count, config hash and tree-file hashes

   Also record the standalone resolver occupancy on the same corpus. First print the data path and row count. Report it if warmup leaves too few bars.

### B1: Extract shared ops; engine behavior unchanged
- Move the remaining structural decision checks into `crt_transition_ops`. Engine methods become thin wrappers that keep guard ids, `failure_reason` strings, telemetry and `_transition` commits.
- Add unit tests per op: boundaries, failure order, NONE direction.
- Gate: the BTCUSD H4 rerun equals B0 byte-for-byte (transitions, rejection reasons, ledger). Also `tests/test_expansion_geometry.py`, `test_reset_geometry.py`, the retest geometry tests, `test_shadow_ttl_lifecycle.py` and the engine/CRT invariant tests.

### B2: SetupContext and constructor; engine still unchanged
- Add `SetupContext` and the `EngineState` property delegation.
- Add `CRTConstructor` with the `engine_compatible` profile. `process_candle`'s RANGE→EXPIRED structural branches (`:3781–4108`) call `constructor.step()` behind `decider=="engine"`. Reset precedence, the [DEADLOCK FIX] same-candle fall-through, `retest_stop_guard`, RETEST priority over EXPIRED, and shadow hops keep their current order.
- `_commit_retest` stays the commit boundary. Trade management and soft confirmation stay where they are.
- Tests: ordering, intermediate shadow hops, retest-vs-expiry on the same bar, TTL equality (`age == max` does not expire under `gt_engine`), HTF/gap protection and shadow-memory restore.
- Gate: BTCUSD H4 equals B0 byte-for-byte.

### B3: Rule schema and validator → **CHECKPOINT (pause for review)**
- Add the `construction_policy` block declaring the engine-compatible order, and `crt_construction_schema.py`.
- Test that the declared priority order equals the order the constructor actually runs: the schema drives dispatch, it is not decoration.
- Test that a malformed policy, an unknown op, or `legacy_skip` without a versioned compat mode each fail validation.
- Rerun the B0 parity. Run `construction_protocol.py check` and the governance floor. Report results, including pre-existing reds measured before my edits.

### B4: Combined constructor and handover (after approval)
- Add the `constructors.combined` identity (Tier 2 and Tier 3) and `decider="combined"`.
- Adapter boundary obligations, with a named rejection for each:
  - direction is known LONG/SHORT (`combined_direction_unknown`)
  - ATR is finite and > 0 (`combined_atr_unavailable` / `_nonfinite` / `_nonpositive`), never coerced to 0
  - required prices are finite
  - founding references and candle provenance are present
  - every input timestamp ≤ the decision bar (`combined_input_from_future`)
- Add `SetupHandover`: founding refs, direction, sweep/displacement candle identity as index plus timestamp, availability timestamp and construction_id. It goes straight to `_commit_retest`, then soft confirmation, then `build_trade`.
- EXECUTION and RESOLUTION on the combined path come from engine `TRADE_OPENED` and position-close events.
- Ground EXECUTION with `query_semantic_os --ground --kind CONCEPT`. If it does not come back GROUNDED, record an UNKNOWN node and do not claim it resolved.
- Tests:
  - every rejection reason
  - founding again after a closed position
  - confirmation and trade behavior after handover equal the engine path on the same setup
  - `resting_order` rejected

### B5: Resolver migration
- `CRTStateResolver(construction="combined")`: `resolve()` observes the `ConstructionStep` (state, counters, evidence, classification) and drops its own funnel, sticky overrides, independent TTL/shadow bookkeeping, EXECUTION score lookup and `_check_resolution`.
- The `standalone` mode keeps its funnel as a separately identified research constructor with isolated memory.
- `engine_state_to` / `engine_reset` move behind a new `features/crt_research_replay.py` (`ResearchReplayAdapter`). `resolve()` raises if they are passed in combined mode. Existing research callers move to the adapter.
- Test that `resolve_metadata` does not mutate anything: memory deep-equal before and after.

### B6: Consumers and caches
- `charts/resolver_overlay`:
  - `cache_dir` and `meta.json` gain a construction identity: constructor_id, policy schema_version, CRT config hash and `resolver_supply` SUPPLY_SET_ID.
  - `load_founding_map` and `load_cached_track` reject a mismatch as `stale_cache`.
  - The file founding map stays as the compatibility adapter for `decider="resolver"`.
- Migrate `backtest_v2` (combined wiring), `crt_bar_driver`, `runtime/crt_construction_trace.py`, `charts/chart_api.py`, `tools/feature_audit/resolver_ttl_data.py`, and the research scripts that pass `engine_state_to`.
- Test that a stale cache is rejected.

### B7: Retire superseded code, after callers have moved
- Only on the combined path, and only after a caller grep proves migration: the resolver's duplicated displacement/expansion calculations, the combined-path use of `_continuous_gates_pass` for EXECUTION, `_check_resolution`, and the engine's now-duplicated inline checks.
- Standalone-variant code stays because it is a declared research identity.

### B8: Sync
- Update `market_ontology.yaml` SP-003, `concept_contracts.yaml`, `crt_state_identity.yaml`, the schema registry, `docs/topics/crt-spine.md`, `docs/memory/engine-memory.md`, citation map/`path:line` fixes, a findings row if a conclusion changes, the `assistant_project.md` SESSION LOG and the completion manifest.
- Run `construction_protocol.py validate-completion`.

## Verification (BTCUSD H4, 2 months only)

- **Behavior-preserving batches (B1–B3):** the rerun equals the B0 baseline byte-for-byte on transitions, rejection reasons and the trade ledger.
- **Intentional changes (B4–B5):** run `decider=engine` against `decider=combined` and standalone-resolver occupancy before and after. Each difference is attributed to a declared change: input obligations, `gt` expiry, event-derived EXECUTION/RESOLUTION, or the switch flip. Counts only, gross only, no economic claim.
- **Tests:** targeted new and existing tests (listed per batch), then `python scripts/maintenance/check_governance_invariants.py --all` and `construction_protocol.py check` / `validate-completion`. Baseline reds are captured before my edits and reported separately.

## Completion report (at the end)

1. Functions removed, replaced, retained and added.
2. The 7 recorded questions and the source evidence for each.
3. Remaining divergences, unsupported modes and unknowns.
4. Capability changes and their validated scope.
5. Tests run and their results.
6. Actual churn against the 21–37 file / 1.5–3k line estimate.
7. Rollback boundaries: one commit per batch, `decider` stays `engine`.
8. Whether completion validation passed.

No claim of full merger, semantic closure, runtime eligibility or production readiness.
