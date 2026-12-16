# Lifecycle calibration, stage 0 readiness (2026-11-30, IST)

Design: `docs/implementation_plan/lifecycle-calibration-study-design-2026-11-30.md`.
Decision record: `HtmlArtifacts/lifecycle_calibration_decisions_20261130.html`.
Tree: branch `semanticos_impl`, HEAD 43daee75, many uncommitted changes (this session and others).
No engine replay, outcome or test was run. Nothing in code or config was changed.

**Later implementation update (same date):** the text below records the original readiness check.
The reviewed SE-1/B-1/quarantine gaps are now implemented and tested; see
`docs/implementation_plan/lifecycle-profile-gap-closure-2026-11-30.md` and the current source
decision page. The active gate does consume FM-025 through its trained feature list. The owner
clarified research-context/Map-B quarantine only, preserving and recording frozen engine inputs.
130 scoped tests and the required checks passed. The accepted S0-C commit prerequisite remains
pending, and stage 1 has not started. Published decision-page version 3 remains unchanged.

**Result: 7 checks done. Owner answered "Accept all three" (2026-11-30): SE-1, B-1 and S0-C accepted, with the FM exclusion and no input rebuild. Stage 1 waits only for the comparison ruler and repairs to be committed (S0-C; still uncommitted when checked).**

## 1. Base version (D1)

