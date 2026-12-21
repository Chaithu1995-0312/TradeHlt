# Target State Equation — CRT M15 walk under the FundedNext account

**Status:** PROPOSED target, 2026-11-11 (user: "fix defects in equation level ... target state equation ... goal is to crack FundedNext norms for ROI").
**Current state:** `docs/architecture/execution_state_equation.md` (what the code does today; monitored by the Equation Monitor page).
**Authority:** None. A target row changes no code and no config. Each row moves to the code only through its own approved change, on a new version (no flags; user rule 2026-11-08). CORRECTED 2026-11-14: this line said `ACTIVE_VERSION` stays `v2_htfcrt_2026_08`; the user switched it on 2026-11-12 to `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11`, the target line below, so every ON VERSION row is now live and the current document's cards were re-pointed to that version on 2026-11-14.

**UPDATED 2026-11-25 (user: "Update it"):** Cards 0, 8 and 10 now describe account **D** (FundedNext Stellar 2-Step 6K, not purchased), the active account since 2026-11-16. Rows that said account C are marked CORRECTED or "Account C record"; the earlier text is also in git at `155a9372`. No code, config, row key or row status changed. Later on 2026-11-25 `docs/architecture/execution_state_equation.md` was moved to D as well and its line citations repointed; `Written against` hashes were then re-recorded for the current rows that changed: 24 differ only in cited line numbers, and C8a.3, C8a.4 and C8a.5 also in the account letter and wording.

## How to read this

Every row has a **key** that names a row of the current document (`C7.2` = Card 7, row 2; `C8a.3` = Card 8, first table, row 3; key scheme in `tools/equation_monitor/rows.py`). New rows that exist only in the target have new keys (`C8d.*`, `C10.*`, `W.*`).

`Written against` is the hash of the current row's text when the target row was written. The Target State Equation page recomputes it from the current document on every build: a mismatch means the current row changed since, and the target row must be re-checked. That is the audit link between the two pages.

