# Equation finalization workbook — reuse before implementation

03 Nov 2026, equation draft v3. **Equations and intended input roles are specified below; runtime implementation, producer certification, parameter selection and economic approval remain pending.** The user requested equation work first and implementation only after finalization. GPU is still the final phase and profitable zone ratio is still pending for later discussion. No live config, FM definition, model checkpoint, state transition or registered ID is changed.

## What was added

**29 additional existing FM identities** from the 195 no-unique-strategy-path inventory now have explicit roles in the proposed equations. Together with the prior 29, the design selects **58 existing identities** across separate strategy, state, source and execution modules. **43 of the 195** have a planned role in this complete proposal; **152** are not selected for these equations. These are planned equation roles, not a new actual-used/unused count. The current 84 strategy-connected / 195 unresolved strategy-path inventory remains unchanged.

The five-feature logistic input order is unchanged. Four added wick FMs feed a prior-bar eligibility condition through their measurement dependency chain. The other 25 feed the separately typed existing CRT state/approval equations. Do not make an independent EMA strategy require an unrelated CRT displacement/range/event just because both appear in this workbook.

| FM | Measurement / role | Equation module |
| --- | --- | --- |
| FM-003 | upper_wick | EQ-02 |
| FM-004 | lower_wick | EQ-02 |
| FM-028 | displacement_atr_ratio | EQ-05 |
| FM-070 | candles_since_retest_state | EQ-07 |
| FM-096 | displacement_retrace_signed | EQ-06 |
| FM-103 | upper_wick_ratio | EQ-02 \| EQ-03 |
| FM-104 | lower_wick_ratio | EQ-02 \| EQ-03 |
| FM-155 | confirmation_body_component | EQ-09 |
| FM-156 | confirmation_displacement_component | EQ-09 |
| FM-157 | confirmation_momentum_component | EQ-09 |
| FM-158 | confirmation_distance_component | EQ-09 |
| FM-168 | breakout_quality_score | EQ-08 |
| FM-169 | sweep_quality_score | EQ-08 |
| FM-170 | session_time_score | EQ-08 |
| FM-186 | threshold__engine__breakout__atr_saturation | EQ-08 |
| FM-187 | threshold__engine__breakout__atr_weight | EQ-08 |
| FM-188 | threshold__engine__breakout__body_weight | EQ-08 |
| FM-189 | threshold__engine__confirmation__displacement_scale | EQ-09 |
| FM-194 | threshold__engine__sweep__base_score | EQ-08 |
| FM-195 | threshold__engine__sweep__proximity_penalty_cap | EQ-08 |
| FM-196 | threshold__engine__time_score__overlap_count | EQ-08 |
| FM-236 | base_risk_score | EQ-08 |
| FM-237 | risk_score_components | EQ-08 |
| FM-238 | retest_clock_score_decay | EQ-07 \| EQ-08 |
| FM-239 | retest_quality_score | EQ-05 \| EQ-08 |
| FM-240 | expansion_distance | EQ-04 |
| FM-241 | reset_extension_level | EQ-06 |
| FM-242 | soft_confirmation | EQ-09 |
| FM-243 | confirmation_approval | EQ-09 |

No new measurement is needed for signed retracement: FM-096 already exists. No new wick-ratio IDs are needed: use explicitly bound CURRENT FM-103/104 and their FM-003/004 ancestry. FM-011/012 name duplicates remain separate pending equivalence adjudication; do not resolve them by first alias. The engine ATR producer still needs its own profile/readiness binding and must not be relabelled FM-074 merely because both outputs have price units.

## EQ-01 — Typed inputs, time and domain

For every value identify FM, origin/revision, equation/parameterization, symbol/timeframe, source/bar/event/reference IDs, units and source/event/available/receipt timestamps. Availability is at least the latest required input availability. Require available_at<=decision_at and correct frozen-reference lifecycle. Valid false/zero remains distinct from missing, warmup, invalid domain or absent founding event. Any missing required input yields an explicit unavailable/ineligible reason, never a numeric fill.

Pipeline profile: `A_fp=FM-074`, `a_fp=FM-041=A_fp/C`, `s=FM-030=(EMAfast-EMAslow)/A_fp`, `m=FM-031=close_delta/A_fp`. Here the multiplied `atr*close` argument must be relative a, not price-unit A. Engine profile: `A_eng` is the admitted `engine_sma_true_range_v1` observation from RangeDetector.compute_atr_with_provenance, with its actual period, source, bar alignment and sample count. **A_eng is not automatically A_fp.**

Current engine ATR permits a partial window from two candles and emits zero before that. These proposed equations instead require the full configured N true-range observations; otherwise unavailable. This is an explicit later readiness/profile change, not a claim that current engine behavior already satisfies it. Do not silently substitute pipeline ATR or accept a small-history mean as an equal measurement. State and strategy modules carry their own matching ATR observations.

