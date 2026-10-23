
============================== PACKET A-0260 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0260 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReportWriter._write_summary -> ReportWriter._write_trades [i] -> TradeJournal.to_csv_rows [i] -> ReportWriter._write_events [i] -> ReportWriter._write_report [i] -> CRTEngine.dump_telemetry [i] -> ReportWriter._write_run_manifest [i]
- Called from: runtime.backtest_v2:BacktestRunner.run, runtime.backtest_v2:ReportWriter.write_all
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:ReportWriter._write_summary  (src/runtime/backtest_v2.py:2110-2131)
 2110|     def _write_summary(self, m: BacktestMetrics, run_id: Optional[str] = None,
 2111|                        cost_model_id: str = "", cost_model_params_hash: str = "",
 2112|                        risk_denominator_id: str = "", run_identity: Optional[dict] = None
 2113|                        ) -> str:
 2114|         p = self.output_dir / f"{self.instrument}_summary.json"
 2115|         d = m.to_dict()
 2116|         if run_id is not None:
 2117|             d["run_id"] = run_id
 2118|         # ── [CH-cost-model-identity-stamp] run-level cost/denominator identity ──
 2119|         if cost_model_id:
 2120|             d["cost_model_id"]           = cost_model_id
 2121|             d["cost_model_params_hash"]  = cost_model_params_hash
 2122|             d["risk_denominator_id"]     = risk_denominator_id
 2123|         # ── [EFAP run-identity] full identity record on the summary carrier ──
 2124|         if run_identity:
 2125|             for _k in ("run_id", "config_version", "config_hash", "dataset_hash",
 2126|                        "artifact_timestamp", "identity_status"):
 2127|                 if _k in run_identity:
 2128|                     d[_k] = run_identity[_k]
 2129|         with open(p, "w", encoding="utf-8") as f:
 2130|             json.dump(d, f, indent=2)
 2131|         return str(p)

### runtime.backtest_v2:ReportWriter._write_trades  (src/runtime/backtest_v2.py:2133-2152)
 2133|     def _write_trades(self, journal: TradeJournal, run_id: Optional[str] = None,
 2134|                       run_identity: Optional[dict] = None) -> str:
 2135|         rows = journal.to_csv_rows()
 2136|         if not rows:
 2137|             return ""
 2138|         if run_id is not None:
 2139|             # Appended as the LAST key on each row dict — DictWriter derives its header
 2140|             # from rows[0].keys(), so this becomes the last CSV column, never shifting
 2141|             # any existing column's position for a by-header (or even positional) reader.
 2142|             rows = [dict(r, run_id=run_id) for r in rows]
 2143|         if run_identity and run_id is not None:
 2144|             # [EFAP] row-level identity_status carrier so derived reports inherit the
 2145|             # source run's status; appended after run_id (still trailing columns).
 2146|             rows = [dict(r, identity_status=run_identity.get("identity_status", "UNVERIFIED"))
 2147|                     for r in rows]
 2148|         p = self.output_dir / f"{self.instrument}_trades.csv"
 2149|         with open(p, "w", newline="", encoding="utf-8") as f:
 2150|             w = csv.DictWriter(f, fieldnames=rows[0].keys())
 2151|             w.writeheader(); w.writerows(rows)
 2152|         return str(p)

### runtime.backtest_v2:TradeJournal.to_csv_rows  (src/runtime/backtest_v2.py:1394-1478)
 1394|     def to_csv_rows(self) -> list[dict]:
 1395|         rows = []
 1396|         for r in self.closed:
 1397|             row = {
 1398|                 "trade_id":          r.trade_id,
 1399|                 "instrument":        r.instrument,
 1400|                 "direction":         r.direction,
 1401|                 "entry_raw":         r.entry_price_raw,
 1402|                 "entry_fill":        r.entry_price_fill,
 1403|                 "sl":                r.sl_price,
 1404|                 "tp1":               r.tp1_price,
 1405|                 "tp2":               r.tp2_price,
 1406|                 "exit_fill":         r.exit_price_fill,
 1407|                 "exit_reason":       r.exit_reason,
 1408|                 "opened_at":         r.opened_at.isoformat() if r.opened_at else "",
 1409|                 "closed_at":         r.closed_at.isoformat() if r.closed_at else "",
 1410|                 "duration_candles":  r.duration_candles,
 1411|                 "pnl_pips_raw":      round(r.pnl_pips_raw, 1),
 1412|                 "pnl_pips_net":      round(r.pnl_pips_net, 1),
 1413|                 "pnl_rr_raw":        round(r.pnl_rr_raw, 4),
 1414|                 "pnl_rr_net":        round(r.pnl_rr_net, 4),
 1415|                 "slippage_pips":     round(r.slippage_pips, 2),
 1416|                 "spread_pips":       round(r.spread_pips, 2),
 1417|                 "capital_before":    round(r.capital_before, 2),
 1418|                 "capital_after":     round(r.capital_after, 2),
 1419|                 "position_size":     round(r.position_size, 2),
 1420|                 "risk_score":        round(r.risk_score, 4),
 1421|                 "session":           r.session,
 1422|                 "day_of_week":       r.day_of_week,
 1423|                 "hour_of_day":       r.hour_of_day,
 1424|                 "htf_id":            r.htf_id,
 1425|                 "candle_idx":        r.candle_open,
 1426|             }
 1427|             # ── Universe-A canonical features (35-dim, timestamp-keyed batch) ──
 1428|             row.update(r.features)
 1429| 
 1430|             # ── [Zero-Feature WARNING] ────────────────────────────────────────
 1431|             # If the timestamp-keyed batch lookup missed (wrong ts format or
 1432|             # CSV column mismatch), every canonical feature will be 0.0.
 1433|             # Detecting this here surfaces the problem in the log rather than
 1434|             # silently writing a useless all-zero row.
 1435|             _zero_count = sum(1 for v in r.features.values() if v == 0.0)
 1436|             if _zero_count > len(r.features) // 2:
 1437|                 self.log.warning(
 1438|                     "ZERO FEATURES | trade=%s candle_open=%d "
 1439|                     "zero_count=%d/%d — batch timestamp lookup likely missed. "
 1440|                     "live_atr=%.6g (should be non-zero if engine is healthy).",
 1441|                     r.trade_id, r.candle_open,
 1442|                     _zero_count, len(r.features),
 1443|                     r.live_atr,
 1444|                 )
 1445| 
 1446|             # ── Universe-B live audit columns (always from engine state) ─────
 1447|             # These are guaranteed non-zero whenever a trade fires because they
 1448|             # come directly from CRTEngine.get_live_metrics(), not a batch array.
 1449|             # live_atr lets you cross-check: sl_distance ≈ sl_atr_buffer × live_atr.
 1450|             row["live_atr"]             = round(r.live_atr,             8)
 1451|             row["live_ema_fast"]        = round(r.live_ema_fast,        8)
 1452|             row["live_ema_slow"]        = round(r.live_ema_slow,        8)
 1453|             row["cached_retest_depth"]  = round(r.cached_retest_depth,  6)
 1454|             row["cached_body_ratio"]    = round(r.cached_body_ratio,    6)
 1455|             row["cached_disp_strength"] = round(r.cached_disp_strength, 6)
 1456|             row["cached_session"]       = r.cached_session
 1457|             row["cached_double_sweep"]  = int(r.cached_double_sweep)
 1458|             # ── BitNet adaptive-threshold audit ──────────────────────────────
 1459|             row["bitnet_score_at_entry"]    = round(r.bitnet_score_at_entry, 6)
 1460|             row["bitnet_decision_at_entry"] = r.bitnet_decision_at_entry
 1461|             row["config_version"]       = r.config_version
 1462|             row["shadow_used"]          = int(r.shadow_used)
 1463|             row["cost_model_id"]        = r.cost_model_id
 1464|             row["cost_model_params_hash"] = r.cost_model_params_hash
 1465|             row["risk_denominator_id"]  = r.risk_denominator_id
 1466|             # ── [CH-measurement-basis-declaration] ───────────────────────────
 1467|             row["walk_kernel"]          = r.walk_kernel
 1468|             row["reference_level"]      = r.reference_level
 1469|             row["fill_model_id"]        = r.fill_model_id
 1470|             row["tie_break"]            = r.tie_break
 1471|             row["sl_refloored"]         = int(r.sl_refloored)
 1472|             # ── [Phase 3] Closed identity chain — trailing additive columns ─────
 1473|             # Appended AFTER every pre-existing column (incl. the feature block), so a
 1474|             # positional reader sees zero shifts; by-header readers pick them up by name.
 1475|             row["candidate_id"]        = r.candidate_id
 1476|             row["execution_intent_id"] = r.execution_intent_id
 1477|             rows.append(row)
 1478|         return rows

### runtime.backtest_v2:ReportWriter._write_events  (src/runtime/backtest_v2.py:2154-2168)
 2154|     def _write_events(self, events: list[dict], run_id: Optional[str] = None,
 2155|                       run_identity: Optional[dict] = None) -> str:
 2156|         if not events:
 2157|             return ""
 2158|         p = self.output_dir / f"{self.instrument}_events.jsonl"
 2159|         with open(p, "w", encoding="utf-8") as f:
 2160|             for ev in events:
 2161|                 if run_id is not None:
 2162|                     _rec = dict(ev, run_id=run_id)
 2163|                     if run_identity:  # [EFAP] status carrier on every event line
 2164|                         _rec["identity_status"] = run_identity.get("identity_status", "UNVERIFIED")
 2165|                 else:
 2166|                     _rec = ev
 2167|                 f.write(json.dumps(_rec) + "\n")
 2168|         return str(p)

