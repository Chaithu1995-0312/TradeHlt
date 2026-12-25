# Execution State Equation from Strategies

**Status:** Specification; the reference implementation was retired to `archive/retired_execution_state_equation_2026-11-11/` on 2026-11-11 (W.2 of `target_state_equation.md`). Sections 1–9 describe that retired module; section 12 (Equation Cards) describes the running code.  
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
| EQV-01 | EQ-T09 | Historical issue: fusion-vetoed CRT-0001 remained in EXECUTION for 26 bars and later produced a virtual stop, blocking new setups. User decision 2026-10-31: cancel immediately. Actual EngineRunner REJECT/REJECTED/HOLD or fail-closed exception now hands the fresh refusal to `reject_unbooked_trade`, releasing the newborn intent and resetting RANGE without an exit/PnL. Actual admitted positions and the explicit configured bypass are preserved. Later setup sequences may intentionally differ from historical gate-on/off parity. | `tests/core/test_fusion_veto_lifecycle.py`; `TRADE_ADMISSION_REJECTED`; `veto_mode=cancel_unbooked` | USER AUTHORIZED 2026-10-31 | YES (decision implemented) | FIXED |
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

- **Values:** the active version is `v2_htfcrt_throughput_tau60_sess59_wick_firm_balance_zonecheck_2026_12` since 2026-12-25 (CH-zone-check-and-score-bar-20261225: the 0.60 score bar and the zone check of rows 10 and 11; every other value is inherited). The rows were read from `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11` (active 2026-11-12 to 2026-12-25; rows re-pointed to it 2026-11-14, each value read from that config). The cards were first resolved on `v2_htfcrt_2026_08` (2026-10-29); a row whose value differs between the two says so.
- **Reviewed:** Codex and Grok, one single-turn call each (2026-10-29). Every claim either bot made was re-checked against source before it went into a card.
- **Registry column:** an `SP-*` or `FM-*` id means the equation is registered in `configs/formulas/market_ontology.yaml` and reused here. `UNREGISTERED` means the equation exists only in code (tracked in §12.1).
- **Order matters:** within a card, conditions are checked top to bottom and the first failure wins. `[skip …]` names the case where a condition is not evaluated at all.

**Notation — one meaning per symbol (2026-11-14).** The cards, `target_state_equation.md` and `crt_parent_to_trade_equation.md` share this table. Sections 1–9 describe the retired module and keep their own symbols (`E_t`, `T`, `W`, `ρ` there are not the ones below).

| Symbol | Meaning |
|---|---|
| `O H L C` | open, high, low, close of the current M15 bar |
| `t`, `ts` | bar index, bar timestamp |
| `h`, `l` | high and low of the active range (the completed HTF child window) |
| `A` | ATR in price units on the current bar (`state.atr_abs`, FM-040) |
| `d` | direction: +1 LONG, −1 SHORT |
| `s`, `t_s` | the sweep bar's extreme (the swept price) and the sweep bar's index |
| `D`; `D_O D_H D_L D_C` | the displacement bar; its open, high, low, close |
| `M` | impulse size, `abs(D_C − s)` |
| `Rb`, `t_Rb` | the retest bar and its index |
| `pb` | pullback ratio FM-096 (Card 4 row 5) |
| `bP` | parent-timeframe (H4) bias: +1, −1 or 0 (Card 11) |
| `G`, `Cf`, `S` | approval scores: setup score, confirmation score, combined score (Card 6) |
| `E`, `SL`, `TP1`, `TP2` | entry, stop and target prices |
| `r` | stop distance in price, `abs(E − SL)`; a result written in R is a price move divided by `r` |
| `m1` | TP1 multiple of `r` |
| `E_f`, `c_entry`, `c_stop` | fill price; entry cost leg; stop-exit cost leg (Card 8) |
| `K`, `SL_max` | account capital; the account's stop budget (Card 8) |
| `k`, `k_0` | HTF clock id; the clock id the range was founded on |
| `q`, `Z_t` | current CRT state; the engine's memory after bar `t` |
| `F`, `τ` | fused engine-gate score and its threshold (Card 9) |

