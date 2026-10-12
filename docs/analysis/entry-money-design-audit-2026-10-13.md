# State → entry → stop → targets → money: design audit
Date: 2026-10-13. Scope: design discussion, source inspection and arithmetic verification.

This audit reads **D:/Tradelatest**, including its uncommitted source, active production config and all six HtmlArtifacts pages. Exact source hashes and numerical outputs are in the companion provenance JSON. This source is different from the isolated July replay snapshot. The earlier zero-entry screenshot review does not exercise trade pricing, fills or costs and cannot certify this chain.

## 1. Checkable claims, checked against source

CONFIRMED means the stated behavior exists in the inspected source. REFUTED means the proposed expression does not describe that source; it can still be a proposed change.

| # | Proposed claim | Result | Primary evidence / correction |
|---|---|---|---|
| 1 | Account HTML provides actual live balance/account costs | REFUTED | accountmonitor.html explicitly calls itself a static reference. It supplies declared settings and producer/consumer descriptions; balance and prices are runtime inputs. |
| 2 | Entry is the retest close | CONFIRMED, with timing gap | ExecutionEngine.build_trade reads state.retest_candle.close. approval_bar_legacy builds only after subsequent soft confirmation. Signal price time and opening time differ. |
| 3 | Stop is a state-dependent unspecified mapping | Incomplete | stop_price uses the stored displacement candle extreme by default, plus/minus 0.2 × current absolute ATR. sweep_extreme is an alternative anchor. |
| 4 | TP1/TP2 use the journal's effective risk distance | REFUTED | build_trade computes targets from raw entry/raw stop first. TradeJournal retains those prices after applying fills/stop reflooring. |
| 5 | Structural TP2 only needs to be on the profitable side | REFUTED | It must also be at least one raw risk distance away. Active target_policy is fixed_r. |
| 6 | Lot sizing uses 1% of account capital, with compounding | CONFIRMED for CapitalCurve | current_risk_amount and position_size use current capital × 0.01, then the shared sizing bridge. |
| 7 | ₹10,000 allocation drives executable lots | REFUTED for this backtest path | Allocation/sizing_mode keys are declared, but CapitalCurve does not consume them. A search of src found no per_trade_investment/fixed_investment/sizing_mode consumers. |
| 8 | Below-minimum lots reject the whole backtest trade | REFUTED as an end-to-end claim | size_trade_lots returns rejection; CapitalCurve converts it to 0.0. TradeJournal still creates the record. There is no zero-size rejection at the inspected journal-open call. Live Ultron rejects it. |
| 9 | Spread always reduces P&L | REFUTED | Journal entry adds half-spread and exit subtracts half-spread for BOTH directions. This charges LONG and credits SHORT. Original assignment nodes were executed to verify the algebra. |
| 10 | P&L can use one arbitrary exit price | Incomplete | After TP1, the backtest uses a weighted exit for the banked partial and runner. Active partial fraction is 0.5. |
| 11 | Displacement requires FM-069 and CHoCH, with matching FM-058/083 signs | REFUTED for HTF-range founding | Resolver's founding funnel returns DISPLACEMENT before YAML predicates. Direction comes from stored sweep memory; upper sweep sign +1 implies SHORT, not LONG. LINK-001 CHoCH is a separate predicate/dwell switch. |
| 12 | Pipeline bars-since-sweep is the engine sweep age | REFUTED | The engine measures age from its own stored range-sweep event; pipeline swing events have a different founding reference. |
| 13 | Retest geometry is a min/max band on FM-021 | REFUTED | Shared evaluate_retest_geometry measures distance from the frozen swept range edge and uses an adaptive range/ATR ceiling. FM-021 is EMA-distance arithmetic. |
| 14 | Missing score passes execution | REFUTED | Resolver EXECUTION fails closed without score/risk_score/crt_structure_rule_score. Engine uses its own approval_with_soft_conf path. |
| 15 | Parent C3 uses the current candle's new sweep direction/price | REFUTED | ParentCRTTrack tests the current closed candle against the stored C2 sweep direction and extreme. |
| 16 | Parent bias only exists in C3 | CONFIRMED | ParentCRTTrack.bias returns the stored sweep direction only during DISTRIBUTION_C3. |
| 17 | Live and backtest use identical entry/stop geometry | REFUTED | Live planner has intent-dependent LIMIT/MARKET entries; live CRT levels use supplied current high/low, whereas backtest stop uses stored displacement high/low. |
| 18 | Live TP1 geometry always passes its risk gate | REFUTED as a nominal rule | Ultron min_rr_ratio=1.5 is checked against TP1 economic RR; pullback 0.8R, liquidity-sweep 1.2R and reversal 1R are below that floor before rounding. Backtest does not call this UltronRiskGate. |
| 19 | Every canonical feature name fixes one FM identity | REFUTED on this source epoch | sweep_semantics=e01_lifecycle selects FM-090..095; signed_retrace selects FM-096. The pasted legacy FM bindings cannot be assumed for current vector slots. |

