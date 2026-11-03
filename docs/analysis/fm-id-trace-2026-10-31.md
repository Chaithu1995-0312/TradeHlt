# FM-id trace of the canonical vector — 2026-10-31

Point-in-time study (not a living doc). Asked by the user before a threshold sweep: trace every
vector slot to its FM id and its readers, re-run it, and check whether it reflects the latest code.

- Script: `userinvestigation/fm_trace/fm_trace.py` · output: `userinvestigation/fm_trace/fm_trace_20261031.json`
- Code: HEAD `33f00164` plus 9 uncommitted files under `src/features/` and the ontology (other
  sessions' work in progress). The slot map built from the working-tree ontology is identical to
  HEAD's (0 slots differ), so the trace holds for the committed code too.
- Active config: `v2_htfcrt_2026_08` (`normalization_basis=atr_absolute`, `sweep_semantics=e01_lifecycle`).
- Schema 9.0, **79 slots**, `FEATURE_ORDER_HASH` `79e6c8f97c5d956e`.

## 1. Re-run on the current code

`FeaturePipeline` on the active config, XAUUSD M15 via the corpus SSOT
(`data/mt5/XAUUSD_M15.csv`, sha256 `4d73f5ce…`, last 61 days: 2026-03-22 22:00 → 2026-05-21 20:45,
3,949 bars → 3,871 vector rows after warmup). That file ends 2026-05-21; newer bars live in a
separate file and were not used.

- All 79 slots are emitted; **0 slots have NaNs; no slot is constant.**
- Rare flags (non-zero on < 2% of bars): hammer 0.96%, shooting_star 1.29%, dragonfly_doji 0.65%,
  gravestone_doji 0.83%, morning_star 0.83%.

## 2. Which FM id each slot really carries

The ontology names one **owner** per slot, but two config switches replace the value. On the
active config 7 slots emit a different FM id than their owner:

| Slot | Name | Ontology owner | Emitted on active config | Switch |
|---|---|---|---|---|
| 6 | double_sweep | FM-060 | FM-092 | sweep_semantics=e01_lifecycle |
| 9 | ema_spread | FM-022 | FM-030 | normalization_basis=atr_absolute |
| 12 | momentum_score | FM-023 | FM-031 | normalization_basis=atr_absolute |
| 20 | sweep_detected | FM-059 | FM-091 | sweep_semantics=e01_lifecycle |
| 21 | liquidity_sweep | FM-058 | FM-090 | sweep_semantics=e01_lifecycle |
| 34 | retest_depth | FM-021 | FM-095 | sweep_semantics=e01_lifecycle |
| 35 | candles_since_sweep | FM-065 | FM-093 | sweep_semantics=e01_lifecycle |

The other 72 slots emit their owner. Full per-slot table: the JSON output.

## 3. Is the recorded lineage on the latest code? No — three stale surfaces

1. **Ontology flags (DOC_DRIFT).** All 7 emitted identities above (FM-030/031/090/091/092/093/095)
   say `active: false` and "registered but INACTIVE", while the active config has selected them
   since 2026-10-07 / 2026-10-08 (comments in the config). Their owners still say `active: true`.
2. **`feature_surface_query.py --lineage` joins old snapshots** (closure audit 2026-07-31, census
   2026-09-09, identity registry 2026-07-10). It reports `active_version: v2_multi_2026_04`
   (the file says `v2_htfcrt_2026_08`), shows no FM id for slots 11/35/72–74 (the ontology has
   FM-064/065/121/122/123), and labels slots 6/9/12/20/21/34/35 with the owner, not the emitted id.
3. Not stale (checked, no claim): `FeaturePipeline(...)` calls without `timeframe=` still run when
   the frame carries `attrs['instrument']` (tested on 400 XAUUSD bars).

No source, ontology or tool was edited by this study.

## 4. Who reads the slots, and can a slot change a trade?

Source reads by string literal (coarse; the JSON lists the files). On the **backtest rail** with
the active config:

- The CRT engine reads exactly three pipeline slots, at RETEST only (`crt_engine_v2.py:1959–2013`):
  `sweep_detected` (FM-091), `candles_since_sweep` (FM-093), `momentum_score` (FM-031). If any is
  missing, the retest is rejected; otherwise they feed `_derive_trade_intent` (`:2637`).
- The intent label only picks `tp1_atr_multiplier_<intent>` (`:2744–2755`). The active config has
  `partial_tp_breakeven_enabled: false` and `target_policy: fixed_r` (TP2 = 2.0 × risk), so TP1 is
  not an event and **the intent label does not change any trade's exit.**
- Everything else the engine decides on (range, sweep, displacement, retrace FM-096, body ratio,
  displacement/ATR FM-028, session) it computes itself from candles, gated by `CRTConfig` thresholds.
- The 4-engine fusion gate reads the whole vector; F-070 recorded 0 vetoes of 30 entries (crypto,
  older config epoch). **Not re-measured here on XAUUSD.**
- Strategies read slots 5–78 but `weight_strategy_consensus` is 0.0 on the active config.
- Slots 39–78 (SMC distances/flags, candle patterns, card identities) have no reader in the CRT
  engine, the planner, or the core gates.
- The live planner + GateIntelligence read more slots, but there is no live production rail (F-073).

## 5. What this means for the threshold sweep

On the active backtest rail, apart from the unmeasured fusion gate, **no pipeline slot value can
change a trade's outcome**. Only the presence of three slots matters. A feature-threshold sweep
would therefore move nothing. The knobs that can move trades are the `CRTConfig` thresholds the
engine applies to its own candle geometry (the 5 `params` + engine-side thresholds), the session
filter, the parent-CRT bias, and the admission rules (₹3,000 net target, Ultron). That is where a
sweep should look, after the fusion gate is checked on XAUUSD.