Admit OHLC only when finite, `L<=min(O,C)<=max(O,C)<=H`, `R=H-L>0`, and the source profile's price domain is valid. Relative ATR additionally needs positive C; all price-ATR divisions need positive finite A. Previous-bar inputs must belong to the immediately preceding admitted trading bar, not the preceding surviving row after deletion.

## EQ-02 / EQ-03 — Wick-qualified recovery

```text
U_(t-1) = H_(t-1) - max(O_(t-1),C_(t-1))             FM-003
D_(t-1) = min(O_(t-1),C_(t-1)) - L_(t-1)             FM-004
u_(t-1) = U_(t-1) / R_(t-1)                         FM-103
l_(t-1) = D_(t-1) / R_(t-1)                         FM-104
W_t = (l_(t-1) > u_(t-1))

E0_t = admitted consecutive (t-1,t)
       AND s_(t-1)>=s_min AND s_t>=s_min
       AND C_(t-1)<=EMAfast_(t-1) AND C_t>EMAfast_t
       AND m_(t-1)<=0 AND m_t>=m_min
       AND body_ratio_t>=b_min AND volume_ratio_t>=v_min
E1_t = E0_t AND W_t
x_t = [FM-030_t, FM-031_t, FM-010_t, FM-062_t, FM-041_t]
selected_t = E1_t AND p_theta(x_t)>=tau
```

`W_t` means only a strictly larger lower wick on the previous pullback candle. Equal wicks, including a no-wick body, do not qualify; flat/invalid OHLC is unavailable. It does not assert an institutional trade, a sweep or guaranteed rejection. Ratios and body geometry remain admitted measurements; W is a versioned strategy policy predicate, not a new market FM or CRT enum. Keep it out of a direction-neutral score that would accidentally apply the BUY construction to SELL. The current proposal remains XAUUSD M15 BUY only; another direction is a separate defined study with account permission.

Why this addition is useful to test: the original EMA rule establishes a change around the EMA but says little about the prior candle's intrabar price location. W adds a precise prior-bar geometric condition, without extra fitted model columns or arbitrary weights. Whether it improves outcomes is unmeasured. Preregister A=E0 without model, B=E1 without model, C=E1 with the same five-FM model. Report all arms and all later candidate changes in one trial family; do not pick the best holdout arm after seeing outcomes.

## EQ-04 — Directional expansion geometry

Let delta be the admitted episode direction (+1 LONG, -1 SHORT), d the founding displacement, and j the candidate transition bar.

```text
D_j = FM-240 = abs(C_j-C_d)
normal_expansion_j = prior_stage==DISPLACEMENT
                     AND delta*(C_j-O_j)>0
                     AND delta*(C_j-C_d)>0
                     AND D_j>=k_exp*A_eng_j
```

The founding displacement and ATR must be available and direction-consistent. Absolute distance alone fails a basic counterexample: C=108 is two units from displacement close 110 but is not bullish extension. Shadow resume is a separately named path and retains its own entry rule; this equation does not silently impose normal expansion-strength gates on it.

## EQ-05 — Swept-edge RETEST geometry and quality

With the exact frozen range `[L_ref,H_ref]`, positive width w, and the saved displacement range R_d:

```text
depth_j = C_j-L_ref (LONG), H_ref-C_j (SHORT)
lower_j = k_min*A_eng_j
upper_j = max(k_range*w, k_atr*A_eng_j) > 0
q_disp_j = FM-028(R_d,A_eng_j) = R_d/A_eng_j
retest_geometry_j = lower_j<=depth_j<=upper_j AND q_disp_j<=q_max

At later confirmation time t, r denotes the actual founding RETEST candle:
depth_r = C_r-L_ref (LONG), H_ref-C_r (SHORT)
upper_t = max(k_range*w, k_atr*A_eng_t)
q_retest_t = FM-239 = clip(1-max(0,depth_r)/upper_t,0,1)
```

The expansion-entry geometry uses C_j; the confirmation score uses the saved C_r with the explicitly named current engine ATR. They are not interchangeable. FM-028 receives **displacement range divided by the admitted current engine ATR in this route**, not body/ATR, close-relative ATR or a silently frozen displacement ATR. Another denominator reference would be another declared variant. Missing displacement range or bad ATR is unavailable; no optional skip into an apparently valid retest. Apply source/profile validation and existing reset priority before considering a new RETEST transition. Pipeline FM-021/095 EMA distance and FM-027/096 body retrace do not replace this swept-edge geometry.

## EQ-06 — Signed retrace and extension invalidation

```text
r_j = FM-096 = (C_d-C_j)/(C_d-O_d)       # signed, unclipped
L_ext = FM-241 = P_s + delta*abs(C_d-P_s)*f_ext
reset_retrace = r_j>=rho
reset_extension = delta*(C_j-L_ext)>=0
reset = OR_A(reset_retrace,reset_extension) in the admitted caller reset scope
```