## 2. Reachable source map and HTML coverage

The links below point to the inspected shared source, not the older copies in the isolated report checkout.

| Responsibility | Reachable source | Location inspected |
|---|---|---|
| Active settings | [production config](D:/Tradelatest/configs/production/v2_htfcrt_2026_08.json) | setup, params, CRT, parent_crt, backtest, capital_management, instrument_specs |
| Config construction/precedence | [production loader](D:/Tradelatest/src/config_layer/production_config.py) | load_prod_config_from_registry: CRT defaults → tuned params → instrument overrides |
| State admission and trade geometry | [CRT engine](D:/Tradelatest/src/config_layer/crt_engine_v2.py) | StateMachine; stop_price; build_trade; _derive_trade_intent; process_candle |
| Resolver founding/dwell | [resolver](D:/Tradelatest/src/features/crt_state_resolver.py) | _resolve_from_features; _displacement_entry_allowed; _retest_entry_allowed; _continuous_gates_pass |
| Shared retest rule | [retest geometry](D:/Tradelatest/src/config_layer/retest_geometry.py) | evaluate_retest_geometry |
| Parent progression | [parent track](D:/Tradelatest/src/config_layer/parent_crt.py) | on_parent_close; stored ParentSweepEvent; bias |
| Fills, sizing, exits, capital | [backtest](D:/Tradelatest/src/runtime/backtest_v2.py) | TradeJournal; CapitalCurve; SlippageModel; _resolve_exit |
| INR → broker lots | [shared sizing](D:/Tradelatest/src/core/position_sizing.py) | size_trade_lots; floor_to_lot_step; usd_quote_pnl_inr |
| Live entry | [planner](D:/Tradelatest/src/config_layer/execution_planner.py) | _compute_entry; separate intent classifier |
| Live levels/order plumbing | [live hook](D:/Tradelatest/src/runtime/live_engine_hook.py) | CRT levels, lot hint, Ultron-approved size |
| Live risk admission | [Ultron](D:/Tradelatest/src/core/ultron_risk_gate.py) | allowed_risk; risk capital; lots; hint ceiling |

All six HTML files were inspected:

- [accountmonitor.html](D:/Tradelatest/HtmlArtifacts/accountmonitor.html): static account/execution reference. Its seven source/config hrefs wrongly resolve under HtmlArtifacts/src or HtmlArtifacts/configs. They need ../ prefixes. The links above reach the actual files.
- [crt_state_arch.html](D:/Tradelatest/HtmlArtifacts/crt_state_arch.html): engine state/consumer map. Allowed edges do not prove that a specific branch is reachable or that it opens an order.
- [crt_resolver_arch.html](D:/Tradelatest/HtmlArtifacts/crt_resolver_arch.html): useful separation of predicates and funnels, but its predicate table needs founding-versus-dwell and LINK-001 qualification.
- [parent_crt_track_arch.html](D:/Tradelatest/HtmlArtifacts/parent_crt_track_arch.html): separate closed-parent track and bias handoff; retain stored C2 memory in equations.
- [canonical_feature_atlas.html](D:/Tradelatest/HtmlArtifacts/canonical_feature_atlas.html): imported schema snapshot/prototype. It explicitly says no row is a complete formula contract; “live schema” text is not evidence of live fetching.
- [fm_id_values.html](D:/Tradelatest/HtmlArtifacts/fm_id_values.html): formula reference; effective feature identity must additionally name the selected config semantics.

