# CRT threshold sweep on gold — 2026-10-31

Point-in-time study. Follows `fm-id-trace-2026-10-31.md`, which found that no pipeline slot value
changes a trade on the active backtest rail, so the sweep targets `CRTConfig` thresholds instead.
Goal: find which thresholds move account B (₹3,000 stop, ₹3,000 min net, 31.2% tax, TP2 final).

- Scripts + raw results: `userinvestigation/crt_sweep/` (`crt_arm.py` one run, `crt_sweep.py` grid,
  `crt_sweep_report.py` summary, `results_20261031.jsonl`, `baselines_20261031.jsonl`, `report_20261031.txt`).
- Code: HEAD `33f00164` + uncommitted work of other sessions; active config `v2_htfcrt_2026_08`.
- Data: two human-reviewed gold M15 windows (no full-corpus run):
  **A** `data/mt5/W2026-08-03_to_2026-09-23/XAUUSD_M15.csv`, **B** `data/mt5/W2024-11-22_to_2025-01-24/XAUUSD_M15.csv`
  (≈3.6 months together). `data/XAUUSD_W2026-03-23-to-2026-05-21.csv` was refused: its clock is not
  human-reviewed, and only the user declares clocks.
- Run logs (1.27 GB, 118 files) zipped to `logs/archive/crt_threshold_sweep_20261031.zip` and the
  originals removed after a size check of every entry.

## 1. Fusion gate on gold

| Window | Gate ON | Gate OFF |
|---|---|---|
| A | 1 setup, vetoed (`decision:weak_setup`), 0 trades | 1 trade, −1.01R |
| B | 1 trade, −1.08R | identical |

The gate acts on gold (1 veto of 2 setups; the vetoed trade lost). Two setups say nothing about
its value.

## 2. One-at-a-time sweep (52 runs, gate ON)

13 knobs, each moved one step looser and one step tighter, both windows: `body_ratio_min`,
`atr_multiplier_min`, `expansion_atr_min_distance`, `retest_atr_depth_fraction`, `retest_depth_max`,
`retest_min_depth_atr_fraction`, `atr_min_displacement`, `max_sweep_age_candles`,
`confirmation_body_min`, `soft_conf_max_candles`, `max_displacement_strength`, `score_threshold`,
`retrace_reset_pct`.

- **No setting produced more than 1 trade in 3.6 months**, and setups stayed at 0–3.
  Every trading setting gave the same single trade (window B, −1.08R).
- 11 of 26 settings were identical to baseline in both windows, including both directions of
  `score_threshold`, `soft_conf_max_candles` and `confirmation_body_min` (the soft-confirmation step
  was reached only 1–2 times per window, so these knobs have almost nothing to act on).
- Knobs that changed state counts but not trades: `atr_min_displacement` (1.5 → 0 setups; 0.9 → 3
  setups, extra ones vetoed by Ultron `neutral_low_confidence`), `body_ratio_min`,
  `retest_depth_max`, `retest_atr_depth_fraction`, `expansion_atr_min_distance`.
- Win rate and account-B net cannot be judged at this count; the 42.1% break-even test needs ≥30 trades.

## 3. Where setups die (baseline event streams, entry decisions not bar counts)

| Step | A | B | Main loss |
|---|---|---|---|
| RANGE → SWEEP | 150 | 148 | — |
| SWEEP → DISPLACEMENT | 34 | 39 | 112 / 108 sweeps reset by **"HTF changed"** while still in SWEEP |
| DISPLACEMENT → EXPANSION | 14 | 18 | 50% retrace, 1.618 extension, HTF change |
| EXPANSION → RETEST | 2 | 1 | 50% retrace, 1.618 extension, stop breached, session gap |
| RETEST → EXECUTION → trade | 1 → 0 | 1 → 1 | fusion veto (A); one RETEST reset `off_session_filter` |

Two structural rules, not the swept thresholds, set the trade count:
1. **H4 rollover reset** — a sweep must be followed by a displacement inside the same 4-hour candle;
   ~74% of sweeps (220 of 298) die this way.
2. **Expansion resets** — only 3 of 32 expansions reach a retest before a 50% retrace, a 1.618
   extension, a stop breach or a session gap resets them.

## 4. Reset-rule arms (user: "Test reset rules")

Existing knobs only, set per run, nothing activated (`reset_sweep.py`, `reset_results_20261031.jsonl`,
decision funnels in `reset_funnels_20261031.txt`). The reset rule (`crt_transition_ops.evaluate_setup_reset`):
on an H4 flip EXPANSION/RETEST are protected, SWEEP only when `htf_reset_exempt_sweep`, RANGE and
DISPLACEMENT reset. The H4 window length itself was not tested: G1 (`_validate_htf_clock`) requires
`htf_candles_per_range` to match `parent_crt.timeframe` H4, so changing it means changing the parent
candle too.

Decisions, A+B pooled (sweep → displacement → expansion → retest → booked trades):

| Arm | Sweeps | Disp | Exp | Retest | Booked |
|---|---|---|---|---|---|
| Baseline | 298 | 73 | 32 | 3 | 1 (−1.08R) |
| R1 `htf_reset_exempt_sweep=true` | 235 | 95 | 24 | 1 | 0 |
| R2 `extension_reset_fib=2.618` | 253 | 64 | 34 | 3 | 1 (same trade) |
| R3 `gap_reset_enabled=false` | 284 | 71 | 31 | 4 | 1 (same trade) |
| R4 R1+R2+R3 + `retrace_reset_pct=0.7` | 191 | 82 | 27 | 3 | 0 |
| R5 R4 + `max_sweep_age_candles=40` | 163 | 99 | 20 | 2 | 0 |

- Freeing the sweep from the H4 flip raises displacements (73 → 95–99) but the loss moves one step
  down: DISPLACEMENT is not HTF-protected, so "HTF changed" resets of displacements rise 13 → 52–72.
  A lingering sweep also blocks new ones (sweeps 298 → 163–235); stale sweeps now end as "Sweep expired".
- EXPANSION → RETEST stays at 5–10% in every arm (stop breached, 50% retrace, 1.618 extension, TTL).
- No arm booked a new trade. The only booked trade in any arm is window B's SHORT, stopped,
  −1.08R / −₹2,947 net. Extra setups were vetoed (`decision:weak_setup`,
  `ultron_gate:regime_range_no_direction`) or reset `off_session_filter` at RETEST.
- Two parallel runs started in the same second shared one run id (F-101 class); results unaffected.
- Logs zipped to `logs/archive/crt_reset_rule_arms_20261031.zip` (19 files, verified, originals removed).

## 5. Meaning for the goal

At ~0.3 trades/month this rule set cannot reach the ≥30 held-out trades the goal needs in any
useful time. Neither threshold tuning (§2) nor the existing reset knobs (§4) change that: loosening
one reset moves the loss to the next state, and EXPANSION → RETEST caps the chain at a few retests
per window. Raising CRT frequency would need code changes to what a setup is (protect DISPLACEMENT
across the H4 flip, and a different retest definition); even a doubling would leave it near
1–2 trades/month. No config, code or finding was changed by this study.