| Status | Meaning |
|---|---|
| KEEP | The current equation is the target. |
| ON VERSION | The target is built and, since 2026-11-12, live on the active version (the status name is kept so the status history stays readable). First built in `v2_htfcrt_throughput_tau55_sess59_wick_2026_11` or in a version built on top of it: `..._wick_firm_2026_11` (C0, C8d rows) or `..._wick_firm_balance_2026_11` (C8a.5). |
| DONE | The target is in the code or contract for every version (no config change), or the decision is written down and needs no code. |
| CONTRACT | The target is fixed by an accepted concept contract, a FundedNext rule or a recorded finding. Building it needs only the user's go-ahead. |
| REGISTER | The equation stays; it needs a registry identity (EQC-02/03/04/08). No behaviour change. (None left: all six done 2026-11-11, three new ids SP-015/016/017 and three bound to EPIC-85 ids. The EPIC-85 entries carry stale source hashes and still need their 85.1/85.2 re-port against today's code.) |
| DECISION | The target needs a choice from the user. |
| DOC | The current document describes the wrong account or value; a text fix. (None left: C8a.3 fixed 2026-11-11.) |

Target line: `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11`, the active version since 2026-11-12 (2026-11-11: account C's minimum target judged before tax, C8a.5) on top of `v2_htfcrt_throughput_tau55_sess59_wick_firm_2026_11` (the wick version plus FundedNext's rules declared on account C) on top of `v2_htfcrt_throughput_tau55_sess59_wick_2026_11` (sweep and displacement spared by the HTF flip, sweep age 40, retrace reset 0.786, extension reset 2.618, decision threshold fixed 0.55, sessions end at :59, stop past the sweep wick, TP2 = 2R). Values below are that version's unless a row says otherwise. Account C was the active account when this line was built; the same version name now selects account D (`capital_management.active_account`, user 2026-11-16).

## Card 0 — The goal: pass FundedNext Stellar 2-Step on account D and reach a payout

Account D: $6,000 initial balance, two phases, then the funded stage (C0.6). The active config's `accounts.D.firm_rules` holds phase 1; the later stages are in `configs/research/accounts/account_d_stellar_2step_6k.json`. CORRECTED 2026-11-25: this card was "pass the FundedNext Free Trial on account C" (rules read 2026-11-02, 2026-11-09 and 2026-11-11); the trial ended 2026-11-14.

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C0.1 | **Pass a phase** at the first moment `balance − 6000 ≥ T` (closed results only; floating profit does not count) with `trading_days ≥ 5`; phase 1 `T = 480`, phase 2 `T = 300`. FundedNext sets no time limit; the config holds `period_calendar_days = 365` as a stand-in, and the code ends a trial 365 days after its first trade | Account D (user 2026-11-16). Stellar 2-Step rules re-read 2026-11-23, as recorded in the account's `_source` (not re-read 2026-11-25): EAs allowed below $50,000; Quick Strike, profit from trades closed within 30 seconds must stay below 30% of total profit (warning at 20%), not modelled in `core.firm_rules`; no consistency rule found in the articles read, so its absence is UNVERIFIED. CORRECTED 2026-11-25: this row was the account C Free Trial (+$300, 3 days, 14 days). Account C record: Free Trial rules (target 5%, 3 days, 14 days). CORRECTED 2026-11-11: first written on equity; the code (`firm_rules.trial_status`) sums closed results, and C8a.5 already says FundedNext measures the target on the balance. VERIFIED at the rules level 2026-11-14: rule 6 of the Free Trial rules page reads "14 calendar days from the date of the first trade", which is what the code and the replay use. Still unread: the live account's own dates (the account page showed a fixed end date, 2026-11-14; the FundedNext account tools returned "connection expired" on 2026-11-14). Same page, same day: one trial at a time and another may be requested once it is disabled (rule 1), at most 30 open positions (rule 14), reward = a coupon for 5% off a CFD plan, valid 14 days | ON VERSION | new |
| C0.2 | **Daily breach** when `closed_today + floating ≤ −300`, with `closed_today` the day's **net** closed result (a profit earlier that day raises the room left); the day is the broker-server day | FundedNext "How can I calculate the daily loss limit": current daily loss = closed results of the day + open positions; their example: +$5,000 profit, then a $10,000 loss breaches a $5,000 limit. Account D: the same $300 (5% of $6,000). CORRECTED 2026-11-11: first written as `≤ −(300 + profit)`, which counted the day's profit twice | ON VERSION | new |
| C0.3 | **Overall breach** when `equity < 5400` at any moment (10% of the initial balance, not trailing) | FundedNext "What is the Maximum Loss Limit" (10% of initial balance). Account D: the same $600 | ON VERSION | new |
| C0.4 | No automated orders on account D | The user's choice, not a firm rule: `accounts.D.firm_rules.automated_orders_allowed = false`. FundedNext allows EAs below $50,000 (re-read 2026-11-23, recorded in the account's `_source`). CORRECTED 2026-11-25: this row read "No automated orders on account C while it is a trial", basis Free Trial rule 13 (EA ban) | ON VERSION | new |
| C0.6 | **Payout path (account D, Stellar 2-Step)**: phase 1 (+$480, 5 days) then phase 2 (+$300, 5 days), each a fresh trial on $6,000 under C0.2/C0.3; funded: cycle ends 21 days after the first funded trade, then every 14; at a cycle end `share = max(closed P/L since last payout, 0) × 0.80`; `share ≥ $20` → `paid = share × (1 − 0.035)` and the balance returns to $6,000 (assumed), else nothing is paid and the profit carries to the next cycle; a funded breach ends the path | FundedNext help article 12673935 (read 2026-11-24): minimum withdrawal crypto/card $20, below it the amount carries forward, fee up to 3.5% (taken as 3.5%); cycle = the research account record's assumed `21_days` option. Built 2026-11-24: `core.firm_rules.PayoutRules`, `payout_path` (keys in `configs/research/accounts/account_d_stellar_2step_6k.json` `phases.funded`, strict) | DONE | new |
| C0.7 | **Payout options and money (account D)**: the option is fixed at checkout. `21_days` = C0.6. `on_demand`: paid at the first close where profit since the last payout ≥ 2% × $6,000 and the best firm day < 40% of that profit, share 0.90. `three_day`: paid at the first close where at least 3 firm days each net ≥ 1% × $6,000, share 0.60. Money per purchase: `net = total paid − $59.99 (+ $59.99 back with the first paid reward)`; `expected_net_per_attempt_usd` = mean over `payout_goal` paths | Review 2026-12-20 (FN-06; FundedNext help 17255124 page dated 2026-10-02 and blog 2026-10-15). ASSUMED: the trader requests at the first eligible close; a three_day day counts at the close that lifts it to 1%; resets ($53.99) not modelled. Built 2026-12-20: `PayoutRules.option` and `from_account_record(..., option=)`, `_funded`, `payout_goal` money keys; record keys `phases.funded.payout_options`, `phases.money` | DONE (not used by any study yet) | new |

