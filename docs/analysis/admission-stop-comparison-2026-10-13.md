# Admission and stop comparison — 2026-10-13

All three filled variants lost. All three admission filters rejected the only otherwise eligible trade. No rule is selected or activated. A smaller rupee loss from wider stops is not evidence of an improved trading edge.

## Declaration and causal design

Six rules were declared in configs/research/admission_stop_comparison_20261013.json before these runs. This is a retrospective comparison on already inspected data, not unseen-data validation. The economic interval is Sep28–Oct12 2026 (1009 M15 candles); the native runner consumes all1469 candles from Sep21, including460 preceding context candles. Engine warmup remains78. Formation totals below cover the full loaded corpus; all fills occur within the economic interval. Human-approved broker clock is UTC+3 for this period. Corpus SHA256: ce0f63f02064a8b4e07cd38a40400d718c697d5fb37392b68cdfecae34cc137e.

Each rule/account runs the complete native BacktestRunner, including each fill candle and all later candles. Setup formation, frozen structural target, close-based invalidation, expiry, G4 gap reset, parent/objective and downstream scoring/admission gates are held fixed. Recognized sessions remain admitted. This is not a selected-trade forward overlay.

For structural stop S0, direction d, executable entry E, closed approval ATR A, and declared multiplier k:

    R0 = d(E-S0) > 0
    admission-only floor: admit only if R0 >= k*A
    widening floor: R = max(R0,k*A); executable S = E-d*R

A is frozen at the approval close; no fill-candle high/low/close is used in admission. A quote already beyond S0 cannot be rescued by widening. The structural invalidation level stays S0; a changed executable stop is a separate execution hypothesis. At fill the quote, geometry and net RR are checked again, lots recomputed, and S is frozen for the entire position. The wick-veto rule rejects at approval after any post-formation closed candle touched S0, including the approval candle. It does not claim that a future wick is known.

## Results across account options

Baseline account: ₹100000, existing1% account risk with its compounding setting retained. Option A: ₹1000000 account, ₹100000 allocation, ₹30000 fixed risk (30% allocation is an explicit comparison assumption). Option B: ₹100000 account, ₹10000 allocation, ₹3000 fixed risk (30% allocation as specified). A/B disable compounding. Allocation is a risk reference, not measured margin usage. Contract100oz/lot, FX84, strategy lot step/min0.01 and max10 are unchanged.

| Rule | Fills per account | Net baseline | Net option A | Net option B |
|---|---:|---:|---:|---:|
| Existing structural stop | 1 | ₹-987.12 | ₹-29,942.64 | ₹-2,961.36 |
| Reject any pre-entry structural wick breach | 0 | ₹0.00 | ₹0.00 | ₹0.00 |
| Reject structural stop below 1 ATR | 0 | ₹0.00 | ₹0.00 | ₹0.00 |
| Reject structural stop below 1.5 ATR | 0 | ₹0.00 | ₹0.00 | ₹0.00 |
| Widen executable stop to at least 1 ATR | 1 | ₹-926.16 | ₹-29,637.12 | ₹-2,778.48 |
| Widen executable stop to at least 1.5 ATR | 1 | ₹-687.48 | ₹-29,561.64 | ₹-2,749.92 |

Each run has10 formations. Six close invalidations, two G4 resets and one native structural-target build rejection are common. The last setup fills in the baseline/widening arms and is rejected by the applicable filter in admission-only arms. Every formation has a terminal disposition. There are no winners or unresolved filled trades. Zero fills means untested profitability, not a profitable rule.

## Linked entry, stop, target and timing

All filled arms use the same setup and next-quote entry: Oct12 08:30 broker, LONG E=4184.82, frozen structural target4202.18. The08:15 approval candle becomes available at08:30. Its absolute ATR14 is5.342857142857221, not the period median.

| Rule | SL | Lots baseline / A / B | Planned net RR | Exit candle label, broker | Baseline budget used |
|---|---:|---:|---:|---|---:|
| Existing structural stop | 4184.01071 | 0.12 / 3.64 / 0.36 | 17.55361 | 2026-10-12 08:30:00 | 98.71% |
| Widen executable stop to at least 1 ATR | 4179.47714 | 0.02 / 0.64 / 0.06 | 3.11817 | 2026-10-12 08:30:00 | 92.62% |
| Widen executable stop to at least 1.5 ATR | 4176.80571 | 0.01 / 0.43 / 0.04 | 2.10037 | 2026-10-12 11:15:00 | 68.75% |