### runtime.backtest_v2:ReportWriter._write_report  (src/runtime/backtest_v2.py:2170-2267)
 2170|     def _write_report(self, m: BacktestMetrics, cost_model_id: str = "",
 2171|                       run_identity: Optional[dict] = None) -> str:
 2172|         d = m.distribution
 2173|         cost = d.get("cost_analysis", {})
 2174|         cap  = m.capital_curve
 2175| 
 2176|         lines = [
 2177|             "═" * 65,
 2178|             f"  CRT ENGINE BACKTEST v2 — {m.instrument}",
 2179|             "═" * 65,
 2180|             "",
 2181|             "── COVERAGE ──────────────────────────────────────────────────",
 2182|             f"  Total candles:               {m.total_candles:>10,}",
 2183|             f"  Session gap resets:          {m.gap_resets:>10,}",
 2184|             f"  Total setups:                {m.total_setups:>10,}",
 2185|             f"  Approved / Rejected:         {m.approved_trades:>5,} / {m.rejected_trades:<5,}",
 2186|             f"  Approval rate:               {m.approval_rate:>10.1%}",
 2187|             "",
 2188|             "── PERFORMANCE (NET of costs) ────────────────────────────────",
 2189|             f"  Win rate:                    {m.win_rate:>10.1%}",
 2190|             f"  Avg RR (net):                {m.avg_rr_net:>10.2f}R",
 2191|             f"  Total PnL raw/net:           {m.total_pnl_rr_raw:>+6.2f}R / {m.total_pnl_rr_net:>+6.2f}R",
 2192|             f"  Cost drag:                   {m.total_pnl_rr_raw - m.total_pnl_rr_net:>+10.2f}R",
 2193|             f"  TP1 / TP2 hit rate:          {m.tp1_hits/max(m.approved_trades,1):.1%} / {m.tp2_hits/max(m.approved_trades,1):.1%}",
 2194|             "",
 2195|             "── RISK ──────────────────────────────────────────────────────",
 2196|             f"  Max drawdown (R):            {m.max_drawdown_rr:>10.2f}R",
 2197|             f"  Max drawdown (% equity):     {m.max_drawdown_pct:>10.1%}",
 2198|             f"  Max win / loss streak:       {m.max_win_streak:>4} / {m.max_loss_streak:<4}",
 2199|             f"  Avg trade duration:          {m.avg_trade_duration:>10.1f} candles",
 2200|             "",
 2201|             "── CAPITAL CURVE ─────────────────────────────────────────────",
 2202|             f"  Starting capital:            {cap.get('initial_capital', 0):>10,.0f}",
 2203|             f"  Final capital:               {cap.get('final_capital', 0):>10,.0f}",
 2204|             f"  Total return:                {cap.get('total_return_pct', 0):>10.1%}",
 2205|             "",
 2206|             "── TRADE COSTS ───────────────────────────────────────────────",
 2207|             f"  Total slippage:              {cost.get('total_slippage_pips', 0):>10.1f} pips",
 2208|             f"  Total spread:                {cost.get('total_spread_pips', 0):>10.1f} pips",
 2209|             f"  Avg cost per trade:          {cost.get('avg_cost_per_trade', 0):>10.1f} pips",
 2210|             f"  Raw vs Net PnL delta:        {cost.get('raw_vs_net_pnl_rr_delta', 0):>+10.2f}R",
 2211|             f"  Cost model applied:          {cost_model_id or '(unset)'}",
 2212|             "",
 2213|             "── SESSION BREAKDOWN ─────────────────────────────────────────",
 2214|         ]
 2215|         if run_identity:
 2216|             # ── [EFAP run-identity] header block (stamped verbatim; never recomputed) ──
 2217|             _idh = [
 2218|                 "",
 2219|                 "── RUN IDENTITY (EFAP) ────────────────────────────────────────",
 2220|                 f"  run_id:               {run_identity.get('run_id', '')}",
 2221|                 f"  config_version:       {run_identity.get('config_version', '')}",
 2222|                 f"  config_hash:          {run_identity.get('config_hash', '')}",
 2223|                 f"  dataset_hash:         {run_identity.get('dataset_hash', '')}",
 2224|                 f"  artifact_timestamp:   {run_identity.get('artifact_timestamp', '')}",
 2225|                 f"  identity_status:      {run_identity.get('identity_status', 'UNVERIFIED')}",
 2226|             ]
 2227|             lines[3:3] = _idh
 2228|         for sess, stats in sorted(d.get("session_breakdown", {}).items()):
 2229|             lines.append(
 2230|                 f"  {sess:<12} {stats['trades']:>4} trades  "
 2231|                 f"WR={stats['win_rate']:.0%}  PnL={stats['pnl_rr']:>+6.2f}R"
 2232|             )
 2233| 
 2234|         lines += ["", "── DAY OF WEEK ───────────────────────────────────────────────"]
 2235|         for day, stats in d.get("day_of_week_breakdown", {}).items():
 2236|             lines.append(
 2237|                 f"  {day:<12} {stats['trades']:>4} trades  "
 2238|                 f"WR={stats['win_rate']:.0%}  PnL={stats['pnl_rr']:>+6.2f}R"
 2239|             )
 2240| 
 2241|         corr = d.get("score_outcome_corr", 0)
 2242|         cluster = d.get("loss_clustering_score", 0)
 2243|         lines += [
 2244|             "",
 2245|             "── SIGNAL QUALITY ────────────────────────────────────────────",
 2246|             f"  Score→outcome correlation:   {corr:>10.3f}  (>0.2 = score predictive)",
 2247|             f"  Loss clustering score:       {cluster:>10.3f}  (<0.3 = well dispersed)",
 2248|         ]
 2249| 
 2250|         lines += ["", "── REJECTION BREAKDOWN ───────────────────────────────────────"]
 2251|         for reason, count in sorted(m.rejection_reasons.items(), key=lambda x: -x[1]):
 2252|             pct = count / m.rejected_trades if m.rejected_trades > 0 else 0
 2253|             lines.append(f"  {reason:<38} {count:>5} ({pct:.1%})")
 2254| 
 2255|         lines += ["", "── MONTHLY PnL ───────────────────────────────────────────────"]
 2256|         for month in sorted(m.monthly_pnl.keys()):
 2257|             pnl = m.monthly_pnl[month]
 2258|             bar = "█" * max(0, int(abs(pnl)))
 2259|             lines.append(f"  {month}  {'+'if pnl>=0 else '-'}{abs(pnl):.2f}R  {bar}")
 2260| 
 2261|         lines += ["", "═" * 65]
 2262| 
 2263|         text = "\n".join(lines)
 2264|         p = self.output_dir / f"{self.instrument}_report.txt"
 2265|         with open(p, "w", encoding="utf-8") as f:
 2266|             f.write(text)
 2267|         return str(p)

### runtime.backtest_v2:ReportWriter._write_run_manifest  (src/runtime/backtest_v2.py:2010-2016)
 2010|     def _write_run_manifest(self, manifest: dict) -> str:
 2011|         """[CH-run-identity-range-folder-manifest] pure sink: write the per-run
 2012|         `run_manifest.json` pointer verbatim (never recompute a signed field here)."""
 2013|         p = self.output_dir / "run_manifest.json"
 2014|         with open(p, "w", encoding="utf-8") as f:
 2015|             json.dump(manifest, f, indent=2, default=str)
 2016|         return str(p)
TRIVIAL (omitted, <= 4 lines): CRTEngine.dump_telemetry

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0262 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0262 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [core.engine_runner] (authority: CLAUDE.md 1, 4 (mandatory engines); F-037, F-070)
  - EXPECTED_ENGINES = {crt, gaussian, zone_gate, rr}; all four are mandatory.
  - Fusion is gated by weighted completeness; a missing engine must not produce silent partial fusion.
  - EngineRunner is the scoring/filter authority; the planner only consumes its outputs.
  [core.fusion_engine] (authority: CLAUDE.md 1 (scores fused under a weighted-completeness gate))
  - Fuses the four engine scores under a weighted-completeness gate.
  - Weights and thresholds are config values, not code literals.
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BacktestRunner._layer_trace_tree_dirty -> EngineRunner.__init__ [i] -> TrapValidatorEngine.__init__ -> EmaMomentumKernel.__init__ -> CandleCommitment.__init__ -> resolve_model -> _identity_feature_schema_dim -> GaussianAdapter.__init__
- Called from: agent.modes.copilot_mode:_engine_run, config_layer.model_resolver:resolve_zone_gate_runtime, config_layer.production_bundle:load_production_bundle, llm_research.forward_tester:run_forward_test, research.model_runners.adapters.fusion_compute:FusionComputeAdapter.__init__
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:BacktestRunner._layer_trace_tree_dirty  (src/runtime/backtest_v2.py:2840-2852)
 2840|     def _layer_trace_tree_dirty() -> bool:
 2841|         """Best-effort `git status --porcelain` non-emptiness — H1/preflight evidence, never
 2842|         fatal. `True` (conservative) on any failure so a check-failure never silently reads as
 2843|         clean."""
 2844|         try:
 2845|             import subprocess
 2846| 
 2847|             out = subprocess.run(
 2848|                 ["git", "status", "--porcelain"], capture_output=True, text=True, timeout=5,
 2849|             )
 2850|             return bool(out.stdout.strip()) if out.returncode == 0 else True
 2851|         except Exception:  # noqa: BLE001
 2852|             return True