Semantic grounding returned MKT-E04 **GROUNDED**, ACCEPTED: “A directional impulse away from the side of a specific prior sweep.” Its rule references the specific sweep extreme; registered divergences were empty. Direct code inspection nevertheless finds the resolver's missing extreme-clearance test. feature_pipeline:retest_depth returned **UNKNOWN**, explicitly unmapped with retest semantics PROPOSED. Its arithmetic can be described; its trading meaning must not be treated as accepted.

## 3. Account and cost settings

These are repository declarations, not a broker account statement, current exchange-rate quote or fresh broker-spec measurement.

| Setting | Declared value | Meaning/reachability |
|---|---:|---|
| Backtest starting capital | ₹100,000 | CapitalCurve initial/current capital |
| Backtest loss budget | 0.01 of capital | 1%; current capital when compounding=true |
| Per-trade investment/allocation | ₹10,000 | Declared separately; does not drive CapitalCurve sizing |
| Capital-management risk ceilings | 0.25; ₹25,000 | Separate declarations; not the backtest 1% sizing input |
| Live requested risk / Ultron per-trade cap | 1.0% / 1.0% | Both percent-number representation, divided by 100 |
| Live portfolio cap / daily loss cap / count cap | 5% / 3% / 10 trades | Ultron admission settings |
| USD/INR conversion | 84.0 | Configured conversion factor |
| XAUUSD contract | 100 units per lot | Declared XAUUSD sizing spec |
| Lot step / minimum / maximum | 0.01 / 0.01 / 10 | Declared; config itself flags step as not broker-measured |
| SL anchor/buffer | displacement / 0.2 ATR | Stored displacement candle extreme; current ATR |
| TP1 by intent | breakout 1.5R; pullback 0.8R; liquidity sweep 1.2R; reversal 1R | Risk multiples despite atr_multiplier names |
| TP2 / target policy | 2R / fixed_r | Structural opposite-boundary TP2 is inactive |
| Partial exit | 50% at TP1 | Remaining stop moves halfway from raw entry to TP1 |
| Backtest spread | 0.0002 × bar close | Full spread 0.02%, i.e. 2 basis points |
| Backtest slippage | uniform(0, 0.1 × ATR) on entry and exit | Adverse directional slip; enabled; seed 42 |
| Ultron spread/slippage/min-stop tax inputs | 0 / 0 / 0 | Different cost path; declared pip_size=0.0001 |
| Commission/swap deductions in inspected backtest journal | None | Not explicit terms in its capital update; calibrated research-cost comments do not activate charges here |

At a hypothetical price 4,000, the configured full spread is $0.80 per unit. At 0.02 lots, contract 100 and conversion 84, that is ₹134.40 per round trip if entry/exit spreads are equal. The current SHORT journal credits that amount before directional slippage rather than charging it.

## 4. Exact mathematical chain from current code

### State and memory

Let x_t be the newly closed bar, M the stored range/sweep/displacement/parent memory, and S^-_t / S^+_t the state before/after processing that bar. The correct abstraction is a recurrence:

(S^+_t, M^+_t, events_t) = T(S^-_t, M^-_t, x_t, config).

Reset, gap, expiry, shadow-resume and active-trade processing have precedence. A local transition condition below is conditional on reaching that branch; it is not an unconditional whole-machine iff.

For the normal engine SWEEP→DISPLACEMENT branch, with stored sweep direction d∈{+1,-1}, stored extreme W, age a and absolute ATR A:

G_engine =
[d(close-open)>0] [d(close-W)>0] [a≤20]
[|close-open|≥1.2A] [bodyRatio≥0.65] [(high-low)≥1.0A].