Definitions: `|C−O|` = body (`candle_math.body_size`); `H−L` = range (FM-002; the engine's `Candle.wick_size` is the full range despite its name); `|C−O|/(H−L)` = body ratio (FM-010). Changed 2026-11-14 so no letter carries two meanings: the retest bar was `R` (now `Rb`), the confirmation score was `C` (now `Cf`), the pullback ratio was `r` (now `pb`), the engine memory was `S_t` (now `Z_t`), and the walk function was `F` (now `Walk`).

### 12.0 Equation inputs and outputs

The whole walk is one equation, applied once per bar; the current state `q` picks which card runs:

```
Z_t , why_t = Walk( Z_{t-1} , bar_t , ctx_t ; θ )
```

**Inputs**

| Group | Symbol | Meaning | Source |
|---|---|---|---|
| Bar | `O H L C`, `t`, `ts` | current M15 bar, its index, its timestamp | admitted corpus |
| Context (computed per bar, outside the cards) | `A` | ATR in price units: simple mean of the last 14 true ranges (FM-040) | `src/config_layer/crt_engine_v2.py:1057` `compute_atr` |
| | `h`, `l` | active range high / low (max high / min low of the completed HTF child window) | `src/config_layer/crt_engine_v2.py:1035` `detect_m15_structural_range` |
| | `k` | HTF clock id; changes every 16 M15 bars (`htf_candles_per_range`) | HTFBuilder |
| Config `θ` | — | thresholds on the cards, plus expansion TTL 495 bars / 124 h, shadow TTL 4, stop buffer 0.2 | the active version (see **Values** above) |
| Memory `Z_{t-1}` | `q` | current state | EngineState |
| | `d`, `s`, `t_s`, `dbl` | direction, swept price, sweep bar index, double-sweep flag | `src/config_layer/crt_engine_v2.py:200` `SweepEvent` |
| | `D` = `D_O D_H D_L D_C` | displacement bar | `src/config_layer/crt_engine_v2.py:1670` |
| | `t_E`, `ts_E` | expansion start bar / time | `src/config_layer/crt_engine_v2.py:515` |
| | `Rb`, `t_Rb` | retest bar and index | `src/config_layer/crt_engine_v2.py:2165` |
| | `k_0` | clock id the range was founded on | active range |
| | `(d*, D*, ttl)` | shadow memory (pending displacement) | shadow memory |
| | `live` | a trade is OPEN or at TP1 | active trade |

`A`, `h`, `l`, `k` are inputs, not card content: each already has one builder in code, so the cards reuse them and stay pure OHLC equations.

**Outputs**

| Card | Pass: `q` becomes | Memory written | Fail |
|---|---|---|---|
| 1 SWEEP | SWEEP (SHADOW_PENDING if shadow memory matches) | `d, s, t_s, dbl` | stay RANGE |
| 2 DISPLACEMENT | DISPLACEMENT | `D` | stay SWEEP; sweep older than 40 bars expires |
| 3 EXPANSION | EXPANSION | `t_E, ts_E` | stay DISPLACEMENT |
| 4 RETEST | RETEST | `Rb, t_Rb` | stay EXPANSION |
| 5 RESET / TTL / stop | RANGE (EXPIRED → RANGE on TTL) | all memory above cleared | no change |

`why_t` = the first failing condition, written as `card.row` (e.g. `2.4`). The code already returns it for card 2 (`DisplacementCheck.failure_reason`, `src/config_layer/crt_transition_ops.py:40`); it becomes an output of every card so validation can report a value per equation term.

**Same-bar precedence (traced 2026-11-11, EQC-07):** the reset check (HTF flip, retrace, extension, stop breach) runs first on every bar (`process_candle`, before active-trade management and the constructor step); after a reset the bar still runs the RANGE card, so a new sweep can start on it. Inside the constructor a qualifying RETEST is tried before the expansion TTL expiry (RC-Closure: a retest on the last allowed bar counts), and a SWEEP's displacement is tried before its age expiry (Card 2 row 5 already refuses an over-age displacement).

### Card 1 — SWEEP · RANGE → SWEEP

| Condition | Registry | Source |
|---|---|---|
| precondition: an active range exists. `h` = max high, `l` = min low of its bars: the first closed HTF window at start; after a reset, the last 14 M15 bars including the current one (so this bar cannot sweep it), or, with the optional `backtest.reset_range_from_closed_parent` (2026-12-25, absent = false), the last closed calendar HTF candle, as on the chart | — | `src/config_layer/crt_engine_v2.py:1029`, reset `src/config_layer/crt_engine_v2.py:4321` |
| `H > h ∧ C < h` ⇒ `d = −1`, `s = H` | SP-001 | `src/structure/predicates.py:71` |
| `L < l ∧ C > l` ⇒ `d = +1`, `s = L` | SP-001 | `src/structure/predicates.py:83` |
| both true on one bar ⇒ **no sweep**, the bar stays RANGE (changed 2026-11-11, C1.4; before: SHORT because the high was checked first) | UNREGISTERED | `src/config_layer/crt_engine_v2.py:1088` `detect_sweep` |

### Card 2 — DISPLACEMENT · SWEEP → DISPLACEMENT

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `d ≠ 0` | — | — | `src/config_layer/crt_transition_ops.py:69` |
| 2 | `d·(C − O) > 0` — bar moves away from the swept side | — | SP-002 | `src/structure/predicates.py:95` |
| 3 | `d·(C − s) > 0` — close clears the swept level `[skip if no sweep price]` | — | SP-002 (F-074) | `src/structure/predicates.py:95` |
| 4 | `|C − O| ≥ 1.2·A` | `atr_min_displacement` | SP-015 | `src/config_layer/crt_transition_ops.py:69` |
| 5 | `t − t_s ≤ 40` `[skip if no sweep index]` (20 on `v2_htfcrt_2026_08`) | `max_sweep_age_candles` | SP-015 | `src/config_layer/crt_transition_ops.py:50` |
| 6 | `|C − O| / (H − L) ≥ 0.65` | `body_ratio_min` | SP-015 | `src/config_layer/crt_transition_ops.py:69` |
| 7 | `(H − L) ≥ 1.0·A` `[skip if A ≤ 0]` | `atr_multiplier_min` | SP-015 | `src/config_layer/crt_transition_ops.py:69` |

Note: condition 7 can never fail when it is reached with `A > 0`, because `H − L ≥ |C − O| ≥ 1.2·A`. It is redundant at these values, not wrong.

### Card 3 — EXPANSION · DISPLACEMENT → EXPANSION

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 0 | precondition: a displacement bar `D` exists | — | — | `src/config_layer/expansion_geometry.py:43` |
| 1 | `d·(C − O) > 0` | — | SP-013 | `src/config_layer/expansion_geometry.py:43` |
| 2 | `d·(C − D_C) > 0` — close beyond the displacement close | — | SP-013 | `src/config_layer/expansion_geometry.py:43` |
| 3 | `|C − D_C| ≥ 0.3·A` `[skip if A ≤ 0]` | `expansion_atr_min_distance` | SP-013 (distance FM-240) | `src/config_layer/expansion_geometry.py:43` |

Equivalent single form when `A > 0`: `d·(C − O) > 0 ∧ d·(C − D_C) ≥ 0.3·A`. Conditions 2 and 3 are both needed in the code, because condition 3 uses an absolute value. SP-010 names this step only as "(ATR extension)"; the step itself is SP-013, registered with the EPIC-85 decision-chain registry (2026-10-18).

### Card 4 — RETEST · EXPANSION → RETEST (geometry part only)

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `depth = C − l` (LONG) · `depth = h − C` (SHORT) — signed, from the swept range edge, not from the expansion move | — | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 2 | `depth ≥ 0.1·A` `[A ≤ 0 ⇒ floor = 0]` | `retest_min_depth_atr_fraction` | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 3 | `depth ≤ max(0.15·(h − l), 0.3·A)` `[A ≤ 0 ⇒ 0.15·(h − l)]` | `retest_depth_max`, `retest_atr_depth_fraction` | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 4 | `(D_H − D_L) / A ≤ 2.0` — displacement not overextended; `A` is the **current** ATR, not the displacement bar's `[skip if no D range or A ≤ 0]` | `max_displacement_strength` | SP-003 | `src/config_layer/retest_geometry.py:49` |
| 5 | precondition: an active range exists; `retest_reference = swept_edge` ⇒ rows 1–4 decide; `= displacement_pullback` ⇒ `pb = FM-096(C, D_O, D_C)` finite, `pullback_min ≤ pb ≤ pullback_max` (inclusive), then row 4; a pass commits the RETEST | `setup.retest_reference` (`swept_edge` on active and the target line), `pullback_retest_depth_min/max` | SP-017 | `src/config_layer/crt_engine_v2.py:1860` `try_expansion_to_retest`, `src/config_layer/retest_geometry.py:55` |

Rows 1–4 are the geometry; row 5 is the rest of `try_expansion_to_retest` (extracted 2026-11-11, EQC-06). The commit itself (`_commit_retest`, cache and transition) is state handling, not an equation. The soft confirmation that follows is Card 6.

### Card 5 — RESET · setup → RANGE

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | no active range ⇒ no reset | — | SP-016 | `src/config_layer/crt_transition_ops.py:124` |
| 2 | a trade is live (OPEN / TP1) ⇒ no reset | — | SP-016 | `src/config_layer/crt_transition_ops.py:124` |
| 3 | HTF clock changed ⇒ state ∈ {EXPANSION, RETEST}: **no reset of any kind** (rows 4–5 are skipped too); state = SWEEP and `htf_reset_exempt_sweep`: no reset; state = DISPLACEMENT and `htf_reset_exempt_displacement`: this row does not reset, rows 4–5 still apply; otherwise RESET | `htf_reset_exempt_sweep = true`, `htf_reset_exempt_displacement = true` (active: the HTF flip spares SWEEP, and DISPLACEMENT keeps rows 4–5; both false on `v2_htfcrt_2026_08`) | SP-016 | `src/config_layer/crt_transition_ops.py:124` |
| 4 | same clock: `retrace = d·(D_C − C) / |D_C − s| > 0.786` ⇒ RESET (only counted when price is back past `D_C`; `s` = the sweep bar's wick; strict; 0.5 on `v2_htfcrt_2026_08`) `[skip if no D, no sweep price, or D_C = s]` — changed 2026-11-11 (C5.4, TRS-03); before: the displacement body `|D_C − D_O|` and `≥` | `retrace_reset_pct` | SP-012 | `src/config_layer/reset_geometry.py:26` |
| 5 | same clock: `d·(C − s) ≥ 2.618·|D_C − s|` ⇒ RESET (1.618 on `v2_htfcrt_2026_08`) `[skip if no D or no sweep price]` | `extension_reset_fib` | SP-012 (level FM-241) | `src/config_layer/reset_geometry.py:26` |

### Card 6 — APPROVAL · RETEST → approved candidate (soft confirmation)

Runs on each bar after the retest while `evaluating_soft_conf` is set (`src/config_layer/crt_engine_v2.py:4388`). First failure wins.

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | no news window active | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2626` |
| 2 | spread ≤ `max_spread_pct` | 0.05 | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2628` |
| 3 | BitNet score ≥ threshold `[skip: use_bitnet = false]` | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2652` |
| 4 | `G = (0.35·sweep + 0.25·breakout + 0.20·retest + 0.20·time) × decay` (components: row 4a) | `risk_score_weights`, `score_decay_lambda` 0.05 | FM-236 (assembly FM-237) | `src/config_layer/crt_engine_v2.py:230` `RiskScore.final`, `:2442` |
| 4a | `sweep = clip(base + bonus·dbl − min(|s − ref| / size, cap), 0, 1)` (`ref`, `size` frozen at the sweep); `breakout = w_b·min(BR_D, 1) + w_a·min(((D_H − D_L)/A)/sat, 1)`; `retest = clip(1 − max(0, depth_Rb)/ceiling, 0, 1)`; `time` = overlap / single / none by how many session windows hold the **retest** bar (`start ≤ t < end`); `decay = exp(−0.05·bars since the retest)` | `engine.sweep.*`, `engine.breakout.*`, `engine.time_score.*` | sweep FM-169, breakout FM-168, retest FM-239, time FM-170, decay FM-238 | `src/config_layer/crt_engine_v2.py:2369` `score_sweep`, `:2379`, `:2387`, `:2411`, `:2424` |
| 5 | `Cf = max(0.2, 0.7·(0.35·f_body + 0.35·f_mom + 0.15·f_dist + 0.15·f_disp) + 0.3·min(f_body, f_mom))` with `f_body = min(1, BR/0.6)`, `f_mom = clip(d·(EMA_f − EMA_s)/A, 0, 1)`, `f_dist = exp(−(depth/ceiling)²)`, `f_disp = min(1, abs(D_C − D_O)/(1.5·A))` | `conf_weights`, `weak_link_weight`, `conf_floor`, `confirmation_body_min` | FM-242 (components FM-155–158) | `src/config_layer/crt_engine_v2.py:2520` `compute_soft_confirmation` |
| 6 | `S = G^0.7 · Cf^0.3 ≥ 0.3` (tier 2; tier 1 at 0.75) — shadow candidates use `S·exp(−λ·age)` | `conf_alpha`, `conf_beta`, `tier_2_threshold`, `tier_1_threshold` | FM-243 | `src/config_layer/crt_engine_v2.py:2666` |
| 7 | entry in the right half of the range: LONG `E ≤ (h+l)/2`, SHORT `E ≥ (h+l)/2`, else RESET | — | FM-350 | `src/config_layer/crt_engine_v2.py:4471` |
| 8 | parent-timeframe bias agrees: `bP = 0 ∨ bP = d`, else RESET (`bP` from Card 11; `parent_crt.enabled = true`, `bias_gate_mode = reject_on_mismatch`; objective gate off) | — | FM-349 (the gate; `bP` itself is Card 11, SP-001 / SP-002) | `src/config_layer/crt_engine_v2.py:4506` |
| 9 | approval bar's session ∈ {LONDON, NEWYORK, OVERLAP} else RESET (here `start ≤ t ≤ end`, end included, unlike row 4a; the active windows end at :59 — LONDON 07:00–09:59, NEWYORK 13:00–15:59 UTC — so the filter and row 4a's time score agree on every M15 bar, EQC-14) | `allowed_sessions`, `session_windows` | FM-351 | `src/config_layer/crt_engine_v2.py:4551` |
| — | not approved within 3 bars ⇒ RESET (`CONFIRMATION_FAILED`) | `soft_conf_max_candles` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:4697` |

Output: approved candidate (→ Card 7) or `why_t` = `6.n`. The EMAs used by `f_mom` update once per bar (fixed 2026-11-11, C6.5; before, a second update ran on every confirmation bar, F-067).

### Card 7 — TRADE PLAN · approved candidate → Trade (`build_trade`)

| # | Equation | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `E` = close of the approval bar | `setup.entry_semantics = approval_bar_close` | UNREGISTERED | `src/config_layer/crt_engine_v2.py:2982` |
| 2 | `SL` = LONG `low(sweep bar) − 0.2·A`, SHORT `high(sweep bar) + 0.2·A` (the displacement bar's `D_L` / `D_H` on `v2_htfcrt_2026_08`) | `sl_atr_buffer`, `backtest.sl_anchor = sweep_extreme` | FM-244 | `src/config_layer/crt_engine_v2.py:2840` `stop_price` |
| 3 | reject if `d·(E − SL) ≤ 0` (stop on the wrong side) | — | UNREGISTERED | `src/config_layer/crt_engine_v2.py:3023` |
| 4 | `r = abs(E − SL)` | — | — | `src/config_layer/crt_engine_v2.py:3058` |
| 5 | intent (first match): `liq_sweep` if a sweep is on the retest bar or double sweep; `pullback` if retrace ∈ [0.3, 0.7] ∧ bars since sweep ≤ 5 ∧ momentum points with `d`; `breakout` if `BR > 0.6` ∧ displacement/ATR > 1.5; else `reversal` | `breakout_disp_threshold` | SP-014 (thresholds FM-190–193) | `src/config_layer/crt_engine_v2.py:2930` `_derive_trade_intent` |
| 6 | `TP1 = E + d·m1·r`, m1 = pullback 0.8 · reversal 1.0 · liq_sweep 1.2 · breakout 1.5 | `tp1_atr_multiplier_<intent>` | FM-245 | `src/config_layer/crt_engine_v2.py:3066` |
| 7 | `TP2 = E + d·2·r` | `tp2_atr_multiplier`, `setup.target_policy = fixed_r` | FM-245 | `src/config_layer/crt_engine_v2.py:3075` |

The live path does not use row 2: with `execution_planner.live_sl_anchor = current_bar` it puts the stop 0.2·A beyond the current candle (FM-166), so a backtest result does not describe the live stop.

Output: `Trade(E, SL, TP1, TP2, intent)` or `why_t` = `7.3`. The `risk_pct` it also writes is the account's stop budget as a fraction of capital (`AccountRules.max_sl_fraction_of_capital`, 1.5% on account D, the same as on C), recorded on the trade; sizing is Card 8 (EQC-09, closed 2026-11-11: the 0.005 / 0.015 literals were removed earlier, in d0527f32).

### Card 8 — ACCOUNT + POSITION LIFE · Trade → booked money (backtest rail)

**8a — admission** (`TradeJournal.on_trade_opened`, `src/runtime/backtest_v2.py:1537`):

| # | Equation | Value | Source |
|---|---|---|---|
| 1 | fill `E_f = E + d·c_entry`; `c_entry` = entry leg = half spread + commission + entry slippage = `0.045 + 0.04 + 0.09 = $0.175` per oz on the measured cost basis (active, `backtest.cost_basis = measured_component`; the entry slippage is the measured stop slippage used as a proxy). Without a cost model (legacy basis) `E_f = E + slip + d·half_spread`, `slip` drawn from the slippage model | `instrument_specs.XAUUSD.round_trip_cost` | `src/runtime/backtest_v2.py:1568` |
| 2 | if `abs(E_f − SL) < 0.2·A` the stop is pushed out to `E_f − d·0.2·A` | `sl_atr_buffer` | `src/runtime/backtest_v2.py:1579` |
| 3 | `K` = capital of the selected account (`capital_management.active_account`, **D** on the active config since 2026-11-16, C before); `SL_max = per_trade_investment_pct × max_sl_fraction_of_trade × K`. Account D (same values as C): `0.1 × 0.15 × ₹504,000 = ₹7,560` = **$90**, 1.5% of `K`, **all-in**: the fill `E_f` already carries the entry leg and row 4 adds the stop exit leg to the distance (`src/runtime/backtest_v2.py:942`). Accounts A and B keep `0.1 × 0.3` (₹30,000 / ₹3,000) | `capital_management.accounts.<id>` | `src/core/position_sizing.py:323` `AccountRules` |
| 4 | `lots = floor(min((SL_max / 84) / ((abs(E_f − SL) + c_stop) × 100), 10), 0.01)`; `lots < 0.01` ⇒ reject `size_below_min_lot`. `c_stop` = stop exit leg = half spread + commission + stop slippage = `0.045 + 0.04 + 0.09 = $0.175` per oz on the measured cost basis (active; 0 without a cost model). Account D: `SL_max / 84 = $90`, so a full stop loses at most $90. Example: stop $3.00 away ⇒ `90 / 317.5 = 0.283` ⇒ 0.28 lots, loss at the stop $88.90 | `usd_to_inr_rate`, `instrument_specs.XAUUSD` (contract 100, step 0.01, min 0.01, max 10, `round_trip_cost`) | `src/core/position_sizing.py:110` `size_trade_lots`, `src/runtime/backtest_v2.py:931` `CapitalCurve.position_size` |
| 5 | **Completed-trade target:** `P_c = f·TP1 + (1 − f)·TP2`; `(abs(P_c − E) − 0.26) × 100·lots × 84 × (1 − tax) ≥ min_share × 0.1 × K`, else reject `net_target_below_min`. Active (account D): `f = 0` so `P_c = TP2`, `tax = 0.0` at admission (C8a.5: the firm measures on the balance), `min_share = 0.15`, so the trade must net ₹7,560 = $90 at TP2. Accounts A and B: `tax = 0.312`, `min_share = 0.3`; `f = 0.5` only where the partial is on (no config) | `partial_tp_fraction`, `min_net_target_fraction_of_trade`, `tax_rate_on_profit`, `round_trip_cost` | `src/runtime/backtest_v2.py:1615`, `src/core/position_sizing.py:461` |

Rows 1, 2, 4 and 5 describe a trade with no reviewed execution record (`trade.execution` is None), which is the active path (`entry_semantics = approval_bar_close`). With `reviewed_next_quote`, which the active version does not use, the journal takes the lots from that record, skips the stop push-out of row 2 and skips row 5 (noted 2026-11-25).

**Firm rules (2026-11-11).** An account may declare `firm_rules` (`core.firm_rules`). The active version does, for account D, the active account (`accounts.D.firm_rules` holds phase 1 only; accounts C and D both declare firm rules; first declared, for C, on `v2_htfcrt_throughput_tau55_sess59_wick_firm_2026_11`). CORRECTED 2026-11-25: this paragraph named account C. Its two measured comparisons below were run while C was active. There the account route adds, after the checks above, C8d.1 of `target_state_equation.md`: refuse when the firm day's net closed P/L minus one full stop would pass the account's own $270 cap; the firm's day is the fx_metals market day (17:00 New York), not the UTC date. The overall $600 limit, the pass and the trial period are applied per trial by `core.firm_rules.replay_trials`; on D the period is `period_calendar_days = 365`, a stand-in because FundedNext sets no time limit (14 on C), the phase 1 pass is +$480 with 5 trading days, and the path through phase 2 to a payout is `core.firm_rules.payout_path` on the research account record. `MT5Bridge` refuses new orders when the account's `automated_orders_allowed` is false; on D that is the user's choice, not a firm rule. The live risk gate does not apply these firm rules. Training run 2024-05..2025-11 on the displacement-close entry: identical trades with and without it (closest day −$263.68 after a stop). Since 2026-11-14 the engine backtest's journal applies the same C8d.1 after rows 4–5 (`TradeJournal.firm_limits`, refusal `firm_next_trade_daily_limit`), both rails take the account's limits from `core.firm_rules.account_limits_usd`, and every run summary carries the goal row C10.5 (`distribution.firm_goal`) and the counts of failures the per-bar loop tolerates (`distribution.swallowed_errors`: strategy consensus and the three trade-annotation sites). Aug 6–Nov 6 2026 on the active version: 525 events and both trades identical before and after; no tolerated failure fired.

Row 5 by user decision 2026-10-29: the completed trade, runner included, must make ₹3,000 net (account B). With the partial OFF (active), `f = 0` and `P_c = TP2`: the whole trade at 2R must clear ~1.46R after tax, i.e. lot rounding may lose up to about 27% of the stop budget; the trade type (m1) no longer matters. With the partial ON: History: TP2 on the full lots (2026-10-17) → TP1 on the full lots (2026-10-29, same day replaced). Live twin: `src/core/ultron_risk_gate.py:565` (Check 8). In R the completed trade is `0.5·m1 + 1.0` against ~1.46R needed: pullback (1.40R) can never pass; reversal (1.50R), liq_sweep (1.60R) and breakout (1.75R) pass only when lot rounding loses less than about 3%, 9% and 17% of the stop budget.

**8b — position life**, per bar after entry (`update_trade`, `src/config_layer/crt_engine_v2.py:3134` `ExecutionEngine.update_trade`; trigger price `src/config_layer/crt_engine_v2.py:3674` `CRTEngine._intrabar_trigger_price`).

**Active since 2026-10-29 (user): TP1 partial OFF** (`execution_planner.partial_tp_breakeven_enabled = false` → `ExecutionEngine.tp1_partial = False`). TP1 is not an event; the original stop stays; outcomes are stop `−r` or TP2 `+2r` on the whole position, plus the bar-close exits of row 4. Hard rule in every config (`require_tp2_final` refuses `true`); Ultron's RR floor (`min_rr_ratio` 1.5) is judged on reward to TP2. The table below is the partial-ON (`true`) object, kept for reference:

| # | Event (checked in this order on a bar) | Booked |
|---|---|---|
| 1 | stop touched (SL first on a bar that spans SL and a target) | OPEN: `−r` per unit · after TP1: runner at the trail |
| 2 | TP2 touched (after TP1) | runner `+2r` |
| 3 | TP1 touched (OPEN) | `0.5` of lots at `+m1·r`; stop moves to `E + 0.5·(TP1 − E)` |
| 4 | displacement negated (SEM-021) / timeout / unconfirmed | close at the bar close; a banked TP1 half is kept |

Ledger price of a closed trade (`src/runtime/backtest_v2.py:2230` `_resolve_exit`): `P_x = 0.5·TP1 + 0.5·exit` once TP1 was hit, else `exit`. Money: `(P_x − E_f)·d × 100·lots × 84`, minus costs.

**Two separate outputs (do not merge):**

| Output | Equation | Meaning |
|---|---|---|
| `completed_eligible` | row 8a.5 | the trade clears the account target if it runs TP1 then TP2 |
| `tp1_booked_inr` | `0.5·lots × 100 × (TP1 − E_f)·d × 84` | what is actually banked when TP1 fills — always below the target |

Best outcome in R, partial OFF (active): `+2` (TP2) or `−1` (stop). Partial ON: `0.5·m1 + 1.0` (TP1 then TP2); TP1 then trail: `0.75·m1`; stop: `−1`.

Booked money vs this admission estimate: §13 (cost-to-account reconciliation; on `backtest.cost_basis = measured_component` a same-session TP2 trade books exactly its estimate).

The engine's own `trade.pnl` books a trailed runner as 0, the ledger books it at the trail; the ledger is the basis (`multi_tp_walk` default `ledger_blend`). On the backtest rail an actual EngineRunner fusion veto at `TRADE_OPENED` now cancels the unbooked intent immediately through the engine-owned refusal/reset handover (EQV-01, user decision 2026-10-31).

### Card 9 — ENGINE GATE · Trade → admitted or refused (backtest rail, `backtest.engine_gate_enabled = true`)

Runs once, on the bar Card 7 opens a trade. First failure refuses the trade and books nothing. `F` below is one number; every row reads the features of the **entry bar**.

| # | Equation | Value | Registry | Source |
|---|---|---|---|---|
| 1 | `s_crt = 0.35·a + 0.25·b + 0.20·c + 0.20·e`; `a` = 0 if no `sweep_detected` on this bar, 0.7 single, 1 double; `b = 0.5·min(body_ratio, 1) + 0.5·min(disp_strength/2, 1)`; `c = exp(−(retest_depth − 0.5)²/0.04)`; `e = exp(−0.05·candles_since_sweep)` | `score_component_weights`, `scoring_engine.*` | FM-352 | `src/engines/scoring_engine.py:37` `compute_scores` |
| 2 | `s_pol = max(H − C, C − L)/(H − L)`; `s_kernel = exp(−(x − μ)²/(2σ²))`, `x = ((EMA_f − EMA_s)/EMA_s + tanh(momentum))/2`, `μ = 0`, `σ = 1` for XAUUSD (F-060); `s_zone = Σz²/Σz` over the nearest zones, 0 if their spread is above 0.15 (F-041) | — | polarity FM-163, `s_kernel` FM-353, `s_zone` FM-354 | `src/engines/candle_commitment.py:44` |
| 3 | any two of crt, kernel, zone, polarity with opposite non-zero direction ⇒ `F = 0` (`conflict_resolution_policy = conservative`). **Cannot fire on the current runner: only the zone vote carries a direction, 1 or 0 (read from code 2026-12-24)** | — | FM-357 | `src/core/fusion_engine.py:336` |
| 4 | `F = Σ wᵢ·sᵢ / Σ wᵢ` over crt, kernel, zone, polarity, consensus. Trend weights .38/.20/.12/.20/.10; unlabelled regime .30/.25/.25/.20/0. **No consensus result (fewer than two strategies signal): `s = 0` while its weight stays in the sum. A consensus vote against the trade still adds its score (EQC-15)** | `regime_fusion_weights` | FM-356 (consensus score FM-355) | `src/core/fusion_engine.py:336` |
| 5 | after 10 recorded outcomes `F ← F·(1 − P)`, `P = sig(var(cᵢ); 8, 0.5)`, `cᵢ = sig(sᵢ; 8, 0.6)` over crt, kernel, zone (`s_zone⁴` when above neutral) and polarity, `sig(v; k, t) = 1/(1 + e^(−k(v − t)))`; before that `F` is unchanged | `convergence_controller.*` | FM-358 | `src/core/convergence_controller.py:176` |
| 6 | `F ≥ 0.25` else `low_fusion_score` | `fusion_min_score` | UNREGISTERED | `src/core/engine_runner.py:1005` |
| 7 | regime: `trend` if `|ema_spread| ≥ 0.15 ∧ |momentum| ≥ 0.3`; else `range` if `volatility_ratio ≤ 0.8`; else `neutral` | `dual_engine.*` | FM-298 | `src/core/engine_runner.py:229` `detect_regime` |
| 8 | `B = clip((|ema_spread| + |momentum|)/2, 0, 1)`, `dir_B = sign(trend_bias)` if `B ≥ 0.3` else 0; `T = min(1, disp_strength)` if `sweep_detected` else 0, `dir_T = −sign(trend_bias)` if `T ≥ 0.32` else 0 | `breakout_min_score`, `trap_min_score` | FM-299 (`B`), FM-300 (`T`) | `src/core/engine_runner.py:250` `breakout_engine` |
| 9 | trend needs `dir_B ≠ 0`; range needs `dir_T ≠ 0`; neutral needs `max(B, T) ≥ 0.45` and a non-zero selected direction. **The selected direction is not compared with the trade's `d`. Since the owner decision of 2026-11-18 this vote is recorded only and refuses nothing** | `neutral_min_score` | not separately registered (FM-301 is the live governor) | `src/core/engine_runner.py:307` `_regime_governor_legacy` |
| 10 | `τₙ = clip(x₍min(⌊0.85·n⌋, n−1)₎, threshold_min, threshold_max)` over the sorted last 1000 `F`, including refused ones, starting from `τ₀ = (threshold_min + threshold_max)/2`. Active since 2026-12-25: `threshold_min = threshold_max = 0.60`, so `τ = 0.60` on every bar, the bar `1 − F ≤ 0.4` already enforced (before: 0.55, EQC-12, C9.10). On `v2_htfcrt_2026_08` the bounds were 0.45 and 0.65, and for `n ≤ 6` the value was the highest past `F` | `threshold_percentile`, `threshold_min`, `threshold_max` | FM-359 (its `τ` part) | `src/core/dynamic_threshold.py:56` |
| 11 | zone eligible, else `feature_cluster_similarity_invalid` (no longer bypassed on the active version since 2026-12-25; `backtest.bypass_zone_invalid = false`); `F ≥ τₙ` else `low_score`; `s_kernel ≥ 0.4` else `low_probability`; `1 − F ≤ 0.4` else `weak_setup` | `p_win_threshold`, `weak_component_threshold` | FM-359 | `src/core/decision_engine.py:138` `evaluate` |

Output: admitted, or `why_t` = the refusal. Row 11 in one line: admitted iff `F ≥ max(τₙ, 0.6) ∧ s_kernel ≥ 0.4`; with the active fixed `τ = 0.60` that is `F ≥ 0.6 ∧ s_kernel ≥ 0.4`, the same as under `τ = 0.55` before 2026-12-25.

Registered 2026-12-24: FM-349–351 (Card 6 rows 7–9) and FM-352–359 (this card). Each formula matches the code on synthetic inputs (`tests/features/test_equation_gap_formulas.py`); `semantic_equality` stays UNVERIFIED. Rows 6 and 9 still have no id of their own.

### Card 11 — H4 PARENT · closed parent candles → bias `bP` (added 2026-11-14)

One `ParentCRTTrack` per parent timeframe (`parent_crt.timeframe = H4` on the active version). It reads only **closed** parent candles, one per call, and moves one step per candle. `ph`, `pl` = high and low of the parent range; `PO PH PL PC` = the closed parent candle. Its bias feeds Card 6 row 8.

| # | Condition | Value | Registry | Source |
|---|---|---|---|---|
| 1 | first parent candle, or no sweep on this one ⇒ state `RANGE_C1`, `ph = PH`, `pl = PL` (the range rolls forward to this candle), `bP = 0` | — | UNREGISTERED | `src/config_layer/parent_crt.py:169` `_become_c1` |
| 2 | in `RANGE_C1`: `PH > ph ∧ PC < ph` ⇒ `MANIPULATION_C2`, sweep SHORT at `PH`; else `PL < pl ∧ PC > pl` ⇒ `MANIPULATION_C2`, sweep LONG at `PL`. A candle that takes both sides (`PH > ph ∧ PL < pl`) is no sweep and goes to row 1, as Card 1 row 4 (C1.4, extended to the parent 2026-12-25; before that it was taken as SHORT because the high was checked first). `bP = 0`, or the sweep's direction when `parent_crt.bias_start = c2_close` (row 5) | — | SP-001 | `src/config_layer/parent_crt.py:174` `_detect_parent_sweep` |
| 3 | in `MANIPULATION_C2`: the next candle is an impulse away from the sweep — LONG: `PC > PO ∧ PC > sweep price`; SHORT: `PC < PO ∧ PC < sweep price` ⇒ `DISTRIBUTION_C3`, `bP` = the sweep's direction; otherwise back to row 1 with this candle | — | SP-002 (F-074) | `src/config_layer/parent_crt.py:192` `_directional_impulse_confirmed` |
| 4 | in `DISTRIBUTION_C3`: the next closed candle restarts row 1, so `bP ≠ 0` lasts one parent candle | — | UNREGISTERED | `src/config_layer/parent_crt.py:129` `on_parent_close` |
| 5 | `bP` = the sweep's direction only in `DISTRIBUTION_C3`, else 0. Optional `parent_crt.bias_start = c2_close` (2026-12-25; absent = `c3_close`, every existing version): `bP` = the sweep's direction from the close of C2, so it also covers the C3 candle, where a chart CRT trade is taken | — | UNREGISTERED | `src/config_layer/parent_crt.py:112` `bias` |

Feed: `CRTBarDriver.advance` pushes each M15 bar into `ParentCRTFeed.push` (`src/runtime/parent_crt_feed.py:131`), which calls `on_parent_close` when a calendar parent candle completes, and `process_candle` receives the bias as `parent_state`. Measured on the active version, XAUUSD M15: `bP ≠ 0` on 672 of 5,953 bars (Aug 6–Nov 6 2026) and 4,746 of 35,668 bars (May 2024–Nov 2025); Card 6 row 8 refused 4 of 56 soft-confirmation setups in the longer run and none of 14 in the shorter.

### 12.2 Validated on a real run (2026-11-08)

`v2_htfcrt_throughput_2026_11`, XAUUSD M15 2026-08-07..11-07, corpus sha ...52bdf3881c71. Every card row above was recomputed from OHLC and the run's memory, independently of the engine's scoring and gate functions, on all 6 setups that reached RETEST: **182 checks, 0 mismatches**. Engine sub-scores `s_kernel`, `s_zone` and consensus are inputs here, not recomputed.

| # | Side | Approval bar (UTC) | `G` | `C` | `S` | Session | `s_crt` | `F` | `τ` | Regime / gate dir vs trade | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SHORT | 08-27 16:15 | .342 | .379 | .353 | off | — | — | — | — | refused, session 6.9 |
| 2 | SHORT | 08-28 07:00 | .435 | .325 | .399 | LONDON | .315 | .538 | .550 | trend / +1 vs −1 | refused, `low_score` |
| 3 | LONG | 09-07 10:30 | .472 | .265 | .397 | off | — | — | — | — | refused, session 6.9 |
| 4 | LONG | 09-18 13:45 | .588 | .348 | .503 | NEWYORK | .263 | .627 | .538 | trend / −1 vs +1 | **admitted**, TP2, +1.95R |
| 5 | LONG | 09-21 13:00 | .480 | .325 | .427 | NEWYORK | .174 | .620 | .627 | trend / +1 vs +1 | refused, `low_score` |
| 6 | SHORT | 09-25 16:00 | .550 | .200 | .406 | NEWYORK (end included) | .316 | .688 | — | neutral / 0 | refused, `neutral_low_confidence` |

Whole chain on that run: 94 sweeps → 54 displacements (34 expired at 40 bars, 5 session gaps, 1 other) → 30 expansions (20 retrace, 4 extension) → 6 retests (17 stop breached, 5 session gaps, 1 extension, 1 retrace) → 6 pass `S ≥ 0.3` → 4 pass the session → 3 pass the regime gate → 1 passes the decision. One trade: a description of the equations, not evidence of edge.

### 12.3 Options measured on the same run (2026-11-08)

Same corpus and version as 12.2, real backtest. Both options leave the 6 retests in place.

| Option | How | Admitted | Refused | Result |
|---|---|---|---|---|
| As is | `τ` percentile of candidates | 09-18 | 08-28 and 09-21 `low_score`, 09-25 regime | 1 trade, +1.95R |
| Fixed `τ = 0.55` (the live value) | config only: `threshold_min = threshold_max = 0.55` | 09-18, 09-21 | 08-28 `low_score`, 09-25 regime | 2 trades, +1.95R and −1.01R, net +0.93R |
| Fusion CRT slot receives `G` | in-process test, not landed | 09-18, 09-21 | 08-28 `weak_setup` (`F` .584), 09-25 regime | 2 trades, same as above |

Decided 2026-11-08: fixed `τ = 0.55` is version `v2_htfcrt_throughput_tau55_2026_11`, built on the throughput version. Verified: 530 events, 2 trades, identity VERIFIED.

Because `1 − F ≤ 0.4` already requires `F ≥ 0.6`, any fixed `τ ≤ 0.6` admits the same set. Two trades are not evidence of edge.

### 12.4 Regime, session and consensus alternatives (2026-11-09)

`v2_htfcrt_throughput_tau55_2026_11`, same corpus as 12.2 (sha ...52bdf3881c71, 6,072 bars), real backtest, in-process patches only, not landed.

| Alternative | 08-28 SHORT | 09-18 LONG | 09-21 LONG | 09-25 SHORT | Events | Trades |
|---|---|---|---|---|---|---|
| As is | `low_score` (`F` .538) | **TP2 +1.95R** (`F` .627) | **stopped −1.01R** (`F` .620) | regime | 530 | 2 |
| Gate direction must equal trade | gate | gate | **stopped −1.01R** | regime | 529 | 1 |
| Session end excluded | `low_score` | **TP2 +1.95R** | **stopped −1.01R** | session | 528 | 2 |
| Absent consensus: slot removed | `weak_setup` (`F` .598) | **TP2 +1.95R** | **stopped −1.01R** | regime | 530 | 2 |
| Opposing consensus scores 0 | `low_score` | `low_score` (`F` .548) | **stopped −1.01R** | regime | 529 | 1 |
| Consensus only when present and agreeing, else slot removed | `weak_setup` (`F` .598) | **TP2 +1.95R** (`F` .609) | **stopped −1.01R** | regime | 530 | 2 |

The only rules that remove a trade remove the winner, because setup 4 went against both the EMA trend and the strategies' vote. Four setups and two trades cannot show which rule is better. Decided 2026-11-09: version `v2_htfcrt_throughput_tau55_sess59_2026_11` ends the windows at `:59` (config only), so `start <= t <= end` and `t < end` agree on every M15 stamp. Verified: 528 events, 2 trades, identity VERIFIED, and the same events as the "session end excluded" row apart from run identifiers, hashes and the printed windows.

### 12.1 Registration gaps (design completion)

Per the reuse rule: reuse a registered equation where one exists; otherwise register the code's own equation. Fitting the thresholds to data is a separate decision, because it changes trading behaviour. None of these rows is a defect: the code works, it just has no registered identity.

| ID | Card | What is missing | Mandatory | Status |
|---|---|---|---|---|
| EQC-01 | 1 | Tie rule: a bar sweeping both sides becomes SHORT only because of check order. Nothing records this as a decision. DECIDED 2026-11-11 (C1.4): such a bar gives no sweep, in `detect_sweep` for every version. Card 1 row 4 still has no registry id. CORRECTED: this row still said OPEN after the change. | YES (decision) | DECIDED |
| EQC-02 | 2 | Displacement size gates (rows 4–7). SP-002 notes them only as "separate parameters applied by the caller". Registered 2026-11-11 as SP-015. | YES | CLOSED |
| EQC-03 | 3 | Expansion step has no SP id (SP-010 names it only as "(ATR extension)"). CLOSED 2026-11-11: the EPIC-85 decision-chain registry already held it as SP-013 (distance FM-240, 2026-10-18); this table was out of date. | YES | CLOSED |
| EQC-04 | 5 | Reset rules, including the all-or-nothing HTF protection of EXPANSION/RETEST. Registered 2026-11-11: rows 1–3 as SP-016; rows 4–5 were already SP-012 (level FM-241), whose text was updated for C5.4. | YES | CLOSED |
| EQC-05 | all | Hard constraint: one test per card that feeds edge-case bars to the real function and checks the card's equation. Built 2026-11-11: `tests/test_equation_cards.py`, Cards 1–9 at their boundaries. | YES | CLOSED |
| EQC-06 | 4 | Not extracted yet: rest of `try_expansion_to_retest`. (Soft confirmation, trade plan and position life are now Cards 6–8, 2026-10-29.) Extracted and registered 2026-11-11: Card 4 row 5, SP-017. | YES | CLOSED |
| EQC-08 | 6 | Approval score components: extracted 2026-11-08 (row 4a) and recomputed on a real run (12.2). CLOSED 2026-11-11: already registered by EPIC-85 (2026-10-18): `G` FM-236 (assembly FM-237), components FM-169/168/239/170, decay FM-238, `C` FM-242 (components FM-155–158), `S` FM-243. CORRECTED: was "still unregistered". Rows 1–3 and 7–9 still have no id. | YES | CLOSED |
| EQC-09 | 7 | `build_trade` writes `risk_pct` from 0.005/0.015 literals that size nothing — the name `risk_pct` has two meanings. CLOSED 2026-11-11 on re-check: `risk_pct` is now the account's stop budget fraction, one meaning; the literals were removed in d0527f32. | YES | CLOSED |
| EQC-11 | 9 | Two different scores carry the CRT name: `S` from the setup's own sweep, displacement and retest (.35–.50), and `s_crt` from pipeline features on the entry bar (.17–.32). On the 4 measured bars `a = 0`, and `c ≈ .002` on 3 of them, so .55 of the weight is nearly empty. Reviewed 2026-11-08: two scores are intended (`crt_intent_contract.md` Surface 1 and 2), so this is INTENTIONAL SEMANTIC SEPARATION; no contract says which bar Surface 1 reads. Feeding `G` instead admits the same extra trade as fixing `τ` (12.3). | YES (decision) | OPEN |
| EQC-12 | 9 | `τₙ` is a percentile of the candidates' own past `F`, so with few candidates it equals the highest past `F`, and a refused setup still raises it. Setup 5 was refused at .620 because setup 4 scored .627. Reviewed 2026-11-08: no contract names the population, and the rails differ. The live rail builds a new `EngineRunner` per call (`src/runtime/live_engine_hook.py:1207`), so its history is always empty and `τ = 0.55`; the backtest gate runs only on opened trades, so `τ` is a percentile of candidates. User decided 2026-11-08: fixed at 0.55 on inactive `v2_htfcrt_throughput_tau55_2026_11`; the active config still has the percentile. | YES (decision) | DECIDED for that version |
| EQC-13 | 9 | The regime gate tests only that a direction exists. Setups 2 and 4 passed with the gate's direction opposite to the trade. Reviewed 2026-11-09: INTENTIONAL SEMANTIC SEPARATION on the backtest rail. The CRT state machine owns trade direction; the gate's direction is declared read-only metadata (`src/core/engine_runner.py:1146`), and MIAR 3.10 and 3.11 make breakout and trap votes only. A CRT entry reverses the swept side, so it can legitimately oppose the EMA trend. On the live rail the same field is the trade direction (`src/config_layer/execution_planner.py:259`), and no CRT state machine exists there (F-103). The residual documentation gap is closed (2026-11-14): the comment that said passing the CRT direction stops `<regime>_no_direction` refusals was removed in 20f9458d; the direction is still passed (`src/runtime/backtest_v2.py:4932`), and `breakout_engine` and `trap_engine` read only `trend_bias`. Measured in 12.4. | YES (decision) | REVIEWED, no change proposed |
| EQC-14 | 6, 9 | Session end is exclusive in `time` (row 4a) and inclusive in the filter (row 9); missing consensus counts as a score of 0 while keeping its weight. Reviewed 2026-11-09. Session end: the filter's inclusive end is kept to preserve "incumbent filter behavior" (`src/features/session_classifier.py:240`), with no market reason given; timestamps are bar opens (F-098), so a bar stamped at the window end trades entirely after the window. Absent consensus: "deliberately preserved" in `docs/implementation_plan/strategy-feature-model-design-2026-10-27.md`, no reason given; a setup with no consensus must score 0.667 on the other slots to reach `F = 0.6`. Session end: user decided 2026-11-09, window ends moved to `:60` on inactive `v2_htfcrt_throughput_tau55_sess59_2026_11`; the active config still includes the end bar. Absent consensus: user decided 2026-11-09 to leave it as is. Measured in 12.4. | YES (decision) | Session end DECIDED for that version; absent consensus DECIDED, unchanged |
| EQC-15 | 9 | The consensus score is added whatever its direction. The `F ≥ 0.6` of setup 4 (LONG) relied on a SHORT vote worth +.0788. The conflict check (row 3) covers only the four core slots, and the 2026-10-27 design says no consensus direction veto was added. On the 4 measured bars only the zone slot expressed a direction (+1 each time, shorts included), so row 3 could not fire. No contract says what an opposing vote should do. User decided 2026-11-09 to leave it as is. Measured in 12.4. | YES (decision) | DECIDED, unchanged |
| EQC-10 | 8 | Net-target basis. RESOLVED 2026-10-29 (user): judged on the completed trade (half at TP1 + runner at TP2). Booked-at-TP1 money stays a separate output. Pullback can never pass. | YES (decision) | CLOSED |
| EQC-07 | 12.0 | Same-bar precedence: when reset / TTL / stop and a forward card could both fire, which output wins is not traced from code. Traced 2026-11-11 (12.0 "Same-bar precedence"): invalidations first; nothing changed. CORRECTED: this row still said OPEN. | YES | CLOSED |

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
| One cost authority | `execution.primitives.costs.ComponentCostModel` | New per-leg surface `entry_leg_price()` / `exit_leg_price(limit\|stop\|market)`; `cost_price` unchanged (legs sum to it for target/stop — tested). |
| Cost basis switch | `backtest.cost_basis` (strict, every config with a `backtest` section) | `measured_component` = the ledger uses the same `round_trip_cost` block as admission. `simulated` = legacy percentage spread + random ATR slippage, no commission/tax — kept byte-identical for configs without a measured block. Active + e01lifecycle (the two with the net target on) = `measured_component`; the other 15 = `simulated`. On the measured basis an instrument with no `round_trip_cost` block fails closed when the ledger is built (`BacktestRunner.run`), not at config resolution. |
| Exit order type | `backtest_v2._EXIT_ORDER_BY_REASON` | Every ledger exit reason maps to limit / stop / market; an unmapped reason raises (no free exits). |
| Tax on booked results | `CapitalCurve.apply_trade(..., tax_rate)` | Same convention as admission: tax on each winning trade, losses untaxed (conservative — real tax is yearly on net profit). Needs the INR basis. |
| Reconciliation fields | `TradeRecord` / `trades.csv` | `cost_basis`, `exit_order`, `commission_pips`, `pnl_inr_pre_tax`, `tax_inr`, `pnl_inr_net`, `admission_net_inr`, `nights_held`, `carry_status`. For a same-session TP2 exit `pnl_inr_net == admission_net_inr` when the admission and ledger tax rates are equal; in general the booked pre-tax result taxed at `admission_tax_rate` equals it (CORRECTED 2026-11-29, below). |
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
| CR-05 | Booked results never compared to the admission estimate. | No field held the estimate. | `admission_net_inr` on every admitted trade; the close path computes `reconciliation_diff_inr` and sets `reconciliation_status` MATCH / MISMATCH (tolerance ₹0.01, WARNING log on MISMATCH) where the estimate's assumptions hold (measured basis, TP2 exit, 0 rollovers), else NOT_APPLICABLE; run summary counts them. CORRECTED 2026-10-29: the first version only stored both numbers (comparison fields, not reconciliation). Tested on synthetic trades only — **no real trade has been booked on the measured basis yet** (the 2-month slice had 0 trades).  CORRECTED 2026-11-29 (CH-reconciliation-admission-tax-20261129): the check re-taxed the booked side at the ledger rate (`capital_management.tax_rate_on_profit` 0.312) while the firm_balance versions price the admission at the account rate (C8a.5, 0.0), so every same-session TP2 trade read MISMATCH by exactly its tax. `evaluate_net_target` now returns the `tax_rate` it priced with, the trade keeps it as `admission_tax_rate`, and the check taxes the booked pre-tax result at that rate. Equal rates give the old result. | FIXED in code; real-data validation PASS 2026-11-29 (below) |
| CR-06 | Real account proceeds (broker deals) reconciled to the estimate. | No production live rail (F-073); paper `OrderManager` has no broker fills. | Route when a rail exists: MT5 deals → `PositionEpisode` (mt5_analytics) vs `admission_net_inr`. | OPEN (blocked by F-073) |
| CR-07 | Ultron RR floor measured reward to TP1 although TP2 is the only target. | `live_engine_hook` set `rr_ratio` from TP1. | `rr_ratio` = reward to TP2 (TP1 kept as `rr_ratio_tp1`). | FIXED (2026-10-29) |
| CR-08 | "Net" meant two things: `pnl_rr_net` is after costs but BEFORE tax, while `pnl_inr_net` and capital are AFTER tax. | Same word, two bases. | `cost_analysis.rr_net_basis = after_costs_pre_tax`, `capital_basis = after_costs_after_tax` (measured) / `after_simulated_costs_no_tax`; new `pnl_rr_after_tax` per trade; log label "PnL(net of costs, pre-tax)". | FIXED |

**Real trade (2026-10-29):** window `data/mt5/W2024-11-22_to_2025-01-24/XAUUSD_M15.csv` (byte-verbatim rows 12192..16109 of the main corpus, clock `mt5_icmarkets_xau`), active config. CRT-0001 SHORT 2024-12-31 16:00 UTC: admission estimate ₹3,278.89 → admitted; 0.14 lot from the ₹3,000 budget with the stop exit cost (cost-blind sizing: 0.15 lot, −₹3,157.60); TP1 touched at 16:15 and ignored (TP2-only); TP2 never reached; stop at 17:15, exit fill +0.175; booked −₹2,947.39, no tax, capital ₹97,052.61; reconciliation NOT_APPLICABLE (stop exit). Every figure re-derived by hand. The TP2 MATCH path is still unexercised on real data. *Superseded 2026-11-29:* re-run of `results/studies/timeframe_stack/20261126T124428Z-40d2aa` M15 (2026-05-20..08-19, active firm_balance version): CRT-0002 LONG and CRT-0003 SHORT exit at TP2 on the same session, MISMATCH −₹4,422.83 / −₹4,021.95 (their tax at 0.312) before the fix, MATCH ₹0.00 after; all other trade fields identical.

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
Fusion-veto cancellation of newborn unbooked intents is covered separately by EQV-01 and `tests/core/test_fusion_veto_lifecycle.py`. Reset / TTL / gap-reset interplay with an already-admitted open position remains outside this exit-parity check (EQC-07).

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

## 14. Equation meanings and money ledger (2026-11-09)

Dated records. Account C was the active account when sections 14.1–14.8 were measured; the active account is D since 2026-11-16, and these figures have not been re-measured for D (note added 2026-11-25).

Nine equation changes measured one at a time on inactive `v2_htfcrt_throughput_tau55_sess59_2026_11`, real backtest, XAUUSD M15, account C (₹504,000, $90 stop). Each change is a shadow config or an in-process patch; **none has landed**. Two windows, each starting from ₹504,000: Aug 7–Nov 7 2026 (6,072 bars, sha ...52bdf3881c71) and Nov 24 2025–May 21 2026 (11,533 bars, sha ...43b858ac1c3f). All 20 runs report identity VERIFIED.

### 14.1 What each equation means, and the change tested

| Arm | Card row | What the equation says today | Change tested | How |
|---|---|---|---|---|
| `sweep_lost` | 5, no row | Nothing cancels a sweep when price closes back past the swept price | In SWEEP, `d·(C − s) < 0` ⇒ RESET | patch |
| `protect_off` | 5.3 | A new HTF candle during EXPANSION or RETEST skips every reset, including retrace and extension | On a new HTF candle, retrace and extension (rows 4–5) still apply | patch |
| `retrace50` | 4.1 | Retest depth is measured from the swept edge. How much of the displacement was given back is not tested | Refuse the retest if `d·(D_C − C)/|D_C − D_O| > 0.5` | patch |
| `ret_pull` | 4.1 | Same as above | Measure depth as the signed pullback of the displacement (`setup.retest_reference = displacement_pullback`) | config |
| `e_edge` | 6.7, 7.1 | Entry may sit anywhere in the correct half of the range | LONG `E ≤ l`, SHORT `E ≥ h`, else refuse | patch |
| `sl_sweep` | 7.2 | Stop sits past the displacement candle, not past the wick that swept | Stop past the sweep candle's wick, same ATR buffer (`backtest.sl_anchor = sweep_extreme`) | config |
| `tgt_struct` | 7.7 | TP2 is always `2r`, wherever the range ends | TP2 is the opposite edge of the active range (`setup.target_policy = structural_tp2`) | config |
| `pol_side` | 9.2 | `s_pol` scores how one-sided the candle is, whichever way the trade goes (MIAR 3.7 calls it geometric commitment and does not say which side it should score) | LONG `(C − L)/(H − L)`, SHORT `(H − C)/(H − L)` | patch |
| `crt_g` | 9.1, EQC-11 | Fusion's CRT slot reads entry-bar features, not the setup's own score | Fusion's CRT slot receives `G` | patch |

### 14.2 Results in rupees

"Before tax" is `pnl_inr_pre_tax`. "After tax" is `pnl_inr_net`: 31.2% on net profit per Indian financial year (Apr–Mar), so a loss after a win in the same year credits tax back, and a loss in another year credits nothing. The windows' trades fall in FY 2026-27 and FY 2025-26, so the two windows net separately. **The ledger has no reward share** (FundedNext pays 80% at first on its Evaluation and Stellar accounts), and the correct tax rate is an open question for the user.

| Arm | Aug–Nov trades | R | ₹ before tax | ₹ after tax | Nov–May trades | R | ₹ before tax | ₹ after tax | Both R | Both ₹ before tax | Both ₹ after tax | Worst drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 2 | +0.93 | +6,124 | +4,213 | 1 | −1.01 | −6,968 | −6,968 | −0.07 | −844 | −2,755 | 1.38% |
| `sl_sweep` | 3 | +2.72 | +19,318 | +13,291 | 0 | 0 | 0 | 0 | +2.72 | +19,318 | +13,291 | 0.99% |
| `e_edge` | 1 | +1.95 | +12,704 | +8,740 | 0 | 0 | 0 | 0 | +1.95 | +12,704 | +8,740 | 0% |
| `tgt_struct` | 1 | +2.75 | +17,934 | +12,339 | 1 | −1.01 | −6,968 | −6,968 | +1.74 | +10,966 | +5,371 | 1.38% |
| `retrace50` | 1 | +1.95 | +12,704 | +8,740 | 1 | −1.01 | −6,968 | −6,968 | +0.94 | +5,736 | +1,772 | 1.38% |
| `protect_off` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0% |
| `crt_g` | 2 | +0.93 | +6,124 | +4,213 | 1 | −1.01 | −6,968 | −6,968 | −0.07 | −844 | −2,755 | 1.38% |
| `ret_pull` | 1 | −1.01 | −6,580 | −6,580 | 0 | 0 | 0 | 0 | −1.01 | −6,580 | −6,580 | 1.31% |
| `sweep_lost` | 0 | 0 | 0 | 0 | 2 | −2.01 | −12,684 | −12,684 | −2.01 | −12,684 | −12,684 | 2.52% |
| `pol_side` | 1 | −1.01 | −6,580 | −6,580 | 1 | −1.01 | −6,968 | −6,968 | −2.02 | −13,548 | −13,548 | 1.38% |

### 14.3 What the results do and do not show

No arm has more than 3 trades, so none of this is evidence of edge, and no arm is ranked by it. The base line took 3 trades in about 9 months of data.

- `retrace50` and `e_edge` were chosen by looking at the two Aug–Nov trades, so Nov–May is their only test. `retrace50` kept the Mar 25 loser. `e_edge` refused it, along with Nov 27, Feb 13 and Apr 17, which the base run's Ultron gate refused anyway. That is one loser removed, on one trade.
- `sl_sweep` took no trades in Nov–May, so its gain rests on Aug–Nov alone. It missed the Mar 25 setup because its different stop moved the `stop_breached` reset on Mar 24 (23:30 instead of 20:15). The run then founded on a different sweep, which reset on the 1.618 extension at 06:00 on Mar 25.
- `tgt_struct` had no chance to differ in Nov–May: the same single trade stopped out. Its Aug–Nov result drops the Sep 21 loser only because that target failed `net_target_below_min`.
- `protect_off` took no trades in either window. `sweep_lost` took none in Aug–Nov and two losers in Nov–May. `pol_side` removed the Sep 18 winner and kept the Sep 21 loser.
- `crt_g` changes one refusal's reason and no trade.
- Stop on the wrong side (Card 7 row 3) refused 2 base candidates in Nov–May (Feb 4 SHORT, Feb 12 LONG).

Scratch runs live in `results/throughput_probe/eq/` and `results/throughput_probe/final_sess59/`.

### 14.4 Codex session claims checked against code (2026-11-09)

Codex Desktop session `01a1bcc1`, ran 2026-11-09 01:32–11:08 IST alongside this work. Each claim or instruction is treated as a hypothesis (§6.8) and checked at source. Verdicts: CONFIRMED · PARTLY · REFUTED · STALE (true when said, overtaken since) · REPORTED (seen only in Codex's own tool output, not re-run) · USABLE (a method, nothing to falsify).

| # | Codex said | Checked against | Verdict |
|---|---|---|---|
| 1 | Account C: $6,000, $300 daily, $600 overall, $90 per trade; three stops use $270 of $300 | `capital_management.accounts.C` on the sess59 version; largest booked loss ₹7,369 ≤ $90 × 84 = ₹7,560 | CONFIRMED |
| 2 | The batch uses a stricter $270 local daily gate | The config declares 4.5% (= $270), but `src/runtime/backtest_v2.py` has no daily-loss check and is independent of `UltronRiskGate` (F-103). It runs only on the live, paper and MT5-demo routes | REFUTED for the batch; no effect at 0–3 trades |
| 3 | The $600 overall limit and the broker-midnight reset are not enforced | No overall-loss key or check in `src/`. Daily loss groups by UTC date (`src/research/mt5_demo.py:307`, `src/research/strategy_execution.py:107`). FundedNext resets at server midnight (Free Trial rules, item 4). The demo adapter now rolls its day at broker server midnight (2026-11-09); the live rail's day and the research route's sealed study still use UTC | CONFIRMED; demo adapter fixed |
| 4 | A 1.5% cap gives $90 open risk, so a second overlapping signal is skipped | Cap is in the config and read by `UltronRiskGate` and the research route, not by the backtest. On the backtest one instrument has one state machine, so no setup forms during a live trade (`src/config_layer/crt_engine_v2.py:4308`; base EXECUTION 12 bars = its 10 + 2 trade bars) | PARTLY: not on the backtest rail |
| 5 | Returns are after costs and before tax | Ledger has `pnl_rr_net` and a separate `pnl_rr_after_tax` | CONFIRMED |
| 6 | FundedNext MCP supplies the account settings for the evaluation | Nothing in `src/` reads it. The values were copied by hand into the config on 2026-11-02 | PARTLY: manual copy |
| 7 | The MCP is for monitoring and cannot send orders | Its tool list has no order tool | CONFIRMED |
| 8 | The Free Trial prohibits automated MT5 execution | Free Trial rules, item 13, read directly 2026-11-09: EAs are not allowed, and an account using one is restricted from opening new trades | CONFIRMED; `src/live/mt5_bridge.py` must not trade account C |
| 9 | The MT5 terminal here is on IC Markets demo | Codex's probe output `ICMarketsSC-Demo`, 2026-11-08 | REPORTED |
| 10 | Cloudflare 1010 blocks the connection before sign-in; report that error to FundedNext | The 1010 came from a Python `urllib` test script. Codex's own `codex mcp login` failed with a different error, OAuth metadata discovery failed | PARTLY: the 1010 does not describe Codex's client |
| 11 | Reconnect through the FundedNext dashboard | FundedNext's help article describes dashboard token and OAuth sign-in. The menu name "Connect with AI" was not seen | PARTLY |
| 12 | Eight rows are four episodes; Sep 18 in four runs | True of the seven runs finished then. All 10 arms over both windows give 6 episodes, Sep 18 in 6 of 10 | STALE |
| 13 | The sweep stop adds two shorts on new dates | Oct 6 (−1.04R) and Oct 16 (+1.96R); no trades in Nov–May | CONFIRMED, one window |
| 14 | Changing the stop changes which entries qualify | The stop guard reads the same `stop_price` as `build_trade` (`src/config_layer/crt_engine_v2.py:3949` `_expansion_stop_breach`); Mar 25 trace in 14.3 | CONFIRMED |
| 15 | The 50% retrace rule is a hypothesis to test on other trades | Tested since: it kept the Mar 25 loser | STALE |
| 16 | The next executable quote can be worse than the close | Entry books at the approval close plus cost. Next bar's open was between $0.08 better and $0.10 worse on all 9 trade versions (worst 2.2% of risk). Does not measure live quote delay | CONFIRMED in kind, small here |
| 17 | A bar touching stop and target has no known order; check each ordering | The engine assumes stop first (`src/config_layer/crt_engine_v2.py:3674`, `exit_model = intrabar_touch`). 0 of the 9 trade versions had such a bar | CONFIRMED in kind, no effect here |
| 18 | GPU plan facts: 5,733 BTC and 47,275 XAU bars, Story 85.6 blocked, November search pending, profitable-zone ratio open | File row counts, `completion_status: BLOCKED`, `PENDING_FINAL_PHASE`. The Kaggle 7.35× figure was not rechecked | CONFIRMED |
| 19 | GPU search can quickly test nearby values such as 45/50/55% retrace | `src/research/gpu/batch.py` runs complete CPU engines with no grid or ranking; `gpu_executed` and `search_started` are false; the GPU kernel covers confirmed-position exits only. The retrace rule is a patch, not a config key. At 1–2 trades nearby values show nothing | REFUTED for CRT thresholds |
| 20 | Read results as setup view and account view; split trades into both, removed, added | Admitted trades can be split from the ledgers. Refused setups have no outcome in the run, so a setup view needs a separate walk | PARTLY |
| 21 | Compare CRT entries with a simple benchmark; read survival path and dependence on one trade | Controls exist (`src/research/evidence/context_attribution.py:478`, `src/research/visual_crt/`); ledgers carry `capital_before/after`. Not run on this line | USABLE, not run |
| 22 | Count distinct setups alongside trades, because several M15 entries can share one H4 sweep | Method. On this line all 6 episodes are on different dates | USABLE; no shared sweeps so far |
| 23 | Next, watch the rule on paper, recording signal time, quote, stop, target and admission, reusing existing infrastructure | No paper route runs this strategy: `src/research/paper_sessions.py` runs the BTCUSDT strategy classes, `src/runtime/live_rail_orchestrator.py` has no CRT state machine (F-103). Same-input decision parity would need that route built first. Paper places no orders, so the EA ban does not apply to it | PARTLY: sound method, no existing route |

| 24 | Keep entries fixed and compare the two stop rules; judge by added trades, their spacing and the longest quiet stretch; the baseline's two Aug–Nov trades were three days apart | Sep 18 and Sep 21: confirmed. Entries cannot be held fixed with `backtest.sl_anchor`, because the stop guard moves them too (row 14). Against base over both windows, before tax: Sep 18 payout +₹54, Sep 21 and Mar 25 losers gone +₹13,548, Oct 6 and Oct 16 added +₹6,560, total +₹20,162. Longest gap between trades: base 121 days (Nov 24–Mar 25); sweep stop 178 days (no trades Nov 24–May 21) | PARTLY: spacing test usable, entries not separable |

| 25 | On Sep 18 the sweep stop changed the whole trade: same raw entry 4349.30, stop 4338.37 vs 4346.36, TP2 4371.17 vs 4355.19, 150 vs 15 minutes; moving the stop moves the target and size | Ledgers match: 10 bars vs 1 bar, 0.07 vs 0.27 lot. Card 7 row 7 sets `TP2 = E + 2r`. Costs bite harder on the tight stop (+1.95R vs +1.80R), while rupees before tax are nearly equal (₹12,704 vs ₹12,758) | CONFIRMED |

| 26 | Check each trade can be sized under $90; a replay sized at exactly $90 overstates P&L; show lot, planned loss, margin and net | Sizing floors to the 0.01 lot step (`src/core/position_sizing.py:94`), so the replay does not use exactly $90: stop-distance risk on the 7 trade versions was $67.53–$84.74, and one more 0.01 lot would have stayed at or under $90 on 3 of them, whose room went to the stop's exit cost. Largest size, 0.27 lot, needs about $2,936 margin at the rules' 1:40 commodity leverage. Margin is not in the ledger | PARTLY: already floored; margin column missing |

| 27 | A worse stop fill can breach the daily limit even when sizing fits; a tighter stop means a bigger position, so the same bad fill costs more | Sensitivity holds: Sep 18 base 0.07 lot = $7 per extra $1, sweep stop 0.27 lot = $27 per extra $1. The backtest books every stop at the stop plus a flat $0.175 (all 5 stopped trade versions) and has no daily check, so a worse fill is not modelled. None of those 5 opened past the stop on the exit bar; worst booked loss $87.72 | CONFIRMED; backtest does not model it |
| 28 | A tight stop can trigger on the executable quote; a midpoint replay would miss it | The backtest triggers on the bar's high and low, not a midpoint (`src/config_layer/crt_engine_v2.py:3674`). Whether the corpus bars are bid-based is not recorded in the repo. No winning trade came within a spread of its stop (closest +$1.00, sweep-stop Sep 18; measured half-spread $0.045) | PARTLY: not a midpoint replay, no effect here |
| 29 | Check the setup transfers from IC Markets candles to a FundedNext feed: same signal, then same economics | Sound test, not runnable today: the local terminal is on IC Markets demo (row 9) and no FundedNext candle history is in the repo. The window's IC Markets label is the clock id declared for these runs. F-080 is the prior cross-feed comparison (OANDA, exact except the daily-open bar) | USABLE, not run |

| 30 | The capture file holds eight substantive replies and leaves out the goal, repeatability plan, full account limits, execution checks and GPU and MCP context; stop, target and holding time on Sep 18 changed together, so isolating a cause needs separate variations | Eight replies and its line ranges are right. The capture starts at 05:39 UTC by design; the items it lists as missing are rows 1–4, 6–21 here. It repeats two points already corrected: the $270 gate does not run in the batch (row 2), and the $600 and server-midnight gaps are now confirmed, not unverified (row 3). Stop and target are linked by `TP2 = E + 2r`; holding time is an outcome, not a setting, so only stop and target can be varied | CONFIRMED for the capture; two carried-over points corrected |

Watching continues: rows above cover Codex messages through 13:10:10 UTC on 2026-11-09. The verbatim text stays in Codex's own session file.

Same Free Trial article: the only stated reward for the 5% target is a coupon for 5% off CFD plans, and no payout is described, so rupee results on account C are notional while it is a trial. Minimum 3 trading days; 14 calendar days from the first trade.

### 14.5 Every planned setup walked to its outcome (2026-11-09)

Each setup that got a full plan (entry, stop, TP2) in the finished runs, admitted or refused, walked forward on the same bars. Arithmetic matches the ledger on every admitted trade: stop first on a bar touching both levels, $0.175 on entry and stop exits, $0.085 on TP2, lots floored under $90. Refused setups are not put back through `net_target_below_min`, and the walk has no account limits. Both windows, ₹ before tax.

| Line | Setups planned | Reached TP2 | Admitted ₹ | Refused ₹ | All ₹ |
|---|---|---|---|---|---|
| base | 7 | 2 | −844 | −8,156 | −9,000 |
| `sl_sweep` | 9 | 4 | +19,318 | +1,370 | +20,688 |
| `tgt_struct` | 7 | 3 | +10,966 | +4,116 | +15,082 |

On base the gates refused 3 losers and 1 winner (Nov 27), so they saved money and are not where it leaks. The limit is how few setups exist: 7 to 9 in about 9 months. Even the best line, with every setup taken, is about ₹2,300 a month before tax on ₹504,000, and 9 setups cannot show that it holds. Two windows, chosen before this walk; no ranking and no economic claim.

### 14.6 Wick stop and range-edge target together, as a version (2026-11-10)

User decision 2026-11-10: land the two config-only changes of 14.1 together. Inactive `v2_htfcrt_throughput_tau55_sess59_wickedge_2026_11` is built on the sess59 version with `backtest.sl_anchor = sweep_extreme` (Card 7 row 2) and `setup.target_policy = structural_tp2` (Card 7 row 7). Both are existing values of existing keys. `ACTIVE_VERSION` is unchanged. Same two windows and harness as 14.2, both runs identity VERIFIED.

| Window | Events | Trades | R | ₹ before tax | Trades (planned TP2 distance in R, exit, R) |
|---|---|---|---|---|---|
| Aug 7–Nov 7 2026 | 576 | 4 | −1.07 | −7,657 | Sep 18 LONG (9.8R, STOPPED, −1.06); Oct 6 SHORT (6.6R, STOPPED, −1.04); Oct 16 SHORT (2.7R, GAP_RESET_CLOSE, +1.63); Oct 21 SHORT (1.5R, STOPPED_STRUCTURAL, −0.60) |
| Nov 24 2025–May 21 2026 | 913 | 1 | −0.33 | −1,444 | Mar 5 LONG (3.1R, STOPPED_STRUCTURAL, −0.33) |
| Both | | 5 | −1.40 | −9,101 | |

The pair does not add up from the single arms (`sl_sweep` +2.72R on 3 trades, `tgt_struct` +1.74R on 2). A stop at the sweep wick can sit a few dollars from entry (Sep 18: $3.12), and the range edge is then many R away (9.8R), so the Sep 18 trade that reached `2r` under `sl_sweep` is stopped here, and Oct 16 closes on a gap reset before its 2.7R target. Five trades: no ranking and no economic claim, in either direction. The version stays inactive; which line to build on is a user decision.

### 14.7 Entry at the displacement close, on the account route (2026-11-10)

User decisions 2026-11-10: add the earlier entry, with the fixed `2r` target. The engine's own entry is the retest bar (Card 6 to 7), about once a month on XAUUSD M15. A thesis exists from its displacement bar (Card 2), so each engine DISPLACEMENT event is replayed as an entry at that bar's close: `E = C` of the Card 2 bar, `SL` = `ExecutionEngine.stop_price` (Card 7 row 2), `TP2` = `ExecutionEngine.target2_price` (Card 7 row 7, extracted from `build_trade` on this date so both read one function). Events come from a real backtest inside `event_link.capture_transitions`; `research.state_entry.thesis_entry.ThesisReplay` feeds them to `research.strategy_execution.execute_frame`, so sizing, the account gate, the minimum net target, cost, carry, the TP2-only walk and the controls are the account route's. Runner: `userinvestigation/crt_link/run_thesis_entry.py`. Concept contract TRS-04 gained `displacement_close` (A-11), research replay only; the engine's `setup.entry_semantics` is unchanged.

Inactive `v2_htfcrt_throughput_tau55_sess59_wick_2026_11` = sess59 + `backtest.sl_anchor = sweep_extreme`, target `fixed_r`. Engine parity after the `target2_price` extraction, Aug 7-Nov 7 2026: the wickedge version reproduces 576 events and 4 trades, and `v2_htfcrt_throughput_tau55_sess59_wick_2026_11` reproduces the `sl_sweep` shadow's 535 events and 3 trades; every ledger column is identical except `crt_package_sha256` (the code fingerprint).

Why not the range-edge target here: on the slice 2024-11-22 to 2025-01-24, 33 displacement events; `structural_tp2` is refused on 23 (the close is already past the far edge on 11, closer than `1r` on 12), and the account minimum refuses 6 of the other 10. Four trades in two months.

Training period 2024-05-21 22:00 to 2025-11-23 23:45 UTC (35,746 bars, sha f3f4b7ea...), `v2_htfcrt_throughput_tau55_sess59_wick_2026_11`, account C, one account run per direction. Exploratory; no holdout taken.

| Side | Events | Trades | Win rate | Mean net R | PF | ₹ before tax | Random same-side entries (mean, 5th to 95th pct) | Strategy percentile | Holding from the same entries |
|---|---|---|---|---|---|---|---|---|---|
| LONG | 130 | 111 | 46.0% | +0.270 | 1.47 | +206,394 | +0.194 (−0.190 to +0.488) | 59 | +0.324 |
| SHORT | 177 | 146 | 29.5% | −0.172 | 0.76 | −180,394 | −0.157 (−0.391 to +0.124) | 54 | −0.117 |
| Both | 307 | 257 | 36.6% | +0.019 | | +26,000 | | | |

Both sides sit in the middle of their random-entry distributions (a PASS reading needs above the 95th percentile) and both trail holding from the same entries. The long gain is the size of a random long entry in a rising market; the short loss is the size of a random short. On training data the sweep-then-displacement event, entered at the displacement close with this stop and target, carries no information about direction beyond the market's drift. No holdout shot is warranted by these numbers. No economic claim.

### 14.8 Retrace from the sweep wick, EMAs once per bar, two-sided sweeps (2026-11-11)

User decisions 2026-11-11 (`target_state_equation.md` C1.4, C5.4, C6.5), engine code for every version, no config change: a bar sweeping both sides gives no sweep (Card 1); the reset retrace is measured on the move from the sweep wick to the displacement close and the breach is strict (Card 5 row 4, concept contract TRS-03); the EMAs update once per bar in the confirmation window (Card 6, F-067). Cards 5 and 6 landed together and are not isolated.

| Run | Before | After |
|---|---|---|
| active `v2_htfcrt_2026_08`, Aug 7–Nov 7 2026 | 1067 events, 0 trades | 1051 events, 0 trades |
| active, Nov 24 2025–May 21 2026 | not run before | 1562 events, 0 trades |
| wick version, Aug 7–Nov 7 2026 | 512 events, 3 trades (+2.72R) | 525 events, 2 trades: Sep 18 LONG TP2 +1.80R, Oct 16 SHORT TP2 +1.96R (the Oct 6 −1.04R loser is no longer founded) |
| wick version, Nov 24 2025–May 21 2026 | 912 events, 0 trades | 786 events, 0 trades |
| displacement-close entry, training May 2024–Nov 2025, balance version | 307 displacement events; one account both sides 239 trades +0.0021R; 14-day trials 39/234 pass | 276 events; 248 trades −0.0101R (long side random-entry percentile 66, short 32); trials 40/243 pass, 0 breach |

Two trades on the wick line and an average near zero on the training line: no economic claim. Before/after are the same harness and windows; the before runs carry the C1.4 change already.