### core.engine_runner:EngineRunner.__init__  (src/core/engine_runner.py:355-546)
  355|     def __init__(self, config: dict):
  356|         if not isinstance(config, dict):
  357|             raise TypeError("EngineRunner requires a dict config. Got: %s" % type(config))
  358|         # EPIC-84 STORY-84.2: every engine_runner key is required up front — no literal defaults.
  359|         require_all(config, _ENGINE_RUNNER_REQUIRED_KEYS,
  360|                     section_name="engine_runner", consumer="EngineRunner")
  361|         self.config = config
  362| 
  363|         self.adapter = TrapValidatorEngine(config)
  364|         # Fusion slot is EmaMomentumKernel. The NB classifier is nb_outcome_classifier,
  365|         # not this slot. gaussian_shadow stays an attribute so callers can read it;
  366|         # the fixed slot never constructs a shadow engine.
  367|         self.gaussian = EmaMomentumKernel(config)
  368|         self.gaussian_shadow = None
  369|         self.rr = CandleCommitment(config)
  370|         # Contract B (trained rr_fusion): default inert / shadow-only.
  371|         # Only mutates the RR fusion slot when engine_runner.rr_fusion.enabled=true
  372|         # (authority: F-038 disabled on active config; do not re-enable without ΔG001).
  373|         self.rr_fusion = None
  374|         self._rr_fusion_enabled = False
  375| 
  376|         rr_fusion_cfg = _cfg_require(config, "rr_fusion", "engine_runner")
  377|         # F-038 Fix A (configurable): when true, feed rr_fusion the FULL canonical feature vector
  378|         # (via RRFusionLayer.score) instead of the 3-feature score_dict stub that starves the model
  379|         # (→ confidence≈1e-88 → 100% gaussian bypass). Required key (EPIC-84: no soft default).
  380|         self._rr_fusion_full_vector = bool(require(
  381|             rr_fusion_cfg, "full_feature_vector",
  382|             section_name="engine_runner.rr_fusion", consumer="EngineRunner",
  383|         ))
  384|         self._rr_resolved = None
  385|         if bool(_cfg_require(rr_fusion_cfg, "enabled", "engine_runner.rr_fusion")):
  386|             if RRFusionLayer is None:
  387|                 logger.warning("EngineRunner: rr_fusion requested but import failed: %s", _RR_FUSION_IMPORT_ERROR)
  388|             else:
  389|                 try:
  390|                     # Phase 0: resolve identity/registry; load still uses HOW model_path
  391|                     # (registry active model_file may differ from rr_model.json alias — no silent swap).
  392|                     _rr_how = str(_cfg_require(rr_fusion_cfg, "model_path", "engine_runner.rr_fusion"))
  393|                     try:
  394|                         from config_layer.model_resolver import resolve_model as _resolve_model
  395|                         self._rr_resolved = _resolve_model(
  396|                             "rr",
  397|                             how_path=_rr_how,
  398|                             require_artifact=False,
  399|                             require_how_match=False,
  400|                             require_identity_parity=True,
  401|                         )
  402|                         if (
  403|                             self._rr_resolved.artifact_path is not None
  404|                             and self._rr_resolved.how_path is not None
  405|                             and self._rr_resolved.artifact_path != self._rr_resolved.how_path
  406|                         ):
  407|                             logger.warning(
  408|                                 "EngineRunner: rr_fusion HOW path %s != registry artifact %s "
  409|                                 "(loading HOW path; unify under ModelPaths later)",
  410|                                 self._rr_resolved.how_path,
  411|                                 self._rr_resolved.artifact_path,
  412|                             )
  413|                     except Exception as _res_exc:
  414|                         logger.warning("EngineRunner: rr resolve failed (non-fatal while enabled): %s", _res_exc)
  415|                     self.rr_fusion = RRFusionLayer(
  416|                         model_path=_rr_how,
  417|                         threshold=float(_cfg_require(rr_fusion_cfg, "threshold", "engine_runner.rr_fusion")),
  418|                         enabled=True,
  419|                     )
  420|                     self._rr_fusion_enabled = bool(self.rr_fusion.is_loaded)
  421|                     if self.rr_fusion.is_loaded:
  422|                         logger.info("EngineRunner: rr_fusion enabled")
  423|                     else:
  424|                         logger.warning(
  425|                             "EngineRunner: rr_fusion configured but model not loaded: %s",
  426|                             self.rr_fusion.load_error,
  427|                         )
  428|                 except Exception as exc:
  429|                     logger.warning("EngineRunner: rr_fusion initialization failed: %s", exc)
  430|                     self.rr_fusion = None
  431| 
  432|         # Wrap GaussianEngine in GaussianAdapter so FusionEngine.evaluate()
  433|         # uses a real scorer instead of a neutral 0.5 stub.
  434|         self._gaussian_adapter = GaussianAdapter(self.gaussian)
  435| 
  436|         # Convergence layer — injected into FusionEngine.compute().
  437|         # Config-first: stability/threshold BEHAVIORAL knobs read fail-fast from the
  438|         # convergence_controller section (window_size stays an engine_runner knob).
  439|         convergence_window = int(_cfg_require(config, "convergence_window", "engine_runner"))
  440|         self._convergence = ConvergenceController.from_prod_config(window_size=convergence_window)
  441| 
  442|         _fusion_cfg_dict = _cfg_require(config, "fusion_engine", "engine_runner")
  443|         from core.fusion_engine import FusionConfig
  444|         # EPIC-84 STORY-84.2: one strict read of the whole fusion_engine section (all 18 keys,
  445|         # incl. weight_strategy_consensus + regime_fusion_weights, formerly dataclass defaults).
  446|         _fusion_config = FusionConfig.from_section(_fusion_cfg_dict)
  447|         self.fusion = FusionEngine(
  448|             gaussian_adapter=self._gaussian_adapter,
  449|             convergence_controller=self._convergence,
  450|             config=_fusion_config,
  451|         )
  452| 
  453|         self.decision = DecisionEngine(config)
  454|         self.collector = Collector()
  455| 
  456|         from config_layer.production_config import PROD_VERSION as _pv
  457|         logger.info("Production config version: %s", _pv)
  458| 
  459|         dual_cfg = _cfg_require(config, "dual_engine", "engine_runner")
  460|         self.dual_cfg = dual_cfg  # no fallback — all keys must be in JSON
  461| 
  462|         self._fusion_use_evaluate = bool(_cfg_require(config, "fusion_use_evaluate", "engine_runner"))
  463|         self._fusion_compare_evaluate = bool(_cfg_require(config, "fusion_compare_evaluate", "engine_runner"))
  464| 
  465|         # BitNet zone gate — path derived via ModelResolver (Phase 0):
  466|         # registry active.model_file + ModelPaths layout + WHO identity parity;
  467|         # HOW feature_cluster_similarity_registry_path must match the resolved artifact (fail-closed).
  468|         # feature_cluster_similarity BEHAVIORAL knobs (top_k / cluster_min_n / cluster_spread_max) are
  469|         # read fail-fast from the nested engine_runner.feature_cluster_similarity section (§6.5 A1 rule).
  470|         feature_cluster_similarity_registry_path = str(_cfg_require(config, "feature_cluster_similarity_registry_path", "engine_runner"))
  471|         from config_layer.model_resolver import resolve_zone_gate_runtime
  472|         self._zone_resolved = resolve_zone_gate_runtime(how_path=feature_cluster_similarity_registry_path)
  473|         feature_cluster_similarity_registry_path = str(self._zone_resolved.require_artifact())
  474|         _feature_cluster_similarity_min_samples  = int(_cfg_require(config, "feature_cluster_similarity_min_samples", "engine_runner"))
  475|         _zone_gate_cfg     = _cfg_require(config, "feature_cluster_similarity", "engine_runner")
  476|         _zone_top_k        = int(_cfg_require(_zone_gate_cfg, "top_k", "engine_runner.feature_cluster_similarity"))
  477|         self._zone_gate = get_zone_gate(
  478|             feature_cluster_similarity_registry_path, min_samples=_feature_cluster_similarity_min_samples, top_n=_zone_top_k,
  479|         )
  480| 
  481|         # [IC-007 / PLAN-002] engines-path CRT component weights (sweep, breakout, retest, time).
  482|         # HOW-owned via the crt_engine section (unhashed defaults layer); strict read — a missing
  483|         # key is an error (§6.5 no-silent-defaults). DISTINCT identity from CRTConfig.
  484|         # risk_score_weights (RiskScore.final) and conf_weights — never alias.
  485|         from config_layer.production_config import get_prod_section as _get_prod_section
  486|         _crt_sec = _get_prod_section("crt_engine")
  487|         if "score_component_weights" not in _crt_sec:
  488|             raise KeyError(
  489|                 "crt_engine.score_component_weights missing from production config "
  490|                 "(PLAN-002 strict HOW key — no silent CODE default in production)"
  491|             )
  492|         _scw = _crt_sec["score_component_weights"]
  493|         if not isinstance(_scw, (list, tuple)) or len(_scw) != 4 or any(
  494|             isinstance(c, bool) or not isinstance(c, (int, float))
  495|             or not math.isfinite(float(c)) or float(c) < 0.0
  496|             for c in _scw
  497|         ):
  498|             raise ValueError(
  499|                 f"crt_engine.score_component_weights must be 4 finite non-negative reals, got {_scw!r}"
  500|             )
  501|         self._score_component_weights = tuple(float(c) for c in _scw)
  502| 
  503|         # Observability + adaptive control
  504|         debug_mode = bool(_cfg_require(config, "debug_mode", "engine_runner"))
  505|         # Config-first: the three leak-detection thresholds read fail-fast from the
  506|         # signal_audit section (§6.5 A1); debug_mode stays engine_runner-scoped.
  507|         self._audit      = SignalAuditRecorder.from_prod_config(debug_mode=debug_mode)
  508|         # Config-first: theta bounds / min-history / fusion-percentile read fail-fast from the
  509|         # acceptance_controller section (merged into the base engine config).
  510|         self._acceptance = AcceptanceController.from_prod_config(config)
  511|         # RegimeGovernor = Step-6 signal-quality filter (canonical name; class is UltronGovernor).
  512|         # ultron_gate_enabled controls RegimeGovernor, NOT UltronRiskGate (capital protection layer).
  513|         # Config-first: BEHAVIORAL knobs read fail-fast from the regime_governor section.
  514|         self._regime_governor = RegimeGovernor.from_prod_config()
  515|         self._regime_governor_enabled = bool(_cfg_require(config, "ultron_gate_enabled", "engine_runner"))
  516| 
  517|         # SignalBeliefTracker gate — accumulates post-fusion conviction over consecutive candles.
  518|         # Registry injected by BacktestRunner/LiveRunner — EngineRunner reads only, never owns.
  519|         _belief_cfg = config["signal_belief"]
  520|         self._belief_enabled = bool(require(
  521|             _belief_cfg, "enabled",
  522|             section_name="engine_runner.signal_belief", consumer="EngineRunner",
  523|         ))
  524| 
  525|         # ── Cognitive Bus (async, advisory only — steps 8-10) ─────────────────
  526|         # Runs in a background daemon thread. NEVER blocks the execution path.
  527|         # Cognitive output is written to logs/cognitive_telemetry.jsonl only.
  528|         # The "cognitive" key is NOT in the run() return dict.
  529|         self._cognitive_bus: Optional["CognitiveBus"] = None
  530|         # M2 — last emitted regime, for on-change REGIME_CLASSIFICATION telemetry.
  531|         self._last_regime: Optional[str] = None
  532|         _cognitive_cfg = config["cognitive_layer"]
  533|         if bool(require(
  534|             _cognitive_cfg, "enabled",
  535|             section_name="engine_runner.cognitive_layer", consumer="EngineRunner",
  536|         )):
  537|             try:
  538|                 from cognitive.cognitive_bus import CognitiveBus as _CognitiveBus  # noqa
  539|                 self._cognitive_bus = _CognitiveBus(config)
  540|                 self._cognitive_bus.start()
  541|                 logger.info("EngineRunner: CognitiveBus started")
  542|             except Exception as _cbus_exc:
  543|                 logger.warning(
  544|                     "EngineRunner: CognitiveBus init failed (non-blocking): %s",
  545|                     _cbus_exc,
  546|                 )

### engines.trap_validator_engine:TrapValidatorEngine.__init__  (src/engines/trap_validator_engine.py:34-53)
   34|     def __init__(self, config: dict):
   35|         """EPIC-84: min_atr/allowed_sessions used to fall back to code literals
   36|         (0.0005 / [asia, london, new_york]) if absent from `config`.
   37| 
   38|         `config` here is NOT the full production config — engine_runner.py's
   39|         real caller (backtest_v2.py: `_er_cfg = dict(get_prod_section(
   40|         "engine_runner"))`) passes the FLATTENED `engine_runner` section, so
   41|         these two keys are read at `config`'s top level, matching
   42|         `configs/production/*.json`'s `engine_runner.min_atr` /
   43|         `engine_runner.allowed_sessions` — both of which are ALREADY declared
   44|         there (0.0003 / [london, new_york, overlap], not the old code
   45|         literals, which never actually fired on this call path). No new
   46|         config declaration was needed for this fix.
   47|         """
   48|         from config_layer.strict_config import require_all
   49|         self.config = config
   50|         cfg = require_all(config, self._CFG_KEYS, section_name="engine_runner",
   51|                           consumer="TrapValidatorEngine")
   52|         self.min_atr = cfg["min_atr"]
   53|         self.allowed_sessions = cfg["allowed_sessions"]

