# CPU lifecycle → multi-TP alignment

This research bridge connects recorded TRADE_OPENED events to the existing CPU
multi_tp_walk. It does not change lifecycle selection, entry construction or engine exits.

## Frozen diagnostic

Contract: [cpu_alignment_btcusdt_h4_20261019.json](cpu_alignment_btcusdt_h4_20261019.json).
Report: [CPU report](../../results/research/cpu_lifecycle_alignment_btcusdt_h4_20261019_v2/report.html).

The existing typed H4 study contributes its sealed source and replay artifacts and
original 450-row feed (84 context + 366 evaluation bars). Corpus SHA-256:
f40860e8d6b637c2fb0d9f17385595fb7097f09beab933362d5624723f8247c3.
Evaluation: 2026-08-09 UTC inclusive to 2026-10-09 UTC exclusive.

The reference uses each evaluation bar's close and that source trace's recorded
absolute live_atr. The existing label_corpus owns the stop and target construction:
disp_bar means the current signal bar's extreme with a 0.2 ATR buffer, not a
recovered lifecycle displacement candle. Both directions use declared TP1=1R,
TP2=2R, 50% partial, half-way TP1 runner stop, production stop-first priority,
ledger_blend runner pricing, mark_to_close timeout and a 40-bar forward horizon.
No alternative was chosen after seeing these results.

There are 326 eligible bars × two directions = 652 hypothetical labels. The last
40 evaluation bars lack a complete horizon and are excluded, counted explicitly.

| Gross barrier outcome | Reference labels |
|---|---:|
| STOPPED | 348 |
| TP1_BE_STOP | 202 |
| TP1_TP2 | 99 |
| TIMEOUT | 3 |

These overlapping labels are not a trade portfolio. Costs and net results are
unknown; the adapter neither assumes zero fees nor claims profitability.

## Event bridge

1. Verify bound source/replay event and construction artifacts with the existing
   run identity reader. Require exact original corpus SHA, UTC and H4 coverage.
2. Require approval_bar_legacy entry semantics. Resting orders need a separate
   fill-aware bridge and fail closed here. Admit only TRADE_OPENED events with unique IDs and complete valid price levels.
   Preserve event.price verbatim, even if it differs from activation-bar close.
3. Match the activation timestamp to the original corpus position. Validate the
   event candle_index against construction.engine_bar_index, which is a different
   coordinate from the original corpus index. Cached RETEST indices are not entries.
4. Supply only later candles to multi_tp_walk with the original corpus entry index.
   Require the whole declared horizon for comparability.
5. Preserve rejected candidate evidence separately. A rejected stop never becomes
   an opened trade and missing targets are not synthesized.

The source run run_20261018_201653 and replay run run_20261018_201657 both have
zero opened entries. The replay preserves its one 2026-09-17T16:00:00Z rejection:
inverted_sl_long. Consequently there are no event-walk outcomes and no selected
reference subset in this window.

## Comparison arms and limits

| Arm | Entry and levels | Purpose |
|---|---|---|
| Source actual geometry | Original source TRADE_OPENED | Barrier-only source diagnostic |
| Replay actual geometry | Original replay TRADE_OPENED | Barrier-only replay diagnostic |
| All-bar reference | All eligible bars, one declared reference geometry, both sides | Fixed walk control |
| Selected same reference | Reference rows at replay activation bars/directions | Isolate selection using equal geometry |

Actual event geometry and all-bar reference geometry are different measurements;
their difference alone cannot establish selection quality. Zero selected entries
cannot establish capture, edge, or historical engine-exit parity.

The walk is a barrier counterfactual. Structural invalidation, unconfirmed-trade
services, account sizing and every full engine exit service are not reproduced.
Producer fingerprints describe today's adapter/kernel, separately from sealed
historical source artifacts; this is not a historical-code parity claim.

## Run and validation

From the repository root with its venv:

```powershell
venv/Scripts/python.exe -m research.oracle.lifecycle_alignment --study results/research/mode_c_btcusdt_h4_20261018_201647 --contract docs/research/cpu_alignment_btcusdt_h4_20261019.json --output results/research/cpu_lifecycle_alignment_btcusdt_h4_20261019_v2
```

Use a new output directory for every rerun; existing output is never overwritten.
The command prints the exact corpus path, row count and SHA before walking.

Focused tests cover the activation/index distinction, verbatim entry pricing,
long/short runner behavior, rejected/malformed evidence, full forward windows,
recorded ATR use, gross-only null net values, and default labeler preservation.

Next: agree lifecycle invalidation and entry semantics, obtain an accepted real
entry sample, then compare complete engine exits with CPU walk outcomes under
explicit matching rules. Lifecycle variants require fresh foundings and replay.
Only after CPU alignment should the same frozen inputs be tested on GPU.

## Alignment audit and engine repair (2026-10-19)

A source review found a missing return on the live no-touch branch of
ExecutionEngine.update_trade. It returned None, while process_candle admitted the
after_resting_fills structural close only on UNCHANGED/TP1 and trade timeout only
on UNCHANGED. Twelve LONG/SHORT OPEN/TP1 regression cases reproduced the gap
before repair. An explicit UNCHANGED return restores those existing services.
This is an intentional runtime behavior correction, not a new exit rule.

The review also corrects an earlier chat description: resting_order is simulated
as an immediate fill at the RETEST close, not a pending unfilled limit order.
The current adapter rejects this mode because it does not reproduce the
unconfirmed-position exits. It does not infer that TRADE_OPENED means unfilled.

| Boundary | Current source behavior | Alignment requirement |
|---|---|---|
| Setup invalidation | HTF clock mismatch protects EXPANSION/RETEST before retrace/extension evaluation; optional retest_stop_guard checks the current close against canonical stop_price in EXPANSION | Decide whether the research variant enables this existing guard; regenerate source foundings if changed |
| Legacy entry | Opens at confirmation approval time using the cached RETEST close | Preserve both price and activation time for baseline; any repricing is a declared entry-rule variant |
| Resting entry | Immediately fills at RETEST close; subsequent confirmation candles are managed | Include confirmation failure/filters and unconfirmed close before enabling this mode in the bridge |
| TP1 and runner | Half partial and half-way runner stop; engine internal PnL and ledger-blended stop pricing differ | Compare the declared ledger basis, not raw engine PnL alone |
| Structural invalidation | Close beyond the stored displacement origin, after resting fills unless absolute precedence selected | Barrier-only multi_tp_walk does not encode this; use a separate full-service comparison arm |
| Trade deadline | Existing engine TTL fires only when no earlier exit/partial fired that bar; source profile TTL is disabled | A 40-bar oracle horizon is a measurement horizon, not proof the engine enforces the same deadline |

The existing BTC report remains evidence for its frozen barrier diagnostic and
historical sealed artifacts. The return fix does not rewrite that history or
establish full engine parity. GPU remains deferred until entry timing,
structural/unconfirmed exits, timeout priority and accounting basis are aligned.

## Fresh guard-off / guard-on comparison (2026-10-19)

The user selected the close-based EXPANSION guard with legacy entry timing held
fixed. Two fresh runs used the same frozen source profile, exact bounded H4 corpus,
current source/formula fingerprints and entry semantics. After masking only the
observation output directory, the profile diff is exactly
setup.retest_stop_guard: false -> true.

[Comparison HTML](../../results/research/h4_retest_guard_pair_20261019/comparison.html)
links both full traces, the original equation pages and the frozen
[h4_retest_guard_pair_20261019.json](h4_retest_guard_pair_20261019.json) contract.

| Arm | Source run | Typed foundings | Source opened trades | Mode C result |
|---|---|---:|---:|---|
| Guard off | run_20261019_104220 | 1 | 0 | run_20261019_104225 completed; zero trades |
| Guard on | run_20261019_104246 | 0 | 0 | Refused before walking: empty typed source |