The current resolver founding funnel checks direction, age and size but omits [d(close-W)>0]. FM-069 and CHoCH predicates are not added to this early-return path. Neither a fresh pipeline sweep sign nor its age is a substitute for stored episode memory.

For normal EXPANSION→RETEST, let frozen range [L,H] and displacement candle range D:

z = close-L for LONG, H-close for SHORT;
0.1A ≤ z ≤ max(0.15(H-L), 0.3A);
D/A ≤ 2.0 when displacement range/ATR are available.

The shared helper explicitly skips the strength test when its inputs are unavailable. Resolver shadow resume can therefore differ. The helper also defines ATR≤0 fallback arithmetic; the normal positive-ATR equations above do not replace those edge cases.

For parent C2→C3, use the stored C2 event (d₂,W₂), not a newly calculated sweep on C3:

Impulse_t = [d₂(close_t-open_t)>0] [d₂(close_t-W₂)>0].

C1 rolls on a nonsweep; C2 either confirms on the next closed parent candle or resets; C3 resets on the next parent close. Bias=d₂ only while C3 is active. H4 parent_crt is enabled; its objective gate is disabled. An absent parent bias permits either direction; a present bias must match.

### Admission, signal entry and raw levels

Let r be the retest bar and q>r the bar where legacy soft confirmation finally approves. Extra gates include score/confirmation, range-position, parent bias, objective when enabled, session, shadow restrictions, valid build geometry and the backtest fusion gate. A RETEST label alone is insufficient.

Current legacy signal entry: E₀ = close_r, although opening is recorded at q.
Current ATR for stop construction: A_q.
Default raw stop:

S₀ = low_displacement - 0.2A_q for LONG;
S₀ = high_displacement + 0.2A_q for SHORT.

Require d(E₀-S₀)>0. Let R₀=|E₀-S₀|.

TP1 = E₀ + d m₁ R₀;
TP2 = E₀ + d·2 R₀.

m₁ is selected by the engine's ordered intent classifier: liquidity sweep first; then signed displacement retrace in [0.3,0.7] with recent sweep and direction-aligned momentum; then breakout; then reversal. A 1R generic TP1 setting does not override these intent multipliers.

For structural_tp2, TP2=B_opposite and d(B_opposite-E₀)≥R₀>0. That policy is not active.

### Journal entry, recorded stop and lots

Let u_e≥0 be entry-slip magnitude and h_e≥0 entry half-spread.

**Current code:** E_f = E₀ + d u_e + h_e.

Recorded journal stop:

S_j = E_f - d·0.2A_q, if A_q>0 and |E_f-S₀|<0.2A_q;
S_j = S₀, otherwise.

R_j=|E_f-S_j|. For valid-side stops and positive ATR this distance is max(|E_f-S₀|,0.2A_q), not max(|E₀-S₀|,0.2A_q).

The journal's adjusted stop is stored in TradeRecord. It does not update the active engine Trade.sl_price. Engine trigger checks and raw exit resolution therefore still use the engine stop, including later trail changes. TP1/TP2 are retained from the raw build, not recomputed from R_j.

B = 0.01 × (current capital if compounding, otherwise initial capital).
L_raw = B/(R_j C F).
L_floor = ΔL floor(L_raw/ΔL).
L = min(L_floor,L_max), if L_floor≥L_min; otherwise sizing helper rejects.

Do not clamp a subminimum order upward. In this backtest caller a helper rejection currently becomes size 0.0 rather than a journal-open rejection. Nominal recorded stop exposure is L R_j C F; actual trigger/fill loss can differ.

### Exit, costs and capital

After a banked TP1 fraction f=0.5, raw equivalent exit is:

X₀ = f TP1 +(1-f) X_runner.

Before TP1, X₀ is the selected full exit. The engine's runner stop after TP1 is E₀+0.5(TP1-E₀), not plain breakeven. The journal applies one aggregate exit fill to the equivalent exit; it does not independently price costs on both partial legs.

Let u_x≥0 be exit-slip magnitude and h_x≥0 exit half-spread.

**Current code:** X_f = X₀ - d u_x - h_x.

Thus the exact journal money equation is:

