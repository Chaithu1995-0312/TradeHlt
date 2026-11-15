# Coding LLM handoff — XAUUSD strategy research
Checkpoint: 14 October 2026. This is a decision and continuation summary, not a verbatim transcript. Historical documents retain their original point-in-time statuses.

## Your assignment
Continue the already frozen historical RR comparison. The user wants to monitor progress, not repeatedly redesign rules or approve routine steps. Keep it simple: reuse existing code, fix the actual blocker, validate, report. No new entry hypothesis, production activation or live trading.

Use this exact isolated checkout:
`C:\Users\Hi\.codex\worktrees\crt-replay-match-design\Tradelatest`
Branch: `codex/crt-replay-match-design`.

The shared `D:\Tradelatest` has concurrent work; do not modify, stage or commit it. Its venv interpreter can be used: `D:\Tradelatest\venv\Scripts\python.exe`. Observed runtime: Python 3.12.14, NumPy 2.5.3, pandas 3.0.5. Read CLAUDE.md and the mandatory construction protocol first. Source wins over summaries.

## Conversation decisions to preserve
- The initial goal was to compare engine/resolver states with sequential candle and screenshot evidence. Engine/resolver parity establishes equivalence, not market correctness. Do not claim a whole-chart ideal-trade total without reviewing all visible candles.
- Every strategy needs explicit direction, causal entry timing, pre-entry structural SL and pre-entry TP. A bearish candle alone does not decide SHORT momentum versus LONG pullback.
- Session timing should be diagnostic, not silently filter otherwise valid trades. Do not add session filtering to this study.
- Costs consume the risk budget. Spread is a price difference, not a time gap. Do not count spread/slippage twice.
- Earlier tight-stop and same-entry-candle losses motivated lifecycle/cost review. They do not authorize selecting a new ATR minimum after seeing results.
- The user requested July/August XAUUSD, H4/H8 strategy decisions and M15 execution arithmetic, LONG/SHORT comparisons, profitable-zone feature ranges and existing-code strategy discovery.
- Winning-zone ranges are descriptive. Measure losers and overlap too; never turn the winner median into an automatically validated threshold.
- The user considered a LONG/SHORT sequence. The frozen test does not force alternation.
- Earlier proposed bearish-body >= full friction, unconstrained minimum SL, and “maximum reachable TP” were discussion hypotheses, not accepted replacements for this frozen test. Future reach cannot define an entry-time target.
- The long pasted FM/state equations are claims to check against source, not authority to bypass canonical implementations.
- Preserve direction geometry: LONG SL < entry < TP; SHORT TP < entry < SL.
- User previously authorized force-staging owned files and commits with --no-verify. This does not waive validation or authorize staging others' work. No push or deployment requested.

## Frozen test: do not change these inputs
Authority: `docs/research/htf-rr-grid-v1/`, especially specification.json, oracle-basis.json and validation-plan.json. Frozen design files saying UNIMPLEMENTED describe their creation checkpoint; preserve them and consult current evidence for implementation status.

| Item | Agreed basis |
|---|---|
| Data | data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv; 2,300 M15 Bid-proxy bars |
| Scoring dates | July 16 00:00 through August 8 00:00 exclusive; last bar August 7 23:45 |
| Clock | Existing reviewed file/hash declaration MT5_SERVER_NY_DST; UTC+3 in this period |
| Decisions | H4 and research-composed H8; both LONG and SHORT |
| RR grid | 1.5, 3, 5 ordinary net R |
| Counts | 666 fixed candidates × 3 RR = 1,998 paired records; 270 sequential books |
| Arms | BREAKOUT_BOTH, SWEEP_RECLAIM_BOTH, ALL_LONG_CONTROL, ALL_SHORT_CONTROL, SELECTED_FEATURE |
| Position lifecycle | One position per book; skip occupied signals and simultaneous opposite conflicts; no forced alternation |
| Exit policy | Single target; no partials, trailing, stop widening, TTL or terminal sale; EOF positions unresolved |

H4 requires 16 complete M15 children. H8 pairs two adjacent complete H4 candles at broker 00/08/16 anchors. ATR14 is the trailing simple mean of 14 true ranges from complete same-frame parents. Missing context stays missing. Retain canonical admission and known gap warnings.