### engines.ema_momentum_kernel:EmaMomentumKernel.__init__  (src/engines/ema_momentum_kernel.py:221-269)
  221|     def __init__(self, config: dict, *, instrument: Optional[str] = None,
  222|                  preload_registry: bool = False):
  223|         self.config = config
  224|         # EPIC-84: L-C flagged this instrument fallback as BLOCKED (real callers outside
  225|         # this lane's ownership omitted instrument=). A concurrent session (a3fe94e) fixed
  226|         # it for real: made this strict AND threaded instrument through every real caller
  227|         # (live_engine_hook.py, backtest_v2.py's run_backtest(), backtest_bitnet.py's
  228|         # run_backtest()) plus the 4 collateral test-fixture breaks that caused. L-C's own
  229|         # BLOCKED note is superseded by that fix, not by this lane.
  230|         _resolved_instrument = instrument or (config.get("instrument") if isinstance(config, dict) else None)
  231|         if not _resolved_instrument:
  232|             raise ValueError(
  233|                 "EmaMomentumKernel: no instrument supplied — pass instrument=<symbol> "
  234|                 "or include config['instrument']. No default is substituted (T-11 "
  235|                 "no-silent-fallback rule): a fabricated instrument would load the wrong "
  236|                 "Gaussian registry entry (mu/sigma) for this symbol."
  237|             )
  238|         self._instrument: str = _resolved_instrument
  239|         self._registry: Optional[GaussianRegistry] = None
  240|         self._loaded_version: Optional[str] = None
  241|         # P1 2026-07-22: cache load outcome so a failed lookup (e.g. XAUUSD with
  242|         # no __active__ pointer) is NOT re-attempted on every compute() candle.
  243|         # Prior bug: `_registry is None` was both "never tried" and "tried+failed",
  244|         # which produced a per-bar registry retry storm (~47k warnings on XAUUSD).
  245|         # Re-attempt only when RegistryWatcher sees an mtime advance (promotion).
  246|         self._registry_resolved: bool = False
  247|         self._registry_load_error: Optional[str] = None
  248| 
  249|         self._mu_override: Optional[float] = (
  250|             float(config["gaussian_mu"]) if "gaussian_mu" in config else None
  251|         )
  252|         self._sigma_override: Optional[float] = (
  253|             float(config["gaussian_sigma"]) if "gaussian_sigma" in config else None
  254|         )
  255| 
  256|         # Hot-reload: watches gaussian_registry.json mtime; reload fires once
  257|         # per advancement at the next compute() call. Lets a successful
  258|         # promote_gaussian() take effect mid-session without process restart.
  259|         # EPIC-84 KEPT: GAUSSIAN_REGISTRY_PATH is ModelPaths.GAUSSIAN_REGISTRY,
  260|         # the canonical, centrally-owned artifact location (same pattern as
  261|         # live_engine.BitNetZoneGate's T-22-adjudicated ZONE_REGISTRY_PATH) —
  262|         # not an arbitrary magic literal. An explicit config override still wins.
  263|         self._watcher = RegistryWatcher(
  264|             config.get("gaussian_registry_path", GAUSSIAN_REGISTRY_PATH)
  265|         )
  266| 
  267|         if preload_registry:
  268|             self._load_registry()
  269|             self._watcher.mark_loaded()

### config_layer.model_resolver:resolve_model  (src/config_layer/model_resolver.py:246-367)
  246| def resolve_model(
  247|     family: str,
  248|     *,
  249|     instrument: Optional[str] = None,
  250|     how_path: str | Path | None = None,
  251|     require_artifact: bool = False,
  252|     require_how_match: bool = False,
  253|     require_identity_parity: bool = True,
  254|     repo_root: Path | None = None,
  255| ) -> ResolvedModel:
  256|     """
  257|     Resolve a model family to its registry-active artifact.
  258| 
  259|     Parameters
  260|     ----------
  261|     family :
  262|         One of feature_cluster_similarity | rr | rr_fusion | ema_momentum_kernel | bitnet | tradenet.
  263|     instrument :
  264|         Optional instrument key (ema_momentum_kernel ``__active__`` map).
  265|     how_path :
  266|         Production config path claim; when ``require_how_match`` and set, must
  267|         equal the resolved artifact path (normalized).
  268|     require_artifact :
  269|         If True, missing artifact raises ModelResolveError.
  270|     require_how_match :
  271|         If True and how_path set, HOW must equal artifact (ZoneGate spine path).
  272|     require_identity_parity :
  273|         If True and active_models.yaml has identity for this family, version
  274|         must match registry active (WHO mirror).
  275|     """
  276|     root = (repo_root or _REPO_ROOT).resolve()
  277|     fam = family.strip().lower()
  278|     if fam not in _REGISTRY_PATH:
  279|         raise ModelResolveError(
  280|             f"unknown model family {family!r}; "
  281|             f"expected one of {sorted(_REGISTRY_PATH)}"
  282|         )
  283| 
  284|     reg_rel = _REGISTRY_PATH[fam]
  285|     reg_path = _norm(reg_rel, repo_root=root)
  286|     assert reg_path is not None
  287|     reg = _load_json(reg_path)
  288| 
  289|     per_inst = fam == "ema_momentum_kernel"
  290|     version = _registry_active_version(reg, instrument=instrument, per_instrument=per_inst)
  291| 
  292|     artifact: Optional[Path] = None
  293|     if version:
  294|         artifact = _artifact_from_entry(reg, version, repo_root=root)
  295| 
  296|     # Identity (WHO) — optional file, parity when present
  297|     identity_parity = False
  298|     spine_wired = False
  299|     uses_ckpt = False
  300|     schema_dim: Optional[int] = None
  301|     yaml_key = _IDENTITY_YAML_KEY[fam]
  302|     ident: dict = {}
  303|     try:
  304|         doc = _load_identity_doc(root)
  305|         entry = doc.get(yaml_key) or {}
  306|         if isinstance(entry, dict):
  307|             ident = entry.get("identity") or {}
  308|     except ModelResolveError:
  309|         if require_identity_parity:
  310|             raise
  311|         ident = {}
  312| 
  313|     if ident:
  314|         ex = _identity_execution_block(ident)
  315|         spine_wired = bool(ex.get("runtime_enabled", ex.get("wired", False)))
  316|         uses_ckpt = bool(ex.get("uses_trained_checkpoint", False))
  317|         id_ver = _identity_selected_version(ident, instrument=instrument)
  318|         if require_identity_parity and id_ver is not None and version is not None:
  319|             if id_ver != version:
  320|                 raise ModelResolveError(
  321|                     f"identity/registry version mismatch for {fam}: "
  322|                     f"identity.selection={id_ver!r} registry={version!r}"
  323|                 )
  324|             identity_parity = True
  325|         elif require_identity_parity and id_ver is None and version is None:
  326|             identity_parity = True  # bitnet empty both sides
  327|         elif require_identity_parity and id_ver is None and version is not None:
  328|             if fam != "bitnet":
  329|                 raise ModelResolveError(
  330|                     f"identity.selection.version is null but registry has active "
  331|                     f"{version!r} for {fam}"
  332|                 )
  333|             identity_parity = True
  334|         schema_dim = _identity_feature_schema_dim(ident, instrument=instrument)
  335| 
  336|     how_n = _norm(how_path, repo_root=root) if how_path is not None else None
  337| 
  338|     if require_how_match and how_n is not None and artifact is not None:
  339|         if how_n != artifact:
  340|             raise ModelResolveError(
  341|                 f"HOW path diverges from registry-active artifact for {fam}: "
  342|                 f"how={how_n} artifact={artifact}"
  343|             )
  344| 
  345|     if require_artifact:
  346|         if artifact is None or not artifact.exists():
  347|             raise ModelResolveError(
  348|                 f"artifact required but missing for {fam} version={version!r} path={artifact}"
  349|             )
  350| 
  351|     return ResolvedModel(
  352|         family=fam,
  353|         version=version,
  354|         registry_path=reg_path,
  355|         artifact_path=artifact,
  356|         instrument=instrument,
  357|         spine_wired=spine_wired,
  358|         uses_trained_checkpoint=uses_ckpt,
  359|         feature_schema_dim=schema_dim,
  360|         identity_parity=identity_parity,
  361|         how_path=how_n,
  362|         meta={
  363|             "registry_relative": str(reg_rel).replace("\\", "/"),
  364|             "yaml_key": yaml_key,
  365|             "identity_present": bool(ident),
  366|         },
  367|     )

### config_layer.model_resolver:_identity_feature_schema_dim  (src/config_layer/model_resolver.py:226-243)
  226| def _identity_feature_schema_dim(ident: dict, *, instrument: Optional[str]) -> Optional[int]:
  227|     sel = _identity_selection_block(ident)
  228|     if not isinstance(sel, dict):
  229|         return None
  230|     if "feature_schema_dim" in sel and sel["feature_schema_dim"] is not None:
  231|         return int(sel["feature_schema_dim"])
  232|     by_inst = sel.get("by_instrument") if isinstance(sel.get("by_instrument"), dict) else None
  233|     if by_inst is None and "version" not in sel:
  234|         by_inst = sel  # v2.2 bare map
  235|     if isinstance(by_inst, dict):
  236|         key = instrument if instrument and instrument in by_inst else None
  237|         if key is None and by_inst:
  238|             key = sorted(by_inst.keys())[0]
  239|         if key is not None:
  240|             entry = by_inst[key]
  241|             if isinstance(entry, dict) and entry.get("feature_schema_dim") is not None:
  242|                 return int(entry["feature_schema_dim"])
  243|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- core.engine_runner:_cfg_require  src/core/engine_runner.py:148  `def _cfg_require(cfg: dict, key: str, section: str = "") -> object:`  - Strict config accessor — raises KeyError if key is absent.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.rr.rr_fusion:RRFusionLayer.__init__  src/config_layer/rr/rr_fusion.py:54  `def __init__(`