## Card 1 — SWEEP

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C1.1 | precondition: an active range exists | current | KEEP | e4af1669 |
| C1.2 | `H > h ∧ C < h` ⇒ `d = −1`, `s = H` | SP-001 | KEEP | 84c9cb55 |
| C1.3 | `L < l ∧ C > l` ⇒ `d = +1`, `s = L` | SP-001 | KEEP | 8f714976 |
| C1.4 | A bar that sweeps both sides makes **no** sweep event (no direction), instead of SHORT by check order | EQC-01; MKT-E01. Applied 2026-11-11 in `RangeDetector.detect_sweep` for every version. CORRECTED: the recommendation cited 0 such bars (C7, a different level object); on the engine's ranges Aug 7–Nov 7 2026 has one (bar 969): the live version now records 4 different events and the same 0 trades, the wick version 512 events instead of 535 and the same 3 trades; Nov 2025–May 2026 and the training period are unchanged | DONE | 261c4fce |

## Card 2 — DISPLACEMENT

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C2.1 | `d ≠ 0` | current | KEEP | 9f2f7a72 |
| C2.2 | `d·(C − O) > 0` | SP-002 | KEEP | 98ceba1a |
| C2.3 | `d·(C − s) > 0` | SP-002 (F-074) | KEEP | 1c41565d |
| C2.4 | `|C − O| ≥ 1.2·A`, registered | EQC-02. Registered 2026-11-11 as SP-015 (Card 2 rows 4–7); no code or value changed | DONE | d6dc7b34 |
| C2.5 | `t − t_s ≤ 40` (was 20), registered | throughput version (F-129); EQC-02, SP-015 | ON VERSION | 3e520aa0 |
| C2.6 | `|C − O| / (H − L) ≥ 0.65`, registered | EQC-02. Registered 2026-11-11 as SP-015 | DONE | dd026072 |
| C2.7 | Kept: `(H − L) ≥ 1.0·A`, implied by C2.4 at today's values (`|C − O| ≥ 1.2·A` ⇒ `H − L ≥ 1.2·A`); it binds again only if C2.4's multiple drops below 1.0. Registered with SP-015, which records the implication | user 2026-11-11, recommendation applied | KEEP | b5f64f85 |

## Card 3 — EXPANSION

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C3.1 | `d·(C − O) > 0 ∧ d·(C − D_C) ≥ 0.3·A` as one registered equation (rows 1–3) | EQC-03. Already registered: SP-013, distance FM-240 (EPIC-85, 2026-10-18); the current document now cites it. CORRECTED: this row assumed no id existed | DONE | a42eafbe |

## Card 4 — RETEST

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C4.1 | `depth` from the swept edge | SP-003 | KEEP | d7229f93 |
| C4.2 | `depth ≥ 0.1·A` | SP-003 | KEEP | fdb2b2d5 |
| C4.3 | `depth ≤ max(0.15·(h − l), 0.3·A)` | SP-003 | KEEP | 80e7f816 |
| C4.4 | `(D_H − D_L)/A ≤ 2.0` | SP-003 | KEEP | 5c289de4 |
| C4.5 | The rest of `try_expansion_to_retest`, extracted and registered | EQC-06. Extracted 2026-11-11 as current Card 4 row 5 (active range, `retest_reference`, the FM-096 pullback band) and registered as SP-017 | DONE | 23a9a3b1 |