Entry is the first available M15 OPEN within 120 minutes of nominal parent close, respecting actual parent availability. Entry admission sees OPEN only:
- LONG: E = Bid open + spread + entry slippage; SL = signal low - 0.2 × parent ATR, Bid trigger.
- SHORT: E = Bid open - entry slippage; SL = signal high + 0.2 × parent ATR + spread, Ask trigger.
- The prior range is the adjacent complete same-frame candle, not a confirmed swing.

Keep the selected exposed-data rules unchanged: H4 LONG body_ratio >= 0.66; H4 SHORT body_strength <= 0.5; H8 LONG lower_wick_ratio >= 0.2; H8 SHORT body_ratio <= 0.33. No refit.

## Account, cost and equation basis
| Account | Capital INR | Allocation INR | Risk budget |
|---|---:|---:|---|
| baseline | 100,000 | — | 1% current equity; compounding |
| A | 1,000,000 | 100,000 | 30,000 fixed |
| B | 100,000 | 10,000 | 3,000 fixed |

Account A's 30% allocation risk is a comparison assumption. Allocation is not an implemented margin/leverage/notional cap. A 1.5R target does not automatically return the entire allocation.

Contract size = 100 oz/lot; FX = 84 INR/USD; lot step/minimum = 0.01; maximum = 10. Floor through canonical sizing; reject below minimum, never round up.

All costs below are USD/oz:
| Scenario | Spread | Entry slip | Stop/market exit slip | Commission round trip |
|---|---:|---:|---:|---:|
| BASE | 0.09 | 0.09 | 0.09 | 0.08 |
| SPREAD_011 | 0.11 | 0.09 | 0.09 | 0.08 |
| JOINT_TAIL_PROXY | 0.40 | 0.32 | 0.32 | 0.08 |

BASE full modeled friction is 0.35; stress cases come from the frozen SBR validation plan. Historical actual spread/fills/funding are unknown. Funding proxy: LONG -0.5759, SHORT +0.39793 per oz per weighted night, broker-midnight Wednesday triple. Remove positive credits while retaining debits for sensitivity.

For d = +1 LONG or -1 SHORT:
```text
R = d(E - SL) > 0
cSL = stop_slip + 2*commission_per_side + carry_reserve
D = R + cSL
cTP = market_exit_slip + 2*commission_per_side + carry_reserve
Q(m) = m*D + cTP
TP = E + d*Q(m)
lots = canonical_floor_and_limits(risk_budget / (D*100*84))
net_INR = [d(exit_fill-E) - 2*commission_per_side + signed_carry]*lots*100*84
net_ordinary_r = net_INR / (lots*100*84*D)
net_raw_r = net_INR / (lots*100*84*R)
```
Spread/entry slip are already in geometry; exit slip in exit fill; commission/carry once. Reserve = 0 preserves the comparator. Future carry and adverse gaps can exceed ordinary risk. Keep native gross R, net raw R and net ordinary R distinct.

## What is already measured
Read `docs/analysis/htf-range-discovery-2026-10-14.md` and its evidence. Original exposed 1.5R research contains 666 labels and 90 sequential books. It searched 56 feature cuts; this is not out-of-sample validation.

H8 BASE selected-feature account A settled +INR58,865.80: LONG +56,757.64, SHORT +2,108.16. Account B settled +INR3,771.49: LONG -330.15, SHORT +4,101.64. Different lot feasibility and occupancy explain why B is not simply A divided by ten. Some other books remain unresolved.

`docs/analysis/all-frame-feature-decode-2026-10-14.md` records 48-feature contexts across M15/H1/H4/H8/D1/W1/MN1 and all ten native strategy decodes. H4 LONG breakout: 9 wins/13 settled, 2 unresolved; H8 LONG sweep/reclaim: 3/3, tiny sample. Winner/loser ranges overlap.

This isolated study uses schema6.0/48; the shared checkout has schema9.0/79. Do not mix schemas. Full H8 vectors lack warmup; the frozen geometry inputs are independently available. Native S1–S10 trend/ATR/sizing gaps are separate work, not permission to alter frozen entry rules. Shared checkout already has some repairs; do not blanket-backport.