P_current = C L F { d(X₀-E₀) -u_e-u_x -d(h_e+h_x) };
K_after = K_before + P_current.

This exposes the SHORT spread credit algebraically. There are no additional commission or swap subtractions in the inspected journal update.

A proposed directionally adverse fill rule would instead use E_f=E₀+d(u_e+h_e) and X_f=X₀-d(u_x+h_x), giving:

P_proposed = C L F { d(X₀-E₀)-u_e-u_x-h_e-h_x } - commission_INR - swap_INR.

That is a proposed correction, not the equation currently implemented. Do not subtract spread/slip again if already embedded in fill prices.

### Live path differences

Live entry is piecewise: PULLBACK uses fast EMA for LONG / slow EMA for SHORT; LIQ_SWEEP uses low+0.1A for LONG / high-0.1A for SHORT; other intents use close. These are order-request prices, not proof of fills.

Live CRT stop uses supplied current low/high with 0.2A buffer, not the engine's stored displacement candle. Live budget is balance_INR × min(requested_percent,cap_percent)/100, then shared sizing. A valid hint can only reduce the floored approved lots; absent hint leaves approved size unchanged. Live intent definitions also differ: planner pullback uses EMA retest_depth and positive momentum, whereas engine uses signed displacement retrace and direction-aligned momentum.

## 5. Numerical grounding

Executed the original shared sizing functions, extracted without module-import side effects. For hypothetical stop distance 5, C=100, F=84 and step=0.01:

| Account/rule | Budget INR | Lots | Nominal stop exposure INR |
|---|---:|---:|---:|
| ₹100,000 account, current 1% rule | 1,000 | 0.02 | 840 |
| ₹10,000 allocation × proposed 30% | 3,000 | 0.07 | 2,940 |
| ₹1,000,000 account × 1% | 10,000 | 0.23 | 9,660 |
| ₹100,000 allocation × proposed 30% | 30,000 | 0.71 | 29,820 |
| Below broker minimum example | 100 | rejected by helper | — |

Your scenario arithmetic is correct before costs. It does not establish that the current engine selects those budgets, that ₹10,000 is sufficient broker margin, or that 30% is a configured loss limit.

Original journal assignment nodes were also executed with flat raw price 4,000, entry slip 0.2, exit slip 0.3, and half-spread 0.4 each side. Net movement: LONG=-1.30; SHORT=+0.30. A directionally adverse spread model would give -1.30 for both.

## 6. Decisions to lock before migration

1. Define allocation explicitly: notional, margin reservation, or loss-budget basis. Keep account capital, allocated capital and allowed loss separate.
2. Choose whether B is the existing 1% account rule or the proposed 30% allocation rule. If multiple limits apply, name the binding minimum and its units. Do not silently activate either from a narrative example.
3. Fix a causal entry contract: retest-close resting fill with subsequent candles walked, or approval-time entry at an executable price. Current legacy uses an earlier price after later approval.
4. Give engine triggers, sizing, journal and targets one consistent filled-entry/stop contract. Decide whether targets stay at structural/raw prices or preserve R after fills; expose both bases.
5. Resolve SHORT spread sign, commission/swap policy, partial-leg costs and exit slippage allowance. Risk sizing from stop distance alone does not guarantee an all-cost loss budget.
6. Reject zero-size trades consistently and add margin/free-balance admission if allocation is intended as a margin cap. Broker leverage and measured volume step are not supplied by these HTML settings.
7. Resolve the live TP1 RR-floor conflict: Ultron checks a 1.5 minimum against nominal intent targets of 0.8R, 1R or 1.2R. This admission rule is separate from the backtest.
8. For each sequential candle preserve: range identity/bounds, stored sweep side/extreme/age, displacement, expansion, retest, parent state, each gate result, entry/reference time, actual fill, stop trigger versus journal stop, targets, lots, costs and final outcome. This is the review unit that links chart narration to trade economics.
9. Require nonempty LONG and SHORT trade examples, plus build rejection, minimum-size rejection, TP1/runner stop and TP2 cases. A zero-entry chart or state-label agreement cannot verify money-path parity.