## Card 5 — RESET

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C5.3 | HTF flip spares SWEEP and DISPLACEMENT (rows 4–5 still apply to DISPLACEMENT); registered | throughput version (F-129); EQC-04, registered 2026-11-11 as SP-016 | ON VERSION | c9a79b96 |
| C5.4 | `retrace = d·(D_C − C) / |D_C − s_x| > pct` (0.786 on the active version, 0.5 on `v2_htfcrt_2026_08`), `s_x` = the sweep bar's wick, strict; no sweep price → no retrace reset | Built 2026-11-11 in `config_layer.reset_geometry` (engine and resolver), TRS-03 divergence resolved. Measured with C6.5 in the current doc 14.8. Registry SP-012 (text updated, version 2) | DONE | bacb51d9 |
| C5.5 | `d·(C − s) ≥ 2.618·|D_C − s|` ⇒ RESET | throughput version; already matches TRS-03's move. SP-012, level FM-241 | ON VERSION | cfa07749 |
| C5.6 | Same-bar precedence: the reset check (HTF flip, retrace, extension, stop breach) runs before any forward step; after a reset the RANGE card still runs on the bar. A qualifying RETEST is tried before the expansion TTL expiry (a retest on the last allowed bar counts: expiry is not an invalidation, TRS-01) | EQC-07, traced 2026-11-11 in `process_candle` and `CRTConstructor.step`; the code already puts invalidations first, so nothing changed | DONE | new |

## Card 6 — APPROVAL

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C6.4 | `G` unchanged, registered | EQC-08. Already registered: FM-236 (assembly FM-237), components FM-169/168/239/170, decay FM-238 (EPIC-85, 2026-10-18); the current document now cites them. CORRECTED: this row assumed no id existed | DONE | 26244078 |
| C6.5 | `Cf` unchanged, `EMA_f`, `EMA_s` updated **once** per bar | Built 2026-11-11: the second update in the confirmation window removed; F-067 marked FIXED. `Cf` (written `C` before 2026-11-14) is FM-242 | DONE | de93f6a0 |
| C6.6 | `S = G^0.7 · Cf^0.3 ≥ 0.3`, registered | EQC-08. Already registered: FM-243 (EPIC-85, 2026-10-18). CORRECTED: this row assumed no id existed | DONE | 95169b31 |
| C6.9 | session windows end at :59, so filter and time score agree | EQC-14, decided 2026-11-09 | ON VERSION | 48dd2952 |

## Card 7 — TRADE PLAN

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C7.1 | `E` = close of the approval bar (`approval_bar_close`), a contract value; `resting_order` stays a contract value | Contract TRS-04 amended 2026-11-11 (A-12): decided and filled on the same bar close, I-6 holds; every measurement uses it. No code change | DONE | 6c0e07b1 |
| C7.2 | `SL` = LONG `low(sweep bar) − 0.2·A`, SHORT `high(sweep bar) + 0.2·A` | TRS-05 `sweep_extreme`; user 2026-11-10 | ON VERSION | 8457d919 |
| C7.3 | reject if `d·(E − SL) ≤ 0` | current | KEEP | 704ce2af |
| C7.7 | `TP2 = E + d·2·r` | user 2026-11-10 ("Fixed 2x risk"); range-edge target refused on 23 of 33 events | KEEP | f871f701 |
| C7.8 | `Trade.risk_pct` = the account's stop budget as a fraction of capital (one meaning, 1.5% on account D, as it was on C), recorded only; risk is sized in Card 8 | Re-checked 2026-11-11: the 0.005/0.015 literals were already removed (d0527f32), so EQC-09 is closed with no code change; the current doc's Card 7 note was stale. CORRECTED target: keeping the field is fine now that it has one meaning | DONE | new |

