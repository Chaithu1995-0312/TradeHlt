# Entry timing and stop comparison — 2026-10-13

**Finding:** On this previously inspected month, the sweep stop produced stronger modeled outcomes than the displacement stop. This is a descriptive result under the declared costs/exits, not a proven profitable strategy. The frozen production replay opened **zero trades**. Every row below is a hypothetical counterfactual.

**Follow-up validity audit:** Both late-entry episodes had already closed beyond the sweep-based invalidation before RETEST, under both frozen and current ATR. Their later hypothetical wins therefore require allowing setup revival after that breach. See [timing, invalidation and cost review](timing-invalidation-cost-review-2026-10-13.md); do not interpret those two wins as evidence of a surviving setup. The original counterfactual numbers below are preserved.

This executes the six-candidate comparison in [the account/entry design](entry-money-design-audit-2026-10-13.md). It does not count screenshot ideal trades, change engine/resolver decisions, remove a gate or promote a strategy.

## Accounts and primary results

- A: capital INR 1,000,000; allocation INR 100,000; ordinary-stop budget INR 30,000.
- B: capital INR 100,000; allocation INR 10,000; ordinary-stop budget INR 3,000.
- Risk is 30% of allocation. Explicit for B; applying it to A remains a design assumption. These budgets differ from the production 1%-of-account budget.
- Targets plan 1.5 net reward / net ordinary-stop loss under the stated modeled costs. One full-position target exit, no partials/trail, canonical floored lot sizing. Fixed budgets, no compounding.

| Entry timing | Stop | Filled | TP / SL / timeout | A: modeled P&L INR | B: modeled P&L INR |
|---|---|---:|---|---:|---:|
| Displacement close | Displacement extreme | 13 | 5 / 7 / 1 | 12,928.07 | 639.61 |
| Displacement close | Sweep extreme | 12 | 5 / 4 / 3 | 106,069.47 | 8,810.11 |
| Retest close | Displacement extreme | 1 | 0 / 1 / 0 | -29,977.00 | -2,901.00 |
| Retest close | Sweep extreme | 2 | 1 / 1 / 0 | 14,717.10 | 1,738.20 |
| Soft score passes (before session gate) | Displacement extreme | 2 | 0 / 2 / 0 | -59,272.75 | -5,291.19 |
| Soft score passes (before session gate) | Sweep extreme | 2 | 2 / 0 / 0 | 88,907.81 | 7,524.02 |

P&L is after synthetic spread/slippage, **before unmeasured commission and swap**. It is not broker-realized P&L. A and B do not scale exactly tenfold because broker lot steps affect smaller positions more.

Coverage: 13 displacement episodes; only two reach RETEST. Eleven missing later stages are not losing trades. Retest/displacement rejects one SHORT for an inverted stop. Displacement/sweep skips one overlapping entry, booking 12 of 13 opportunities. No below-minimum lot rejections occurred.

## Stop behavior and risk

| Entry timing | Stop | A: realized max drawdown INR | B: realized max drawdown INR | Stops then later target |
|---|---|---:|---:|---:|
| Displacement close | Displacement extreme | 132,973.56 | 11,710.31 | 3 |
| Displacement close | Sweep extreme | 87,134.30 | 6,462.30 | 0 |
| Retest close | Displacement extreme | 29,977.00 | 2,901.00 | 1 |
| Retest close | Sweep extreme | 29,583.70 | 2,415.00 | 1 |
| Soft score passes (before session gate) | Displacement extreme | 59,272.75 | 5,291.19 | 2 |
| Soft score passes (before session gate) | Sweep extreme | 0.00 | 0.00 | 0 |

Stops-then-target counts a strictly later candle touching the original target within that trade's original 40-bar horizon. Losses remain booked. No primary same-bar SL/TP ambiguities were found.

The two SAME episodes that reach all entry stages give a narrower comparison:

| Episode | Entry timing | Displacement stop: B | Sweep stop: B |
|---|---|---|---|
| D-596 | Displacement close | TIMEOUT, INR -12.34 | TIMEOUT, INR -12.34 |
| D-596 | Retest close | INVALID_STOP_SIDE | SL_HIT, INR -2,415.00 |
| D-596 | Soft score passes (before session gate) | SL_HIT, INR -2,791.10 | TP_HIT, INR 4,222.17 |
| D-1014 | Displacement close | TP_HIT, INR 4,436.80 | TP_HIT, INR 3,119.30 |
| D-1014 | Retest close | SL_HIT, INR -2,901.00 | TP_HIT, INR 4,153.20 |
| D-1014 | Soft score passes (before session gate) | SL_HIT, INR -2,500.08 | TP_HIT, INR 3,301.85 |