With the guard off, the setup remained EXPANSION on September 15 at 04:00 UTC,
founded RETEST on September 17 at 12:00 and rejected inverted_sl_long at 16:00.
With it on, the actual RESET event occurs on September 15 at 04:00:
stop_breached (close=76930.01000 stop=77328.26014). The guard-on trace is RANGE at
both later checkpoints. Its zero typed foundings correctly refuse replay;
replay_trades is null, not an observed zero-trade replay.

Bound event/trace identities were verified for both sources and the completed
control replay. These results establish the early reset on this known window.
They do not demonstrate an accepted entry, profitable lifecycle or full
engine/multi_tp_walk parity. No production configuration was changed.

The driver now accepts --base-profile (read-only JSON) and
--retest-stop-guard inherit|on|off. The default inherits its existing base setting.
This paired study uses explicit off/on flags and the same saved profile.

## Fresh guard-off joined to the frozen CPU walk (2026-10-19)

The guard-off study `results/research/h4_retest_guard_pair_20261019/guard_off`
was passed through the existing aligner under the same frozen contract.
Output: [guard-off CPU report](../../results/research/cpu_lifecycle_alignment_btcusdt_h4_20261019_guard_off/report.html).
Feed: `filtered_inputs/BTCUSDT_H4_window.csv`, 450 rows, SHA-256
`f40860e8d6b637c2fb0d9f17385595fb7097f09beab933362d5624723f8247c3`.
Source `run_20261019_104220`, replay `run_20261019_104225`.
`multi_tp_walk.py` matches the lifecycle equation page fingerprint
`ed3acc0d`. The working tree also contains other uncommitted `src/` edits;
this run records current producer hashes and does not claim equality with
the earlier v2 producer set.

| Cohort | Rows | Gross barrier outcomes |
|---|---:|---|
| Source actual geometry | 0 | none |
| Replay actual geometry | 0 | none |
| Selected same reference | 0 | none |
| All-bar reference | 652 | STOPPED 348, TP1_BE_STOP 202, TP1_TP2 99, TIMEOUT 3 |

326 evaluation bars have a full 40-bar horizon; the last 40 do not. One replay
candidate remains: 2026-09-17 16:00 UTC `TRADE_BUILD_REJECTED`,
`inverted_sl_long`, entry 76780.01, computed SL 77286.37443. No targets were
synthesized. Guard-on stays outside this walker: its study status is
`MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE`. Net results stay unknown.
`economic_claims_allowed` is false. GPU stays deferred.

## User-selected confirmation-close entry (2026-10-19)

`--entry-semantics approval_bar_close` explicitly selects the new migrated research
variant; the default remains `approval_bar_legacy`. The research config is isolated.
The new mode opens only after soft confirmation succeeds, prices at that candle's
close, builds SL/TP from the canonical builder and starts exits on the next candle.
The chart/event time remains the candle label; its close is available at completion.

Fresh [H4 diagnostic report](../../results/research/h4_confirmation_close_20261019/mode_c_trace.html):
source run `run_20261019_132120`, bounded corpus 450 candles (366 evaluated + 84 context),
SHA-256 `f40860e8d6b637c2fb0d9f17385595fb7097f09beab933362d5624723f8247c3`.
Guard enabled. Zero strict foundings and zero source approvals; typed replay refused
before walking, so replay trades are null. Source snapshot drift is empty.
Separate canonical composed variant ID:
`6847ad125a224fbaa129d3c393fd011744f66e880ec422da99dedadf1720197c`.
The legacy constructor ID remains unchanged and eligibility is false.

The CPU adapter permits this declared mode and requires the event entry to equal the
recorded activation close. It still evaluates barrier-only counterfactuals. The remaining
alignment work is to bridge actual structural exits, reset/confirmation policies and TTL
precedence into the CPU walk, including same-candle partial accounting. Bounded accepted
fixtures cover entry timing; this market window cannot compare accepted entries.
GPU and economic claims remain deferred.

## Confirmed-position CPU contract completed (2026-10-19)