## Card 8 — ACCOUNT D and FundedNext limits

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C8a.3 | `K = $6,000` (₹504,000); `SL_max = 1.5% × K = $90` **all-in** (stop distance plus round-trip cost) | active account D (user 2026-11-16; D's own limits equal C's, confirmed by the user "same"). CORRECTED 2026-11-25: read "active account C (user 2026-11-02)"; the current-state document's row was moved to D the same day. Account C record: fixed 2026-11-11: the current row now states account C (0.1 × 0.15 × ₹504,000 = ₹7,560 = $90) and that the stop's own round-trip cost is added to the stop distance | DONE | a42ab055 |
| C8a.4 | `lots = floor($90 / ((|E_f − SL| + c_stop) × 100), 0.01)`, capped at 10 lots; below 0.01 ⇒ refuse. `c_stop` = stop exit leg, $0.175 per oz on XAUUSD; the entry leg is already in `E_f` | current sizing on account D, unchanged from C (code re-read 2026-11-25: `CapitalCurve.position_size` adds the stop exit leg to the distance, `size_trade_lots` caps and then floors). CORRECTED 2026-11-11: this row read `($90 − stop_cost) / (|E_f − SL| × 100)`, which is not what the code computes and can size past $90 (stop $3.00 away: 0.29 lots, $92.08 lost, against 0.28 lots and $88.90) | KEEP | 2e44fa0e |
| C8a.5 | On account D the minimum target is judged in account dollars after costs, **before** tax and reward share: net at TP2 ≥ $90 | Account D: `tax_rate_on_profit = 0.0`, `min_net_target_fraction_of_trade = 0.15` ($90). CORRECTED 2026-11-25: read account C. Account C record: FundedNext measures the target and the limits on the balance. Built 2026-11-11: `accounts.C.tax_rate_on_profit = 0.0` on the balance version; the ledger still books tax at the flat 31.2%. Training: `net_target_below_min` refusals 6 → 0 long, 18 → 1 short | ON VERSION | 425df320 |
| C8d.1 | **Admit** only if `closed_today + floating − SL_max ≥ −270` (one more full stop cannot pass $270 that day); day = broker-server day | C0.2. Built 2026-11-11: `core.firm_rules.daily_gate`, called by the account route (`research.strategy_execution.account_gate`) on the firm version; the old UTC-day check stays in front of it. 2026-11-14 (user: behaviour change accepted when it moves toward the goal): also applied on the engine backtest rail, in `TradeJournal.on_trade_opened`, with the account's limits from the one authority `core.firm_rules.account_limits_usd` (both rails). Measured on the active version, XAUUSD M15 Aug 6–Nov 6 2026: 525 events and the 2 booked trades identical before and after (the gate never binds at 0.3 trades per 14 days). Not wired: the live risk gate (checked again 2026-11-25: no caller of `daily_gate` or `admission` in the live path under `src/`). Account D: the same numbers (cap 4.5% = $270, stop $90); the measured figures above are account C | ON VERSION | new |
| C8d.2 | **Admit** only if `equity − SL_max ≥ 5400 + 90` (one stop of room kept above the overall limit), equity counted from the trial's start | C0.3. Built 2026-11-11 inside one trial (`core.firm_rules.admission`, used by `replay_trials`). A research run spans many trials, so the route does not apply it: there it would freeze every later trade. Account D (CORRECTED 2026-11-28, owner: "No more dual contracts go with account d"): D keeps no user-side margin, `max_loss_buffer_usd = 0`, so the floor is the firm's own `5400` and a trade is admitted only while `equity ≥ 5490` (the earlier `5400 + 90 = 5490`, `equity ≥ 5580` was copied from C); `payout_path` applies it inside each phase and in the funded stage | ON VERSION | new |
| C8d.3 | **Stop opening trades** in a phase once C0.1 holds (that phase's target and 5 days reached) | C0.1; a trade after passing can only lose the pass. Built 2026-11-11: `core.firm_rules.trial_status`, used by `replay_trials`; `payout_path` ends each phase at its pass, and the funded stage has no profit stop. CORRECTED 2026-11-25: read "target and 3 days reached" (account C) | ON VERSION | new |
| C8d.4 | Count `trading_days` as broker-server days with at least one trade; refuse new trades from day 365 after the first trade (a stand-in: FundedNext sets no time limit on D) | C0.1. Built 2026-11-11: `core.firm_rules.trial_status`. CORRECTED 2026-11-25: read "after day 14" (account C) | ON VERSION | new |
| C8d.5 | The live bridge refuses to send orders to account D | C0.4. Built 2026-11-11: `MT5Bridge.send_order` refuses every new order when the active account's firm rules forbid automation (closing a position is still allowed). CORRECTED 2026-11-25: read account C | ON VERSION | new |
| C8d.6 | **Trial policy** (research replay only): `legacy` (code default) = C8d.1–C8d.4 exactly as above. `firm_legal` = what the firm lets a trader do: (a) once closed gain ≥ T with fewer than 5 days, one minimum-lot trade (P/L −$0.50, ASSUMED cost) on each next open firm day until 5 days hold, then PASS; (b) when C8d.1 or C8d.2 refuses, risk = min($90, daily room, room to $5,400) and the trade's P/L scales by risk/$90; below $30 the trade is refused, and with no trade open the trial ends **STUCK**; (c) a trade's open-loss check adds the worst open P/L of every trade open beside it, and admission counts their stops as floating loss; (d) C0.2 breaches only when the day's loss exceeds $300 (`<`, as C0.3) | Review 2026-12-20 (FN-01/02/03/07; FundedNext help 17255124 page dated 2026-10-02: a 0.01-lot trade counts as a trading day; blog 2026-10-15: 'must not exceed'). Built 2026-12-20: `core.firm_rules.TrialPolicy`, `LEGACY_POLICY`, `_admit`, `_fillers`; keys in `configs/research/accounts/account_d_stellar_2step_6k.json` `trial_policies` (strict). `policy=` on `replay_trials`, `payout_path`, `payout_goal`; every existing caller passes none, so registered findings are unchanged. (a) and (b) raise pass rates for any trade list, including zero-edge ones: compare a candidate with its zero-edge twin under the same policy, never with legacy figures | DONE (not used by any study yet) | new |

## Card 9 — ENGINE GATE

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C9.1 | `s_crt` unchanged (two CRT scores are intended) | EQC-11, reviewed | KEEP | f27ef25f |
| C9.4 | consensus handling unchanged | EQC-14, EQC-15, decided 2026-11-09 | KEEP | 008e7838 |
| C9.9 | regime gate unchanged | EQC-13, reviewed | KEEP | 9fb17f55 |
| C9.10 | `τ = 0.55` fixed | EQC-12, decided 2026-11-08 | ON VERSION | f55905f8 |

## Card 10 — Pass probability and ROI

R = one full stop = $90 all-in, the same on C and D. Account D: phase 1 +$480 = 5.33R, phase 2 +$300 = 3.33R, maximum loss $600 = 6.67R, own day cap $270 = 3R. CORRECTED 2026-11-25: **every measured figure in C10.1, C10.2, C10.3 and C10.5 was measured under account C** (+$300, 3 days, 14 days) and has not been re-measured here for D. Research figures, not advice.

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| C10.1 | `P_pass` = share of trials (one starting at each trade) that reach C0.1 before C0.2/C0.3, on closed trades, with C8d.1–C8d.4 applied. On D, `goal_row` counts a window as full only when its 365 days lie inside the walked bars, so a run shorter than that has no full window | Built 2026-11-11: `core.firm_rules.replay_trials`. UPDATED 2026-11-26 (audit 2026-11-25 C4, owner "fix defects"): a trade may carry its worst open P/L; it is then also checked at that adverse extreme (C0.2 on the firm day it opened and the day it closed, C0.3 on all earlier closed P/L), because the firm counts open loss. The engine backtest passes it (`mae_price` x contract size x lots, costs at the close only); a trade without it (research pools) is still judged on its close. The same `goal_row` now reports the loss from the starting balance (`static_drawdown_usd`, closed and with open loss) and states that the run's ledger is not stopped at the max-loss floor. Account C figures (14-day windows): F-130 line, May 2024–Nov 2025, windows with a full 14 days: LONG 9 of 109 pass, 0 breach, 100 time out; SHORT 12 of 141 pass, 0 breach, 129 time out. The earlier scratch replay (UTC days, no gates) gave 14/109 and 12/141 with 9 short breaches: the gates remove the breaches; counting days by the firm's day removes 5 long passes | ON VERSION | new |
| C10.2 | `P_pass(p, n)` for win rate `p`, `n` trades a day, fixed win and loss, a declared number of trading days, with the C8d gates | Built 2026-11-11: `core.firm_rules.simulate_pass` (seeded). Account C figures (10 trading days): 200,000 runs, win +$175, loss −$95: `p` 0.333 → 1/day pass 33%, 2/day 44%; `p` 0.366 → 41%, 54%; breaches 0 in every case (the gates stop trading first). CORRECTED: the earlier scratch figures (breach 12% → 30%) had no gates | DONE | new |
| C10.3 | One account takes both sides of the same entry, one trade at a time | Built 2026-11-11: the account route accepts direction `BOTH` from direct callers (`execute_frame`), controls per side. Account C figures. Training, balance version: 239 trades, +0.0021R; long side random-entry percentile 63, short 39. 14-day trials: 39 of 234 pass (17%), 0 breach, 195 time out, against 9 of 115 long-only and 14 of 154 short-only | ON VERSION | new |
| C10.4 | `E[cash] = P(pass phase 1) × P(pass phase 2 given phase 1) × P(a payout given funded) × E[total paid given a payout] − fee` (path of C0.6). No positive value is supported: no tested line has a proven edge (F-130; the 2026-11-25 audit says NOT PROVEN). Account D is not purchased; its fee is not recorded here (UNKNOWN) | user 2026-11-11, recommendation applied; FundedNext KB; F-130. CORRECTED 2026-11-25: read `E[cash] = P_pass × P(payout given pass) × E[payout] − fee`, with the Free Trial case (cash 0, the reward is a coupon) and, for a paid challenge on this line, no positive value because with no edge `E[payout]` is about zero before costs | DONE | new |
| C10.5 | **Goal row on every engine backtest**: `trades_per_period = closed trades × period_calendar_days / span days` (365 on D, so it reads as trades a year; on C it was per 14 days); `win_rate`; `avg_win_usd`, `avg_loss_usd`; `breakeven_win_rate = avg_loss / (avg_win + avg_loss)`; C10.1 replayed on the run's own ledger, counting the windows whose 14 days lie inside the walked bars. Measure-only | Built 2026-11-14: `core.firm_rules.goal_row`, written to the run summary (`distribution.firm_goal`) and the report's FIRM GOAL section. Account C figures: active version, XAUUSD M15 Aug 6–Nov 6 2026 (`run_20261114_082400`): 2 closed trades in 92.1 days = 0.30 per 14 days, both wins averaging $158.85, 2 full windows, 0 pass, 0 breach, 2 time out. Stage counts per 14 days on that run and on May 2024–Nov 2025: sweeps 12.9 / 11.6, displacement 7.6 / 7.0, expansion 5.2 / 4.6, retest 2.1 / 1.4, trade opened 0.76 / 0.53, booked 0.30 / 0.10 — the retest entry cannot supply the 3 trading days | DONE | new |
| C10.6 | **Payout goal of a trade list** (owner 2026-11-24: "goal for max and min payout", no trade-count gate): one C0.6 path per firm day with a trade; `min_payout_pass` = some path has a PAID cycle; `max_single_payout_usd`, `max_total_paid_usd`, `days_to_first_payout_min`, share of paths with a payout. Measure-only | Built 2026-11-24: `core.firm_rules.payout_goal`; design `docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md` §2.4. Not yet run on any strategy | DONE | new |
| C10.7 | **Dollars of a research trade list** (input to C10.6): `usd = y_net × stop_budget_usd / (1 + cost_r)`, with `cost_r` the trade's own round-trip cost in R, so one R of risk plus cost equals the $90 budget and a stopped trade loses $90, as production sizes (`size_for_account`: lots on stop distance + stop cost). Exact for a stop exit with no swap; a target exit (no stop slippage in its `cost_r`) or a held trade (swap in its `cost_r`) differs from production's stop-cost sizing by that share, because the stored frames carry no risk distance | Built 2026-11-27 (owner: cost fix only): `research.study.stack_search.payout_trades`, used by `stack_search.search`, `stack_staged.staged`, `stack_staged_tree.staged_tree` (all after `one_at_a_time`); manifest `CH-stack-payout-cost-inside-stop-20261127`. Was `y_net × $90` (cost outside the stop: mean loss −$95.8 on the CRT pool). Scratch check, V4 frames, CRT pool one trade at a time (838), 2,000 day-block worlds, old → new: phase 1 PASS 0.417 → 0.420, daily breach 0.060 → 0.035, funded 0.202 → 0.206, any $20 payout 0.090 → 0.093; matched random PASS 0.194 → 0.188, payout 0.011 → 0.007. Stored F-139..F-143 payout tables not recomputed | DONE | new |

Reading Card 10 on account D (CORRECTED 2026-11-25; margin removed 2026-11-28): C8d.2 stops admitting once equity is below $5,490, that is after a $510 fall from the starting balance (was $5,580 / $420 while D carried C's $90 margin), which is less than phase 1's $480 target. The account C reading below, including "about a third of windows", does not carry over to D, and nothing here re-measures it. Passing both phases pays nothing by itself: money comes only from the funded stage (C0.6), and no tested line has shown an edge.

Account C record: because the overall limit ($600) is twice the target ($300) and the daily cap keeps a day under $270, a stream with **no edge** still reaches the target first in about a third of windows at one trade a day. That is variance, not income: the same stream has no positive expected value once funded (F-130). The rules can be passed by trade count and risk control; making money after passing needs an edge that no tested line has shown.

## Whole walk

| Key | Target equation | Basis | Status | Written against |
|---|---|---|---|---|
| W.1 | One test per card that feeds edge-case bars to the real function and checks the card | Built 2026-11-11: `tests/test_equation_cards.py`, Cards 1–9 at their boundaries (10 tests); EQC-05 closed | DONE | new |
| W.2 | `src/core/execution_state_equation.py` retired to `archive/retired_execution_state_equation_2026-11-11/` (moved, not deleted) | 2026-11-11: 16 open defects, no importer, second copies of three authorities (ESE-G0) | DONE | new |
| W.3 | Code citations in the current document resolve to the right lines | fixed 2026-11-11: first 7, then 43 more of the 89 `path:N` citations were stale and are corrected and pinned; `tests/test_equation_citation_pins.py` (a targeted test, not in the green floor) fails if one drifts; `python tools/equation_monitor/cite_pins.py --repoint` moves them back | KEEP | new |

## Recommendations on the decision rows (2026-11-11)

Written for account C and kept as the decision record; Cards 0, 8 and 10 give the account D values.

User 2026-11-11: "Apply" — all eight applied; see each row above for what changed and what was measured. Where trading practice or an accepted contract settles the question, the recommendation says so.

| Key | Recommendation | Why |
|---|---|---|
| C1.4 | A bar that sweeps both sides gives **no** sweep. | A sweep's direction is the side it took (MKT-E01: upper swept → SHORT, lower → LONG). A bar that takes both sides has no single side, so any direction is invented; SHORT comes only from which `if` runs first. Cost is close to nil: one such bar on the engine's ranges Aug 7–Nov 7 2026 (bar 969), and the same 0 trades (live version) and 3 trades (wick version) after the change. CORRECTED 2026-11-11: first written "0 such bars", which cited a different object (C7). |
| C2.7 | **Keep** the gate, register it, and record that it is implied by C2.4 at today's values. | Removing it changes nothing today, but if `atr_min_displacement` is ever lowered below 1.0 the range gate starts to bind again. Keeping it costs nothing and keeps both meanings. |
| C5.6 | **Invalidation first**: a reset, TTL or stop on a bar wins over any forward step on the same bar. Trace what the code does today (EQC-07) before changing it. | It is the same conservative rule the exits already use (stop first when one bar touches stop and target). A setup that died on a bar should not also advance on it. |
| C7.1 | **Amend the contract** to accept `approval_bar_close` as an engine entry, keeping `resting_order` as the other value. | `approval_bar_close` is decided and filled on the same bar's close, so it never uses a later price (I-6 holds). Every current measurement uses it. Switching the engine to `resting_order` would make new results incomparable with all of them, for a choice the contract made before the confirmation-close entry existed (F-124). |
| C8a.5 | On account C, judge the minimum target in **account dollars after costs, before tax and reward share**: net at TP2 ≥ 1R ($90). | FundedNext measures the $300 target and both loss limits on the account balance. Tax and the 80% reward share apply only to money paid out. Charging 31.2% tax at admission refuses trades the firm would count in full (on training: 6 long and 18 short refusals for `net_target_below_min`). Keep tax and reward share in the payout and ROI rows (C10.4). |
| C10.3 | First **pool long and short** of the same entry into one account run, one trade at a time, and measure `P_pass` again. Add other setups only if each passes its own test. | It doubles the setups (307 events in 18 months instead of 130 or 177) with no new parameter. More trades raise the pass rate only through variance (C10.2 with the gates: 33% → 44% from one to two trades a day, 0 breaches because the gates stop trading first), so the daily and overall gates have to stay. CORRECTED 2026-11-11: first written 33% → 45% with breaches 12% → 30%, figures from a scratch run without the gates. |
| C10.4 | Write the ROI as cash: `E[cash] = P_pass × P(payout | pass) × E[payout] − fee`. For the Free Trial the cash is 0 (the reward is a coupon). For a paid challenge, the research does not support a positive value on this line. | With no edge (F-130), passing is variance and the funded stage has no positive expected payout before costs, so the fee is the expected result. A positive ROI needs a line that beats random entries on unseen data first. |
| W.2 | **Retire** `src/core/execution_state_equation.py` to the archive (do not delete). | It has 16 open defects, nothing imports it, and it keeps second copies of the fusion, convergence and decision rules, which ESE-G0 forbids. Cards 1–9 now describe the running code and are checked against it. |