Require finite named references, nonzero displacement body, delta matching its direction, positive rho, f_ext>1 and a positive directional sweep-to-displacement excursion. Caller scope must preserve the current constructor/reset and position-lifecycle separation; this does not reset a live position merely by overwriting a market stage. `OR_A` is true when any admitted branch is true, false only when all required branches are admitted and false, otherwise unavailable. Missing reference/body is never an invented retrace zero. Existing terminal-reason and commit authorities still own recording/dispatch; no new reason enum is created here.

Independent meaning check: bullish O_d=100, C_d=110, C_j=106 gives r=.4; bearish O_d=110, C_d=100, C_j=104 also gives .4. A bullish close at 95 gives r=1.5, while FM-027 returns .5 because abs/clipping folds the overshoot. At 112, FM-096 is -.2 (extension). **FM-027 is retained share only inside the body, not the fraction given back.** This is why FM-096 is selected; do not rename/swap the legacy ID or implement `1-FM-027` outside its restricted in-body domain.

## EQ-07 / EQ-08 — Retest clock and complete structural score

```text
age_t = FM-070 = current_bar_index - founding_retest_bar_index >= 0
d_t = FM-238 = exp(-lambda*age_t), lambda>=0
q_s = FM-169(engine_sweep_event, frozen_range)
q_b = FM-168(saved_displacement_candle, A_eng_t)
q_r = FM-239(saved_retest_candle, frozen_range, A_eng_t)
q_time = FM-170(saved_retest_timestamp, admitted_calendar)
component_record = FM-237(q_s,q_b,q_r,q_time,d_t,weights,validity)
G_t = FM-236 = (w_s*q_s+w_b*q_b+w_r*q_r+w_time*q_time)*d_t
```

This is the complete no-score_override branch. Every component is available, finite and in its registered domain; weights are nonnegative and sum to one. Apply decay exactly once. At age zero, d=1 follows from exp(0); before a founding RETEST, age/decay are unavailable. FM-065/093 are sweep clocks and are not substitutes. q_time uses the named RETEST reference timestamp, not an unannounced current-session or UTC-offset reinterpretation. A zero component must be an admitted calculation, never the default value of an unfilled score record.

FM-168 expands to `FM-188*clip(body_ratio_d,0,1) + FM-187*clip((R_d/A_eng_t)/FM-186,0,1)`. Preserve the paired weight normalization and positive saturation. FM-169 reuses FM-194 base and FM-195 proximity penalty cap plus the separately declared engine sweep double-bonus role. Engine double-confirmed event provenance is not automatically FM-060/092's two-sided condition, and a positive policy bonus is not proof of economic benefit. FM-196 is the overlap-session cardinality role; the definition of multiple simultaneous session matches is a calendar/identity constraint, not a free profit-search knob in this profile. No new duplicate threshold ID is needed.

```text
overshoot_s = abs(P_s-founding_swept_edge)
q_s = clip(FM-194 + b_double*I(engine_sweep.double_confirmed)
           - min(overshoot_s/founding_range_width,FM-195),0,1)
matches_r = count(admitted calendar sessions containing saved RETEST timestamp)
q_time = v_overlap if matches_r>=FM-196
         v_single  if matches_r==1
         v_none    if matches_r==0
```

The sweep edge/width belong to the sweep event's frozen founding range, not a later refreshed range. `b_double` is the named `engine.sweep.double_bonus` policy; `v_overlap/v_single/v_none` are the named `engine.time_score.overlap/single/none` policies. They must be supplied as versioned admitted values, never unannounced literals or missing-data defaults. Their separate role bindings remain explicit even where no standalone FM ID is currently selected. Require nonnegative finite bonus/cap, valid base/session scores in [0,1], nonnegative integer session count and a frozen overlap identity of two matches for this profile. Missing calendar is unavailable, not the valid zero-session branch.

## EQ-09 — Soft confirmation and decision boundary

```text
f_body = FM-155 = min(1,body_ratio_t/body_target)
f_disp = FM-156 = min(1,abs(C_d-O_d)/(FM-189*A_eng_t))
f_mom  = FM-157 = clip(delta*(EMAfast_eng_t-EMAslow_eng_t)/A_eng_t,0,1)
f_dist = FM-158 = exp(-(abs(C_t-directional_range_edge)/upper_t)^2)
Q_conf_t = FM-242 = max(c_floor,
       (1-w_weak)*(w_body*f_body+w_mom*f_mom+w_dist*f_dist+w_disp*f_disp)
       +w_weak*min(f_body,f_mom))
S_t = G_t^alpha * Q_conf_t^beta
decision = FM-243(admitted_hard_filters, required_model_if_enabled, S_t, tiers)
```