No trading code, active settings or existing HTML files were changed by this audit. The documentation checks validate the report integration; they do not certify trade correctness or profitability.


## 7. Two account options, minimum 1.5R and strategy design

Added 2026-10-13 in response to the user's request to calculate both account options and connect entry/stop choices to profitability.

### What is fixed and what is a hypothesis

- Option A: account K=₹1,000,000, allocation I=₹100,000.
- Option B: account K=₹100,000, allocation I=₹10,000.
- The user explicitly supplied 30%-of-allocation SL risk for Option B. For comparison, Option A below also assumes 30%; the existing 1%-of-account alternative is calculated separately. This is an assumption, not a production change.
- Minimum planned reward/loss ratio m=1.5 is the requested design constraint. Evaluate both gross and net; do not label a 1.5 gross target as 1.5 net.
- Illustration: LONG reference entry E=4,000, structurally selected stop S=3,995, distance R=5, contract C=100, conversion F=84, step/min=0.01, max=10.
- These are hypothetical prices. They are not an entry recommendation or an observed profitable setup.
- Allocation is initially treated as the basis for a loss budget. Notional and margin feasibility are separate checks.
- Production sizing still uses its existing account-risk path. No claim that this appendix changes it.

### 7.1 What 1.5R recovers

Risk budget B=0.30I gives planned gross profit mB=0.45I at a full 1.5R exit before lot rounding/costs.

Therefore 1.5R means 150% of the amount risked, or 45% of the allocation when 30% of allocation is risked. It does not mean 150% of allocation, nor recovery of an already-lost entire allocation.

If “investment comes back” means:
- Recover one previous equal stop loss: one 1.5R winner exceeds one 1R loser by 0.5R before costs, provided both use the same money risk basis.
- Earn profit equal to the whole allocation: without costs/rounding the required multiple is I/B=1/0.30=3.3333R. Using the actual floored lots in the illustration, the multiples are about 3.3535R for A and 3.4014R for B.
- Release reserved margin: margin release and trading P&L are different account movements; profit does not need to equal reserved margin for the broker to release margin when a position closes. Broker margin terms still need verification.

Gross-only full-exit illustration:

| Account option | Capital | Allocation | 30% budget | Lots | Stop loss | 1.5R profit | Profit / allocation |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | ₹1,000,000 | ₹100,000 | ₹30,000 | 0.71 | ₹29,820 | ₹44,730 | 44.73% |
| B | ₹100,000 | ₹10,000 | ₹3,000 | 0.07 | ₹2,940 | ₹4,410 | 44.10% |

For the existing 1%-of-account alternative, A has ₹10,000 budget, 0.23 lots, ₹9,660 gross loss and ₹14,490 gross target profit; B has ₹1,000 budget, 0.02 lots, ₹840 gross loss and ₹1,260 gross target profit.

### 7.2 Link actual loss allowance, size and target

Let d=+1 for LONG, -1 for SHORT, R=d(E-S)>0, Q=d(T-E)>0, and V=CFL (INR earned/lost per unit of quoted price movement at L lots).

Let K_loss and K_win be total execution/fee costs for their respective full-trade outcomes, counted exactly once. Then:

Loss_net = VR + K_loss;
Profit_net = VQ - K_win;
RR_net = (VQ-K_win)/(VR+K_loss).

Required target for minimum net ratio m:

Q ≥ mR + (mK_loss + K_win)/V;
T = E + dQ.