- core.fusion_engine:FusionEngine.__init__  src/core/fusion_engine.py:308  `def __init__(`
- core.decision_engine:DecisionEngine.__init__  src/core/decision_engine.py:107  `def __init__(self, config=None, fallback_n: int | None = None):`
- core.collector:Collector.__init__  src/core/collector.py:197  `def __init__(self):`
- config_layer.model_resolver:resolve_zone_gate_runtime  src/config_layer/model_resolver.py:370  `def resolve_zone_gate_runtime(`  - Spine helper: resolve ZoneGate with fail-closed artifact + HOW parity.
- engines.live_engine:get_zone_gate  src/engines/live_engine.py:415  `def get_zone_gate(`  - Get (or create) the singleton BitNetZoneGate.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- cognitive.cognitive_bus:CognitiveBus.__init__  src/cognitive/cognitive_bus.py:84  `def __init__(self, config: dict) -> None:`
- config_layer.model_resolver:ResolvedModel.require_artifact  src/config_layer/model_resolver.py:68  `def require_artifact(self) -> Path:`
TRIVIAL (omitted, <= 4 lines): CandleCommitment.__init__, GaussianAdapter.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.from_section[6]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0264 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0264 (tier A) - root runtime.backtest_v2:MultiInstrumentRunner.run_all
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiInstrumentRunner.run_all -> MultiInstrumentRunner._infer -> BacktestConfig.from_prod_config -> _cost_params_hash -> MultiInstrumentRunner._write_aggregate
- Called from: runtime.backtest_v2:main
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:MultiInstrumentRunner.run_all  (src/runtime/backtest_v2.py:4701-4752)
 4701|     def run_all(self) -> list[BacktestMetrics]:
 4702|         csv_files = sorted(self.data_dir.glob("*.csv"))
 4703|         if not csv_files:
 4704|             bt_log.warning(f"No CSVs in {self.data_dir}")
 4705|             return []
 4706| 
 4707|         # L2+L3 pre-flight over the whole universe (single pass): per-file integrity
 4708|         # plus cross-file checks (exact-duplicate REJECT, overlap WARN). The returned
 4709|         # decision map is the per-file gate — REJECT files are skipped, never aborting
 4710|         # the batch.
 4711|         decisions = validate_universe(str(self.data_dir))["decisions"]
 4712| 
 4713|         results = []
 4714|         for csv_path in csv_files:
 4715|             instrument = self._infer(csv_path.stem)
 4716|             cfg = (
 4717|             BacktestConfig(**vars(self.bt_config))
 4718|             if self.bt_config is not None
 4719|             else BacktestConfig.from_prod_config(
 4720|                 instrument=instrument,
 4721|                 pip_size=self.INSTRUMENT_PIP.get(instrument, 0.0001),
 4722|                 scorer_mode="calibrated",
 4723|                 allow_router_crt_config=False,
 4724|                 strategy_id="",
 4725|             )
 4726|         )
 4727|             cfg.instrument = instrument
 4728|             cfg.pip_size   = self.INSTRUMENT_PIP.get(instrument, 0.0001)
 4729| 
 4730|             decision = decisions.get(str(csv_path), DatasetDecision.APPROVE.value)
 4731|             if decision == DatasetDecision.REJECT.value:
 4732|                 bt_log.error("[dataset_integrity] REJECT %s (%s) — skipping instrument.",
 4733|                              csv_path, instrument)
 4734|                 continue
 4735|             if decision == DatasetDecision.WARN.value:
 4736|                 bt_log.warning("[dataset_integrity] WARN %s (%s) — running with report.",
 4737|                                csv_path, instrument)
 4738| 
 4739|             try:
 4740|                 loader = CandleLoader(str(csv_path), instrument)
 4741|                 runner = BacktestRunner(cfg, csv_path=str(csv_path))
 4742|                 m = runner.run(
 4743|                     loader.stream(), loader.count(),
 4744|                     str(self.output_dir / instrument),
 4745|                 )
 4746|                 results.append(m)
 4747|             except Exception as e:
 4748|                 bt_log.error(f"{instrument} failed: {e}")
 4749|                 import traceback; traceback.print_exc()
 4750| 
 4751|         self._write_aggregate(results)
 4752|         return results

### runtime.backtest_v2:MultiInstrumentRunner._infer  (src/runtime/backtest_v2.py:4754-4761)
 4754|     def _infer(self, stem: str) -> str:
 4755|         u = stem.upper()
 4756|         for k in self.INSTRUMENT_PIP:
 4757|             if k in u:
 4758|                 return k
 4759|         import re
 4760|         m = re.search(r"([A-Z]{6})", u)
 4761|         return m.group(1) if m else u.split("_")[0]

### runtime.backtest_v2:BacktestConfig.from_prod_config  (src/runtime/backtest_v2.py:318-483)
  318|     def from_prod_config(
  319|         cls,
  320|         instrument: str,
  321|         pip_size: float,
  322|         crt_config: Optional[CRTConfig] = None,
  323|         *,
  324|         scorer_mode: str,
  325|         allow_router_crt_config: bool,
  326|         strategy_id: str,
  327|     ) -> "BacktestConfig":
  328|         """
  329|         Build a BacktestConfig from the production JSON 'backtest' section.
  330| 
  331|         All numeric / bool fields are loaded from
  332|         configs/production/v1_multi_2026_03.json under 'backtest'.
  333|         Raises RuntimeError if the file or section is missing.
  334|         Raises KeyError if any required key is absent.
  335|         """
  336|         import sys, os
  337|         sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
  338|         from config_layer.production_config import get_prod_section
  339| 
  340|         from config_layer.strict_config import require as _req, require_section as _req_section
  341|         from config_layer.production_config import get_full_config_dict as _gfc
  342| 
  343|         cfg = get_prod_section("backtest")
  344| 
  345|         def _bt(key):
  346|             return _req(cfg, key, section_name="backtest", consumer="BacktestConfig")
  347| 
  348|         if not instrument:
  349|             raise ValueError("BacktestConfig: instrument must be a non-empty symbol (EPIC-84).")
  350| 
  351|         required_keys = (
  352|             "htf_candles_per_range", "warmup_candles",
  353|             "slippage_enabled", "slippage_atr_fraction", "slippage_seed",
  354|             "simulated_spread_pct",
  355|             "initial_capital", "risk_pct_per_trade", "use_compounding",
  356|             "gap_reset_enabled", "gap_reset_minutes",
  357|             "event_flush_every",
  358|         )
  359|         missing = [k for k in required_keys if k not in cfg]
  360|         if missing:
  361|             raise KeyError(
  362|                 f"BacktestConfig: missing required keys in 'backtest' section: {missing}. "
  363|                 "Add them to configs/production/v1_multi_2026_03.json."
  364|             )
  365| 
  366|         # [G2] optional, Python-level default — see the field's own docstring above.
  367|         htf_clock_basis = str(_bt("htf_clock_basis"))
  368|         if htf_clock_basis not in ("count", "calendar"):
  369|             raise ValueError(
  370|                 f"BacktestConfig: backtest.htf_clock_basis={htf_clock_basis!r} is not "
  371|                 "one of ('count', 'calendar')."
  372|             )
  373| 
  374|         # [K23 F4] optional bool, Python-level default False (legacy) — see the field's docstring.
  375|         htf_reset_exempt_sweep = _bt("htf_reset_exempt_sweep")
  376|         if not isinstance(htf_reset_exempt_sweep, bool):
  377|             raise ValueError(
  378|                 f"BacktestConfig: backtest.htf_reset_exempt_sweep={htf_reset_exempt_sweep!r} "
  379|                 "must be a JSON boolean."
  380|             )
  381|         # [K23 F3] optional str, Python-level default "displacement" (legacy).
  382|         sl_anchor = _bt("sl_anchor")
  383|         if sl_anchor not in ("displacement", "sweep_extreme"):
  384|             raise ValueError(
  385|                 f"BacktestConfig: backtest.sl_anchor={sl_anchor!r} must be "
  386|                 "'displacement' or 'sweep_extreme'."
  387|             )
  388|         # [K23 F2] optional str, Python-level default "broker_static" (legacy).
  389|         session_window_basis = _bt("session_window_basis")
  390|         if session_window_basis not in ("broker_static", "exchange_local"):
  391|             raise ValueError(
  392|                 f"BacktestConfig: backtest.session_window_basis={session_window_basis!r} must be "
  393|                 "'broker_static' or 'exchange_local'."
  394|             )
  395|         exchange_session_windows = None
  396|         if session_window_basis == "exchange_local":
  397|             if "exchange_session_windows" not in cfg:
  398|                 raise KeyError(
  399|                     "BacktestConfig: session_window_basis='exchange_local' requires "
  400|                     "backtest.exchange_session_windows (no default hours are guessed)."
  401|                 )
  402|             from features.broker_clock import parse_exchange_session_windows
  403|             parse_exchange_session_windows(cfg["exchange_session_windows"])  # fail at LOAD
  404|             exchange_session_windows = dict(cfg["exchange_session_windows"])
  405| 
  406|         # [STORY-83.11 §3.2 keys 2-3] Optional `setup` section (§10 Q1 Option A — NOT `backtest`).
  407|         # Absent entirely = both new keys at default (config_layer.setup.Setup shares this exact
  408|         # validation, kept independently here so BacktestConfig.from_prod_config needs no
  409|         # cross-module dependency, matching every other read in this function).
  410|         # EPIC-84: the `setup` section and its keys are REQUIRED (no legacy defaults).
  411|         setup_cfg = _req_section(_gfc(), "setup", consumer="BacktestConfig")
  412| 
  413|         def _setup(key):
  414|             return _req(setup_cfg, key, section_name="setup", consumer="BacktestConfig")
  415|         target_policy = _setup("target_policy")
  416|         if target_policy not in ("fixed_r", "structural_tp2"):
  417|             raise ValueError(
  418|                 f"BacktestConfig: setup.target_policy={target_policy!r} must be "
  419|                 "'fixed_r' or 'structural_tp2'."
  420|             )
  421|         trade_ttl_candles = _setup("trade_ttl_candles")
  422|         if trade_ttl_candles is not None and (
  423|             not isinstance(trade_ttl_candles, int)
  424|             or isinstance(trade_ttl_candles, bool)
  425|             or trade_ttl_candles < 1
  426|         ):
  427|             raise ValueError(
  428|                 "BacktestConfig: setup.trade_ttl_candles must be an int >= 1 or null, got "
  429|                 f"{trade_ttl_candles!r}."
  430|             )
  431|         decider = _setup("decider")
  432|         if decider not in ("engine", "resolver"):
  433|             raise ValueError(f"BacktestConfig: setup.decider={decider!r} must be 'engine' or 'resolver'.")
  434|         entry_semantics = _setup("entry_semantics")
  435|         if entry_semantics not in ("approval_bar_legacy", "resting_order"):
  436|             raise ValueError(
  437|                 f"BacktestConfig: setup.entry_semantics={entry_semantics!r} must be "
  438|                 "'approval_bar_legacy' or 'resting_order'."
  439|             )
  440|         retest_stop_guard = _setup("retest_stop_guard")
  441|         if not isinstance(retest_stop_guard, bool):
  442|             raise ValueError(
  443|                 f"BacktestConfig: setup.retest_stop_guard must be a JSON boolean, got {retest_stop_guard!r}."
  444|             )
  445| 
  446|         return cls(
  447|             htf_candles_per_range = int(cfg["htf_candles_per_range"]),
  448|             warmup_candles        = int(cfg["warmup_candles"]),
  449|             slippage_enabled      = bool(cfg["slippage_enabled"]),
  450|             slippage_atr_fraction = float(cfg["slippage_atr_fraction"]),
  451|             slippage_seed         = int(cfg["slippage_seed"]),
  452|             simulated_spread_pct  = float(cfg["simulated_spread_pct"]),
  453|             cost_model_id         = BACKTEST_COST_MODEL_ID,
  454|             cost_model_params_hash = _cost_params_hash(
  455|                 bool(cfg["slippage_enabled"]),
  456|                 float(cfg["slippage_atr_fraction"]),
  457|                 int(cfg["slippage_seed"]),
  458|                 float(cfg["simulated_spread_pct"]),
  459|             ),
  460|             initial_capital       = float(cfg["initial_capital"]),
  461|             risk_pct_per_trade    = float(cfg["risk_pct_per_trade"]),
  462|             use_compounding       = bool(cfg["use_compounding"]),
  463|             gap_reset_enabled     = bool(cfg["gap_reset_enabled"]),
  464|             gap_reset_minutes     = int(cfg["gap_reset_minutes"]),
  465|             event_flush_every     = int(cfg["event_flush_every"]),
  466|             instrument            = instrument,
  467|             pip_size              = pip_size,
  468|             crt_config            = crt_config,
  469|             htf_clock_basis       = htf_clock_basis,
  470|             htf_reset_exempt_sweep = htf_reset_exempt_sweep,
  471|             sl_anchor = sl_anchor,
  472|             session_window_basis = session_window_basis,
  473|             exchange_session_windows = exchange_session_windows,
  474|             target_policy = target_policy,
  475|             trade_ttl_candles = trade_ttl_candles,
  476|             decider = decider,
  477|             entry_semantics = entry_semantics,
  478|             retest_stop_guard = retest_stop_guard,
  479|             timeframe = str(_bt("timeframe")),
  480|             scorer_mode = scorer_mode,
  481|             allow_router_crt_config = bool(allow_router_crt_config),
  482|             strategy_id = strategy_id,
  483|         )

