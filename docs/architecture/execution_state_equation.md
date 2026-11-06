# Execution State Equation from Strategies

**Status:** Specification + reference implementation (`src/core/execution_state_equation.py`)  
**Scope:** Derivation of CRT execution state `E_t` from strategy signal outputs  
**Authority:** None — descriptive formalism; does not modify production config or engine behavior

---

## 1. Notation

| Symbol | Domain | Meaning |
|--------|--------|---------|
| `t` | ℕ (bar index) | Current bar |
| `E_t` | `CRTState` | Execution state at bar `t` (12 members) |
| `σ_t` | `[0,1]⁵` | Strategy signal vector at bar `t` |
| `σᵢ,t` | `[0,1]` | Score of strategy `i` at bar `t` |
| `W` | `[0,1]⁵, Σwᵢ = 1` | Fusion weights |
| `wᵢ` | `[0,1]` | Weight of strategy `i` |
| `s_t` | `[0,1]` | Pre-convergence fused score |
| `ŝ_t` | `[0,1]` | Post-convergence score |
| `D_t` | {execute, reject} | Decision at bar `t` |
| `C_t` | context | Bar context (OHLCV, ATR, regime, session, sweep_price, etc.) |
| `τ` | `[0,1]` | Decision threshold |
| `ρ` | ℝ₊ | Convergence penalty parameters (variance λ, entropy μ) |
| `T` | `CRTState × {execute,reject} × C → CRTState` | State transition function |

**Strategy indices:**
- `i = crt` — CRT structural engine score
- `i = gaussian` — EMA momentum kernel (Gaussian scorer)
- `i = zone` — Feature cluster similarity (zone gate)
- `i = rr` — Candle commitment (reward:risk geometry)
- `i = consensus` — StrategyOrchestrator consensus (5th engine, optional)

---

## 2. Layer 1 — Strategy Scores

Each strategy produces a score in `[0, 1]` from bar features and its own config:

```
σᵢ,t = fᵢ(features_t, configᵢ)   for i ∈ {crt, gaussian, zone, rr, consensus}
```

| Strategy | Source | Score extraction |
|----------|--------|-----------------|
| `crt` | `crt_engine_v2.CRTEngine` | `engine_results["crt"]["score"]` |
| `gaussian` | `engines.ema_momentum_kernel` | `engine_results["ema_momentum_kernel"]["score"]` |
| `zone` | `engines.feature_cluster_similarity` | `engine_results["feature_cluster_similarity"]["score"]` |
| `rr` | `engines.candle_commitment` | `engine_results["candle_commitment"]["score"]` |
| `consensus` | `StrategyOrchestrator` | `engine_results["strategy_consensus"]["score"]` (0.0 if absent) |

Missing engines → `σᵢ,t = 0.0`. A dead engine (zero mean and variance over rolling window) is excluded from fusion (see §3).

---

## 3. Layer 2 — Fusion

Weighted aggregation of strategy scores:

```
s_t = (Σ wᵢ σᵢ,t) / (Σ wᵢ)     over included strategies only
```

**Inclusion rules:**
1. Dead engines (mean=0, var=0 over rolling window) → `wᵢ = 0` but `σᵢ = 0` retained in denominator
2. `consensus` included only if `w_consensus > 0`
3. Weights must sum to `1.0 ± 0.01` (enforced by `FusionEngine.compute()`)
4. Regime-aware weight profiles may override scalar weights (see §7)

**Dead-engine exclusion:** If `feature_cluster_similarity` is detected dead, `w_zone = 0` and its score contributes 0 to the numerator; its configured weight remains in `total_w`.
---

## 4. Layer 3 — Convergence (Stability Penalty)

Post-convergence score penalizes strategy disagreement:

```
ŝ_t = s_t × (1 − P_var)   where P_var = sigmoid_variance(σ₁..σₙ; k_ρ, t_ρ)
```

**Components:**
- **BitNet dampening:** `zone_score = zone_score⁴` if `zone_score > 0.5` (only in full ConvergenceController path)
- **Sigmoid calibration:** `sᵢ = 1 / (1 + exp(−k·(sᵢ − t)))` applied to each calibrated score
- **Disagreement penalty:** `P_var = sigmoid(variance(calibrated_scores))` — high variance → stronger penalty
- **Entropy tracking:** `H = −Σ pᵢ ln(pᵢ)` where `pᵢ = σᵢ / Σσⱼ` — informational, logged per bar

**Cold start:** Fewer than `_WARMUP_BARS` outcomes → returns raw average with `variance=0`, `entropy=0`, `threshold=τ₀`.

---

## 5. Layer 4 — Decision

```
D_t = execute   if   ŝ_t ≥ τ   ∧   ¬conflict(σ_t)   ∧   ŝ_t ≥ abs_floor
D_t = reject    otherwise
```

**Directional conflict:** Extract non-zero directions from each strategy payload (`+1` LONG, `−1` SHORT, `0` none). If active directions contain both signs → conflict.

**Conflict resolution policy:**
- `conservative` → reject on any conflict
- `majority` → majority direction wins, continue scoring (conflict logged)
- unknown → conservative default

**Absolute quality floor:** `abs_floor` prevents forced trades during low-signal regimes where adaptive threshold self-lowers.

---

## 6. Layer 5 — State Transition

```
E_t = T(E_{t-1}, D_t, C_t)   → CRTState
```

`T` is the existing CRT transition function implemented in:
- `config_layer/crt_transition_ops.py` — pure structural checks
- `config_layer/crt_constructor.py` — `CRTConstructor.step()` dispatches by state
- `src/config_layer/crt_engine_v2.py` — `CRTEngine.process_candle()` — full bar loop

**Execution-timeframe states (9):**
`RANGE, SWEEP, DISPLACEMENT, EXPANSION, RETEST, EXECUTION, RESOLUTION, SHADOW_PENDING, EXPIRED`

**Parent-timeframe states (3, disjoint sub-graph):**
`RANGE_C1, MANIPULATION_C2, DISTRIBUTION_C3` — never cross into execution graph

**Transition priority (within-candle order):**
1. `RANGE`: shadow TTL tick → sweep detection → shadow resume or SWEEP
2. `SHADOW_PENDING`: integrity check → SHADOW_PENDING → SWEEP → EXPANSION (two hops)
3. `SWEEP`: → DISPLACEMENT, else sweep-age expiry → RANGE
4. `DISPLACEMENT`: → EXPANSION
5. `EXPANSION`: retest_stop_guard breach → RANGE, else RETEST (priority 4), else TTL → EXPIRED
6. `EXPIRED`: → RANGE

`RETEST / EXECUTION / RESOLUTION` belong to confirmation and position services, not the constructor.

---

## 7. Regime-Aware Weights

`W` may be selected by regime label:

```
W_regime = cfg.regime_fusion_weights[_REGIME_NORM(regime)]
```

| Regime | Normalized key | Source |
|--------|---------------|--------|
| TRENDING | `"TRENDING"` | `regime`/`trend` |
| RANGING | `"RANGING"` | `range` |
| VOLATILE | `"VOLATILE"` | `high_volatility`/`volatile` |
| UNKNOWN | `"UNKNOWN"` | `neutral`/`unknown`/fallback |