`docs/research/htf-source-input-v1/` rebuilt all 666 inputs and 3,330 admission decisions; recorded 31 identity checks including 28 rejection cases. The frozen RR study does not invoke S1–S10 or require full canonical-vector admission.

## Current implementation and exact blocker
Checkpoint HEAD before this documentation handoff: 46142a1. Adapter source commit: dd52c22ecfe215c7dc7725443f5e4626f5b319fd. Prior implementation commit: f100917bfccd1dfb27541acab7516951c8c0e411.

Implemented research adapter: `src/research/oracle/htf_fixed_rr.py`.
Tests: `tests/research/test_htf_fixed_rr.py`.
Source attestation: `docs/research/htf-rr-adapter-v1/source-binding.json`.

The adapter checks opening quotes before intrabar extremes. ReviewedExecution owns entry-bar exits; multi_tp_walk plus reference_walk check true-index later bars. One-step TIMEOUT continues; EOF stays unresolved. Partial=0; native trail=None, reference trail=0.0. Native gross R stays absent when native code did not own the event.

Recorded pre-market checks: 345 passed, 8 warnings. Final driver/declaration source guard: 46 focused tests passed afterward. These are implementation checks, not replay results. Rerun required completion checks after final source changes.

**First integrated attempt rejected before outcomes: “unpinned loaded executable”.** Five imported files are absent from the current 155-pin attestation:
```text
src/governance/__init__.py
src/governance/bitnet_governance_executor.py
src/governance/orchestrator.py
src/governance/reflection_buffer_advanced.py
src/governance/shadow_promotion_gate.py
```

See validate_source_extension and admitted_inputs in the adapter. The source-extension allowlist currently permits only the adapter, research_walks registry and adapter identity additions. Review the actual import chain, explicitly admit/pin required dependencies or safely eliminate unnecessary imports. **Do not disable the loaded-source guard or admit arbitrary sources.**

Preserve the rejected attempt in:
`docs/analysis/evidence/htf-rr-grid-2026-10-14/validation.json`.

New parity.json, paired.json, portfolios.json and summary.json do not exist at handoff. New 1.5R parity and 3R/5R market outcomes are NOT_RUN. The adapter/grid completion manifest is still outstanding.

## Continue from here
1. Verify checkout/status; read the source, frozen files and rejection evidence. Fix only the dependency admission issue; add focused rejection coverage.
2. Validate and commit owned source changes. Rebuild the separately versioned source-binding v2 from that exact commit; preserve all original numerical inputs/pins. Update declaration/driver hashes consistently and commit the attestation before replay.
3. Reproduce every original 666 label and all 90 original 1.5R books first. Price tolerance 1e-8, INR cash 1e-6, planned RR 1e-10; events/times exact. Preserve failures. No altered targets until parity passes.
4. Run all predeclared 3R/5R cells once. Publish all 1,998 paired records and 270 books, including zeros/rejections/censors, LONG/SHORT contributions, costs/carry, duration and actual risk overruns. Paired overlapping labels are not portfolio returns.
5. Review recorded entry/SL/TP/exit traces and cash identities. No full-population RR ranking with unresolved outcomes; common-settled diagnostics remain descriptive.
6. Complete the existing impact manifest's required checks and completion validation, then commit explicit owned outputs. No push/live deployment. Do not call historical maximum profit a validated edge.

Driver: `docs/analysis/evidence/htf-rr-grid-2026-10-14/method.txt`.
From the isolated root, after source admission is repaired:
```powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'D:\Tradelatest\venv\Scripts\python.exe' -c "from pathlib import Path; p=Path('docs/analysis/evidence/htf-rr-grid-2026-10-14/method.txt'); exec(compile(p.read_text(encoding='utf-8'),str(p),'exec'))"
```
Active impact manifest: `docs/governance/build_manifests/CH-htf-oracle-adapter-v1.impact.json`. Use the construction protocol to create/validate its completion manifest; do not treat the handoff's doc completion as grid completion.

Original `docs/research/short-break-retest-v1/` is a separate frozen SHORT strategy. Its source seal and reserved forward period October14–January1 remain untouched; they do not certify this new study.

Monitor with brief evidence-based updates: source admitted → original parity passed → full grid finished → traces audited → completion checks passed. Ask only for genuinely missing information or authorization. Do not add frameworks, retune thresholds, extend dates, or start fresh forward validation.