### runtime.backtest_v2:_cost_params_hash  (src/runtime/backtest_v2.py:201-217)
  201| def _cost_params_hash(slippage_enabled, slippage_atr_fraction,
  202|                       slippage_seed, simulated_spread_pct) -> str:
  203|     """Deterministic identity of the FOUR cost knobs actually in force.
  204| 
  205|     Deliberately EXCLUDES pip_size (it is the R-denominator grid, owned by
  206|     risk_denominator_id — see the manifest decision). Pure function of the
  207|     parsed knobs; 16-hex sha256. Callers must already have required the keys
  208|     (from_prod_config _requires them), so a missing knob cannot reach here.
  209|     """
  210|     import hashlib
  211|     payload = json.dumps({
  212|         "slippage_enabled":      bool(slippage_enabled),
  213|         "slippage_atr_fraction": float(slippage_atr_fraction),
  214|         "slippage_seed":          int(slippage_seed),
  215|         "simulated_spread_pct":  float(simulated_spread_pct),
  216|     }, sort_keys=True)
  217|     return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

### runtime.backtest_v2:MultiInstrumentRunner._write_aggregate  (src/runtime/backtest_v2.py:4763-4795)
 4763|     def _write_aggregate(self, results: list[BacktestMetrics]) -> None:
 4764|         p = self.output_dir / "aggregate_summary.json"
 4765|         p.parent.mkdir(parents=True, exist_ok=True)
 4766|         # [Metrics V2 — Phase 3] per-symbol attribution. Each result is ONE symbol,
 4767|         # so attribution is a direct projection. Surfaces hidden concentration —
 4768|         # "30 trades" can be 29 on one symbol and 0 on the rest. trades_per_symbol
 4769|         # makes that visible; symbols are the proto-interpreters judged on this.
 4770|         total_trades = sum(r.approved_trades for r in results)
 4771|         symbol_attribution = {
 4772|             r.instrument: {
 4773|                 "trades":           r.approved_trades,
 4774|                 "trades_pct":       round(r.approved_trades / total_trades, 4) if total_trades else 0.0,
 4775|                 "expectancy_rr":    round(r.avg_rr_net, 6),     # realized E[R]
 4776|                 "avg_rr":           round(r.avg_rr_net, 6),
 4777|                 "profit_factor":    round(r.profit_factor, 4),
 4778|                 "win_rate":         round(r.win_rate, 4),
 4779|                 "max_drawdown_pct": round(r.max_drawdown_pct, 4),
 4780|                 "total_pnl_rr_net": round(r.total_pnl_rr_net, 4),
 4781|             }
 4782|             for r in results
 4783|         }
 4784|         agg = {
 4785|             "instruments":   len(results),
 4786|             "total_trades":  total_trades,
 4787|             "total_pnl_net": round(sum(r.total_pnl_rr_net for r in results), 4),
 4788|             "avg_win_rate":  round(sum(r.win_rate for r in results) / max(len(results), 1), 4),
 4789|             "trades_per_symbol":   {r.instrument: r.approved_trades for r in results},
 4790|             "symbol_attribution":  symbol_attribution,
 4791|             "per_instrument": [r.to_dict() for r in results],
 4792|         }
 4793|         with open(p, "w") as f:
 4794|             json.dump(agg, f, indent=2)
 4795|         bt_log.info(f"Aggregate → {p}")
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_integrity:validate_universe  src/data_ingestion/dataset_integrity.py:730  `def validate_universe(data_dir: str, *, write_report: bool = True) -> dict:`  - Cross-file (L3) intelligence over a data directory. Runs the per-file
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- features.broker_clock:parse_exchange_session_windows  src/features/broker_clock.py:133  `def parse_exchange_session_windows(raw: Mapping[str, Mapping[str, str]]) -> dict[str, ExchangeWindow]:`  - Validate + parse `backtest.exchange_session_windows`. Fail-closed: never guesses.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], ?.sha256[2], ?.stream[2], cls

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0265 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0265 (tier A) - root runtime.backtest_v2:main
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> MultiInstrumentRunner.__init__ -> _preflight_dataset -> _validate_htf_clock -> ConfigBuilder.from_existing [i]
- Called from: governance.portfolio_validation:make_crt_config, runtime.unified_replay_harness:_build_backtest_v2_config, scripts.analysis.bnb_ema_gate_ab:main, scripts.analysis.f048_decision_probe:main, scripts.analysis.layer_trace.h1_run_identity:main
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:main  (src/runtime/backtest_v2.py:4802-4920)
 4802| def main():
 4803|     ap = argparse.ArgumentParser(description="CRT Backtest Harness v2")
 4804|     ap.add_argument("--csv", required=True)
 4805|     ap.add_argument("--instrument", default="AUTO")
 4806|     ap.add_argument("--output", default="results")
 4807|     # CLI args below OVERRIDE the JSON production config; pass None to use JSON value
 4808|     ap.add_argument("--htf",          type=int,   default=None)
 4809|     ap.add_argument("--warmup",       type=int,   default=None)
 4810|     ap.add_argument("--capital",      type=float, default=None)
 4811|     ap.add_argument("--risk-pct",     type=float, default=None)
 4812|     ap.add_argument("--spread",       type=float, default=None)
 4813|     ap.add_argument("--no-slip",      action="store_true", default=False)
 4814|     ap.add_argument("--no-gap-reset", action="store_true", default=False)
 4815|     ap.add_argument("--sweep-age",    type=int,   default=None)
 4816|     ap.add_argument("--decay",        type=float, default=None)
 4817|     ap.add_argument("--threshold",    type=float, default=None)
 4818|     ap.add_argument("--config", help="JSON config file (not used by CRT backtest)")
 4819|     ap.add_argument("--scorer", choices=["static", "calibrated"], default="calibrated",
 4820|                     help="static = no-op scorer (CRT-only); calibrated = phase-5 GaussianNB gate")
 4821|     args = ap.parse_args()
 4822| 
 4823|     # Collect which CLI flags were explicitly set (for config dump audit trail).
 4824|     _cli_overrides: dict = {}
 4825| 
 4826|     # Determine instrument for market routing. Multi-instrument runs use EURUSD as the
 4827|     # Forex baseline; crt_engine JSON values override the base, so numeric params are
 4828|     # correct regardless of which instrument is routed later.
 4829|     _instr_hint = (
 4830|         args.instrument if args.instrument not in ("AUTO", "ALL")
 4831|         else Path(args.csv).stem.upper() if not Path(args.csv).is_dir()
 4832|         else "EURUSD"
 4833|     )
 4834| 
 4835|     # Load ALL CRTConfig fields from the production JSON (params + crt_engine merged).
 4836|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, _instr_hint)
 4837| 
 4838|     # Apply explicit CLI overrides only for flags that were actually passed.
 4839|     _crt_cli: dict = {}
 4840|     if args.sweep_age is not None:
 4841|         _crt_cli["max_sweep_age_candles"] = args.sweep_age
 4842|         _cli_overrides["--sweep-age"] = str(args.sweep_age)
 4843|     if args.decay is not None:
 4844|         _crt_cli["score_decay_lambda"] = args.decay
 4845|         _cli_overrides["--decay"] = str(args.decay)
 4846|     if args.threshold is not None:
 4847|         _crt_cli["score_threshold"] = args.threshold
 4848|         _cli_overrides["--threshold"] = str(args.threshold)
 4849| 
 4850|     if _crt_cli:
 4851|         crt_cfg = ConfigBuilder.from_existing(_instr_hint, crt_cfg, extra_overrides=_crt_cli)
 4852| 
 4853|     _cli_overrides["--scorer"] = args.scorer
 4854| 
 4855|     # Load base config from JSON; CLI args override only when explicitly passed
 4856|     cfg = BacktestConfig.from_prod_config(
 4857|         instrument=_instr_hint,
 4858|         pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(_instr_hint, 0.0001),
 4859|         crt_config=crt_cfg,
 4860|         scorer_mode=args.scorer,
 4861|         allow_router_crt_config=False,
 4862|         strategy_id="",
 4863|     )
 4864|     if args.htf         is not None:
 4865|         cfg.htf_candles_per_range = args.htf
 4866|         _cli_overrides["--htf"] = str(args.htf)
 4867|     if args.warmup      is not None:
 4868|         cfg.warmup_candles = args.warmup
 4869|         _cli_overrides["--warmup"] = str(args.warmup)
 4870|     if args.capital     is not None:
 4871|         cfg.initial_capital = args.capital
 4872|         _cli_overrides["--capital"] = str(args.capital)
 4873|     if args.risk_pct    is not None:
 4874|         cfg.risk_pct_per_trade = args.risk_pct
 4875|         _cli_overrides["--risk-pct"] = str(args.risk_pct)
 4876|     if args.spread      is not None:
 4877|         cfg.simulated_spread_pct = args.spread
 4878|         _cli_overrides["--spread"] = str(args.spread)
 4879|     if args.no_slip:
 4880|         cfg.slippage_enabled = False
 4881|         _cli_overrides["--no-slip"] = "true"
 4882|     if args.no_gap_reset:
 4883|         cfg.gap_reset_enabled = False
 4884|         _cli_overrides["--no-gap-reset"] = "true"
 4885|     cfg.scorer_mode = args.scorer
 4886| 
 4887|     # Optional: additional JSON override file (informational only)
 4888|     if args.config:
 4889|         bt_log.warning(
 4890|             "Using overridden config: %s (production version %s ignored)",
 4891|             args.config, PROD_VERSION,
 4892|         )
 4893|         _cli_overrides["--config"] = args.config
 4894|         import config_layer.production_config as _pc
 4895|         _pc.PROD_VERSION = f"CUSTOM:{Path(args.config).name}"
 4896| 
 4897|     csv_path = Path(args.csv)
 4898| 
 4899|     if csv_path.is_dir() or args.instrument.upper() == "ALL":
 4900|         # Multi-instrument mode
 4901|         MultiInstrumentRunner(str(csv_path), args.output, cfg).run_all()
 4902|     else:
 4903|         # Single instrument
 4904|         cfg.instrument = args.instrument if args.instrument != "AUTO" else csv_path.stem.upper()
 4905|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(cfg.instrument, 0.0001)
 4906|         # L2 pre-flight gate — refuse to backtest a structurally corrupt dataset.
 4907|         if not _preflight_dataset(str(csv_path), cfg.instrument, bt_log):
 4908|             bt_log.error("Aborting single-instrument backtest: dataset rejected.")
 4909|             sys.exit(1)
 4910|         loader = CandleLoader(str(csv_path), cfg.instrument)
 4911|         # G1 (2026-09-10): fail loud on a mismatched HTF reset clock. Checked against
 4912|         # loader.filepath (post-admission) — not the raw --csv arg — since R3 admission
 4913|         # may have substituted a different physical file.
 4914|         try:
 4915|             _validate_htf_clock(cfg, loader.filepath, bt_log)
 4916|         except ValueError as exc:
 4917|             bt_log.error("Aborting: %s", exc)
 4918|             sys.exit(1)
 4919|         runner = BacktestRunner(cfg, csv_path=str(csv_path), overrides=_cli_overrides)
 4920|         runner.run(loader.stream(), loader.count(), args.output)