**Weight resolution priority:**
1. Explicit `weights=` override (must sum to 1.0 ± 0.01)
2. Explicit `regime=` lookup → regime profile
3. Scalar `FusionConfig` defaults (backward-compatible)

---

## 8. Invariants

1. **Determinism:** Given identical `σ_t`, `W`, `E_{t-1}`, `C_t`, and `τ` → identical `E_t`.
2. **Boundedness:** `0 ≤ ŝ_t ≤ 1` (clamped at every layer).
3. **Weight conservation:** `Σ wᵢ = 1.0` (tolerance ±0.01).
4. **Dead-engine safety:** A permanently-zero engine cannot suppress all signals.
5. **Conflict safety:** Opposing directional signals never produce `execute` under conservative policy.
6. **No state mutation:** All functions are pure; callers own tracing, commits, and telemetry.

---

## 9. Reference Implementation

See `src/core/execution_state_equation.py` — a pure, typed module that computes `E_t` from strategy outputs using the existing engine contracts. It does not modify `crt_engine_v2.py`, `fusion_engine.py`, or `decision_engine.py`; it composes them.

> **Review 2026-10-29:** the sentence above is not true as written — see ESE-01 below. Sections 1–9 are kept as originally written until the fixes in §11 run.

---

## 10. Semantic Goals (numbered)

Each goal states what a layer is supposed to **mean**. Every issue in §11 names the goal it breaks, so a later reader (human or LLM) can close an issue by checking it against one goal instead of re-deriving the whole design.

| Goal | Layer | Meaning the layer must have |
|---|---|---|
| **ESE-G0** | whole doc + module | Describes the running system exactly. One authority per quantity: this module reads or calls the real code; it never holds a second copy of a formula. |
| **ESE-G1** | Layer 1 — scores | `σᵢ,t` is exactly the score the real engine emitted on that bar, read from the key that engine actually writes. |
| **ESE-G2** | Layer 2 — fusion | `s_t` equals `FusionEngine`'s weighted score for the same inputs and active-config weights, including dead-engine and missing-consensus handling. |
| **ESE-G3** | Layer 3 — convergence | `ŝ_t` equals `ConvergenceController`'s output on the active config (`sig_t`, `penalty_sig_t`, zone dampening, the 4 engines it calibrates). |
| **ESE-G4** | Layer 4 — decision | `execute` only when every gate the real code applies passes, with the active thresholds. Every unknown or tied case fails **closed** (reject), as the real code does. |
| **ESE-G5** | Layer 5 — state | Forward CRT structure transitions are set by **market structure** (sweep, F-074 displacement, retrace, TTL) in `crt_engine_v2`. Fusion cannot invent a structural transition. Under the user's EQV-01 decision, an actual fusion veto cancels the same-bar unbooked intent through the engine-owned refusal/reset-to-RANGE operation. |
| **ESE-G6** | evidence | Every claim in this doc is backed by a test or a source citation that a clean checkout can run. |

---

## 11. Issue Tracker

**Rules.** IDs are permanent (never renumbered or deleted; close by changing `Status`). `Category` uses the §6.8 close vocabulary. `Mandatory = YES` means it must be fixed before this module or doc is used for anything — every `CONFIRMED DEFECT` is mandatory. `Fix order` is the planned sequence; fixes start only after the discussion is closed. All rows found 2026-10-29 by running the module on `v2_htfcrt_2026_08` (the active version).

| ID | Goal | Where | Issue | Evidence (reproduced) | Category | Mandatory | Fix order | Status |
|---|---|---|---|---|---|---|---|---|
| ESE-01 | G0 | module docstring; doc §9 | Claims to "compose existing contracts" but imports only `CRTState`/`Direction` and re-writes fusion, convergence and decision by hand — a second copy of three authorities. | Import list at `execution_state_equation.py:24`; layers 2–4 contain their own formulas. | CONFIRMED DEFECT | YES | 2 | OPEN |
| ESE-02 | G5 | `transition_state` | Invented transition table: any `execute` steps the state forward one hop (RANGE→SWEEP→…). Real CRT moves on structure; fusion only vetoes after `TRADE_OPENED`. Cause and effect are reversed. | `RANGE` + all engines 0.9 + consensus present → `RANGE → SWEEP (sweep detected)` with no sweep anywhere in the input. | CONFIRMED DEFECT | YES | 1 | OPEN |
| ESE-03 | G5 | `transition_state` | Reject in `RETEST`/`EXECUTION` jumps to `RANGE`; reject elsewhere "holds". Neither rule exists in `crt_engine_v2`. | Code path at the `decision == "reject"` branch; `SWEEP` + reject → `rejected → hold`. | CONFIRMED DEFECT | YES | 1 | OPEN |
| ESE-04 | G5 | `transition_state`; doc §1 | Doc says `E_t` has 12 members, but the 3 parent states return "no transition defined". | `RANGE_C1` + execute → `(RANGE_C1, 'no transition defined')`. | CONFIRMED DEFECT | YES | 1 | OPEN |
| ESE-05 | G3 | `ConvergenceParams` | Uses `t=0.15` for both score calibration and the penalty. Active config: `sig_t=0.6`, `penalty_sig_t=0.5`. Perfect agreement still costs a 23% penalty (real ≈ 2%). | All scores 1.0 → converged 0.7685, penalty 0.2315. | CONFIRMED DEFECT | YES | 3 | OPEN |
| ESE-06 | G3 | `apply_convergence` | Calibrates the consensus slot even when its weight is 0; the real controller calibrates only 4 engines. A missing consensus inflates variance and causes rejects. | 4 engines at 0.9, consensus weight 0 → `reject low_score` (fused 0.9, converged 0.5493, penalty 0.3896); adding consensus 0.9 flips it to `execute`. | CONFIRMED DEFECT | YES | 3 | OPEN |
| ESE-07 | G3 | `apply_convergence`; doc §4 | Zone dampening (`score**4` when > 0.5) and the adaptive threshold are described in the doc but not implemented. | `convergence_controller.py` step 1 / step 5 have no counterpart in the module. | CONFIRMED DEFECT | YES | 3 | OPEN |
| ESE-08 | G4 | `decide` | `below_quality_floor` branch can never fire (`threshold*0.5 < threshold` is already rejected as `low_score`); `abs_quality_floor` is never read. | `decide(0.2, …)` → `low_score`; no input reaches the floor branch. | CONFIRMED DEFECT | YES | 4 | OPEN |
| ESE-09 | G4 | `decide` | `majority` policy computes no majority; a 1-vs-1 tie returns `execute`. Real `FusionEngine` rejects ties (`directional_conflict_tie`). | `decide(0.9, …, {+1, −1}, majority)` → `('execute', None)`. | CONFIRMED DEFECT | YES | 4 | OPEN |
| ESE-10 | G4 | `decide` | Unknown policy name returns `execute`; real `FusionEngine` defaults to conservative reject. Fails open. | `policy='typo'` with conflict → `('execute', None)`. | CONFIRMED DEFECT | YES | 4 | OPEN |
| ESE-11 | G4 / §6.5 | `DecisionParams`, `ConvergenceParams`, `_sigmoid` | Behavioural numbers hard-coded (0.55, 0.30, 8.0, 0.15). Active DecisionEngine threshold is 0.45 (adaptive 0.45–0.65). Config-first rule: read from config, no silent defaults. | `configs/production/v2_htfcrt_2026_08.json` `decision_engine.score_threshold = 0.45`. | CONFIRMED DEFECT | YES | 4 | OPEN |
| ESE-12 | G2 | `fuse_scores` docstring; doc §3 rule 1 and dead-engine paragraph | Text says a dead engine keeps its weight in the denominator; the code (like the real `FusionEngine`) removes it. Doc contradicts code. | `fuse_scores` sets `w=0` before summing `total_w`; `fusion_engine.py` does the same. | DOCUMENTATION GAP | YES | 5 | OPEN |
| ESE-13 | G5 | `ExecutionContext` | Accepted by `transition_state` and `compute_execution_state` but never read. | No read of `context` in either function. | CONFIRMED DEFECT | YES | 1 | OPEN |
| ESE-14 | G1 | `compute_strategy_scores` | Falls back across guessed keys (`final`, `zone`, `rr`, `confidence`). Not checked whether each real engine writes those keys or whether `rr` is in [0,1]. | Not yet verified against each engine's return dict. | INSUFFICIENT EVIDENCE | check first | 2 | OPEN |
| ESE-15 | G6 | whole module | No test file exists; the "all tests pass" table in the hand-off was one-off manual checks. Nothing imports the module. | No `tests/**/test_execution_state*`; repo grep finds no importer. | TEST / CONTRACT GAP | YES | 6 | OPEN |
| ESE-16 | G0 | process | Added under `src/` with no §3.3b build-impact manifest or completion check. | No manifest for this change. | TEST / CONTRACT GAP | YES | 6 | OPEN |