This supersedes the earlier *pending* confirmed-position exit bridge above.
The default barrier diagnostic and its frozen counts are historical and unchanged.
The new explicit CRT policy shares the runtime position step; it is not a silently
broadened barrier label. Report:
[exit alignment](../../results/research/crt_exit_alignment_20261019_v2/report.html).

| Event | Canonical rule used by the opt-in CPU path |
|---|---|
| Entry activation | Declared confirmed entry; only later candles can trigger position exits |
| SL / TP | Actual resolved intrabar or close-only model; conservative stop-first intrabar priority |
| TP1 | Engine transition and half-way stop; ledger partial flag/fraction governs booking |
| Structural close | Frozen displacement origin, strict close inequality, declared absolute/after-resting-fills priority |
| Same-bar TP1 + structural close | Existing explicit actual-fill flag reaches the ledger blend once |
| TTL | Engine candle-index age; checked only after UNCHANGED, so TP1 can defer it |
| Existing journal SL floor | Preserve/disclose the ledger's initial stop and normalization denominator |
| Research bar limit | OPEN_AT_LIMIT with no invented realized exit/R |
| Actual feed end | Explicit complete-feed declaration; existing unblended BACKTEST_END close |
| Unconfirmed exposure | Absent for selected confirmation-close entries; resting-order policy is refused |

API: construct an explicit `CRTExitPolicy` and pass `crt_policy=` to
`multi_tp_walk`; inspect `CRTExitWalkResult.status` before reading its optional
outcome. The supplied engine is a control template and is not advanced. The event
bridge's explicit `crt_engine=` option additionally requires recorded matching
founding controls, origin and live entry ATR. Caller-selected effective exit model
and TTL are captured in the returned controls; a source config alone is not proof
of an older run's actual effective controls.

The report records 28 byte-identical bounded before/after engine+ledger comparisons
across XAUUSD/BTCUSDT and LONG/SHORT paths. Four migrated full-run fixtures (M15/H4,
legacy/confirmation-close) match exit prices, reasons, durations and R at CSV
precision. These are synthetic conformance probes. The actual BTC guard-on window
still has zero strict foundings and no replay, so there is no market exit sample.
The next GPU implementation must match this frozen CPU contract and fixtures.
No GPU run or profitability claim is made here.

## GPU parity against the frozen CPU vectors (2026-10-19)

`src/research/gpu/exit_parity.py` walks the same confirmed-entry gross contract on
an array backend. Torch float64 is the default, on CUDA when torch reports a device
and on CPU otherwise. Numpy uses the same step. CupY imports only when installed.
The position masks follow `advance_position`, the intrabar trigger, the
displacement-origin kill, and `update_trade` / `close_structural` / `close_timeout`.
Ledger prices, the journal initial-stop floor, and path extremes stay on the Python
floats those owners already use. Float32 is refused.

The oracle is `results/research/crt_exit_alignment_20261019_v2/cpu_exit_vectors.json`
(sha256 `358e2863061fddffa66e82b7f8e627515ef9d3eb7675428e713cb0df71d45837`, 30
vectors). The parity test does not rewrite that file or its sidecar, and it does
not flip `gpu_executed`. On this machine the torch wheel is `2.14.0+cpu`, CUDA is
unavailable, and all 30 vectors match with maximum absolute difference 0 on gross
R, exit price, MFE, MAE, risk distance, ledger initial stop, and step stop
(25 CLOSED, 4 OPEN_AT_LIMIT, 1 CLOSED_AT_FEED_END). `economic_claims_allowed`
stays false. This is numeric parity with the frozen probes, not a market result.

The design picture is [`HtmlArtifacts/gpu_exit_parity_design.html`](../../HtmlArtifacts/gpu_exit_parity_design.html).
It draws this walk: batch of cases, sequential bars, float64 masks, Python ledger
and journal stop floor, and the frozen 30-vector oracle. CUDA execution is still
unmeasured. The unsealed barrier study and CRT threshold sweep in
[`semantic_decision_chain_design.md`](semantic_decision_chain_design.md) remain a
separate design.
