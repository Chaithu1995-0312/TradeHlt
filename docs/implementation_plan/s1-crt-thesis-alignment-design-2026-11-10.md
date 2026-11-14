# CRT strategy aligned to its definition: design for review

Status: DRAFT for the user's review, 2026-11-10. No code, config or contract has changed.
Research only. No economic claim.

## 1. Why

The 15 holdout shots in EPIC-87 (`MC-TFRAME-ACCTC-XAUUSD-V1`) all failed. A read of the 17
strategies on 2026-11-10 showed that S1, named the CRT strategy, does not trade the CRT idea:

| | Definition (`configs/formulas/concept_contracts.yaml`) | S1 code (`src/strategies/s01_crt_wrapper.py:150-173`) |
|---|---|---|
| Direction | Away from the swept side: upper level swept gives SHORT, lower gives LONG (MKT-E01), confirmed by a move away (MKT-E04) | The trend direction, when a break or a sweep flag is on |
| Stop | Behind the displacement candle or the sweep wick, plus a buffer (TRS-05) | 1.5 x ATR from the close |
| Target | A multiple of risk, or the far edge of the range (TRS-06) | 2 x risk |
| "Idea is wrong" level | Exactly one per thesis (TRS-03) | None |

The contract already records this as a known difference (TRS-05 divergences, "strategy_engine.s01..s10.sl_atr_mult ... build stops by other rules").

## 2. What is reused (nothing is rebuilt)

| Need | Existing piece |
|---|---|
| Sweep, move away, direction | The CRT engine state machine (`src/config_layer/crt_engine_v2.py`), directional since F-074 |
| One trade per engine decision, priced with the engine's own stop | `src/research/state_entry/event_link.py` (parity proven on a real gold trade, 2026-10-31) |
| Exit walk, TP2 as the only target, stop first on a tie | `research.oracle.multi_tp_walk` |
| Account C sizing ($90 per stop), $90 minimum net target, measured cost and overnight carry | EPIC-87 research route (`src/research/strategy_execution.py`) |
| Random-entry and same-side controls, one-shot holdout | `src/research/route_controls.py`, `src/control_plane/research_execution.py` |

New code is one adapter: engine decisions enter the research route as a strategy with its own id
(proposed `S18`, "CRT thesis"). S1 stays unchanged so the 15 spent shots keep their meaning. No new
sweep detector and no new formula. Per the no-flags rule this is a new strategy id in a new config
version; `ACTIVE_VERSION` is not touched.

## 3. The trade

| Part | Recommended | Alternative | Note |
|---|---|---|---|
| Direction | From the sweep (fixed by the definition) | none | |
| Entry | Close of the bar that confirms the move away (the bar the thesis is born) | Close of the retest bar | See 3.1 |
| Stop | Behind the sweep bar's wick + 0.2 ATR buffer (`sweep_extreme`) | Behind the displacement candle (the active setting) | Both are in the contract |
| Target | Far edge of the swept range; refused when closer than 1 x risk | 2 x risk (the active setting) | Both are in the contract |
| After entry, if the idea is invalidated | Hold to stop or target (the current policy) | Close on invalidation | Unchanged |
| Size and limits | Account C: $90 all-in per stop, one trade open, 3 stops a day, $90 minimum net target | none | Unchanged from EPIC-87 |

### 3.1 Entry: the one real choice

- The contract lists one entry: the retest bar (TRS-04, `resting_order`). On gold that happens about
  once a month or less: 1 retest in the saved window 2024-11-22 to 2025-01-24, against 39 confirmed
  moves away (`userinvestigation/crt_link/results_20261031/gold_W2024-11-22_engine_walk/report.json`).
  At that rate a 30-trade test takes years.
- Entering at the confirming bar gives about 20 trades a month in that same window. That count is
  from one two-month window and is UNVERIFIED elsewhere.
- Entering at the confirming bar needs one line added to the contract (a second allowed value for
  TRS-04 `entry_semantics`). That is a contract amendment and needs the user's approval.

## 4. How it is tested

Same steps as EPIC-87: pre-register, run training, then one holdout shot per key.

Open points to settle in the pre-registration:

1. **Long and short together.** The idea is one rule with two sides, and each side alone gets about
   10 trades a month. Judging the two sides together needs to be written into the pre-registration.
2. **Which months are unseen.** The stop-behind-the-wick and range-edge-target choices were first
   looked at on 2026-08-07 to 2026-11-07 and 2025-11-24 to 2026-05-21 (the throughput work, 9 setups).
   Those months cannot count as unseen for these two choices. Unseen: 2024-05-22 to 2025-11-23 and
   2026-05-22 to 2026-08-06.
3. **Trade count first.** Before any outcome is read, count confirmed moves on the training months
   only, to check the 20-a-month figure.

## 5. What this does not claim

Aligning the code with the definition is a correctness fix. It is not evidence of profit. Two
earlier tests of the sweep-then-move-away idea on gold found no edge: F-081 (944 trades, gross
+0.008R) and its re-measure F-084. This design differs from them in the levels used (the engine's
M15 range, not H4 and daily levels), the stop, the target and the account rules, which is why it is
a new test and not a repeat.

## 6. Decisions needed from the user

1. Entry at the confirming bar (recommended) or at the retest bar.
2. Stop behind the sweep wick (recommended) or behind the displacement candle.
3. Target at the far range edge (recommended) or 2 x risk.
4. Training on 2024-05-22 to 2025-11-23. The user declined older-month runs on 11-09 and 11-10; the
   new reason is that every later month has been looked at for these choices.

## 7. Outcome (2026-11-10)

Built as a research replay on the equation line, not as a new strategy id: `research.state_entry.thesis_entry` over engine events, version `v2_htfcrt_throughput_tau55_sess59_wick_2026_11` (wick stop, fixed 2 x risk target; the user chose the fixed target after the range-edge target was refused on 23 of 33 entries in a two-month slice). Training period 2024-05-22 to 2025-11-23: 257 trades, long +0.270R, short -0.172R, pooled +0.019R, both sides at the 54th to 59th percentile of random same-side entries. No holdout was taken. Record: `docs/architecture/execution_state_equation.md` section 14.7.