Both soft-score/displacement entries stop out and later touch their original target; both soft-score/sweep entries reach their target. The sweep stop changes target distance and lots as well as stop distance.

These retests arrive **51 and 253 observed bars** after displacement, with score approval one bar later. They are not fresh early retests. This is a concrete timing gap for the design. Do not compare late-stage win rates with all 13 early episodes as if the population were identical.

One early displacement-stop position gaps through SL: A planned loss INR 29,363.10 becomes modeled loss INR 31,541.64, beyond its INR 30,000 budget. B's smaller rounded lot happens to keep the same gap within budget; that is not gap protection.

## Explicit entry / SL / target linkage

Soft-score examples use the next candle open after the decision is available:

| Episode | Next-open fill | Direction | Stop anchor | Filled entry | Effective SL | Target | Outcome | B lots | B P&L INR |
|---|---|---|---|---:|---:|---:|---|---:|---:|
| D-596 | 2026-07-15T17:45:00 | SHORT | Displacement extreme | 4056.482 | 4058.372 | 4051.450 | SL_HIT | 0.12 | -2,791.10 |
| D-1014 | 2026-07-24T11:45:00 | LONG | Displacement extreme | 4055.464 | 4050.276 | 4065.157 | SL_HIT | 0.05 | -2,500.08 |
| D-596 | 2026-07-15T17:45:00 | SHORT | Sweep extreme | 4056.482 | 4063.981 | 4043.037 | TP_HIT | 0.04 | 4,222.17 |
| D-1014 | 2026-07-24T11:45:00 | LONG | Sweep extreme | 4055.464 | 4043.126 | 4075.882 | TP_HIT | 0.02 | 3,301.85 |

For the July 15 SHORT, the displacement raw stop is only about 0.099 above the modeled fill. The minimum 0.2 ATR distance widens effective SL to 4058.372; the replay tests that widened stop. The sweep alternative is 4063.981. This avoids comparing journal risk against a different engine stop.

Let d=+1 LONG/-1 SHORT; O=next open; A=decision ATR; e=filled entry; s=effective SL; L=lots:

    h = 0.0001 O                       # half-spread
    u = 0.05 A                         # per-side mean slippage
    e = O + d(h+u)
    x = h+u                            # exit cost, fixed at entry
    R = d(e-s) > 0
    B = 0.30 × allocation
    L = size_trade_lots(B, 84, R+x, 100, 0.01, 0.01, 10)
    target = e + d[1.5(R+x)+x]
    modeled P&L = 100 × 84 × L × [d(exit_reference-e)-x]

Raw SL comes from ExecutionEngine.stop_price using saved displacement/sweep candles and decision ATR. Wrong-side raw stops reject before enforcing max(valid raw distance, 0.2 ATR). Gap-aware SL fills use the open beyond SL; TP gets no favorable gap fill. Timeout closes at the 40th forward close.

Ordinary stop loss is 100×84×L×(R+x); target profit is 1.5 times that loss. Entry costs are embedded in e and not deducted again. A 1.5 return on 30%-allocation risk means **45% of allocation**, before lot flooring, not recovery of the full allocation.

## Additional cost sensitivity

The predeclared primary uses deterministic mean slippage. An additional exploratory sensitivity uses the configured upper bound 0.1 ATR on EACH leg, replanning entry, lots and target:

| Entry timing | Stop | A: modeled P&L INR | B: modeled P&L INR |
|---|---|---:|---:|
| Displacement close | Displacement extreme | 10,208.43 | -684.38 |
| Displacement close | Sweep extreme | 99,868.43 | 7,383.54 |
| Retest close | Displacement extreme | -29,852.42 | -2,679.06 |
| Retest close | Sweep extreme | 14,922.22 | 1,696.83 |
| Soft score passes (before session gate) | Displacement extreme | -59,646.26 | -5,796.55 |
| Soft score passes (before session gate) | Sweep extreme | 88,169.04 | 7,006.54 |

