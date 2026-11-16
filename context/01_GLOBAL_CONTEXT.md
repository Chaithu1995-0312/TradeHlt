# 01 · Global Context

> **GENERATED — do not edit by hand.** Regenerate with `python scripts/context/build_context.py` (the `Compile` trigger).
>
> A *derived view*, not a source of truth (MULTI_LLM_PROTOCOL.md §2: Shared Context is never authoritative on conflict). Edit the source, then re-Compile.
>
> **Sources:** docs/architecture/goal.md, CLAUDE.md


## Goal (plain language)

## 1. The goal in one paragraph

Tradelatest reads M15 price candles, scores each candle through four independent engines,
combines those scores into one decision, plans the trade (entry / stop / target), and lets
a risk gate approve or reject it. Nothing reaches production without passing governance
(validation, hashing, an audit trail). On top of that, the system is being migrated toward
an **event-driven, replay-governed, explainable, advisory-AI architecture** so that a
future LLM can load *one service at a time* instead of the whole codebase.

**Profit is not the primary objective.** The priorities, in order, are:

> **replay correctness > explainability > telemetry continuity > advisory-AI > (structure validity ≠ execution validity)**

In plain words: the system must reproduce the same results from the same inputs, be
explainable, never lose its measurement history, treat the LLM as advice (never a trigger),
and never confuse "the pattern is valid" with "the trade is safe to take."

### 1.1 Canonical economic targets (machine-readable — the Goal Layer)

The priority ordering above is the *governance* objective. The **economic** objective — what
the system is trying to achieve in business terms — lives as a machine-readable `goal` section
in the active production config (`configs/production/<ACTIVE_VERSION>.json`), id **G001**. It is
the economic-objective dimension that sits **alongside, never above**, the invariant ordering:
a config that hits every business target but breaks replay correctness is still rejected.

Current G001 targets (editable in the config — *not* hardcoded): 20–40 trades/month (max 80),
avg RR ≥ 2.0, win rate ≥ 0.35, max drawdown ≤ 10%, risk/trade 0.5%, expectancy ≥ 0.20R, on
M15 execution / H1 structure, reaction-only + human-execution.

Authority is **advisory-first**: every backtest emits a `goal_report` (measure-only telemetry
comparing measured metrics to G001 — see `BacktestMetrics.distribution["goal_report"]`), and a
dormant `goal.enforce` flag (default `false`) can later turn goal failure into a hard promotion
gate. It is dormant on purpose: under realistic exits the spine currently produces ~0.8
trades/month with negative expectancy (Program 1 closed, F-019→F-027), so the Goal Layer's job
today is to *quantify the gap to G001*, not to block. Full topic:
[`docs/topics/goal-layer.md`](../topics/goal-layer.md). Schema: `src/config_layer/goal_schema.py`.

### 1.2 Account goal (user, 2026-10-30)

**Find a rule that grows account B after costs and tax, proven on data the rule never saw.**

| Term | Value | Source |
|---|---|---|
| Account B | ₹1,00,000; ₹10,000 per trade; no compounding | `capital_management`, `backtest.use_compounding` |
| Maximum loss at the stop | ₹3,000 (0.3 × ₹10,000), stop exit cost included; smaller positions can lose less | `max_sl_fraction_of_trade` |
| Target | TP2 is the only target; 2R is the current fixed-R configuration, not enforced by the TP2-only guard | `require_tp2_final`, `setup.target_policy`, `legacy_tp2_multiple` |
| Tax | 31.2% on each winning trade | `tax_rate_on_profit` |
| Admission | a TP2 win must net ≥ ₹3,000 after cost and tax | `min_net_target_fraction_of_trade`, `execution_state_equation.md` §13.1 |

**Win rate needed.** For the illustrative full-risk 2R case, every loss is ₹3,000 and a win before fees keeps 2 × ₹3,000 × 0.688 = ₹4,128. Break-even is ₹3,000 ÷ (₹3,000 + ₹4,128) = **42.0875%**; positive expectancy requires a higher win rate, and costs raise this threshold when other terms stay fixed. This is conditional on those payoff assumptions, not a universal threshold for cash-capped spot positions. Evidence must identify actual payoffs, costs and tax assumptions on held-out or forward data with at least 30 trades, never only on the data the rule was found in.