The stop comes from the chosen structural invalidation rule. Position size is then reduced to fit the money budget; do not move a stop closer merely to manufacture 1.5R. This ordering is consistent with [CME's position-sizing guidance](https://www.cmegroup.com/education/courses/trade-and-risk-management/proper-position-size).

If costs can be expressed as price-unit allowances c_loss and c_win per unit held (K_loss=Vc_loss; K_win=Vc_win):

L_raw = B / [CF(R+c_loss)];
Q_min = m(R+c_loss)+c_win.

Floor L_raw to the existing broker step, cap at lot_max, reject below lot_min. Also cap by available margin if that constraint is supplied. The existing shared sizing helper can evaluate this design arithmetic with effective distance R+c_loss; the production caller does not currently add this cost allowance.

This is a planning model. If E is already a filled entry or T/S are already filled exits, exclude the costs already embedded in those prices. Fixed per-order charges or nonlinear fees need their actual money-cost functions rather than this linear shortcut.

A stop is an execution trigger rather than a guaranteed exact fill; the [SEC order bulletin](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-15) documents that distinction for stock orders. Actual broker XAUUSD fill rules need instrument-specific verification; this source does not establish them.

### 7.3 Costs change both account calculations

For a transparent illustration using the repository declarations:
- Fixed reference price 4,000 gives full spread 0.0002×4,000=0.80.
- Assume ATR=10 at both entry and exit.
- Uniform slippage from 0 to 0.1ATR has mean 0.50 per side.
- Mean planning round-trip cost c=0.80+0.50+0.50=1.80 price units.
- Commission/swap are set to zero only for this illustration because no verified broker charges were supplied.
- This uses directionally adverse spread for both directions, not the current SHORT spread-credit defect.
- The constant-spread, constant-ATR assumption is an illustration, not an exact historical cost simulation.

With R=5 and m=1.5:

Q_min = 1.5(5+1.8)+1.8 = 12.
For a LONG at 4,000, stop=3,995 and target=4,012.
For the symmetric SHORT, entry=4,000, stop=4,005 and target=3,988.

| Option / budget policy | Loss budget | Cost-aware lots | Net stop loss under this allowance | Net full-target profit | Net RR |
|---|---:|---:|---:|---:|---:|
| A, 30% allocation | ₹30,000 | 0.52 | ₹29,702.40 | ₹44,553.60 | 1.5 |
| B, 30% allocation | ₹3,000 | 0.05 | ₹2,856.00 | ₹4,284.00 | 1.5 |
| A, existing 1% account | ₹10,000 | 0.17 | ₹9,710.40 | ₹14,565.60 | 1.5 |
| B, existing 1% account | ₹1,000 | 0.01 | ₹571.20 | ₹856.80 | 1.5 |

The mean allowance is not a maximum-loss guarantee. Under the same fixed ATR/spread example, using each configured slippage bound instead of the mean gives c=0.80+1+1=2.80 and Q_min=14.50. Allocation-risk lots become A=0.45 / B=0.04, with planned losses ₹29,484 / ₹2,620.80 and full-target profits ₹44,226 / ₹3,931.20. This is only a bound inside the stated constant-ATR simulation, not a bound on real gap losses.

Keeping the gross-only 0.07 lots and $7.50 target while adding mean cost 1.80 instead would produce net loss ₹3,998.40 and target profit ₹3,351.60: net RR≈0.8382 and loss above the ₹3,000 budget. That is why adding a nominal 1.5R target alone does not solve the account linkage.

### 7.4 Entry timing as a price boundary

For a fixed structural target T, stop S, cost allowances c_loss/c_win and minimum m:

(1+m)dE ≤ dT + mdS -c_win -mc_loss.

For LONG:
E ≤ [T+mS-c_win-mc_loss]/(1+m).

For SHORT:
E ≥ [T+mS+c_win+mc_loss]/(1+m).

Assume a LONG stop at 3,995, target at 4,010, and c_loss=c_win=1.80. Minimum net 1.5R requires E≤3,999.20. Without costs it permits E≤4,001.

| Hypothetical entry | Gross RR | Net RR with cost 1.80 | Pass minimum net 1.5? |
|---|---:|---:|---|
| 3,998 | 4.000 | 2.125 | Yes |
| 4,000 | 2.000 | 1.206 | No |
| 4,002 | 1.143 | 0.705 | No |
| 4,005 | 0.500 | 0.271 | No |

The symmetric SHORT stop 4,005 / target 3,990 requires E≥4,000.80. Exact rational arithmetic verifies both boundaries.

This calculates a geometry/cost admission boundary. It does not establish which bar is the most profitable entry: earlier entry can fail confirmation more often, and a better-priced limit order may never fill. Actual timing must use the first executable price after the signal becomes available; never approve later and assign an earlier candle's close as a fill.

### 7.5 Is the stop cutting off a valid strategy?

Predeclare two stop hypotheses and compare them on the SAME signal episodes:
1. Stored displacement extreme ±0.2ATR.
2. Stored sweep extreme ±0.2ATR.

Use the ATR available when the order is planned, record it, and distinguish initial fixed stop from the later runner trail. Neither hypothesis is established as the correct semantic invalidation solely by its historical profit.

For each entry/stop candidate, record:
- Signal available_at, actual order/fill time, structural target and invalidation.
- Whether target or stop occurs first; unfilled orders and expiries.
- Maximum adverse/favourable excursion before expiry, in both price and money units.
- Whether a stopped episode subsequently reaches its original target within the SAME predeclared horizon. Treat this as a diagnosis of stop/entry interaction, not permission to erase the stop loss.
- Actual loss versus budget; net P&L; total costs; margin usage; drawdown and trade count.

A concrete exploratory comparison is 3 causal entry rules × 2 stop anchors = 6 candidates: displacement-confirmation entry, retest-confirmation entry and soft-approval entry, each at an executable quote after the relevant close. Keep the market signals, cost convention, account rules and chronological dataset fixed. Report all candidates, then validate a selected candidate on an untouched later period. This appendix does not claim that comparison has run or that any candidate is profitable.

### 7.6 Profitability requires outcomes, not RR alone

For net average winner W and net average loser D:

Expectancy = pW -(1-p)D;
positive expectancy requires p > D/(W+D).

For exact 1.5R NET winners and 1R NET losers with no other outcomes, break-even is 40% wins. For a gross $7.50 winner / $5 loser and cost $1.80 on either outcome, net winner=$5.70, net loser=$6.80, so break-even rises to 6.8/(5.7+6.8)=54.4%. These thresholds are algebra, not measured win rates.

A shorter stop may improve the displayed RR while increasing stop frequency. A later entry may improve confirmation while reducing the available reward. Compare the combined net expectancy and account path.

### 7.7 Partial exits change what minimum 1.5R means

With 50% taken at TP1=1.5R:
- Banked full-position profit at TP1 is 0.75R.
- If the runner reaches TP2=2R, total gross profit is 0.5×1.5+0.5×2=1.75R.
- If the runner stops at the current halfway-to-TP1 trail (0.75R), total gross profit is 0.5×1.5+0.5×0.75=1.125R.

Thus a minimum TP1 label of 1.5R is not a minimum realised whole-position return of 1.5R.

With the mean-cost example c/R=0.36 and TP1=1.5R, a full TP1+TP2 outcome needs TP2≥3.3R to provide whole-trade net RR≥1.5. This does not make the earlier runner-stop outcome meet that minimum. Report planned target RR, banked profit and realised whole-trade RR separately.

### 7.8 Allocation, margin and notional feasibility

At price 4,000, the gross-only Option B size 0.07 lots has notional:
4,000×100×0.07×84=₹2,352,000.

If allocation ₹10,000 is a strict NOTIONAL cap, raw capacity is only ₹10,000/(4,000×100×84)=0.0002976 lots, below the declared 0.01 minimum. Both account options fail a strict notional cap at the illustrative price (A allows only 0.002976 lots). The 30%-allocation risk examples therefore do not fit that interpretation.

If allocation is instead a margin budget with hypothetical leverage λ:
L_margin = Iλ/(ECF).

Option B's 0.07 lots would require λ≥235.2; Option A's 0.71 lots requires λ≥238.56 under this simple linear margin model. The mean-cost sizes 0.05/0.52 require λ≥168/174.72 respectively. These are required ratios from the illustration, not claims about the broker's offered leverage. Tiered margin, free margin and equity constraints need broker inputs.

Design conclusion: account option, loss-budget basis, net RR basis, structural stop, causal entry, cost allowance and margin cap must travel together as one candidate record. The calculations are now explicit; historical profitability and broker feasibility remain to be established.