For B, early displacement/displacement changes from +INR 639.61 to -INR 684.38. Its sign is cost-sensitive even before commission/swap. Geometry and rounding are replanned; this is not a fixed-trade haircut or an upper bound on real execution loss. This sensitivity was additional to the primary specification, not preregistered.

## Measurement basis

- Pinned isolated source HEAD: 5b4c2ba2f18a7c407abbf2a5210bd2d65994ad75, branch codex/crt-replay-match-design. Concurrent shared source excluded.
- Config: v2_htfcrt_2026_08, file SHA-256 3e4606692a68d6a38159231f745dd9c3ceb4cb88ddedad90bb9987cb9245de51. This is the recorded snapshot, not the changing shared configuration.
- Data: data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv, 2300 rows, SHA-256 dcaf88a76b927d530924be4dc1f8dda4fcba431725099a8db4f1dfd806e8a78b. Decisions July 7–August 6; July 6 history; August 7 may supply exits. No refetch or alias substitution.
- Signals: frozen sequential engine replay events. All 279 match arm A after dropping only run_id and identity_status. The old blanket decision-neutral flag is false; the independently rerun check here establishes event-content parity only.
- Joins: exact timestamps. Recorded events mix index conventions: 275 have raw-minus-engine offset 62, four offset zero. No positional-offset assumption.
- Availability: saved feed timestamps are bar opens. Closed decision available 15 minutes later; fill next open plus adverse costs. Noncontiguous next bars would reject. The kernel entry_index is the closed decision-bar information cutoff; the first forward bar is the entire next-open fill bar. Fill-bar high/low never enters selection.
- Horizon: 40 observed bars after EACH timing's fill, not a common calendar endpoint. Observed elapsed horizons are 10, 11 and 59 hours because of session/weekend gaps.
- Exit: canonical forward_walk, intrabar_fixed, SL-first, gap-aware; observable_only separately checks same-bar ambiguity. None found. MFE/MAE include the whole exit candle and are bar-range bounds, not a known tick sequence before exit.
- Costs: configured spread fraction 0.0002; enabled uniform 0..0.1 ATR slippage. Here spread/ATR are frozen at entry; slippage is deterministic and symmetric. No replication of the journal's short-spread credit issue. Commission/swap unmeasured and excluded; no observed quotes or real fills.
- Funding: allocation is a risk-budget basis. Margin/leverage UNKNOWN; no notional/margin cap or live eligibility established.
- Gates: hypothetical variants bypass downstream production gates. Both score-approved cases fail off_session:OFF_SESSION. Production remains at zero trades. This does not authorize removing that gate.
- Feedback: original engine signal stream held fixed; hypothetical earlier trades do not change later engine transitions. This is an entry/stop counterfactual, not a fully integrated strategy backtest.
- Split: previously inspected month, no untouched holdout, no significance or economic acceptance claim. Two late trades cannot establish robust timing.
- Drawdown: realized-close equity only, not mark-to-market; one position at a time per candidate/account.

## Verification and evidence

39 canonical exit/sizing tests passed. All 24 cost/entry/stop/account summaries independently reconcile to the ledger. Every filled row has causal time/index ordering, planned target net RR 1.5, and ordinary-stop exposure within budget. The gap overrun is retained. Documentation baseline: 17 passes with the pre-existing stale-findings warning.

- [Primary predeclared specification](evidence/entry-stop-comparison-2026-10-13/comparison-spec.json)
- [Signal candles, stage timestamps and ATR](evidence/entry-stop-comparison-2026-10-13/signals.json)
- [All 156 candidates, including missing/invalid stages](evidence/entry-stop-comparison-2026-10-13/candidates.csv)
- [All 132 valid-opportunity account rows, including overlap skips](evidence/entry-stop-comparison-2026-10-13/trades.csv)
- [Summary](evidence/entry-stop-comparison-2026-10-13/summary.json)
- [Source/input hashes](evidence/entry-stop-comparison-2026-10-13/provenance.json)
- [One-off calculation transcript](evidence/entry-stop-comparison-2026-10-13/calculation-transcript.md)

The next design decision is whether such long waits preserve the setup, and whether sweep invalidation plus the actual trading session should be required. Validate a fixed decision on a fresh period before a production profitability claim.