The approval low4183.64 is already below the frozen structural stop4184.01071, while its close4184.63 is above it. The wick veto therefore rejects at approval. Structural risk0.80929 is below both declared ATR floors, so both admission floors reject. The1ATR stop4179.47714 is touched by entry-bar low4179.41. The1.5ATR stop4176.80571 survives that candle but stops in the11:15 candle; it does not reach its target first. Every filled arm realizes approximately−1 net ordinary R.

The baseline risk budget is₹1000. Lot flooring uses₹987.12, ₹926.16 and₹687.48 respectively. Lower absolute losses therefore include differing risk utilization; comparing rupee losses alone would favor unused budget. Option A uses₹29942.64 /₹29637.12 /₹29561.64; Option B uses₹2961.36 /₹2778.48 /₹2749.92. None demonstrates an entry edge.

## Execution cost trace

The same profile is reused in every arm: full spread0.09, entry slip0.09, protective/market exit slip0.09 and round-trip fees0.08 USD/oz. Filled Bid-price gross-to-net friction is0.35/oz, charged once. Since E already contains spread and entry slip, only exit allowance0.09 plus fees0.08 are added to fill-to-stop risk. All observed exits are intraday and booked swap is0.

    ordinary_loss = d(E-S) + 0.09 + 0.08
    target_profit = d(T-E) - 0.09 - 0.08
    net_RR = target_profit / ordinary_loss >= 1.5
    lots = canonical size_trade_lots(risk_budget, FX, ordinary_loss, contract, step, min, max)

Baseline full friction is₹352.80 at0.12lots, versus₹58.80 at0.02lots for1ATR and₹29.40 at0.01lots for1.5ATR. These are embedded gross-to-net differences, not extra deductions on the reported losses. Stops all fire without simultaneously touching TP, so an SL/TP tie-break does not decide these outcomes. The positive spread/slippage proxies are held fixed; this experiment does not establish whether they are too harsh. Actual broker fills, protective exit slippage and historical charged funding remain UNKNOWN.

## Decision and validation

No variant is selected. One otherwise eligible setup is insufficient to choose a stop multiplier or infer profitability. The1.5ATR variant delays failure rather than turning this trade into a winner. Exit timestamps identify containing M15 candles; the actual intrabar trigger time is UNKNOWN. Wick/ATR rejection avoids this loss but also removes all observed trading opportunity. A selection would require new, predeclared data and enough independent setups, with the same fixed-target/net-cost/account comparison.

20 native runs: six variants times three accounts, plus baseline and1.5ATR repeats. All three unchanged baseline accounts reproduce prior accepted trade rows and normalized events. Both repeats reproduce trade rows and normalized events. Only run/execution/trace identity metadata is excluded; no economic fields are excluded. Stops, entry fills, net RR, ordinary risk budgets and canonical INR cashflows reconcile in every filled arm. The complete trades, lifecycle audit, hashes, exact declaration and reproduction driver are retained below.

[Structured evidence](evidence/admission-stop-comparison-2026-10-13/summary.json). [Impact](../governance/build_manifests/CH-admission-stop-comparison-2026-10-13.impact.json). [Executed completion checks](../governance/build_manifests/CH-admission-stop-comparison-2026-10-13.completion.json).


Focused checks:59 lifecycle/entry tests passed;124 semantic/mapping/canonical-math/cost tests passed,2 skipped (legacy fixture data absent). Required completion checks and the broad curated floor are recorded separately. An initial construction-floor command overlapped declaration editing and encountered a transient YAML serialization error; it is not treated as a valid pre-change baseline. The declaration was corrected before replay, and its subsequent semantic/geometry tests passed. No whole-floor-green claim follows from the focused checks.

Reproduction: the evidence JSON includes reproduction_driver. Execute it from this worktree with the repository interpreter and a fresh base output directory. It calls the existing isolated_config_root/build_config_root and native run_backtest for every declared arm; no shared active pointer changes or separate forward-walk kernel are required.

Required completion validation executed147 checks successfully, with8 warnings and no undeclared changed surfaces. The source hashes in the replay evidence still match the final execution files.

Full curated governance floor:840 passed,4 skipped,11 failed (35 warnings). Failures match the prior documented categories: archive ledger byte hashes; schema-version census; existing session-log cap; model-path literal ratchet (3); script-registry grandfather inventory (2); measurement-result contract hashes (2); corpus-read lint. These inputs were not repaired as part of the comparison. The whole floor remains RED; the executed147-check completion gate is separately green. Final documentation checks:17 passed. Commit uses the user existing no-verify authorization.
