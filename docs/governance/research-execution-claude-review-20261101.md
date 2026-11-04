# Isolated research execution — Claude review and disposition

Claude reviewed the API, worker and tests through the installed, authenticated Claude CLI with tools disabled. The independent review and follow-up, model metadata and exact reviewed source hashes are preserved in [the review record](research-execution-claude-review-20261101.json). This was a CLI subscription review, not a claim to have read or modified Claude's active desktop chat.

The follow-up verdict was **CONDITIONAL PASS for the bounded XAUUSD pre-2025 pilot**, with no confirmed P1. It is not economic validation or approval of all repository research.

| Finding | Disposition |
|---|---|
| Raw/enriched row alignment | Require integer, increasing raw positions and exact timestamps; missing/misaligned mappings fail closed. Raw bars remain the exit authority even where feature rows are absent. |
| Assumed pending-order fills | Only strategy entries equal to the completed-bar close are supported. Other entries are counted as unsupported, not booked. |
| Sequence admission | Canonical corpus loading now requests sequence admission. WARN decisions are retained in the report; they are not relabelled APPROVE. |
| Hidden journal stop adjustment | Proposed and effective stop prices are recorded separately; the canonical effective stop drives the exit walk. |
| Unsupported spot/venue aliases | Exact XAUUSD allowlist; BTC spot and all aliases remain unavailable. No FX, short or leveraged replacement. |
| Provenance omissions | Hash source Python, configuration JSON/YAML/TOML, active model metadata and model artifacts before and after execution, plus active configuration and corpus bytes. Concurrent changes invalidate results. |
| Protected periods | Pilot accepts only saved windows ending before 2025. Later windows are refused pending explicit protected-window adjudication. This conservative access boundary is not a global holdout registry or a claim that every older observation is untouched. |
| Failed-job retry | Explicit retry requires failed status, confirmed process exit and no result. Preserve prior job pointer in an exclusive retry claim. Tests exercise refusals, retry and retained evidence. |
| Entry/target authority | Source inspection shows the journal copies raw entry and target into its TradeRecord; closing uses that record. Added equality assertions so future changes fail closed instead of walking inconsistent geometry. |
| Timezone bounds | Normalize both corpus timestamps and offset-bearing source bounds to naive UTC; request-worker tests cover Z/offset bounds. |
| Unbounded warmup | Limit total feature history to 20,000 bars. Refuse oversized prefixes rather than silently truncate state history. |
| Error accounting | Include warmup exceptions and continue counting known error messages after the bounded example set fills. |

Remaining limits:

- Uncertain claims without a persisted job, stopped jobs without confirmed exit, and orphaned running jobs are intentionally not automatically relaunched. Manual job/process reconciliation is still required. A general safe reclaim workflow remains pending.
- FM selection is an observation focus of one unchanged strategy, not a distinct filter, ablation or independent experimental variant. Different FM labels must not be counted as independent trials.
- Canonical strategy-context, level-lifecycle, swing-publication and volatility-regime tests were run. This is not an exhaustive independent causality certification of every pipeline feature or strategy.
- The canonical journal controls account sizing, measured costs and tax; broker margin/liquidity and unmeasured overnight carry remain limitations. Unknown carry makes economics incomplete.
- Configured TTL is interpreted in source-timeframe bars. Python/package versions are not a locked execution environment.
- Global completion remains subject to the shared checkout's governance and import-boundary failures. No production configuration, live orders, model promotion or performance certification is supplied.

The review hashes identify the submitted snapshots. Small follow-up fixes (UTC bounds, entry/target assertions, history cap, error accounting, and additional tests) were applied after the second review; the second review is not represented as a fresh approval of those later bytes.

Final verification: 112 scoped Python tests passed. Hypothesis/stale-plan, navigation, validation workspace, directional and chart-focus JavaScript checks passed; the 18-source dashboard bundle matches. Mandatory completion validation ran its required checks: 86 passed, one existing runtime-boundary check failed; shared governed changes also block repository-wide completion.

The dashboard launched job `47754c7378cc4d82a53ba08883984d7b` and displayed its successful result. [Source-pinned report](../../results/research_execution/9459c514fc75253aefe7fa320abb97f5e14343fbaa80d3b9faa0c5269fe5f958/report.json): XAUUSD LONG S2/FM-042, 500 evaluation bars in November 2024, current account B. One directional signal was refused (`net_target_below_min`, estimated net INR 2609.72 versus INR 3000); no trades booked, win rate null and capital unchanged. Corpus sequence admission was WARN and is preserved in the result. This checks the connection and refusal path, not profitability on real booked trades; measured money booking is covered by synthetic journal tests.
