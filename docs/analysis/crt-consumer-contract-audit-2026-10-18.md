# CRT consumer contract verification — 2026-10-18

Result: selected research routes have verified bounded coverage; consumer-wide production certification remains OPEN. This audit changes no runtime, configuration, schema, tests or production selection.

## Evidence and limits

HEAD inspected: 8fcf801ba5e4ee2a4953ae28c9819773051f8453. The shared working tree contains additional uncommitted work; evidence is for the observed files, not a clean committed release. Existing synthetic tests executed: **252 passed, 3 failed in 45.18s**. No corpus study, live loop, broker call or replay over market history was run.

The 12 test targets cover run identity, CRT package identity, full synthetic runner integration, replay source/admission, handover, confirmed positions, shared resolver/trace/chart, recorded foundings and one-position protection. Shared-native full-run identity coverage does not by itself prove a complete native trade lifecycle on every configuration.

## Actual consumer matrix

| Consumer | Route identity evidence | Execution contract evidence | Verdict |
|---|---|---|---|
| Explicit BacktestRunner.use_shared_construction | Checks engine/M15/entry semantics, selects strict constructor and shared adapter, binds configuration/features/capabilities/code/feed before reporting | Shared context, prepared-bar sequencing, strict handover and confirmed-position tests pass | VERIFIED within synthetic coverage; production false |
| Explicit BacktestRunner.use_recorded_foundings | Source run/policy/corpus and artifact hashes bind an immutable typed schedule; receiving run binds selected route and actual feed | Admission/commit tests plus full synthetic two-episode execution and rejection cases pass | VERIFIED within synthetic coverage; three lower-level source tests remain failing |
| RunIdentity.can_join and validate-join CLI | Reject absent/invalid/different bound packages, route mismatches and dataset relabeling; preserve UNVERIFIED denial | Identity join only; does not grant execution permission | VERIFIED gate; not integrated consumer-wide |
| Direct engine/shared adapter invocation | Host, constructor and bar-sequence checks exist; calling the engine adapter alone does not create a run binding | Engine owns reset, approval, position services; adapter rejects position/confirmation dispatch | PARTIAL: caller must establish run identity |
| Shared construction trace and chart | Run/instrument/timeframe/corpus, consistent row configuration and policy checks; no composed package gate in chart reader | Recorded structural-step evidence; never advances resolver or certifies position closure | EVIDENCE ONLY; not route-certified |
| Recorded founding chart reader | Manifest/corpus/event run and packet integrity/policy checks | Reader explicitly grants no replay authority; runtime source binding and replay admission are separate | EVIDENCE ONLY |
| Legacy resolver chart/cache and default mode-C sidecar | Resolver cache remains keyed by instrument/corpus/variant; default mode-C loads the legacy founding map | Historical route; not typed-source admission or complete CRT package identity | UNMIGRATED |
| Ordinary runner CLI, factory and caller wrappers | Source inventory finds no selection of either opt-in runner route outside its definitions; defaults do not create CRT binding | Existing runner behavior remains; no composed certification inferred | UNMIGRATED |
| Feature-only resolver research consumers | Instantiate independent CRTStateResolver or create_resolver; no composed package binding | Research state interpretation, not position lifecycle authority | UNMIGRATED / separate declared use |
| Live hook / live rail / scoring EngineRunner | Live hook invokes EngineRunner, which imports engines.crt_engine.compute; optional CRTShadowEngine is a separate driver path. Neither establishes the composed run binding | Planner/risk/order path differs from the selected backtest routes | SEPARATE PATH; not certified by these tests |

## Reproduced consumer gap

A temporary synthetic shared-chart fixture rendered RECORDED:shared_constructor/schema3 both before and after adding an invalid manifest identity.crt_run_binding (invalid schema, recorded_replay route and fabricated package digest). Its returned display was identical.

This proves the current chart reader ignores that extension. It does not claim that legacy display violates its existing contract, nor that historical artifacts should be silently upgraded. Production route certification needs an explicit bound-consumer policy with a separate legacy/unbound evidence status.

## Failing tests retained

1. tests/test_crt_replay_source.py::test_actual_runner_source_selection_uses_typed_reader_without_csv_fallback — object.__new__ fixture omits _shared_construction_selected.
2. tests/test_crt_replay_source.py::test_runner_binding_and_actual_driver_process_form_typed_pipeline — same incomplete fixture initialization.
3. tests/test_crt_replay_source.py::test_actual_runner_loop_normalizes_before_driver_advance — extracted loop prefix references _crt_binding absent from its execution scope.

BacktestRunner.__init__ initializes the route fields. The full runner tests instantiate it and passed in this same batch. These three failures prevent a wholly green consumer gate; this verification did not repair or suppress them.

## Source evidence

- [Runner route selection](../../src/runtime/backtest_v2.py): methods use_shared_construction/use_recorded_foundings; run creates CRTRunBinding only on explicit selection, admits each bar before driver.advance, calls finish before output, stamps identity/summary/events/trades.
- [Binding implementation](../../src/runtime/crt_run_binding.py): _snapshot validates route/profile/entry/service host, actual feature/config/capability/source package; finish rejects persistent drift. Its declared file list is not a complete transitive dependency closure or a sandbox for transient mutable process state.
- [Identity gate](../../src/governance/run_identity.py): can_join, valid_crt_run_binding and bind_crt_identity. Production eligibility is required to remain false.
- [Shared adapter](../../src/features/crt_construction_resolver.py): resolve validates host/constructor/prepared structural bar; observe returns detached evidence.
- [Replay source](../../src/runtime/crt_replay_source.py) and [replay admission](../../src/config_layer/crt_replay_admission.py): source integrity and actual receiver execution admission are distinct checks.
- [Engine execution](../../src/config_layer/crt_engine_v2.py): strict pending/confirmed-position preflight, handover validation, one-live-position confirmation guard.
- [Shared chart reader](../../src/charts/shared_construction_overlay.py) and [recorded finding reader](../../src/charts/recorded_foundings.py): legacy evidence contracts; no composed route/package validation.
- [Legacy resolver overlay](../../src/charts/resolver_overlay.py): precompute/load_founding_map use the historical feature-only route.
- [Runner factory](../../src/core/backtest_port.py), [live hook](../../src/runtime/live_engine_hook.py), [live rail](../../src/runtime/live_rail_orchestrator.py), [scoring engine runner](../../src/core/engine_runner.py): distinct consumers verified at source.
- [Composition declaration](../../configs/formulas/crt_state_identity.yaml): GAP-COMPOSED-001/002/004/005 remain; runtime_eligible is false.

Source search across src/ and scripts/ found no calls to the two explicit runner selection methods outside their defining module and no calls to can_join outside governance.run_identity. This is a bounded static inventory, not proof against dynamically imported or external callers. The companion completion manifest stores observed source fingerprints and the direct constructor/factory call inventory.

## Remaining acceptance work

- Repair the three stale source-test harnesses and rerun the consumer gate.
- Define explicit per-consumer treatment of bound versus historical/unbound evidence, then migrate chosen callers; compare the actual package through the canonical join gate.
- Carry route/package identity through shared trace/chart consumption and validate artifact content against the selected run; stamping a digest alone is not validation.
- Certify the live/scoring/shadow routes separately before enabling them as composed consumers.
- Certify each consumer's feed, strict handover, position admission and trade lifecycle; retain conditional DEX-05 mapping (RESOLUTION alone is not CLOSED).
- Close the remaining four eligibility gaps and shared-tree governance ownership on a stable source snapshot. No gap is closed merely by this audit.