### runtime.backtest_v2:_preflight_dataset  (src/runtime/backtest_v2.py:4541-4596)
 4541| def _preflight_dataset(csv_path: str, instrument: str, log: logging.Logger) -> bool:
 4542|     """L2 pre-flight gate. Runs the whole-sequence integrity validator before a
 4543|     file is streamed. Returns True if the file may proceed (APPROVE/WARN),
 4544|     False if it must be skipped (REJECT). Never aborts a batch — a rejected
 4545|     instrument is logged and skipped. A WARN runs but is logged with its report.
 4546| 
 4547|     Delegates to `corpus_gate.admit_corpus` so the admission+integrity
 4548|     composition has ONE implementation rather than a backtest copy and a
 4549|     research copy that can drift apart (the F-052 discipline).
 4550| 
 4551|     `enforce=False` preserves this function's skip-not-abort batch semantics, and
 4552|     `check_plausibility=False` keeps the delegation BEHAVIOUR-IDENTICAL: the
 4553|     gate's D-1..D-4 checks are a research-path capability, and arming a new HARD
 4554|     check (D-1 lattice) across every backtest instrument is a separate authorized
 4555|     decision, not a side effect of removing a duplicate."""
 4556|     try:
 4557|         # CH-corpus-ssot (2026-10-08): validate the corpus the SSOT resolves for this request.
 4558|         # A different, undeclared existing file is its OWN corpus (unregistered identity), so
 4559|         # it is validated itself — never via admit_corpus's legacy rewrite to another file.
 4560|         from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
 4561| 
 4562|         _c = _load_corpus(csv_path, instrument, sequence_check=False)
 4563|         if _c.dataset_id is None and Path(_c.path).resolve() == Path(csv_path).resolve():
 4564|             rep = validate_dataset(_c.path, instrument=instrument or None,
 4565|                                    raise_on_fail=False, write_report=False)
 4566|             decision = rep.get("decision", DatasetDecision.APPROVE.value)
 4567|             csv_path = _c.path
 4568|         else:
 4569|             adm = admit_corpus(
 4570|                 csv_path,
 4571|                 instrument,
 4572|                 enforce=False,
 4573|                 check_plausibility=False,
 4574|                 log=log,
 4575|             )
 4576|             csv_path = adm.filepath
 4577|             rep = adm.report
 4578|             decision = adm.decision
 4579|     except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
 4580|         log.error(
 4581|             "[dataset_integrity] R3 admission REJECT %s (%s): %s — skipping.",
 4582|             csv_path, instrument, exc,
 4583|         )
 4584|         return False
 4585|     if decision == DatasetDecision.REJECT.value:
 4586|         log.error(
 4587|             "[dataset_integrity] REJECT %s (%s): %s — skipping instrument.",
 4588|             csv_path, instrument, "; ".join(rep.get("hard_failures", [])),
 4589|         )
 4590|         return False
 4591|     if decision == DatasetDecision.WARN.value:
 4592|         log.warning(
 4593|             "[dataset_integrity] WARN %s (%s): %s",
 4594|             csv_path, instrument, "; ".join(rep.get("warnings", [])),
 4595|         )
 4596|     return True

### runtime.backtest_v2:_validate_htf_clock  (src/runtime/backtest_v2.py:4619-4680)
 4619| def _validate_htf_clock(cfg: "BacktestConfig", csv_path: str, log: logging.Logger) -> None:
 4620|     """G1 (2026-09-10) — fail loud when `backtest.htf_candles_per_range` does not match
 4621|     the declared `parent_crt.timeframe` at this corpus's ACTUAL (measured) bar size.
 4622| 
 4623|     Closes a silent-gap class: legacy `v2_multi_2026_04.json` held
 4624|     `htf_candles_per_range=4` (a 1H-equivalent count on M15 bars) under a
 4625|     `parent_crt.timeframe="H4"` declaration for four months (2026-04-30 -> 2026-09-09,
 4626|     fixed in commit 63562ab) with nothing catching the mismatch — `HTFBuilder`'s reset
 4627|     clock never tracked the declared HTF at all, four times too fast. `HTFBuilder` is a
 4628|     pure bar counter (`current_htf_id` flips every Nth pushed candle); it has no notion
 4629|     of what timeframe that count is supposed to represent, so nothing upstream of this
 4630|     check could have caught it.
 4631| 
 4632|     Skipped (not failed) when `parent_crt` is absent/disabled — no declared HTF intent
 4633|     to validate against — or when `timeframe` is a calendar-only rule (D1/W1/MN1 are
 4634|     not a fixed 'N candles per window' count in the same sense H1/H4 are).
 4635| 
 4636|     `csv_path` must be the POST-ADMISSION path (`CandleLoader.filepath`), not the raw
 4637|     `--csv` argument — R3 dataset admission (`admit_csv_path`) can silently substitute a
 4638|     different physical file for an XAUUSD-M15-shaped request, and validating the wrong
 4639|     file's bar size would be worse than not validating at all.
 4640|     """
 4641|     from config_layer.production_config import get_prod_section
 4642|     from features.calendar_periods import HOUR_GRID_HOURS
 4643| 
 4644|     from config_layer.strict_config import require as _req
 4645|     # EPIC-84: `parent_crt` and `parent_crt.enabled` are required (no silent "not declared" path).
 4646|     parent_cfg = get_prod_section("parent_crt")
 4647|     if not bool(_req(parent_cfg, "enabled", section_name="parent_crt", consumer="htf_clock_G1")):
 4648|         log.info("[htf_clock] G1 skipped: parent_crt.enabled=false (no declared HTF intent).")
 4649|         return
 4650| 
 4651|     timeframe = parent_cfg.get("timeframe")
 4652|     if timeframe not in HOUR_GRID_HOURS:
 4653|         return  # D1/W1/MN1 (or unset) aren't a fixed 'N candles per window' rule
 4654| 
 4655|     try:
 4656|         adm = admit_corpus(
 4657|             csv_path, cfg.instrument, enforce=False, check_plausibility=False, log=log,
 4658|         )
 4659|     except (DatasetAdmissionError, Phase1CandidateError):
 4660|         return  # admission already succeeded once to reach this point; treat as advisory
 4661|     bar_minutes = adm.report.get("modal_delta_minutes")
 4662|     if not bar_minutes:
 4663|         log.warning(
 4664|             "[htf_clock] G1 skipped: could not measure a modal bar interval for %s.", csv_path,
 4665|         )
 4666|         return
 4667| 
 4668|     expected = HOUR_GRID_HOURS[timeframe] * 60 // bar_minutes
 4669|     if cfg.htf_candles_per_range != expected:
 4670|         raise ValueError(
 4671|             f"G1 HTF-clock mismatch: backtest.htf_candles_per_range="
 4672|             f"{cfg.htf_candles_per_range} does not match parent_crt.timeframe="
 4673|             f"{timeframe!r} at this corpus's measured {bar_minutes}-minute bars "
 4674|             f"(expected {expected}). HTFBuilder's reset clock would not track the "
 4675|             f"declared HTF at all -- fix configs/production/*.json before running."
 4676|         )
 4677|     log.info(
 4678|         "[htf_clock] G1 OK: htf_candles_per_range=%d matches parent_crt.timeframe=%s "
 4679|         "at %d-minute bars.", cfg.htf_candles_per_range, timeframe, bar_minutes,
 4680|     )