**Outside this module (found in the same review, tracked here so it is not lost):**

| ID | Where | Issue | Category | Mandatory | Status |
|---|---|---|---|---|---|
| ESE-X1 | `assistant_project.md` | File has NUL bytes in its first 8 KB, so the Edit/Write tools refuse it and the §6 session log cannot be appended safely. Writer unknown (concurrent sessions). FIXED 2026-10-29: one run of 1,612 NULs (in git since af2bda3d, 2026-10-14; original text unrecoverable) replaced by a marker comment; pre-fix copy `logs/archive/assistant_project_pre_nul_fix_20261029.zip`. | CONFIRMED DEFECT | YES | CLOSED |

### 11.1 Equation validation runs

Script: `scripts/analysis/equation_validation.py` (SCR-520). `run` executes the real backtest on a declared short XAUUSD window; `check` reads only that run's own artifacts and writes one PASS / FAIL / NOT_REACHED row per `EQ-T*` term. It never recomputes a formula.

**Run 1, 2026-10-29.** Config `v2_htfcrt_2026_08`. Corpus `data/mt5/W2026-08-03_to_2026-09-24/XAUUSD_M15.csv` (3,578 bars, 2026-08-02 22:00 → 09-24 20:45 UTC, clock reviewed). Results: `results/equation_validation/2026-10-28/run_20261028_220044_…/equation_validation.{json,md}`. 9 PASS · 1 FAIL · 6 NOT_REACHED; 1 setup, 0 recorded trades (1 vetoed `weak_setup`).

| ID | Term | Issue | Evidence | Category | Mandatory | Status |
|---|---|---|---|---|---|---|
| EQV-01 | EQ-T09 | Historical issue: fusion-vetoed CRT-0001 remained in EXECUTION for 26 bars and later produced a virtual stop, blocking new setups. User decision 2026-10-31: cancel immediately. Actual EngineRunner REJECT/REJECTED/HOLD or fail-closed exception now hands the fresh refusal to `reject_unbooked_trade`, releasing the newborn intent and resetting RANGE without an exit/PnL. Actual admitted positions and the explicit configured bypass are preserved. Later setup sequences may intentionally differ from historical gate-on/off parity. | `tests/test_fusion_veto_lifecycle.py`; `TRADE_ADMISSION_REJECTED`; `veto_mode=cancel_unbooked` | USER AUTHORIZED 2026-10-31 | YES (decision implemented) | FIXED |
| EQV-02 | EQ-T01 | The L0 trace row's note says `rows≈UNKNOWN`, while the same row's `corpus_rows` field correctly holds 3,578. The note text is stale. | `layer_trace` L0 row (`backtest_v2.py:3406`) | CONFIRMED DEFECT | YES | OPEN |
| EQV-03 | EQ-T11/T12/T13 | Not reached: 0 recorded trades in this window, and the trade-level checks are not written yet (`TODO`). Needs a window that records trades. | `equation_validation.json` | TEST / CONTRACT GAP | YES | OPEN |
| EQV-04 | EQ-T08 | Strategy signals have no trace layer, so they cannot be checked from run artifacts. | `layer_trace` layers present: L0, L1, L3–L7 | TEST / CONTRACT GAP | YES | OPEN |
| EQV-05 | data | The last two months of the main corpus (`data/XAUUSD_W2026-03-23-to-2026-05-21.csv`, an exact 3,949-row slice of `data/mt5/XAUUSD_M15.csv`) are refused because its clock is not human-reviewed. An in-memory slice of the full corpus is refused too (`crt_run_binding.py:36-38` requires the full admitted feed). | `ClockProvenanceError`; CRTRunBinding `ValueError` | USER AUTHORIZATION REQUIRED | decision | OPEN |

**Why this fix order (ESE rows):** ESE-02/03/04/13 first because they decide what the module *means* (G5) — if the answer is "fusion never moves the state", Layer 5 is deleted rather than patched. ESE-01 next: if layers 2–4 call the real `FusionEngine` / `ConvergenceController`, then ESE-05…ESE-11 close by construction instead of being patched one by one. Doc and test rows last, written against the final shape.

---

## 12. Core Equation Cards — CRT M15 execution walk

> **Joined map (2026-11-02, user design).** These cards are one layer of the whole chain:
> candles → FM features → feature states → CRT state → strategy signal → trade plan + account
> → exit walk → goal. `scripts/analysis/build_equation_map.py` reads every layer from its
> source on each run (ontology FMs, `market_crt_states.yaml`, these cards, S1–S17 `compute()`
> via AST, active account rules, exit walk) and writes `results/equation_map/` JSON + page,
> with the links and the unregistered gaps. `src/research/equation_chain.py` is the CPU
> reference evaluator: one strategy on a date window, CRT state per bar joined to its signals
> and booked trades. GPU batches (Kaggle T4) must match it. Exploratory only.

The core rules as short OHLC equations, read from the shared rule files that the engine, the resolver and the combined constructor all call. The walk order is **SP-010** (`STRUCTURAL_WALK__CRT_M15_EXECUTION`): sweep → displacement → expansion → retest. These cards describe **what the code does today**; they are not a recommendation.

