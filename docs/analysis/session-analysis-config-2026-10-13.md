# Allow all sessions; retain session/hour analysis — 2026-10-13

**Changed:** The user requested that session should describe when trades occur rather than veto trades. The active config now admits every recognized session through the existing shared setting:

    engine_runner.allowed_sessions =
      ["asia", "london", "new_york", "overlap", "off_session", "closed"]

The active per-instrument override map is empty. Both the CRT filter and downstream adapter accept their known labels. No new runtime switch, source branch, formula or session clock was needed. Unknown session ordinals remain schema errors. To restore restricted hours, narrow this list.

This removes the **explicit session whitelist veto**. Existing session-dependent score components remain unchanged; the configuration does not make session absent from every scored model. Session features, hour labels and narrow-window labels remain available for analysis.

## Controlled replay

Input is the same hash-bound 1,469 native M15 candles as the [fresh replay](fresh-integrated-replay-2026-10-13.md), including 460 startup candles and 1,009 evaluation candles from September 28 through October 12. Its hash remains ce0f63f02064a8b4e07cd38a40400d718c697d5fb37392b68cdfecae34cc137e.

Three full BacktestRunner runs used the same source and candles:

| Arm | Explicit session policy | Simulated trades |
|---|---|---:|
| Control | Previous LONDON / NEWYORK / OVERLAP list | 0 |
| All sessions; tracing off | Every known label admitted | 2 |
| All sessions; tracing on | Every known label admitted | 2 |

All 1,469 canonical feature vectors—including session/hour—match between control and changed policy. No OFF_SESSION filter rejection remains in the changed-policy event stream. Session labels therefore remain informative without restricting eligibility through either whitelist.

The two trace-off/on trade ledgers match after excluding run_id and execution_intent_id. The latter is a uuid4-based derived journal identifier: [source](../../src/journal/trade_identity_v1_0.py). Event comparisons exclude run_id/identity_status; telemetry excludes run_id; summaries exclude run_id/artifact_timestamp. No price, cost, result, size, session or market timestamp was excluded.

## Price linkage and time groups

Both simulated trades are SHORT. Times below are saved broker-labelled bar-open timestamps; their completed-bar confirmation becomes available 15 minutes later. These are legacy approval-bar fills, not the reviewed next-quote implementation.

| Open label | Entry raw | Entry fill | Journal SL | TP1 | TP2 | Lots | Exit |
|---|---:|---:|---:|---:|---:|---:|---|
|September 29 19:00|4158.30|4158.09554|4160.03326|4157.04343|4156.62457|0.06|TP1 then TP2,19:30|
|October 5 18:00|4147.10|4147.26161|4157.26414|4131.85379|4126.77171|0.01|TP1 then runner stop,18:30|

Both openings retain narrow-window OFF_SESSION and canonical feature session2=NEWYORK. These are distinct classifications, not conflicting labels. The recorded hour groups are19 and18. The two samples do not establish a best hour or session.

The unchanged synthetic ledger reports +₹832.97 and +₹990.12, respectively, taking its configured ₹100,000 account to ₹101,823.09. These are **reported legacy replay values**, not verified broker-net profitability or results for the two allocation-risk account designs.

## Accounting and lifecycle gaps preserved

- The first engine opening event has SL4159.13771; the journal's existing minimum-ATR widening changes its recorded SL to4160.03326. This pre-existing divergence needs reconciliation.
- Both rows report net R above raw R. Both fields and fill prices are preserved in the structured evidence; do not treat the positive totals as validated until the legacy cost/fill accounting is audited.
- Costs remain backtest_g1g2_v2, not the newly captured ComponentCostModel. No recalibrated spread, commission, slippage or carry policy was silently activated.
- The reviewed frozen-sweep invalidation, next-quote entry and netRR≥1.5 admission are still not implemented. In particular, the October 5 setup had already breached the reviewed sweep invalidation before its retest. Allowing its session does not establish its structural eligibility under that proposal.
- Trade-state feedback is real in these runs: later state occupancy differs from the zero-fill control. No overall old/new state parity is claimed.

## Configuration and validation

Only engine_runner.allowed_sessions changed semantically in the production JSON. Before file SHA:3e4606692a68d6a38159231f745dd9c3ceb4cb88ddedad90bb9987cb9245de51; after:e637a411aad769776774c552637595eb7599112c5c17154b3284835a87ebbcb4. The loader's params-only config_hash remains7de09f62…; that hash equality is not behavior equality. Full file hashes distinguish these policies.

This modifies the active config in the attached isolated worktree. It does not deploy to the shared original checkout or a running service. Restore the previous list from commit56365bd to roll back.

Before editing:50 config/session tests passed. After editing: every canonical session ordinal was passed through the actual TrapValidatorEngine and accepted; unknown99 remained rejected. CRT resolved all six configured labels. Full source hashes match the prior replay. Required configuration, geometry, finding and documentation checks are executed by the completion validator.

[Structured results, price levels, time groups and run hashes](evidence/session-analysis-config-2026-10-13/summary.json).

Reproduce with the existing utils.isolated_config_root build_config_root/run_backtest authorities, pinned v2_htfcrt_2026_08 and data/mt5/XAUUSD_W2026-09-21-to-2026-10-12.csv. The control replaces only allowed_sessions with the saved previous list; the two changed-policy arms differ only in construction/bar-snapshot observation. Raw runs remain in ignored results/research/session_analysis_20261013. Source code and market-state math are unchanged.