### config_layer.config_builder:ConfigBuilder.from_existing  (src/config_layer/config_builder.py:129-173)
  129|     def from_existing(
  130|         instrument: str,
  131|         existing: CRTConfig,
  132|         extra_overrides: Optional[dict] = None,
  133|     ) -> CRTConfig:
  134|         """
  135|         Build a config starting from the router base, then layering in all
  136|         non-default fields from an existing CRTConfig, then any extra overrides.
  137| 
  138|         Use this when replaying a backtest that stored its original config
  139|         and you want to re-root it through the router.
  140| 
  141|         Parameters
  142|         ----------
  143|         instrument : str
  144|             Target instrument — determines FOREX vs CRYPTO base.
  145|         existing : CRTConfig
  146|             Previously used config whose field values are carried forward
  147|             as overrides on top of the router base.
  148|         extra_overrides : dict | None
  149|             Additional field overrides applied last (highest priority).
  150|         """
  151|         # Carry forward all fields from existing config as overrides
  152|         existing_overrides = dataclasses.asdict(existing)
  153| 
  154|         # Strip keys not present in the current CRTConfig schema to guard
  155|         # against TypeError when replaying checkpoints from older schema versions
  156|         valid_fields = {f.name for f in dataclasses.fields(CRTConfig)}
  157|         existing_overrides = {k: v for k, v in existing_overrides.items() if k in valid_fields}
  158| 
  159|         # Merge: existing fields first, then extra_overrides win
  160|         if extra_overrides:
  161|             _validate_override_keys(extra_overrides)
  162|             existing_overrides.update(extra_overrides)
  163| 
  164|         # EPIC-84: the existing config is complete; construct from it (no router base).
  165|         out = ConfigBuilder._complete(instrument, existing_overrides, "ConfigBuilder.from_existing")
  166|         stamp(
  167|             out,
  168|             ConstructionMode.EXPLICIT,
  169|             instrument=instrument,
  170|             override_keys=list(existing_overrides.keys()),
  171|             note="ConfigBuilder.from_existing — caller-owned complete field set",
  172|         )
  173|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:BacktestConfig.from_prod_config  src/runtime/backtest_v2.py:318  `def from_prod_config(`  - Build a BacktestConfig from the production JSON 'backtest' section.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.config_builder:_validate_override_keys  src/config_layer/config_builder.py:252  `def _validate_override_keys(overrides: dict) -> None:`  - Raise ValueError if any key is not a known CRTConfig field.
- config_layer.config_builder:ConfigBuilder._complete  src/config_layer/config_builder.py:64  `def _complete(instrument: str, fields: dict, consumer: str) -> CRTConfig:`  - Fail closed: validate the instrument, require every CRTConfig field, construct.
- config_layer.crt_config_provenance:stamp  src/config_layer/crt_config_provenance.py:77  `def stamp(`  - Record provenance for a CRTConfig instance (observe-only).
TRIVIAL (omitted, <= 4 lines): MultiInstrumentRunner.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.run_all[2], ?.stream[2]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0266 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0266 (tier A) - root runtime.backtest_v2:run_backtest
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_backtest
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:run_backtest  (src/runtime/backtest_v2.py:4930-4995)
 4930| def run_backtest(config: dict, csv_path: str) -> list:
 4931|     """
 4932|     Run one-pass backtest using FeaturePipeline → BitNetModel → EngineRunner.
 4933| 
 4934|     Parameters
 4935|     ----------
 4936|     config : dict
 4937|         Must contain ``"model_path"`` key pointing to the BitNet model JSON.
 4938|     csv_path : str
 4939|         Path to the OHLCV CSV file.  Symbol is derived from the filename
 4940|         (``AUDUSD_M15.csv`` → ``"AUDUSD"``).
 4941| 
 4942|     Returns
 4943|     -------
 4944|     list[dict]
 4945|         One decision dict per row returned by ``EngineRunner.run()``.
 4946|     """
 4947|     # R3 Dataset Identity admission (fail-closed for bound corpora).
 4948|     symbol_hint = os.path.basename(csv_path).split("_")[0]
 4949|     from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
 4950|     try:
 4951|         _corpus = _load_corpus(csv_path, symbol_hint, sequence_check=False)   # CH-corpus-ssot
 4952|         csv_path = _corpus.path
 4953|     except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
 4954|         raise DatasetIntegrityError(
 4955|             f"corpus admission failed (R3 fail-closed): {exc}"
 4956|         ) from exc
 4957|     raw_df  = _corpus.frame()
 4958|     pipeline = FeaturePipeline(raw_df)
 4959|     enriched_df, vectors = pipeline.run()
 4960| 
 4961|     model  = BitNetModel(config["model_path"])
 4962|     # Instrument-aware Gaussian lookup (mirrors the main _gate_enabled path's
 4963|     # `_er_cfg["instrument"] = self.cfg.instrument`, ~:3352) — symbol_hint is already
 4964|     # derived above from the CSV filename.
 4965|     config = dict(config)
 4966|     config["instrument"] = symbol_hint
 4967|     runner = EngineRunner(config)
 4968| 
 4969|     # Symbol from filename: "data/AUDUSD_M15.csv" → "AUDUSD"
 4970|     symbol = os.path.basename(csv_path).split("_")[0]
 4971| 
 4972|     results = []
 4973|     for i, (_, row) in enumerate(enriched_df.iterrows()):
 4974|         # Canonical features only — no runtime metadata in input_data
 4975|         input_data = {feat: float(row.get(feat, 0.0)) for feat in CANONICAL_FEATURES}
 4976| 
 4977|         # Score via BitNet model
 4978|         vector     = vectors[i]
 4979|         score      = float(model.predict(vector))
 4980|         signal     = 1 if score > 0.5 else (-1 if score < -0.5 else 0)
 4981|         confidence = abs(score)
 4982| 
 4983|         # Runtime context (NOT canonical — goes to EngineRunner context arg)
 4984|         context = {
 4985|             "symbol":     symbol,
 4986|             "signal":     signal,
 4987|             "confidence": confidence,
 4988|             "score":      score,
 4989|             "volume":     float(row["volume"]),  # guaranteed by FeaturePipeline schema gate
 4990|         }
 4991| 
 4992|         result = runner.run(input_data, context)
 4993|         results.append(result)
 4994| 
 4995|     return results
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- bitnet.bitnet_inference:BitNetModel.__init__  src/bitnet/bitnet_inference.py:89  `def __init__(self, model_path: str = "model.json"):`
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], data_ingestion.ohlcv_schema.DatasetIntegrityError

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0267 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0267 (tier A) - root runtime.bar_clock_bridge:BarClockConfig.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BarClockConfig.from_prod_config -> _require -> BarClockBridgeEmitter.path [i] -> BarClockBridgeEmitter.rows_written [i] -> BarClockBridgeEmitter.emit [i] -> BarClockBridgeEmitter.close [i] -> BarClockBridgeEmitter.flush
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.bar_clock_bridge:BarClockConfig.from_prod_config  (src/runtime/bar_clock_bridge.py:64-90)
   64|     def from_prod_config(cls, version: Optional[str] = None) -> Optional["BarClockConfig"]:
   65|         """None when the section is absent or `enabled` is false (all pre-existing configs).
   66| 
   67|         A PRESENT-but-incomplete section still fails fast via `_require` — same discipline as
   68|         `bar_structure_snapshot`'s SnapshotConfig.
   69|         """
   70|         from config_layer.production_config import get_prod_section
   71| 
   72|         try:
   73|             section = get_prod_section("bar_clock_bridge", version=version)
   74|         except (RuntimeError, KeyError):
   75|             return None
   76|         if not bool(_require(section, "enabled")):
   77|             return None
   78|         declared = str(_require(section, "schema_version"))
   79|         if declared != BRIDGE_SCHEMA_VERSION:
   80|             raise ValueError(
   81|                 f"bar_clock_bridge.schema_version={declared!r} does not match this module's "
   82|                 f"BRIDGE_SCHEMA_VERSION={BRIDGE_SCHEMA_VERSION!r}."
   83|             )
   84|         return cls(
   85|             enabled=True,
   86|             schema_version=declared,
   87|             output_dir=str(_require(section, "output_dir")),
   88|             filename_suffix=str(_require(section, "filename_suffix")),
   89|             flush_every=int(_require(section, "flush_every")),
   90|         )

### runtime.bar_clock_bridge:_require  (src/runtime/bar_clock_bridge.py:42-49)
   42| def _require(section: dict, key: str) -> Any:
   43|     """Strict config accessor — CLAUDE.md 6.5 forbids silent defaults for new behavioural keys."""
   44|     if key not in section:
   45|         raise KeyError(
   46|             f"bar_clock_bridge.{key} is required (no silent default). "
   47|             "Add it to the production config bar_clock_bridge section."
   48|         )
   49|     return section[key]

### runtime.bar_clock_bridge:BarClockBridgeEmitter.emit  (src/runtime/bar_clock_bridge.py:130-156)
  130|     def emit(
  131|         self,
  132|         *,
  133|         candle,
  134|         bar_index: int,
  135|         engine_candle_index: Optional[int] = None,
  136|     ) -> None:
  137|         """Record one bar's local-index pair + its canonical clock.
  138| 
  139|         Called AFTER the bar's decision is already final (same placement discipline as
  140|         `BarStructureEmitter.emit`). Returns None; no caller consumes a value.
  141|         """
  142|         if not self.cfg.enabled:
  143|             return
  144|         rec = OrderedDict(self._identity)
  145|         rec["bar_index"] = int(bar_index)
  146|         rec["engine_candle_index"] = (
  147|             int(engine_candle_index) if engine_candle_index is not None else None
  148|         )
  149|         rec["bar_ts"] = candle.timestamp.isoformat() if candle.timestamp is not None else None
  150|         rec["bar_open_ts"] = (
  151|             normalize_bar_ts(candle.timestamp) if candle.timestamp is not None else None
  152|         )
  153|         self._buffer.append(rec)
  154|         self._rows += 1
  155|         if len(self._buffer) >= self.cfg.flush_every:
  156|             self.flush()

### runtime.bar_clock_bridge:BarClockBridgeEmitter.close  (src/runtime/bar_clock_bridge.py:167-175)
  167|     def close(self) -> dict:
  168|         """Flush and return a small run manifest (mirrors LayerTraceEmitter.close)."""
  169|         self.flush()
  170|         return {
  171|             "path": str(self._path),
  172|             "rows": self._rows,
  173|             "schema_version": self.cfg.schema_version,
  174|             "identity": dict(self._identity),
  175|         }

### runtime.bar_clock_bridge:BarClockBridgeEmitter.flush  (src/runtime/bar_clock_bridge.py:158-165)
  158|     def flush(self) -> None:
  159|         if not self._buffer:
  160|             return
  161|         self._path.parent.mkdir(parents=True, exist_ok=True)
  162|         with self._path.open("a", encoding="utf-8", newline="\n") as fh:
  163|             for rec in self._buffer:
  164|                 fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
  165|         self._buffer.clear()
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- governance.identity_spine:normalize_bar_ts  src/governance/identity_spine.py:131  `def normalize_bar_ts(value) -> str:`  - Canonicalize ANY timestamp dialect to UTC ``YYYY-MM-DD HH:MM:SS`` (str).
TRIVIAL (omitted, <= 4 lines): BarClockBridgeEmitter.path, BarClockBridgeEmitter.rows_written

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.