- **Values:** resolved for XAUUSD on `v2_htfcrt_2026_08` via `load_prod_config_from_registry` (2026-10-29).
- **Reviewed:** Codex and Grok, one single-turn call each (2026-10-29). Every claim either bot made was re-checked against source before it went into a card.
- **Registry column:** an `SP-*` id means the equation is registered in `configs/formulas/market_ontology.yaml` and reused here. `UNREGISTERED` means the equation exists only in code (tracked in §12.1).
- **Order matters:** within a card, conditions are checked top to bottom and the first failure wins. `[skip …]` names the case where a condition is not evaluated at all.

**Notation.** `O H L C` = current bar. `h`, `l` = active HTF range high / low. `A` = `state.atr_abs` (ATR in price units, current bar). `d` = +1 LONG, −1 SHORT. `s` = swept price, `t_s` = sweep bar index. `D` = displacement bar (`D_O D_H D_L D_C`). Definitions: `|C−O|` = body (`candle_math.body_size`); `H−L` = range (FM-002; the engine's `Candle.wick_size` is the full range despite its name); `|C−O|/(H−L)` = body ratio (FM-010).

### 12.0 Equation inputs and outputs

The whole walk is one equation, applied once per bar; the current state `q` picks which card runs:

```
S_t , why_t = F( S_{t-1} , bar_t , ctx_t ; θ )
```

**Inputs**

| Group | Symbol | Meaning | Source |
|---|---|---|---|
| Bar | `O H L C`, `t`, `ts` | current M15 bar, its index, its timestamp | admitted corpus |
| Context (computed per bar, outside the cards) | `A` | ATR in price units: simple mean of the last 14 true ranges (FM-040) | `src/config_layer/crt_engine_v2.py:981` `compute_atr` |
| | `h`, `l` | active range high / low (max high / min low of the completed HTF child window) | `src/config_layer/crt_engine_v2.py:958` `detect_m15_structural_range` |
| | `k` | HTF clock id; changes every 16 M15 bars (`htf_candles_per_range`) | HTFBuilder |
| Config `θ` | — | thresholds on the cards, plus expansion TTL 495 bars / 124 h, shadow TTL 4, stop buffer 0.2 | `v2_htfcrt_2026_08` |
| Memory `S_{t-1}` | `q` | current state | EngineState |
| | `d`, `s`, `t_s`, `dbl` | direction, swept price, sweep bar index, double-sweep flag | `src/config_layer/crt_engine_v2.py:195` `SweepEvent` |
| | `D` = `D_O D_H D_L D_C` | displacement bar | `src/config_layer/crt_engine_v2.py:1564` |
| | `t_E`, `ts_E` | expansion start bar / time | `src/config_layer/crt_engine_v2.py:465` |
| | `R`, `t_R` | retest bar and index | `src/config_layer/crt_engine_v2.py:1990` |
| | `k_0` | clock id the range was founded on | active range |
| | `(d*, D*, ttl)` | shadow memory (pending displacement) | shadow memory |
| | `live` | a trade is OPEN or at TP1 | active trade |

`A`, `h`, `l`, `k` are inputs, not card content: each already has one builder in code, so the cards reuse them and stay pure OHLC equations.

**Outputs**

| Card | Pass: `q` becomes | Memory written | Fail |
|---|---|---|---|
| 1 SWEEP | SWEEP (SHADOW_PENDING if shadow memory matches) | `d, s, t_s, dbl` | stay RANGE |
| 2 DISPLACEMENT | DISPLACEMENT | `D` | stay SWEEP; sweep older than 20 bars expires |
| 3 EXPANSION | EXPANSION | `t_E, ts_E` | stay DISPLACEMENT |
| 4 RETEST | RETEST | `R, t_R` | stay EXPANSION |
| 5 RESET / TTL / stop | RANGE (EXPIRED → RANGE on TTL) | all memory above cleared | no change |

`why_t` = the first failing condition, written as `card.row` (e.g. `2.4`). The code already returns it for card 2 (`DisplacementCheck.failure_reason`, `src/config_layer/crt_transition_ops.py:40`); it becomes an output of every card so validation can report a value per equation term.

**UNVERIFIED:** which output wins when card 5 (reset / TTL / stop) and a forward card could both fire on the same bar. Tracked as EQC-07.

### Card 1 — SWEEP · RANGE → SWEEP

| Condition | Registry | Source |
|---|---|---|
| precondition: an active range exists | — | `src/config_layer/crt_engine_v2.py:1011` |
| `H > h ∧ C < h` ⇒ `d = −1`, `s = H` | SP-001 | `src/structure/predicates.py:71` |
| `L < l ∧ C > l` ⇒ `d = +1`, `s = L` | SP-001 | `src/structure/predicates.py:83` |
| both true on one bar ⇒ SHORT (the high is checked first) | UNREGISTERED | `src/config_layer/crt_engine_v2.py:1011` |

### Card 2 — DISPLACEMENT · SWEEP → DISPLACEMENT

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `d ≠ 0` | — | — | `src/config_layer/crt_transition_ops.py:55` |
| 2 | `d·(C − O) > 0` — bar moves away from the swept side | — | SP-002 | `src/structure/predicates.py:95` |
| 3 | `d·(C − s) > 0` — close clears the swept level `[skip if no sweep price]` | — | SP-002 (F-074) | `src/structure/predicates.py:95` |
| 4 | `|C − O| ≥ 1.2·A` | `atr_min_displacement` | UNREGISTERED | `src/config_layer/crt_transition_ops.py:55` |
| 5 | `t − t_s ≤ 20` `[skip if no sweep index]` | `max_sweep_age_candles` | UNREGISTERED | `src/config_layer/crt_transition_ops.py:50` |
| 6 | `|C − O| / (H − L) ≥ 0.65` | `body_ratio_min` | UNREGISTERED | `src/config_layer/crt_transition_ops.py:55` |
| 7 | `(H − L) ≥ 1.0·A` `[skip if A ≤ 0]` | `atr_multiplier_min` | UNREGISTERED | `src/config_layer/crt_transition_ops.py:55` |

Note: condition 7 can never fail when it is reached with `A > 0`, because `H − L ≥ |C − O| ≥ 1.2·A`. It is redundant at these values, not wrong.

### Card 3 — EXPANSION · DISPLACEMENT → EXPANSION

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 0 | precondition: a displacement bar `D` exists | — | — | `src/config_layer/expansion_geometry.py:43` |
| 1 | `d·(C − O) > 0` | — | UNREGISTERED | `src/config_layer/expansion_geometry.py:43` |
| 2 | `d·(C − D_C) > 0` — close beyond the displacement close | — | UNREGISTERED | `src/config_layer/expansion_geometry.py:43` |
| 3 | `|C − D_C| ≥ 0.3·A` `[skip if A ≤ 0]` | `expansion_atr_min_distance` | UNREGISTERED | `src/config_layer/expansion_geometry.py:43` |

Equivalent single form when `A > 0`: `d·(C − O) > 0 ∧ d·(C − D_C) ≥ 0.3·A`. Conditions 2 and 3 are both needed in the code, because condition 3 uses an absolute value. SP-010 names this step only as "(ATR extension)".

### Card 4 — RETEST · EXPANSION → RETEST (geometry part only)

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `depth = C − l` (LONG) · `depth = h − C` (SHORT) — signed, from the swept range edge, not from the expansion move | — | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 2 | `depth ≥ 0.1·A` `[A ≤ 0 ⇒ floor = 0]` | `retest_min_depth_atr_fraction` | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 3 | `depth ≤ max(0.15·(h − l), 0.3·A)` `[A ≤ 0 ⇒ 0.15·(h − l)]` | `retest_depth_max`, `retest_atr_depth_fraction` | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 4 | `(D_H − D_L) / A ≤ 2.0` — displacement not overextended; `A` is the **current** ATR, not the displacement bar's `[skip if no D range or A ≤ 0]` | `max_displacement_strength` | SP-003 | `src/config_layer/retest_geometry.py:49` |

Only the geometry is on this card. The rest of `try_expansion_to_retest` (and the soft confirmation that follows) is not extracted yet.

### Card 5 — RESET · setup → RANGE

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | no active range ⇒ no reset | — | UNREGISTERED | `src/config_layer/crt_transition_ops.py:110` |
| 2 | a trade is live (OPEN / TP1) ⇒ no reset | — | UNREGISTERED | `src/config_layer/crt_transition_ops.py:110` |
| 3 | HTF clock changed ⇒ state ∈ {EXPANSION, RETEST}: **no reset of any kind** (rows 4–5 are skipped too); state = SWEEP and `htf_reset_exempt_sweep`: no reset; otherwise RESET | `htf_reset_exempt_sweep = false` | UNREGISTERED | `src/config_layer/crt_transition_ops.py:110` |
| 4 | same clock: `retrace = d·(D_C − C) / |D_C − D_O| ≥ 0.5` ⇒ RESET (only counted when price is back past `D_C`) `[skip if no D, or D_C = D_O]` | `retrace_reset_pct` | UNREGISTERED | `src/config_layer/reset_geometry.py:25` |
| 5 | same clock: `d·(C − s) ≥ 1.618·|D_C − s|` ⇒ RESET `[skip if no D or no sweep price]` | `extension_reset_fib` | UNREGISTERED | `src/config_layer/reset_geometry.py:25` |

### Card 6 — APPROVAL · RETEST → approved candidate (soft confirmation)

Runs on each bar after the retest while `evaluating_soft_conf` is set (`src/config_layer/crt_engine_v2.py:4019`). First failure wins.

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | no news window active | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2337` |
| 2 | spread ≤ `max_spread_pct` | 0.05 | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2337` |
| 3 | BitNet score ≥ threshold `[skip: use_bitnet = false]` | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2337` |
| 4 | `G = (0.35·sweep + 0.25·breakout + 0.20·retest + 0.20·time) × decay` (component scores not extracted) | `risk_score_weights`, `score_decay_lambda` 0.05 | UNREGISTERED | `src/config_layer/crt_engine_v2.py:223` `RiskScore.final`, `:2246` |
| 5 | `C = max(0.2, 0.7·(0.35·f_body + 0.35·f_mom + 0.15·f_dist + 0.15·f_disp) + 0.3·min(f_body, f_mom))` with `f_body = min(1, BR/0.6)`, `f_mom = clip(d·(EMA_f − EMA_s)/A, 0, 1)`, `f_dist = exp(−(depth/ceiling)²)`, `f_disp = min(1, abs(D_C − D_O)/(1.5·A))` | `conf_weights`, `weak_link_weight`, `conf_floor`, `confirmation_body_min` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2282` `compute_soft_confirmation` |
| 6 | `S = G^0.7 · C^0.3 ≥ 0.3` (tier 2; tier 1 at 0.75) — shadow candidates use `S·exp(−λ·age)` | `conf_alpha`, `conf_beta`, `tier_2_threshold`, `tier_1_threshold` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2337` |
| 7 | entry in the right half of the range: LONG `E ≤ (h+l)/2`, SHORT `E ≥ (h+l)/2`, else RESET | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:4107` |
| 8 | parent-timeframe bias agrees (`parent_crt.enabled = true`; objective gate off) else RESET | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:4107` |
| 9 | bar's session ∈ {LONDON, NEWYORK, OVERLAP} else RESET | `allowed_sessions`, `session_windows` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:4185` |
| — | not approved within 3 bars ⇒ RESET (`CONFIRMATION_FAILED`) | `soft_conf_max_candles` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:4304` |

Output: approved candidate (→ Card 7) or `why_t` = `6.n`. Known defect on this card: the EMAs update twice per bar in this window (F-067).

### Card 7 — TRADE PLAN · approved candidate → Trade (`build_trade`)

| # | Equation | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `E` = close of the approval bar | `setup.entry_semantics = approval_bar_close` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2663` |
| 2 | `SL` = LONG `D_L − 0.2·A`, SHORT `D_H + 0.2·A` | `sl_atr_buffer`, `backtest.sl_anchor = displacement` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2575` `stop_price` |
| 3 | reject if `d·(E − SL) ≤ 0` (stop on the wrong side) | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2663` |
| 4 | `r = abs(E − SL)` | — | — | `src/config_layer/crt_engine_v2.py:2663` |
| 5 | intent (first match): `liq_sweep` if a sweep is on the retest bar or double sweep; `pullback` if retrace ∈ [0.3, 0.7] ∧ bars since sweep ≤ 5 ∧ momentum points with `d`; `breakout` if `BR > 0.6` ∧ displacement/ATR > 1.5; else `reversal` | `breakout_disp_threshold` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2630` `_derive_trade_intent` |
| 6 | `TP1 = E + d·m1·r`, m1 = pullback 0.8 · reversal 1.0 · liq_sweep 1.2 · breakout 1.5 | `tp1_atr_multiplier_<intent>` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2663` |
| 7 | `TP2 = E + d·2·r` | `tp2_atr_multiplier`, `setup.target_policy = fixed_r` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2663` |

Output: `Trade(E, SL, TP1, TP2, intent)` or `why_t` = `7.3`. The `risk_pct` it also writes (0.005 / 0.015 literals) sizes nothing; sizing is Card 8 (EQC-09).

### Card 8 — ACCOUNT + POSITION LIFE · Trade → booked money (backtest rail)

**8a — admission** (`TradeJournal.on_trade_opened`, `src/runtime/backtest_v2.py:1270`):

| # | Equation | Value | Source |
|---|---|---|---|
| 1 | fill `E_f = E + slip + d·half_spread` | slippage model | `src/runtime/backtest_v2.py:1270` |
| 2 | if `abs(E_f − SL) < 0.2·A` the stop is pushed out to `E_f − d·0.2·A` | `sl_atr_buffer` | `src/runtime/backtest_v2.py:1298` |
| 3 | `K` = selected account capital; `SL_max = 0.3 × 0.1 × K` (B: ₹3,000; A: ₹30,000) | `capital_management` | `src/core/position_sizing.py:252` `AccountRules` |
| 4 | `lots = floor((SL_max / 84) / abs(E_f − SL) / 100, 0.01)`; `lots < 0.01` ⇒ reject `size_below_min_lot` | `usd_to_inr_rate`, `instrument_specs.XAUUSD` | `src/core/position_sizing.py:101` `size_trade_lots` |
| 5 | **Completed-trade target:** `P_c = f·TP1 + (1 − f)·TP2` with `f = 0.5`; `(abs(P_c − E) − 0.26) × 100·lots × 84 × (1 − 0.312) ≥ 0.3 × 0.1 × K`, else reject `net_target_below_min` | `partial_tp_fraction`, `min_net_target_fraction_of_trade`, `tax_rate_on_profit`, `round_trip_cost` | `src/runtime/backtest_v2.py:1347`, `src/core/position_sizing.py:455` |

Row 5 by user decision 2026-10-29: the completed trade, runner included, must make ₹3,000 net (account B). With the partial OFF (active), `f = 0` and `P_c = TP2`: the whole trade at 2R must clear ~1.46R after tax, i.e. lot rounding may lose up to about 27% of the stop budget; the trade type (m1) no longer matters. With the partial ON: History: TP2 on the full lots (2026-10-17) → TP1 on the full lots (2026-10-29, same day replaced). Live twin: `src/core/ultron_risk_gate.py:534` (Check 8). In R the completed trade is `0.5·m1 + 1.0` against ~1.46R needed: pullback (1.40R) can never pass; reversal (1.50R), liq_sweep (1.60R) and breakout (1.75R) pass only when lot rounding loses less than about 3%, 9% and 17% of the stop budget.

**8b — position life**, per bar after entry (`update_trade`, `src/config_layer/crt_engine_v2.py:2821`; trigger price `src/config_layer/crt_engine_v2.py:3328`).

**Active since 2026-10-29 (user): TP1 partial OFF** (`execution_planner.partial_tp_breakeven_enabled = false` → `ExecutionEngine.tp1_partial = False`). TP1 is not an event; the original stop stays; outcomes are stop `−r` or TP2 `+2r` on the whole position, plus the bar-close exits of row 4. Hard rule in every config (`require_tp2_final` refuses `true`); Ultron's RR floor (`min_rr_ratio` 1.5) is judged on reward to TP2. The table below is the partial-ON (`true`) object, kept for reference:

| # | Event (checked in this order on a bar) | Booked |
|---|---|---|
| 1 | stop touched (SL first on a bar that spans SL and a target) | OPEN: `−r` per unit · after TP1: runner at the trail |
| 2 | TP2 touched (after TP1) | runner `+2r` |
| 3 | TP1 touched (OPEN) | `0.5` of lots at `+m1·r`; stop moves to `E + 0.5·(TP1 − E)` |
| 4 | displacement negated (SEM-021) / timeout / unconfirmed | close at the bar close; a banked TP1 half is kept |

Ledger price of a closed trade (`src/runtime/backtest_v2.py:1719` `_resolve_exit`): `P_x = 0.5·TP1 + 0.5·exit` once TP1 was hit, else `exit`. Money: `(P_x − E_f)·d × 100·lots × 84`, minus costs.

**Two separate outputs (do not merge):**

| Output | Equation | Meaning |
|---|---|---|
| `completed_eligible` | row 8a.5 | the trade clears the account target if it runs TP1 then TP2 |
| `tp1_booked_inr` | `0.5·lots × 100 × (TP1 − E_f)·d × 84` | what is actually banked when TP1 fills — always below the target |

Best outcome in R, partial OFF (active): `+2` (TP2) or `−1` (stop). Partial ON: `0.5·m1 + 1.0` (TP1 then TP2); TP1 then trail: `0.75·m1`; stop: `−1`.

Booked money vs this admission estimate: §13 (cost-to-account reconciliation; on `backtest.cost_basis = measured_component` a same-session TP2 trade books exactly its estimate).

The engine's own `trade.pnl` books a trailed runner as 0, the ledger books it at the trail; the ledger is the basis (`multi_tp_walk` default `ledger_blend`). On the backtest rail an actual EngineRunner fusion veto at `TRADE_OPENED` now cancels the unbooked intent immediately through the engine-owned refusal/reset handover (EQV-01, user decision 2026-10-31).

### 12.1 Registration gaps (design completion)

Per the reuse rule: reuse a registered equation where one exists; otherwise register the code's own equation. Fitting the thresholds to data is a separate decision, because it changes trading behaviour. None of these rows is a defect: the code works, it just has no registered identity.

| ID | Card | What is missing | Mandatory | Status |
|---|---|---|---|---|
| EQC-01 | 1 | Tie rule: a bar sweeping both sides becomes SHORT only because of check order. Nothing records this as a decision. | YES (decision) | OPEN |
| EQC-02 | 2 | Displacement size gates (rows 4–7). SP-002 notes them only as "separate parameters applied by the caller". | YES | OPEN |
| EQC-03 | 3 | Expansion step has no SP id (SP-010 names it only as "(ATR extension)"). | YES | OPEN |
| EQC-04 | 5 | Reset rules, including the all-or-nothing HTF protection of EXPANSION/RETEST. | YES | OPEN |
| EQC-05 | all | Hard constraint: one test per card that feeds edge-case bars to the real function and checks the card's equation. | YES | OPEN |
| EQC-06 | 4 | Not extracted yet: rest of `try_expansion_to_retest`. (Soft confirmation, trade plan and position life are now Cards 6–8, 2026-10-29.) | YES | OPEN |
| EQC-08 | 6 | Approval score components (`score_sweep`/`breakout`/`retest`/`time`, decay) not extracted; whole card unregistered. | YES | OPEN |
| EQC-09 | 7 | `build_trade` writes `risk_pct` from 0.005/0.015 literals that size nothing — the name `risk_pct` has two meanings. | YES | OPEN |
| EQC-10 | 8 | Net-target basis. RESOLVED 2026-10-29 (user): judged on the completed trade (half at TP1 + runner at TP2). Booked-at-TP1 money stays a separate output. Pullback can never pass. | YES (decision) | CLOSED |
| EQC-07 | 12.0 | Same-bar precedence: when reset / TTL / stop and a forward card could both fire, which output wins is not traced from code. | YES | OPEN |

## 13. Cost-to-account reconciliation (design + defect ledger, 2026-10-29)

**Question.** Card 8a admits a trade on an *estimated* net (min-net-target). Does the money the ledger books for that trade use the same costs, so that "passed admission" means "books at least the target if it reaches TP2"?

**Answer before this section:** no. Admission and bookkeeping priced costs differently (defects CR-01…CR-03). **After:** on the measured basis they are one calculation, pinned by `tests/test_cost_reconciliation.py`.

### 13.1 The one equation (admission = booking)

For a same-session trade closed at its target (TP2 is the only target, §Card 8):

```
net_INR = (|TP2 − entry| − C_rt) × lots × contract_size × USD/INR × (1 − tax)   if positive
C_rt    = entry_leg + exit_leg(order)
entry_leg        = half_spread + commission + entry_slippage          (market order)
exit_leg(limit)  = half_spread + commission                            (TP2 target)
exit_leg(stop)   = half_spread + commission + stop_slippage            (stop-loss)
exit_leg(market) = half_spread + commission + entry_slippage           (close-priced exits)
```

XAUUSD (active, `instrument_specs.XAUUSD.round_trip_cost`, F-082 measured): half spread 0.045, commission 0.04, entry slippage 0.09 (proxy from stop), stop slippage 0.09 USD/oz/leg → target round trip **0.26**, stop round trip **0.35**, market round trip **0.35**. Tax 31.2% on a positive result only. Worked example ($10 stop, 0.03 lot = 3 oz, 84 INR/USD): TP2 = (20 − 0.26) × 3 × 84 × 0.688 = **₹3,422** ≥ ₹3,000. The TP1 rows are no longer reachable (TP2 is final in every config).

### 13.2 Design

| Piece | Where | Rule |
|---|---|---|
| One cost authority | `research.costs.ComponentCostModel` | New per-leg surface `entry_leg_price()` / `exit_leg_price(limit\|stop\|market)`; `cost_price` unchanged (legs sum to it for target/stop — tested). |
| Cost basis switch | `backtest.cost_basis` (strict, every config with a `backtest` section) | `measured_component` = the ledger uses the same `round_trip_cost` block as admission. `simulated` = legacy percentage spread + random ATR slippage, no commission/tax — kept byte-identical for configs without a measured block. Active + e01lifecycle (the two with the net target on) = `measured_component`; the other 15 = `simulated`. On the measured basis an instrument with no `round_trip_cost` block fails closed when the ledger is built (`BacktestRunner.run`), not at config resolution. |
| Exit order type | `backtest_v2._EXIT_ORDER_BY_REASON` | Every ledger exit reason maps to limit / stop / market; an unmapped reason raises (no free exits). |
| Tax on booked results | `CapitalCurve.apply_trade(..., tax_rate)` | Same convention as admission: tax on each winning trade, losses untaxed (conservative — real tax is yearly on net profit). Needs the INR basis. |
| Reconciliation fields | `TradeRecord` / `trades.csv` | `cost_basis`, `exit_order`, `commission_pips`, `pnl_inr_pre_tax`, `tax_inr`, `pnl_inr_net`, `admission_net_inr`, `nights_held`, `carry_status`. For a same-session TP2 exit `pnl_inr_net == admission_net_inr`. |
| Carry | journal close + admission detail | Admission states `carry_assumed_nights: 0`. The ledger counts rollovers (market-calendar dates) and sets `carry_status` = NONE / CHARGED (swap measured, debit only) / UNMEASURED (held overnight, swap unknown — flagged, never invented as 0). |
| Identity | `cost_model_id` / `cost_model_params_hash` | Measured basis stamps `backtest_component_v1` and a hash over the cost block + tax rate. |

Not changed: entry/stop/target geometry, sizing (the [FIX-SL] floor and lots now see the measured entry fill), the engine's trigger prices, the live rail. Hash-neutral (`params` untouched, active hash match YES).

### 13.3 Defect ledger

| ID | Defect | Evidence (before) | Fix | Status |
|---|---|---|---|---|
| CR-01 | Two cost bases: admission priced the measured component block, the ledger booked `simulated_spread_pct` (0.0002 × price per round trip ≈ $0.40/oz half spread on gold) + `uniform(0, 0.1·ATR)` slippage per leg. Estimate and booked result could not match. | `TradeJournal.on_trade_opened` / `on_trade_closed` used `SlippageModel` + `spread_half`; admission used `target_exit_round_trip_cost_per_unit`. | `backtest.cost_basis = measured_component`: ledger fills from the same model, no RNG draw. | FIXED |
| CR-02 | Commission and tax never reached the capital curve; the ledger's "net" was not the admission's after-tax net. | `CapitalCurve.apply_trade` added fill-to-fill P&L only. | Commission is in the fills; `apply_trade` deducts tax on wins; INR split recorded per trade. | FIXED |
| CR-03 | Exit slippage drawn on every exit, including limit-order targets; admission charges none on a target. | `on_trade_closed` always called `exit_slip`. | Exit cost by order type (limit / stop / market), unknown reason fails closed. | FIXED (measured basis) |
| CR-04 | Overnight carry: admission assumes zero nights; the configured block has no swap. | `cost_price(nights_held=0)` default; `from_spec_block` sets swap None; first fix counted calendar-date differences (CORRECTED 2026-10-29: a Fri→Mon hold counted 3). | Assumption declared (`carry_assumed_nights`). `TradeJournal._rollovers_crossed` counts broker rollovers = closes of OPEN market days (fx_metals 17:00 New York), so Fri→Mon = 1. Overnight trades are flagged `UNMEASURED` and counted in `cost_analysis.carry_unpriced_trades`; **their INR result and the capital curve still EXCLUDE the unknown carry** (true only for a cost block that declares no swap). **UPDATE 2026-11-06 (EPIC-87, user order "measure as per FundedNext"):** the XAUUSD block now declares `swap_long_per_night` -1.07151 and `swap_short_per_night` -0.46917 USD/oz/night and a triple-swap rule (`swap_triple_weekday` 2, `swap_triple_multiplier` 3.0), read from FundedNext (`get_swap_points` buy -107.151 / sell -46.917 per lot; `swap_calculator`: Mon->Tue 1x, Wed->Thu 3x, Fri->Mon 1x; help article: triple swap on Wednesday for forex and metals; 1 lot = 100 oz). `ComponentCostModel.from_spec_block` reads the keys all-or-nothing; `TradeJournal._swap_nights` weights each rollover by `swap_night_weight` while `nights_held` stays the honest count; a swap credit is still not netted off. LIMITS: the rate is the one read on 2026-11-06 applied to all history (the broker's swap changes over time and was not read historically); the TP1-partial leg weighting is covered by code but not by a test; the rollover TIME (17:00 New York) is the calendar's, not read from FundedNext. | PARTLY CLOSED 2026-11-06 (XAUUSD swap + Wednesday triple measured from FundedNext; historical swap rates and broker rollover time still unverified; other instruments declare no swap) |
| CR-05 | Booked results never compared to the admission estimate. | No field held the estimate. | `admission_net_inr` on every admitted trade; the close path computes `reconciliation_diff_inr` and sets `reconciliation_status` MATCH / MISMATCH (tolerance ₹0.01, WARNING log on MISMATCH) where the estimate's assumptions hold (measured basis, TP2 exit, 0 rollovers), else NOT_APPLICABLE; run summary counts them. CORRECTED 2026-10-29: the first version only stored both numbers (comparison fields, not reconciliation). Tested on synthetic trades only — **no real trade has been booked on the measured basis yet** (the 2-month slice had 0 trades). | FIXED in code; real-data validation OPEN |
| CR-06 | Real account proceeds (broker deals) reconciled to the estimate. | No production live rail (F-073); paper `OrderManager` has no broker fills. | Route when a rail exists: MT5 deals → `PositionEpisode` (mt5_analytics) vs `admission_net_inr`. | OPEN (blocked by F-073) |
| CR-07 | Ultron RR floor measured reward to TP1 although TP2 is the only target. | `live_engine_hook` set `rr_ratio` from TP1. | `rr_ratio` = reward to TP2 (TP1 kept as `rr_ratio_tp1`). | FIXED (2026-10-29) |
| CR-08 | "Net" meant two things: `pnl_rr_net` is after costs but BEFORE tax, while `pnl_inr_net` and capital are AFTER tax. | Same word, two bases. | `cost_analysis.rr_net_basis = after_costs_pre_tax`, `capital_basis = after_costs_after_tax` (measured) / `after_simulated_costs_no_tax`; new `pnl_rr_after_tax` per trade; log label "PnL(net of costs, pre-tax)". | FIXED |

**Real trade (2026-10-29):** window `data/mt5/W2024-11-22_to_2025-01-24/XAUUSD_M15.csv` (byte-verbatim rows 12192..16109 of the main corpus, clock `mt5_icmarkets_xau`), active config. CRT-0001 SHORT 2024-12-31 16:00 UTC: admission estimate ₹3,278.89 → admitted; 0.14 lot from the ₹3,000 budget with the stop exit cost (cost-blind sizing: 0.15 lot, −₹3,157.60); TP1 touched at 16:15 and ignored (TP2-only); TP2 never reached; stop at 17:15, exit fill +0.175; booked −₹2,947.39, no tax, capital ₹97,052.61; reconciliation NOT_APPLICABLE (stop exit). Every figure re-derived by hand. The TP2 MATCH path is still unexercised on real data.

**Validation status (2026-10-29 review):** same-session TP2 accounting is connected and tested on synthetic trades. Not yet validated: any real recorded trade through admission → exit → capital on the measured basis (a zero-trade run does not exercise the booking path); overnight carry. The missing-cost-block check fires when `BacktestRunner.run` builds the ledger, before any bar — even a run that ends with zero trades.

**Declared assumptions (not defects):** tax per winning trade (conservative); market-exit slippage = the entry-slippage proxy (itself proxied from stop slippage, F-082); the 15 `simulated` configs keep legacy costs because they declare no measured block / have the net target off.

### 13.4 Batch exits on GPU — parity status (2026-10-29)

**Split (per review):** the array kernel `research.gpu.exit_parity.walk_cases` decides exits for many independent trades at once (NumPy / Torch / CuPy, float64 only); money is booked on CPU by `research.gpu.cpu_reference.book_rows` through the canonical `TradeJournal` (measured costs, tax, sizing, capital). Each case is an independent account; bars stay in order inside a case.

**Reference:** `cpu_reference.reference_rows` walks the same cases through TODAY's engine (`crt_exit_walk.walk_crt` → `CRTEngine.advance_position` → `ExecutionEngine.update_trade` → `TradeJournal`), recomputed on every test run. Current-policy validation has no frozen-fixture dependency and rejects partial-enabled cases. `book_rows` requires an explicit non-null admission policy, uses zero TP1 fraction, and refuses unequal case/outcome counts. `book_rows` keeps each case an independent account; `book_sequence` (2026-10-29) books cases in order through ONE account (chronological, non-overlapping, only the last may stay open), so wins, losses and rejected candidates share a balance and, with compounding, sizing and the admission target follow it.

**Same-bar order for an open position (from code, tested):**
1. Intrabar trigger: stop first if the bar touches it; else TP2 (partial off) or TP1 (partial on, OPEN) / TP2 (runner); else the close. Close-only mode uses the close.
2. `update_trade`: TP2 > STOP > TP1 on that trigger; a trigger through TP2 books TP2 from either status (FR-016).
3. Structural kill: `absolute` replaces the fill; `after_resting_fills` fires only when nothing filled (or TP1 filled — then it pre-empts the trail).
4. TTL last, only when nothing else fired.
Fusion-veto cancellation of newborn unbooked intents is covered separately by EQV-01 and `tests/test_fusion_veto_lifecycle.py`. Reset / TTL / gap-reset interplay with an already-admitted open position remains outside this exit-parity check (EQC-07).

**Fixed in the kernel:** with the partial off it still closed the whole trade at TP1 (pre-TP2-final rule) and only allowed TP2 from the TP1 phase. Now TP1 is not an event with the partial off, and TP2 fires from either status. The walker now refuses a ledger partial setting that differs from the engine's (`CRTExitPolicy`).

| Check | Result |
|---|---|
| Current kernel vs live engine, 38 cases (14 boundary cases × long/short, plus 10 account cases incl. just above / just below ₹3,000), NumPy and Torch | 0 mismatches; declared exit tolerance 1e-9 |
| Old kernel vs the same reference (mutation check) | 144 mismatches — the test can fail |
| Booked INR from kernel exits vs reference exits (measured cost + tax, admission enabled) | Passing TP2, rejected target and losing stop cases on both sides; equality tolerance 1e-6 INR; rejection reasons, estimates and capital checked |
| Near the ₹3,000 line (0.06 lot) | TP2 distance 8.92 → admission ₹3,002.87, booked = estimate (MATCH); 8.90 → rejected `net_target_below_min`; identical for kernel and reference, long and short |
| One account across 8 trades (win, reject, loss, near-line win, near-line reject, timeout, win, open), compounding on and off | CPU and kernel-driven balances equal after every trade (≤ ₹1e-6); rejections leave the balance unchanged |
| Historical partial cases | Excluded from the current-policy suite at user request; historical fixtures and their separate suite unchanged |
| CUDA | **NOT RUN** — this machine has torch 2.14.0+cpu, no CUDA, no CuPy. Correctness and speed on a GPU are unverified. |
| Full CRT walk (sweep → approval → trade) on GPU | not attempted — carries state bar to bar; parallelise across independent cases/parameter sets instead |

**Findings from the sequential account — RESOLVED 2026-10-29 (user: "Fixed ₹3,000"):**
- **Compounding moved the ₹3,000 rule.** With `backtest.use_compounding: true`, one win (balance ₹1,03,377) raised the minimum target and stop budget to ~₹3,101, and the near-line TP2 (₹3,002.87) was rejected. Fix: the stop budget and minimum target are fixed rupees of the selected account. `use_compounding` is `false` in all 17 production configs with a backtest section; `core.position_sizing.require_fixed_account_budget` refuses `true` in `BacktestConfig`. Live already used fixed account rupees (UltronRiskGate / live hook size from `AccountRules.max_sl_inr`).
- **A full stop lost more than the budget.** Sizing covered entry costs but not the stop exit (0.175 USD/oz): 0.07 lot against ~₹3,101 lost ₹3,145.80. Fix: every sizing site adds a full stop's measured cost — backtest journal `stop_exit_cost` = `exit_leg_price("stop")` (the fill already carries the entry leg); UltronRiskGate and the live hook add `stop_round_trip_cost_per_unit` (entry + stop exit = 0.35 USD/oz). Example: stop 4.85 below entry → 0.06 lot, full stop −₹2,620.80 (cost-blind sizing would have bought 0.07 and lost ₹3,057.60).
- Sequence result now: the near-line TP2 books after a win and a loss, every booked trade sizes 0.06 lot, and no stop loses more than ₹3,000. An instrument with no declared cost block still sizes on price distance alone.