| Field | Value |
|---|---|
| Version | `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11` |
| File SHA-256 | `b26a2a9b9369a95a067af0d04b84ddec33de06213be0466a8b909cd0eefde4c3` |
| `params` config_hash | `7de09f6233b712f0136fc1bf1d2a51322b5b7c65395c75b035d0f96db689d613` |
| Committed? | No. The file differs from HEAD by one line: `governance.promotion_base_version` (this session's user-approved edit). That key is not read by the engine. |

## 2. Grid legality (D3)

`grid_legality_check.py` (in this folder), run with `venv/Scripts/python.exe`: for each of the 27
combinations it applies the three values through `production_config.config_overrides`, loads the
CRT config, checks the values arrived, builds `Setup.from_prod_config` and `CRTEngine.from_setup`.
**27 accepted, 0 rejected.** Construction only; no bars were run.

Source checks: `Setup` requires `0 < retrace_reset_pct <= 1` (1.0 is allowed); the sweep-age test is
strict `>`; with `setup.retest_reference = swept_edge` (active) the displacement-pullback band does not
apply.

## 3. Open FM defects

| FM | Where used (grep of `src/`) | Effect on round 1 |
|---|---|---|
| FM-025 | feature pipeline / feature store (liquidity distance); `HierarchicalMetaFusion`, which is reached only through `CognitiveBus` (write-only telemetry) | Not read by the CRT state machine or the stack walk. Whether a scored engine gate reads its feature slot was **not traced (UNVERIFIED)** |
| FM-099 | `features/smc/breaker.py` (feature pipeline) | same as FM-025 |
| FM-077, FM-254 | no source reference | none found |
| FM-079, 080, 256, 257, 325 | `research/study/input_selection.py` only | context features; round 1 uses none |

**Proposal:** exclude all nine from Map B and from any round 1 input. Rebuilding the study input
frames is then **not needed for round 1**: lifecycle states come from engine events, and outcomes from
the walk, not from feature frames.

## 4. Map B field inventory

From one existing M15 stack run on the active version (window 2026-02-01..2026-04-30, 5,865 bars,
`results/studies/timeframe_stack/20261121T144411Z-654ef0`). Event keys: `event, timestamp,
candle_index, state_from, state_to, direction, price, reason, metadata`.

| Field | Status | Source |
|---|---|---|
| state | carried | `state_from` / `state_to` of `STATE_TRANSITION` |
| direction | carried after the sweep | `SWEEP.direction`; null on the RANGE to SWEEP transition |
| founding reference | derivable | the setup's `SWEEP` event (time, index, price), as `state_entry.extract` already links |
| age | derivable | difference of `candle_index` |
| transition reason | carried as text | `reason`, e.g. "HTF changed", "Sweep expired", "Session gap detected"; needs a fixed code list |
| invalidation | partly carried | `RESET` reason text; the price level that would invalidate is not carried |
| expiry | derivable | founding index + `max_sweep_age_candles`; `SWEEP_EXPIRED` event when it happens |
| available_at | derivable | `timestamp` is the candle label; price known at completion, so + 15 min |
| setup id | **missing** | transitions carry no setup id; setups are linked by order (sweep to next sweep), as `extract` does |

No engine change is proposed: the missing fields can be derived in the study.

**Counts in that window (no outcomes read):** 59 sweeps, 40 displacements, 27 expansions
(18 bullish, 9 bearish), 4 retests, 1 trade opened; 222 resets for "HTF changed". Per month:
about 20 sweeps, 13 displacements, 9 expansions, 1.3 retests, 0.3 trades. The G0 floor needs about
4.8 one-at-a-time trades a month. One window only; overlapping entries will lower the counts.

## 5. Entry rules for earlier stages (D2) — S0-A, owner answer needed

Existing code (`research.state_entry`): an entry at a stage enters at that transition bar's close.
Its stop is at the sweep candle (sweep entry), or at the displacement candle for later stages, with a
0.2 ATR buffer. Target is 2R, TP2 only, stop first; there is a fixed horizon, and the measured cost
includes swap.

The comparison ruler puts the engine's stop at the **sweep extreme**. The existing earlier-stage rule
uses the **displacement candle** after the sweep stage.

**Proposed contract SE-1:** enter at the transition bar's close; stop at the **sweep extreme ± 0.2 ATR**
for every stage (same as the ruler); TP2 = 2R; stop first; one trade at a time per direction; exit at
target, stop or a **one-day horizon** (96 M15 bars, as the stack search); measured cost and swap.
Engine-booked trades keep the full engine exits. The two scopes are reported apart.

## 6. Baseline for G0 rule 1 — S0-B, owner answer needed

G0 detrends by the mean net R of all entries with the same trigger timeframe, direction, exit geometry
and window. Engine and SE-1 trades have structural stops, so there is no all-bar set with the same stop.

**Proposed baseline B-1 (matched risk):** for each trade, the mean net R of every M15 bar in the same
window and direction, entered at its close with a stop at the same distance in ATR, TP2 = 2R, the same
horizon and costs. Limit: the baseline has no engine invalidation exits.

## 7. Windows and corpus

Training windows (G0; as recorded in `results/studies/stack_search/20261126T141236Z-ba0602/study_manifest.json`):
2024-11-21..2025-02-20, 2025-02-21..2025-05-20, 2025-05-21..2025-08-20, 2025-08-21..2025-11-20,
2025-11-21..2026-02-20, 2026-02-21..2026-05-20, 2026-05-21..2026-08-19.

Corpus: `data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv`, SHA-256 `af115c90…b684e` (checked today),
84,390 rows, 2023-05-01 01:00 to 2026-11-20 23:45 (earlier bars supply W1 lead-in). The file runs into
the reserved window; walks must be cut at 2026-08-20. No clock sidecar sits beside it; the clock
declaration it passed in earlier runs was **not checked**. Free space on D: 18 GB (92% used).

Noticed, not investigated: that manifest's `source.window` reads 2026-08-21..2026-11-20, the reserved
window. Whether that run read reserved bars was not checked. D4 already keeps this study off that window.

## 8. Other session's uncommitted work — S0-C, owner answer needed

The comparison ruler (`research/study/comparison_contract.py`), the 13 binding repairs and the research
repairs are another session's uncommitted changes; both completion records are BLOCKED. Stage 1 would
fingerprint files that may still change. This session does not commit other sessions' files.

## Owner answers needed

| # | Question | Recommended |
|---|---|---|
| S0-A | Earlier-stage entry rules | SE-1 above |
| S0-B | Baseline for engine and earlier-stage trades | B-1 above |
| S0-C | Uncommitted ruler and repairs | the owner (or that session) commits them before stage 1 |

Also proposed, without a separate question: exclude the nine FMs (§3) and skip rebuilding input frames.