**Worked check (BTCUSDT, 2026-10-30).** ACCUMULATION-FVG-WICK-001 won 34.1% of 293 trades over 2 years: +₹21,000 before tax, −₹1,66,200 after, before any fee. These are full-risk illustrations, not funded spot results. The FM search's shuffled-training-label test gives p=0.359 for the best training gross mean R; it does not test whether patterns beat the 42.1% threshold on later months. The separate report lists 376 patterns clearing its train and holdout threshold with holdout n≥10; these overlapping, searched groups are descriptive results, not independent confirmations. Evidence: `results/research/accumulation_equation_link_20261030/`, `results/research/accumulation_fm_patterns_20261030/`.

**Forward chronology.** The original contract declares forward start 2026-10-09 but was frozen on 2026-10-20. October 9–19 can only be called unseen historical validation if its exclusion from exploration is demonstrated; it is not automatically prospective after-freeze evidence. Keep the later TP2-only exit policy distinct from the original frozen label ruler. No completed forward-test result is claimed here.

**Search stopping policy (user, 2026-10-30).** Close a rule that fails the two-year study rather than re-search it on a longer history; wait for forward data. This controls research effort and repeated selection. It is not proof that more history cannot reveal different conditional outcomes or that no edge exists.

**Bug sweep in service of this goal (2026-10-30).** Before trusting any result against this goal, the money path is swept for semantic bugs. Trace: [`flow_review/SWEEP_2026-10-30.md`](../../flow_review/SWEEP_2026-10-30.md).

**Known economic gaps:**
- G001 above asks for win rate ≥ 0.35 at avg RR ≥ 2.0. At 2R that loses money after the 31.2% tax, so G001 sits below this goal's break-even.
- The user selected **Binance BTCUSDT spot**, so ₹10,000 is the cash allocation, not leveraged margin. The older BTC study's margin-based sizing is not spot evidence. On that cash allocation, ₹3,000 net requires a 43.6047% rise before fees under the configured tax/conversion basis. The best observed rise across complete 40-bar H4 horizons was 30.3554%; the [feasibility bound](../analysis/btc-spot-feasibility-20261030.md) is not an admission count or strategy win rate. Cash-allocation enforcement, historical BTC costs and quote conversion still need an explicit executable spot route; this documentation does not activate one.

**Interpreters are measured against this goal, never asserted.** Any future interpreter (P&F,
Wyckoff, Market Profile, Order Flow) must satisfy the frozen Interpreter Contract
(`src/interpreters/contract.py`) and is measured by bridging to a research `Hypothesis`
(`InterpreterHypothesis`) through the existing `forward_walk` + `QualificationGate` — so "does it
help G001?" is answered by Δ vs baseline, not by how smart it sounds. See
[`docs/topics/interpreter-contract.md`](../topics/interpreter-contract.md).

## What the system is

## 1. Project Summary

**Tradelatest** is a Python >=3.10 quantitative trading system that ingests M15 OHLCV candles, scores each bar through four independent engines (CRT, Gaussian, Zone Gate, RR), fuses the scores under a weighted-completeness gate, plans entry/SL/TP via `ExecutionPlannerV1_2`, and approves the final position through `UltronRiskGate`. Governance sits on top: no config reaches production without an approved `ValidationReport` from `ConfigValidator.validate()`, SHA-256 hashing, and an append-only `promotion_log.jsonl` audit trail. An AI automation agent (REPL, BitNet 3B, deterministic `PLAN_REGISTRY`), an expansion engine for bounded parameter search, and a stdlib HTTP control plane complete the system. Everything is file-backed — **no database, no message broker, no cloud deps**.

## Operating doctrines (full text in CLAUDE.md — read there, do not re-derive)

- §4.0 ORIENT_RUNTIME + Runtime Truth Precedence (branch-scoped, file-driven)
- §6.1 Intelligence Compounding (zero intelligence loss; goal-first ROI)
- §6.2 Repository Truth Maintenance (zero silent truth divergence)
- §6.5 Config-First + Authority Ladder (evidence > doctrine; authority is earned)
- §12 Trigger Vocabulary · §13 Multi-LLM Layer