All denominators are positive and admitted; weights are finite/nonnegative, alpha,beta>0 for this proposed profile, 0<=w_weak<=1, normalized component weights and 0<=c_floor<=1. Q_conf names the confirmation score; C_t continues to mean a candle close. Engine EMA observations keep their own span/seed/source and are not automatically pipeline FM-043/044. f_dist uses current confirmation C_t; q_retest above uses saved C_r. Reuse FM-189's displacement scale role, but current source still contains the inline literal; later canonical parameter injection must make a research override actually affect its owner. Do not pretend a candidate grid changes a literal it never reaches.

The decision result preserves false-with-reason versus unavailable/not-computed score. A legacy tuple's rejection sentinel is not an observed zero quality or training feature. If a compatible model is required and missing, reject rather than substitute a constant score or another model. This structural policy score is not the logistic probability and neither grants order authority. Execution, account risk and position services remain separate gates.

## EQ-10 — Dispatch and finalization boundary

These equations describe inputs and computations for named existing routes. Existing constructor/state-machine authorities retain stage priority, reset scope, same-bar ordering and memory; parent RANGE_C1/MANIPULATION_C2/DISTRIBUTION_C3 remains disjoint. Do not replace the engine with a stateless all-FM vote. In particular a bar can satisfy a geometric retest band while signed body retrace already invalidates the episode; invalidation has to be adjudicated before a new state commit.

The algebra, role selection, units and required guards are now explicit. Finalization still requires source/profile conformance, reset-scope/priority acceptance, the engine ATR readiness/profile decision and complete typed publication. Numeric ranges, the final profitability metric, budgets and actual selection are deferred to the final GPU phase as requested. No number in a worked example is selected profitability evidence. No runtime implementation begins from this draft merely because the arithmetic examples pass.

## Independent examples and exclusions

[Arithmetic/domain examples](fm_equation_arithmetic_examples.json) use exact rational inputs for wick fractions, bullish/bearish retrace, overshoot, boundary geometry and scores. These are equation examples, not output-parity tests, a backtest, terminal producer certification or a fitted model. [Machine-readable assembly](fm_equation_assembly_proposal.json) lists all ten modules and exact selected IDs; [added reuse rows](fm_equation_added_reuse.csv) identify every new planned consumer role.

Do not add unused FMs merely to improve coverage. FM-160's flat-bar midpoint policy and FM-163's rounded confidence-like magnitude are excluded rather than treated as generic direction/position observations. FM-011/012 duplicates, clipped FM-027, retired FM-029 rescale, FM-021/095 EMA depth as engine RETEST, sweep-age-as-retest-age, telemetry cutoff FM-232 as model tau, future PnL, running-day extremes as finished levels, source volume substitutions and risk-default branches remain excluded or pending. The other 152 inventory identities may have valid existing owners or future roles; they are not declared globally unused.

## Shared register discrepancy

The shared unknown register currently has 297 rows: 279 registered definitions plus 18 preexisting draft rows FM-298..315 with placeholder hashes. The draft rows are absent from the current ontology and are not admitted FM identities, new registrations or selected equation inputs. Preserve them for separate registration/meaning review; their presence does not change the 279/84/195 inventory.

## Equation freeze checklist

| Item | Status | Required decision | Phase |
| --- | --- | --- | --- |
| FZ-01 | SPECIFIED_NOT_CERTIFIED | Pin each typed producer/definition/config/reference and causal availability; resolve all chosen alias/caller paths | BEFORE_EQUATION_FREEZE |
| FZ-02 | PENDING | Approve full-N-TR engine readiness/profile and explicit producer binding distinct from FM-074; determine whether existing identity is sufficient | BEFORE_EQUATION_FREEZE |
| FZ-03 | PENDING | Accept reset applicability, lifecycle separation, same-bar priority and terminal-reason ownership | BEFORE_EQUATION_FREEZE |
| FZ-04 | PENDING | Publish complete component/validity record and every symbolic policy owner through canonical injection; remove missing-component defaults and unreachable literal overrides in later implementation | BEFORE_EQUATION_FREEZE |
| FZ-05 | PENDING | Freeze original rule, wick rule and wick-plus-model as one research trial family with chronology and multiplicity rules | BEFORE_RESEARCH_IMPLEMENTATION |
| FZ-06 | PENDING_DEFERRED_USER_DISCUSSION | Define final metric including profitable zone ratio, bounds, constraints and budgets after remaining reviews | GPU_FINAL_PHASE_ONLY |
| FZ-07 | ON_HOLD_BY_USER | Implement only after equation finalization; no automatic authorization from documentation or example checks | AFTER_EQUATION_FINALIZATION |

[Machine-readable checklist](fm_equation_finalization_checklist.csv) keeps equation freeze, later implementation and final GPU selection distinct. This draft does not certify global semantic mapping.
